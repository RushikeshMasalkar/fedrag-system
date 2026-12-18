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
    if profile not in ("pilot", "standard") or not arms or len(set(arms)) != len(arms):
        raise ValueError("Invalid study")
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
        grounded = arm != "E0"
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
        if header.exists() and json.loads(header.read_text()) != {
            "signature": signature
        }:
            raise ValueError("Incompatible study")
        atomic(header, dict(signature=signature))

    def envelope(self, data: dict) -> dict:
        return dict(signature=self.signature, records=data, digest=hashed(data))

    def load(self, source: Path | None = None) -> None:
        for path in [source] if source else sorted(self.folder.glob("S*.json")):
            data = json.loads(path.read_bytes())
            records = data["records"]
            if data != self.envelope(records) or set(records) != set(self.plans):
                raise ValueError("Incompatible checkpoint")
            for arm, items in records.items():
                for qid, r in items.items():
                    validate(qid, r, self.plans[arm], self.allowed)
                    if r["query"]["complete"]:
                        self.records[arm].setdefault(qid, r)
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
            if any(q.id not in d for q in g.queries for d in self.records.values())
        ]
        if not pending:
            return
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
                    for arm, p in plans.items():
                        if arm == "E4" or q.id in self.records[arm]:
                            continue
                        profile = runner.profiles(base, p, [g])[g.name]
                        paired: dict = {}
                        result = runner.evaluate_one(
                            profile,
                            p,
                            g,
                            root / g.name,
                            stage,
                            n,
                            manifest["contracts"].get(arm, {}),
                            paired,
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
                        if paired:
                            paired["index"] = result["index"]
                            self.records["E4"][q.id] = paired
                        self.save(q.id)
                        progress(arm, g.scenario)
