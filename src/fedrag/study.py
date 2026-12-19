"""Matched Phase 3G study, one retrieval pass and one generation service."""

import json
import time
from contextlib import nullcontext
from pathlib import Path
from typing import Callable

from . import evaluation_runner as runner
from . import staged
from .generation import generation_schema, system_prompt
from .grounding import CONTRACT, IMPROVED_CONTRACT, MINIMAL_CONTRACT, RELATION_CONTRACT
from .reporting import atomic, validate
from .scenarios import (
    H_REPLAY,
    I_ARMS,
    I_REPLAY,
    J_REPLAY,
    J_SOURCE,
    MINIMAL,
    Group,
    Plan,
    estimate,
    generate,
    hashed,
)
from .schema import digest


def design(
    profile: str, root: Path, arms: list[str], replay: bool, compare: bool
) -> tuple[dict[str, Plan], list[Group], dict]:
    if not arms or len(set(arms)) != len(arms):
        raise ValueError("Invalid study")
    if profile == "heldout" or any(a in J_SOURCE for a in arms):
        from .heldout import prepare

        if (
            profile != "heldout"
            or sorted(arms) != list(J_SOURCE)
            or not replay
            or compare
        ):
            raise ValueError("Expected frozen heldout design")
        return prepare(root)
    if any(a in I_ARMS for a in arms):
        if (
            profile not in ("diagnostic", "pilot")
            or sorted(arms) != list(I_ARMS)
            or not replay
            or compare
        ):
            raise ValueError("Phase 3I requires the complete development design")
        plans = {
            a: Plan.read(profile, arm=a, k=1 if a == "I0" else 5, replay=True)
            for a in I_ARMS
        }
        groups = generate(plans["I0"], root / "fixtures")
        budget = estimate(plans["I0"], groups)
        origins = [a for a in plans if a not in I_REPLAY]
        calls = budget["max_calls"] * len(origins)
        # Round up the reported 296 s pilot with a 50% planning margin.
        seconds = 450 if profile == "diagnostic" else 1440
        budget.update(
            arms=list(plans),
            scenarios=sorted({g.scenario for g in groups}),
            categories=len({g.scenario for g in groups}),
            generation_arms=origins,
            verifier_arms=list(I_REPLAY),
            replay_from=I_REPLAY,
            generation_configs=len(origins),
            split="diagnostic-development"
            if profile == "diagnostic"
            else "development",
            study_completion_calls=calls,
            max_calls=calls,
            generation_routes=budget["client_queries"] * len(origins),
            verifier_replay_calls=0,
            aggregation_replay_calls=0,
            completion_cap=calls * 256,
            estimated_seconds=seconds,
            estimated_prompt_tokens=round(40840 * calls / 75),
            estimated_completion_tokens=round(5764 * calls / 75),
            smoke_calls=1,
            regression_calls=5,
        )
        return plans, groups, budget
    if profile == "diagnostic":
        expected = ["H0", "H1", "H2", "H3", "H4", "H5"]
        if sorted(arms) != expected or replay is False:
            raise ValueError("Diagnostic requires H0-H5 and aggregation replay")
        plans = {
            arm: Plan.read(
                "diagnostic",
                arm=arm,
                k=5 if arm in ("H3", "H4", "H5") else 1,
                replay=True,
            )
            for arm in expected
        }
        groups = generate(plans["H0"], root / "fixtures")
        budget = estimate(plans["H0"], groups)
        generation_configs = 3
        one_config_calls = budget["max_calls"]
        planned_calls = len(groups) * plans["H0"].clients * generation_configs
        budget.update(
            estimated_seconds=round(
                budget["estimated_seconds"]
                + (generation_configs - 1) * one_config_calls * 2.042,
                1,
            ),
            estimated_prompt_tokens=(
                budget["estimated_prompt_tokens"] * generation_configs
            ),
            estimated_completion_tokens=(
                budget["estimated_completion_tokens"] * generation_configs
            ),
            completion_cap=planned_calls * 256,
        )
        budget.update(
            arms=expected,
            generation_arms=["H0", "H1", "H3"],
            verifier_arms=["H2", "H4", "H5"],
            generation_configs=generation_configs,
            split="diagnostic-development",
            study_completion_calls=planned_calls,
            max_calls=planned_calls,
            generation_routes=planned_calls,
            verifier_replay_calls=0,
            aggregation_replay_calls=0,
            maximum_additional_calls_after_replay=0,
        )
        return plans, groups, budget
    if profile not in ("pilot", "standard") or any(a.startswith("H") for a in arms):
        raise ValueError("Invalid study profile or arm")
    if ("IR" in arms and len(arms) > 1) or ("E4" in arms and "E1" not in arms):
        raise ValueError("Invalid paired arms")
    plans = {}
    for arm in arms:
        plans[arm] = Plan.read(
            profile,
            seeds=[42 if profile == "pilot" else 20261219],
            arm=arm,
            k={"E2": 3, "E3": 5}.get(arm, 1),
            replay=replay and arm != "IR",
            compare=compare or arm == "IR",
            retrieval_only=arm == "IR",
            screen=arm == "E1" and "E4" in arms,
        )
    first = next(iter(plans.values()))
    groups = generate(first, root / "fixtures")
    if profile == "standard":
        dev = generate(Plan.read("pilot"), root / "development")

        def entities(gs: list[Group]) -> set[str]:
            return {
                token.strip("?")
                for g in gs
                for q in g.queries
                for token in q.query.split()
                if any(c.isdigit() for c in token)
            }

        if entities(dev) & entities(groups):
            raise ValueError("Development entity overlap")
    budget = estimate(first, groups)
    copies = len(arms) - int("E4" in arms)
    calls = budget["max_calls"] * copies
    budget.update(
        arms=arms,
        split="heldout" if profile == "standard" else "development",
        max_calls=calls,
        completion_cap=calls * 256,
        estimated_prompt_tokens=None,
        estimated_completion_tokens=None,
        estimated_seconds=round(
            budget["estimated_seconds"] - budget["max_calls"] * 2.042 + calls * 2.32, 1
        ),
        reference_seconds_per_call=2.32,
        generation_routes=0
        if first.retrieval_only
        else budget["client_queries"] * copies,
    )
    return plans, groups, budget


