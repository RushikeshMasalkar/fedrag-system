"""Trusted bounded QA harness. Only serialized envelopes enter decide()."""

import json
import math
import time
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

import torch

from .coordination import approval, decide
from .data import prepare
from .evaluation import f1, normalize
from .flower import load, rounds
from .local import Service
from .optimization import sentence, train
from .pilot import CheckedEncoder, Pilot
from .retrieval import Store, checksum
from .schema import Document, Packet, Query, Question, digest
from .snapshots import opened, refresh, verify_partition
from .training import questions


def plan(c: Pilot) -> dict:
    train_sites = math.ceil(c.fraction * c.clients)
    rounds_count = c.rounds if c.algorithm in ("fedavg", "fedprox") else 0
    steps = math.ceil(c.pairs / (c.batch * c.accumulate)) * c.epochs
    local = c.clients if c.algorithm == "local" or c.personalize else 0
    size = {
        "tiny": 65536,
        "small": 133466304,
        "base": 437955512,
        "embedding": 2383172832,
    }
    model = max(size[n] for n in c.families or [c.encoder])
    refreshes = max(1, rounds_count if c.refresh == "every" else 1) + int(c.personalize)
    if c.hotpot_source and rounds_count:
        refreshes += 1  # Separate final indexes over the pooled evaluation corpus.
    n = 1 if c.dataset == "demo" else (c.limit or 0) * (5 if c.dataset == "nq" else 1)
    calls = 0 if c.contract == "retrieval" or c.generator == "mock" else n * c.clients
    return dict(
        config=c.signature(),
        experiment=c.experiment,
        questions_max=n,
        local_calls_max=calls,
        central_calls_max=n if c.synthesis else 0,
        optimizer_steps_max=(rounds_count * train_sites + local) * steps,
        checkpoint_tensor_bytes_estimate=model * (rounds_count + refreshes * c.clients),
        record_tensor_bytes_upper_estimate=rounds_count
        * (2 * train_sites + c.clients)
        * model,
        builds=refreshes * c.clients,
    )


def site(c: Pilot, i: int) -> Pilot:
    return c.model_copy(update={"encoder": c.families[i]}) if c.families else c


def prepared(c: Pilot, raw: Path) -> dict:
    m = c.root / "manifest.json"
    if not m.exists():
        return prepare(c, raw)
    data = json.loads(m.read_text())
    if (
        data["signature"] != c.signature()
        or data["held"] != checksum(c.root / "held.json")
        or (c.root / "partition.sha256").read_text() != data["partition"]
    ):
        raise ValueError("incompatible prepared data")
    for i in range(c.clients):
        verify_partition(c, i, data["partition"])
    if c.hotpot_source:
        from .hotpot_pilot import check_inputs

        check_inputs(c, raw / "hotpot", data)
    return data


def build(c: Pilot, partition: str) -> dict:
    history = []
    local = []
    torch.manual_seed(c.seed)
    if c.algorithm in ("fedavg", "fedprox"):
        from .hotpot_pilot import fit_config

        trainer = fit_config(c) if c.hotpot_source else c
        history = rounds(trainer, c.root / "server")
        if not c.personalize and not c.hotpot_source:
            return dict(rounds=history, sites=[])
    shared = None
    for i in range(c.clients):
        current = site(c, i)
        if shared is None or current.encoder != shared.c.encoder:
            shared = CheckedEncoder(current)
        e = shared
        if history and (not c.hotpot_source or i == 0):
            if c.hotpot_source and e.version() != history[0]["before"]:
                raise ValueError("initial model mismatch")
            load(e, c.root / "server" / f"round-{c.rounds}.pt")
            if e.version() != history[-1]["after"]:
                raise ValueError("wrong global model")
        parent = e.version()
        metrics = {}
        if c.algorithm != "frozen" and not c.hotpot_source:
            verify_partition(current, i, partition)
            s = Store(c.root / str(i), current)
            try:
                torch.manual_seed(c.seed + i)
                metrics = train(
                    e, s, current.model_copy(update={"algorithm": "local"}), c.seed + i
                )
            finally:
                s.db.close()
            shared = None
        local.append(
            dict(
                training=metrics,
                **refresh(
                    current,
                    i,
                    e,
                    len(history) + int(c.algorithm != "frozen" and not c.hotpot_source),
                    parent,
                    partition,
                ),
            )
        )
    return dict(rounds=history, sites=local)


def answer_metrics(q: Question, pred: str) -> dict:
    if not q.answers:
        return dict(em=None, f1=None)
    a = normalize(pred)
    aliases = [normalize(s) for s in q.answers]
    special = [["yes"], ["no"], ["noanswer"]]
    return dict(
        em=int(bool(pred) and a in aliases),
        f1=max(
            0.0 if not pred or a != b and (a in special or b in special) else f1(a, b)
            for b in aliases
        ),
    )


def observe(s: Store, q: Question, rows: list, packet: Packet) -> dict:
    # Trusted local scorer runs only after egress has been serialized.
    docs = {}
    for key in q.gold:
        raw = s.db.execute("SELECT raw FROM docs WHERE id=?", (key,)).fetchone()
        if raw:
            docs[key] = Document.model_validate_json(raw[0])
    facts = {(key, n): sentence(docs[key], n) for key, n in q.facts if key in docs}
    cited = {h for a in packet.claims for h in a.sources}
    hits = sum(
        any(r["doc"] == d and r["text"] == t for r in rows)
        for (d, _), t in facts.items()
    )
    correct = sum(
        r["handle"] in cited
        and r["doc"] in docs
        and (
            not q.facts
            or any(r["doc"] == d and r["text"] == t for (d, _), t in facts.items())
        )
        for r in rows
    )
    out = dict(
        local_gold=len(docs),
        fact_hits=hits,
        local_facts=len(facts),
        citations=len(cited),
        relevant=correct,
    )
    for k in (1, 5, 10):
        out[f"hits{k}"] = len({r["doc"] for r in rows[:k]} & docs.keys())
    return out


