"""Compare only matched, sanitized clean-pilot retrieval measurements."""

import io
import json
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from .benchmark import summarize
from .pilot_report import read, table
from .schema import digest

METRICS = {
    "recall1": ("hits1", "gold"),
    "recall5": ("hits5", "gold"),
    "recall10": ("hits10", "gold"),
    "fact_recall10": ("fact_hits", "facts"),
    "all_gold_at5": ("all5", None),
}
MEMBERS = {"frozen.zip", "fedprox.zip", "paired.csv", "study.json", "results.md"}


def matched(left: dict, right: dict):
    for k in (
        "partition",
        "held",
        "corpus",
        "audit",
        "version",
        "raw_hashes",
        "planned",
        "environment",
        "git",
        "lock",
        "models",
        "weights_sha256",
        "python",
        "torch",
    ):
        if left[k] != right[k]:
            raise ValueError("unmatched arms")
    settings = []
    for report, arm in zip((left, right), ("frozen", "fedprox"), strict=True):
        c = report["settings"].copy()
        if (
            c.pop("algorithm") != arm
            or c.get("hotpot_source") != "distractor-v1"
            or c["contract"] != "retrieval"
            or report["calls"]
            or report["central_calls"]
            or report["status"] not in ("partial", "complete")
        ):
            raise ValueError("invalid arm")
        c.pop("experiment")
        settings.append(c)
        scores = report["scores"]
        sites = c["clients"]
        routes = report["routes"]
        if (
            [s["question"] for s in scores] != list(range(report["planned"]))
            or len(routes) != sites * len(scores)
            or {(r["question"], r["site"]) for r in routes}
            != {(j, i) for j in range(len(scores)) for i in range(sites)}
            or any(
                r["status"] == "ok"
                and (r["requested"] != 10 or r["effective"] != min(10, r["candidates"]))
                for r in routes
            )
            or any(
                s["complete"]
                and any(
                    r["status"] != "ok"
                    for r in routes
                    if r["question"] == s["question"]
                )
                for s in scores
            )
            or report["completed"] != sum(s["complete"] for s in scores)
            or (report["status"] == "complete")
            != (report["completed"] == report["planned"])
            or summarize(scores) != report["summary"]
        ):
            raise ValueError("inconsistent route coverage")
    if settings[0] != settings[1]:
        raise ValueError("mismatched settings")
    rounds = right["training"]["rounds"]
    if len(rounds) != settings[0]["rounds"] or left["training"]["rounds"]:
        raise ValueError("wrong round count")
    version = rounds[0]["before"]
    seen: set[str] = set()
    for report in (left, right):
        if report is right:
            for j, r in enumerate(rounds, 1):
                if (
                    r["round"] != j
                    or r["before"] != version
                    or r["after"] == version
                    or not r["changed"]
                    or not r["trainers"]
                    or r["steps"] <= 0
                    or r["steps"]
                    != sum(t["selected"] for t in report["audit"]["fit_sites"])
                    or r["trainers"]
                    != sum(t["selected"] > 0 for t in report["audit"]["fit_sites"])
                    or not set(r["changed"]) <= set(r["trainable"])
                    or r["partition"] != report["audit"]["fit_partition"]
                    or r["configuration"] != report["plan"]["config"]
                    or len(set(r["indexes"]) - seen) != sites
                ):
                    raise ValueError("ineffective or stale round")
                seen.update(r["indexes"])
                version = r["after"]
        if len({x["index"] for x in report["indexes"]} - seen) != sites or any(
            x["model"] != version for x in report["indexes"]
        ):
            raise ValueError("stale evaluation indexes")
        seen.update(x["index"] for x in report["indexes"])


