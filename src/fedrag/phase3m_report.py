"""Numeric Phase 3M receipts. Policy replays never multiply call costs."""

from collections import Counter

from .phase3l_report import rate, total


def accuracy(rows, planned):
    n = len(rows)
    return dict(
        completion=rate(n, planned),
        coverage=rate(total(rows, "answered"), n),
        selective_em=rate(total(rows, "em"), total(rows, "answered")),
        em=rate(total(rows, "em"), n),
        f1=rate(total(rows, "f1"), n),
    )


def local(rows, planned):
    valid = [r for r in rows if r["status"] == "ok"]
    return dict(
        **accuracy(valid, planned),
        proxy_exact=rate(total(valid, "proxy_supported"), len(valid)),
        filtered=rate(total(valid, "filtered"), total(valid, "before_claims")),
    )


def paired(by_arm, planned):
    rows = []
    for a, b in (("M0", "M0_H4"), ("M1", "M1_H4"), ("M0", "M1"), ("M0_H4", "M1_H4")):
        if b not in by_arm:
            continue
        common = by_arm[a].keys() & by_arm[b].keys()
        for field in ("answered", "em", "f1", "selective_em"):
            ids = [
                j
                for j in sorted(common)
                if field != "selective_em"
                or (by_arm[a][j]["answered"] and by_arm[b][j]["answered"])
            ]
            key = "em" if field == "selective_em" else field
            n = len(ids)
            left, right = [
                sum(by_arm[arm][j][key] for j in ids) / n if n else None
                for arm in (a, b)
            ]
            rows.append(
                dict(
                    left=a,
                    right=b,
                    metric=field,
                    n=n,
                    missing=planned - n,
                    complete_pairs=len(common),
                    missing_technical=planned - len(common),
                    left_mean=left,
                    right_mean=right,
                    difference=right - left if n else None,
                )
            )
    return rows


def summarize(state):
    p = state["plan"]
    scores = [r for item in state["records"] for r in item["scores"]]
    routes = [r for item in state["records"] for r in item["routes"]]
    primary = [
        r for r in scores if r["policy"] in ("strict", "local") and r["complete"]
    ]
    complete = {
        a: {r["question"]: r for r in primary if r["arm"] == a} for a in p["arms"]
    }
    enabled = [
        a for a in complete if not state.get("public_disabled") or a.startswith("M0")
    ]
    common = set.intersection(*(set(complete[a]) for a in enabled))
    out = {}
    for arm in p["arms"]:
        public = arm.startswith("M1")
        rows = [r for r in routes if r["arm"] == arm]
        if any(
            r["calls"] not in (0, 1) or (r["calls"] and "replay" in p["arms"][arm])
            for r in rows
        ):
            raise ValueError("invalid call accounting")
        info = out[arm] = {}
        info["cost"] = {
            key: total(rows, key)
            for key in (
                "calls",
                "prompt_tokens",
                "completion_tokens",
                "generation_s",
                "completion_s",
                "request_bytes",
                "response_bytes",
            )
        }
        info["cost"]["missing_usage"] = sum(
            r["calls"]
            and (r.get("prompt_tokens") is None or r.get("completion_tokens") is None)
            for r in rows
        )
        info["failures"] = dict(
            Counter(r["failure"] for r in rows if r["status"] != "ok")
        )
        info["guard_sources"] = dict(
            Counter(r["source_type"] for r in rows if "source_type" in r)
        )
        for group, count in {"all": p["questions"], **state["placement"]}.items():
            selected = [r for r in rows if group == "all" or r["placement"] == group]
            size = 1 if public else 5
            matched = [r for r in selected if r["question"] in common]
            block = info[group] = dict(
                local=local(selected, count * size),
                matched_local=local(matched, len(matched)),
            )
            for policy in ["local"] if public else p["policies"]:
                subset = [
                    r
                    for r in scores
                    if r["arm"] == arm
                    and r["policy"] == policy
                    and (group == "all" or r["placement"] == group)
                ]
                good = [r for r in subset if r["complete"]]
                known = [r for r in subset if "union_all" in r]
                summary = block["response" if public else policy] = accuracy(
                    good, count
                )
                summary.update(
                    union_all=rate(total(known, "union_all"), len(known)),
                    single_prompt_all=rate(
                        total(known, "single_prompt_all"), len(known)
                    ),
                )
                if not public:
                    for key in ("conflict", "insufficient", "no_votes"):
                        summary[key] = rate(total(good, key), len(good))
    return out, paired(complete, p["questions"]), routes, scores


def report(meta, scores):
    if (
        meta["check_calls"] > 6
        or meta["check_calls"] + meta["study_calls"] > meta["plan"]["max_total_calls"]
    ):
        raise ValueError("call cap exceeded")
    # The server command is not a diagnostic field.
    meta["attempts"] = [
        {k: v for k, v in a.items() if type(v) in (int, float, bool)}
        for a in meta["attempts"]
    ]
    meta["recorded_questions"] -= len(meta.get("interrupted", []))
    md = [
        "# Phase 3M · HotpotQA development diagnostic",
        meta["status"],
        "Yang et al. (2018), https://hotpotqa.github.io/ · CC BY-SA 4.0",
        "M0_H4 strict is primary. Response denotes a single public generation. Replay costs zero additional calls. Pairs use right minus left. Selective pairs require both answered.",
        f"Recorded {meta['recorded_questions']}/10. Study calls {meta['study_calls']}, checks {meta['check_calls']}. Unknown attempts {meta['unknown_calls']}. Counts are lower bounds after interruption.",
    ]
    if meta.get("public_disabled") or not meta["plan"]["public"]:
        md.append(
            "Public comparison disabled. " + meta.get("public_disabled", "M0-only plan")
        )
    md.append(
        "| Arm | Rule | Complete | Coverage | Selective EM | EM | F1 sum / n | All in union | All in one |\n|---|---|---|---|---|---|---|---|---|"
    )
    for arm, summary in meta["summary"].items():
        for rule in ("strict", "majority", "supermajority", "response"):
            if rule in summary["all"]:
                m = summary["all"][rule]
                vals = [
                    m[k]
                    for k in (
                        "completion",
                        "coverage",
                        "selective_em",
                        "em",
                        "f1",
                        "union_all",
                        "single_prompt_all",
                    )
                ]
                md[-1] += (
                    f"\n| {arm} | {rule} | "
                    + " | ".join(
                        f"{v['numerator']:.4g}/{v['denominator']}"
                        if v["denominator"]
                        else "—"
                        for v in vals
                    )
                    + " |"
                )
    md.append(
        "| Q | Placement | Arm | Complete | Union / facts | One prompt | Exact | Proxy exact | Largest vote |\n|---|---|---|---|---|---|---|---|---|"
    )
    for r in scores:
        if r["policy"] in ("strict", "local") and "facts" in r:
            md[-1] += (
                f"\n| {r['question']} | {r['placement']} | {r['arm']} | {r['complete']} | {r['union_facts']}/{r['facts']} | {r['single_prompt_all']} | {r.get('exact_sites', r.get('em', '—'))} | {r.get('proxy_exact_sites', r.get('proxy_exact', '—'))} | {r.get('agreeing_votes', '—')} |"
            )
    md.append(
        "Fact availability includes observed prompts on incomplete questions. Local counts use valid routes. See manifest for matched routes, placement, failures and resources. Guard failures are missing. Lexical agreement and annotation proxies cannot establish entailment. Public ranking, guard scope, context and voting all change. Small reused sample, no causal or security conclusion."
    )
    return md
