"""Portable numeric checkpoints. No model output, handles or private paths."""

import csv
import io
import json
import os
from zipfile import ZIP_DEFLATED, ZipFile

from ..aggregation import required_votes
from ..phase3l_report import sums
from ..pilot_report import table
from ..retrieval import checksum
from . import CFG, POLICIES, SEEDS, encode, seal
from . import arch_b as arch
from . import candidate_b as b
from .metrics import analyze
from .report import arch_b_tables, candidate_tables, client_rows, comparison, render

OUT = "FedRAG_Track_A_Corrected_results.zip"
ORIGINAL = "2cec29978e112f22ccb6e4faa550d5adc3e094763cf9d827905c1049135f8883"
CHECKPOINT = "b3454ecdf2f527b48c33544987de533805a6a24a26d0715cc60edf972ef6633f"
MANIFEST = "f516334b55199cab9e1ef0a459c618fbebd303e297968f16f55788f39c675207"
ASSIGNMENTS = {
    "A1-42": "e0f4a1d032f85219bf64d265e866abc60eeba6aa0509c5579e50d42a4399ef5e",
    "A2-42": "4fbbd2867c4a3f2513a898a79c9a33c020e4da9c0d635d666dd158b084c4d22b",
}


def check_cohort(manifest, assignments):
    if manifest != MANIFEST or any(
        ASSIGNMENTS.get(key) != value for key, value in assignments.items()
    ):
        raise ValueError("development cohort mismatch")


def diagnostic_metadata(state):
    if arch.version(state) not in arch.TRACE_V2:
        return {}
    candidate = state["candidate"]
    mode = candidate.get("diagnostics")
    spec = candidate["spec"]
    amendment = spec.get("amendment", {})
    if (
        spec["version"] in (arch.CONTROL, arch.VERSION)
        and amendment.get("citations") != arch.CITATIONS
    ):
        raise ValueError("invalid citation adapter")
    if spec["version"] == arch.VERSION and not arch.matches_treatment(spec):
        raise ValueError("invalid citation treatment")
    if spec["version"] == arch.CONTROL and {"treatment", "comparator"} & amendment.keys():
        raise ValueError("unexpected citation treatment")
    schema = amendment.get("diagnostic_schema")
    if type(mode) is not bool or schema != arch.TRACE_SCHEMA:
        raise ValueError("invalid diagnostics mode or schema")
    return dict(diagnostics=mode, diagnostic_schema=schema)


def validate(state):
    mode = state["mode"]
    if (
        mode not in ("development", "evaluation")
        or seal(state["candidate"]) != state["identity"]
    ):
        raise ValueError("candidate mismatch")
    n = CFG[mode][0]
    seeds = SEEDS[:1] if mode == "development" else SEEDS
    if state["dataset"]["questions"] != n or state["dataset"]["mode"] != mode:
        raise ValueError("dataset mismatch")
    if b.active(state) or arch.active(state):
        if mode != "development" or len(state["sessions"]) > 1:
            raise ValueError("session budget")
        check_cohort(
            seal(state["dataset"]),
            {k: j["audit"]["assignment"] for k, j in state["jobs"].items()},
        )
        for session in state["sessions"].values():
            pending = {"": 0, "smoke": 1, "regression": 5}.get(
                session.get("pending_check", ""), 7
            )
            if not 0 <= session["checks"] <= 6 - pending:
                raise ValueError("preflight accounting")
    current = arch.version(state) in arch.TRACE_V2
    previous = arch.version(state) == arch.PREVIOUS
    diagnostic_metadata(state)
    diagnostics = state["candidate"].get("diagnostics")
    if (current or previous) and type(diagnostics) is not bool:
        raise ValueError("invalid diagnostics mode")
    if not (current or previous) and "diagnostics" in state["candidate"]:
        raise ValueError("invalid diagnostics mode")
    calls = 0
    for key, job in state["jobs"].items():
        if (
            key not in {f"{d}-{s}" for d in ("A1", "A2") for s in seeds}
            or len(job["rows"]) > n
            or (job["finished"] and len(job["rows"]) != n)
        ):
            raise ValueError("job mismatch")
        for i, row in enumerate(job["rows"]):
            routes = row["routes"]
            if (
                row["question"] != i
                or set(row["policies"]) != set(POLICIES)
                or [r["site"] for r in routes] != list(range(5))
            ):
                raise ValueError("roster mismatch")
            valid = all(r["status"] in ("answer", "empty") for r in routes)
            if any(
                r["calls"] not in (0, 1)
                or (r["status"] in ("answer", "empty") and not r["calls"])
                for r in routes
            ):
                raise ValueError("call mismatch")
            calls += sum(r["calls"] for r in routes) + row.get("reserved", 0)
            voters = sum(r["status"] == "answer" for r in routes)
            if row.get("reserved", 0) != (
                5 if any(r["status"] == "interrupted" for r in routes) else 0
            ):
                raise ValueError("reservation mismatch")
            if b.active(state):
                validate_groups(row, voters, valid)
            elif arch.active(state):
                arch.validate_row(row)
                if current or previous:
                    arch.validate_diagnostics(
                        row,
                        diagnostics,
                        previous=previous,
                        copies=CFG["distributions"][key.split("-")[0]],
                    )
            for policy, m in row["policies"].items():
                if (
                    not 0 <= m["em"] <= m["answered"] <= m["complete"] == int(valid)
                    or not 0 <= m["f1"] <= m["answered"]
                    or (
                        m["answered"]
                        and (
                            not 1 <= m["unique_sources"] <= m["support"] <= voters
                            or m["support"] < required_votes(policy, 2, voters, 5)
                            or (
                                policy == "strict"
                                and (m["conflict"] or m["support"] != voters)
                            )
                        )
                    )
                ):
                    raise ValueError("invalid decision")
    if calls > n * len(seeds) * 10 or any(
        a["checks"] > 6 for a in state["sessions"].values()
    ):
        raise ValueError("budget exceeded")


