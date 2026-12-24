"""Prospective split lock and single-session execution. No answer-conditioned sampling."""

import time
from contextlib import ExitStack

from . import clean_final as final
from . import hotpot_pilot as hp
from . import phase3l_stage as stage
from . import phase3p as p
from .clean_report import gate
from .local import Service
from .phase3l_report import restore, save
from .schema import Query, words


def keys(row):
    def norm(s):
        return " ".join(words(s))

    result = {("id", row["_id"]), ("question", norm(row["question"]))}
    for title, lines in row["context"]:
        result.update({("title", norm(title)), ("body", norm(" ".join(lines)))})
    if any(not s for _, s in result):
        raise ValueError("missing identity")
    return result


def select(train, dev, study):
    prefix = study["exclude_prefix"]
    if len(train) < prefix or len(dev) < prefix:
        raise ValueError("history unavailable")
    used = set().union(*(keys(r) for r in train + dev[:prefix]))
    chosen = []
    for row in sorted(
        dev[prefix:],
        key=lambda r: hp.fingerprint([study["confirmation_seed"], r["_id"]]),
    ):
        identity = keys(row)
        if used.isdisjoint(identity):
            chosen.append(row)
            used.update(identity)
        if len(chosen) == study["confirmation_questions"]:
            return chosen
    raise ValueError("insufficient disjoint examples")


def sample(study):
    raw = stage.RAW / "hotpot"
    pins = hp.sources(raw)
    if {k: v[2] for k, v in pins.items()} != study["sources"]:
        raise ValueError("changed sources")
    train = hp.prefix(raw / pins["train"][0], study["exclude_prefix"])
    dev = hp.prefix(raw / pins["dev"][0], study["confirmation_pool"])
    if hp.fingerprint([r["_id"] for r in dev[:10]]) != study["order"]:
        raise ValueError("history mismatch")
    return select(train, dev, study)


def lock(study):
    if not study["confirm"]:
        return dict(status="not_approved")
    try:
        rows = sample(study)
        return dict(
            status="verified",
            order=hp.fingerprint([r["_id"] for r in rows]),
            identity=hp.fingerprint([sorted(keys(r)) for r in rows]),
            overlaps=0,
        )
    except (ValueError, KeyError, TypeError, IndexError, OSError, StopIteration):
        return dict(status="split_unverified")


def fresh(root, study, receipt, stack):
    rows = sample(study)
    if hp.fingerprint([sorted(keys(r)) for r in rows]) != receipt["identity"]:
        raise ValueError("changed selection")
    c = stage.config("frozen", root / "fresh")
    docs, labels, audit = hp.parse(rows, c, 20)
    if (
        audit["ids"] != receipt["order"]
        or audit["missing_support"]
        or audit["unaligned_support"]
    ):
        raise ValueError("unscorable locked split")
    queries = [Query(id=f"q{i}", query=q.query) for i, q in enumerate(labels)]
    seal = hp.fingerprint([study, receipt])
    path = root / "fresh.json"
    if path.exists():
        info = restore(path, seal)
        stage.validate_model("frozen", info["version"], study)
    else:
        owners = hp.assignment(list(docs.values()), [], c)
        m = hp.stores(c, docs, owners, [], [], labels, audit["duplicate_titles"])
        build = stage.index(c, m, study, None)
        version, sites = stage.rankings(c, m, study, "frozen", queries, build)
        info = dict(
            version=version, sites=sites, partition=m["partition"], signature=seal
        )
        save(path, info)
    groups = {"frozen": [stage.reopen(stack, c, info, info, i) for i in range(5)]}

    def label(j):
        return labels[j].model_copy(update={"answers": [rows[j]["answer"]]})

    return groups, queries, label, info


def reference_types():
    # Read only in the scorer. Missing independent annotations cannot open the gate.
    path = stage.RAW / "hotpot" / hp.PARQUET["dev"][0]
    if not path.exists():
        return {}
    import pyarrow.parquet as pq

    file = pq.ParquetFile(path)
    if "type" not in file.schema_arrow.names:
        return {}
    rows = next(
        file.iter_batches(batch_size=512, columns=["id", "type"], use_threads=False)
    )
    return {
        r["id"]: r["type"]
        for r in rows.to_pylist()
        if r["type"] in ("bridge", "comparison")
    }


def run_split(state, groups, queries, label, api, persist, split):
    study = state["plan"]
    records = state["records" if split == "development" else "fresh_records"]
    count = 10 if split == "development" else 20
    if (
        len(queries) != count
        or len(groups["frozen"]) != 5
        or any(len(r) != count for _, r in groups["frozen"])
    ):
        raise ValueError("plan mismatch")
    services = {False: Service(groups["frozen"][0][0].c, api)}
    state["phase"] = split
    if state.get("pending_question") is not None:
        if state["pending_question"] != [split, len(records)]:
            raise ValueError("incompatible checkpoint")
        records.append(dict(routes=[], scores=[], interrupted=True))
        state.pop("pending_question")
        persist()
    types = None
    for j in range(len(records), count):
        state["pending_question"] = [split, j]
        persist()
        start = time.perf_counter()
        query = Query(id=f"q{j}", query=queries[j].query)
        try:
            if set(query.model_dump()) != {"id", "query"}:
                raise AssertionError("invalid projection")
            outcome = final.decide(j, query, groups, services, study)
        except AssertionError:
            state["invariant_failure"] = True
            raise
        elapsed = time.perf_counter() - start
        # Only the trusted scorer sees labels, after both decisions are fixed.
        truth = label(j)
        if truth.query != query.query:
            state["invariant_failure"] = True
            raise ValueError("label identity mismatch")
        record = p.score(j, truth, groups, outcome, study)
        if types is None:
            types = reference_types()
        for score in record["scores"]:
            score["annotation_type"] = types.get(truth.id, "unknown")
        record["checked"] = True
        record["routes"][0]["question_seconds"] = elapsed
        records.append(record)
        state.pop("pending_question")
        persist()
        print('{"processed":%d,"questions":%d}' % (j + 1, count), flush=True)


def execute(state, root, groups, queries, label, api, persist):
    if state.get("invariant_failure"):
        raise ValueError("integrity check failed")
    state.setdefault("fresh_records", [])
    if len(state["records"]) < 10:
        run_split(state, groups, queries, label, api, persist, "development")
    decision = gate(state)
    state["confirmation"] = decision["reason"]
    if decision["advance"]:
        with ExitStack() as stack:
            try:
                sites, qs, labels, info = fresh(
                    root, state["plan"], state["retrieval"]["split"], stack
                )
            except (
                ValueError,
                KeyError,
                TypeError,
                IndexError,
                OSError,
                RuntimeError,
                StopIteration,
            ):
                state["confirmation"] = "fresh_preparation_failed"
                if state["fresh_records"] or state.get("pending_question"):
                    raise
            else:
                state["fresh_retrieval"] = info
                state["confirmation"] = "started"
                run_split(state, sites, qs, labels, api, persist, "confirmation")
                state["confirmation"] = "finished"
    state["phase"] = "finished"
    all_records = state["records"] + state["fresh_records"]
    state["status"] = (
        "complete"
        if decision["ready"]
        and all(
            r["scores"] and all(s["complete"] for s in r["scores"]) for r in all_records
        )
        and state["confirmation"] != "fresh_preparation_failed"
        else "partial"
    )
