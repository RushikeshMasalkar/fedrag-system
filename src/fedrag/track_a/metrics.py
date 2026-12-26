"""Question-clustered inference. The unit of replication is a question."""

from collections import Counter
from itertools import combinations
from statistics import mean, stdev

import numpy as np

from . import CFG, POLICIES, SEEDS, arch_b, candidate_b


def ratio(n, d):
    return {"n": n, "d": d, "value": n / d if d else None}


def total(rows, k):
    return sum(r.get(k, 0) for r in rows)


def per_job(job, n, *, arch_v2=False):
    guard_status = "guard_rejected" if arch_v2 else "guard"
    rows = job["rows"]
    routes = [r for x in rows for r in x["routes"]]
    scores = {}
    for policy in POLICIES:
        decisions = [r["policies"][policy] for r in rows]
        correct = total(decisions, "em")
        answered = total(decisions, "answered")
        scores[policy] = dict(
            em=ratio(correct, n),
            f1=ratio(total(decisions, "f1"), n),
            coverage=ratio(answered, n),
            selective=ratio(correct, answered),
            completion=ratio(total(decisions, "complete"), n),
            insufficient=ratio(
                sum(r["reason"] == "insufficient" for r in decisions), n
            ),
            conflict=ratio(total(decisions, "conflict"), n),
            support=ratio(total(decisions, "support"), answered),
            unique_sources=ratio(total(decisions, "unique_sources"), answered),
        )
    outcomes = Counter(r["status"] for r in routes)
    guard = Counter(r["original"] for r in routes if "original" in r)
    proxy = total(routes, "permitted_proxy")
    proposals = total(routes, "proposed")
    cited = total(routes, "ownership") - outcomes["empty"]
    checked = [r for r in routes if "h4" in r]
    supported = [r for r in checked if r["citation_proxy"]]
    passed = [r for r in checked if r["h4"]]
    counts = {
        k: total(routes, k)
        for k in (
            "calls",
            "raw_response",
            "structured",
            "proposed",
            "ownership",
            "span_support",
            "h4",
            "prompt_tokens",
            "completion_tokens",
            "generation_s",
            "retrieval_s",
            "request_bytes",
            "response_bytes",
        )
    }

    def feasible(name):
        return ratio(sum(total(r["routes"], name) >= 2 for r in rows), n)

    def false_blocks(key):
        return ratio(
            sum(r.get("permitted_proxy", 0) and r[key] != "approved" for r in routes),
            proxy,
        )

    return dict(
        policies=scores,
        accounted=len(rows),
        unknown_calls_max=total(rows, "reserved"),
        counts=counts,
        outcomes=dict(outcomes),
        technical_failure=ratio(
            len(routes) - outcomes["answer"] - outcomes["empty"], 5 * n
        ),
        original_guard=dict(guard),
        revised_guard=dict(Counter(r["revised"] for r in routes if "revised" in r)),
        disclosure_blocks=dict(
            Counter(
                r.get("revised_source", r.get("original_source", "other"))
                for r in routes
                if r["status"] == guard_status
            )
        ),
        verified_false_block=ratio(0, 0),
        original_false_block_proxy=false_blocks("original"),
        revised_false_block_proxy=false_blocks("revised"),
        original_blocked=ratio(
            sum(
                r.get("original") != "approved"
                for r in routes
                if r.get("ownership") and r.get("proposed")
            ),
            cited,
        ),
        revised_blocked=ratio(
            sum(
                r.get("revised") != "approved"
                for r in routes
                if r.get("ownership") and r.get("proposed")
            ),
            cited,
        ),
        required_blocks=sum(
            r["status"] == "budget"
            and r.get("proposed") == 1
            or r["status"] == guard_status
            and (
                r.get("revised_source", r.get("original_source"))
                in ("document", "chunk")
                or r.get("revised") == "redaction_or_disclosure"
            )
            for r in routes
        ),
        uncertain_title_blocks=sum(
            r.get("original_source") == "title"
            and r["status"] == guard_status
            and r.get("revised_source", "title") == "title"
            and not r.get("permitted_proxy")
            for r in routes
        ),
        raw_correct=ratio(
            sum(r.get("local_em", 0) for r in routes if not arch_v2 or r.get("ownership")),
            cited,
        ),
        client_correct=ratio(
            sum(r.get("local_em", 0) for r in routes if r["status"] == "answer"), 5 * n
        ),
        model_abstain=ratio(outcomes["empty"], 5 * n),
        citation_validity=ratio(cited, proposals),
        citation_support=ratio(total(routes, "citation_proxy"), cited),
        unsupported_proxy=ratio(cited - total(routes, "citation_proxy"), cited),
        h4_rejections=ratio(len(checked) - len(passed), len(checked)),
        h4_acceptance=ratio(len(passed), len(checked)),
        h4_false_reject_proxy=ratio(
            len(supported) - total(supported, "h4"), len(supported)
        ),
        h4_unsupported_accept_proxy=ratio(
            len(passed) - total(passed, "citation_proxy"), len(passed)
        ),
        structural=feasible("available"),
        retrieved_quorum=feasible("shown"),
        evidence_quorum=feasible("shown_support"),
        available_clients=ratio(total(routes, "available"), n),
        available_sources=ratio(
            sum(bool(total(row["routes"], "available")) for row in rows), n
        ),
        shown=ratio(total(routes, "shown"), total(routes, "available")),
        mrr=ratio(total(routes, "rr"), total(routes, "available")),
        recall={
            str(k): ratio(
                sum(0 < r.get("rank", 0) <= k for r in routes),
                total(routes, "available"),
            )
            for k in (1, 5, 10)
        },
        latency_s=ratio(total(rows, "seconds"), len(rows)),
        runtime_s=total(rows, "seconds"),
    )


