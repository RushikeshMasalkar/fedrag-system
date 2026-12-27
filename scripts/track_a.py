"""Track A CLI. Only the private Kaggle checkout runs model actions."""

import os
import shutil
import signal

os.environ["USE_HUB_KERNELS"] = "0"

import argparse
import json
import tempfile
import time
import traceback
import uuid
from contextlib import ExitStack
from pathlib import Path

import check_bge_small as bge
import check_fedrag_kaggle as pilot
import phase3k
import phase3l
import yaml

from fedrag import kaggle as kg
from fedrag.heldout import FREEZE, hashed
from fedrag.pilot import CheckedEncoder
from fedrag.retrieval import checksum
from fedrag.schema import Query
from fedrag.track_a import (
    CFG,
    PIN,
    POLICIES,
    SEEDS,
    data,
    encode,
    local,
    receipt,
    seal,
    study,
)
from fedrag.track_a import arch_b as arch
from fedrag.track_a import candidate_b as b
from fedrag.track_a.metrics import analyze

LOCK = "Track_A_Corrected_candidate.json"
FROZEN = Path("configs/baselines/i6_clean_v1.yaml")


def specification(*, candidate_b=False, arch_b=False):
    if candidate_b and arch_b:
        raise ValueError("select one Track A candidate")
    frozen = yaml.safe_load(FROZEN.read_text())
    if (
        frozen.pop("fingerprint") != FREEZE
        or hashed(frozen) != FREEZE
        or any(checksum(Path(k)) != v for k, v in frozen["files"].items())
    ):
        raise ValueError("I6 mismatch")
    paths = [
        Path("uv.lock"),
        Path("pyproject.toml"),
        *Path("src/fedrag").rglob("*.py"),
        *Path("scripts").glob("*.py"),
        *Path("prompts").glob("*"),
        *Path("configs").rglob("*.yaml"),
        *Path("configs/synthetic/parcel").glob("*.json"),
        Path("configs/track_a.json"),
    ]
    if candidate_b:
        paths.append(Path("configs/track_a_history.json"))
    hashes = {str(p): checksum(p) for p in paths if p.is_file()}
    spec = json.loads(
        encode(
            dict(
                version=CFG["version"],
                protocol=PIN,
                source=seal(hashes),
                dependencies=hashes["uv.lock"],
                prompt=seal(local.PROMPT),
                schema=seal(local.schema()),
                amendment=dict(
                    verifier=local.verification.VERSION,
                    answer="approved-modal-surface.v1",
                    previous=receipt.ORIGINAL,
                    cohort=receipt.MANIFEST,
                    assignments=receipt.ASSIGNMENTS,
                    remaining_development_calls=200,
                ),
                selection=seal([CFG["shards"], CFG["selection_seed"]]),
                components={
                    k: hashes["src/fedrag/" + k + ".py"]
                    for k in (
                        "privacy",
                        "coordination",
                        "aggregation",
                        "grounding",
                        "track_a/local",
                        "track_a/study",
                        "track_a/data",
                    )
                },
                model=frozen["generator"],
                encoder=frozen["encoder"],
                encoder_revision=bge.REVISION,
                bge_files=bge.FILES,
                backend=kg.COMMIT,
                allocation="seeded-sha256-ring.v1",
                metrics=hashes["src/fedrag/track_a/metrics.py"],
                config=CFG,
            )
        )
    )
    if candidate_b:
        return b.specification(spec)
    return arch.specification(spec) if arch_b else spec


def check_identity(state, spec):
    if state["candidate"]["spec"] != spec or state["kind"] != "kaggle":
        raise ValueError("execution identity")
    receipt.check_cohort(
        state["candidate"]["development_manifest"],
        {k: j["audit"]["assignment"] for k, j in state["jobs"].items()}
        if state["mode"] == "development"
        else {},
    )
    if any(job["rows"] for job in state["jobs"].values()) and not any(
        x.get("checks") == 6 and x.get("layers") == 37
        for x in state["sessions"].values()
    ):
        raise ValueError("preflight accounting")
    if (
        state["mode"] == "development"
        and seal(state["dataset"]) != state["candidate"]["development_manifest"]
    ):
        raise ValueError("manifest")
    if state["mode"] == "evaluation" and (
        not state["candidate"].get("development_receipt")
        or not state["dataset"]["separated"]
        or state["candidate"]["development_manifest"] != state["dataset"]["prior"]
    ):
        raise ValueError("split separation")


