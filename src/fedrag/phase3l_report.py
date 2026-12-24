"""Aggregate only numeric outcomes and fixed diagnostics. No model output in exports."""

import json
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from .heldout import paired_stats
from .hotpot_pilot import fingerprint
from .pilot_report import table
from .schema import digest
from .snapshots import publish


def rate(n, d):
    return dict(numerator=n, denominator=d, value=n / d if d else None)


def total(rows, key):
    return sum(r.get(key) or 0 for r in rows)


def metrics(rows, planned):
    good = [r for r in rows if r["complete"]]
    n = len(good)
    out = dict(
        completion=rate(n, planned),
        failed=len(rows) - n,
        pending=planned - len(rows),
        supporting_em=None,
        supporting_f1=None,
        joint_em=None,
        joint_f1=None,
        genuine_semantic_conflicts=None,
        false_semantic_conflicts=None,
    )
    for key in (
        "em",
        "f1",
        "answered",
        "abstained",
        "unsupported",
        "all5",
        "all10",
        "all_shown",
        "insufficient",
        "no_votes",
        "incomplete_path",
        "conflict",
        "composition_conflict",
        "normalization_conflict",
        "value_disagreement",
        "composed",
        "correct_composition",
        "evidenced_composition",
    ):
        out[key] = rate(total(good, key), n)
    for key, num, den in (
        ("selective_accuracy", "em", "answered"),
        ("unsupported_among_answers", "unsupported", "answered"),
        ("composition_precision", "correct_composition", "cross_client"),
        ("recall1", "hits1", "gold"),
        ("recall5", "hits5", "gold"),
        ("recall10", "hits10", "gold"),
        ("fact_recall10", "fact_hits", "facts"),
        ("retrieved_fact_recall", "retrieved_facts", "facts"),
        ("shown_document_recall", "shown_docs", "gold"),
        ("shown_fact_recall", "shown_facts", "facts"),
        ("missing_fact_rate", "missing_facts", "facts"),
    ):
        out[key] = rate(total(good, num), total(good, den))
    return out


def clients(rows, planned):
    valid = [r for r in rows if r["status"] == "ok"]
    out = dict(
        completion=rate(len(valid), planned),
        failed=len(rows) - len(valid),
        pending=planned - len(rows),
    )
    for key in (
        "calls",
        "request_bytes",
        "response_bytes",
        "generation_s",
        "completion_s",
        "prompt_tokens",
        "completion_tokens",
    ):
        out[key] = total(rows, key)
    out["missing_usage"] = sum(
        bool(r["calls"])
        and (r.get("prompt_tokens") is None or r.get("completion_tokens") is None)
        for r in rows
    )
    for key in ("em", "f1", "answered"):
        out[key] = rate(total(valid, key), len(valid))
    for key, num, den in (
        ("citation_validity", "valid_citations", "citations"),
        ("citation_relevance", "relevant", "citations"),
        ("unsupported_claims", "unsupported_claims", "claims"),
        ("preservation", "preserved", "before_supported"),
        ("verifier_rejection", "filtered", "before_claims"),
        ("selective_accuracy", "em", "answered"),
    ):
        out[key] = rate(total(valid, num), total(valid, den))
    out["invalid_citation_routes"] = sum(
        r.get("failure", "").endswith(("unknown_citation", "missing_citation"))
        for r in rows
    )
    return out


def summarize(state):
    p = state["plan"]
    scores = [r for item in state["records"] for r in item["scores"]]
    routes = [r for item in state["records"] for r in item["routes"]]
    summary: dict = {}
    matched = {}
    for arm in p["arms"]:
        site_rows = [r for r in routes if r["arm"] == arm]
        info = summary[arm] = dict(
            local=clients(site_rows, p["questions"] * 5),
            sites=[
                clients([r for r in site_rows if r["site"] == i], p["questions"])
                for i in range(5)
            ],
        )
        info["local_by_placement"] = {
            group: clients([r for r in site_rows if r["placement"] == group], count * 5)
            for group, count in state["placement"].items()
        }
        for policy in p["policies"]:
            subset = [r for r in scores if r["arm"] == arm and r["policy"] == policy]
            info[policy] = metrics(subset, p["questions"])
            for group, count in state["placement"].items():
                info[policy][group] = metrics(
                    [r for r in subset if r["placement"] == group], count
                )
        matched[arm] = {
            r["question"]: dict(r, variant=0, scenario=str(r["question"]))
            for r in scores
            if r["arm"] == arm and r["policy"] == "strict" and r["complete"]
        }
    paired = []
    for arm in matched:
        if arm == "L1":
            continue
        a, b = ("L0", "L1") if arm == "L0" else ("L1", arm)
        for field in ("em", "f1", "answered", "unsupported"):
            result = paired_stats(matched[a], matched[b], field)
            paired.append(
                dict(left=a, right=b, missing=p["questions"] - result["n"], **result)
            )
    return summary, paired, routes, scores


