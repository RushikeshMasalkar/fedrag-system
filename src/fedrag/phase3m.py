"""Prospective HotpotQA diagnostic. Public inputs never come from a site."""

from collections import Counter
from pathlib import Path

import yaml

from . import hotpot_pilot as hp
from . import phase3l as base
from . import phase3l_stage as stage
from .coordination import Envelope, normalized
from .data import oid
from .local import Service
from .schema import Document, Query

OUTPUT = "FedRAG_Phase3M_results.zip"


def plan(public=True):
    p = stage.plan()
    profile = yaml.safe_load(Path("configs/pilot/phase3m.yaml").read_text())
    if p.pop("signature") != profile["parent_plan"]:
        raise ValueError("changed parent plan")
    p.update(profile)
    p["configs"].pop("fedprox")
    for key in ("trained", "checkpoint"):
        p["reference"].pop(key)
    if not public:
        del p["arms"]["M1"], p["arms"]["M1_H4"]
    p.update(
        public=public,
        sources={k: v[2] for k, v in hp.PARQUET.items()},
        max_study_calls=60 if public else 50,
        max_total_calls=66 if public else 56,
    )
    return dict(p, signature=hp.fingerprint(p))


def check_data(m, p):
    a = m["audit"]
    if (
        a["order"] != p["order"]
        or {k: v["sha256"] for k, v in a["files"].items()} != p["sources"]
    ):
        raise ValueError("changed sources")


def public_config(root):
    return stage.config("frozen", root).model_copy(
        update=dict(root=root / "public", clients=1)
    )


def public_stage(root, p):
    """Read only the approved public prefixes into a fresh, single-store workspace."""
    raw = stage.RAW / "hotpot"
    pins = hp.sources(raw)
    if {k: v[2] for k, v in pins.items()} != p["sources"]:
        raise ValueError("changed sources")
    c = public_config(root)
    c.root.mkdir(mode=0o700, exist_ok=False)
    docs = {}
    ids = []
    queries = []
    for split in ("train", "dev"):
        for row in hp.prefix(raw / pins[split][0]):
            for title, lines in row["context"]:
                key = oid(title)
                docs[key] = Document(
                    id=key,
                    title=title,
                    text="\n\n".join(" ".join(s.split()) for s in lines),
                    metadata={"sentences": lines},
                )
            if split == "dev":
                ids.append(row["_id"])
                queries.append(
                    Query(id=f"q{len(queries)}", query=row["question"].strip())
                )
    if len(docs) != p["documents"] or hp.fingerprint(ids) != p["order"]:
        raise ValueError("public sample mismatch")
    m = hp.stores(c, docs, dict.fromkeys(docs, 0), [], [], [], 0)
    if m["corpus"] != p["reference"]["corpus"] or c.algorithm != "frozen":
        raise ValueError("public corpus mismatch")
    build = stage.index(c, m, p, None)
    version, sites = stage.rankings(c, m, p, "frozen", queries, build)
    return dict(
        version=version, sites=sites, partition=m["partition"], corpus=m["corpus"]
    )


def prepare(root, p):
    check_data(stage.data(stage.config("frozen", root), p), p)
    handoff = stage.stage(root, p)
    if p["public"]:
        try:
            handoff["public"] = public_stage(root, p)
        except (ValueError, OSError, RuntimeError, KeyError):
            handoff["public_disabled"] = "public_preparation_failed"
    return handoff


def open_public(stack, root, p, handoff, state):
    receipt = handoff.get("public")
    if not receipt or state.get("public_disabled"):
        state["public_disabled"] = handoff.get(
            "public_disabled", "public_verification_failed"
        )
        return None
    try:
        stage.validate_model("frozen", receipt["version"], p)
        if (
            receipt["corpus"] != p["reference"]["corpus"]
            or (root / "public").is_symlink()
        ):
            raise ValueError("public receipt mismatch")
        store, ranks = stage.reopen(stack, public_config(root), receipt, receipt, 0)
        if len(ranks) != p["questions"]:
            raise ValueError("public ranking mismatch")
        return store, ranks
    except (ValueError, OSError, RuntimeError, KeyError):
        state["public_disabled"] = "public_verification_failed"
        return None


