"""Paper tables, scalable figures and machine-readable delivery."""

from html import escape

from ..pilot_report import table
from . import arch_b as arch
from . import candidate_b as b
from . import encode


def show(m):
    return f"{m['n']:.3g}/{m['d']} ({m['value']:.3f})" if m["d"] else "unavailable"


def chart(title, unit, rows):
    h = 116 + len(rows) * 30
    maxval = 1 if unit == "fraction" else max([v or 0 for _, v in rows] + [1])
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="940" height="{h}" viewBox="0 0 940 {h}">',
        f'<rect width="940" height="{h}" fill="#fff"/><g font-family="DejaVu Sans, sans-serif" fill="#152F43">',
        f'<text x="25" y="32" font-size="21" font-weight="bold">{escape(title)}</text>',
        f'<text x="25" y="58" font-size="14">{escape(unit)} · dash = unavailable</text>',
    ]
    for i in range(5):
        x = 370 + 112 * i
        svg.append(
            f'<path d="M{x} 85 V{h - 15}" stroke="#d8e0e7"/><text x="{x}" y="77" text-anchor="middle" font-size="12">{maxval * i / 4:.3g}</text>'
        )
    for j, (label, v) in enumerate(rows):
        y = 91 + j * 30
        color = "#00776B" if label.startswith("A2") else "#355E9A"
        printed = "—" if v is None else f"{v:.3f}"
        svg.append(
            f'<text x="25" y="{y + 14}" font-size="14">{escape(label)}</text><rect x="370" y="{y}" width="{448 * (v or 0) / maxval:.2f}" height="18" fill="{color}"/><text x="918" y="{y + 14}" font-size="14" text-anchor="end">{printed}</text>'
        )
    return ("".join(svg) + "</g></svg>").encode()


def figures(state, summary):
    stats = summary["stats"]
    mean_rows = [
        (k, v["mean"]) for k, v in summary["paired"].items() if "minus" not in k
    ]
    seeds = []
    coverage: list[tuple[str, float | None]] = []
    pipeline = []
    guard: list[tuple[str, float | None]] = []
    failures: list[tuple[str, int]] = []
    runtime = []
    for job, s in sorted(stats.items()):
        for name, m in s["policies"].items():
            label = job + " " + name
            seeds.append((label, m["em"]["value"]))
            coverage.extend(
                (label + " " + k, m[k]["value"]) for k in ("coverage", "selective")
            )
        n = s["policies"]["strict"]["em"]["d"]
        pipeline.extend(
            [
                (job + " shown at two", s["evidence_quorum"]["value"]),
                (job + " correct client / route", s["client_correct"]["value"]),
                (
                    job + " strict correct / question",
                    s["policies"]["strict"]["em"]["value"],
                ),
            ]
        )
        guard.extend(
            (job + " " + k, s[k + "_false_block_proxy"]["value"])
            for k in ("original", "revised")
        )
        failures.extend(
            (job + " " + k, v)
            for k, v in sorted(s["outcomes"].items())
            if k != "answer"
        )
        runtime.append((job + " seconds / planned question", s["runtime_s"] / n))
    for i, x in enumerate(state["sessions"].values(), 1):
        runtime.extend(
            [
                (
                    f"Session {i} peak host used GiB",
                    x.get("peak_host_used_bytes", 0) / 2**30
                    if x.get("peak_host_used_bytes")
                    else None,
                ),
                (
                    f"Session {i} peak GPU used GiB",
                    x.get("peak_vram_mib", 0) / 1024
                    if x.get("peak_vram_mib")
                    else None,
                ),
            ]
        )
    specs = [
        (
            "accuracy",
            "Unconditional EM · seed mean when complete",
            "fraction",
            mean_rows or seeds,
        ),
        ("seeds", "Unconditional EM by allocation", "fraction", seeds),
        ("coverage", "Coverage and exact match among answered", "fraction", coverage),
        (
            "pipeline",
            "Evidence, local correctness and strict delivery",
            "fraction",
            pipeline,
        ),
        ("privacy", "False blocks · annotation proxy only", "fraction", guard),
        ("failures", "Local outcomes excluding approved answers", "routes", failures),
        (
            "resources",
            "End-to-end latency and session memory",
            "seconds per question or GiB as labeled",
            runtime,
        ),
    ]
    out = {}
    for key, title, unit, values in specs:
        svg = chart(title, unit, values)
        out[f"figures/{key}.svg"] = svg
        try:
            from cairosvg import svg2png

            out[f"figures/{key}.png"] = svg2png(bytestring=svg, scale=2)
        except (ImportError, OSError):
            pass
    return out


