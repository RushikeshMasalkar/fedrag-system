"""Offline only. Exercise real staging, disclosure and reduction at mocked model edges."""

import argparse
import io
import json
import os
import subprocess
import zipfile
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest

from fedrag import kaggle as kg
from fedrag import staged
from fedrag.retrieval import Encoder
from fedrag.schema import Settings, digest

BOOK = Path("notebooks/FedRAG_Kaggle.ipynb")


@pytest.fixture
def pilot(monkeypatch):
    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import check_fedrag_kaggle

    return check_fedrag_kaggle


def test_profiles(pilot):
    before = staged.Profile.read(Path("configs/staged.yaml"))
    p = pilot.profile(0)
    assert p.settings == before.settings and p.workers == 1
    assert p.fingerprint() == before.fingerprint()
    assert before.generation_memory_wait_seconds == 120 and not before.services
    assert before.profile == "laptop" and p.services[0].revision == pilot.REV


def test_cgroup_memory(tmp_path, monkeypatch):
    monkeypatch.setattr(
        kg.psutil, "virtual_memory", lambda: SimpleNamespace(available=800)
    )
    (tmp_path / "memory.max").write_text("900")
    (tmp_path / "memory.current").write_text("700")
    assert kg.available(tmp_path) == 200
    (tmp_path / "memory.max").write_text("max")
    assert kg.available(tmp_path) == 800


def test_visible_devices_and_gates(monkeypatch, tmp_path):
    out = "0, GPU-a, A, 7.5, 580, 15000, 12000, 3000, 10\n1, GPU-b, B, 6.0, 580, 15000, 4000, 11000, 1"
    monkeypatch.setattr(subprocess, "check_output", lambda *a, **k: out)
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "1")
    assert kg.gpu()["name"] == "B"
    with pytest.raises(kg.Blocked, match="VRAM"):
        kg.resources(tmp_path)
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "0")
    monkeypatch.setattr(kg, "available", lambda: 6 * kg.GIB)
    monkeypatch.setattr(kg, "driver_version", lambda: 12080)
    monkeypatch.setattr(
        kg.shutil,
        "disk_usage",
        lambda _: SimpleNamespace(free=2 * kg.GIB, total=20 * kg.GIB),
    )
    assert kg.resources(tmp_path)["gpu"]["free_mib"] == 12000
    with pytest.raises(kg.Blocked, match="disk"):
        kg.resources(tmp_path, 3)
    monkeypatch.setattr(subprocess, "check_output", Mock(side_effect=FileNotFoundError))
    with pytest.raises(kg.Blocked, match="accelerator"):
        kg.gpu()


def test_input_and_cache(pilot, monkeypatch, tmp_path):
    model = tmp_path / pilot.GGUF
    model.write_bytes(b"fake")
    download = Mock(return_value=str(model))
    monkeypatch.setattr(pilot, "hf_hub_download", download)
    args = (pilot.REPO, pilot.REV, pilot.GGUF, 4, digest(b"fake"), tmp_path)
    assert pilot.obtain(*args, tmp_path, True)[0] == model
    download.assert_not_called()
    assert pilot.obtain(*args, None, False)[0] == model
    download.assert_called_once_with(
        "lmstudio-community/Qwen3-8B-GGUF",
        "Qwen3-8B-Q4_K_M.gguf",
        revision=pilot.REV,
        cache_dir=tmp_path,
        local_files_only=True,
        token=False,
    )
    model.write_bytes(b"oops")
    with pytest.raises(kg.Blocked, match="fingerprint"):
        pilot.obtain(*args, tmp_path, True)
    download.side_effect = OSError("sensitive")
    with pytest.raises(kg.Blocked, match="interrupted") as exc:
        pilot.obtain(*args, None, True)
    assert "sensitive" not in str(exc.value)


def test_selective_snapshot(pilot, monkeypatch, tmp_path):
    calls = []

    def verified(repo, rev, name, size, sha, cache, folder, fetch):
        calls.append((repo, name, size))
        assert not fetch
        return tmp_path / "verified", sha

    monkeypatch.setattr(pilot, "obtain", verified)
    args = argparse.Namespace(
        action="experiment", cache=tmp_path, bge_input=None, qwen_input=None
    )
    report = {}
    pilot.weights(args, tmp_path, report)
    assert calls[-1] == (pilot.REPO, "Qwen3-8B-Q4_K_M.gguf", 5027783968)
    assert len(calls) == 11 and set(report["encoder_files_sha256"]) == set(
        pilot.bge.FILES
    )
    assert len(list(tmp_path.rglob("*.safetensors"))) == 1


