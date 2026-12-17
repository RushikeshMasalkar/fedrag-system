"""Synthetic staged FedRAG validation. Preflight never loads either model."""

import argparse
import json
import multiprocessing
import os
import resource
import subprocess
import tempfile
import threading
import time
import uuid
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import check_bge_small as bge
import check_qwen as qwen
import psutil
import torch

from fedrag import endpoint, staged
from fedrag.retrieval import checksum

QWEN_SHA = "a7676d257b10f3ce23aedba45e64ba61a5aa295f0009d87c5627f6c026a8f35f"
GIB_KIB = 1024**2
PAGING_COMMAND = (
    "(Get-CimInstance "
    "Win32_PerfFormattedData_PerfOS_Memory).PagesOutputPersec"
)


class Blocked(Exception):
    pass


def memory_gate(report: dict, minimum: float) -> None:
    for sample in range(3):
        if sample:
            time.sleep(1)
        available = qwen.available_kib()
        report["windows_samples_kib"].append(available)
        if available < minimum * GIB_KIB:
            raise Blocked("Windows memory below planning floor")
    if int(qwen.windows(PAGING_COMMAND)) > 0:
        raise Blocked("Windows paging out")


def wait_for_generation_memory(
    report: dict,
    minimum: float,
    wait_seconds: float,
    poll_seconds: int,
    stable_samples: int,
    on_eligible: Callable[[], None],
) -> None:
    """Wait for stable Windows RAM and paging eligibility before generation."""
    started = time.monotonic()
    deadline = started + wait_seconds
    next_progress = started + 15
    floor_kib = minimum * GIB_KIB
    safe_samples = 0
    report["generation_eligible"] = False

    def sample() -> bool:
        nonlocal safe_samples
        try:
            available = qwen.available_kib()
        except (OSError, ValueError, subprocess.SubprocessError):
            raise Blocked("Windows memory measurement failed") from None
        if not isinstance(available, int) or available < 0:
            raise Blocked("Windows memory measurement failed")
        report["windows_samples_kib"].append(available)
        report["generation_memory_checks"] += 1
        current_minimum = report["generation_memory_min_available_kib"]
        report["generation_memory_min_available_kib"] = (
            available if current_minimum is None else min(current_minimum, available)
        )
        current_maximum = report["generation_memory_max_available_kib"]
        report["generation_memory_max_available_kib"] = (
            available if current_maximum is None else max(current_maximum, available)
        )
        report["generation_memory_final_available_kib"] = available
        eligible = available >= floor_kib
        if eligible:
            try:
                eligible = int(qwen.windows(PAGING_COMMAND)) == 0
            except (OSError, ValueError, subprocess.SubprocessError):
                raise Blocked("Windows paging measurement failed") from None
        safe_samples = safe_samples + 1 if eligible else 0
        report["generation_memory_consecutive_safe_samples"] = safe_samples
        return eligible

    try:
        while True:
            sample()
            if safe_samples >= stable_samples:
                on_eligible()
                if sample():
                    report["generation_eligible"] = True
                    report["generation_memory_consecutive_safe_samples"] = safe_samples
                    return

            now = time.monotonic()
            if now >= deadline:
                report["generation_memory_timed_out"] = True
                raise Blocked("Windows memory did not recover before generation timeout")
            if now >= next_progress:
                available = report["generation_memory_final_available_kib"]
                available_gib = available / GIB_KIB if available is not None else 0
                elapsed = now - started
                print(
                    "Waiting for Windows RAM: "
                    f"{elapsed:.0f}/{wait_seconds:.0f}s, "
                    f"{available_gib:.2f} GiB available, "
                    f"{safe_samples}/{stable_samples} safe samples"
                )
                next_progress += 15
            time.sleep(min(poll_seconds, deadline - now))
    finally:
        report["generation_memory_wait_duration_s"] = time.monotonic() - started


