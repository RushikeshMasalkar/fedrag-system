"""Linux GPU checks and lifecycle of a single, loopback-only llama.cpp server."""

import ctypes
import json
import os
import platform
import re
import secrets
import shutil
import socket
import subprocess
import tarfile
import tempfile
import threading
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import psutil

from . import endpoint
from .retrieval import checksum
from .staged import Service

TAG = "b13435"
COMMIT = "0c93da0d76cbbb62489684e048407cfeff73bd31"
REPO = "https://github.com/ggml-org/llama.cpp"
ASSETS = {
    "llama": "1d675766960981da835b23a5ef0031a2d86992b3782572a0123f34157f18ac52",
    "cudart-llama": "9c1068ed3402dffdea1e91656ca65b4f4d7be9360702275b5cba1a6337479eea",
}
GIB = 2**30
HOST = "127.0.0.1"


class Blocked(Exception):
    """Only static, disclosure-safe diagnostics belong here."""


def available(root: Path = Path("/sys/fs/cgroup")) -> int:
    free = psutil.virtual_memory().available
    for limit, used in (
        ("memory.max", "memory.current"),
        ("memory/memory.limit_in_bytes", "memory/memory.usage_in_bytes"),
    ):
        if (root / limit).exists():
            value = (root / limit).read_text().strip()
            if value != "max":
                free = min(free, int(value) - int((root / used).read_text()))
    return max(0, free)


def gpu(device: str = "") -> dict:
    try:
        output = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=index,uuid,name,compute_cap,driver_version,memory.total,memory.free,memory.used,utilization.gpu",
                "--format=csv,noheader,nounits",
            ],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=8,
        )
        visible = os.environ.get("CUDA_VISIBLE_DEVICES")
        cards = []
        for line in output.splitlines():
            index, uid, name, cc, driver, total, free, used, util = map(
                str.strip, line.split(",")
            )
            if device and device != uid:
                continue
            if visible is not None and not {index, uid}.intersection(
                visible.split(",")
            ):
                continue
            cards.append(
                dict(
                    uuid=uid,
                    name=name,
                    compute=cc,
                    driver=driver,
                    total_mib=int(total),
                    free_mib=int(free),
                    used_mib=int(used),
                    utilization_pct=int(util) if util.isdigit() else None,
                )
            )
        return max(cards, key=lambda c: c["free_mib"])
    except (OSError, ValueError, subprocess.SubprocessError):
        raise Blocked(
            "Select an available NVIDIA GPU accelerator and restart the session."
        ) from None


def driver_version() -> int:
    try:
        version = ctypes.c_int()
        if ctypes.CDLL("libcuda.so.1").cuDriverGetVersion(ctypes.byref(version)) == 0:
            return version.value
    except OSError:
        pass
    raise Blocked("CUDA driver unavailable. Restart with a GPU accelerator.")


def resources(root: Path, disk_gib: int = 1, device: str = "") -> dict:
    card = gpu(device)
    if card["free_mib"] < 7168:
        raise Blocked("Need 7 GiB free VRAM. Select a free GPU.")
    memory = available()
    disk = shutil.disk_usage(root)
    if memory < 4 * GIB:
        raise Blocked("Need 4 GiB effective available system RAM.")
    if disk.free < disk_gib * GIB:
        raise Blocked(
            "Insufficient free disk space. Reuse verified input weights or start a fresh session."
        )
    if float(card["compute"]) < 6:
        raise Blocked("GPU compute capability below 6.0.")
    quota = Path("/sys/fs/cgroup/cpu.max")
    cpus = float(len(os.sched_getaffinity(0)))
    if quota.exists():
        limit, period = quota.read_text().split()
        if limit != "max":
            cpus = min(cpus, int(limit) / int(period))
    return dict(
        gpu=card,
        cpu_capacity=cpus,
        cuda_driver_api=driver_version(),
        ram_available_bytes=memory,
        cpu_affinity_count=len(os.sched_getaffinity(0)),
        disk_total_bytes=disk.total,
        disk_free_bytes=disk.free,
    )


