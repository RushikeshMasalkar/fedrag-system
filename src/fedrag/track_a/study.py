"""Local index lifecycle, coordinator and trusted post-decision measurements."""

import time
import uuid
from collections import Counter
from contextlib import closing
from dataclasses import dataclass

from ..benchmark import answer_metrics
from ..coordination import Envelope, decide, normalized
from ..pilot import Pilot
from ..retrieval import Store
from ..schema import Document, Query
from . import POLICIES, seal
from . import arch_b as arch
from . import candidate_b as b
from .data import allocate
from .local import context, infer


@dataclass
class Site:
    store: Store
    ranks: list
    times: list
    policy: tuple
    lookup: dict


def settings(root):
    return Pilot(
        protocol="clean-pilot.v1",
        experiment="track-a",
        dataset="nq",
        device="cuda",
        encoder="small",
        generator="endpoint",
        disclose=True,
        min_support=2,
        k=10,
        candidates=20,
        batch=32,
        chunk=120,
        overlap=24,
        strategy="words",
        root=root,
    )


def fit_chunk(text, tokenizer):
    if len(tokenizer(text, truncation=False)["input_ids"]) <= 512:
        yield text
        return
    tokens = text.split()
    if len(tokens) < 2:
        raise ValueError("encoder token budget exceeded")
    n = len(tokens) // 2
    yield from fit_chunk(" ".join(tokens[:n]), tokenizer)
    yield from fit_chunk(" ".join(tokens[n:]), tokenizer)


def index_site(folder, c, docs, encoder, queries):
    with closing(Store(folder, c).db) as db:
        # Store opens its own DB below. Create an index for local lookup before ingestion.
        db.execute("CREATE INDEX IF NOT EXISTS local_doc ON chunks(doc)")
    store = Store(folder, c)
    try:
        store.ingest(docs)
        if c.encoder == "small":
            for r in store.db.execute("select handle,doc,text from chunks").fetchall():
                parts = list(fit_chunk(r["text"], encoder.net.tokenizer))
                if len(parts) > 1:
                    store.db.execute(
                        "delete from chunks where handle=?", (r["handle"],)
                    )
                    store.db.executemany(
                        'insert into chunks values(?,?,?,"","")',
                        [(uuid.uuid4().hex, r["doc"], x) for x in parts],
                    )
            store.db.commit()
        store.build(encoder)
        ranks = []
        times = []
        for q in queries:
            start = time.perf_counter()
            rows = store.search(q.query)[:10]
            times.append(time.perf_counter() - start)
            ranks.append([dict(r) for r in rows])
        return ranks, times, len(store.rows)
    finally:
        store.db.close()


def sites(stack, root, c, docs, queries, distribution, seed, encoder):
    owners = allocate(docs, distribution, seed)
    assignments = [{k for k, v in owners.items() if i in v} for i in range(5)]
    audit = dict(
        assignment=seal(owners),
        replication=dict(Counter(str(len(v)) for v in owners.values())),
        overlap=[[len(a & b) for a in assignments] for b in assignments],
        sites=[],
    )
    stores = []
    handles: set[str] = set()
    for i, keys in enumerate(assignments):
        folder = root / str(i)
        folder.mkdir(parents=True)
        lookup = {uuid.uuid4().hex: k for k in docs if k in keys}
        # Approval is explicit only for this pinned public dataset, never an arbitrary store.
        local = [
            Document(
                id=k,
                title=docs[v].title,
                text=docs[v].text,
                metadata={
                    "public_title": True,
                    "sensitive": docs[v].metadata.get("sensitive", False),
                },
            )
            for k, v in lookup.items()
        ]
        start = time.perf_counter()
        ranks, times, count = index_site(folder, c, local, encoder, queries)
        store = Store(folder, c)
        stack.callback(store.db.close)
        owned = {r[0] for r in store.db.execute("select handle from chunks")}
        if (
            len(owned) != count
            or handles & owned
            or any(r["handle"] not in owned for rank in ranks for r in rank)
        ):
            raise ValueError("ownership mismatch")
        handles.update(owned)
        stores.append(Site(store, ranks, times, context(store), lookup))
        audit["sites"].append(
            dict(
                documents=len(local),
                chunks=count,
                rank_s=sum(times),
                preparation_s=time.perf_counter() - start,
                index_bytes=sum(
                    (folder / f).stat().st_size
                    for f in ("local.db", "index.faiss", "index.json")
                ),
            )
        )
    return stores, audit


def decide_all(q, outputs):
    wires = [(i, r.wire) for i, r in enumerate(outputs) if r.wire is not None]
    if len(wires) != 5:
        return {}
    decisions = {rule: decide(q, list(range(5)), wires, 2, rule) for rule in POLICIES}
    # Use only authorized, serialized supporters. Never consult local scores or labels.
    packets = {
        i: Envelope.model_validate_json(wire, strict=True).packet for i, wire in wires
    }
    for d in decisions.values():
        if not d["claims"]:
            continue
        winner = d["claims"][0]
        forms = [packets[i].claims[0].value for i in sorted(winner["sources"])]
        if any(normalized(value) != d["answer"] for value in forms):
            raise AssertionError("winner mismatch")
        # Modal exact surface. Counter breaks ties by first (lowest site).
        d["comparison_key"] = d["answer"]
        winner["value"] = d["answer"] = Counter(forms).most_common(1)[0][0]
        d["variants"] = len(set(forms))
    return decisions