def laptop_ready(home: Path, loaded: bool = False) -> None:
    qwen.preflight(home)
    with endpoint.client() as api:
        if (
            str(api.base_url).rstrip("/") != qwen.BASE
            or endpoint.model_id() != qwen.MODEL
        ):
            raise Blocked("Unexpected model configuration")
        if qwen.MODEL not in endpoint.models_available(api):
            raise Blocked("Required model unavailable")
        instances = qwen.instance(api)
        if loaded:
            if len(instances) != 1 or instances[0]["config"]["context_length"] != 2048:
                raise Blocked("Unexpected active model")
        elif instances:
            raise Blocked("Cold start requires unloaded Qwen")


def retrieval_process(p: staged.Profile, run_id: str, root: Path) -> dict:
    with ProcessPoolExecutor(
        max_workers=1, mp_context=multiprocessing.get_context("spawn")
    ) as pool:
        return pool.submit(staged.retrieve, p, run_id, root).result()


def execute(p: staged.Profile, report: dict, dry: bool, confirmed: bool) -> None:
    laptop = p.profile == "laptop"
    report["phase"] = "preflight"
    report["linux_available_kib"] = psutil.virtual_memory().available // 1024
    report["windows_samples_kib"] = []
    if p.settings.encoder == "small":
        report["encoder_files"] = bge.prepare_files(False)
    if p.settings.device == "cuda" and not torch.cuda.is_available():
        raise Blocked("CUDA unavailable")
    if laptop:
        profile = qwen.windows("$env:USERPROFILE")
        home = (
            Path(subprocess.check_output(["wslpath", "-u", profile], text=True).strip())
            / ".lmstudio"
        )
        report.update(
            generators=[
                dict(model=qwen.MODEL, revision="Q4_K_M", expected_sha256=QWEN_SHA)
            ],
            context=2048,
            parallel=1,
            retrieval_floor_gib=4,
            generation_floor_gib=8.5,
        )
        laptop_ready(home)
        if report["linux_available_kib"] < 2 * GIB_KIB:
            raise Blocked("WSL memory below retrieval floor")
        memory_gate(report, report["retrieval_floor_gib"])
        report["generation_floor_met_at_preflight"] = (
            min(report["windows_samples_kib"])
            >= report["generation_floor_gib"] * GIB_KIB
        )
    else:
        report["generators"] = [
            dict(model=s.model, revision=s.revision) for s in p.services
        ]
        for service in p.services:
            with service.connect() as api:
                if service.model not in endpoint.models_available(api):
                    raise Blocked("Research model unavailable")
    if dry:
        report["status"] = "preflight_only"
        return
    if not confirmed:
        raise Blocked("Manual privacy confirmation required")
    qs = p.queries()
    run_id = report["run_id"]
    with tempfile.TemporaryDirectory(prefix="fedrag-", dir="/tmp") as folder:
        root = Path(folder)
        report["phase"] = "retrieval"
        stage = retrieval_process(p, run_id, root)
        report.update(
            encoder_version=stage["version"],
            retrieval_peak_kib=stage["peak_kib"],
            retrieval_clients=[
                {k: v for k, v in r.items() if k != "seal"} for r in stage["receipts"]
            ],
        )
        report["phase"] = "handoff"
        staged.verify(p, run_id, root, stage, qs)
        if p.fingerprint() != report["fixture_sha256"]:
            raise Blocked("Fixture changed")
        if laptop:
            report["phase"] = "generation_preflight"
            weights = Path(
                os.environ.get(
                    "FEDRAG_GGUF",
                    "/mnt/e/AI_Models/lmstudio-community/Qwen3-8B-GGUF/Qwen3-8B-Q4_K_M.gguf",
                )
            )
            if checksum(weights) != QWEN_SHA:
                raise Blocked("Unexpected GGUF fingerprint")
            report["generators"][0]["sha256"] = QWEN_SHA
            laptop_ready(home)

            def recheck_generation_prerequisites() -> None:
                staged.verify(p, run_id, root, stage, qs)
                if p.fingerprint() != report["fixture_sha256"]:
                    raise Blocked("Fixture changed")
                if checksum(weights) != QWEN_SHA:
                    raise Blocked("Unexpected GGUF fingerprint")
                laptop_ready(home)

            report["phase"] = "generation_memory_wait"
            wait_for_generation_memory(
                report,
                report["generation_floor_gib"],
                p.generation_memory_wait_seconds,
                p.generation_memory_poll_seconds,
                p.generation_memory_stable_samples,
                recheck_generation_prerequisites,
            )
            with endpoint.client() as api:
                if qwen.instance(api):
                    raise Blocked("Concurrent model load")
                qwen.load_instance(home, api)
        report["phase"] = "generation"

        def send(i: int, n: int, wire: bytes, metric: dict) -> bytes:
            if laptop:
                remaining = qwen.available_kib()
                report["windows_samples_kib"].append(remaining)
                if remaining < GIB_KIB:
                    raise Blocked("Insufficient generation headroom")
                laptop_ready(home, loaded=True)
            return staged.local_response(p, root, stage["receipts"][i], n, wire, metric)

        staged.coordinate(p, qs, report, send)
        report["phase"] = "complete"
        report["status"] = (
            "failed" if any(r["failure"] for r in report["responses"]) else "passed"
        )