def lock(state, path, spec):
    if b.active(state) or arch.active(state) or spec.get("version") in (
        b.VERSION,
        *arch.VERSIONS,
    ):
        raise ValueError("lock not approved")
    check_identity(state, spec)
    if (
        state["mode"] != "development"
        or not analyze(state)["decision"]["checks"]["accounted"]
        or not state["integrity"]
        or state["violations"]
        or state["leaks"]
    ):
        raise ValueError("development incomplete")
    payload = encode(dict(state["candidate"], development_receipt=seal(state)))
    if path.exists() and path.read_bytes() != payload:
        raise ValueError("existing candidate")
    if not path.exists():
        with path.open("xb") as stream:
            stream.write(payload)
    return checksum(path)


def approved_candidate(config, spec):
    if spec.get("version") in (b.VERSION, *arch.VERSIONS):
        raise ValueError("lock not approved")
    path = Path(config["lock"])
    if not path.is_file() or checksum(path) != config["lock_sha"]:
        raise ValueError("candidate SHA")
    entry = json.loads(path.read_bytes())
    if (
        seal(entry) != config["lock_sha"]
        or entry.get("spec") != spec
        or not entry.get("development_receipt")
        or not entry.get("development_manifest")
    ):
        raise ValueError("candidate mismatch")
    return entry


def candidate(config, spec, split, backend, weights):
    base = dict(
        spec=spec,
        backend_sha=backend["binary_sha256"],
        libraries=backend["library_sha256"],
        weights=weights,
        development_manifest=seal(split.manifest)
        if config["mode"] == "development"
        else split.manifest["prior"],
    )
    if config["mode"] == "development":
        if spec.get("version") == arch.VERSION:
            base["diagnostics"] = config["approve_diagnostics"]
        return base
    entry = approved_candidate(config, spec)
    if not entry.get("development_receipt") or entry != dict(
        base, development_receipt=entry["development_receipt"]
    ):
        raise ValueError("candidate mismatch")
    return entry


def recover_memory(root):
    if kg.available() >= 4 * kg.GIB:
        return 0
    released = 0
    if hasattr(os, "posix_fadvise"):
        for path in root.rglob("*"):
            if released >= 24 * kg.GIB or kg.available() >= 5 * kg.GIB:
                break
            if (
                path.is_symlink()
                or not path.is_file()
                or not path.resolve().is_relative_to(root.resolve())
            ):
                continue
            try:
                size = path.stat().st_size
                if size < 65536:
                    continue
                with path.open("rb") as f:
                    os.posix_fadvise(f.fileno(), 0, size, os.POSIX_FADV_DONTNEED)
                released += size
            except OSError:
                continue
    return released


def acquire(root, config):
    from huggingface_hub import hf_hub_download

    if not config["data_ok"] or not config["models_ok"]:
        raise ValueError("acquisition not approved")
    cache = Path(config["cache"]) if config.get("cache") else None
    folder = root / "data"
    folder.mkdir(exist_ok=True)
    for name, pin in CFG["shards"].items():
        if "validation-" in name and config["mode"] != "evaluation":
            continue
        dest = folder / Path(name).name
        if not dest.exists():
            supplied = cache / dest.name if cache else None
            src = (
                supplied
                if supplied and supplied.is_file()
                else Path(
                    hf_hub_download(
                        CFG["dataset"],
                        name,
                        repo_type="dataset",
                        revision=CFG["revision"],
                        token=False,
                    )
                )
            )
            if src.stat().st_size != pin["size"] or checksum(src) != pin["sha256"]:
                raise ValueError("dataset checksum")
            dest.symlink_to(src.resolve())
    for mode in (
        ["development", "evaluation"]
        if config["mode"] == "evaluation"
        else ["development"]
    ):
        list(data.files(folder, mode))
    mounted = cache / "bge-small-en-v1.5" if cache else None
    if mounted and mounted.is_dir():
        folder = (
            root
            / "hf/hub"
            / ("models--" + bge.MODEL.replace("/", "--"))
            / "snapshots"
            / bge.REVISION
        )
        for name, (size, fingerprint) in bge.FILES.items():
            bge.verify_file(mounted / name, size, fingerprint)
            dest = folder / name
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(mounted / name, dest)
        bge.prepare_files(False)
    else:
        bge.prepare_files(True)
    qwen(root, cache, True)
    return dict(acquired=True)


