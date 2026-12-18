"""Staged evaluation. Keep document judgments and citation resolution inside each silo."""

import json
import multiprocessing
import os
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing, nullcontext
from pathlib import Path
from typing import Callable
from unittest.mock import patch

import torch

from . import staged
from .aggregation import aggregate
from .evaluation import ranked_metrics, score_answer
from .retrieval import Encoder, Store, checksum
from .scenarios import Group, Plan
from .schema import Packet, Query, Settings, words


def profiles(
    base: staged.Profile, plan: Plan, groups: list[Group]
) -> dict[str, staged.Profile]:
    config = base.settings.model_dump()
    config.update(
        plan.model_dump(
            include={"retrieval", "min_support", "k", "candidates", "chunk", "overlap"}
        )
    )
    return {
        g.name: staged.Profile.model_validate(
            {
                **base.model_dump(),
                "settings": Settings(**{**config, "seed": g.seed}),
                "fixture": g.folder,
            }
        )
        for g in groups
    }


def prepare(
    ps: dict[str, staged.Profile], run_id: str, root: Path, methods: list[str]
) -> dict:
    """Single child. No labels are read here."""
    torch.set_num_threads(1)
    start = time.perf_counter()
    encoder = Encoder(next(iter(ps.values())).settings)
    elapsed = time.perf_counter() - start
    stages = {}
    for name, p in ps.items():
        path = root / name
        path.mkdir(mode=0o700)
        stages[name] = staged.retrieve(
            p, run_id, path, shared_encoder=encoder, methods=tuple(methods)
        )
    return dict(stages=stages, encoder_load_s=elapsed)


def child(
    ps: dict[str, staged.Profile], run_id: str, root: Path, methods: list[str]
) -> dict:
    hub = str(root / "hub")
    with patch.dict(
        os.environ,
        HF_HUB_CACHE=hub,
        SENTENCE_TRANSFORMERS_HOME=hub,
        HF_HUB_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
    ):
        with ProcessPoolExecutor(
            max_workers=1, mp_context=multiprocessing.get_context("spawn")
        ) as pool:
            return pool.submit(prepare, ps, run_id, root, methods).result()


def classify(m: dict) -> str | None:
    if m.get("fault"):
        return m["fault"]
    if m["failure"] == "generation_or_validation":
        if m["completion_responses"]:
            return "invalid_response"
        return "api_failure" if m["completion_attempts"] else "infrastructure"
    return m["failure"]


def local_scores(
    p: staged.Profile,
    g: Group,
    path: Path,
    receipt: dict,
    n: int,
    packet: Packet | None,
    metric: dict | None,
) -> tuple[list[dict], dict | None]:
    i = receipt["client"]
    q = g.queries[n]
    label = g.labels(i)[q.id]
    gold = set(label["gold"])
    target = label["answer"]
    if checksum(path / "state.json") != receipt["seal"]:
        raise ValueError("Stale rankings")
    state = json.loads((path / "state.json").read_bytes())
    retrieval = []
    store = Store(path, p.settings)
    with closing(store.db):
        for method, groups in state["rankings"].items():
            ids = [store.resolve(h)["doc"] for h in groups[n]]
            retrieval.append(
                dict(
                    client=i,
                    method=method,
                    documents=receipt["documents"],
                    **receipt["timings"][method][n],
                    **ranked_metrics(ids, gold, p.settings.k),
                )
            )
        if metric is None:
            return retrieval, None
        error = classify(metric)
        row = {
            k: metric[k]
            for k in (
                "client",
                "completion_attempts",
                "completion_responses",
                "prompt_tokens",
                "completion_tokens",
                "completion_s",
                "generation_stage_s",
                "query_bytes",
                "response_bytes",
                "egress_valid",
            )
        }
        row.update(
            failure=error,
            valid=error is None,
            has_evidence=bool(gold),
            locally_answerable=target is not None,
            empty=not state["handles"][n],
            structured=(error in (None, "egress_rejection", "invalid_citation"))
            if metric["completion_responses"]
            else None,
            citation_valid=False
            if error in ("invalid_citation", "missing_citation")
            else None,
        )
        if error or packet is None:
            return retrieval, row
        claim = packet.claims[0] if packet.claims else None
        handles = set(claim.sources) if claim else set()
        if not handles <= set(state["handles"][n]):
            raise ValueError("Unexpected local source")
        cited = {store.resolve(h)["doc"] for h in handles}
        relevant = len(cited & gold)
        correct = bool(claim and target and words(claim.value) == words(target))
        supported = bool(correct and relevant)
        row.update(
            abstain=packet.abstain,
            answered=bool(claim),
            local_em=correct if target else None,
            abstention_needed=target is None,
            correct_abstain=packet.abstain if target is None else None,
            incorrect_abstain=packet.abstain if target is not None else None,
            unsupported=not supported if claim else None,
            claim_supported=supported if claim else None,
            citation_valid=bool(cited) if claim else None,
            citation_count=len(cited),
            relevant_citations=relevant,
            citation_coverage=bool(cited) if claim else None,
            citation_relevance=relevant / len(cited) if cited and gold else None,
        )
    return retrieval, row


