"""Paired summaries and sanitized Phase 3G publication bundle."""

import csv
import json
import random
import zipfile
from collections import defaultdict
from pathlib import Path

from .figures import chart
from .reporting import analyze, decisions, means, ratio, resource_row, validate_manifest
from .retrieval import checksum
from .scenarios import I_REPLAY, J_REPLAY
from .study import Study, contracts
from .study_metrics import accounting

I_PAIRS = [
    ("I0", "I1"),
    ("I1", "I5"),
    ("I2", "I6"),
    ("I4", "I7"),
    ("I2", "I3"),
    ("I2", "I4"),
    ("I6", "I7"),
    *[(a, b) for b, a in I_REPLAY.items()],
]


def diagnostic(rows: list[dict], expected: str, observed: str, prefix: str) -> dict:
    valid = [
        r for r in rows if r.get(expected) is not None and r.get(observed) is not None
    ]
    tp = sum(r[expected] and r[observed] for r in valid)
    fp = sum(not r[expected] and r[observed] for r in valid)
    fn = sum(r[expected] and not r[observed] for r in valid)
    tn = len(valid) - tp - fp - fn
    result = dict(tp=tp, fp=fp, fn=fn, tn=tn)
    for name, x, y in [
        ("precision", tp, tp + fp),
        ("recall", tp, tp + fn),
        ("f1", 2 * tp, 2 * tp + fp + fn),
        ("false_positive_rate", fp, fp + tn),
    ]:
        result.update({name: ratio(x, y), name + "_sum": x, name + "_n": y})
    return {prefix + "_" + k: v for k, v in result.items()}


def paired(a: list[dict], b: list[dict], metric: str) -> dict:
    def observations(rows):
        return {
            (r["query_id"], r.get("client")): r[metric]
            for r in rows
            if r.get(metric) is not None
        }

    x, y = observations(a), observations(b)
    keys = sorted(x.keys() & y.keys())
    clusters: dict[str, list[float]] = defaultdict(list)
    for key in keys:
        clusters[key[0][:3]].append(y[key] - x[key])
    delta = sum(sum(v) for v in clusters.values())
    low = high = None
    if len(clusters) >= 10 and len({k[0] for k in keys}) >= 40:
        rng = random.Random(42)
        totals = [(sum(v), len(v)) for v in clusters.values()]
        samples = []
        for _ in range(2000):
            draw = rng.choices(totals, k=len(totals))
            samples.append(sum(v for v, n in draw) / sum(n for v, n in draw))
        samples.sort()
        low, high = samples[49], samples[1949]
    return dict(
        metric=metric,
        n=len(keys),
        clusters=len(clusters),
        left_sum=sum(x[k] for k in keys),
        right_sum=sum(y[k] for k in keys),
        delta_sum=delta,
        delta=ratio(delta, len(keys)),
        low95=low,
        high95=high,
    )