def contracts(plans: dict[str, Plan]) -> dict:
    out: dict = {}
    for name, p in plans.items():
        arm = J_SOURCE.get(name, name)
        if p.retrieval_only:
            continue
        grounded = arm not in ("E0", "H0", "I0")
        system = system_prompt(
            generation_schema(True),
            synthesis=False,
            direct_answer=True,
            qwen=True,
            grounded=grounded,
            minimal=arm in MINIMAL,
        )
        out[name] = dict(
            contract=MINIMAL_CONTRACT
            if arm in MINIMAL
            else CONTRACT
            if grounded
            else "direct-answer.v1",
            system_prompt_sha256=digest(system.encode()),
        )
        if arm in I_ARMS:
            out[name]["verifier"] = {
                "I2": "H4",
                "I3": IMPROVED_CONTRACT,
                "I4": RELATION_CONTRACT,
                "I6": "H4",
                "I7": RELATION_CONTRACT,
            }.get(arm)
    return out


class Study:
    def __init__(
        self, plans: dict[str, Plan], groups: list[Group], folder: Path, signature: str
    ):
        self.plans, self.groups, self.folder, self.signature = (
            plans,
            groups,
            folder,
            signature,
        )
        self.allowed = {q.id for g in groups for q in g.queries}
        self.records: dict[str, dict] = {arm: {} for arm in plans}
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        header = folder / "identity.json"
        self.heldout = tuple(plans) == tuple(J_SOURCE)
        self.mapping = J_REPLAY if self.heldout else I_REPLAY
        self.phase_i = self.heldout or tuple(plans) == I_ARMS
        self.diagnostic = self.phase_i or set(plans) == {
            "H0",
            "H1",
            "H2",
            "H3",
            "H4",
            "H5",
        }
        self.actual_calls = 0
        if header.exists():
            identity = json.loads(header.read_text())
            if identity.get("signature") != signature:
                raise ValueError("Incompatible study")
            self.actual_calls = identity.get("actual_calls", 0)
            if type(self.actual_calls) is not int or self.actual_calls < 0:
                raise ValueError("Invalid study call counter")
        self._write_identity()

    def call_cap(self) -> int:
        return (2 if self.heldout else 3) * sum(
            (5 - g.empty) * len(g.queries) for g in self.groups
        )

    def _write_identity(self) -> None:
        atomic(
            self.folder / "identity.json",
            dict(signature=self.signature, actual_calls=self.actual_calls),
        )

    def _record_calls(self, count: int, manifest: dict) -> None:
        self.actual_calls += count
        manifest["actual_calls"] = self.actual_calls
        self._write_identity()

    def envelope(self, data: dict) -> dict:
        return dict(
            signature=self.signature,
            actual_calls=self.actual_calls,
            records=data,
            digest=hashed(data),
        )

    def load(self, source: Path | None = None) -> None:
        for path in [source] if source else sorted(self.folder.glob("S*.json")):
            data = json.loads(path.read_bytes())
            records = data["records"]
            required_keys = {"signature", "records", "digest"}
            allowed_keys = required_keys | {"actual_calls"}
            if (
                not required_keys <= set(data)
                or set(data) - allowed_keys
                or data["signature"] != self.signature
                or data["digest"] != hashed(records)
                or set(records) != set(self.plans)
                or (self.diagnostic and "actual_calls" not in data)
            ):
                raise ValueError("Incompatible checkpoint")
            if self.diagnostic:
                used = data["actual_calls"]
                if type(used) is not int or used < 0:
                    raise ValueError("Invalid checkpoint call counter")
                self.actual_calls = max(self.actual_calls, used)
            for arm, items in records.items():
                for qid, r in items.items():
                    validate(qid, r, self.plans[arm], self.allowed)
                    if r["query"]["complete"] or self.diagnostic:
                        if self.phase_i and self.records[arm].get(qid, r) != r:
                            raise ValueError("Conflicting study checkpoints")
                        self.records[arm].setdefault(qid, r)
        if self.diagnostic:
            maximum = self.call_cap()
            if self.actual_calls > maximum:
                raise ValueError("Checkpoint exceeds diagnostic completion-call budget")
            if self.phase_i:
                for arm, origin in self.mapping.items():
                    if self.records[arm].keys() != self.records[origin].keys():
                        raise ValueError("Incomplete verifier pairing")
                recorded = 0
                for arm, records_for_arm in self.records.items():
                    for qid, record in records_for_arm.items():
                        parent = self.records[self.mapping.get(arm, arm)][qid]
                        attempts = 0
                        for row, source_row in zip(
                            record["generation"], parent["generation"], strict=True
                        ):
                            if (
                                not row.get("event_id")
                                or row["event_id"] != source_row["event_id"]
                                or row["failure"] != source_row["failure"]
                                or row["completion_attempts"] not in (0, 1)
                                or (arm in self.mapping and row["completion_attempts"])
                            ):
                                raise ValueError("Invalid study event")
                            attempts += row["completion_attempts"]
                        if attempts != record["query"]["completion_attempts"]:
                            raise ValueError("Invalid study count")
                        recorded += attempts
                if recorded != self.actual_calls:
                    raise ValueError("Unreconciled study attempts")
            self._write_identity()
        if (
            "E4" in self.plans
            and self.records["E1"].keys() != self.records["E4"].keys()
        ):
            raise ValueError("Broken verifier pairing")

    def save(self, qid: str) -> None:
        data = {a: {qid: d[qid]} if qid in d else {} for a, d in self.records.items()}
        for a, items in data.items():
            if items:
                validate(qid, items[qid], self.plans[a], self.allowed)
        atomic(self.folder / (qid + ".json"), self.envelope(data))

    def counts(self) -> tuple[int, int]:
        return (
            sum(len(d) for d in self.records.values()),
            sum(
                r["query"]["complete"]
                for d in self.records.values()
                for r in d.values()
            ),
        )

    def run(
        self,
        base: staged.Profile,
        root: Path,
        manifest: dict,
        serve: Callable,
        progress: Callable,
    ) -> None:
        plans = self.plans
        pending = [
            g
            for g in self.groups
            if any(
                (
                    q.id not in d
                    if self.phase_i
                    else not d.get(q.id, {}).get("query", {}).get("complete")
                )
                for q in g.queries
                for d in self.records.values()
            )
        ]
        if self.phase_i:
            manifest["actual_calls"] = self.actual_calls
        if not pending:
            return
        call_limit = int(
            manifest.get(
                "max_completion_calls",
                self.call_cap() if self.diagnostic else 2**31,
            )
        )
        if self.diagnostic:
            manifest["actual_calls"] = self.actual_calls
            call_limit = min(call_limit, self.call_cap())
            manifest["max_completion_calls"] = call_limit
            if self.actual_calls >= call_limit:
                raise RuntimeError(
                    "Diagnostic completion-call budget exhausted; no routes re-executed."
                )
        deepest = max(plans.values(), key=lambda p: p.k)
        profiles = runner.profiles(base, deepest, pending)
        start = time.perf_counter()
        manifest["phase"] = "retrieval"
        data = runner.child(profiles, manifest["run_id"], root, deepest.methods())
        manifest.update(
            stage_a_s=time.perf_counter() - start, encoder_load_s=data["encoder_load_s"]
        )
        if self.phase_i:
            manifest["retrieval_peak_kib"] = max(
                s["peak_kib"] for s in data["stages"].values()
            )
        for g in pending:
            g.verify()
            staged.verify(
                profiles[g.name],
                manifest["run_id"],
                root / g.name,
                data["stages"][g.name],
                g.queries,
            )
        manifest["phase"] = "server"
        with nullcontext() if deepest.retrieval_only else serve():
            manifest["phase"] = "evaluation"
            for g in pending:
                stage = data["stages"][g.name]
                for n, q in enumerate(g.queries):
                    if self.diagnostic:
                        mapping = self.mapping if self.phase_i else H_REPLAY
                        for arm in plans:
                            if (
                                arm in mapping
                                or (self.phase_i and q.id in self.records[arm])
                                or self.records[arm]
                                .get(q.id, {})
                                .get("query", {})
                                .get("complete")
                            ):
                                continue
                            p = plans[arm]
                            profile = runner.profiles(base, p, [g])[g.name]
                            paired_h: dict = {}
                            derived_plans = {
                                J_SOURCE.get(a, a): plans[a]
                                for a, parent in mapping.items()
                                if parent == arm
                            }
                            try:
                                result = runner.evaluate_one(
                                    profile,
                                    p,
                                    g,
                                    root / g.name,
                                    stage,
                                    n,
                                    manifest["contracts"].get(arm, {}),
                                    paired_h,
                                    manifest,
                                    derived=derived_plans,
                                    call_callback=lambda count: self._record_calls(
                                        count, manifest
                                    ),
                                )
                            finally:
                                if self.diagnostic:
                                    manifest["actual_calls"] = self.actual_calls
                            result["index"] = (
                                [
                                    {
                                        k: r[k]
                                        for k in (
                                            "client",
                                            "documents",
                                            "ingest_s",
                                            "build_s",
                                        )
                                    }
                                    for r in stage["receipts"]
                                ]
                                if n == 0
                                else []
                            )
                            self.records[arm][q.id] = result
                            for derived_arm, derived_result in paired_h.items():
                                derived_result["index"] = result["index"]
                                label = next(
                                    a
                                    for a in mapping
                                    if J_SOURCE.get(a, a) == derived_arm
                                )
                                self.records[label][q.id] = derived_result
                            self.save(q.id)
                            progress(arm, g.scenario)
                        continue
                    for arm, p in plans.items():
                        if arm == "E4" or self.records[arm].get(q.id, {}).get(
                            "query", {}
                        ).get("complete"):
                            continue
                        profile = runner.profiles(base, p, [g])[g.name]
                        paired_e: dict = {}
                        result = runner.evaluate_one(
                            profile,
                            p,
                            g,
                            root / g.name,
                            stage,
                            n,
                            manifest["contracts"].get(arm, {}),
                            paired_e,
                            manifest,
                        )
                        result["index"] = (
                            [
                                {
                                    k: r[k]
                                    for k in (
                                        "client",
                                        "documents",
                                        "ingest_s",
                                        "build_s",
                                    )
                                }
                                for r in stage["receipts"]
                            ]
                            if n == 0
                            else []
                        )
                        self.records[arm][q.id] = result
                        if paired_e:
                            paired_e["index"] = result["index"]
                            self.records["E4"][q.id] = paired_e
                        self.save(q.id)
                        progress(arm, g.scenario)