def federation(
    q: Query,
    packets: list[Packet],
    answer: dict,
    truth: dict,
    local: list[dict],
    threshold: int,
    seconds: float,
) -> dict:
    counts = Counter(tuple(words(c.value)) for pkt in packets for c in pkt.claims)
    voters = sum(counts.values())
    supporters = {i for claim in answer["claims"] for i in claim["sources"]}
    supported = sum(
        row.get("claim_supported") is True and row["client"] in supporters
        for row in local
    )
    required = truth["conflict"] or truth["supporting"] < threshold
    metrics = score_answer(answer["answer"], truth["aliases"])
    conflict = bool(answer["conflicts"])
    return dict(
        threshold=threshold,
        aggregation_s=seconds,
        **metrics,
        abstain=answer["abstain"],
        abstention_needed=required,
        correct_abstain=answer["abstain"] if required else None,
        incorrect_abstain=answer["abstain"] if not required else None,
        policy_ok=answer["abstain"] if required else bool(metrics["em"]),
        expected_conflict=truth["conflict"],
        conflict=conflict,
        conflict_ok=conflict == truth["conflict"],
        expected_support=truth["supporting"],
        expected_dissent=truth["relevant"] - truth["supporting"]
        if truth["conflict"]
        else 0,
        support=len(supporters),
        support_ratio=len(supporters) / 5,
        voters=voters,
        agreement=max(counts.values()) / voters if voters else None,
        quorum=max(counts.values(), default=0) >= threshold,
        supported_votes=supported,
        unsupported=supported < threshold if supporters else None,
        accepted_without_support=bool(supporters and supported < threshold),
    )


