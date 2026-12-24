"""Only fixed categories, counters and public provenance enter the 3N receipt."""

from collections import Counter

from .phase3l_report import rate, total
from .phase3m_report import accuracy

RULES = {
    "N0": ("strict", "majority", "supermajority"),
    "N0_H4": ("strict", "majority", "supermajority"),
    "N1": ("compose", "two_per_link"),
}
COSTS = (
    "calls",
    "generation_s",
    "prompt_tokens",
    "completion_tokens",
    "request_bytes",
    "response_bytes",
)


def counts(rows, key):
    return dict(Counter(r[key] for r in rows if key in r))


def summarize_rule(rows, planned):
    good = [r for r in rows if r["complete"]]
    available = [r for r in rows if "union_all" in r]
    answered = [r for r in good if r["answered"]]
    result = accuracy(good, planned)
    result.update(
        missing=planned - len(good),
        abstentions=total(good, "abstained"),
        reasons=counts(rows, "reason"),
        conflicts=total(good, "conflict"),
        union_all=rate(total(available, "union_all"), len(available)),
        single_prompt_all=rate(total(available, "single_prompt_all"), len(available)),
        shown_facts=rate(total(available, "union_facts"), total(available, "facts")),
    )
    for field in ("em", "f1", "answered"):
        value = total(good, field)
        result[field + "_bounds"] = (
            [value / planned, (value + planned - len(good)) / planned]
            if planned
            else None
        )
    if rows and rows[0]["arm"] in ("N1", "O0", "O1"):
        result.update(
            accepted_two_sites=sum(r["distinct_sites"] >= 2 for r in answered),
            incorrect_accepted=total(answered, "wrong_composition"),
        )
        for key in ("link_a_proxy", "link_b_proxy", "both_links_proxy", "all_cited"):
            result[key] = rate(total(answered, key), len(answered))
    else:
        for key in ("insufficient", "no_votes", "proxy_unsupported"):
            result[key] = total(good, key)
    return result


def compare(scores, n, rules=(("N0_H4", "strict"), ("N1", "compose"))):
    left, right = [
        {r["question"]: r for r in scores if r["arm"] == arm and r["policy"] == policy}
        for arm, policy in rules
    ]
    pairs = []
    for j in range(n):
        a, b = left[j], right[j]
        common = a["complete"] and b["complete"]
        row = dict(
            question=j,
            placement=a.get("placement"),
            matched=common,
            newly_scorable=int(b["complete"] and not a["complete"]),
            newly_missing=int(a["complete"] and not b["complete"]),
        )
        for key in ("answered", "em", "f1"):
            row["control_" + key] = a.get(key)
            row["candidate_" + key] = b.get(key)
            if common:
                row["delta_" + key] = b[key] - a[key]
        if common:
            row.update(
                corrected=int(row["delta_em"] == 1),
                regressed=int(row["delta_em"] == -1),
            )
        pairs.append(row)
    return pairs


def paired_metrics(rows):
    common = [r for r in rows if r["matched"]]
    both = [r for r in common if r["control_answered"] and r["candidate_answered"]]
    result = dict(
        planned=len(rows),
        matched=len(common),
        missing=len(rows) - len(common),
        corrected=total(common, "corrected"),
        regressed=total(common, "regressed"),
        newly_scorable=total(rows, "newly_scorable"),
        newly_missing=total(rows, "newly_missing"),
        selective_em_delta=rate(total(both, "delta_em"), len(both)),
    )
    for arm in ("control", "candidate"):
        result[arm] = accuracy(
            [{k: r[arm + "_" + k] for k in ("em", "f1", "answered")} for r in common],
            len(common),
        )
    for key in ("answered", "em", "f1"):
        result["delta_" + key] = rate(total(common, "delta_" + key), len(common))
        if rows:
            diff = total(rows, "candidate_" + key) - total(rows, "control_" + key)
            result["delta_" + key + "_bounds"] = [
                (diff - sum(r["control_" + key] is None for r in rows)) / len(rows),
                (diff + sum(r["candidate_" + key] is None for r in rows)) / len(rows),
            ]
    return result


