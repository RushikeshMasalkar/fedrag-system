"""Offline resource fault injection. No real accelerator or server."""

import io
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from zipfile import ZipFile

import citation_infra as worker
import httpx
import pytest
from behavior import design, receipt
from behavior.design import Stop
from citation_setup import environment, record, resources
from test_track_a_behavior import Script

from fedrag import kaggle as kg

CARD = "0, GPU-private, Tesla T4, 7.5, 580.1, 15360, 7168, 100, N/A"
SESSION = "1" * 32


class Driver:
    def cuDriverGetVersion(self, pointer):
        pointer._obj.value = 12080
        return 0


def fail(error):
    return Mock(side_effect=error)


@pytest.fixture
def machine(monkeypatch, tmp_path):
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "0")
    monkeypatch.setattr(subprocess, "check_output", Mock(return_value=CARD))
    monkeypatch.setattr(
        kg.psutil, "virtual_memory", lambda: SimpleNamespace(available=16 * kg.GIB)
    )
    monkeypatch.setattr(
        shutil,
        "disk_usage",
        lambda path: SimpleNamespace(free=16 * kg.GIB, total=32 * kg.GIB),
    )
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {0, 1})
    monkeypatch.setattr(kg.ctypes, "CDLL", Mock(return_value=Driver()))
    original = resources.check
    monkeypatch.setattr(
        resources, "check", lambda root, gate: original(root, gate, tmp_path)
    )
    monkeypatch.setattr(
        worker.urllib.request, "urlopen", fail(AssertionError("no downloads"))
    )
    return tmp_path


def experiment(path):
    return record.Infrastructure(
        path / "test.zip", SESSION, 0, scripted=True, clock=lambda: 1
    )


@pytest.mark.parametrize(
    "raw,reason",
    [
        ("", "gpu_discovery"),
        ("one,two", "gpu_discovery"),
        (CARD.replace("7168", "N/A"), "gpu_discovery"),
        (CARD.replace("Tesla T4", "A100"), "gpu_type"),
        (CARD.replace("7.5", "8.0"), "gpu_compute"),
        (CARD.replace("7168", "7167"), "vram"),
        (CARD.replace("0, GPU", "1, GPU"), "gpu_discovery"),
        (FileNotFoundError("private"), "gpu_discovery"),
    ],
)
def test_gpu_failures(machine, monkeypatch, raw, reason):
    monkeypatch.setattr(
        subprocess,
        "check_output",
        fail(raw) if isinstance(raw, Exception) else Mock(return_value=raw),
    )
    with pytest.raises(Stop, match=reason):
        experiment(machine).check(machine, "readiness")
    assert record.verify(machine / "test.zip")["stop"] == reason


def test_visibility(machine, monkeypatch):
    second = CARD.replace("0, GPU-private", "1, GPU-second").replace("7168", "15000")
    monkeypatch.setattr(
        subprocess, "check_output", Mock(return_value=second + "\n" + CARD)
    )
    ex = experiment(machine)
    assert ex.check(machine, "readiness") == "GPU-private"
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "1")
    with pytest.raises(Stop, match="gpu_visibility"):
        ex.check(machine, "acquisition", "GPU-private")
    assert record.verify(ex.path)["readiness"]["stage"] == "acquisition"


