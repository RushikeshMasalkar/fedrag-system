"""Sanitized, split-specific accounting for the locked clean study."""

import json
import os
from zipfile import ZIP_DEFLATED, ZipFile

from . import phase3n_report as metrics
from .phase3l_report import rate, sums, table, total
from .phase3p_report import breakdown

ARMS = ("O0", "O1")
RULES = ("compose", "two_per_link")
FILES = {
    "manifest.json",
    "decision.json",
    "routes.csv",
    "scores.csv",
    "paired.csv",
    "results.md",
    "delivery.svg",
}


def grounded(s):
    return bool(
        s["complete"]
        and s["answered"]
        and s["em"]
        and s["distinct_sites"] >= 2
        and s["both_links_proxy"]
        and s["all_cited"]
    )


def annotated(s):
    return grounded(s) and s.get("annotation_type") == (
        "bridge" if s["operation"] == "bridge" else "comparison"
    )


def gate(state):
    records = state["records"]
    hits = [
        s["operation"]
        for r in records
        for s in r["scores"]
        if s["arm"] == "O1" and s["policy"] == "compose" and annotated(s)
    ]
    reasons = []
    if len(records) != 10:
        reasons.append("pending_development")
    if any(r.get("interrupted") for r in records):
        reasons.append("interrupted_development")
    if "bridge" not in hits:
        reasons.append("missing_annotated_bridge")
    if not set(hits).intersection(("equal", "lower", "higher")):
        reasons.append("missing_annotated_comparison")
    if state.get("invariant_failure") or any(not r.get("checked") for r in records):
        reasons.append("integrity_unverified")
    ready = not reasons
    if not state["plan"]["confirm"]:
        reasons.append("not_approved")
    elif state["retrieval"]["split"]["status"] != "verified":
        reasons.append("split_unverified")
    return dict(
        ready=ready,
        advance=not reasons,
        reasons=reasons,
        reason=reasons[0] if reasons else "eligible",
    )


def summarize(records, count):
    routes = [r for item in records for r in item["routes"]]
    scores = [s for item in records for s in item["scores"]]
    if len(records) > count or len(
        {(r["question"], r["arm"], r["site"]) for r in routes}
    ) != len(routes):
        raise ValueError("invalid records")
    for j in range(count):
        if j >= len(records) or not records[j]["scores"]:
            scores.extend(
                dict(
                    question=j,
                    arm=a,
                    policy=k,
                    complete=False,
                    reason="pending" if j >= len(records) else "interrupted",
                )
                for a in ARMS
                for k in RULES
            )
    pairs = metrics.compare(scores, count, tuple((a, "compose") for a in ARMS))
    plans = [r for r in routes if r["arm"] == "planner"]
    bridge = {r["question"] for r in plans if r.get("operation") == "bridge"}
    out = dict(
        planned=count,
        recorded=sum(bool(r["scores"]) for r in records),
        paired=metrics.paired_metrics(pairs),
        operations=metrics.counts(plans, "operation"),
        valid_plans=rate(sum(r["status"] == "ok" for r in plans), len(plans)),
        inference_seconds=total(plans, "question_seconds"),
        calls=total(routes, "calls"),
    )
    for arm, limit in (
        ("planner", count),
        ("shared", 5 * count),
        ("O0", 0),
        ("O1", 5 * count),
    ):
        rows = [r for r in routes if r["arm"] == arm]
        if total(rows, "calls") > limit or any(r["calls"] not in (0, 1) for r in rows):
            raise ValueError("call limit")
        block = out[arm] = dict(
            cost={k: total(rows, k) for k in metrics.COSTS},
            failures=metrics.counts(rows, "failure"),
            guard=metrics.counts(rows, "source_type"),
            unavailable_usage=sum(
                bool(r["calls"] and r.get("completion_tokens") is None) for r in rows
            ),
        )
        if arm == "planner":
            continue
        block.update(breakdown(rows))
        block["strata"] = {
            key: breakdown([r for r in rows if bool(r["shown_facts"]) == flag])
            for key, flag in (("annotated", True), ("other", False))
        }
        b = [r for r in rows if r["question"] in bridge]
        for slot in ("A", "B"):
            if arm == "shared":
                block["candidate_" + slot] = rate(
                    sum(r.get("candidates_" + slot, 0) > 0 for r in b), len(b)
                )
                block["selected_" + slot] = rate(
                    sum(r.get("selected") == slot for r in b), len(b)
                )
            else:
                block["approved_" + slot] = rate(
                    sum(r.get("approved") == slot for r in b), len(b)
                )
        if arm == "shared":
            continue
        block["rejected_questions"] = len(
            {
                r["question"]
                for r in routes
                if r["arm"] in ("shared", arm) and r.get("outcome") == "rejected"
            }
        )
        block["technical_questions"] = len(
            {
                r["question"]
                for r in routes
                if r["arm"] in ("planner", "shared", arm)
                and (
                    r.get("outcome") == "technical"
                    or (r["arm"] == "planner" and r["status"] != "ok")
                )
            }
        )
        block["citation_proxy"] = rate(
            total(rows, "proxy_cited_claims"), total(rows, "claims")
        )
        for rule in RULES:
            subset = [s for s in scores if s["arm"] == arm and s["policy"] == rule]
            m = block[rule] = metrics.summarize_rule(subset, count)
            m["correct_delivery"] = rate(total(subset, "em"), count)
            m["grounded_delivery"] = rate(sum(map(grounded, subset)), count)
            m["annotated_bridge"] = sum(
                annotated(s) and s["operation"] == "bridge" for s in subset
            )
            m["annotated_comparison"] = sum(
                annotated(s) and s["operation"] in ("lower", "higher", "equal")
                for s in subset
            )
            m["join_mismatches"] = sum(s["reason"] == "unmatched_join" for s in subset)
            m["bridge_join"] = rate(
                sum(
                    bool(s.get("answered")) and s["question"] in bridge for s in subset
                ),
                len(bridge),
            )
    return out, routes, scores, pairs