def export(path, state, final=True):
    validate(state)
    summary = analyze(state, final)
    payload = {
        "checkpoint.json": encode(state),
        "configuration.json": encode(CFG | diagnostic_metadata(state)),
        "summary.json": encode(summary),
        "manifest.json": encode(
            dict(
                identity=state["identity"],
                dataset=state["dataset"],
                version=(
                    arch.version(state)
                    if arch.active(state)
                    else b.VERSION
                    if b.active(state)
                    else CFG["version"]
                ),
                final=final,
                **diagnostic_metadata(state),
            )
        ),
    }
    if final:
        payload.update(render(state, summary))
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".partial")
    with ZipFile(tmp, "w", compression=ZIP_DEFLATED) as z:
        for name, data in payload.items():
            z.writestr(name, data)
        z.writestr("SHA256SUMS", sums(payload))
    with ZipFile(tmp) as z:
        if z.testzip() or any(z.read(k) != v for k, v in payload.items()):
            raise ValueError("write verification")
    os.replace(tmp, path)


def recount(payload, summary):
    # Independent recount from the policy table, without model output or labels.
    rows = list(csv.DictReader(io.StringIO(payload["policies.csv"].decode())))
    keys = set()
    for item in rows:
        k = (item["job"], item["policy"], int(item["question"]))
        if (
            k in keys
            or k[0] not in summary["stats"]
            or k[1] not in POLICIES
            or not 0 <= k[2] < summary["stats"][k[0]]["accounted"]
        ):
            raise ValueError("recount mismatch")
        keys.add(k)
    for job, stats in summary["stats"].items():
        for policy, score in stats["policies"].items():
            matching = [x for x in rows if x["job"] == job and x["policy"] == policy]
            if len(matching) != stats["accounted"]:
                raise ValueError("recount mismatch")
            for key, field in (
                ("em", "em"),
                ("coverage", "answered"),
                ("completion", "complete"),
                ("f1", "f1"),
            ):
                if sum(float(x[field]) for x in matching) != score[key]["n"]:
                    raise ValueError("recount mismatch")


