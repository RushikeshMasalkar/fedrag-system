"""GPU discovery revision for the isolated, single-use synthetic CLI only."""

import os
import sys
import threading
from contextlib import ExitStack, contextmanager
from pathlib import Path

import citation_device as probe
import citation_infra as v2
from behavior.design import Stop, digest, encode, require
from citation_setup import record, resources

from fedrag import kaggle as kg

VERSION = "track-a.citation-first-infrastructure.v3"
PARENT = "d38ef7791f5d527e0fa11f911bd9283c3db3273122b1b47e501842039d4cf3ce"
ROOT = Path("/kaggle/temp/citation-first-infra-v3")
ZIP = v2.WORK / "citation-first-infra-v3.zip"
EXTRA = (*probe.FAILURES, *("smi_" + k for k in probe.SMI_ERRORS))
STOPS = (*record.STOPS, *EXTRA)
parent_plan = record.plan


def plan():
    previous = parent_plan()
    require(digest(encode(previous)) == PARENT, "identity")
    files = [Path(__file__), Path(probe.__file__)]
    source = digest(encode({p.name: digest(p.read_bytes()) for p in files}))
    return previous | dict(
        version=VERSION, parent_plan=PARENT, source=source, stops=list(STOPS)
    )


@contextmanager
def configured():
    """Bind dependencies only within the dedicated process, including monitor threads.

    V2 imports plan by name in two places. Keep both receipt writing and
    verification on the same V3 manifest. Do not edit the frozen modules.
    """
    reader = probe.Device(os.environ.get("CF_GPU_UUID", ""))

    failed = threading.Event()

    class Infrastructure(record.Infrastructure):
        # The V2 sampler catches Blocked. Retain failures across that boundary.
        def guard(self):
            super().guard()
            require(not failed.is_set(), "identity")

        def finish(self):
            require(not failed.is_set(), "identity")
            return super().finish()

    def gpu(device=""):
        if failed.is_set():
            raise kg.Blocked("GPU measurement unavailable")
        try:
            return reader.read(device)
        except probe.DiscoveryError as exc:
            if device:
                failed.set()
                raise kg.Blocked("GPU measurement unavailable") from None
            code = str(exc)
            if code in probe.SMI_ERRORS:
                code = "smi_" + code
            raise Stop(
                code if code in (*EXTRA, *probe.DENIALS) else "gpu_discovery"
            ) from None

    with ExitStack() as stack:

        def bind(module, **changes):
            for key, value in changes.items():
                stack.callback(setattr, module, key, getattr(module, key))
                setattr(module, key, value)

        bind(kg, gpu=gpu)
        bind(
            resources,
            CODES=resources.CODES.union(EXTRA),
            FAILURES=resources.FAILURES
            | {"discovery": (*resources.FAILURES["discovery"], *EXTRA, *probe.DENIALS)},
        )
        bind(record, plan=plan)
        bind(
            v2,
            Infrastructure=Infrastructure,
            plan=plan,
            worker_env=probe.worker_env,
            PRIVATE=ROOT,
            ARCHIVE=ZIP,
        )
        yield


def main(args):
    if len(args) == 2 and args[0] == "verify-previous":
        return v2.main(["verify", args[1]])
    require(
        args in (["plan"], ["worker"])
        or (len(args) == 2 and args[0] == "verify-current"),
        "approval",
    )
    with configured():
        return v2.main(args)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except BaseException as exc:
        code = str(exc) if isinstance(exc, Stop) and str(exc) in STOPS else "integrity"
        print("STOP " + code, flush=True)
        sys.exit(1)