def server_env(binary: Path, device: str) -> dict:
    env = {
        k: v
        for k, v in os.environ.items()
        if k in ("PATH", "HOME", "LD_LIBRARY_PATH", "LANG")
    }
    env["CUDA_VISIBLE_DEVICES"] = device
    env["LD_LIBRARY_PATH"] = (
        str(binary.parent) + ":" + env.get("LD_LIBRARY_PATH", "/usr/lib")
    )
    return env


def probe(binary: Path, device: str) -> None:
    try:
        out = subprocess.check_output(
            [binary, "--list-devices"],
            env=server_env(binary, device),
            stderr=subprocess.STDOUT,
            text=True,
            timeout=90,
        )
        if re.search(r"CUDA0:", out):
            return
    except (OSError, subprocess.SubprocessError):
        pass
    raise Blocked(
        "llama-server cannot see CUDA0. Check driver and runtime compatibility."
    )


def release(root: Path) -> Path:
    """Extract only authenticated official release archives, outside notebook output."""
    dest = root / ("release-" + secrets.token_hex(5))
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        for prefix, sha in ASSETS.items():
            name = f"{prefix}-{TAG}-bin-ubuntu-cuda-12.8-x64.tar.gz"
            archive = root / name
            if not archive.exists() or checksum(archive) != sha:
                with (
                    urllib.request.urlopen(
                        f"{REPO}/releases/download/{TAG}/{name}", timeout=120
                    ) as src,
                    archive.open("wb") as out,
                ):
                    shutil.copyfileobj(src, out)
                if checksum(archive) != sha:
                    raise Blocked("Invalid llama.cpp release digest.")
            with tarfile.open(archive) as tar:
                tar.extractall(tmp, filter="data")
        folder = Path(tmp) / f"llama-{TAG}"
        for lib in Path(tmp).glob("cudart-*/lib*.so.*"):
            lib.rename(folder / lib.name)
        folder.rename(dest)
    return dest / "llama-server"


def build(root: Path, cc: str, driver: int) -> tuple[Path, str]:
    arch = cc.replace(".", "")
    version = subprocess.check_output(["nvcc", "--version"], text=True)
    match = re.search(r"release (\d+)\.(\d+)", version)
    targets = subprocess.check_output(["nvcc", "--list-gpu-code"], text=True).split()
    if (
        not match
        or int(match[1]) * 1000 + int(match[2]) * 10 > driver
        or f"sm_{arch}" not in targets
    ):
        raise Blocked("Installed CUDA toolkit cannot target this GPU and driver.")
    source = root / "source"
    if not source.exists():
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            subprocess.run(
                ["git", "clone", "--depth", "1", "--branch", TAG, REPO, tmp + "/src"],
                check=True,
                timeout=300,
            )
            Path(tmp, "src").rename(source)
    if (
        subprocess.check_output(
            ["git", "-C", source, "rev-parse", "HEAD"], text=True
        ).strip()
        != COMMIT
    ):
        raise Blocked("Unexpected llama.cpp source revision.")
    target = root / f"build-{arch}"
    subprocess.run(
        [
            "cmake",
            "-S",
            source,
            "-B",
            target,
            "-DGGML_CUDA=ON",
            "-DGGML_CUDA_NCCL=OFF",
            f"-DCMAKE_CUDA_ARCHITECTURES={arch}",
            "-DCMAKE_BUILD_TYPE=Release",
            "-DLLAMA_BUILD_UI=OFF",
            "-DLLAMA_OPENSSL=OFF",
            "-DLLAMA_BUILD_TESTS=OFF",
        ],
        check=True,
        timeout=600,
    )
    subprocess.run(
        ["cmake", "--build", target, "--target", "llama-server", "-j", "2"],
        check=True,
        timeout=5400,
    )
    return target / "bin/llama-server", f"{match[1]}.{match[2]}"


def libraries(binary: Path) -> dict[str, str]:
    # Hash each resolved library once, including libraries reached via SONAME links.
    return {
        lib.name: checksum(lib)
        for lib in sorted(
            {p.resolve() for p in binary.parent.glob("*.so*") if p.is_file()}
        )
    }