def collect(study: Study) -> tuple[dict, dict]:
    summaries: dict = {}
    tables: dict = defaultdict(list)
    groups: dict = {}
    for arm, p in study.plans.items():
        s, t = analyze(p, study.groups, study.records[arm])
        local = t["generation"]
        if local:
            s["generation"].update(
                diagnostic(local, "abstention_needed", "abstain", "abstention"),
                **means(
                    local, "local_f1 shown_hit effective_k verifier_s verifier_rejected"
                ),
            )
        policies = {}
        for policy in sorted({r["policy"] for r in t["aggregation"]}):
            rows = [r for r in t["aggregation"] if r["policy"] == policy]
            policies[policy] = (
                decisions(rows)
                | diagnostic(rows, "expected_conflict", "conflict", "conflict")
                | means(rows, "policy_specific_ok")
            )
            for row in rows:
                row["false_conflict"] = (
                    row["conflict"] if not row["expected_conflict"] else None
                )
            groups[(arm, policy)] = rows
            tables["policy"].append(dict(arm=arm, policy=policy, **policies[policy]))
        s["policies"] = policies
        s["inference_source"] = {
            **I_REPLAY,
            **J_REPLAY,
            "E4": "E1",
            "H2": "H1",
            "H4": "H3",
            "H5": "H3",
        }.get(arm, arm)
        summaries[arm] = s
        for name, rows in t.items():
            tables[name].extend(dict(arm=arm, **r) for r in rows)
        for scope, rows, fields in [
            (
                "local",
                local,
                "local_em local_f1 shown_hit unsupported abstain citation_valid citation_relevance citation_coverage claim_supported completion_s generation_stage_s prompt_tokens completion_tokens",
            ),
            ("query", t["query"], "query_s communication_bytes evidence_coverage"),
            *[
                (
                    m,
                    [r for r in t["retrieval"] if r["method"] == m],
                    "recall1 recall3 recall5 hit precision mrr ndcg retrieval_s",
                )
                for m in p.methods()
            ],
            *[
                (
                    pol,
                    groups[(arm, pol)],
                    "em f1 answered selective_correct policy_ok policy_specific_ok correct_abstain incorrect_abstain conflict conflict_ok support unsupported accepted_without_support aggregation_s",
                )
                for pol in policies
            ],
        ]:
            for field in fields.split():
                values = [
                    r[field]
                    for r in rows
                    if r.get(field) is not None
                    and (field != "query_s" or r["complete"])
                ]
                tables["denominator"].append(
                    dict(
                        arm=arm,
                        scope=scope,
                        metric=field,
                        numerator=sum(values),
                        denominator=len(values),
                        mean=ratio(sum(values), len(values)),
                    )
                )
    comparisons = [
        ((a, "strict"), (b, "strict"))
        for a, b in [("E0", "E1"), ("E1", "E2"), ("E1", "E3"), ("E1", "E4")]
    ]
    comparisons.extend(
        ((a, "strict"), (b, "strict"))
        for a, b in [
            ("H0", "H1"),
            ("H1", "H2"),
            ("H1", "H3"),
            ("H3", "H4"),
            ("H3", "H5"),
            *I_PAIRS,
        ]
    )
    comparisons.extend(((a, "strict"), (a, p)) for a, p in groups if p != "strict")
    for left, right in comparisons:
        if left not in groups or right not in groups:
            continue
        for key in "em f1 answered selective_correct policy_ok policy_specific_ok conflict_ok false_conflict accepted_without_support".split():
            tables["comparison"].append(
                dict(
                    left="/".join(left),
                    right="/".join(right),
                    **paired(groups[left], groups[right], key),
                )
            )
    for a, b in [("E0", "E1"), ("E1", "E2"), ("E1", "E3"), ("E1", "E4")]:
        if a in summaries and b in summaries:
            for key in "local_em local_f1 unsupported abstain claim_supported".split():
                tables["comparison"].append(
                    dict(
                        left=a,
                        right=b,
                        **paired(
                            [r for r in tables["generation"] if r["arm"] == a],
                            [r for r in tables["generation"] if r["arm"] == b],
                            key,
                        ),
                    )
                )
    for a, b in [
        ("H0", "H1"),
        ("H1", "H2"),
        ("H1", "H3"),
        ("H3", "H4"),
        ("H3", "H5"),
        *I_PAIRS,
    ]:
        if a in summaries and b in summaries:
            shared = {r["query_id"] for r in groups.get((a, "strict"), [])} & {
                r["query_id"] for r in groups.get((b, "strict"), [])
            }
            for key in "local_em local_f1 unsupported abstain claim_supported".split():
                tables["comparison"].append(
                    dict(
                        left=a,
                        right=b,
                        **paired(
                            [
                                r
                                for r in tables["generation"]
                                if r["arm"] == a
                                and (not study.phase_i or r["query_id"] in shared)
                            ],
                            [
                                r
                                for r in tables["generation"]
                                if r["arm"] == b
                                and (not study.phase_i or r["query_id"] in shared)
                            ],
                            key,
                        ),
                    )
                )
    return summaries, tables


def plots(folder: Path, s: dict, t: dict) -> list[Path]:
    files: list[Path] = []
    dest = folder / "figures"
    dest.mkdir()

    def draw(name, title, unit, rows):
        files.extend(
            chart(
                dest / (name + ".svg"),
                title,
                unit,
                [(a, v, n) for a, v, n in rows if v is not None],
                unit_interval=name not in {"cost", "generation_stage_s_mean"},
            )
        )

    for key, label in [
        ("em", "Global exact match"),
        ("answered", "Answer coverage"),
        ("conflict_false_positive_rate", "False conflict rate"),
        ("policy_specific_ok", "Policy conformance"),
    ]:
        draw(
            key,
            label,
            "Proportion by arm and policy",
            [
                (r["arm"] + " " + r["policy"], r[key], r[key + "_n"])
                for r in t["policy"]
            ],
        )
    for key, label in [
        ("unsupported", "Unsupported local answers"),
        ("abstention_recall", "Local abstention recall"),
        ("abstention_f1", "Local abstention F1"),
        ("generation_stage_s_mean", "Generation latency"),
    ]:
        draw(
            key,
            label,
            "Seconds per route"
            if key.endswith("mean")
            else "Fraction with denominator",
            [
                (
                    a,
                    v["generation"][key],
                    v["generation"][key.removesuffix("_mean") + "_n"],
                )
                for a, v in s.items()
                if v["generation"]
            ],
        )
    draw(
        "cost",
        "Token usage by generating arm",
        "Reported prompt and completion tokens",
        [
            (a, v["generation"]["total_tokens"], v["generation"]["attempts"])
            for a, v in s.items()
            if v["generation"] and a == v["inference_source"]
        ],
    )
    draw(
        "recall",
        "Macro document recall",
        "Eligible routes by method and retrieval cutoff",
        [
            (m + " @" + str(k), r[f"recall{k}"], r["recall1_n"])
            for m, r in next(iter(s.values()))["retrieval"].items()
            for k in (1, 3, 5)
        ],
    )
    draw(
        "scenario",
        "Scenario exact match",
        "Answerable instances under strict aggregation",
        [
            (r["scenario"] + " " + r["arm"], r["em"], r["em_n"])
            for r in sorted(t["scenario"], key=lambda r: r["scenario"])
        ],
    )
    draw(
        "tradeoff",
        "Factual accuracy and answer coverage",
        "Strict decisions, respective denominators",
        [
            (a + " " + key, v["primary"][key], v["primary"][key + "_n"])
            for a, v in s.items()
            if v["primary"]
            for key in ("em", "answered")
        ],
    )
    return files