def run(
    p: staged.Profile, dry: bool, confirmed: bool, results: Path = Path("results")
) -> dict:
    start = time.monotonic()
    run_id = uuid.uuid4().hex
    report = staged.manifest(p, run_id)
    report.update(
        timestamp=datetime.now(timezone.utc).isoformat(),
        status="failed",
        dry_run=dry,
        privacy_confirmed=confirmed,
        windows_samples_kib=[],
        retrieval_peak_kib=None,
        generation_memory_wait_duration_s=0.0,
        generation_memory_checks=0,
        generation_memory_min_available_kib=None,
        generation_memory_max_available_kib=None,
        generation_memory_final_available_kib=None,
        generation_memory_consecutive_safe_samples=0,
        generation_memory_timed_out=False,
        generation_eligible=None,
        retrieval_repeated=False,
    )
    dest = results / run_id
    dest.mkdir(parents=True)
    readings: list[int] = []
    stop = threading.Event()
    watcher = threading.Thread(target=qwen.monitor, args=(stop, readings), daemon=True)
    if p.profile == "laptop":
        watcher.start()
    try:
        execute(p, report, dry, confirmed)
    except Blocked as error:
        report.update(status="blocked", reason=str(error))
    except KeyboardInterrupt:
        report.update(status="interrupted")
    except Exception as error:
        report.update(reason=type(error).__name__)
    finally:
        stop.set()
        if watcher.ident is not None:
            watcher.join()
        staged.summarize(report)
        report.update(
            elapsed_s=time.monotonic() - start,
            minimum_windows_available_kib=min(
                readings + report["windows_samples_kib"], default=None
            ),
            parent_peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        )
        tmp = dest / "report.tmp"
        tmp.write_text(json.dumps(report, indent=2))
        tmp.replace(dest / "report.json")
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("configs/staged.yaml"))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--confirm-privacy",
        action="store_true",
        help="Confirm redaction on and all content, token, verbose and disk logging, LAN, CORS and MCP off",
    )
    args = parser.parse_args()
    os.umask(0o077)
    os.environ.update(
        HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false"
    )
    try:
        profile = staged.Profile.read(args.config)
        report = run(profile, args.dry_run, args.confirm_privacy)
    except Exception as exc:
        raise SystemExit(
            f"Configuration or report error ({type(exc).__name__})"
        ) from None
    print(
        "results/" + report["run_id"] + "/report.json",
        report["status"],
        report["phase"],
        report.get("reason", ""),
        report["completion_attempts"],
        "completion attempts",
    )
    if report.get("generation_floor_met_at_preflight") is False and args.dry_run:
        print("Retrieval memory check passed. Windows RAM below generation floor.")
    if report["status"] not in {"passed", "preflight_only"}:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