def inputs(c, p):
    """Project the query first. Defer answer loading to the trusted scoring callback."""
    queries = [
        Query(id=f"q{j}", query=x.query)
        for j, x in enumerate(stage.questions(c.root / "held.json"))
    ]
    labels = None

    def label(j):
        nonlocal labels
        if labels is None:
            labels = stage.labels(c, p)
        return labels[j]

    return queries, label


def decide(j, q: Query, groups, services, p):
    """Finish both decisions before the scorer gets access to the question label."""

    def generate(key, i, store, rankings, engines):
        arms = {a: v for a, v in p["arms"].items() if v["encoder"] == key}
        return base.infer(q, i, store, rankings[j], engines, arms, diagnostics=True)

    local = [
        generate("frozen", i, s, r, services)
        for i, (s, r) in enumerate(groups["frozen"])
    ]
    decisions = {}
    for arm in ("M0", "M0_H4"):
        wires = [
            (i, o[arm].wire) for i, o in enumerate(local) if o[arm].wire is not None
        ]
        decisions[arm] = base.coordinate(q, wires, p["policies"], False)
    public = {}
    if "public" in groups:
        store, ranks = groups["public"]
        public = generate(
            "public", 0, store, ranks, {False: Service(store.c, services[False].api)}
        )
    return local, decisions, public


def evidence(rows, n):
    # Assignment is exclusive. Each annotated (document, sentence) has one owner.
    union = sum(r["shown_facts"] for r in rows)
    return dict(
        facts=n,
        union_facts=union,
        union_all=int(union == n),
        single_prompt_all=int(any(r["shown_facts"] == n for r in rows)),
        valid_local=sum(r["status"] == "ok" for r in rows),
    )


def agreement(outcomes, rows):
    votes, exact = Counter(), Counter()
    for o, r in zip(outcomes, rows, strict=True):
        if o.wire and r["answered"]:
            key = normalized(
                base.answers(Envelope.model_validate_json(o.wire).packet)[0]
            )
            votes[key] += 1
            exact[key] += r["em"]
    return dict(
        exact_sites=sum(exact.values()),
        proxy_exact_sites=sum(r.get("supported", 0) for r in rows),
        voting_sites=sum(votes.values()),
        agreeing_votes=max(votes.values(), default=0),
        agreeing_exact_votes=max(exact.values(), default=0),
    )


def score(j, label, groups, results, p):
    local, decisions, public = results
    routes, scores = [], []
    n = len(set(label.facts))
    stores = [s for s, _ in groups["frozen"]]
    for arm, d in decisions.items():
        outcomes = [o[arm] for o in local]
        rows, records = base.score_question(j, label, arm, outcomes, d, stores)
        flow = evidence(rows, n) | agreement(outcomes, rows)
        for record in records:
            record.update(flow)
        routes.extend(rows)
        scores.extend(records)
    placement = routes[0]["placement"]
    if p["public"]:
        for arm in ("M1", "M1_H4"):
            record = dict(
                arm=arm, question=j, policy="local", placement=placement, complete=False
            )
            scores.append(record)
            if arm not in public:
                record["disabled"] = True
                continue
            o = public[arm]
            row, _, _ = base.local_score(groups["public"][0], label, o)
            row.update(site="public", question=j, placement=placement)
            routes.append(row)
            record.update(evidence([row], n))
            if o.wire is not None:
                record.update(
                    complete=True,
                    answered=row["answered"],
                    abstained=1 - row["answered"],
                    em=row["em"],
                    f1=row["f1"],
                    proxy_exact=row["supported"],
                )
    for row in routes:
        for field in (
            "supported",
            "before_supported",
            "unsupported_claims",
            "before_unsupported_claims",
        ):
            if field in row:
                row["proxy_" + field] = row.pop(field)
    for record in scores:
        if "unsupported" in record:
            record["proxy_unsupported"] = record.pop("unsupported")
    return dict(routes=routes, scores=scores)
