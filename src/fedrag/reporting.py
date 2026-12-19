"""Numeric evaluation records, atomic recovery, denominator-aware summaries and exports."""

import csv
import json
import math
import os
import re
import statistics
import zipfile
from collections import Counter
from pathlib import Path

from .figures import figures
from .scenarios import I_ARMS, Group, Plan, hashed

DIAGNOSTICS = {
    "source_type": {"document", "title", "chunk", "unknown"},
    "match_extent": {"full", "partial"},
    "match_location": {"key", "value", "across_fields"},
    **{
        k: {"1", "2-4", "5-8", "9-16", "17+"} for k in ("source_length", "claim_length")
    },
}
FIELDS = set(DIAGNOSTICS) | set(
    """event_id verifier_reason improved_verifier_s shown_hit requested_k effective_k budget_tokens verifier_rejected improved_verifier_rejected verifier_s local_f1 policy votes_required policy_specific_ok policy_abstention_needed client documents build_s ingest_s method retrieval_s dense_s bm25_s fusion_s
gold_count retrieved empty available selected_hits hit precision mrr hits1 hits3 hits5
recall1 recall3 recall5 ndcg ndcg5 completion_attempts completion_responses prompt_tokens
completion_tokens completion_s generation_stage_s query_bytes response_bytes egress_valid
failure egress_reason improved_verifier_reason valid has_evidence locally_answerable structured citation_valid abstain answered
local_em abstention_needed correct_abstain incorrect_abstain unsupported claim_supported
citation_count relevant_citations citation_coverage citation_relevance contributed
threshold aggregation_s answerable em f1 selective_correct policy_ok expected_conflict
conflict conflict_ok expected_support support support_ratio voters agreement quorum
supported_votes accepted_without_support query_s available_clients covered_clients evidence_coverage expected_dissent
participating responding empty_clients complete communication_bytes successful_calls failed_calls""".split()
)
ERRORS = {
    "infrastructure",
    "api_failure",
    "invalid_response",
    "missing_citation",
    "invalid_citation",
    "answer_key_schema_rejection",
    "invalid_structured_output",
    "egress_rejection",
}
TABLES = ("query", "retrieval", "generation", "aggregation", "index")


def validate(key: str, record: dict, plan: Plan, allowed: set[str]) -> None:
    if key not in allowed or set(record) != set(TABLES):
        raise ValueError("Unexpected checkpoint record")
    for table in TABLES:
        rows = [record[table]] if table == "query" else record[table]
        for row in rows:
            if not set(row) <= FIELDS:
                raise ValueError("Private or unknown metric")
            for field, value in row.items():
                if (
                    field == "policy"
                    and plan.arm
                    and value in ("strict", "majority", "supermajority")
                ):
                    continue
                if field == "event_id":
                    if (
                        plan.arm not in I_ARMS
                        or not isinstance(value, str)
                        or not re.fullmatch("[a-f0-9]{64}", value)
                    ):
                        raise ValueError("Invalid event identity")
                    continue
                if field == "method" and value in plan.methods():
                    continue
                if field == "failure" and value in ERRORS:
                    continue
                if field == "egress_reason" and value in {
                    "unknown_citation",
                    "citation_ownership_failure",
                    "complete_source_overlap",
                    "excessive_sequence_overlap",
                    "normalized_source_overlap",
                    "invalid_packet_schema",
                    "disclosure_limit_exceeded",
                    "invalid_claim",
                    "other_egress_rejection",
                }:
                    continue
                if field in DIAGNOSTICS and value is not None:
                    if value not in DIAGNOSTICS[field]:
                        raise ValueError("Unexpected diagnostic")
                    continue
                if field in (
                    "improved_verifier_reason",
                    "verifier_reason",
                ) and value in {
                    "empty_abstention",
                    "empty_evidence",
                    "insufficient_support",
                    "irrelevant_evidence",
                    "invalid_claim",
                    "contradictory_evidence",
                    "supported",
                }:
                    continue
                if value is not None and (
                    type(value) not in (int, float, bool) or not math.isfinite(value)
                ):
                    raise ValueError("Invalid metric type")
    if sorted((r["method"], r["client"]) for r in record["retrieval"]) != sorted(
        (method, i) for i in range(5) for method in plan.methods()
    ):
        raise ValueError("Incomplete rankings")
    expected = [] if plan.retrieval_only else list(range(5))
    ok = all(r["valid"] and not r["failure"] for r in record["generation"])
    thresholds = plan.thresholds() if expected and ok else []
    if plan.arm and thresholds:
        policies = (
            ["strict", "majority", "supermajority"] if plan.replay else ["strict"]
        )
        if [r["policy"] for r in record["aggregation"]] != policies:
            raise ValueError("Missing policies")
        thresholds *= len(policies)
    if (
        [r["client"] for r in record["generation"]] != expected
        or ok != record["query"]["complete"]
        or [a["threshold"] for a in record["aggregation"]] != thresholds
    ):
        raise ValueError("Incomplete checkpoint")


