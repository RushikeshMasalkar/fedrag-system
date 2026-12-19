"""Phase 3F. All runtime inputs are generated from reviewed synthetic profiles."""

import argparse
import json
import platform
import signal
import subprocess
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import check_fedrag_kaggle as pilot

from fedrag import kaggle as kg
from fedrag import staged
from fedrag.comparison import export_study
from fedrag.evaluation_runner import pipeline
from fedrag.generation import generation_schema, system_prompt
from fedrag.reporting import Recovery, atomic, export
from fedrag.retrieval import checksum
from fedrag.scenarios import I_ARMS, J_SOURCE, Plan, estimate, generate, hashed
from fedrag.schema import digest
from fedrag.study import Study, contracts, design


def parse(argv: list[str] | None = None) -> argparse.Namespace:
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=("plan", "models", "preflight", "run"))
    cli.add_argument(
        "--profile",
        choices=("heldout", "diagnostic", "pilot", "standard", "extended"),
        default="pilot",
    )
    cli.add_argument("--seeds", type=int, nargs="+")
    cli.add_argument("--retrieval", choices=("hybrid", "bm25", "dense"))
    for key in ("k", "min-support", "candidates", "chunk", "overlap"):
        cli.add_argument("--" + key, type=int)
    for option in (
        "compare",
        "ablate",
        "retrieval-only",
        "allow-large",
        "allow-heldout",
        "confirm-frozen",
        "confirm-synthetic",
        "download",
        "resume",
    ):
        cli.add_argument("--" + option, action="store_true")
    cli.add_argument(
        "--cache", type=Path, default=Path("/tmp/fedrag-pilot/fedrag-models")
    )
    cli.add_argument(
        "--output", type=Path, default=Path("/kaggle/working/fedrag-results")
    )
    cli.add_argument("--port", type=int, default=0)
    cli.add_argument("--setup-seconds", type=float, default=0.0)
    for key in (
        "bge-input",
        "qwen-input",
        "report",
        "progress",
        "resume-from",
        "checkpoint",
    ):
        cli.add_argument("--" + key, type=Path)
    cli.add_argument(
        "--arms",
        nargs="+",
        choices=(
            "E0",
            "E1",
            "E2",
            "E3",
            "E4",
            "IR",
            "H0",
            "H1",
            "H2",
            "H3",
            "H4",
            "H5",
            *I_ARMS,
            *J_SOURCE,
        ),
    )
    cli.add_argument("--replay", action="store_true")
    return cli.parse_args(argv)