def client_rows(state):
    routes: list[dict] = []
    for key, job in sorted(state["jobs"].items()):
        for row in job["rows"]:
            for route in row["routes"]:
                item = dict(job=key, question=row["question"])
                if arch.active(state):
                    support_check = route.get(
                        "support_check", {name: None for name in arch.SUPPORT_FLAGS}
                    )
                    item.update(
                        {
                            name: value
                            for name, value in route.items()
                            if name not in ("support_check", "is_owner", "trace")
                        }
                    )
                    if "trace" in route:
                        item.update({"trace_" + k: v for k, v in route["trace"].items()})
                    item.update(
                        {
                            "support_check_" + name: value
                            for name, value in support_check.items()
                        }
                    )
                else:
                    item.update(route)
                routes.append(item)
    return routes


def render(state, summary, *, include_figures=True):
    decision = summary["decision"]
    calls = summary["accounting"]
    lines = [
        "# Track A · bounded Natural Questions",
        f"**{decision['status']}** · {decision['recommendation']}. Checks — {decision['reason']}.",
        f"Stage {state['mode']}. Candidate {state['identity']}. Primary missed deliveries by first diagnosed limitation {decision['primary_failures']}. These operational categories can overlap in practice.",
        f"Completion requests {calls['study']} known and at most {calls['unknown_max']} uncertain of {calls['planned']} planned. Additional preflight calls {calls['checks']} known and up to {calls['uncertain_checks_max']} uncertain.",
        "Kwiatkowski et al. (2019), Natural Questions, CC BY-SA 3.0. Five local SQLite and FAISS stores use frozen BGE-small with BM25 reciprocal rank fusion. A1 has one copy per page, A2 two. A2 agreement can duplicate a single source. One sequential Qwen3-8B Q4_K_M generator serves five logical clients. This does not test physical isolation or full-corpus NQ.",
        "EM, F1 and coverage use all planned questions. Incomplete and abstained answers earn zero. Selective EM uses answered items only. Technical completion requires five valid responses.",
        "| Job | Policy | EM | F1 | Coverage | Selective EM | Complete | Clients / answer | Sources / answer |\n|---|---|---|---|---|---|---|---|---|",
    ]
    limitation = {
        "privacy": "The egress policy prevented a valid five-client response.",
        "verification": "The local verifier rejected at least one nonempty claim.",
        "technical": "At least one local response was invalid, interrupted or missing.",
        "retrieval": "Fewer than two clients saw the annotated page with a reference span.",
        "generation": "Evidence was visible but generation abstained everywhere or delivered a wrong answer.",
        "quorum": "There were insufficient agreeing voters or conflicting responses.",
    }.get(decision["dominant"])
    if limitation:
        lines.insert(
            4,
            "Largest observed A2 strict failure group · "
            + limitation
            + " This is a diagnostic association.",
        )
    routes = client_rows(state)
    policies: list[dict] = []
    guard = []
    for key, s in sorted(summary["stats"].items()):
        for rule, m in s["policies"].items():
            lines[-1] += (
                f"\n| {key} | {rule} | "
                + " | ".join(
                    show(m[k])
                    for k in (
                        "em",
                        "f1",
                        "coverage",
                        "selective",
                        "completion",
                        "support",
                        "unique_sources",
                    )
                )
                + " |"
            )
        for r in state["jobs"][key]["rows"]:
            policies.extend(
                dict(
                    job=key, question=r["question"], seconds=r["seconds"], policy=k, **a
                )
                for k, a in (
                    sorted(r["policies"].items())
                    if arch.version(state) == arch.VERSION
                    else r["policies"].items()
                )
            )
        guard.append(
            dict(
                job=key,
                original=show(s["original_false_block_proxy"]),
                revised=show(s["revised_false_block_proxy"]),
                uncertain=s["uncertain_title_blocks"],
                required=s["required_blocks"],
            )
        )
    lines.append("## Diagnostic denominators")
    for k, s in sorted(summary["stats"].items()):
        lines.append(
            f"{k} · known calls {s['counts']['calls']}, additional unknown upper bound {s['unknown_calls_max']}. Local page recall at 1, 5, 10 among owners "
            + ", ".join(show(s["recall"][str(i)]) for i in (1, 5, 10))
            + f". Two-client shown evidence {show(s['evidence_quorum'])}. H4 acceptance {show(s['h4_acceptance'])}. Local outcomes {s['outcomes']}. Original and revised title-policy false-block proxies {show(s['original_false_block_proxy'])} and {show(s['revised_false_block_proxy'])}."
        )
    lines.append(
        "Proxy eligibility requires reference correctness, an attributed citation hit, contiguous local evidence and disclosure permission. No independent human adjudication was performed. Verified false-block rates are unavailable. The revised proxy is conditioned on permission and cannot estimate safety or semantic entailment."
    )
    pairs = []
    for k, v in summary["paired"].items():
        pairs.append(
            dict(measure=k, **{a: b for a, b in v.items() if a != "by_question"})
        )
    if pairs:
        lines.append("## Mean unconditional EM and paired differences")
        for r in pairs:
            std = f"{r['sd']:.3f}" if r["sd"] is not None else "unavailable"
            lines.append(
                f"{r['measure']} · mean {r['mean']:.3f}, sample SD {std}, range {r['minimum']:.3f}–{r['maximum']:.3f}, clustered 95% interval {r['interval'][0]:.3f}–{r['interval'][1]:.3f}."
            )
    lines.append(
        "Intervals use 5,000 question-cluster draws keeping all seed and policy pairs together. Evaluation has 100 unique questions and three assignment seeds. This small, selected sample cannot establish broad superiority, privacy guarantees or robustness. A pass recommends only this clean configuration."
    )
    extra = {}
    if b.active(state):
        section, extra = candidate_tables(state)
        lines.append(section)
    elif arch.active(state):
        section, extra = arch_b_tables(state, summary)
        lines.append(section)
    else:
        lines.append(comparison(state)[0])
    return {
        **extra,
        "results.md": ("\n\n".join(lines) + "\n").encode(),
        "clients.csv": table(routes),
        "policies.csv": table(policies),
        "guards.csv": table(guard),
        "paired.csv": table(pairs),
        "decision.json": encode(decision),
        "resources.json": encode(state["sessions"]),
        "accounting.json": encode(calls),
        **(figures(state, summary) if include_figures else {}),
    }


