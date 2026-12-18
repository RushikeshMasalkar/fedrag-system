"""Kaggle entry point. Run from the pinned checkout using the isolated CPU lock."""

import argparse
import json
import os
import platform
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from unittest.mock import patch

import check_bge_small as bge
import check_fedrag
from huggingface_hub import hf_hub_download

from fedrag import kaggle as kg
from fedrag import staged
from fedrag.retrieval import checksum
from fedrag.schema import Settings, models, words

REPO = "lmstudio-community/Qwen3-8B-GGUF"
REV = "07ebe812301319d9947477e3a94ab8aa587bb3af"
GGUF = "Qwen3-8B-Q4_K_M.gguf"
SIZE = 5027783968
SHA = "a7676d257b10f3ce23aedba45e64ba61a5aa295f0009d87c5627f6c026a8f35f"
CONFIG = Path("configs/kaggle.yaml")
ACTIONS = ("imports", "models", "backend", "preflight", "smoke", "experiment")


def profile(port: int) -> staged.Profile:
    p = staged.Profile.read(CONFIG)
    expected = Settings(
        encoder="small",
        generator="endpoint",
        batch=1,
        k=1,
        min_support=2,
        disclose=True,
        max_tokens=256,
    )
    if (
        p.profile != "research"
        or p.settings != expected
        or p.workers != 1
        or p.threads != 1
        or p.fixture != Path("configs/synthetic/parcel")
        or len(p.services) != 1
        or p.services[0].revision != REV
        or p.services[0].model != "qwen3-8b"
        or p.services[0].key_env != "FEDRAG_SESSION_KEY"
        or p.services[0].url != "http://127.0.0.1:8080/v1"
        or len(p.queries()) != 1
    ):
        raise kg.Blocked(
            "Unexpected pilot profile. Restore the reviewed configuration."
        )
    p.services[0].url = f"http://127.0.0.1:{kg.port_number(port)}/v1"
    return p


def compatibility() -> dict:
    import faiss
    import numpy as np
    import torch
    from sentence_transformers import SentenceTransformer
    from transformers import AutoTokenizer

    if (
        sys.version_info[:2] != (3, 11)
        or sys.platform != "linux"
        or torch.version.cuda
        or not callable(SentenceTransformer)
        or not callable(AutoTokenizer)
    ):
        raise kg.Blocked("Use the isolated Linux Python 3.11 CPU profile.")
    index = faiss.IndexFlatIP(384)
    index.add(np.zeros((1, 384), dtype=np.float32))
    return {
        name: version(name)
        for name in (
            "faiss-cpu",
            "torch",
            "numpy",
            "sentence-transformers",
            "transformers",
            "huggingface-hub",
            "pydantic",
            "psutil",
            "rank-bm25",
            "httpx",
            "pyyaml",
            "scikit-learn",
        )
    }


def obtain(
    repo: str,
    revision: str,
    filename: str,
    size: int,
    fingerprint: str,
    cache: Path,
    inputs: Path | None,
    fetch: bool,
) -> tuple[Path, str]:
    if inputs is not None:
        path = inputs / filename
    else:
        try:
            path = Path(
                hf_hub_download(
                    repo,
                    filename,
                    revision=revision,
                    cache_dir=cache,
                    token=False,
                    local_files_only=not fetch,
                )
            )
        except Exception:
            raise kg.Blocked(
                "Missing pinned file or interrupted download. Enable Internet and retry the model cell with downloads allowed."
            ) from None
    if not path.is_file():
        raise kg.Blocked("Missing attached file. Check the selected input directory.")
    try:
        return path, bge.verify_file(path, size, fingerprint)
    except ValueError:
        raise kg.Blocked(
            "Model size or fingerprint mismatch. Select a verified input or a fresh cache."
        ) from None