def fmt(v):
    return (
        f"{v['numerator']:.3g}/{v['denominator']} ({v['value']:.3f})"
        if v["denominator"]
        else "unavailable"
    )


def report(meta):
    decision = meta["decision"]
    lines = [
        "# Clean five-client retrieval and composition",
        f"**{decision['conclusion']}** · {meta['phase']} · {meta['status']}",
        "Development gate reasons — "
        + (", ".join(decision["reasons"]) or "both annotated paths observed")
        + ". Confirmation — "
        + decision["confirmation"]
        + ".",
        "HotpotQA distractor development data (Yang et al., EMNLP 2018, CC BY-SA 4.0). Five logical silos share one local generator. Frozen BGE-small hybrid top five and Qwen3-8B Q4_K_M use one plan and identical local selections for both arms. O0 requires literal relations. O1 checks every proposed link with the same model. Both require five valid envelopes and two distinct sites.",
        f"Recorded calls {meta['check_calls']} checks + {meta['study_calls']} study. Cap {meta['plan']['max_total_calls']}. Unknown calls possible — {meta['unknown_calls']}. Wall time across attempts {meta['seconds']:.1f} s. Peak VRAM {meta['peak_vram_mib'] or 'unavailable'} MiB.",
        "Conditional EM and token F1 use complete decisions including deliberate abstentions. Delivery uses the planned denominator. Incomplete decisions contribute no delivery. Annotation coverage and model agreement cannot prove entailment. A grounded delivery requires exact match and two annotated links covering all reference facts.",
    ]
    bars = []
    for split, s in meta["summary"].items():
        shared = s["shared"]
        lines.extend(
            [
                f"## {split.title()}",
                f"Recorded {s['recorded']}/{s['planned']}. Valid plans {fmt(s['valid_plans'])}. Calls {s['calls']}. Inference {s['inference_seconds']:.1f} s. Matched decisions {s['paired']['matched']}. Paired EM difference (O1 minus O0) {fmt(s['paired']['delta_em'])}.",
                "| Arm and rule | Complete | Answer coverage | Abstained | Incomplete or pending | EM | F1 | Correct delivery | Grounded delivery |\n|---|---|---|---|---|---|---|---|---|",
            ]
        )
        for arm in ARMS:
            for rule in RULES:
                m = s[arm][rule]
                lines[-1] += (
                    f"\n| {arm} {rule} | {fmt(m['completion'])} | {fmt(m['coverage'])} | {m['abstentions']} | {m['missing']} | {fmt(m['em'])} | {fmt(m['f1'])} | {fmt(m['correct_delivery'])} | {fmt(m['grounded_delivery'])} |"
                )
            bars.append((split + " " + arm, s[arm]["compose"]))
        lines.extend(
            [
                f"Shared routes {shared['outcomes']}. First failures {shared['failures']}. Disclosure blocks {shared['guard']}. Shown evidence {fmt(s['O1']['compose']['shown_facts'])}.",
                f"Bridge route candidate and selection rates A {fmt(shared['candidate_A'])}, {fmt(shared['selected_A'])}. B {fmt(shared['candidate_B'])}, {fmt(shared['selected_B'])}.",
            ]
        )
        for arm in ARMS:
            a = s[arm]
            m = a["compose"]
            lines.append(
                f"{arm} approved {a['nonempty']}/{a['routes']} nonempty routes. Outcomes {a['outcomes']}. Bridge approvals A {fmt(a['approved_A'])}, B {fmt(a['approved_B'])}. Joined answers per bridge {fmt(m['bridge_join'])}. Annotated correct bridge and comparison counts {m['annotated_bridge']} and {m['annotated_comparison']}. Conflicts {m['conflicts']}. Wrong accepted {m['incorrect_accepted']}."
            )
            lines.append(
                f"{arm} had {a['rejected_questions']} questions with rejected proposals and {a['technical_questions']} with technical route errors. Counts can overlap. Unmatched joins {m['join_mismatches']}. Citation annotation hits {fmt(a['citation_proxy'])}."
            )
        primary = s["O1"]["compose"]
        if primary["missing"]:
            lines.append(
                f"O1 lacked a complete decision for {primary['missing']} planned items. Decision and abstention reasons {primary['reasons']}."
            )
        if s["operations"].get("bridge") and not primary["annotated_bridge"]:
            steps = [
                (shared["candidate_A"], "an eligible A span"),
                (shared["selected_A"], "a selected A"),
                (s["O1"]["approved_A"], "an approved A"),
                (s["O1"]["approved_B"], "an approved B"),
                (primary["bridge_join"], "a composed bridge answer"),
            ]
            missing = next(
                (label for metric, label in steps if not metric["numerator"]),
                "a type-matched correct bridge covering the annotations",
            )
            lines.append(
                f"No recorded bridge reached {missing}. These aggregate counts cannot identify a single cause for all failed questions."
            )
        lines.append(
            f"Verifier dispatch {s['O1']['dispatch']}. Logical request and response bytes "
            + ", ".join(
                f"{a} {s[a]['cost']['request_bytes']}/{s[a]['cost']['response_bytes']}"
                for a in ("planner", "shared", *ARMS)
            )
            + "."
        )
    lines.append(
        "A failed engineering gate leaves the clean baseline unconfirmed. A pass permits only the predeclared confirmation. Small samples, reused development questions, conservative name spans, exact joins and title restrictions limit interpretation. No matched effect exists without paired decisions. No superiority or baseline freeze follows."
    )
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="730" height="240"><rect width="100%" height="100%" fill="white"/><text x="16" y="24">Planned questions · correct (green), other complete (blue), missing (gray)</text>'
    ]
    for j, (name, m) in enumerate(bars):
        y = 42 + j * 46
        svg.append(f'<text x="16" y="{y + 17}">{name}</text>')
        for v, color in (
            (1, "#dce1ec"),
            (m["completion"]["value"], "#79abda"),
            (m["correct_delivery"]["value"], "#188367"),
        ):
            svg.append(
                f'<rect x="180" y="{y}" width="{400 * v}" height="25" fill="{color}"/>'
            )
        svg.append(f'<text x="590" y="{y + 17}">{fmt(m["correct_delivery"])}</text>')
    return "\n\n".join(lines) + "\n", "".join(svg) + "</svg>"