def summary(values):
    return dict(
        mean=mean(values),
        sd=stdev(values) if len(values) > 1 else None,
        minimum=min(values),
        maximum=max(values),
    )


def paired(jobs, n, seeds):
    ix = np.random.default_rng(CFG["bootstrap_seed"]).integers(
        n, size=(CFG["draws"], n)
    )

    def ci(v):
        return np.quantile(v.mean(axis=0)[ix].mean(axis=1), [0.025, 0.975]).tolist()

    results = {}
    matrices = {}
    for d in ("A1", "A2"):
        for policy in POLICIES:
            key = d + " " + policy
            v = np.asarray(
                [
                    [x["policies"][policy]["em"] for x in jobs[f"{d}-{s}"]["rows"]]
                    for s in seeds
                ]
            )
            matrices[key] = v
            results[key] = dict(
                summary(v.mean(axis=1).tolist()),
                interval=ci(v),
                by_question=v.mean(axis=0).tolist(),
            )
    for a, b in combinations(matrices, 2):
        if a[:2] != b[:2] and a[3:] != b[3:]:
            continue
        delta = matrices[b] - matrices[a]
        results[b + " minus " + a] = dict(
            summary(delta.mean(axis=1).tolist()),
            interval=ci(delta),
            gains=int((delta > 0).sum()),
            losses=int((delta < 0).sum()),
            by_question=delta.mean(axis=0).tolist(),
        )
    return results


def analyze(state, final=True):
    dev = state["mode"] == "development"
    n = 20 if dev else 100
    seeds = SEEDS[:1] if dev else SEEDS
    jobs = state["jobs"]
    arch_v2 = arch_b.version(state) in (arch_b.PREVIOUS, arch_b.VERSION)
    stats = {k: per_job(j, n, arch_v2=arch_v2) for k, j in jobs.items()}
    complete = all(
        stats.get(f"{d}-{s}", {}).get("accounted") == n and jobs[f"{d}-{s}"]["finished"]
        for d in ("A1", "A2")
        for s in seeds
    )
    checks = dict(
        accounted=complete,
        real=state["kind"] == "kaggle",
        preflight=any(
            x.get("checks") == 6 and x.get("layers") == 37
            for x in state["sessions"].values()
        ),
        separation=state["dataset"]["separated"],
        privacy=not state["violations"],
        leakage=not state["leaks"],
        integrity=state["integrity"],
    )
    decision = "PENDING"
    reason = "incomplete collection"
    diffs = {}
    if complete and final:
        diffs = paired(jobs, n, seeds)
        primary = [stats[f"A2-{s}"]["policies"]["strict"] for s in seeds]
        em = [m["em"]["value"] for m in primary]
        checks.update(
            mean_em=sum(m["em"]["n"] for m in primary) / (n * len(seeds))
            >= CFG["gates"]["mean_em"],
            seed_em=min(em) >= CFG["gates"]["seed_em"],
            completion=min(m["completion"]["value"] for m in primary)
            >= CFG["gates"]["completion"],
        )
        if not dev and checks["real"]:
            decision = "PASS" if all(checks.values()) else "FAIL"
        reason = (
            "thresholds met"
            if all(checks.values())
            else ", ".join(k for k, v in checks.items() if not v)
        )
    failures: Counter[str] = Counter()
    for key, job in jobs.items():
        if not key.startswith("A2"):
            continue
        for r in job["rows"]:
            s = r["policies"]["strict"]
            statuses = {x["status"] for x in r["routes"]}
            if not s["em"]:
                failures[
                    "privacy"
                    if "guard" in statuses
                    or (
                        arch_v2
                        and any(
                            x["status"] == "guard_rejected"
                            and x.get("original")
                            and x.get("revised") != "title_unsupported"
                            for x in r["routes"]
                        )
                    )
                    else "verification"
                    if statuses.intersection({"h4_rejected", "verification_rejected"})
                    or (
                        arch_v2
                        and any(
                            x.get("revised") == "title_unsupported" for x in r["routes"]
                        )
                    )
                    else "technical"
                    if not s["complete"]
                    else "retrieval"
                    if total(r["routes"], "shown_support") < 2
                    else "generation"
                    if s["answered"] or s["reason"] == "empty"
                    else "quorum"
                ] += 1
    summary = dict(
        accounting=dict(
            study=sum(s["counts"]["calls"] for s in stats.values()),
            unknown_max=sum(s["unknown_calls_max"] for s in stats.values()),
            checks=total(state["sessions"].values(), "checks"),
            uncertain_checks_max=sum(
                {"smoke": 1, "regression": 5}.get(session.get("pending_check"), 0)
                for session in state["sessions"].values()
            ),
            planned=(200 if dev else 3000),
        ),
        stats=stats,
        paired=diffs,
        decision=dict(
            status=decision,
            checks=checks,
            reason=reason,
            primary_failures=dict(failures),
            dominant=min(failures, key=lambda k: (-failures[k], k))
            if failures
            else None,
            recommendation=(
                (
                    "Review completed development before manual lock"
                    if all(checks.values())
                    else "Review development failures before any lock"
                )
                if dev
                else "Recommend clean reference only"
                if decision == "PASS"
                else "Do not freeze"
            ),
        ),
    )
    if candidate_b.active(state):
        candidate_b.screen(state, summary, final)
    elif arch_b.active(state):
        arch_b.screen(state, summary, final)
    return summary