def execute(args: argparse.Namespace, root: Path, manifest: dict) -> None:
    if (
        args.profile == "heldout"
        and args.action != "plan"
        and not (args.allow_heldout and args.confirm_frozen and args.confirm_synthetic)
    ):
        raise kg.Blocked("Explicit heldout and freeze consent required")
    if args.profile in ("heldout", "diagnostic") and not getattr(args, "arms", None):
        raise ValueError("Diagnostic execution requires explicit study arms")
    options = {
        k: v
        for k, v in vars(args).items()
        if k in Plan.model_fields and k != "profile" and v is not None
    }
    if getattr(args, "arms", None):
        if (
            args.seeds
            or args.ablate
            or any(
                getattr(args, k) is not None
                for k in (
                    "retrieval",
                    "min_support",
                    "k",
                    "candidates",
                    "chunk",
                    "overlap",
                )
            )
            or (args.retrieval_only and args.arms != ["IR"])
        ):
            raise ValueError("Use only the frozen arm settings")
        plans, groups, budget = design(
            args.profile, root, args.arms, args.replay, args.compare
        )
        plan = next(iter(plans.values()))
        manifest["contracts"] = contracts(plans)
    else:
        plan = Plan.read(args.profile, **options)
        groups = generate(plan, root / "fixtures")
        budget = estimate(plan, groups)
    manifest.update(plan=plan.model_dump(), budget=budget)
    if args.action == "plan":
        manifest.update(status="planned", phase="plan")
        return
    if not args.confirm_synthetic or (
        args.action == "run"
        and (
            plan.profile in ("standard", "extended")
            or (plan.arm in I_ARMS and plan.profile == "pilot")
        )
        and not args.allow_large
    ):
        raise kg.Blocked(
            "Confirm synthetic use and explicitly opt in for larger workloads."
        )
    manifest["phase"] = "environment"
    base = pilot.profile(args.port)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if subprocess.check_output(["git", "status", "--porcelain"]):
        raise kg.Blocked("Use a clean project checkout.")
    provenance = staged.manifest(base, manifest["run_id"])
    manifest.update(
        {
            k: provenance[k]
            for k in (
                "contract",
                "template_sha256",
                "schema_sha256",
                "encoder",
                "encoder_revision",
                "threads",
                "workers",
                "max_tokens",
            )
        }
    )
    manifest.update(
        git_commit=commit,
        dependencies=pilot.compatibility(),
        platform=platform.system(),
        python=platform.python_version(),
        lock_sha256=checksum(Path("uv.lock")),
        config_sha256=hashed([plan.model_dump(), checksum(pilot.CONFIG)]),
        groups={g.name: g.fingerprint for g in groups},
        setup_s=args.setup_seconds,
        communication="simulated serialized inference bytes",
        generation_method=plan.retrieval if not plan.retrieval_only else None,
    )
    manifest["phase"] = "resources"
    args.cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = kg.resources(args.cache)
    device = info["gpu"]["uuid"]
    manifest["resources"] = {
        **info,
        "gpu": {k: v for k, v in info["gpu"].items() if k != "uuid"},
    }
    manifest["phase"] = "weights"
    if plan.retrieval_only:
        pilot.encoder_files(args, root, manifest, include_gguf=False)
    else:
        model = pilot.weights(args, root, manifest)
    if args.action == "models":
        manifest.update(status="completed", phase="models")
        return
    if not plan.retrieval_only:
        manifest["phase"] = "backend"
        binary, manifest["backend"] = kg.backend(args.cache, info, False)
    if args.action == "preflight":
        manifest.update(status="completed", phase="preflight")
        return
    if getattr(args, "arms", None):

        def service():
            return kg.serving(binary, model, base.services[0], root, device, manifest)

        run_study(args, root, manifest, plans, groups, base, device, service)
        return
    if not plan.retrieval_only:
        prompt = system_prompt(
            generation_schema(True), synthesis=False, direct_answer=True, qwen=True
        )
        manifest["system_prompt_sha256"] = digest(prompt.encode())
    identity = hashed(
        [
            commit,
            manifest["config_sha256"],
            budget["dataset_sha256"],
            manifest["encoder_files_sha256"],
            manifest.get("generator"),
            kg.COMMIT,
            manifest["template_sha256"],
            manifest.get("system_prompt_sha256"),
            manifest["contract"],
            manifest["schema_sha256"],
            manifest["dependencies"],
        ]
    )
    manifest.update(phase="checkpoint", signature=identity)
    checkpoint = (
        args.checkpoint or args.cache.parent / "evaluation-checkpoints" / identity
    )
    if not args.resume:
        checkpoint = checkpoint / manifest["run_id"]
    recovery = Recovery(checkpoint, identity, plan, groups)
    if args.resume:
        recovery.load()
    if args.resume_from:
        existing = set(recovery.records)
        recovery.load(args.resume_from)
        for qid in recovery.records.keys() - existing:
            recovery.save(qid)
    initial = len(recovery.records)
    manifest["resumed"] = initial
    start = time.perf_counter()
    manifest["runner_setup_s"] = start - manifest.pop("_start")

    def progress(scenario: str, records: dict) -> None:
        count = len(records)
        elapsed = time.perf_counter() - start
        rate = (count - initial) / elapsed
        ok = sum(r["query"]["complete"] for r in records.values())
        total = budget["questions"]
        data = dict(
            scenario=scenario,
            processed=count,
            planned=total,
            percent=round(100 * count / total, 1),
            success=ok,
            failed=count - ok,
            elapsed_s=round(elapsed, 1),
            queries_per_min=round(rate * 60, 2),
            eta_s=round((total - count) / rate),
            peak_vram_mib=manifest.get("peak_vram_mib"),
            available_ram_mib=kg.available() // 2**20,
        )
        if args.progress:
            atomic(args.progress, data)
        else:
            print(json.dumps(data), flush=True)

    def serve():
        return kg.serving(binary, model, base.services[0], root, device, manifest)

    try:
        with kg.monitor(device, manifest):
            pipeline(
                base,
                plan,
                groups,
                root,
                manifest,
                recovery.records,
                serve,
                recovery.save,
                progress,
            )
        complete = sum(r["query"]["complete"] for r in recovery.records.values())
        manifest.update(
            status="completed" if complete == budget["questions"] else "partial",
            phase="complete",
        )
    except (KeyboardInterrupt, Exception) as exc:
        manifest.update(
            status="interrupted" if isinstance(exc, KeyboardInterrupt) else "failed",
            reason=str(exc)
            if isinstance(exc, kg.Blocked)
            else "Interrupted or failed stage. Resume after checking resources.",
        )
    manifest["elapsed_s"] = time.perf_counter() - start
    manifest["archive"] = manifest["run_id"] + ".zip"
    export(args.output / manifest["run_id"], manifest, recovery, groups)