def test_backend_and_launch(monkeypatch, tmp_path):
    args = kg.flags(8080)
    for name, value in {
        "host": "127.0.0.1",
        "port": "8080",
        "ctx-size": "2048",
        "parallel": "1",
        "alias": "qwen3-8b",
        "n-gpu-layers": "all",
        "reasoning": "off",
        "device": "CUDA0",
    }.items():
        assert args[args.index("--" + name) + 1] == value
    assert "--no-webui" in args and "--offline" in args
    assert args[args.index("--log-verbosity") + 1] == "4"
    assert args[args.index("--log-colors") + 1] == "off"
    monkeypatch.setenv("LLAMA_ARG_HOST", "0.0.0.0")
    binary = tmp_path / "llama-server"
    assert "LLAMA_ARG_HOST" not in kg.server_env(binary, "GPU-test")
    monkeypatch.setattr(subprocess, "check_output", lambda *a, **k: "CPU")
    with pytest.raises(kg.Blocked, match="CUDA0"):
        kg.probe(binary, "GPU-test")
    assert kg.offload([(37, 37)], 5100) == 37
    for layers, delta in [
        ([], 5000),
        ([(0, 37)], 5000),
        ([(36, 37)], 5000),
        ([(37, 37)], 50),
    ]:
        with pytest.raises(kg.Blocked):
            kg.offload(layers, delta)
    assert kg.record_offload(
        b"[INFO]  offloaded   37 / 37  layers to GPU\n", []
    )
    lines = []
    assert kg.record_offload(
        b"[INFO]  offloaded   37 / 37  layers  to  GPU\n", lines
    )
    assert lines == [(37, 37)]


def test_health_and_cleanup(pilot, tmp_path, monkeypatch):
    service = pilot.profile(0).services[0]
    proc = Mock(stdout=io.BytesIO(b"no model loaded"))
    proc.poll.return_value = None
    monkeypatch.setenv("FEDRAG_SESSION_KEY", "existing")
    with pytest.raises(kg.Blocked, match="timeout"):
        kg.health(proc, service, 0)
    monkeypatch.setattr(kg, "resources", lambda *a, **k: {"gpu": {"used_mib": 20}})
    monkeypatch.setattr(subprocess, "Popen", Mock(return_value=proc))
    monkeypatch.setattr(kg, "health", Mock(side_effect=kg.Blocked("timeout")))
    with (
        pytest.raises(kg.Blocked, match="timeout"),
        kg.serving(tmp_path, tmp_path, service, tmp_path, "0", {}),
    ):
        pytest.fail()
    proc.terminate.assert_called_once()
    proc.wait.assert_called_once()
    assert os.environ["FEDRAG_SESSION_KEY"] == "existing"
    service.url = "http://0.0.0.0:1234/v1"
    with (
        pytest.raises(kg.Blocked, match="loopback"),
        kg.serving(tmp_path, tmp_path, service, tmp_path, "0", {}),
    ):
        pytest.fail()


