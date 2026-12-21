"""Portable pilot measurements. Never package the private working tree."""

import csv
import io
import json
import os
import platform
import resource
import subprocess
import time
import uuid
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import torch

from .benchmark import build, evaluate, plan, prepared
from .heldout import paired_stats
from .local import Service, transport
from .pilot import WEIGHTS, Pilot, generator_file
from .retrieval import checksum
from .schema import digest, models


def table(rows: list[dict]) -> bytes:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=sorted({k for r in rows for k in r}))
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode()


def export(report: dict, dest: Path):
    data = {
        "manifest.json": json.dumps(
            report, sort_keys=True, allow_nan=False, indent=2
        ).encode(),
        "report.md": f"# {report['experiment']}\n\n{report['status']} · {report.get('completed', 0)} of {report.get('planned', 0)} complete.\n".encode(),
    }
    for key in ("routes", "scores"):
        data[key + ".csv"] = table(report.get(key, []))
    data["sha256.json"] = json.dumps(
        {k: digest(v) for k, v in data.items()}, sort_keys=True
    ).encode()
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp")
    with ZipFile(tmp, "w", compression=ZIP_DEFLATED) as z:
        for k, v in data.items():
            z.writestr(k, v)
    read(tmp)
    os.replace(tmp, dest)


def read(path: Path | io.BytesIO) -> dict:
    with ZipFile(path) as z:
        names = {"manifest.json", "report.md", "routes.csv", "scores.csv"}
        if (
            set(z.namelist()) != names | {"sha256.json"}
            or len(z.infolist()) != 5
            or sum(i.file_size for i in z.infolist()) > 64 * 1024**2
        ):
            raise ValueError("invalid pilot bundle")
        if {k: digest(z.read(k)) for k in names} != json.loads(z.read("sha256.json")):
            raise ValueError("integrity failure")
        return json.loads(z.read("manifest.json"))


def compare(left: dict, right: dict, metric: str) -> dict:
    if any(
        left[k] != right[k] for k in ("held", "corpus", "dataset", "planned", "split")
    ):
        raise ValueError("unmatched questions")

    def eligible(d):
        return {
            s["question"]: dict(s, scenario=str(s["question"]), variant=0)
            for s in d["scores"]
            if s["complete"] and s.get(metric) is not None
        }

    result = paired_stats(eligible(left), eligible(right), metric)
    result["planned"] = left["planned"]
    return result


def run(c: Pilot, dest: Path, raw: Path = Path("data/raw")) -> Path:
    start = time.perf_counter()
    run_id = uuid.uuid4().hex
    path = dest / (run_id + ".zip")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    report: dict = dict(
        run_id=run_id,
        protocol=c.protocol,
        experiment=c.experiment,
        status="partial",
        timestamp=datetime.now(timezone.utc).isoformat(),
        git=revision,
        dirty=bool(subprocess.check_output(["git", "status", "--porcelain"])),
        lock=checksum(Path("uv.lock")),
        dataset=c.dataset,
        split="demo" if c.dataset == "demo" else "dev",
        settings=c.model_dump(mode="json", exclude={"root", "redact"}),
        plan=plan(c),
        python=platform.python_version(),
        torch=str(torch.__version__),
        models={
            k: models[k][:2]
            for k in set(c.families or [c.encoder])
            | ({"reranker"} if c.rerank else set())
            if k in models
        },
        calls=0,
        central_calls=0,
        replay=False,
    )

    def checkpoint():
        report.update(
            seconds=time.perf_counter() - start,
            peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            peak_cuda_bytes=torch.cuda.max_memory_allocated()
            if c.device == "cuda"
            else None,
        )
        export(report, path)

    try:
        if c.generator == "endpoint" and c.contract != "retrieval":
            report["stage"] = "verify-generator"
            report["generator_file"] = generator_file(
                c.model_alias, Path(os.environ["FEDRAG_GGUF"])
            )
        report["stage"] = "prepare"
        m = prepared(c, raw)
        report.update(
            {
                k: m[k]
                for k in (
                    "partition",
                    "corpus",
                    "held",
                    "version",
                    "duplicates",
                    "empty",
                    "dispersion",
                )
            }
        )
        if c.hotpot_source:
            from importlib.metadata import version

            report.update(
                audit=m["audit"],
                weights_sha256=WEIGHTS.get(c.encoder),
                planned=c.limit,
                environment=dict(
                    cuda=torch.version.cuda,
                    device=torch.cuda.get_device_name()
                    if c.device == "cuda"
                    else "cpu",
                    packages={
                        name: version(name)
                        for name in (
                            "sentence-transformers",
                            "transformers",
                            "flwr",
                            "faiss-cpu",
                            "pyarrow",
                            "numpy",
                        )
                    },
                ),
            )
        report["raw_hashes"] = sorted(m["files"].values())
        report["clients"] = [
            {k: s[k] for k in ("documents", "validation", "pairs", "covered")}
            for s in m["clients"]
        ]
        report["stage"] = "training-and-refresh"
        ledger = c.root / "server/history.json"
        report["reused_rounds"] = (
            len(json.loads(ledger.read_text())) if ledger.exists() else 0
        )
        if c.hotpot_source:
            checkpoint()
        report["training"] = build(c, m["partition"])
        checkpoint()
        report["stage"] = "evaluation"
        with ExitStack() as stack:
            api = transport(c)
            if api:
                stack.enter_context(api)
            service = Service(c, api)
            try:
                evaluate(c, m, report["training"], service, report, checkpoint)
            finally:
                report["calls"] = service.calls["completion_attempts"]
        if c.hotpot_source:
            rounds = report["training"]["rounds"]
            report["timings"] = dict(
                training_s=sum(
                    sum(t["seconds"] for t in r["train"].values())
                    + r["aggregation_seconds"]
                    for r in rounds
                ),
                train_index_s=sum(
                    t["build_s"] for r in rounds for t in r["validation"].values()
                ),
                evaluation_index_s=sum(
                    t["build_s"] for t in report["training"]["sites"]
                ),
                retrieval_s=sum(t.get("retrieval_s", 0) for t in report["routes"]),
            )
        if report["completed"] == report["planned"]:
            report["stage"] = "done"
            report["status"] = "complete"
    except Exception as exc:
        report["status"] = "failed"
        if c.hotpot_source:
            report["error_type"] = type(exc).__name__
            if report["stage"] == "training-and-refresh" and ledger.exists():
                report["completed_rounds"] = json.loads(ledger.read_text())
    finally:
        checkpoint()
    return path