@pytest.mark.parametrize(
    "failure",
    [
        "cuda_load",
        "cuda_api",
        "cpu_affinity",
        "cpu_cgroup",
        "effective_ram",
        "memory_cgroup",
        "memory_query",
        "disk_space",
        "disk_query",
        "resource_internal",
    ],
)
def test_sanitized_setup_stop(machine, monkeypatch, failure):
    secret = "sensitive-sentinel"
    if failure == "cuda_load":
        monkeypatch.setattr(kg.ctypes, "CDLL", fail(OSError(secret)))
    elif failure == "cuda_api":
        monkeypatch.setattr(kg.ctypes, "CDLL", lambda name: object())
    elif failure == "cpu_affinity":
        monkeypatch.setattr(os, "sched_getaffinity", fail(PermissionError(secret)))
    elif failure == "cpu_cgroup":
        (machine / "cpu.max").write_text("10000 0")
    elif failure == "effective_ram":
        (machine / "memory.max").write_text(str(5 * kg.GIB))
        (machine / "memory.current").write_text(str(2 * kg.GIB))
        assert kg.psutil.virtual_memory().available >= 5 * kg.GIB
    elif failure == "memory_cgroup":
        (machine / "memory.max").write_text(secret)
    elif failure == "memory_query":
        monkeypatch.setattr(kg, "available", fail(OSError(secret)))
    elif failure == "disk_space":
        monkeypatch.setattr(
            shutil,
            "disk_usage",
            lambda path: SimpleNamespace(free=(8 if path == machine else 20) * kg.GIB),
        )
        assert shutil.disk_usage(Path("/tmp")).free >= 16 * kg.GIB
    elif failure == "disk_query":
        monkeypatch.setattr(shutil, "disk_usage", fail(OSError(secret)))
    else:
        monkeypatch.setattr(kg, "gpu", fail(RuntimeError(secret)))
    ex = experiment(machine)
    with pytest.raises(Stop, match=failure):
        ex.check(machine, "readiness")
    info = record.verify(ex.path)
    assert info["stop"] == failure and info["decision"]["outcome"] == "partial"
    assert info["calls"]["unused"] == 88 and info["calls"]["uncertain"] == 0
    with ZipFile(ex.path) as archive:
        content = b"".join(archive.read(name) for name in archive.namelist())
        assert all(
            x.encode() not in content for x in (secret, "GPU-private", str(machine))
        )
    assert isinstance(worker.urllib.request.urlopen, Mock)
    worker.urllib.request.urlopen.assert_not_called()
    with pytest.raises(Stop):
        ex.check(machine, "readiness")
    with pytest.raises(FileExistsError):
        experiment(machine)


@pytest.mark.parametrize(
    "raw", ["", "0 100", "max -5", "text 1", "2", "bad tokens here"]
)
def test_invalid_quota(machine, raw):
    (machine / "cpu.max").write_text(raw)
    with pytest.raises(Stop, match="cpu_cgroup"):
        resources.cpu_quota(machine)


def test_boundaries_and_v1_cgroup(machine):
    folder = machine / "memory"
    folder.mkdir()
    (folder / "memory.limit_in_bytes").write_text(str(5 * kg.GIB))
    (folder / "memory.usage_in_bytes").write_text(str(kg.GIB))
    (machine / "cpu.max").write_text("50000 100000")
    assert resources.check(machine, {}) == "GPU-private"
    (machine / "cpu.max").write_text("max 100000")
    resources.cpu_quota(machine)
    for driver in (
        SimpleNamespace(cuDriverGetVersion=lambda pointer: 1),
        SimpleNamespace(cuDriverGetVersion=lambda pointer: 0),
    ):
        with pytest.raises(Stop, match="cuda_api"):
            resources.check_driver(driver)


def test_parent_success_does_not_establish_driver(machine, monkeypatch):
    monkeypatch.setattr(
        subprocess,
        "check_output",
        lambda args, **kw: "Tesla T4, 7168, 7.5" if "-i" in args else CARD,
    )
    name, free, cc = map(
        str.strip,
        subprocess.check_output(["nvidia-smi", "-i", "0"], text=True).split(","),
    )
    assert name == "Tesla T4" and int(free) >= 7168 and cc == "7.5"
    assert kg.gpu()["name"] == name
    monkeypatch.setattr(kg.ctypes, "CDLL", fail(OSError("private")))
    with pytest.raises(kg.Blocked, match="CUDA driver unavailable"):
        kg.resources(machine, 9)
    with pytest.raises(Stop, match="cuda_load"):
        resources.run_gate(machine, {}, "readiness")