@pytest.mark.parametrize(
    "mode", ["correct", "wrong", "cross", "truncated", "stale", "smoke"]
)
def test_pipeline(pilot, mode, tmp_path, monkeypatch):
    roots = []
    requests = []

    def retrieve(p, run_id, root):
        roots.append(root)
        stage = staged.retrieve(p, run_id, root)
        if mode == "stale":
            (root / "3/index.json").write_text("changed")
        return stage

    def respond(req):
        if req.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "qwen3-8b"}]})
        body = json.loads(req.content)
        assert body["response_format"]["json_schema"][
            "schema"
        ] == staged.generation_schema(True)
        assert body["temperature"] == 0 and body["max_tokens"] == 256
        (row,) = json.loads(body["messages"][1]["content"])["evidence"]
        if mode == "smoke":
            value = row["text"].split()[-1].rstrip(".")
        else:
            assert row["text"].startswith(f"Depot {len(requests)} ")
            value = "amber" if mode == "wrong" else "violet"
        requests.append(row["handle"])
        data = {
            "claims": [
                dict(
                    key="answer",
                    value=value,
                    sources=[requests[0] if mode == "cross" else row["handle"]],
                )
            ]
        }
        return httpx.Response(
            200,
            json=dict(
                model="qwen3-8b",
                usage=dict(prompt_tokens=12, completion_tokens=5),
                choices=[
                    dict(
                        finish_reason="length" if mode == "truncated" else "stop",
                        message=dict(content=json.dumps(data)),
                    )
                ],
            ),
        )

    monkeypatch.setattr(
        staged.Service,
        "connect",
        lambda self: httpx.Client(
            base_url=self.url, transport=httpx.MockTransport(respond)
        ),
    )
    monkeypatch.setattr(staged, "Encoder", lambda c: Encoder(Settings()))
    monkeypatch.setattr(pilot.check_fedrag, "retrieval_process", retrieve)
    monkeypatch.setattr(pilot, "compatibility", lambda: {})
    monkeypatch.setattr(
        subprocess,
        "check_output",
        lambda cmd, **kw: "" if "status" in cmd else "a" * 40,
    )
    monkeypatch.setattr(kg, "resources", lambda *a: {"gpu": {"uuid": "GPU-redacted"}})
    monkeypatch.setattr(kg, "backend", lambda *a: (tmp_path, {}))
    monkeypatch.setattr(pilot, "weights", lambda *a: tmp_path)
    monkeypatch.setattr(kg, "monitor", lambda *a: nullcontext())
    monkeypatch.setattr(kg, "serving", lambda *a: nullcontext())
    args = argparse.Namespace(
        confirm_synthetic=True,
        port=0,
        cache=tmp_path,
        action="smoke" if mode == "smoke" else "experiment",
    )
    report = pilot.run(args)
    assert all(not path.exists() for path in roots)
    assert all(
        key not in json.dumps(report)
        for key in [
            "Depot",
            "violet",
            "amber",
            "GPU-redacted",
            "state.json",
            "seal",
            *requests,
        ]
    )
    if mode == "smoke":
        assert (
            report["smoke"]["correct"]
            and len(requests) == 1
            and not report["responses"]
        )
    elif mode == "stale":
        assert (
            report["phase"] == "handoff"
            and report["status"] == "failed"
            and not requests
        )
    elif mode in ("cross", "truncated"):
        assert report["status"] == "failed" and report["failed_calls"] == (
            4 if mode == "cross" else 5
        )
        assert "correct_queries" not in report
    else:
        assert report["status"] == "completed" and report["correct_queries"] == int(
            mode == "correct"
        )
        assert (
            report["valid_packets"]
            == report["successful_calls"]
            == report["citations_valid_count"]
            == 5
        )
        assert report["total_tokens"] == 85 and report["communication_bytes"] > 0
        assert report["aggregates"][0]["support_count"] == 5


def test_notebook_structure():
    notebook = json.loads(BOOK.read_text())
    cells = notebook["cells"]
    assert (
        notebook["nbformat"] == 4 and len({c["id"] for c in cells}) == len(cells) == 14
    )
    for i, cell in enumerate(cells, 1):
        source = "".join(cell["source"])
        assert f"{i} · " in source.splitlines()[0]
        if cell["cell_type"] == "code":
            assert cell["execution_count"] is None and cell["outputs"] == []
            compile(source, str(BOOK), "exec")
    result_source = "".join(cells[11]["source"])
    for field in (
        "Total queries",
        "Correct queries",
        "Successful calls",
        "Failed calls",
        "Valid packets",
        "Citation validity count",
        "Egress validation count",
        "Total tokens",
        "Mean index build latency s",
        "Mean retrieval latency s",
        "Mean generation latency s",
        "Mean aggregation latency s",
        "Experiment duration s",
        "Model loading duration s",
        "Peak process RSS GiB",
        "Peak GPU VRAM MiB",
        "GPU layers offloaded",
        "Simulated query bytes",
        "Simulated response bytes",
        "Total simulated communication bytes",
    ):
        assert field in result_source


def test_notebook_reuse_and_export(tmp_path):
    cells = json.loads(BOOK.read_text())["cells"]
    checkout = "".join(cells[3]["source"]).split("try:\n    commit")[0]
    namespace = {"subprocess": subprocess}
    exec(checkout, namespace)
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", "-b", "main", repo], check=True)
    (repo / "scripts").mkdir()
    (repo / "scripts/check_fedrag_kaggle.py").touch()
    subprocess.run(["git", "-C", repo, "add", "scripts"], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            repo,
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-qm",
            "fixture",
        ],
        check=True,
    )
    clone = tmp_path / "clone"
    repeat = namespace["checkout"]
    sha = repeat(clone, str(repo), "main")
    assert repeat(clone, str(repo), sha) == sha
    (clone / "untracked").touch()
    with pytest.raises(RuntimeError):
        repeat(clone, str(repo), "main")
    export = "".join(cells[12]["source"]).split("display(FileLink")[0]
    reports = {
        "experiment": {"run_id": "abc"},
        "smoke": {"run_id": "xyz"},
        "private": "excluded",
    }
    import uuid

    exec(
        export,
        dict(
            json=json,
            MODE="experiment",
            OUTPUT=tmp_path,
            reports=reports,
            timings={},
            uuid=uuid,
        ),
    )
    with zipfile.ZipFile(next(tmp_path.glob("*.zip"))) as z:
        assert set(z.namelist()) == {"experiment.json", "smoke.json", "setup.json"}
        assert b"excluded" not in z.read("experiment.json")


