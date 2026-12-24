"""Numeric and categorical receipts for the shared extraction comparison."""

from .phase3n_report import (
    COSTS,
    compare,
    counts,
    paired_metrics,
    rate,
    summarize_rule,
    total,
)


def summarize(state):
    routes = [r for item in state["records"] for r in item["routes"]]
    scores = [r for item in state["records"] for r in item["scores"]]
    if len({(r["question"], r["arm"], r["site"]) for r in routes}) != len(routes):
        raise ValueError("duplicate route")
    arms = ("O0", "O1")
    rules = ("compose", "two_per_link")
    for j in range(10):
        if not any(r["question"] == j for r in scores):
            scores.extend(
                dict(
                    question=j,
                    arm=a,
                    policy=k,
                    complete=False,
                    reason="interrupted"
                    if j in state.get("interrupted", [])
                    else "pending",
                )
                for a in arms
                for k in rules
            )
    pairs = compare(scores, 10, tuple((a, "compose") for a in arms))
    for pair in pairs:
        rows = [
            r
            for r in routes
            if r["arm"] == "shared" and r["question"] == pair["question"]
        ]
        if len(rows) == 5 and all("A" in r for r in rows):
            a, b = [{r["site"] for r in rows if r[k]} for k in ("A", "B")]
            pair.update(
                a_sites=len(a),
                b_sites=len(b),
                eligible=int(bool(a and b and len(a | b) >= 2)),
                two_possible=int(min(len(a), len(b)) >= 2),
            )
    out = dict(paired=paired_metrics(pairs))
    for k in ("eligible", "two_possible"):
        out[k] = rate(total(pairs, k), sum(k in r for r in pairs))
    for arm, cap in (("planner", 10), ("shared", 50), ("O0", 0), ("O1", 50)):
        rows = [r for r in routes if r["arm"] == arm]
        if total(rows, "calls") > cap or any(r["calls"] not in (0, 1) for r in rows):
            raise ValueError("call cap exceeded")
        block = out[arm] = dict(
            cost={k: total(rows, k) for k in COSTS},
            failures=counts(rows, "failure"),
            guard=counts(rows, "source_type"),
            missing_usage=sum(
                r["calls"]
                and (
                    r.get("completion_tokens") is None or r.get("prompt_tokens") is None
                )
                for r in rows
            ),
            uncertain=total(rows, "uncertain"),
            negative=total(rows, "negative"),
            empty=total(rows, "empty"),
            proxy=rate(total(rows, "proxy_cited_claims"), total(rows, "claims")),
        )
        if arm in arms:
            for rule in rules:
                subset = [r for r in scores if r["arm"] == arm and r["policy"] == rule]
                block[rule] = summarize_rule(subset, 10)
                for group, count in state["placement"].items():
                    block[rule][group] = summarize_rule(
                        [r for r in subset if r.get("placement") == group], count
                    )
    return out, pairs, routes, scores


def report(meta, scores):
    if meta["study_calls"] > 110 or meta["check_calls"] > 6:
        raise ValueError("call cap exceeded")
    meta["attempts"] = [
        {k: v for k, v in a.items() if type(v) in (int, float, bool)}
        for a in meta["attempts"]
    ]
    meta["recorded_questions"] -= len(meta.get("interrupted", []))
    s = meta["summary"]
    md = [
        "# Phase 3O · HotpotQA development",
        meta["status"],
        "Yang et al. (2018), CC BY-SA 4.0. O0 matched literal replay and O1 experimental local judgment on shared proposals.",
        f"Matched {s['paired']['matched']}/10. Missing {s['paired']['missing']}. Unknown calls {meta['unknown_calls']}.",
        "| Arm | Rule | Complete | Coverage | EM | Mean F1 | Selective EM | Abstentions | Wrong paths |\n|---|---|---|---|---|---|---|---|---|",
    ]
    for arm in ("O0", "O1"):
        for rule in ("compose", "two_per_link"):
            m = s[arm][rule]
            cells = [
                f"{m[k]['numerator']:.3g}/{m[k]['denominator']}"
                if m[k]["denominator"]
                else "—"
                for k in ("completion", "coverage", "em", "f1", "selective_em")
            ]
            md[-1] += (
                f"\n| {arm} | {rule} | "
                + " | ".join(cells)
                + f" | {m['abstentions']} | {m['incorrect_accepted']} |"
            )
    md.append(
        "See manifest for bounds, calls, exact eligibility and proxies. Failed routes are missing. Model judgment and annotation overlap cannot establish entailment."
    )
    return md