def summarize(state):
    n = state["plan"]["questions"]
    routes = [r for item in state["records"] for r in item["routes"]]
    scores = [r for item in state["records"] for r in item["scores"]]
    for j in range(n):
        if j >= len(state["records"]) or not state["records"][j]["scores"]:
            reason = "interrupted" if j in state.get("interrupted", []) else "pending"
            scores.extend(
                dict(question=j, arm=a, policy=k, complete=False, reason=reason)
                for a, policies in RULES.items()
                for k in policies
            )
    if len({(r["question"], r["arm"], r["site"]) for r in routes}) != len(routes):
        raise ValueError("duplicate route")
    pairs = compare(scores, n)
    out = {}
    for arm, cap in (("planner", 10), ("N0", 50), ("N0_H4", 0), ("N1", 50)):
        rows = [r for r in routes if r["arm"] == arm]
        calls = total(rows, "calls")
        if calls > cap or any(r["calls"] not in (0, 1) for r in rows):
            raise ValueError("call cap exceeded")
        valid = [r for r in rows if r["status"] == "ok"]
        block = out[arm] = dict(
            cost={k: total(rows, k) for k in COSTS},
            missing_usage=sum(
                r["calls"]
                and (
                    r.get("prompt_tokens") is None or r.get("completion_tokens") is None
                )
                for r in rows
            ),
            valid_routes=len(valid),
            failures=counts(rows, "failure"),
            guard_sources=counts(rows, "source_type"),
            guard_blocks=sum("source_type" in r for r in rows),
            title_blocks=sum(r.get("source_type") == "title" for r in rows),
            operations=counts(rows, "operation"),
            h4_reasons=counts(rows, "h4_reason"),
            omitted=total(rows, "omitted"),
            claims=total(valid, "claims"),
        )
        if arm == "planner":
            continue
        block["proxy_claims"] = total(
            valid, "proxy_cited_claims" if arm == "N1" else "proxy_supported"
        )
        block["proxy_definition"] = (
            "annotated_citation" if arm == "N1" else "local_em_and_annotated_citations"
        )
        for rule in RULES[arm]:
            subset = [r for r in scores if r["arm"] == arm and r["policy"] == rule]
            block[rule] = summarize_rule(subset, n)
            for group, count in state["placement"].items():
                block[rule][group] = summarize_rule(
                    [r for r in subset if r.get("placement") == group], count
                )
    out["paired"] = paired_metrics(pairs)
    for group in state["placement"]:
        out["paired"][group] = paired_metrics(
            [r for r in pairs if r["placement"] == group]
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
    pairs = s["paired"]
    md = [
        "# Phase 3N · Complementary facts",
        meta["status"],
        "HotpotQA (Yang et al., 2018), https://hotpotqa.github.io/ · CC BY-SA 4.0",
        f"Recorded {meta['recorded_questions']}/10. Study calls {meta['study_calls']}, checks {meta['check_calls']}. Unknown attempts {meta['unknown_calls']}. Costs are lower bounds after interruption.",
        "| Arm | Rule | Complete | Coverage | Selective EM | EM | Mean F1 | Abstain |\n|---|---|---|---|---|---|---|---|",
    ]
    for arm, rules in RULES.items():
        for policy in rules:
            r = s[arm][policy]
            cells = [
                f"{r[k]['numerator']}/{r[k]['denominator']}"
                if r[k]["denominator"]
                else "—"
                for k in ("completion", "coverage", "selective_em", "em")
            ]
            f1 = r["f1"]["value"]
            md[-1] += (
                f"\n| {arm} | {policy} | "
                + " | ".join(
                    cells
                    + [f"{f1:.3f}" if f1 is not None else "—", str(r["abstentions"])]
                )
                + " |"
            )
    md.append(
        f"N1 versus N0_H4 strict. Matched {pairs['matched']}, missing {pairs['missing']}, corrected {pairs['corrected']}, regressed {pairs['regressed']}, newly scorable {pairs['newly_scorable']}."
    )
    md.append(
        "See manifest for bounds, placement, reason counts, title blocks, costs and resources. Each link may rely on one client. The two links must span distinct clients. Citation overlap cannot establish entailment. Ten reused questions with multiple changes cannot establish superiority."
    )
    return md