def test_release_cache_integrity(tmp_path, monkeypatch):
    import tarfile

    pins = {}
    for prefix, target in [
        ("llama", "llama-server"),
        ("cudart-llama", "libcudart.so.12"),
    ]:
        archive = (
            tmp_path / kg.TAG / f"{prefix}-{kg.TAG}-bin-ubuntu-cuda-12.8-x64.tar.gz"
        )
        archive.parent.mkdir(exist_ok=True)
        with tarfile.open(archive, "w:gz") as tar:
            entry = tarfile.TarInfo(f"{prefix}-{kg.TAG}/{target}")
            entry.size = 4
            tar.addfile(entry, io.BytesIO(b"test"))
        pins[prefix] = digest(archive.read_bytes())
    monkeypatch.setattr(kg, "ASSETS", pins)
    monkeypatch.setattr(kg.platform, "machine", lambda: "x86_64")
    monkeypatch.setattr(kg, "resources", lambda *a: {})
    monkeypatch.setattr(kg, "probe", lambda *a: None)
    info = dict(gpu=dict(uuid="GPU-test", compute="7.5"), cuda_driver_api=12080)
    binary, meta = kg.backend(tmp_path, info, True)
    assert meta["kind"] == "official-release"
    assert kg.backend(tmp_path, info, False) == (binary, meta)
    (binary.parent / "libcudart.so.12").write_bytes(b"changed")
    with pytest.raises(kg.Blocked):
        kg.backend(tmp_path, info, False)


def test_consent_and_interrupt(pilot, monkeypatch):
    args = argparse.Namespace(action="experiment", confirm_synthetic=False)
    assert pilot.run(args)["status"] == "blocked"
    args.confirm_synthetic = True

    def interrupt(args, root, report):
        (root / "private").touch()
        folders.append(root)
        raise KeyboardInterrupt

    folders = []
    monkeypatch.setattr(pilot, "execute", interrupt)
    assert pilot.run(args)["status"] == "interrupted"
    assert not folders[0].exists()


def test_uv_discovery_layouts_and_reuse(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import setup_kaggle

    bootstrap = tmp_path / "bootstrap"
    standard = bootstrap / "bin/uv"
    standard.parent.mkdir(parents=True)
    standard.write_text("uv")
    standard.chmod(0o755)
    monkeypatch.setattr(setup_kaggle, "uv_version", lambda p: "0.13.9")
    assert setup_kaggle.resolve_uv(tmp_path) == standard

    standard.unlink()
    alternate = bootstrap / "local/bin/uv"
    alternate.parent.mkdir(parents=True)
    alternate.write_text("uv")
    alternate.chmod(0o755)
    resolved = setup_kaggle.resolve_uv(tmp_path)
    assert resolved == bootstrap / "bin/uv"
    assert resolved.is_symlink()
    assert resolved.resolve() == alternate.resolve()

    assert setup_kaggle.resolve_uv(tmp_path) == resolved


def test_uv_discovery_rejects_missing_wrong_and_outside(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import setup_kaggle

    bootstrap = tmp_path / "bootstrap"
    bootstrap.mkdir()
    assert setup_kaggle.resolve_uv(tmp_path) is None

    wrong = bootstrap / "bin/uv"
    wrong.parent.mkdir()
    wrong.write_text("uv")
    wrong.chmod(0o755)
    monkeypatch.setattr(setup_kaggle, "uv_version", lambda p: "0.12.0")
    assert setup_kaggle.resolve_uv(tmp_path) is None
    wrong.unlink()

    outside = tmp_path.parent / ("outside-" + tmp_path.name)
    outside.mkdir(exist_ok=True)
    outside_uv = outside / "uv"
    outside_uv.write_text("uv")
    outside_uv.chmod(0o755)
    (bootstrap / "escape").symlink_to(outside_uv)
    monkeypatch.setattr(setup_kaggle, "uv_version", lambda p: "0.13.9")
    assert setup_kaggle.resolve_uv(tmp_path) is None


def test_uv_stage_failures_are_sanitized(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import setup_kaggle

    monkeypatch.setattr(
        setup_kaggle.subprocess,
        "run",
        lambda *a, **k: (_ for _ in ()).throw(
            subprocess.SubprocessError("authorization=secret private prompt")
        ),
    )
    with pytest.raises(SystemExit, match="uv sync failed") as exc:
        setup_kaggle.run_stage("uv sync", ["uv", "sync"])
    assert "secret" not in str(exc.value)