def encoder_files(
    args: argparse.Namespace, root: Path, report: dict, *, include_gguf: bool
) -> None:
    if (
        models["small"] != [bge.MODEL, bge.REVISION, "MIT", 384, 512]
        or SHA != check_fedrag.QWEN_SHA
    ):
        raise kg.Blocked("Model manifest mismatch.")
    fetch = args.action == "models" and args.download
    cache = args.cache / "weights"
    if fetch:
        cache.mkdir(exist_ok=True)
        required = 0
        for repo, rev, name, size, folder in [
            *([(REPO, REV, GGUF, SIZE, args.qwen_input)] if include_gguf else []),
            *[
                (bge.MODEL, bge.REVISION, k, v[0], args.bge_input)
                for k, v in bge.FILES.items()
            ],
        ]:
            if (
                folder is None
                and not (
                    cache
                    / ("models--" + repo.replace("/", "--"))
                    / "snapshots"
                    / rev
                    / name
                ).is_file()
            ):
                required += size
        if required + kg.GIB > shutil.disk_usage(cache).free:
            raise kg.Blocked("Insufficient disk for pinned model downloads.")
    # Give the spawned encoder a clean, offline Hub view of only verified files.
    snapshot = (
        root
        / "hub"
        / ("models--" + bge.MODEL.replace("/", "--"))
        / "snapshots"
        / bge.REVISION
    )
    hashes = {}
    for filename, (size, fingerprint) in bge.FILES.items():
        path, hashes[filename] = obtain(
            bge.MODEL,
            bge.REVISION,
            filename,
            size,
            fingerprint,
            cache,
            args.bge_input,
            fetch,
        )
        link = snapshot / filename
        link.parent.mkdir(exist_ok=True, parents=True)
        link.symlink_to(path.resolve())
    report["encoder_files_sha256"] = hashes


def weights(args: argparse.Namespace, root: Path, report: dict) -> Path:
    encoder_files(args, root, report, include_gguf=True)
    model, sha = obtain(
        REPO,
        REV,
        GGUF,
        SIZE,
        SHA,
        args.cache / "weights",
        args.qwen_input,
        args.action == "models" and args.download,
    )
    report.update(
        generator=dict(
            repo=REPO,
            revision=REV,
            filename=GGUF,
            sha256=sha,
            size_bytes=SIZE,
            alias="qwen3-8b",
            context=2048,
            parallel=1,
            temperature=0,
        ),
    )
    return model


def smoke(p: staged.Profile, report: dict) -> None:
    """Exercise the same generator and validate a fresh, opaque local citation."""
    service = p.services[0]
    metrics = dict(completion_attempts=0, completion_responses=0)
    report["smoke"] = metrics
    handle = uuid.uuid4().hex
    marker = "item-" + uuid.uuid4().hex[:6]
    with service.connect() as api:
        generate = staged.generator(
            p.settings,
            direct_answer=True,
            local_api=api,
            local_model=service.model,
            metrics=metrics,
        )
        result = generate(
            "What is the item code? Return only the code.",
            [dict(handle=handle, text=f"The item code is {marker}.")],
        )
    claims = result["claims"]
    if (
        len(claims) != 1
        or claims[0]["sources"] != [handle]
        or claims[0]["value"] != marker
    ):
        raise ValueError("Smoke contract failed")
    metrics.update(correct=True, citations_valid=True)


def retrieve(p: staged.Profile, root: Path, report: dict) -> dict:
    report["phase"] = "retrieval"
    with patch.dict(
        os.environ,
        HF_HUB_CACHE=str(root / "hub"),
        HF_HUB_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
        SENTENCE_TRANSFORMERS_HOME=str(root / "hub"),
    ):
        stage = check_fedrag.retrieval_process(p, report["run_id"], root)
    report.update(
        encoder_version=stage["version"],
        retrieval_peak_kib=stage["peak_kib"],
        retrieval_clients=[
            {k: r[k] for k in ("client", "build_s", "retrieval_s")}
            for r in stage["receipts"]
        ],
    )
    report["phase"] = "handoff"
    staged.verify(p, report["run_id"], root, stage, p.queries())
    if p.fingerprint() != report["fixture_sha256"]:
        raise ValueError("Fixture changed")
    return stage


def experiment(p: staged.Profile, root: Path, stage: dict, report: dict) -> None:
    def send(i: int, number: int, wire: bytes, metric: dict) -> bytes:
        return staged.local_response(
            p, root, stage["receipts"][i], number, wire, metric
        )

    qs = p.queries()
    answers = staged.coordinate(p, qs, report, send)
    staged.summarize(report)
    rows = report["responses"]
    calls = report["completion_attempts"]
    successful = sum(
        m["completion_attempts"] == 1 and m["failure"] is None for m in rows
    )
    prompt, completion = report["prompt_tokens"], report["completion_tokens"]
    report.update(
        successful_calls=successful,
        failed_calls=calls - successful,
        egress_valid_count=sum(m["egress_valid"] is True for m in rows),
        communication_bytes=report["query_bytes"] + report["response_bytes"],
        total_tokens=None
        if prompt is None or completion is None
        else prompt + completion,
        citations_valid_count=sum(m["citations_valid"] is True for m in rows),
        packets_with_claims=sum(m["abstained"] is False for m in rows),
    )
    if successful != report["client_queries_planned"] or report["generation_failures"]:
        raise ValueError("Incomplete generation")
    labels = p.fixture / "labels.json"
    expected = json.loads(labels.read_text())
    report["label_sha256"] = checksum(labels)
    if set(expected) != {q.id for q in qs}:
        raise ValueError("Unscored fixture")
    for q, answer, metric in zip(qs, answers, report["aggregates"], strict=True):
        metric["correct"] = bool(answer["answer"]) and words(answer["answer"]) == words(
            expected[q.id]
        )
        metric["support_count"] = len(
            {i for group in metric["supporting_clients"] for i in group}
        )
    report["correct_queries"] = sum(m["correct"] for m in report["aggregates"])