def atomic(path: Path, data: dict) -> None:
    tmp = path.with_suffix(".pending")
    with tmp.open("w") as out:
        json.dump(data, out, allow_nan=False)
        out.flush()
        os.fsync(out.fileno())
    tmp.replace(path)


class Recovery:
    def __init__(self, folder: Path, signature: str, plan: Plan, groups: list[Group]):
        self.folder = folder
        self.signature = signature
        self.allowed = {q.id for g in groups for q in g.queries}
        self.plan = plan
        self.records: dict = {}
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        header = folder / "identity.json"
        if header.exists() and json.loads(header.read_text()) != {
            "signature": signature
        }:
            raise ValueError("Incompatible checkpoint")
        atomic(header, dict(signature=signature))

    def load(self, source: Path | None = None) -> None:
        paths = [source] if source else sorted(self.folder.glob("S*.json"))
        for path in paths:
            data = json.loads(path.read_text())
            if data["signature"] != self.signature or data["digest"] != hashed(
                data["records"]
            ):
                raise ValueError("Incompatible or damaged checkpoint")
            for qid, r in data["records"].items():
                validate(qid, r, self.plan, self.allowed)
                if r["query"]["complete"]:
                    self.records.setdefault(qid, r)

    def envelope(self, records: dict) -> dict:
        return dict(signature=self.signature, digest=hashed(records), records=records)

    def save(self, qid: str) -> None:
        r = self.records[qid]
        validate(qid, r, self.plan, self.allowed)
        atomic(self.folder / f"{qid}.json", self.envelope({qid: r}))


def mean(rows: list[dict], field: str) -> float | None:
    values = [r[field] for r in rows if r.get(field) is not None]
    return statistics.fmean(values) if values else None


def means(rows: list[dict], fields: str) -> dict:
    result = {}
    for name in fields.split():
        result[name] = mean(rows, name)
        result[name + "_n"] = sum(r.get(name) is not None for r in rows)
    return result


def ratio(num: float, den: int) -> float | None:
    return num / den if den else None


def distribution(rows: list[dict], key: str) -> dict:
    values = sorted(row[key] for row in rows if row.get(key) is not None)
    return {
        key + "_n": len(values),
        key + "_mean": mean(rows, key),
        key + "_median": statistics.median(values) if values else None,
        key + "_p95": values[math.ceil(len(values) * 0.95) - 1]
        if len(values) >= 20
        else None,
    }


def ranks(rows: list[dict]) -> dict:
    result = means(
        rows,
        "available hit empty precision mrr ndcg ndcg5 recall1 recall3 recall5 retrieval_s dense_s bm25_s fusion_s",
    )
    total = sum(r["gold_count"] for r in rows)
    result.update(
        pairs=len(rows),
        no_gold=sum(not r["available"] for r in rows),
        gold_documents=total,
    )
    for k in (1, 3, 5):
        result[f"micro_recall{k}"] = ratio(sum(r[f"hits{k}"] for r in rows), total)
    return result


def decisions(rows: list[dict]) -> dict:
    result = means(
        rows,
        "em f1 answered selective_correct abstain correct_abstain incorrect_abstain policy_ok support support_ratio voters agreement conflict conflict_ok quorum unsupported accepted_without_support aggregation_s",
    )
    result.update(
        decisions=len(rows),
        correct=sum(r["em"] is True for r in rows),
        abstentions=sum(r["abstain"] for r in rows),
        correct_abstentions=sum(r["correct_abstain"] is True for r in rows),
    )
    result["abstention_precision"] = ratio(
        result["correct_abstentions"], result["abstentions"]
    )
    result["abstention_recall"] = result["correct_abstain"]
    return result