def save(path, state):
    publish(path, dict(checksum=fingerprint(state), state=state))


def restore(path, signature):
    obj = json.loads(path.read_text())
    state = obj["state"]
    if fingerprint(state) != obj["checksum"] or state["signature"] != signature:
        raise ValueError("incompatible checkpoint")
    if "records" in state and len(state["records"]) > state["plan"]["questions"]:
        raise ValueError("excess records")
    return state


def files(state):
    if state["plan"].get("protocol") == "row-selection.v1":
        from . import phase3p_report

        reporter = phase3p_report
    elif "O1" in state["plan"]["arms"]:
        from . import phase3o_report

        reporter = phase3o_report
    elif "N1" in state["plan"]["arms"]:
        from . import phase3n_report

        reporter = phase3n_report
    elif "M0" in state["plan"]["arms"]:
        from . import phase3m_report

        reporter = phase3m_report
    else:
        reporter = None
    if reporter:
        summary, paired, routes, scores = reporter.summarize(state)
    else:
        summary, paired, routes, scores = summarize(state)
    meta = {k: v for k, v in state.items() if k != "records"}
    meta.update(
        summary=summary,
        study_calls=total(routes, "calls"),
        recorded_questions=len(state["records"]),
        unknown_calls=bool(
            state.get("interrupted")
            or state.get("pending_question") is not None
            or state.get("pending_check")
        ),
        check_calls=state.get("smoke", {}).get("completion_attempts", 0)
        + state.get("regression", {}).get("successful_calls", 0),
    )
    if meta["study_calls"] > state["plan"]["max_study_calls"]:
        raise ValueError("call cap exceeded")
    if reporter:
        md = reporter.report(meta, scores)
    else:
        md = markdown(state, summary)
    return {
        "manifest.json": json.dumps(
            meta, sort_keys=True, allow_nan=False, indent=2
        ).encode(),
        "routes.csv": table(routes),
        "scores.csv": table(scores),
        "paired.csv": table(paired),
        "results.md": ("\n\n".join(md) + "\n").encode(),
    }


def markdown(state, summary):
    md = [
        "# HotpotQA pooled-context development pilot",
        state["status"],
        "Five logical clients, per-site hybrid retrieval, budgeted local evidence and guarded claims. Strict quorum two. L1 is primary. Paired effects are right minus left. Partial cases are excluded from conditional scores. No official joint or supporting prediction score.",
        "Yang et al. (2018), https://hotpotqa.github.io/ · CC BY-SA 4.0",
        "| Arm | Complete | EM | F1 | Answered | Distributed EM | Co-located EM |\n|---|---:|---:|---:|---:|---:|---:|",
    ]
    for arm, s in summary.items():
        m = s["strict"]
        vals = [
            m["completion"],
            m["em"],
            m["f1"],
            m["answered"],
            m["distributed"]["em"],
            m["co-located"]["em"],
        ]
        md[-1] += (
            "\n| "
            + arm
            + " | "
            + " | ".join(f"{v['numerator']:.4g}/{v['denominator']}" for v in vals)
            + " |"
        )
    return md


def sums(data):
    return "".join(f"{digest(data[k])}  {k}\n" for k in sorted(data)).encode()


def verify(path: Path):
    names = {"manifest.json", "routes.csv", "scores.csv", "paired.csv", "results.md"}
    with ZipFile(path) as z:
        if (
            set(z.namelist()) != names | {"SHA256SUMS"}
            or len(z.infolist()) != 6
            or sum(i.file_size for i in z.infolist()) > 32 * 1024**2
        ):
            raise ValueError("invalid study archive")
        data = {k: z.read(k) for k in names}
        if sums(data) != z.read("SHA256SUMS"):
            raise ValueError("invalid study hashes")
        return json.loads(data["manifest.json"])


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
