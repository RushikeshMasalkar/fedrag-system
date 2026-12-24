"""Retrospective route strata for row-selection.v1."""

from collections import Counter

from . import phase3o_report as old
from .phase3l_report import rate, total


def breakdown(rows):
    return dict(
        routes=len(rows),
        outcomes=old.counts(rows, "outcome"),
        failures_by_site_slot=dict(
            Counter(
                f"{r['site']}/{r.get('slot', 'batch')}/{r['failure']}"
                for r in rows
                if "failure" in r
            )
        ),
        dispatch=old.counts(rows, "dispatch"),
        nonempty=sum(r.get("claims", r.get("proposed", 0)) > 0 for r in rows),
        calls=total(rows, "calls"),
    )


def summarize(state):
    summary, pairs, routes, scores = old.summarize(state)
    plans = [r for r in routes if r["arm"] == "planner"]
    summary["planner"]["valid"] = rate(
        sum(r["status"] == "ok" for r in plans), len(plans)
    )
    summary["planner"]["operations"] = old.counts(plans, "operation")
    for arm in ("shared", "O0", "O1"):
        rows = [r for r in routes if r["arm"] == arm]
        block = summary[arm]
        block.update(breakdown(rows))
        block["by_shown_annotation"] = {
            key: breakdown([r for r in rows if bool(r["shown_facts"]) == flag])
            for key, flag in (("shown", True), ("none", False))
        }
        if arm == "shared":
            continue
        for policy in ("compose", "two_per_link"):
            valid = [
                r
                for r in scores
                if r["arm"] == arm and r["policy"] == policy and r["complete"]
            ]
            block[policy]["correct_grounded_proxy"] = rate(
                sum(
                    bool(
                        r["em"]
                        and r["answered"]
                        and r["distinct_sites"] >= 2
                        and r["both_links_proxy"]
                        and r["all_cited"]
                    )
                    for r in valid
                ),
                len(valid),
            )
    summary["O1"]["planner_blocked_routes"] = 5 * sum(
        r["status"] != "ok" for r in plans
    )
    return summary, pairs, routes, scores


def report(meta, scores):
    if not any(r.get("answered") for r in scores):
        meta["status"] = "partial"
    md = old.report(meta, scores)
    md[0] = "# Phase 3P · HotpotQA row selection"
    s = meta["summary"]
    valid = s["planner"]["valid"]
    md.extend(
        [
            f"Valid plans {valid['numerator']}/{valid['denominator']}. Shared outcomes {s['shared']['outcomes']}.",
            f"O1 calls {s['O1']['calls']}. Dispatch {s['O1']['dispatch']}.",
            "A dash means unavailable. Grounding proxy requires EM, distinct sites, both links hitting annotations and all annotated facts cited. See manifest for strata and failures by site and slot.",
        ]
    )
    for arm in ("O0", "O1"):
        proxy = s[arm]["compose"]["correct_grounded_proxy"]
        md.append(
            f"{arm} nonempty approvals {s[arm]['nonempty']}/{s[arm]['routes']}. Correct grounded proxy {proxy['numerator']}/{proxy['denominator']}."
        )
    return md
