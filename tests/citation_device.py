"""Private GPU 0 telemetry for the synthetic worker. No model or project imports."""

import ctypes as c
import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

UUID = re.compile(r"GPU-[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
QUERY = "uuid,name,compute_cap,memory.free,memory.used,memory.total,utilization.gpu"
SMI_ERRORS = ("missing", "exec", "timeout", "exit", "format")
NVML_ERRORS = ("load", "init", "index", "identity", "memory", "format")
FAILURES = tuple(f"smi_{a}_nvml_{b}" for a in SMI_ERRORS for b in NVML_ERRORS) + (
    "gpu_identity",
)


class DiscoveryError(Exception):
    """Only bounded category names, never host values in the message."""

    def __init__(self, code: str, observed: str | None = None):
        super().__init__(code)
        self.observed = observed


T4 = ("Tesla T4", "NVIDIA T4", "T4")
DENIALS = ("gpu_type", "gpu_compute", "vram")
SYSTEM = {
    "PATH": (
        "/usr/local/nvidia/bin",
        "/usr/local/bin",
        "/usr/bin",
        "/bin",
        "/usr/lib64-nvidia/bin",
    ),
    "LD_LIBRARY_PATH": (
        "/usr/local/nvidia/lib64",
        "/usr/local/nvidia/lib",
        "/usr/lib64-nvidia",
        "/usr/lib/nvidia",
    ),
}


def trusted(path: str) -> bool:
    # The early host check runs before checkout. Match V2's ownership rules.
    p = Path(path)
    try:
        if not p.is_dir() or p.resolve(strict=True) != p:
            return False
        for item in (p, *p.parents):
            info = item.stat()
            if info.st_uid or info.st_mode & 0o022:
                return False
        return True
    except (OSError, RuntimeError):
        return False


def system_paths(check=trusted):
    env = {}
    for key, mounts in SYSTEM.items():
        paths = []
        for raw in mounts:
            try:
                path = Path(raw).resolve(strict=True)
            except (OSError, RuntimeError):
                continue
            if (
                (
                    str(path) in mounts
                    or any(
                        path.is_relative_to(base)
                        for base in (
                            "/usr/lib",
                            "/usr/lib64-nvidia",
                            "/usr/local/nvidia",
                        )
                    )
                )
                and "stubs" not in path.parts
                and ":" not in str(path)
                and check(str(path))
                and str(path) not in paths
            ):
                paths.append(str(path))
        if paths:
            env[key] = ":".join(paths)
    if "PATH" not in env:
        raise RuntimeError("No trusted system executable directory")
    return env


def worker_env(root: Path) -> dict[str, str]:
    import runpy

    builder = runpy.run_path(str(root / "repo/tests/citation_setup/environment.py"))
    return builder["worker_env"](root) | system_paths(builder["trusted"])


def host_identity(timeout: float) -> str:
    # Apply the loader path at exec, never by editing a running kernel's env.
    # The child writes only to a private pipe. Never display its stdout/stderr.
    try:
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-c",
                "import runpy, sys; runpy.run_path(sys.argv[1])['host_probe']()",
                __file__,
            ],
            env=system_paths() | {"CUDA_VISIBLE_DEVICES": "0"},
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
        )
        value = result.stdout.decode("ascii").strip()
        if not result.returncode and UUID.fullmatch(value):
            return value
        if result.returncode and value in (*FAILURES, *DENIALS):
            raise DiscoveryError(value)
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        pass
    raise DiscoveryError("gpu_discovery")


def card(uid, name, cc, free, used, total, util):
    if not (
        UUID.fullmatch(uid)
        and name
        and re.fullmatch(r"[0-9]+[.][0-9]+", cc)
        and 0 < total < 2**30
        and 0 <= free <= total
        and 0 <= used <= total
        and free + used <= total + 1
        and (util is None or 0 <= util <= 100)
    ):
        raise DiscoveryError("format")
    return dict(
        uuid=uid,
        name=name,
        compute=cc,
        free_mib=free,
        used_mib=used,
        total_mib=total,
        utilization_pct=util,
    )


def validate_device(name, cc, free, before_load):
    if name not in T4:
        raise DiscoveryError("gpu_type")
    if cc != "7.5":
        raise DiscoveryError("gpu_compute")
    if before_load and free < 7168:
        raise DiscoveryError("vram")


def screen(output: bytes, expected: str | None, before_load: bool):
    # A broken trailing field must never erase a known denial, even on exit.
    for line in output.decode("ascii", "replace").splitlines():
        fields = [v.strip() for v in line.split(",")]
        uid, name, cc, free = (fields + [""] * 4)[:4]
        if UUID.fullmatch(uid):
            if expected is not None and uid != expected:
                raise DiscoveryError("gpu_identity")
            expected = uid
        if name and name not in ("N/A", "[Not Supported]") and name not in T4:
            raise DiscoveryError("gpu_type")
        if re.fullmatch(r"[0-9]+[.][0-9]+", cc) and cc != "7.5":
            raise DiscoveryError("gpu_compute")
        if before_load and re.fullmatch("[0-9]{1,10}", free) and int(free) < 7168:
            raise DiscoveryError("vram")
    return expected