def comparison(left: dict, right: dict):
    matched(left, right)
    rows = []
    common: list[list[dict]] = [[], []]
    for a, b in zip(left["scores"], right["scores"], strict=True):
        row = dict(
            question=a["question"],
            frozen_complete=a["complete"],
            fedprox_complete=b["complete"],
        )
        if a["complete"] and b["complete"]:
            for k in ("gold", "facts"):
                if a[k] != b[k] or a[k] <= 0:
                    raise ValueError("inconsistent relevance denominators")
                row[k] = a[k]
            common[0].append(a)
            common[1].append(b)
            for metric, (hit, total) in METRICS.items():
                n = a[total] if total else 1
                row["frozen_" + metric] = a[hit] / n
                row["fedprox_" + metric] = b[hit] / n
                row["delta_" + metric] = (b[hit] - a[hit]) / n
        rows.append(row)
    study = dict(
        runtime=left["git"],
        lock=left["lock"],
        environment=left["environment"],
        audit=left["audit"],
        partition=left["partition"],
        held=left["held"],
        planned=len(rows),
        common=len(common[0]),
        missing=len(rows) - len(common[0]),
        signatures=[r["plan"]["config"] for r in (left, right)],
        paired=[summarize(items) for items in common],
    )
    md = [
        "# Phase 3K · HotpotQA pooled-context retrieval",
        f"Common complete questions {study['common']}/{len(rows)}. Missing pairs {study['missing']}.",
        "Yang et al. (2018), https://hotpotqa.github.io/ (CC BY-SA 4.0). First ten per split. "
        "In-process logical sites, IID seed 42, frozen then two FedProx rounds (μ 0.01). "
        "Hybrid reciprocal rank fusion. Union of each site's top k chunks. "
        "Micro recall on common questions. Supporting facts require exact whole sentences at ten. "
        "CSV deltas are FedProx minus frozen. Missing pairs have blank effects. "
        "Descriptive only. No generation, QA accuracy or official fullwiki score.",
        "| Common set | Frozen | FedProx |\n|---|---:|---:|",
    ]
    for k in ("recall1", "recall5", "recall10", "fact_recall", "all_gold_at5"):
        values = [s.get(k, dict(numerator=0, denominator=0)) for s in study["paired"]]
        md[-1] += (
            "\n| "
            + ("fact recall@10" if k == "fact_recall" else k)
            + " | "
            + " | ".join(f"{v['numerator']}/{v['denominator']}" for v in values)
            + " |"
        )
    for r in (left, right):
        md.append(
            f"{r['experiment']} completed {r['completed']}/{len(rows)}. Timings in seconds including reused rounds {r['timings']}. Peak RSS {r['peak_rss_kib']} KiB. Peak CUDA allocation {r['peak_cuda_bytes']} bytes."
        )
    return {
        "paired.csv": table(rows),
        "study.json": json.dumps(
            study, sort_keys=True, indent=2, allow_nan=False
        ).encode(),
        "results.md": ("\n\n".join(md) + "\n").encode(),
    }


def sums(data):
    return "".join(f"{digest(data[name])}  {name}\n" for name in sorted(data)).encode()


def verify(path: Path):
    with ZipFile(path) as z:
        if (
            len(z.infolist()) != len(MEMBERS) + 1
            or set(z.namelist()) != MEMBERS | {"SHA256SUMS"}
            or sum(x.file_size for x in z.infolist()) > 64 * 1024**2
        ):
            raise ValueError("invalid membership")
        data = {k: z.read(k) for k in MEMBERS}
        if sums(data) != z.read("SHA256SUMS"):
            raise ValueError("checksum mismatch")
        expected = comparison(
            read(io.BytesIO(data["frozen.zip"])), read(io.BytesIO(data["fedprox.zip"]))
        )
        if any(data[k] != v for k, v in expected.items()):
            raise ValueError("inconsistent paired report")
    return json.loads(data["study.json"])


def combine(left: Path, right: Path, dest: Path):
    data = comparison(read(left), read(right))
    data.update({"frozen.zip": left.read_bytes(), "fedprox.zip": right.read_bytes()})
    tmp = dest.with_suffix(".tmp")
    with ZipFile(tmp, "w", compression=ZIP_DEFLATED) as z:
        for k, v in data.items():
            z.writestr(k, v)
        z.writestr("SHA256SUMS", sums(data))
    study = verify(tmp)
    os.replace(tmp, dest)
    return study
