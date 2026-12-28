"""Prospective citation-first infrastructure. The same worker gates and performs acquisition."""

import json
import os
import shutil
import signal
import sys
import urllib.request
from pathlib import Path

from behavior.design import (
    LIMITS,
    MODEL,
    REV,
    ROOT,
    WEIGHTS,
    Stop,
    digest,
    encode,
    require,
)
from citation_behavior import approval, expire
from citation_setup.environment import worker_env
from citation_setup.record import STOPS, Infrastructure, plan, verify

from fedrag import kaggle as kg
from fedrag.retrieval import checksum
from fedrag.staged import Service

WORK = Path("/kaggle/working")
PRIVATE = Path("/kaggle/temp/citation-first-infra-v2")
ARCHIVE = WORK / "citation-first-infra-v2.zip"


def prepare(ex, session):
    # Return only a static status over the pipe. No downloader is reachable
    # before a separate, session-bound acquisition approval.
    device = ex.check(PRIVATE, "readiness")
    print("readiness", flush=True)
    approval(session, "acquisition")
    return ex.check(PRIVATE, "acquisition", device)


def acquire_and_run(ex, session, device):
    ex.stage = "weights"
    ex.guard()
    filename = "Qwen3-8B-Q4_K_M.gguf"
    weights = PRIVATE / filename
    url = f"https://huggingface.co/lmstudio-community/Qwen3-8B-GGUF/resolve/{REV}/{filename}"
    with urllib.request.urlopen(url, timeout=180) as src, weights.open("xb") as dst:
        shutil.copyfileobj(src, dst)
    require(checksum(weights) == WEIGHTS, "weights")
    ex.stage = "backend"
    binary = kg.release(PRIVATE)
    libs = kg.libraries(binary)
    require(libs and binary.is_file(), "backend")
    ex.run.update(binary=checksum(binary), libraries=digest(encode(libs)))
    ex.save()
    kg.probe(binary, device)
    require(
        checksum(binary) == ex.run["binary"] and kg.libraries(binary) == libs,
        "identity",
    )
    service = Service(
        model=MODEL,
        revision=REV,
        key_env="FEDRAG_SESSION_KEY",
        url=f"http://127.0.0.1:{kg.port_number(0)}/v1",
    )
    ex.stage = "server"
    with (
        kg.monitor(device, ex.resources),
        kg.serving(binary, weights, service, PRIVATE, device, ex.resources),
        service.connect() as api,
    ):
        ex.attach(api)
        ex.guard()
        print("ready", flush=True)
        for phase in LIMITS:
            approval(session, phase)
            ex.advance(phase, True)
            if phase != "study":
                print(phase, flush=True)
        ex.stage = "shutdown"


def worker():
    os.umask(0o077)
    require(
        ROOT == PRIVATE / "repo" and Path.cwd() == ROOT and WORK.is_dir(), "session"
    )
    session, start, expected = (PRIVATE / "allocation").read_text().split()
    require(digest(encode(plan())) == expected, "identity")
    approval(session, "setup")
    (PRIVATE / "spent").touch(exist_ok=False)
    ex = Infrastructure(ARCHIVE, session, float(start))
    try:
        ex.guard()
        signal.signal(signal.SIGALRM, expire)
        signal.signal(signal.SIGTERM, expire)
        signal.setitimer(signal.ITIMER_REAL, max(0.01, 3480 - ex.elapsed()))
        expected_env = worker_env(PRIVATE)
        require(
            all(
                os.environ.get(k) == expected_env.get(k)
                for k in ("LD_LIBRARY_PATH", "PATH", "PYTHONPATH")
            )
            and "LD_PRELOAD" not in os.environ,
            "identity",
        )
        device = prepare(ex, session)
        acquire_and_run(ex, session, device)
        signal.setitimer(signal.ITIMER_REAL, 0)
        ex.finish()
        print("study", flush=True)
    except BaseException as exc:
        reason = str(exc) if isinstance(exc, Stop) else ex.stage
        ex.stop(reason)
        raise Stop(ex.gate["failure"] or reason) from None
    finally:
        (PRIVATE / "session").unlink(missing_ok=True)


def main(args):
    if args == ["plan"]:
        config = plan()
        print(json.dumps(dict(config=config, identity=digest(encode(config)))))
    elif len(args) == 2 and args[0] in ("verify", "verify-current"):
        print(json.dumps(verify(Path(args[1]), allow_original=args[0] == "verify")))
    elif args == ["worker"]:
        worker()
    else:
        raise Stop("approval")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except BaseException as exc:
        reason = (
            str(exc) if isinstance(exc, Stop) and str(exc) in STOPS else "integrity"
        )
        print("STOP " + reason, flush=True)
        sys.exit(1)