def runtime_version(pid: int) -> int | None:
    """Read CUDA runtime API version when dynamically linked and observable."""
    try:
        for line in Path(f"/proc/{pid}/maps").read_text().splitlines():
            if "/libcudart.so" in line:
                lib = ctypes.CDLL(line.split(maxsplit=5)[-1])
                value = ctypes.c_int()
                if lib.cudaRuntimeGetVersion(ctypes.byref(value)) == 0:
                    return value.value
                break
    except (OSError, AttributeError):
        pass
    return None


def backend(cache: Path, info: dict, prepare: bool) -> tuple[Path, dict]:
    card = info["gpu"]
    root = cache / TAG
    root.mkdir(exist_ok=True)
    marker = root / "backend.json"

    if marker.exists():
        meta = json.loads(marker.read_text())
        binary = root / meta["binary"]
        if (
            binary.resolve().is_relative_to(root.resolve())
            and binary.is_file()
            and checksum(binary) == meta["binary_sha256"]
            and meta["commit"] == COMMIT
            and meta["compute"] == card["compute"]
            and meta["tag"] == TAG
            and libraries(binary) == meta.get("library_sha256")
        ):
            probe(binary, card["uuid"])
            return binary, meta
    if not prepare:
        raise Blocked("Run the backend preparation cell first.")
    resources(root, 5, card["uuid"])
    try:
        if platform.machine() != "x86_64" or info["cuda_driver_api"] < 12080:
            raise OSError
        binary = release(root)
        probe(binary, card["uuid"])
        runtime = "12.8"
        kind = "official-release"
    except (OSError, tarfile.TarError, Blocked):
        try:
            binary, runtime = build(root, card["compute"], info["cuda_driver_api"])
            probe(binary, card["uuid"])
            kind = "source"
        except (OSError, subprocess.SubprocessError):
            raise Blocked(
                "CUDA release incompatible or unavailable. Source build failed. Check Internet, nvcc, cmake and toolkit support."
            ) from None
    meta = dict(
        tag=TAG,
        commit=COMMIT,
        kind=kind,
        binary=str(binary.relative_to(root)),
        binary_sha256=checksum(binary),
        library_sha256=libraries(binary),
        cuda_toolkit=runtime,
        compute=card["compute"],
    )
    pending = marker.with_suffix(".pending")
    pending.write_text(json.dumps(meta))
    pending.replace(marker)
    return binary, meta


def port_number(port: int) -> int:
    with socket.socket() as sock:
        try:
            sock.bind((HOST, port))
        except (OSError, OverflowError):
            raise Blocked("Loopback port unavailable. Set PORT to 0.") from None
        return int(sock.getsockname()[1])


def flags(port: int) -> list[str]:
    return [
        "--host",
        HOST,
        "--port",
        str(port),
        "--alias",
        "qwen3-8b",
        "--ctx-size",
        "2048",
        "--parallel",
        "1",
        "--device",
        "CUDA0",
        "--n-gpu-layers",
        "all",
        "--fit",
        "off",
        "--jinja",
        "--reasoning",
        "off",
        "--chat-template-kwargs",
        '{"enable_thinking":false}',
        "--no-webui",
        "--no-slots",
        "--offline",
        "--cache-ram",
        "0",
        "--no-cache-prompt",
        "--log-verbosity",
        "4",
        "--log-colors",
        "off",
    ]


def health(proc: subprocess.Popen, service: Service, timeout: float) -> None:
    deadline = time.monotonic() + timeout
    with service.connect() as api:
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                raise Blocked(
                    "Server exited during startup. Check VRAM, CUDA and model compatibility."
                )
            try:
                if (
                    endpoint.request(api, "GET", "health", timeout=2).get("status")
                    == "ok"
                ):
                    if endpoint.models_available(api) != [service.model]:
                        raise Blocked("Unexpected server model alias.")
                    return
            except RuntimeError:
                pass
            time.sleep(0.5)
    raise Blocked("Server health timeout. Check GPU availability and CUDA support.")


