"""Dedicated one-way V5 notebook worker. No import, resume or evaluation."""

import json
import os
import signal
import sys
import time
from pathlib import Path
from zipfile import ZipFile

import track_a as runner

from fedrag.retrieval import checksum
from fedrag.track_a import CFG, arch_b, receipt, seal

kg = runner.kg
WORK = Path("/kaggle/working")
PHASES = ("ready", "acquire", "backend", "study")


def verify(path, spec):
    digest = checksum(path)
    state = receipt.read(path, digest, expected=spec)
    runner.check_identity(state, spec)
    with ZipFile(path) as archive:
        final = json.loads(archive.read("manifest.json"))["final"]
    status = runner.analyze(state, final)["decision"]["status"]
    return dict(sha256=digest, final=final, status=status)


def require(test):
    if not test:
        raise ValueError("V5 admission")


def authorize_phase(root, action, config, spec, device):
    index = PHASES.index(action)
    arch_b.approved(config, spec)
    require(config["source"] == spec["source"] and config["setup_ok"] is True)
    fields = {
        "mode",
        "distribution",
        "seeds",
        "max_calls",
        "additional_budget_approved",
        "approve_diagnostics",
        "source",
        "fingerprint",
        "started",
        "setup_ok",
    }
    if index:
        fields.update(("development_ok", "data_ok", "models_ok"))
        require(
            all(config[k] is True for k in ("development_ok", "data_ok", "models_ok"))
        )
        arch_b.remaining(config, spec)
    if action == "study":
        fields.add("run_ok")
        require(config["run_ok"] is True)
    require(set(config) == fields and type(config["started"]) in (int, float))
    require(0 <= time.monotonic() - config["started"] < arch_b.LIMIT - 90)
    ticket = seal([str(root), config["started"], config["fingerprint"], device])
    if index:
        require((root / PHASES[index - 1]).read_text() == ticket)
    (root / (action + ".started")).touch(exist_ok=False)
    return ticket


def expired(*_):
    raise SystemExit(2)


def main(action, root):
    spec = runner.specification(arch_b=True)
    out = root / "private"
    path = out / arch_b.OUT
    if action == "verify":
        return verify(path, spec)
    require(
        root.parent == Path("/tmp")
        and root.name.startswith("fedrag-track-a-v5-")
        and root.resolve() == root
        and WORK.is_dir()
        and Path.cwd() == root / "repo"
    )
    require(not path.exists() and not (root / "checks.json").exists())
    device = os.environ["V5_GPU_UUID"]
    config = json.loads((root / "request.json").read_bytes())
    ticket = authorize_phase(root, action, config, spec, device)
    signal.signal(signal.SIGALRM, expired)
    signal.setitimer(
        signal.ITIMER_REAL,
        max(0.01, config["started"] + arch_b.LIMIT - 90 - time.monotonic()),
    )
    offline = "0" if action == "acquire" else "1"
    require(
        os.environ["HF_HUB_OFFLINE"] == os.environ["TRANSFORMERS_OFFLINE"] == offline
    )
    kg.bind_device(device)
    if action in ("ready", "acquire"):
        size = sum(
            v["size"] for k, v in CFG["shards"].items() if "validation-" not in k
        )
        size += runner.pilot.SIZE + sum(v[0] for v in runner.bge.FILES.values())
        disk = 5 + (size + kg.GIB - 1) // kg.GIB
        kg.resources(root, disk)
        if action == "acquire":
            print("V5_READY", flush=True)
            require(sys.stdin.readline() == "ACQUIRE\n")
            kg.resources(root, disk)
            arch_b.remaining(config, spec)
            runner.acquire(root, config)
    else:
        runner.recover_memory(root)
        info = kg.resources(root, 5)
        if action == "backend":
            _, metadata = kg.backend(root, info, True)
            require(metadata["commit"] == kg.COMMIT)
            (root / "backend.pin").write_text(seal(metadata))
        else:
            require(
                (root / "backend.pin").read_text()
                == seal(kg.backend(root, info, False)[1])
            )
            runner.run(root, out, config, spec, [], info)
            require(verify(path, spec)["final"])
    kg.check_telemetry()
    (root / action).write_text(ticket)
    return {"phase": action}


if __name__ == "__main__":
    try:
        result = main(sys.argv[1], Path(sys.argv[2]))
        print(json.dumps(result), flush=True)
    except BaseException:
        raise SystemExit(1) from None