def measure(
    j,
    truth,
    stores,
    outputs,
    decisions,
    elapsed,
    *,
    candidate_b=False,
    arch_b=False,
):
    if candidate_b and arch_b:
        raise ValueError("select one Track A candidate")
    gold = truth.gold[0]
    routes = []
    refs = {}
    for i, (site, result) in enumerate(zip(stores, outputs, strict=True)):
        stats = result.stats.copy()
        rank = next(
            (
                k
                for k, row in enumerate(site.ranks[j], 1)
                if site.lookup[row["doc"]] == gold
            ),
            0,
        )

        def evidence(r):
            return site.lookup[r["doc"]] == gold and any(
                " " + normalized(a) + " " in " " + normalized(r["text"]) + " "
                for a in truth.answers
            )

        stats.update(
            retrieval_s=site.times[j],
            available=int(gold in site.lookup.values()),
            rank=rank,
            rr=1 / rank if rank else 0,
            provided=len(result.shown),
            shown=int(any(site.lookup[r["doc"]] == gold for r in result.shown)),
            shown_support=int(any(map(evidence, result.shown))),
        )
        if arch_b:
            stats["rr_owner"] = int(stats["rr"] > 0)
            stats.pop("is_owner", None)
            if result.trace is not None:
                ranked = site.ranks[j]
                stats["trace"] = dict(
                    result.trace,
                    retrieved=len(ranked),
                    vote_group=0,
                    vote_correct=0,
                    vote_support=0,
                    vote_pages=0,
                    reference_rank=next(
                        (k for k, row in enumerate(ranked, 1) if evidence(row)), 0
                    ),
                )
        for r in result.shown:
            refs[i, r["handle"]] = site.lookup[r["doc"]]
        if result.proposal and result.proposal["claims"]:
            claim = result.proposal["claims"][0]
            correct = answer_metrics(truth, claim["value"])["em"]
            cited = [r for r in result.shown if r["handle"] in claim["sources"]]
            proxy = int(
                correct and all(map(evidence, cited)) and stats.get("span_support", 0)
            )
            stats.update(
                local_em=correct,
                citation_proxy=proxy,
                permitted_proxy=int(
                    proxy
                    and stats.get("permission", 0)
                    and stats.get("revised") != "title_unsupported"
                ),
            )
        routes.append(stats)
    # Count only authorized votes after all policies have decided. Discard keys.
    if arch_b and any(result.trace is not None for result in outputs):
        groups: dict[str, list] = {}
        for i, result in enumerate(outputs):
            if result.wire is None:
                continue
            packet = Envelope.model_validate_json(result.wire, strict=True).packet
            for vote in packet.claims:
                groups.setdefault(normalized(vote.value), []).append(
                    (i, refs[i, vote.sources[0]])
                )
        # Insertion order is first voting site in this question, never lexical order.
        for ordinal, group in enumerate(groups.values(), 1):
            correct = sum(routes[i]["local_em"] for i, _ in group)
            pages = len({page for _, page in group})
            for i, _ in group:
                routes[i]["trace"].update(
                    vote_group=ordinal,
                    vote_correct=correct,
                    vote_support=len(group),
                    vote_pages=pages,
                )
    items = {}
    for rule in POLICIES:
        d = decisions.get(rule)
        s = items[rule] = dict(
            complete=int(bool(d)),
            em=0,
            f1=0,
            answered=0,
            support=0,
            unique_sources=0,
            conflict=0,
            reason="incomplete",
        )
        if not d:
            continue
        claims = d["claims"]
        if claims:
            support = claims[0]["sources"]
            s.update(
                answer_metrics(truth, d["answer"]),
                comparison_em=answer_metrics(truth, d["comparison_key"])["em"],
                comparison_f1=answer_metrics(truth, d["comparison_key"])["f1"],
                variants=d["variants"],
                answered=1,
                reason="answered",
                support=len(support),
                unique_sources=len(
                    {refs[i, h] for i, hs in support.items() for h in hs}
                ),
            )
        else:
            s["reason"] = (
                "conflict"
                if d["conflicts"]
                else "insufficient"
                if any(r["status"] == "answer" for r in routes)
                else "empty"
            )
        s["conflict"] = int(bool(d["conflicts"]))
    extra = {}
    if candidate_b:
        extra["agreement"] = b.diagnostics(outputs, routes, refs)
        for rule, item in items.items():
            if item["answered"]:
                chosen = decisions[rule]
                item["surface_site"] = min(
                    i
                    for i in chosen["claims"][0]["sources"]
                    if Envelope.model_validate_json(outputs[i].wire, strict=True)
                    .packet.claims[0]
                    .value
                    == chosen["answer"]
                )
                for metric in ("em", "f1"):
                    item[metric + "_changed"] = int(
                        item[metric] != item["comparison_" + metric]
                    )
    elif arch_b:
        extra["arch_b"] = arch.summarize_routes(routes)
    return dict(
        **extra,
        question=j,
        routes=routes,
        policies=items,
        seconds=elapsed + sum(r["retrieval_s"] for r in routes),
    )


def question(
    api,
    stores,
    query,
    j,
    label,
    *,
    candidate_b=False,
    arch_b=False,
    diagnostics=False,
    aliases=False,
):
    if candidate_b and arch_b:
        raise ValueError("select one Track A candidate")
    q = Query(id=f"q{j}", query=query.query)
    start = time.perf_counter()
    outputs = [
        infer(
            api,
            q,
            s.store,
            i,
            s.ranks[j],
            s.policy,
            candidate_b=candidate_b,
            arch_b=arch_b,
            diagnostics=diagnostics,
            aliases=aliases,
        )
        for i, s in enumerate(stores)
    ]
    decisions = decide_all(q, outputs)
    truth = label(j)
    if truth.query != q.query:
        raise AssertionError("label mismatch")
    return measure(
        j,
        truth,
        stores,
        outputs,
        decisions,
        time.perf_counter() - start,
        candidate_b=candidate_b,
        arch_b=arch_b,
    )