def offload(layers: list[tuple[int, int]], delta: int) -> int:
    if not layers:
        raise Blocked(
            "GPU offload layer evidence missing; full GPU offload not confirmed."
        )
    observed, expected = layers[-1]
    if observed <= 0 or observed != expected:
        raise Blocked(
            "Partial GPU offload observed; full GPU offload not confirmed."
        )
    if delta < 4096:
        raise Blocked(
            "Required 4096 MiB VRAM growth not confirmed."
        )
    return observed


def record_offload(line: bytes, layers: list[tuple[int, int]]) -> bool:
    hit = re.search(
        rb"(?i)\boffloaded\s+(\d+)\s*/\s*(\d+)\s+layers?\s+to\s+GPU\b",
        line,
    )
    if not hit:
        return False
    observed, expected = int(hit[1]), int(hit[2])
    layers.append((observed, expected))
    return True


@contextmanager
def serving(
    binary: Path, model: Path, service: Service, root: Path, device: str, report: dict
) -> Iterator[None]:
    port = int(service.url.split(":")[-1].split("/")[0])
    if (
        service.url != f"http://{HOST}:{port}/v1"
        or service.key_env != "FEDRAG_SESSION_KEY"
    ):
        raise Blocked("Only the runner-owned loopback endpoint is allowed.")
    key = root / "session"
    key.write_text(secrets.token_hex(32))
    before = resources(root, device=device)["gpu"]
    report["server_flags"] = flags(port)
    layers: list[tuple[int, int]] = []
    layer_lock = threading.Lock()
    layer_evidence = threading.Event()
    start = time.perf_counter()
    proc = subprocess.Popen(
        [binary, "-m", model, "--api-key-file", key, *flags(port)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env=server_env(binary, device),
    )

    def drain() -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            with layer_lock:
                if record_offload(line, layers):
                    layer_evidence.set()

    old = os.environ.get(service.key_env)
    drain_thread = threading.Thread(target=drain, daemon=True)
    try:
        os.environ[service.key_env] = key.read_text()
        drain_thread.start()
        health(proc, service, 300)
        layer_evidence.wait(timeout=10)
        report["cuda_runtime_api"] = runtime_version(proc.pid)
        report["model_load_s"] = time.perf_counter() - start
        delta = gpu(device)["used_mib"] - before["used_mib"]
        report["vram_growth_mib"] = delta
        try:
            count = offload(layers, delta)
            report["layers_offloaded"] = count
        except Blocked as exc:
            with layer_lock:
                observed, expected = layers[-1] if layers else (None, None)
            report.update(
                layers_offloaded_observed=observed,
                layers_offloaded_expected=expected,
                vram_growth_mib=delta,
                vram_growth_required_mib=4096,
                gpu_validation_failure=str(exc),
            )
            raise
        yield
        if proc.poll() is not None:
            raise Blocked("Server exited unexpectedly.")
    finally:
        if old is None:
            os.environ.pop(service.key_env, None)
        else:
            os.environ[service.key_env] = old
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=12)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        drain_thread.join(timeout=2)


@contextmanager
def monitor(device: str, report: dict) -> Iterator[None]:
    stop = threading.Event()
    parent = psutil.Process()
    report.update(
        peak_rss_bytes=None, peak_vram_mib=None, peak_gpu_utilization_pct=None
    )

    def sample() -> None:
        while not stop.is_set():
            try:
                rss = sum(
                    p.memory_info().rss
                    for p in [parent, *parent.children(recursive=True)]
                )
                report["peak_rss_bytes"] = max(rss, report["peak_rss_bytes"] or 0)
                memory = psutil.virtual_memory()
                report["peak_host_used_bytes"] = max(
                    memory.total - memory.available, report.get("peak_host_used_bytes", 0)
                )
                card = gpu(device)
                report["peak_vram_mib"] = max(
                    card["used_mib"], report["peak_vram_mib"] or 0
                )
                if card["utilization_pct"] is not None:
                    report["peak_gpu_utilization_pct"] = max(
                        card["utilization_pct"], report["peak_gpu_utilization_pct"] or 0
                    )
            except (psutil.Error, Blocked):
                pass
            stop.wait(0.5)

    thread = threading.Thread(target=sample, daemon=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join(timeout=10)
