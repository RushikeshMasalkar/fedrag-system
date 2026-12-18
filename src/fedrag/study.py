"""Matched Phase 3G study, one retrieval pass and one generation service."""

import json
import time
from contextlib import nullcontext
from pathlib import Path
from typing import Callable

from . import evaluation_runner as runner
from . import staged
from .generation import generation_schema, system_prompt
from .grounding import CONTRACT
from .reporting import atomic, validate
from .scenarios import Group, Plan, estimate, generate, hashed
from .schema import digest


def design(
    profile: str, root: Path, arms: list[str], replay: bool, compare: bool
) -> tuple[dict[str, Plan], list[Group], dict]:
    if not arms or len(set(arms)) != len(arms):
        raise ValueError("Invalid study")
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
    out = {}
    for arm, p in plans.items():
        if p.retrieval_only:
            continue
        grounded = arm not in ("E0", "H0")
        system = system_prompt(
            generation_schema(True),
            synthesis=False,
            direct_answer=True,
            qwen=True,
            grounded=grounded,
        )
        out[arm] = dict(
            contract=CONTRACT if grounded else "direct-answer.v1",
            system_prompt_sha256=digest(system.encode()),
        )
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
        self.diagnostic = set(plans) == {"H0", "H1", "H2", "H3", "H4", "H5"}
        self.actual_calls = 0
        if header.exists():
            identity = json.loads(header.read_text())
            if identity.get("signature") != signature:
                raise ValueError("Incompatible study")
            self.actual_calls = identity.get("actual_calls", 0)
            if type(self.actual_calls) is not int or self.actual_calls < 0:
                raise ValueError("Invalid study call counter")
        self._write_identity()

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
                        self.records[arm].setdefault(qid, r)
        if self.diagnostic:
            maximum = len(self.allowed) * self.plans["H0"].clients * 3
            if self.actual_calls > maximum:
                raise ValueError("Checkpoint exceeds diagnostic completion-call budget")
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
                not d.get(q.id, {}).get("query", {}).get("complete")
                for q in g.queries
                for d in self.records.values()
            )
        ]
        if not pending:
            return
        call_limit = int(
            manifest.get(
                "max_completion_calls",
                len(self.allowed) * plans["H0"].clients * 3
                if self.diagnostic
                else 2**31,
            )
        )
        if self.diagnostic:
            manifest["actual_calls"] = self.actual_calls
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
                    if set(plans) == {"H0", "H1", "H2", "H3", "H4", "H5"}:
                        for arm in ("H0", "H1", "H3"):
                            if self.records[arm].get(q.id, {}).get("query", {}).get(
                                "complete"
                            ):
                                continue
                            p = plans[arm]
                            profile = runner.profiles(base, p, [g])[g.name]
                            paired_h: dict = {}
                            derived_plans = (
                                {"H2": plans["H2"]}
                                if arm == "H1"
                                else (
                                    {"H4": plans["H4"], "H5": plans["H5"]}
                                    if arm == "H3"
                                    else {}
                                )
                            )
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
                                    call_callback=(
                                        lambda count: self._record_calls(count, manifest)
                                        if self.diagnostic
                                        else None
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
                                self.records[derived_arm][q.id] = derived_result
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