def read(path, digest):
    if checksum(path) != digest:
        raise ValueError("archive digest")
    with ZipFile(path) as z:
        names = set(z.namelist())
        if (
            len(names) != len(z.infolist())
            or sum(x.file_size for x in z.infolist()) > 64 * 1024**2
            or "SHA256SUMS" not in names
        ):
            raise ValueError("archive format")
        payload = {k: z.read(k) for k in names - {"SHA256SUMS"}}
        if sums(payload) != z.read("SHA256SUMS"):
            raise ValueError("member digest")
    state = json.loads(payload["checkpoint.json"])
    validate(state)
    metadata = diagnostic_metadata(state)
    if payload["configuration.json"] != encode(CFG | metadata):
        raise ValueError("configuration mismatch")
    manifest = json.loads(payload["manifest.json"])
    if metadata and (
        type(manifest.get("final")) is not bool
        or payload["manifest.json"]
        != encode(
            dict(
                identity=state["identity"],
                dataset=state["dataset"],
                version=arch.version(state),
                final=manifest["final"],
                **metadata,
            )
        )
    ):
        raise ValueError("diagnostic manifest mismatch")
    if (
        manifest["identity"] != state["identity"]
        or manifest["dataset"] != state["dataset"]
    ):
        raise ValueError("manifest")
    required = {
        "manifest.json",
        "checkpoint.json",
        "summary.json",
        "configuration.json",
    }
    optional = set()
    if manifest["final"]:
        required.update(
            {
                "decision.json",
                "clients.csv",
                "guards.csv",
                "paired.csv",
                "policies.csv",
                "results.md",
                "resources.json",
                "accounting.json",
            }
        )
        if b.active(state):
            required.update(("comparison.csv", "diagnostics.csv"))
        if arch.active(state):
            required.add("diagnostics.csv")
        for k in (
            "accuracy",
            "seeds",
            "coverage",
            "pipeline",
            "privacy",
            "failures",
            "resources",
        ):
            required.add(f"figures/{k}.svg")
            optional.add(f"figures/{k}.png")
    version = (
        arch.version(state)
        if arch.active(state)
        else b.VERSION
        if b.active(state)
        else CFG["version"]
    )
    if (
        not required <= payload.keys() <= required | optional
        or manifest["version"] != version
    ):
        raise ValueError("archive format")
    summary = analyze(state, manifest["final"])
    if manifest["final"]:
        recount(payload, summary)
        if arch.version(state) in arch.TRACED and payload[
            "clients.csv"
        ] != table(client_rows(state)):
            raise ValueError("client recount mismatch")
        if metadata:
            rebuilt = render(state, summary, include_figures=False)
            if any(payload[k] != value for k, value in rebuilt.items()):
                raise ValueError("diagnostic report mismatch")
        if b.active(state) and any(
            payload[k] != v for k, v in candidate_tables(state)[1].items()
        ):
            raise ValueError("recount mismatch")
        if (
            arch.active(state)
            and payload["diagnostics.csv"]
            != arch_b_tables(state, summary)[1]["diagnostics.csv"]
        ):
            raise ValueError("recount mismatch")
    if encode(summary) != payload["summary.json"] or (
        manifest["final"] and encode(summary["decision"]) != payload["decision.json"]
    ):
        raise ValueError("recount mismatch")
    return state


def merge(states):
    if not states:
        raise ValueError("missing receipts")
    combined = dict(states[0], jobs={}, sessions={})
    for state in states:
        validate(state)
        if any(
            state[k] != combined[k]
            for k in ("identity", "mode", "dataset", "kind", "candidate")
        ):
            raise ValueError("incompatible checkpoints")
        for key, job in state["jobs"].items():
            if key in combined["jobs"]:
                prev = combined["jobs"][key]
                if (
                    prev["run"] != job["run"]
                    or prev["audit"]["assignment"] != job["audit"]["assignment"]
                ):
                    raise ValueError("duplicate job")
                small, large = sorted(
                    (prev, job), key=lambda v: (len(v["rows"]), v["finished"])
                )
                old = small["rows"]
                new = large["rows"][: len(old)]
                if old != new:
                    # Only the last, write-ahead reservation can be superseded.
                    if (
                        not old
                        or old[:-1] != new[:-1]
                        or old[-1].get("reserved") != 5
                        or small["finished"]
                    ):
                        raise ValueError("divergent checkpoints")
                job = large
            combined["jobs"][key] = job
        for sid, session in state["sessions"].items():
            prev_session = combined["sessions"].get(sid, {})
            if session.get("elapsed_s", 0) >= prev_session.get("elapsed_s", 0):
                combined["sessions"][sid] = session
        combined["violations"] |= state["violations"]
        combined["leaks"] |= state["leaks"]
        combined["integrity"] &= state["integrity"]
    validate(combined)
    return combined