def qwen(root, cache, fetch):
    mounted = cache if cache and (cache / pilot.GGUF).is_file() else None
    return pilot.obtain(
        pilot.REPO,
        pilot.REV,
        pilot.GGUF,
        pilot.SIZE,
        pilot.SHA,
        root / "weights",
        mounted,
        fetch,
    )[0]


def reserve(j):
    return dict(
        question=j,
        reserved=5,
        seconds=0,
        routes=[dict(site=i, status="interrupted", calls=0) for i in range(5)],
        policies={
            k: dict(
                complete=0,
                answered=0,
                em=0,
                f1=0,
                support=0,
                unique_sources=0,
                conflict=0,
                reason="interrupted",
            )
            for k in POLICIES
        },
    )


def run_job(state, key, split, root, encoder, api, save, archive=None):
    distribution, seed = key.split("-")
    queries = [Query(id=f"q{j}", query=q.query) for j, q in enumerate(split.labels)]
    with ExitStack() as stack:
        folder = Path(stack.enter_context(tempfile.TemporaryDirectory(dir=root)))
        silos, audit = study.sites(
            stack,
            folder,
            study.settings(folder),
            split.docs,
            queries,
            distribution,
            int(seed),
            encoder,
        )
        job = state["jobs"].setdefault(
            key, dict(run=uuid.uuid4().hex, audit=audit, rows=[], finished=False)
        )
        if job["audit"]["assignment"] != audit["assignment"]:
            raise ValueError("assignment mismatch")
        start = time.monotonic()
        initial = len(job["rows"])
        for j in range(initial, len(queries)):
            # Charge the entire outstanding question before touching transport.
            job["rows"].append(reserve(j))
            save()
            job["rows"][j] = study.question(
                api,
                silos,
                queries[j],
                j,
                split.labels.__getitem__,
                **(
                    {"candidate_b": True}
                    if b.active(state)
                    else {
                        "arch_b": True,
                        "aliases": arch.version(state) == arch.VERSION,
                        "diagnostics": state["candidate"]["diagnostics"],
                    }
                    if arch.active(state)
                    else {}
                ),
            )
            if (j + 1) % 5 == 0:
                save()
                snapshot_sha = None
                if archive and (len(queries) == 20 or (j + 1) % 25 == 0):
                    # Pin the completed prefix before writing the next reservation.
                    snapshot = archive.with_name(f"progress-{key}-{j + 1}.zip")
                    shutil.copyfile(archive, snapshot)
                    snapshot_sha = checksum(archive)
                    if checksum(snapshot) != snapshot_sha:
                        raise ValueError("archive digest")
                rate = (time.monotonic() - start) / (j + 1 - initial)
                print(
                    json.dumps(
                        dict(
                            job=key,
                            processed=j + 1,
                            snapshot_sha=snapshot_sha,
                            job_eta_s=round(rate * (len(queries) - j - 1)),
                        )
                    ),
                    flush=True,
                )
        job["finished"] = True
        save()