def execute(args: argparse.Namespace, root: Path, report: dict) -> None:
    report["phase"] = "environment"
    p = profile(args.port)
    report.update(staged.manifest(p, report["run_id"]))
    report.update(
        dependencies=compatibility(),
        config_file_sha256=checksum(CONFIG),
        lock_sha256=checksum(Path("uv.lock")),
        git_commit=subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
    )
    if subprocess.check_output(["git", "status", "--porcelain"]):
        raise kg.Blocked("Use a clean checkout for reproducible execution.")
    if args.action == "imports":
        return
    args.cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    report["phase"] = "resources"
    info = kg.resources(args.cache)
    device = info["gpu"]["uuid"]
    report["resources"] = {
        **info,
        "gpu": {k: v for k, v in info["gpu"].items() if k != "uuid"},
    }
    if args.action == "backend":
        report["phase"] = "backend"
        _, report["backend"] = kg.backend(args.cache, info, True)
        return
    report["phase"] = "weights"
    model = weights(args, root, report)
    if args.action == "models":
        return
    report["phase"] = "backend"
    binary, report["backend"] = kg.backend(args.cache, info, False)
    if args.action == "preflight":
        return
    start = time.perf_counter()
    report["runner_setup_s"] = start - report.pop("_start")
    try:
        with kg.monitor(device, report):
            if args.action == "experiment":
                stage = retrieve(p, root, report)
            report["phase"] = "server"
            with kg.serving(binary, model, p.services[0], root, device, report):
                report["phase"] = args.action
                if args.action == "smoke":
                    smoke(p, report)
                else:
                    experiment(p, root, stage, report)
    finally:
        report["elapsed_s"] = time.perf_counter() - start


def run(args: argparse.Namespace) -> dict:
    start = time.perf_counter()
    report = dict(
        run_id=uuid.uuid4().hex,
        action=args.action,
        timestamp=datetime.now(timezone.utc).isoformat(),
        platform=platform.system(),
        python=platform.python_version(),
        status="blocked",
        phase="consent",
        _start=start,
    )
    try:
        if not args.confirm_synthetic:
            raise kg.Blocked("Confirm synthetic-only use in cell 2.")
        with tempfile.TemporaryDirectory(prefix="fedrag-private-") as tmp:
            execute(args, Path(tmp), report)
        report.update(status="completed", phase="complete")
    except kg.Blocked as exc:
        report["reason"] = str(exc)
    except KeyboardInterrupt:
        report["status"] = "interrupted"
    except Exception:
        report.update(
            status="failed",
            reason={
                "smoke": "Structured output, model identity, answer or citation invalid.",
                "experiment": "Incomplete or rejected responses. Inspect sanitized client metrics.",
                "handoff": "Stale or inconsistent local indexes. Restart the experiment.",
                "retrieval": "Check the pinned encoder cache and CPU environment.",
                "environment": "Check imports, Git checkout, profile and lock compatibility.",
                "server": "Could not launch or validate loopback service.",
            }.get(
                report["phase"],
                "Check storage, connectivity and the current setup stage.",
            ),
        )
    report.pop("_start", None)
    report["runner_s"] = time.perf_counter() - start
    return report


def interrupt(*_: object) -> None:
    raise KeyboardInterrupt


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=ACTIONS)
    parser.add_argument("--confirm-synthetic", action="store_true")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    for name in ("bge", "qwen"):
        parser.add_argument(f"--{name}-input", type=Path)
    args = parser.parse_args()
    signal.signal(signal.SIGTERM, interrupt)
    with args.report.open("x") as out:
        result = run(args)
        json.dump(result, out, indent=2, allow_nan=False)
    if result["status"] != "completed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