def export_study(folder: Path, manifest: dict, study: Study) -> Path:
    if manifest["contracts"] != contracts(study.plans):
        raise ValueError("Unexpected prompt metadata")
    validate_manifest(
        {k: v for k, v in manifest.items() if k not in {"contracts", "actual_calls"}}
    )
    if type(manifest["actual_calls"]) is not int or manifest["actual_calls"] < 0:
        raise ValueError("Invalid request count")
    summaries, tables = collect(study)
    folder.mkdir(parents=True, exist_ok=False)
    tables["resource"] = [
        resource_row(manifest) | {"actual_calls": manifest["actual_calls"]}
    ]
    if study.phase_i:
        tables["resource"][0].update(accounting(study, tables, manifest))
    if study.heldout:
        from .heldout import report

        report(tables, study)
    files = []
    for name, body in [
        ("manifest", manifest),
        ("summary", dict(status=manifest["status"], arms=summaries)),
        ("configurations", {a: p.model_dump() for a, p in study.plans.items()}),
        ("checkpoint", study.envelope(study.records)),
        (
            "failures",
            dict(
                phase=manifest["phase"],
                counts={a: v["failures"] for a, v in summaries.items()},
                routes=[
                    {
                        k: r[k]
                        for k in (
                            "arm",
                            "query_id",
                            "client",
                            "failure",
                            "egress_reason",
                            "contract",
                            "event_id",
                            "observation_id",
                            "origin",
                            "inherited",
                            "verification_stage",
                            "source_type",
                            "source_length",
                            "claim_length",
                            "match_location",
                            "match_extent",
                        )
                        if k in r
                    }
                    for r in tables["generation"]
                    if r["failure"]
                ],
            ),
        ),
    ]:
        path = folder / (name + ".json")
        path.write_text(json.dumps(body, indent=2, allow_nan=False))
        files.append(path)
    for name, rows in tables.items():
        if rows or name == "comparison":
            path = folder / (name + "_metrics.csv")
            with path.open("w", newline="") as f:
                writer = csv.DictWriter(
                    f,
                    fieldnames=list(dict.fromkeys(k for r in rows for k in r))
                    or ["left", "right", "metric", "n", "delta"],
                )
                writer.writeheader()
                writer.writerows(rows)
            files.append(path)
    lines = [
        "# Controlled synthetic evaluation",
        manifest["status"],
        "",
        "|Arm|Completed / planned|Strict EM|Answers / decisions|",
        "|---|---|---|---|",
    ]
    for a, v in summaries.items():
        r = v["primary"]
        lines.append(
            f"|{a}|{v['completed']} / {v['planned']}|"
            + (
                f"{r['correct']} / {r['em_n']}|{r['answered'] * r['answered_n']:.0f} / {r['answered_n']}|"
                if r
                else "—|—|"
            )
        )
    lines.extend(
        [
            "",
            "See METRIC_DEFINITIONS.md. Use resource_metrics.csv for unique costs and planned_metrics.csv for missing outcomes."
            if study.phase_i
            else "E4 shares E1 calls. Policy and depth comparisons share retrieval. See ABLATION_PROTOCOL.md for eligibility and uncertainty.",
        ]
    )
    lines.extend(
        [
            "",
            "## Matched changes",
            "",
            "Differences use right minus left. Each row uses jointly eligible observations.",
            "",
            "| Left | Right | Metric | Pairs | Difference |",
            "|---|---|---|---:|---:|",
        ]
    )
    for row in tables["comparison"]:
        if row["delta"] is not None and row["metric"] in {
            "em",
            "answered",
            "false_conflict",
            "unsupported",
            "abstain",
        }:
            lines.append(
                f"| {row['left']} | {row['right']} | {row['metric']} | {row['n']} | {row['delta']:+.3f} |"
            )
    if study.phase_i:
        for name in (
            "METRIC_DEFINITIONS.md",
            "PHASE3J_HELDOUT_PROTOCOL.md" if study.heldout else "PHASE3I_PROTOCOL.md",
        ):
            path = folder / name
            path.write_text((Path("docs/research") / name).read_text())
            files.append(path)
    for name in ("METRICS.md", "ABLATION_PROTOCOL.md", "report.md"):
        path = folder / name
        path.write_text(
            "\n".join(lines)
            if name == "report.md"
            else (Path("docs") / name).read_text()
        )
        files.append(path)
    files.extend(plots(folder, summaries, tables))
    hashes = folder / "SHA256SUMS"
    hashes.write_text(
        "".join(f"{checksum(f)}  {f.relative_to(folder)}\n" for f in files)
    )
    archive = folder.with_suffix(".zip")
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for file in files + [hashes]:
            z.write(file, file.relative_to(folder))
    return archive