def run(root, out, config, spec, states, info):
    if (
        os.environ.get("HF_HUB_OFFLINE") != "1"
        or os.environ.get("TRANSFORMERS_OFFLINE") != "1"
    ):
        raise ValueError("offline required")
    prospective_b = b.active({"candidate": {"spec": spec}})
    prospective_arch = arch.active({"candidate": {"spec": spec}})
    if config.get("approve_diagnostics", False) is not False and not prospective_arch:
        raise ValueError("Architecture B only")
    if prospective_b:
        b.remaining(config, spec)
    elif prospective_arch:
        arch.remaining(config, spec)
    mode = config["mode"]
    if mode not in ("development", "evaluation") or not config[mode + "_ok"]:
        raise ValueError("execution not approved")
    seeds = config["seeds"]
    if not seeds or len(set(seeds)) != len(seeds) or not set(seeds) <= set(SEEDS):
        raise ValueError("invalid seeds")
    distributions = (
        ["A1", "A2"] if config["distribution"] == "both" else [config["distribution"]]
    )
    if mode == "development":
        seeds = SEEDS[:1]
        distributions = ["A1", "A2"]
    if not set(distributions) <= set(CFG["distributions"]):
        raise ValueError("invalid distribution")
    binary, backend = kg.backend(root, info, False)
    gguf = qwen(root, Path(config["cache"]) if config.get("cache") else None, False)
    weights = bge.prepare_files(False)
    if mode == "evaluation":
        entry = approved_candidate(config, spec)
        if (
            entry["backend_sha"] != backend["binary_sha256"]
            or entry["libraries"] != backend["library_sha256"]
            or entry["weights"] != weights
        ):
            raise ValueError("candidate mismatch")
    split = data.load(root / "data", mode)
    if mode == "development":
        receipt.check_cohort(
            seal(split.manifest),
            {d + "-42": seal(data.allocate(split.docs, d, 42)) for d in distributions},
        )
    else:
        receipt.check_cohort(split.manifest["prior"], {})
    identity = candidate(config, spec, split, backend, weights)
    state = dict(
        kind="kaggle",
        mode=mode,
        candidate=identity,
        identity=seal(identity),
        dataset=split.manifest,
        jobs={},
        sessions={},
        integrity=True,
        leaks=False,
        violations=False,
    )
    archive = out / (
        arch.OUT if prospective_arch else b.OUT if prospective_b else receipt.OUT
    )
    if archive.exists():
        states.append(receipt.read(archive, checksum(archive)))
    state = receipt.merge([state, *states])
    if not state["integrity"] or state["leaks"] or state["violations"]:
        raise ValueError("integrity stop")
    jobs = [
        f"{d}-{s}"
        for d in distributions
        for s in seeds
        if not state["jobs"].get(f"{d}-{s}", {}).get("finished")
    ]
    upper = sum(
        (len(split.labels) - len(state["jobs"].get(key, {}).get("rows", []))) * 5
        for key in jobs
    )
    cap = CFG["development_calls"] if mode == "development" else CFG["evaluation_limit"]
    if type(config["max_calls"]) is not int or not upper <= config["max_calls"] <= cap:
        raise ValueError("session budget")
    if not jobs:
        receipt.export(archive, state)
        return
    status = root / "checks.json"
    checks = json.loads(status.read_bytes()) if status.exists() else {}
    sid = checks.setdefault("id", uuid.uuid4().hex)
    if prospective_b or prospective_arch:
        if state["sessions"] and set(state["sessions"]) != {sid}:
            raise ValueError("session budget")
        if checks.get("pending_check") or state["sessions"].get(sid, {}).get(
            "pending_check"
        ):
            raise ValueError("preflight accounting")
        if checks.get("started", config["started"]) != config["started"]:
            raise ValueError("session budget")
        checks["started"] = config["started"]
        if checks.get("study_started") and not archive.exists():
            raise ValueError("missing receipts")
    session = state["sessions"].setdefault(sid, dict(checks=0))
    elapsed = session.get("elapsed_s", 0)
    usage: dict = {}
    start = time.perf_counter()

    def save(final=False):
        for k, v in usage.copy().items():
            if k.startswith("peak_") and isinstance(v, (float, int)):
                session[k] = max(session.get(k, 0), v)
        if prospective_b or prospective_arch:
            session["gpu_elapsed_s"] = time.monotonic() - config["started"]
        session["elapsed_s"] = elapsed + (time.perf_counter() - start)
        receipt.export(archive, state, final)

    def save_checks():
        session["checks"] = checks.get("smoke", {}).get(
            "completion_attempts", 0
        ) + checks.get("regression", {}).get("successful_calls", 0)
        session["pending_check"] = checks.get("pending_check", "")
        tmp = status.with_suffix(".tmp")
        tmp.write_bytes(encode(checks))
        os.replace(tmp, status)
        save()

    base = pilot.profile(0)
    device = info["gpu"]["uuid"]
    completed = False
    try:
        with kg.monitor(device, usage):
            session["runtime"] = phase3k.check(study.settings(root))
            encoder = CheckedEncoder(study.settings(root))
            with kg.serving(binary, gguf, base.services[0], root, device, usage):
                if usage["layers_offloaded"] != 37:
                    raise ValueError("GPU offload")
                session.update(layers=37, device=info["gpu"]["name"])
                phase3l.checks(base, root, checks, save_checks)
                save_checks()
                if session["checks"] != 6:
                    raise ValueError("preflight accounting")
                if prospective_b or prospective_arch:
                    checks["study_started"] = True
                    save_checks()
                with base.services[0].connect() as api:
                    for key in jobs:
                        run_job(state, key, split, root, encoder, api, save, archive)
        completed = True
    except AssertionError as exc:
        state["integrity"] = False
        if str(exc) == "label mismatch":
            state["leaks"] = True
        else:
            state["violations"] = True
        raise
    finally:
        if prospective_b or prospective_arch:
            signal.setitimer(signal.ITIMER_REAL, 0)
        # An interrupted Arch B run retains its reservation and a nonfinal receipt.
        save(completed or not prospective_arch)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action",
        choices=(
            "plan",
            "acquire",
            "backend",
            "run",
            "verify",
            "lock",
            "aggregate",
            "import",
        ),
    )
    parser.add_argument("--candidate-b", action="store_true")
    parser.add_argument("--arch-b", action="store_true")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--archive", nargs=2, action="append", default=[])
    parser.add_argument("--output", type=Path, default=Path("local_data/track_a"))
    args = parser.parse_args()
    spec = specification(candidate_b=args.candidate_b, arch_b=args.arch_b)
    filename = (
        arch.OUT if args.arch_b else b.OUT if args.candidate_b else receipt.OUT
    )
    if args.candidate_b and args.action in ("aggregate", "lock"):
        raise ValueError("lock not approved")
    if args.arch_b and args.action in ("aggregate", "lock", "import"):
        raise ValueError("Arch B is development-only")
    if args.action == "plan":
        plan = dict(
            protocol=PIN,
            source=spec["source"],
            version=spec["version"],
            fingerprint=seal(spec),
            max_development=200,
            max_evaluation=0 if args.candidate_b or args.arch_b else 3000,
        )
        if args.arch_b:
            plan.update(
                contract=arch.CONTRACT,
                citations=arch.CITATIONS,
                treatment=arch.TREATMENT,
                comparator=arch.CONTROL_SPEC,
                diagnostic_schema=arch.TRACE_SCHEMA,
                approval_required=True,
                max_preflight=arch.PREFLIGHT_CAP,
                time_limit_s=arch.LIMIT,
            )
        return plan
    config = json.loads(args.config.read_bytes()) if args.config else {}
    if args.arch_b:
        arch.approved(config, spec)
    out = args.output
    out.mkdir(parents=True, exist_ok=True)

    def verified(path, digest):
        state = receipt.read(path, digest)
        check_identity(state, spec)
        if (
            args.arch_b
            and state["candidate"]["diagnostics"] is not config["approve_diagnostics"]
        ):
            raise ValueError("diagnostic mode mismatch")
        return state

    states = [verified(Path(path), digest) for path, digest in args.archive]
    if args.action == "import":
        path = receipt.register(out, states)
        return dict(registered=path.name, sha256=checksum(path))
    if args.action == "aggregate":
        if any(s["mode"] != "evaluation" for s in states):
            raise ValueError("dataset mismatch")
        receipt.export(out / receipt.OUT, receipt.merge(states))
    if args.action == "lock":
        if not config["lock_ok"]:
            raise ValueError("lock not approved")
        state = receipt.read(out / receipt.OUT, config["development_sha"])
        return dict(sha256=lock(state, out / LOCK, spec))
    if args.action in ("verify", "aggregate"):
        path = out / filename
        digest = checksum(path)
        state = verified(path, digest)
        return dict(sha256=digest, status=analyze(state)["decision"]["status"])
    if not args.config or config["source"] != spec["source"] or not config["gpu"]:
        raise ValueError("source or GPU requirement")
    if args.candidate_b or args.arch_b:

        def expired(*_):
            raise TimeoutError("budget exceeded")

        signal.signal(signal.SIGALRM, expired)
        seconds = (
            b.remaining(config, spec)
            if args.candidate_b
            else arch.remaining(config, spec)
        )
        signal.setitimer(signal.ITIMER_REAL, seconds)
    root = args.config.parent
    if (
        not str(root.resolve()).startswith("/tmp/fedrag-track-a-")
        or not Path("/kaggle/working").is_dir()
    ):
        raise ValueError("Kaggle required")
    if config["mode"] == "evaluation":
        approved_candidate(config, spec)
    if args.action == "acquire":
        return acquire(root, config)
    offered = recover_memory(root)
    info = kg.resources(root, 5)
    if "T4" not in info["gpu"]["name"]:
        raise ValueError("T4 required")
    if args.action == "backend":
        meta = kg.backend(root, info, True)
        return dict(
            available_gib=info["ram_available_bytes"] / 2**30,
            cache_advised_bytes=offered,
            backend=meta[1]["commit"],
            binary=meta[1]["binary_sha256"],
        )
    run(root, out, config, spec, states, info)
    return dict(saved=True)