def generations(rows: list[dict], *, all_citations: bool = False) -> dict:
    valid = [r for r in rows if r["valid"]]
    calls = [r for r in rows if r["completion_attempts"]]
    result = means(
        rows,
        "valid structured citation_valid citation_coverage citation_relevance has_evidence contributed",
    )
    result.update(
        means(
            valid,
            "abstain local_em correct_abstain incorrect_abstain unsupported claim_supported",
        )
    )
    result.update(distribution(calls, "completion_s"))
    result.update(distribution(rows, "generation_stage_s"))
    result.update(
        attempts=len(calls),
        failures=sum(not r["valid"] for r in calls),
        packets=len(valid),
        contributions=sum(r.get("contributed") is True for r in rows),
        technical_failures=len(rows) - len(valid),
        client_queries=len(rows),
        communication_bytes=sum(r["query_bytes"] + r["response_bytes"] for r in rows),
    )
    result["abstentions"] = sum(r["abstain"] for r in valid)
    result["abstention_precision"] = ratio(
        sum(r["correct_abstain"] is True for r in valid), result["abstentions"]
    )
    result["citation_relevance_micro"] = ratio(
        sum(r["relevant_citations"] for r in valid),
        sum(r["citation_count"] for r in valid if all_citations or r["has_evidence"]),
    )
    result["failure_rate"] = ratio(result["failures"], len(calls))
    for key in ("prompt_tokens", "completion_tokens"):
        counts = [r[key] for r in calls]
        result[key] = None if None in counts else sum(counts)
    result["total_tokens"] = (
        None
        if None in (result["prompt_tokens"], result["completion_tokens"])
        else result["prompt_tokens"] + result["completion_tokens"]
    )
    result["successful_calls"] = len(calls) - result["failures"]
    return result


def analyze(plan: Plan, groups: list[Group], records: dict) -> tuple[dict, dict]:
    tables: dict = {name: [] for name in TABLES}
    allowed = {q.id for g in groups for q in g.queries}
    if not set(records) <= allowed:
        raise ValueError("Unexpected query")
    for g in groups:
        for q in g.queries:
            if q.id not in records:
                continue
            item = records[q.id]
            validate(q.id, item, plan, allowed)
            meta = dict(
                scenario=g.scenario, seed=g.seed, variant=g.variant, query_id=q.id
            )
            for name in TABLES:
                rows = [item[name]] if name == "query" else item[name]
                tables[name].extend({**meta, **row} for row in rows)
    queries = tables["query"]
    local = tables["generation"]
    all_decisions = [
        r for r in tables["aggregation"] if r.get("policy", "strict") == "strict"
    ]
    primary = [r for r in all_decisions if r["threshold"] == plan.min_support]
    selected = [r for r in tables["retrieval"] if r["method"] == plan.retrieval]
    tables["scenario"] = []
    for sid in sorted({q["scenario"] for q in queries}):
        qr = [q for q in queries if q["scenario"] == sid]
        lr = [r for r in local if r["scenario"] == sid]
        ag = [r for r in primary if r["scenario"] == sid]
        tables["scenario"].append(
            dict(
                scenario=sid,
                questions=len(qr),
                completed=sum(q["complete"] for q in qr),
                **decisions(ag),
                local_abstain=mean(lr, "abstain"),
                local_n=sum(r["valid"] for r in lr),
                communication_bytes=sum(q["communication_bytes"] for q in qr)
                if lr
                else None,
                recall1=mean([r for r in selected if r["scenario"] == sid], "recall1"),
            )
        )
    tables["client"] = [
        dict(
            client=i,
            **(
                generations(
                    [r for r in local if r["client"] == i],
                    all_citations=plan.arm in I_ARMS,
                )
                if local
                else {}
            ),
            **ranks([r for r in selected if r["client"] == i]),
        )
        for i in range(5)
    ]
    tables["communication"] = [
        dict(
            query_id=r["query_id"],
            client=r["client"],
            query_bytes=r["query_bytes"],
            response_bytes=r["response_bytes"],
            total_bytes=r["query_bytes"] + r["response_bytes"],
        )
        for r in local
    ]
    paired = {r["query_id"]: r["em"] for r in primary if r["scenario"] == "S12"}
    changed = []
    for key, ok in paired.items():
        sid, seed, variant, j = key.split("-")
        updated = f"{sid}-{seed}-1-{j}"
        if variant == "0" and updated in paired:
            changed.append(ok and paired[updated])
    complete = [q for q in queries if q["complete"]]
    summary = dict(
        planned=len(allowed),
        recorded=len(queries),
        completed=len(complete),
        failed=len(queries) - len(complete),
        pending=len(allowed) - len(queries),
        **distribution(complete, "query_s"),
        **means(
            queries,
            "available_clients covered_clients evidence_coverage responding participating",
        ),
        scenario_macro=means(
            tables["scenario"], "em policy_ok answered abstain recall1"
        ),
        retrieval={
            m: ranks([r for r in tables["retrieval"] if r["method"] == m])
            for m in plan.methods()
        },
        generation=generations(local, all_citations=plan.arm in I_ARMS)
        if local
        else None,
        primary=decisions(primary) if primary else None,
        by_threshold={
            str(t): decisions([r for r in all_decisions if r["threshold"] == t])
            for t in plan.thresholds()
        }
        if primary
        else {},
        changed_pairs=len(changed),
        changed_consistency=ratio(sum(changed), len(changed)),
        failures=dict(Counter(r["failure"] for r in local if r["failure"])),
        query_bytes=sum(r["query_bytes"] for r in local) if local else None,
        response_bytes=sum(r["response_bytes"] for r in local) if local else None,
    )
    return summary, tables