def files(state):
    meta = {
        k: v
        for k, v in state.items()
        if k not in ("records", "fresh_records", "attempts")
    }
    attempts = [
        {k: v for k, v in a.items() if type(v) in (float, int, bool)}
        for a in state["attempts"]
    ]
    decision = gate(state)
    summary = {}
    tables = {k: [] for k in ("routes", "scores", "paired")}
    unknown = bool(
        state.get("pending_question") is not None or state.get("pending_check")
    )
    for split, key, count in (
        ("development", "records", 10),
        ("confirmation", "fresh_records", 20),
    ):
        if (
            split == "confirmation"
            and state.get("confirmation") not in ("started", "finished")
            and not state.get(key)
        ):
            continue
        records = state.get(key, [])
        unknown |= any(r.get("interrupted", False) for r in records)
        summary[split], *data = summarize(records, count)
        for rows, items in zip(tables.values(), data, strict=True):
            rows.extend(dict(r, split=split) for r in items)
    checks = state.get("smoke", {}).get("completion_attempts", 0) + state.get(
        "regression", {}
    ).get("successful_calls", 0)
    calls = sum(s["calls"] for s in summary.values())
    if checks > 6 or calls > state["plan"]["max_study_calls"]:
        raise ValueError("call cap exceeded")
    decision.update(
        confirmation=state.get("confirmation", "pending"),
        conclusion="Partial execution"
        if state["phase"] != "finished"
        else "Development readiness failed"
        if not decision["ready"]
        else "Development gate passed, confirmation unavailable"
        if state.get("confirmation") != "finished"
        else "Confirmation delivered no correct answers"
        if not summary["confirmation"]["O1"]["compose"]["correct_delivery"]["numerator"]
        else "Confirmation recorded with incomplete decisions"
        if summary["confirmation"]["O1"]["compose"]["missing"]
        else "Confirmation recorded",
    )
    if (
        "confirmation" in summary
        and not summary["confirmation"]["O1"]["compose"]["correct_delivery"][
            "numerator"
        ]
    ):
        meta["status"] = "partial"
    meta.update(
        decision=decision,
        attempts=attempts,
        seconds=total(attempts, "seconds"),
        peak_vram_mib=max((a.get("peak_vram_mib", 0) for a in attempts), default=0),
        unknown_calls=unknown,
        check_calls=checks,
        study_calls=calls,
        summary=summary,
        recorded_questions=sum(s["recorded"] for s in summary.values()),
    )
    md, svg = report(meta)
    data = {k + ".csv": table(v) for k, v in tables.items()}
    for k, v in (("manifest", meta), ("decision", decision)):
        data[k + ".json"] = json.dumps(
            v, sort_keys=True, indent=2, allow_nan=False
        ).encode()
    return dict(data, **{"results.md": md.encode(), "delivery.svg": svg.encode()})


def verify(path):
    with ZipFile(path) as z:
        if (
            set(z.namelist()) != FILES | {"SHA256SUMS"}
            or len(z.infolist()) != 8
            or sum(f.file_size for f in z.infolist()) > 32 * 1024**2
        ):
            raise ValueError("invalid study archive")
        data = {k: z.read(k) for k in FILES}
        if sums(data) != z.read("SHA256SUMS"):
            raise ValueError("invalid study hashes")
    meta = json.loads(data["manifest.json"])
    if json.loads(data["decision.json"]) != meta["decision"]:
        raise ValueError("invalid decision")
    return meta


def export(path, state):
    data = files(state)
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(".tmp")
    with ZipFile(tmp, "w", compression=ZIP_DEFLATED) as z:
        for k, v in data.items():
            z.writestr(k, v)
        z.writestr("SHA256SUMS", sums(data))
    verify(tmp)
    os.replace(tmp, path)