def failure_stage(exc):
    """Return the innermost known stage, never a frame, path or exception argument."""
    stages = {
        (__name__, "run"): "runtime",
        (__name__, "run_job"): "study",
        (__name__, "check_identity"): "identity",
        (phase3l.__name__, "checks"): "preflight",
        (study.__name__, "sites"): "indexing",
        (study.__name__, "decide_all"): "coordination",
        (study.__name__, "measure"): "measurement",
        (local.__name__, "infer"): "model response",
        (local.__name__, "judge"): "local checks",
        (arch.__name__, "judge"): "local checks",
        (arch.__name__, "summarize_routes"): "route diagnostics",
        (arch.__name__, "validate_row"): "route validation",
        (arch.__name__, "validate_diagnostics"): "route validation",
        (receipt.__name__, "export"): "checkpoint",
        (receipt.__name__, "validate"): "receipt validation",
        (receipt.__name__, "read"): "receipt verification",
        (analyze.__module__, "analyze"): "metrics",
        (receipt.render.__module__, "render"): "report",
    }
    stage = None
    for frame, _ in traceback.walk_tb(exc.__traceback__):
        stage = stages.get((frame.f_globals.get("__name__"), frame.f_code.co_name), stage)
    return stage


def cli():
    try:
        print(json.dumps(main()))
    except Exception as exc:
        reason = str(exc)
        safe = {
            "protocol mismatch",
            "integrity stop",
            "preflight accounting",
            "Smoke contract failed",
            "archive format",
            "recount mismatch",
            "dataset mismatch",
            "missing receipts",
            "ownership mismatch",
            "call mismatch",
            "reservation mismatch",
            "CUDA unavailable",
            "check interpreter and free resources",
            "insufficient VRAM",
            "I6 mismatch",
            "already registered",
            "development incomplete",
            "existing candidate",
            "candidate SHA",
            "candidate mismatch",
            "incompatible checkpoints",
            "duplicate job",
            "divergent checkpoints",
            "budget exceeded",
            "session budget",
            "missing registered development",
            "development cohort mismatch",
            "historical checkpoint mismatch",
            "dataset checksum",
            "acquisition not approved",
            "execution not approved",
            "Kaggle required",
            "T4 required",
            "member digest",
            "sample shortfall",
            "archive digest",
            "execution identity",
            "offline required",
            "source or GPU requirement",
            "GPU offload",
            "label mismatch",
            "model mismatch",
            "encoder token budget exceeded",
            "split separation",
            "manifest",
            "invalid seeds",
            "invalid distribution",
            "lock not approved",
        }
        if isinstance(exc, FileNotFoundError):
            reason = "missing file or attachment"
        elif type(exc).__name__ in (
            "LocalEntryNotFoundError",
            "EntryNotFoundError",
            "RemoteEntryNotFoundError",
            "HfHubHTTPError",
            "RepositoryNotFoundError",
            "GatedRepoError",
            "RevisionNotFoundError",
        ):
            reason = "pinned Hub files unavailable, verify Internet or supply the input cache"
        elif isinstance(exc, kg.Blocked):
            reason = next(
                (
                    k
                    for k in (
                        "parcel regression",
                        "effective available system RAM",
                        "free VRAM",
                        "disk space",
                        "CUDA",
                        "pinned file",
                        "attached file",
                        "backend preparation",
                        "GPU compute",
                        "driver",
                        "fingerprint mismatch",
                        "preflight",
                        "server",
                    )
                    if k in reason
                ),
                "runtime admission",
            )
        elif reason not in safe:
            reason = type(exc).__name__
        event = dict(blocked=reason)
        if stage := failure_stage(exc):
            event["stage"] = stage
        print(json.dumps(event))
        raise SystemExit(1) from None


if __name__ == "__main__":
    cli()
