"""Post-sync resource gates for the synthetic worker. No inference or retrieval."""

import ctypes
import os
import shutil
from pathlib import Path

from behavior.design import Stop, require

from fedrag import kaggle as kg

FAILURES = {
    "visibility": ("gpu_visibility",),
    "discovery": ("gpu_discovery",),
    "device": ("gpu_type", "gpu_compute", "vram"),
    "memory": ("memory_query", "memory_cgroup", "effective_ram"),
    "storage": ("disk_query", "disk_space"),
    "affinity": ("cpu_affinity",),
    "quota": ("cpu_cgroup",),
    "loader": ("cuda_load",),
    "driver": ("cuda_api",),
}
CODES = {code for codes in FAILURES.values() for code in codes} | {"resource_internal"}
LIMITS = dict(vram_mib=7168, ram_gib=4, disk_gib=9)


def cpu_quota(root: Path) -> None:
    try:
        raw = (root / "cpu.max").read_text()
    except FileNotFoundError:
        return
    except (OSError, UnicodeError):
        raise Stop("cpu_cgroup") from None
    try:
        quota, period = raw.split()
        require(int(period) > 0 and (quota == "max" or int(quota) > 0), "cpu_cgroup")
    except ValueError:
        raise Stop("cpu_cgroup") from None


def load_driver():
    try:
        return ctypes.CDLL("libcuda.so.1")
    except OSError:
        raise Stop("cuda_load") from None


def check_driver(driver):
    version = ctypes.c_int()
    try:
        status = driver.cuDriverGetVersion(ctypes.byref(version))
    except (AttributeError, OSError, ctypes.ArgumentError):
        raise Stop("cuda_api") from None
    require(status == 0 and version.value > 0, "cuda_api")


def check(root: Path, gate: dict, cgroup: Path = Path("/sys/fs/cgroup")) -> str:
    """Return the selected UUID only to the in-process server launcher."""
    gate["step"] = "visibility"
    require(os.environ.get("CUDA_VISIBLE_DEVICES") == "0", "gpu_visibility")
    gate["step"] = "discovery"
    try:
        card = kg.gpu()
    except kg.Blocked:
        raise Stop("gpu_discovery") from None
    require(bool(card["uuid"]), "gpu_discovery")
    gate["step"] = "device"
    require(card["name"] in ("Tesla T4", "NVIDIA T4", "T4"), "gpu_type")
    require(card["compute"] == "7.5", "gpu_compute")
    require(card["free_mib"] >= LIMITS["vram_mib"], "vram")
    gate["step"] = "memory"
    try:
        free = kg.available(cgroup)
    except (ValueError, FileNotFoundError):
        raise Stop("memory_cgroup") from None
    except OSError:
        raise Stop("memory_query") from None
    require(free >= LIMITS["ram_gib"] * kg.GIB, "effective_ram")
    gate["step"] = "storage"
    try:
        space = shutil.disk_usage(root).free
    except OSError:
        raise Stop("disk_query") from None
    require(space >= LIMITS["disk_gib"] * kg.GIB, "disk_space")
    gate["step"] = "affinity"
    try:
        require(bool(os.sched_getaffinity(0)), "cpu_affinity")
    except (AttributeError, OSError):
        raise Stop("cpu_affinity") from None
    gate["step"] = "quota"
    cpu_quota(cgroup)
    gate["step"] = "loader"
    driver = load_driver()
    gate["step"] = "driver"
    check_driver(driver)
    return card["uuid"]


def run_gate(root: Path, gate: dict, stage: str, device: str | None = None) -> str:
    gate.update(stage=stage, step="visibility", failure=None)
    try:
        current = check(root, gate)
        if device is not None:
            gate["step"] = "visibility"
            require(current == device, "gpu_visibility")
    except Stop as exc:
        if str(exc) in CODES:
            gate["failure"] = str(exc)
        raise
    except Exception:
        gate["failure"] = "resource_internal"
        raise Stop("resource_internal") from None
    gate["step"] = "passed"
    return current
