"""Phase 3I denominators and resource accounting. Operates on public metrics only."""

from collections import Counter

from .reporting import ratio
from .scenarios import hashed
from .study import Study


def total(rows: list[dict], field: str):
    values = [r.get(field) for r in rows]
    return None if None in values else sum(values)


def rates(rows: list[dict], fields: str) -> dict:
    out = {}
    for key in fields.split():
        vals = [r[key] for r in rows if r.get(key) is not None]
        out.update(
            {
                key: ratio(sum(vals), len(vals)),
                key + "_sum": sum(vals),
                key + "_n": len(vals),
            }
        )
    return out


def verification(rows: list[dict], before: dict) -> dict:
    answers = [r for r in rows if before[r["event_id"]].get("answered")]
    supported = [r for r in answers if before[r["event_id"]]["claim_supported"]]
    removed = sum(r["abstain"] for r in answers)
    lost = sum(r["abstain"] for r in supported)
    rejected = removed - lost
    good, bad = len(supported), len(answers) - len(supported)
    out = dict(
        unsupported_removed=rejected,
        supported_preserved=good - lost,
        supported_rejected=lost,
        unsupported_retained=bad - rejected,
        net_supported_change=-lost,
        **rates(rows, "verifier_s"),
    )
    for field, x, n in [
        ("rejection_recall", rejected, bad),
        ("preservation", good - lost, good),
        ("verification_precision", rejected, removed),
        ("false_rejection", lost, good),
        ("false_acceptance", bad - rejected, bad),
    ]:
        out.update({field: ratio(x, n), field + "_sum": x, field + "_n": n})
    return out


def accounting(study: Study, tables: dict, manifest: dict) -> dict:
    local = tables["generation"]
    for r in local:
        arm = r["arm"]
        origin = study.mapping.get(arm, arm)
        r.update(
            origin=origin,
            inherited=origin != arm,
            observation_id=hashed([r["event_id"], arm]),
            contract=manifest["contracts"][arm]["contract"],
            verification_stage="pre_verification_failure"
            if r["failure"]
            else "local_replay"
            if origin != arm
            else "guard_approved",
        )
    originals = [r for r in local if not r["inherited"]]
    calls = [r for r in originals if r["completion_attempts"]]
    before = {r["event_id"]: r for r in originals}
    derived = [r for r in local if r["inherited"]]
    if len(before) != len(originals) or any(
        r["failure"] != before[r["event_id"]]["failure"] for r in derived
    ):
        raise ValueError("Broken event linkage")
    for label, routes in [("original", originals), ("inherited", derived)]:
        counts = Counter(
            (r["failure"], r["egress_reason"], r.get("source_type"))
            for r in routes
            if r["failure"]
        )
        for (failure, reason, source), n in counts.items():
            tables["rejection"].append(
                dict(
                    route=label,
                    failure=failure,
                    egress_reason=reason,
                    source_type=source,
                    count=n,
                )
            )
    decisions = tables["aggregation"]
    for r in decisions:
        unanimous = r["support"] == 5
        r.update(
            unsupported_unanimous=unanimous and r["accepted_without_support"],
            correct_consensus=r["answered"] and r["selective_correct"],
            incorrect_consensus=r["answered"] and not r["selective_correct"],
        )
    complete = {
        a: {r["query_id"] for r in tables["query"] if r["arm"] == a and r["complete"]}
        for a in study.plans
    }
    common = set.intersection(*complete.values())
    for a, qids in complete.items():
        rows = [r for r in local if r["arm"] == a]
        planned = len(study.allowed)
        finished = len(qids)
        recorded = len(rows) // 5
        approved = sum(r["valid"] for r in rows)
        for scope, keys in [("complete", qids), ("matched", common)]:
            subset = [r for r in rows if r["query_id"] in keys]
            tables["local"].append(
                dict(
                    arm=a,
                    scope=scope,
                    questions=len(keys),
                    **rates(
                        subset,
                        "answered local_em local_f1 unsupported claim_supported correct_abstain incorrect_abstain citation_valid citation_coverage citation_relevance shown_hit structured",
                    ),
                )
            )
            if a in study.mapping:
                tables["verification"].append(
                    dict(
                        arm=a,
                        origin=study.mapping[a],
                        scope=scope,
                        **verification(subset, before),
                    )
                )
        for policy in ("strict", "majority", "supermajority"):
            outcomes = [r for r in decisions if r["arm"] == a and r["policy"] == policy]
            ok = sum(r["policy_specific_ok"] for r in outcomes)
            unsafe = sum(r["accepted_without_support"] for r in outcomes)
            tables["planned"].append(
                dict(
                    arm=a,
                    policy=policy,
                    planned=planned,
                    complete=finished,
                    failed=recorded - finished,
                    pending=planned - recorded,
                    approved=approved,
                    recorded_routes=len(rows),
                    approval_rate=ratio(approved, len(rows)),
                    compliant=ok,
                    compliant_per_planned=ratio(ok, planned),
                    known_unsupported=unsafe,
                    unknown=planned - finished,
                    risk_lower=ratio(unsafe, planned),
                    risk_upper=ratio(unsafe + planned - finished, planned),
                )
            )
            for scope, ids in [("complete", qids), ("matched", common)]:
                eligible = [r for r in outcomes if r["query_id"] in ids]
                votes = Counter(r["support"] for r in eligible)
                tables["consensus"].append(
                    dict(
                        arm=a,
                        scope=scope,
                        policy=policy,
                        **rates(
                            eligible,
                            "em answered selective_correct policy_specific_ok unsupported accepted_without_support unsupported_unanimous correct_consensus incorrect_consensus",
                        ),
                        **{f"support_{n}": votes[n] for n in range(6)},
                    )
                )
    # All arms reuse a single retrieval pass. Take one recorded copy per route.
    ranks = {(r["query_id"], r["client"]): r for r in tables["retrieval"]}
    unrecorded = manifest["actual_calls"] - len(calls)
    if unrecorded < 0:
        raise ValueError("Invalid call accounting")
    return dict(
        prior_calls=manifest.get("prior_calls", 0),
        new_calls=manifest["actual_calls"] - manifest.get("prior_calls", 0),
        unrecorded_calls=unrecorded,
        original_routes=len(originals),
        derived_routes=len(derived),
        unique_failures=sum(not r["valid"] for r in originals),
        inherited_failures=sum(not r["valid"] for r in derived),
        unique_egress_failures=sum(bool(r["egress_reason"]) for r in originals),
        inherited_egress_failures=sum(bool(r["egress_reason"]) for r in derived),
        approved_packets=sum(r["valid"] for r in originals),
        **rates(originals, "structured citation_valid"),
        approved_rate=ratio(sum(r["valid"] for r in originals), len(originals)),
        **{
            key: None if unrecorded else total(calls, key)
            for key in ("prompt_tokens", "completion_tokens", "completion_s")
        },
        retrieval_peak_kib=manifest.get("retrieval_peak_kib"),
        retrieval_s=total(list(ranks.values()), "retrieval_s"),
        verification_s=sum(r["verifier_s"] or 0 for r in derived),
        aggregation_s=total(decisions, "aggregation_s"),
        decisions=len(decisions),
        policy_replays=sum(r["policy"] != "strict" for r in decisions),
        original_communication_bytes=sum(
            r["query_bytes"] + r["response_bytes"] for r in originals
        ),
    )