def resource_row(manifest: dict) -> dict:
    resource_keys = "stage_a_s encoder_load_s model_load_s elapsed_s setup_s peak_rss_bytes peak_host_used_bytes peak_vram_mib peak_gpu_utilization_pct".split()
    return {k: manifest.get(k) for k in resource_keys}


def export(
    folder: Path, manifest: dict, recovery: Recovery, groups: list[Group]
) -> Path:
    plan = recovery.plan
    summary, tables = analyze(plan, groups, recovery.records)
    validate_manifest(manifest)
    folder.mkdir(parents=True, exist_ok=False)
    allowed = []

    def write(name: str, body: str) -> None:
        path = folder / name
        path.write_text(body)
        allowed.append(path)

    summary["status"] = manifest["status"]
    for name, data in [
        ("manifest", manifest),
        ("summary", summary),
        ("checkpoint", recovery.envelope(recovery.records)),
        (
            "failures",
            dict(
                phase=manifest["phase"],
                counts=summary["failures"],
                reason=manifest.get("reason"),
                failed=[
                    dict(
                        query_id=r["query_id"], client=r["client"], failure=r["failure"]
                    )
                    for r in tables["generation"]
                    if r["failure"]
                ],
            ),
        ),
    ]:
        write(name + ".json", json.dumps(data, allow_nan=False, indent=2))
    tables["resource"] = [resource_row(manifest)]
    for name, rows in tables.items():
        if not rows:
            continue
        path = folder / (name + "_metrics.csv")
        with path.open("w", newline="") as out:
            writer = csv.DictWriter(
                out, fieldnames=list(dict.fromkeys(k for row in rows for k in row))
            )
            writer.writeheader()
            writer.writerows(rows)
        allowed.append(path)
    report = [
        "# Synthetic FedRAG evaluation",
        "",
        f"Run `{manifest['run_id']}` · {manifest['status']}",
        f"Completed {summary['completed']} of {summary['planned']} query instances. Technical failures exclude a query from global scoring.",
        "",
        "| Scenario | Completed | Correct / answerable | Abstentions / decisions |",
        "|---|---:|---:|---:|",
    ]
    for r in tables["scenario"]:
        report.append(
            f"| {r['scenario']} | {r['completed']} | {r['correct']} / {r['em_n']} | {r['abstentions']} / {r['decisions']} |"
        )
    report.extend(
        [
            "",
            "Zero denominators are unavailable. Timings use seconds. Communication counts serialized inference bytes. Five logical clients share one host. See METRICS.md.",
        ]
    )
    write("report.md", "\n".join(report))
    write("METRICS.md", Path("docs/METRICS.md").read_text())
    allowed.extend(figures(folder, summary, tables, manifest))
    archive = folder.with_suffix(".zip")
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for file in allowed:
            z.write(file, file.relative_to(folder))
    return archive


def validate_manifest(manifest: dict) -> None:
    public = set(
        """        run_id timestamp phase status plan budget max_completion_calls prior_calls contract template_sha256 schema_sha256
        system_prompt_sha256 encoder encoder_revision threads workers max_tokens git_commit
        dependencies platform python lock_sha256 config_sha256 groups setup_s communication
        generation_method resources encoder_files_sha256 generator backend signature resumed
        runner_setup_s peak_rss_bytes peak_vram_mib peak_gpu_utilization_pct peak_host_used_bytes
        stage_a_s encoder_load_s retrieval_peak_kib encoder_version server_flags cuda_runtime_api
        model_load_s vram_growth_mib layers_offloaded layers_offloaded_observed
        layers_offloaded_expected vram_growth_required_mib gpu_validation_failure elapsed_s
        archive reason""".split()
    )
    if set(manifest) - public:
        raise ValueError("Unreviewed manifest field")
    nested = {
        "backend": "tag commit kind binary binary_sha256 library_sha256 cuda_toolkit compute",
        "generator": "repo revision filename sha256 size_bytes alias context parallel temperature",
        "resources": "gpu cpu_capacity cuda_driver_api ram_available_bytes cpu_affinity_count disk_total_bytes disk_free_bytes",
    }
    for key, fields in nested.items():
        if set(manifest.get(key, {})) - set(fields.split()):
            raise ValueError("Unreviewed runtime field")
    gpu = manifest.get("resources", {}).get("gpu", {})
    if set(gpu) - set(
        "name compute driver total_mib free_mib used_mib utilization_pct".split()
    ):
        raise ValueError("Unreviewed device field")