def arch_b_tables(state, summary):
    target = summary["decision"]["diagnostic_target"]
    result = (
        "## Architecture B diagnostics\n\n"
        "The per-route `clients.csv` records the local release outcome, "
        "`rr_owner` (`rr > 0`, a retrieval measure), `shown_support` (reference on displayed annotated page), "
        "`span_shown` (proposal in cited text), evidence status, "
        "support-check booleans and exact failure code. `diagnostics.csv` "
        "aggregates those codes and nonempty proposals by question and "
        "annotated-page owner group; it does not infer ownership from `rr`. "
        "No passage or proposal text is exported.\n\n"
        f"A2 non-owner proposals: {target['proposals']}/{target['routes']} "
        f"({show({'n': target['proposals'], 'd': target['routes'], 'value': target['rate'] or 0})}); "
        f"diagnostic target at most {target['target_max']}/{target['routes']} "
        f"({target['target_rate']:.0%}): {target['met']}."
    )
    if arch.version(state) == arch.VERSION:
        mode = "ON" if state["candidate"]["diagnostics"] else "OFF"
        result += f"\n\nDiagnostic schema {arch.TRACE_SCHEMA} · mode {mode}."
    return result, {"diagnostics.csv": table(arch.diagnostics_rows(state))}


def measurements(state):
    """Recount identical endpoints for historical and corrected receipts."""
    from .metrics import per_job, ratio, total

    result: dict[str, dict] = {}
    arch_v2 = arch.version(state) in (arch.PREVIOUS, arch.VERSION)
    guard_status = "guard_rejected" if arch_v2 else "guard"
    for key, job in sorted(state["jobs"].items()):
        rows = job["rows"]
        routes = [r for row in rows for r in row["routes"]]
        stats = per_job(job, state["dataset"]["questions"], arch_v2=arch_v2)
        trial = result[key] = {}
        for policy, scores in stats["policies"].items():
            for field, m in scores.items():
                trial[f"{policy} {field}"] = show(m)
            decisions = [r["policies"][policy] for r in rows]
            if any("comparison_em" in m for m in decisions):
                trial[f"{policy} key-only EM replay"] = show(
                    ratio(total(decisions, "comparison_em"), scores["em"]["d"])
                )
                trial[f"{policy} multiple surfaces"] = sum(
                    m.get("variants", 0) > 1 for m in decisions
                )
        for k, r in stats["recall"].items():
            trial["owner recall@" + k] = show(r)
        for name in (
            "evidence_quorum",
            "original_false_block_proxy",
            "revised_false_block_proxy",
            "verified_false_block",
            "original_blocked",
            "revised_blocked",
            "latency_s",
        ):
            trial[name] = show(stats[name])
        proposals = [r for r in routes if r.get("proposed") and r.get("ownership")]
        supported = [r for r in proposals if r.get("citation_proxy")]
        for name in ("original", "revised"):
            trial[name + " blocked among citation hits, permission unrestricted"] = (
                show(
                    ratio(sum(r[name] != "approved" for r in supported), len(supported))
                )
            )
        blocked = sum(
            r["status"] == guard_status
            or (r["status"] == "budget" and r.get("proposed") == 1)
            for r in routes
        )
        trial["guard rejections"] = stats["outcomes"].get(guard_status, 0)
        trial["required blocks"] = stats["required_blocks"]
        trial["uncertain title blocks"] = stats["uncertain_title_blocks"]
        trial["unclassified blocks"] = (
            blocked - stats["required_blocks"] - stats["uncertain_title_blocks"]
        )
        for verifier in ("h4", "extractive"):
            checked = [r for r in routes if verifier in r]
            hits = [r for r in checked if r["citation_proxy"]]
            passed = [r for r in checked if r[verifier]]
            trial[verifier + " preserved citation hits"] = show(
                ratio(total(hits, verifier), len(hits))
            )
            trial[verifier + " unsupported proxy among approvals"] = show(
                ratio(len(passed) - total(passed, "citation_proxy"), len(passed))
            )
        matched = [r for r in routes if "extractive" in r and "h4" in r]
        if matched:
            for old, new in [(0, 0), (0, 1), (1, 0), (1, 1)]:
                trial[f"H4 {old} / extractive {new}"] = sum(
                    r["h4"] == old and r["extractive"] == new for r in matched
                )
        for name in (
            "prompt_tokens",
            "completion_tokens",
            "request_bytes",
            "response_bytes",
            "calls",
            "retrieval_s",
            "generation_s",
        ):
            trial[name] = round(stats["counts"][name], 3)
    sessions = list(state["sessions"].values())
    result["Session totals"] = {
        "elapsed seconds": round(total(sessions, "elapsed_s"), 2),
        "checks": total(sessions, "checks"),
    }
    for name in ("peak_vram_mib", "peak_host_used_bytes", "peak_rss_bytes"):
        result["Session totals"][name] = max(
            (s[name] for s in sessions if name in s), default="unavailable"
        )
    return result