def evaluate(
    c: Pilot,
    manifest: dict,
    training: dict,
    service: Service,
    report: dict,
    checkpoint: Callable,
    *,
    unavailable: tuple[int, ...] = (),
):
    held = questions(c.root / "held.json")
    roster = c.selected or list(range(c.clients))
    queries = [Query(id=f"q{j}", query=q.query) for j, q in enumerate(held)]
    packets: list[list[tuple[int, bytes]]] = [[] for _ in held]
    local: list[list[dict]] = [[] for _ in held]
    expected = (
        training["rounds"][-1]["after"]
        if training["rounds"] and not c.personalize
        else None
    )
    shared = None
    from .local import CHAIN

    report["contract_suffix"] = (
        digest(CHAIN.encode()) if c.contract == "chain.v1" else None
    )
    report.update(
        planned=len(held),
        central_calls=0,
        routes=[],
        scores=[],
        indexes=[],
        prompt=digest(service.system.encode()),
        completed=0,
    )
    for i in roster:
        if i in unavailable:
            continue
        current = site(c, i)
        if c.algorithm == "frozen" and (
            shared is None or shared.c.encoder != current.encoder
        ):
            shared = CheckedEncoder(current)
        start = time.perf_counter()
        s = opened(current, i, manifest["partition"], expected, shared)
        with closing(s.db):
            report["indexes"].append(
                dict(
                    index=s.active,
                    model=s.encoder.version(),
                    load_s=time.perf_counter() - start,
                )
            )
            for j, (q, label) in enumerate(zip(queries, held, strict=True)):
                row: dict = dict(question=j, site=i, status="failed")
                before = service.calls["completion_attempts"]
                for key in (
                    "prompt_tokens",
                    "completion_tokens",
                    "completion_responses",
                ):
                    service.calls.pop(key, None)
                try:

                    def scorer(rows, p, store=s):
                        if c.hotpot_source and len(rows) != min(c.k, len(store.rows)):
                            raise ValueError("unexpected retrieval depth")
                        row.update(observe(store, label, rows, p))

                    wire = service.respond(i, s, q, row, scorer)
                    packets[j].append((i, wire))
                    local[j].append(row)
                    row.update(
                        status="ok",
                        response_bytes=len(wire),
                        request_bytes=len(q.model_dump_json().encode()),
                    )
                except Exception as exc:
                    from .generation import RejectedPacket

                    row["status"] = (
                        "rejected" if isinstance(exc, RejectedPacket) else "failed"
                    )
                row["calls"] = service.calls["completion_attempts"] - before
                for key in (
                    "prompt_tokens",
                    "completion_tokens",
                    "completion_responses",
                ):
                    row[key] = service.calls.get(key)
                report["routes"].append(row)
                del scorer
            report["calls"] = service.calls["completion_attempts"]
            checkpoint()
        del s
    for j, (q, label) in enumerate(zip(queries, held, strict=True)):
        scores = local[j]
        result: dict = dict(question=j, complete=False)
        report["scores"].append(result)
        try:
            decision = decide(
                q,
                roster,
                packets[j],
                c.min_support,
                c.policy,
                chain=c.contract == "chain.v1",
                select=(
                    lambda options: approval(
                        service.api, c.model_alias, q, options, report
                    )
                )
                if c.synthesis
                else None,
            )
        except (ValueError, RuntimeError):
            continue
        report["completed"] += 1
        result.update(
            complete=True,
            gold=len(set(label.gold)),
            facts=len(set(label.facts)),
            sites_with_gold=sum(x["local_gold"] > 0 for x in scores),
        )
        for key in (
            "hits1",
            "hits5",
            "hits10",
            "fact_hits",
            "local_gold",
            "citations",
            "relevant",
        ):
            result[key] = sum(x[key] for x in scores)
        if c.hotpot_source:
            result["all5"] = int(result["hits5"] == result["gold"])
        if c.contract != "retrieval":
            result.update(
                answer_metrics(label, decision["answer"]),
                answered=int(not decision["abstain"]),
                conflict=int(bool(decision["conflicts"])),
                composed=int(len(decision["path"]) == 2),
            )
    report["summary"] = summarize(report["scores"])


def summarize(scores: list[dict]) -> dict:
    complete = [s for s in scores if s["complete"]]

    def rate(x, n):
        return dict(numerator=x, denominator=n, value=x / n if n else None)

    results = dict(
        completion=rate(len(complete), len(scores)),
        supporting_em=None,
        supporting_f1=None,
        joint_f1=None,
        joint_em=None,
    )
    for k in ("em", "f1", "answered", "conflict", "composed"):
        values = [s[k] for s in complete if s.get(k) is not None]
        results[k] = rate(sum(values), len(values))
    for metric, hits, total in [
        ("recall1", "hits1", "gold"),
        ("recall5", "hits5", "gold"),
        ("recall10", "hits10", "gold"),
        ("fact_recall", "fact_hits", "facts"),
        ("citation_relevance", "relevant", "citations"),
    ]:
        results[metric] = rate(
            sum(s[hits] for s in complete), sum(s[total] for s in complete)
        )
    if any("all5" in s for s in complete):
        results["all_gold_at5"] = rate(sum(s["all5"] for s in complete), len(complete))
    if complete and all(s.get("em") is not None for s in complete):
        hits = results["em"]["numerator"]
        results["em_lower"] = rate(hits, len(scores))
        results["em_upper"] = rate(hits + len(scores) - len(complete), len(scores))
    return results