def evaluate_one(
    p: staged.Profile,
    plan: Plan,
    g: Group,
    path: Path,
    stage: dict,
    n: int,
    manifest: dict,
) -> dict:
    q = g.queries[n]
    packets: list[Packet] = []
    report: dict = dict(responses=[], aggregates=[])

    def send(i: int, _: int, wire: bytes, metrics: dict) -> bytes:
        try:
            response = staged.local_response(
                p, path, stage["receipts"][i], n, wire, metrics
            )
        except staged.RejectedPacket as exc:
            if str(exc.__cause__) == "unknown citation":
                metrics["fault"] = "invalid_citation"
            raise
        if metrics.get("prompt_sha256"):
            if (
                manifest.setdefault("system_prompt_sha256", metrics["prompt_sha256"])
                != metrics["prompt_sha256"]
            ):
                raise ValueError("Prompt changed")
        packets.append(Packet.model_validate_json(response))
        return response

    start = time.perf_counter()
    if not plan.retrieval_only:
        primary = staged.coordinate(p, [q], report, send)[0]
    decision_s = time.perf_counter() - start
    # Evaluation labels enter only after inference and primary reduction.
    retrieval: list[dict] = []
    local: list[dict] = []
    reductions: list[dict] = []
    by_client = {pkt.client_id: pkt for pkt in packets}
    for i, receipt in enumerate(stage["receipts"]):
        ranks, row = local_scores(
            p,
            g,
            path / str(i),
            receipt,
            n,
            by_client.get(i),
            None if plan.retrieval_only else report["responses"][i],
        )
        retrieval.extend(ranks)
        if row is not None:
            local.append(row)
    selected = [r for r in retrieval if r["method"] == plan.retrieval]
    seconds = sum(r["retrieval_s"] for r in selected)
    complete = all(row["valid"] for row in local)
    query = dict(
        retrieval_s=seconds,
        query_s=seconds + (decision_s if local else 0),
        available_clients=sum(r["available"] for r in selected),
        covered_clients=sum(bool(r["hit"]) for r in selected),
        evidence_coverage=sum(bool(r["hit"]) for r in selected)
        / sum(r["available"] for r in selected)
        if any(r["available"] for r in selected)
        else None,
        participating=5,
        responding=len(packets) if local else None,
        empty_clients=sum(r["empty"] for r in selected),
        complete=complete,
    )
    if local:
        for field in (
            "query_bytes",
            "response_bytes",
            "completion_attempts",
            "completion_responses",
            "prompt_tokens",
            "completion_tokens",
            "generation_stage_s",
        ):
            values = [
                row[field]
                for row in local
                if row["completion_attempts"]
                or field not in ("prompt_tokens", "completion_tokens")
            ]
            query[field] = sum(values) if None not in values else None
        query["communication_bytes"] = query["query_bytes"] + query["response_bytes"]
        query["successful_calls"] = sum(
            bool(row["valid"] and row["completion_attempts"]) for row in local
        )
        query["failed_calls"] = query["completion_attempts"] - query["successful_calls"]
    if local and complete:
        truth = g.labels()[q.id]
        for threshold in plan.thresholds():
            if threshold == plan.min_support:
                answer, elapsed = primary, report["aggregates"][0]["aggregation_s"]
                for row in local:
                    row["contributed"] = any(
                        row["client"] in claim["sources"] for claim in answer["claims"]
                    )
            else:
                start = time.perf_counter()
                answer = aggregate(q, packets, threshold)
                elapsed = time.perf_counter() - start
            reductions.append(
                federation(q, packets, answer, truth, local, threshold, elapsed)
            )
    return dict(
        query=query, retrieval=retrieval, generation=local, aggregation=reductions
    )


def pipeline(
    base: staged.Profile,
    plan: Plan,
    groups: list[Group],
    root: Path,
    manifest: dict,
    records: dict,
    server: Callable,
    save: Callable,
    progress: Callable,
) -> None:
    pending = [
        g
        for g in groups
        if any(
            not records.get(q.id, {}).get("query", {}).get("complete")
            for q in g.queries
        )
    ]
    if not pending:
        return
    ps = profiles(base, plan, pending)
    manifest["phase"] = "retrieval"
    start = time.perf_counter()
    data = child(ps, manifest["run_id"], root, plan.methods())
    stages = data["stages"]
    manifest.update(
        stage_a_s=time.perf_counter() - start,
        encoder_load_s=data["encoder_load_s"],
        retrieval_peak_kib=max(s["peak_kib"] for s in stages.values()),
        encoder_version=next(iter(stages.values()))["version"],
    )
    for group in pending:
        group.verify()
        p = ps[group.name]
        staged.verify(
            p, manifest["run_id"], root / group.name, stages[group.name], group.queries
        )
    manifest["phase"] = "server"
    with nullcontext() if plan.retrieval_only else server():
        manifest["phase"] = "evaluation"
        for g in pending:
            for n, q in enumerate(g.queries):
                if records.get(q.id, {}).get("query", {}).get("complete"):
                    continue
                stage = stages[g.name]
                result = evaluate_one(
                    ps[g.name], plan, g, root / g.name, stage, n, manifest
                )
                result["index"] = (
                    [
                        {
                            k: r[k]
                            for k in ("client", "documents", "ingest_s", "build_s")
                        }
                        for r in stage["receipts"]
                    ]
                    if n == 0
                    else []
                )
                records[q.id] = result
                save(q.id)
                progress(g.scenario, records)