def test_loader_in_fresh_interpreter(tmp_path, monkeypatch):
    # A private, inert C fixture under a unique name cannot load an installed
    # CUDA driver. The actual ctypes loader runs in a new process on each side.
    compiler = shutil.which("cc")
    if sys.platform != "linux" or not compiler:
        pytest.skip("Linux C compiler required for the loader fixture")
    library = "libfedrag_loader_fixture.so.1"
    subprocess.run(
        [compiler, "-shared", "-fPIC", "-x", "c", "-", "-o", tmp_path / library],
        input=b"int cuDriverGetVersion(int *p){*p=12080;return 0;}",
        check=True,
    )
    code = f"""import ctypes
from fedrag import kaggle as kg
from citation_setup import resources
load = ctypes.CDLL
ctypes.CDLL=lambda name:load({library!r})
try:
    assert kg.driver_version()==12080
    resources.check_driver(resources.load_driver())
except kg.Blocked:
    print("unavailable")
else:
    print("available")
"""
    monkeypatch.setenv("LD_LIBRARY_PATH", f"{tmp_path}::.:/untrusted")
    monkeypatch.setenv("LD_PRELOAD", "untrusted")
    monkeypatch.setenv("TEST_SECRET", "sensitive-sentinel")
    monkeypatch.setattr(environment, "DRIVER_DIRS", (str(tmp_path),))
    assert not environment.trusted(str(tmp_path))
    for allowed in (False, True):
        if allowed:
            monkeypatch.setattr(environment, "trusted", lambda path: True)
        env = environment.worker_env(tmp_path)
        assert not set(env) & {"LD_PRELOAD", "TEST_SECRET"}
        assert env.get("LD_LIBRARY_PATH") == (str(tmp_path) if allowed else None)
        env["PYTHONPATH"] = os.pathsep.join(
            str(design.ROOT / k) for k in ("tests", "src")
        )
        result = subprocess.run(
            [sys.executable, "-c", code],
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        assert result.stdout.strip() == ("available" if allowed else "unavailable")


def test_original_reader(tmp_path):
    path = tmp_path / "old.zip"
    run = receipt.initial("synthetic", SESSION)
    run.update(elapsed_ms=193707, stop="resource")
    run["times"]["setup"] = 193707
    receipt.save(path, run, [], design.plan())
    assert record.verify(path) == receipt.verify(path)
    with pytest.raises(Stop):
        record.verify(path, allow_original=False)


@pytest.mark.parametrize("fault", ["", "transport"])
def test_scripted_repaired_experiment(machine, fault):
    ex = experiment(machine)
    mock = Script(fault)
    ex.attach(
        httpx.Client(
            base_url="http://127.0.0.1/v1", transport=httpx.MockTransport(mock)
        )
    )
    with pytest.raises(Stop, match="schedule"):
        ex.advance("preflight", True)
    device = ex.check(machine, "readiness")
    ex.check(machine, "acquisition", device)
    ex.advance("preflight", True)
    ex.advance("admission", True)
    if fault:
        with pytest.raises(Stop, match="transport"):
            ex.advance("study", True)
        result = record.verify(ex.path)
        assert (
            mock.calls == 10
            and result["calls"]["uncertain"] == 1
            and result["calls"]["unused"] == 78
        )
        with pytest.raises(Stop):
            ex.advance("study", True)
    else:
        ex.advance("study", True)
        result = ex.finish()
        assert mock.calls == 88 and result["calls"]["closed_pairs"] == 40
        assert result["calls"]["unused"] == result["calls"]["uncertain"] == 0
    assert result["mode"] == "scripted"


def test_consumed_worker_failure(machine, monkeypatch, capsys):
    monkeypatch.setattr(worker, "PRIVATE", machine)
    monkeypatch.setattr(worker, "ROOT", machine / "repo")
    monkeypatch.setattr(worker, "WORK", machine)
    monkeypatch.setattr(worker, "ARCHIVE", machine / "private.zip")
    monkeypatch.setattr(worker.os, "umask", Mock())
    monkeypatch.setattr(worker.signal, "signal", Mock())
    monkeypatch.setattr(worker.signal, "setitimer", Mock())
    monkeypatch.setattr(worker, "acquire_and_run", fail(AssertionError("download")))
    worker.ROOT.mkdir()
    monkeypatch.chdir(worker.ROOT)
    for k, v in environment.worker_env(machine).items():
        monkeypatch.setenv(k, v)
    if "LD_LIBRARY_PATH" not in environment.worker_env(machine):
        monkeypatch.delenv("LD_LIBRARY_PATH", raising=False)
    monkeypatch.delenv("LD_PRELOAD", raising=False)
    import time

    (machine / "allocation").write_text(
        f"{SESSION} {time.monotonic()} {design.digest(design.encode(record.plan()))}"
    )
    monkeypatch.setattr(kg.ctypes, "CDLL", fail(OSError("private")))
    for error in (Stop, FileExistsError):
        monkeypatch.setattr(sys, "stdin", io.StringIO(f"{SESSION} approve setup\n"))
        with pytest.raises(error):
            worker.worker()
    assert isinstance(worker.acquire_and_run, Mock)
    worker.acquire_and_run.assert_not_called()
    assert record.verify(worker.ARCHIVE)["stop"] == "cuda_load"
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("cause", ["timer", "type", "affinity", "loader", "disk"])
def test_original_worker_loses_cause(machine, monkeypatch, cause):
    import time

    import citation_behavior as original

    root = machine / "repo"
    root.mkdir()
    monkeypatch.chdir(root)
    for name, path in dict(
        ROOT=root, PRIVATE=machine, WORK=machine, ARCHIVE=machine / "v1.zip"
    ).items():
        monkeypatch.setattr(original, name, path)
    (machine / "allocation").write_text(
        f"{SESSION} {time.monotonic()} {record.ORIGINAL}"
    )
    monkeypatch.setattr(original.os, "umask", Mock())
    monkeypatch.setattr(original.signal, "signal", Mock())
    monkeypatch.setattr(original.signal, "setitimer", Mock())
    monkeypatch.setattr(
        sys,
        "stdin",
        io.StringIO(f"{SESSION} approve setup\n{SESSION} approve acquisition\n"),
    )
    if cause == "timer":
        monkeypatch.setattr(original.signal, "setitimer", fail(ValueError("fixture")))
    elif cause == "type":
        monkeypatch.setattr(
            subprocess,
            "check_output",
            Mock(return_value=CARD.replace("Tesla T4", "A100")),
        )
    elif cause == "affinity":
        monkeypatch.setattr(os, "sched_getaffinity", fail(PermissionError("fixture")))
    elif cause == "loader":
        monkeypatch.setattr(kg.ctypes, "CDLL", fail(OSError("fixture")))
    else:
        monkeypatch.setattr(
            shutil, "disk_usage", lambda path: SimpleNamespace(free=8 * kg.GIB)
        )
    with pytest.raises(Stop, match="resource"):
        original.worker()
    actual = record.verify(original.ARCHIVE)
    assert actual["stop"] == "resource" and actual["calls"]["unused"] == 88
    assert isinstance(worker.urllib.request.urlopen, Mock)
    worker.urllib.request.urlopen.assert_not_called()


def test_acquisition_requires_separate_approval(machine, monkeypatch, capsys):
    ex = experiment(machine)
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    with pytest.raises(Stop, match="approval"):
        worker.prepare(ex, SESSION)
    assert capsys.readouterr().out == "readiness\n"
    ex.stop("approval")
    assert record.verify(ex.path)["stop"] == "approval"
    assert isinstance(worker.urllib.request.urlopen, Mock)
    worker.urllib.request.urlopen.assert_not_called()


def test_device_changed_after_gate(machine, monkeypatch):
    ex = experiment(machine)
    device = ex.check(machine, "readiness")
    monkeypatch.setattr(
        subprocess,
        "check_output",
        Mock(return_value=CARD.replace("GPU-private", "GPU-other")),
    )
    with pytest.raises(Stop, match="gpu_visibility"):
        ex.check(machine, "acquisition", device)
    assert record.verify(ex.path)["readiness"]["stage"] == "acquisition"


def test_diagnostics_are_closed(machine):
    ex = experiment(machine)
    ex.stop("setup_internal")
    assert record.verify(ex.path)["stop"] == "setup_internal"
    # Even an internally consistent checksum set cannot extend the evidence vocabulary.
    for key, value in [("step", "raw"), ("failure", "other"), ("detail", "private")]:
        gate = ex.gate | {key: value}
        receipt.save(ex.path, ex.run, [], ex.proposal | dict(readiness=gate))
        with pytest.raises(Stop):
            record.verify(ex.path)


def test_timing(machine):
    ex = experiment(machine)
    ex.clock = lambda: 3480
    with pytest.raises(Stop, match="deadline"):
        ex.check(machine, "readiness")
    assert isinstance(worker.urllib.request.urlopen, Mock)
    worker.urllib.request.urlopen.assert_not_called()


def test_frozen_behavior_identity():
    proposal = record.plan()
    original = design.plan()
    assert (
        proposal["behavior_plan"]
        == design.digest(design.encode(original))
        == record.ORIGINAL
    )
    assert proposal["source"] != original["source"]
    for k, v in original.items():
        if k not in ("version", "source"):
            assert proposal[k] == v