def comparison(current, previous=None):
    before = measurements(previous) if previous else {}
    after = measurements(current)
    lines = [
        "## Development comparison" if previous else "## Run diagnostics",
        "All policy scores use the planned denominator except conditional measures. Latency is seconds per recorded question. Bytes are logical request and response sizes. Missing citation hits are a proxy, not adjudicated errors. Permission-unrestricted rates measure rejection exposure only. The original run used H4 and scored voting keys. The correction changes generation and verification as well as scoring. Cross-run differences are descriptive.",
    ]
    records = []
    for job, latest in after.items():
        initial = before.get(job, {})
        lines.extend(
            [
                "",
                f"### {job}",
                "",
                (
                    "| Measure | Original | Corrected |"
                    if previous
                    else "| Measure | Result |"
                ),
                ("|---|---:|---:|" if previous else "|---|---:|"),
            ]
        )
        for name in dict.fromkeys([*initial, *latest]):
            old = initial.get(name, "unavailable")
            new = latest.get(name, "unavailable")
            records.append(dict(job=job, measure=name, original=old, corrected=new))
            lines.append(
                f"| {name} | " + (f"{old} | " if previous else "") + f"{new} |"
            )
    return "\n".join(lines) + "\n", table(records)


def candidate_tables(state):

    baseline = b.history()
    now = measurements(state)
    records = []
    lines = [
        "## Candidate B · historical H4 · matched development",
        "Original scores retain historical key scoring. Corrected and B use approved surfaces. Missing and incomplete trials earn zero. Partial receipts are descriptive only.",
        "| Layout | Strict metric | Original | Corrected | B |",
        "|---|---|---|---|---|",
    ]
    for layout in ("A1-42", "A2-42", "Session totals"):
        old, corrected = (
            baseline[k]["metrics"][layout] for k in ("original", "corrected")
        )
        current = now.get(layout, {})
        for key in sorted(old.keys() | corrected.keys() | current.keys()):
            values = [x.get(key, "unavailable") for x in (old, corrected, current)]
            records.append(
                dict(
                    job=layout,
                    metric=key,
                    original=values[0],
                    corrected=values[1],
                    candidate_b=values[2],
                )
            )
            if key in (
                "strict em",
                "strict completion",
                "strict coverage",
                "strict f1",
            ):
                lines.append(
                    f"| {layout} | {key[7:]} | " + " | ".join(map(str, values)) + " |"
                )
    diagnostics = []
    for job, trial in sorted(state["jobs"].items()):
        for row in trial["rows"]:
            agreement = row.get("agreement", {})
            entry = dict(
                job=job,
                question=row["question"],
                **{k: v for k, v in agreement.items() if k != "groups"},
            )
            for i, group in enumerate(agreement.get("groups", []), 1):
                for field, count in group.items():
                    entry[f"group_{i}_{field}"] = count
            for rule, item in row["policies"].items():
                entry[rule] = item["reason"]
                entry[rule + "_em_changed"] = item.get("em_changed")
                entry[rule + "_f1_changed"] = item.get("f1_changed")
            strict = row["policies"]["strict"]
            entry["complete"] = strict["complete"]
            entry["strict_conflict"] = (
                strict["conflict"] if strict["complete"] else None
            )
            diagnostics.append(entry)
    lines.extend(
        [
            "",
            "Agreement groups use coordinator normalization and anonymous counts per question. Local agreement includes attributable rejected proposals inside the scorer. Approved agreement uses only released votes. Both require two or more reference hits. Blank means unavailable. Score changes compare the selected surface with its comparison key. See diagnostics.csv, clients.csv and policies.csv for all outcomes.",
        ]
    )
    return "\n".join(lines), {
        "comparison.csv": table(records),
        "diagnostics.csv": table(diagnostics),
    }