def run_study(args, root, manifest, plans, groups, base, device, service):
    manifest["phase"] = "checkpoint"
    manifest["config_sha256"] = hashed(
        [manifest["config_sha256"], {a: p.model_dump() for a, p in plans.items()}]
    )
    identity = hashed(
        [
            manifest[k]
            for k in (
                "git_commit",
                "config_sha256",
                "groups",
                "encoder_files_sha256",
                "contracts",
                "schema_sha256",
                "dependencies",
                "lock_sha256",
            )
        ]
        + [manifest.get("generator"), kg.COMMIT]
    )
    if args.profile == "heldout":
        identity = hashed(
            [
                identity,
                manifest["budget"]["baseline_sha256"],
                manifest["budget"]["metric_schema"],
            ]
        )
    manifest.update(signature=identity, contract="per-arm", actual_calls=0)
    folder = args.checkpoint or args.cache.parent / "study-checkpoints" / identity
    recovery = Study(
        plans, groups, folder if args.resume else folder / manifest["run_id"], identity
    )
    if args.resume:
        recovery.load()
    if recovery.diagnostic:
        manifest["actual_calls"] = recovery.actual_calls
        manifest["max_completion_calls"] = manifest["budget"]["max_calls"]
    if args.resume_from:
        if recovery.heldout and args.resume_from.suffix == ".zip":
            from fedrag.heldout import restore

            restore(args.resume_from, root, recovery)
        else:
            recovery.load(args.resume_from)
        for qid in set().union(*(set(items) for items in recovery.records.values())):
            recovery.save(qid)
    if recovery.phase_i:
        manifest["actual_calls"] = recovery.actual_calls
        manifest["prior_calls"] = recovery.actual_calls
    initial, _ = recovery.counts()
    manifest["resumed"] = initial
    start = time.perf_counter()
    manifest["runner_setup_s"] = start - manifest.pop("_start")
    total = len(plans) * len(recovery.allowed)

    def progress(arm, scenario):
        count, ok = recovery.counts()
        if recovery.heldout and count % 40 == 0:
            from fedrag.heldout import snapshot

            snapshot(args.output, manifest["run_id"], recovery, count)
        elapsed = time.perf_counter() - start
        rate = (count - initial) / elapsed
        data = dict(
            arm=arm,
            scenario=scenario,
            processed=count,
            total=total,
            successful=ok,
            failed=count - ok,
            percent=round(100 * count / total, 1),
            elapsed_s=round(elapsed),
            eta_s=round((total - count) / rate),
            peak_vram_mib=manifest.get("peak_vram_mib"),
        )
        if args.progress:
            atomic(args.progress, data)
        else:
            print(json.dumps(data), flush=True)

    try:
        with kg.monitor(device, manifest):
            recovery.run(base, root, manifest, service, progress)
        manifest.update(
            status="completed" if recovery.counts()[1] == total else "partial",
            phase="complete",
        )
    except (KeyboardInterrupt, Exception) as exc:
        manifest.update(
            status="interrupted" if isinstance(exc, KeyboardInterrupt) else "failed",
            reason="Stage interrupted or failed. Check resources and resume.",
        )
    manifest.update(
        elapsed_s=time.perf_counter() - start, archive=manifest["run_id"] + ".zip"
    )
    export_study(args.output / manifest["run_id"], manifest, recovery)


def main() -> None:
    args = parse()
    signal.signal(signal.SIGTERM, pilot.interrupt)
    manifest = dict(
        run_id=uuid.uuid4().hex,
        timestamp=datetime.now(timezone.utc).isoformat(),
        phase="configuration",
        status="blocked",
        _start=time.perf_counter(),
    )
    try:
        with tempfile.TemporaryDirectory(prefix="fedrag-eval-") as tmp:
            execute(args, Path(tmp), manifest)
    except (KeyboardInterrupt, Exception) as exc:
        manifest.update(
            status="blocked",
            reason=str(exc)
            if isinstance(exc, kg.Blocked)
            else "Check configuration, compatible checkpoint, storage, dependencies and stage prerequisites.",
        )
        manifest.pop("archive", None)
    manifest.pop("_start", None)
    if args.report:
        atomic(args.report, manifest)
    else:
        print(
            json.dumps(
                {
                    k: manifest[k]
                    for k in (
                        "phase",
                        "status",
                        "reason",
                        "run_id",
                        "budget",
                        "archive",
                    )
                    if k in manifest
                }
            )
        )
    if manifest["status"] not in ("completed", "planned"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