def register(folder, states):
    folder.mkdir(parents=True, exist_ok=True)
    if not states:
        raise ValueError("missing receipts")
    validate(states[0])
    name = states[0]["identity"]
    path = folder / (name + ".zip")
    old = []
    if path.exists():
        old = [read(path, path.with_suffix(".sha256").read_text().strip())]
    combined = merge(old + states)
    if old and combined == old[0]:
        raise ValueError("already registered")
    reports = None
    if (
        combined["mode"] == "development"
        and not b.active(combined)
        and not arch.active(combined)
        and combined["kind"] == "kaggle"
        and analyze(combined, False)["decision"]["checks"]["accounted"]
    ):
        original = folder / (ORIGINAL + ".zip")
        if not original.is_file():
            raise ValueError("missing registered development")
        baseline = read(original, original.with_suffix(".sha256").read_text().strip())
        if seal(baseline) != CHECKPOINT or combined["identity"] == ORIGINAL:
            raise ValueError("historical checkpoint mismatch")
        check_cohort(
            seal(combined["dataset"]),
            {k: j["audit"]["assignment"] for k, j in combined["jobs"].items()},
        )
        reports = comparison(combined, baseline)
    export(path, combined)
    path.with_suffix(".sha256").write_text(checksum(path) + "\n")
    with ZipFile(path) as z:
        files = ["results.md", "decision.json"]
        if b.active(combined):
            files.extend(["comparison.csv", "diagnostics.csv"])
        if arch.active(combined):
            files.append("diagnostics.csv")
        for file in files:
            (folder / (name + "-" + file)).write_bytes(z.read(file))
    if reports:
        (folder / (name + "-comparison.md")).write_text(reports[0])
        (folder / (name + "-comparison.csv")).write_bytes(reports[1])
    return path


def validate_groups(row, voters, valid):
    routes = row["routes"]
    if row.get("reserved"):
        if any(r["status"] != "interrupted" or r["calls"] for r in routes):
            raise ValueError("reservation mismatch")
        return
    stats = row["agreement"]
    groups = stats["groups"]
    hits = [g["correct_clients"] for g in groups if g["correct_clients"]]
    if (
        stats["distinct"] != len(groups)
        or voters != sum(g["clients"] for g in groups)
        or stats["explicit_empty"] != sum(r["status"] == "empty" for r in routes)
        or stats["local_correct"] != sum(r.get("local_em", 0) for r in routes)
        or stats["approved_correct"] != sum(hits)
        or sum(hits)
        != sum(r.get("local_em", 0) for r in routes if r["status"] == "answer")
        or stats["approved_agree"] != (len(hits) == 1 if sum(hits) >= 2 else None)
        or any(
            not 1 <= g["unique_sources"] <= g["clients"]
            or not 0 <= g["correct_clients"] <= g["clients"]
            for g in groups
        )
        or any(
            r["status"] == "answer"
            and not (
                r.get("h4") == r.get("permission") == r.get("ownership") == 1
                and r["revised"] == "approved"
            )
            for r in routes
        )
        or any(
            r["status"] == "empty"
            and (r.get("proposed") != 0 or r.get("revised") != "approved")
            for r in routes
        )
    ):
        raise ValueError("invalid agreement")
    for rule, item in row["policies"].items():
        threshold = required_votes(rule, 2, voters, 5)
        winners = [
            g
            for g in groups
            if valid
            and g["clients"] >= threshold
            and (rule != "strict" or len(groups) == 1)
        ]
        if (
            item["conflict"] != int(valid and len(groups) > 1)
            or bool(item["answered"]) != bool(winners)
            or winners
            and (
                any(
                    item[k] != winners[0][v]
                    for k, v in (
                        ("support", "clients"),
                        ("unique_sources", "unique_sources"),
                    )
                )
                or any(
                    item[k + "_changed"] != int(item[k] != item["comparison_" + k])
                    for k in ("em", "f1")
                )
            )
        ):
            raise ValueError("invalid decision")