def smi(expected: str | None = None, before_load=True):
    binary = shutil.which("nvidia-smi")
    if not binary:
        raise DiscoveryError("missing")
    try:
        output = subprocess.check_output(
            [
                binary,
                "-i",
                "0",
                "--query-gpu=" + QUERY,
                "--format=csv,noheader,nounits",
            ],
            stderr=subprocess.DEVNULL,
            env={
                k: os.environ[k]
                for k in ("PATH", "LD_LIBRARY_PATH", "CUDA_VISIBLE_DEVICES")
                if k in os.environ
            },
            timeout=8,
        )
    except subprocess.TimeoutExpired as exc:
        observed = screen(exc.output or b"", expected, before_load)
        raise DiscoveryError("timeout", observed) from None
    except subprocess.CalledProcessError as exc:
        observed = screen(exc.output or b"", expected, before_load)
        raise DiscoveryError("exit", observed) from None
    except OSError:
        raise DiscoveryError("exec") from None
    try:
        (line,) = output.decode("ascii").strip().splitlines()
        uid, name, cc, free, used, total, util = map(str.strip, line.split(","))
        if not all(re.fullmatch("[0-9]{1,10}", field) for field in (free, used, total)):
            raise ValueError
        if util not in ("N/A", "[Not Supported]") and not re.fullmatch(
            "[0-9]{1,3}", util
        ):
            raise ValueError
        return card(
            uid,
            name,
            cc,
            int(free),
            int(used),
            int(total),
            int(util) if util.isdigit() else None,
        )
    except (ValueError, DiscoveryError):
        observed = screen(output, expected, before_load)
        raise DiscoveryError("format", observed) from None


class Memory(c.Structure):
    # nvmlMemory_t, the unversioned nvmlDeviceGetMemoryInfo ABI.
    _fields_ = [(name, c.c_ulonglong) for name in ("total", "free", "used")]


class Utilization(c.Structure):
    _fields_ = [("gpu", c.c_uint), ("memory", c.c_uint)]


def nvml():
    """Read the same physical device without shell, PATH or CSV dependencies."""
    step = "load"
    try:
        lib = c.CDLL("libnvidia-ml.so.1")
        shutdown = lib.nvmlShutdown
        step = "init"
        if lib.nvmlInit_v2():
            raise DiscoveryError(step)
        try:
            step = "index"
            handle = c.c_void_p()
            if lib.nvmlDeviceGetHandleByIndex_v2(0, c.byref(handle)) or not handle:
                raise DiscoveryError(step)
            step = "identity"
            uid, name = c.create_string_buffer(96), c.create_string_buffer(128)
            major, minor = c.c_int(), c.c_int()
            if (
                lib.nvmlDeviceGetUUID(handle, uid, len(uid))
                or lib.nvmlDeviceGetName(handle, name, len(name))
                or lib.nvmlDeviceGetCudaComputeCapability(
                    handle, c.byref(major), c.byref(minor)
                )
            ):
                raise DiscoveryError(step)
            step = "memory"
            memory, util = Memory(), Utilization()
            if lib.nvmlDeviceGetMemoryInfo(handle, c.byref(memory)):
                raise DiscoveryError(step)
            if memory.free + memory.used > memory.total:
                raise DiscoveryError("format")
            get_util = getattr(lib, "nvmlDeviceGetUtilizationRates", None)
            pct = util.gpu if get_util and not get_util(handle, c.byref(util)) else None
            step = "format"
            return card(
                uid.value.decode("ascii"),
                name.value.decode("ascii"),
                f"{major.value}.{minor.value}",
                memory.free >> 20,
                memory.used >> 20,
                memory.total >> 20,
                pct,
            )
        finally:
            shutdown()
    except (OSError, AttributeError, UnicodeError, c.ArgumentError):
        raise DiscoveryError(step) from None


class Device:
    """Select the telemetry source once, then pin both source and GPU UUID."""

    def __init__(self, expected: str | None):
        # Only the initial host probe may establish an identity from scratch.
        self.expected = expected
        self.source = ""
        self.first_error = ""
        self.lock = threading.Lock()

    def read(self, device: str = "") -> dict:
        with self.lock:
            if (
                os.environ.get("CUDA_VISIBLE_DEVICES") != "0"
                or (self.expected is not None and not UUID.fullmatch(self.expected))
                or (device and device != self.expected)
            ):
                raise DiscoveryError("gpu_identity")
            if self.source != "nvml":
                try:
                    result = smi(self.expected, not device)
                except DiscoveryError as exc:
                    if self.source or str(exc) not in SMI_ERRORS:
                        raise
                    self.expected = self.expected or exc.observed
                    self.first_error = str(exc)
                    self.source = "nvml"
                else:
                    self.source = "smi"
            if self.source == "nvml":
                try:
                    result = nvml()
                except DiscoveryError as exc:
                    raise DiscoveryError(f"smi_{self.first_error}_nvml_{exc}") from None
            if self.expected is not None and result["uuid"] != self.expected:
                raise DiscoveryError("gpu_identity")
            self.expected = result["uuid"]
            validate_device(
                result["name"], result["compute"], result["free_mib"], not device
            )
            return result


def host_probe():
    """Entry for the isolated host check. Its stdout is a private pipe."""
    try:
        print(Device(None).read()["uuid"])
    except DiscoveryError as error:
        print(str(error))
        sys.exit(1)
