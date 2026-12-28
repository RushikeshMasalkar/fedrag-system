"""Versioned infrastructure identity around the unchanged v1 behavior and reader."""

import json
from pathlib import Path
from zipfile import ZipFile

from behavior import design, receipt
from behavior.design import ROOT, digest, encode, require
from behavior.engine import Experiment

from . import resources

VERSION = "track-a.citation-first-infrastructure.v2"
ORIGINAL = "98a37c139f215a4c7ca5a75632de068a54775c551987e7b2e5a8ec9223f6e9dd"
STOPS = (*receipt.STOPS, *sorted(resources.CODES), "setup_internal")


def plan():
    original = design.plan()
    require(digest(encode(original)) == ORIGINAL, "identity")
    paths = [ROOT / "tests/citation_infra.py", *Path(__file__).parent.glob("*.py")]
    files = {p.relative_to(ROOT).as_posix(): digest(p.read_bytes()) for p in paths}
    source = digest(encode(dict(original=original["source"], files=files)))
    return original | dict(
        version=VERSION,
        source=source,
        behavior=original["version"],
        behavior_plan=ORIGINAL,
        post_setup=resources.LIMITS,
        stops=list(STOPS),
    )


def validate_gate(run, gate):
    require(set(gate) == {"stage", "step", "failure"})
    stage, step, failure = gate["stage"], gate["step"], gate["failure"]
    require(stage in ("initial", "readiness", "acquisition"))
    if failure == "setup_internal":
        require(
            run["phase"] == "setup"
            and step in ("pending", "passed", *resources.FAILURES)
        )
    elif stage == "initial":
        require(step == "pending" and failure is None)
    elif failure is None:
        require(step == "passed" or step in resources.FAILURES)
    else:
        require(
            step in resources.FAILURES
            and (failure == "resource_internal" or failure in resources.FAILURES[step])
        )
    require((run["stop"] == "resource") == (failure is not None))
    if failure or stage != "acquisition" or step != "passed":
        require(
            run["phase"] == "setup"
            and run["binary"] is None
            and run["libraries"] is None
        )
        require(all(value is None for value in run["resources"].values()))


class Infrastructure(Experiment):
    """Same accounting and study engine. Bind each atomic save to a bounded gate record."""

    def __init__(self, *args, **kwargs):
        self.proposal = plan()
        self.gate: dict = dict(stage="initial", step="pending", failure=None)
        super().__init__(*args, **kwargs)
        self.stage = "setup_internal"

    def save(self):
        # Keep v1's atomic checkpoint, counters and tamper check. Only the
        # manifest carries the versioned readiness observations.
        original = self.config
        try:
            self.config = self.proposal | dict(readiness=self.gate)
            validate_gate(self.run, self.gate)
            super().save()
        finally:
            self.config = original

    def check(self, root, stage, device=None):
        self.guard()
        prior = "initial" if stage == "readiness" else "readiness"
        require(
            self.run["phase"] == "setup"
            and self.gate["stage"] == prior
            and (
                stage == "readiness"
                and device is None
                or stage == "acquisition"
                and device
                and self.gate["step"] == "passed"
            ),
            "schedule",
        )
        try:
            result = resources.run_gate(root, self.gate, stage, device)
        except design.Stop:
            if self.gate["failure"]:
                self.stop("resource")
            raise
        self.save()
        self.guard()
        return result

    def stop(self, reason):
        if reason == "setup_internal" and self.run["stop"] == "active":
            self.gate["failure"] = reason
            reason = "resource"
        super().stop(reason)

    def advance(self, phase, approved):
        require(
            self.gate == dict(stage="acquisition", step="passed", failure=None),
            "schedule",
        )
        super().advance(phase, approved)

    def finish(self):
        require(
            self.run["phase"] == "shutdown" and self.run["stop"] == "active", "schedule"
        )
        require(self.elapsed() < 3540, "deadline")
        self.save()
        require(plan() == self.proposal and self.config == design.plan(), "identity")
        self.run.update(phase="complete", stop="finished")
        self.save()
        return verify(self.path)


def verify(path: Path, *, allow_original=True):
    require(path.stat().st_size <= 2000000)
    with ZipFile(path) as z:
        require(tuple(z.namelist()) == receipt.NAMES and not z.comment)
        require(
            all(
                m.file_size <= 1000000 and not m.comment and not m.extra
                for m in z.infolist()
            )
        )
        files = {n: z.read(n) for n in receipt.NAMES}
    manifest = json.loads(files["manifest.json"])
    if manifest.get("version") == design.VERSION:
        require(allow_original)
        return receipt.verify(path)
    gate = manifest["readiness"]
    run = json.loads(files["run.json"])
    rows = json.loads(files["paired.json"])
    validate_gate(run, gate)
    require(files == receipt.members(run, rows, plan() | dict(readiness=gate)))
    return dict(
        mode=run["mode"],
        phase=run["phase"],
        stop=gate["failure"] or run["stop"],
        readiness=gate,
        calls=receipt.account(run, rows),
        decision=json.loads(files["decision.json"]),
        sha256=digest(path.read_bytes()),
    )
