import json
import shutil
from pathlib import Path

import httpx
import pytest

from fedrag import endpoint, staged
from fedrag.retrieval import Encoder
from fedrag.schema import Packet, Settings


@pytest.fixture
def runner(monkeypatch):
    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import check_fedrag

    return check_fedrag


@pytest.fixture
def profile(tmp_path, monkeypatch):
    p = staged.Profile.read(Path("configs/staged.yaml"))
    p.fixture = Path(shutil.copytree(p.fixture, tmp_path / "fixture"))
    for i in range(p.settings.clients):
        p.corpus(i).write_text(
            json.dumps(
                [dict(id="local", text=f"PRIVATE_{i} Parcel M31 has status violet.")]
            )
        )

    def fake_weights(c):
        assert c.encoder == "small" and c.generator == "endpoint"
        return Encoder(Settings())

    monkeypatch.setattr(staged, "Encoder", fake_weights)
    return p


def install_service(monkeypatch, answers):
    requests = []

    def respond(req):
        if req.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "qwen3-8b"}]})
        body = json.loads(req.content)
        assert body["model"] == "qwen3-8b"
        assert body["response_format"]["json_schema"][
            "schema"
        ] == staged.generation_schema(True)
        assert "/no_think" in body["messages"][0]["content"]
        evidence = json.loads(body["messages"][1]["content"])["evidence"]
        assert len(evidence) == 1
        row = evidence[0]
        assert row["text"].startswith(f"PRIVATE_{len(requests)} ")
        requests.append(row)
        value = answers[len(requests) - 1]
        sources = [row["handle"]]
        if value == "cross":
            sources = [requests[0]["handle"]]
        if value == "copy":
            value = row["text"]
        claims = [dict(key="answer", value=value, sources=sources)] if value else []
        return httpx.Response(
            200,
            json=dict(
                model="qwen3-8b",
                usage=dict(prompt_tokens=15, completion_tokens=4),
                choices=[
                    dict(
                        finish_reason="length" if value == "truncated" else "stop",
                        message=dict(content=json.dumps(dict(claims=claims))),
                    )
                ],
            ),
        )

    monkeypatch.setenv("LM_STUDIO_MODEL", "qwen3-8b")
    monkeypatch.setattr(
        endpoint,
        "client",
        lambda: httpx.Client(
            base_url="http://127.0.0.1:1234/v1", transport=httpx.MockTransport(respond)
        ),
    )
    return requests


def test_integrated_runner(profile, runner, monkeypatch, tmp_path, caplog):
    calls = install_service(monkeypatch, ["violet"] * 5)
    events = []
    now = [0.0]
    monkeypatch.setattr(runner.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(runner.time, "sleep", lambda seconds: now.__setitem__(0, now[0] + seconds))
    monkeypatch.setattr(
        runner.bge, "prepare_files", lambda fetch: {} if not fetch else pytest.fail()
    )
    monkeypatch.setattr(
        runner.qwen,
        "windows",
        lambda command: "C:\\Users\\fixture" if command == "$env:USERPROFILE" else "0",
    )
    monkeypatch.setattr(runner.subprocess, "check_output", lambda *a, **k: "/tmp")
    monkeypatch.setattr(runner.qwen, "monitor", lambda *_: None)
    monkeypatch.setattr(runner.qwen, "available_kib", lambda: 9 * 1024**2)
    monkeypatch.setattr(runner.qwen, "instance", lambda api: [])

    def memory(report, n):
        events.append(n)
        report["windows_samples_kib"].append(9 * 1024**2)

    monkeypatch.setattr(runner, "memory_gate", memory)
    monkeypatch.setattr(runner, "laptop_ready", lambda *a, **k: None)
    monkeypatch.setattr(runner, "checksum", lambda path: runner.QWEN_SHA)
    wait = runner.wait_for_generation_memory

    def wait_and_check(*args, **kwargs):
        wait(*args, **kwargs)
        assert args[0]["generation_eligible"]
        events.append("eligible")

    monkeypatch.setattr(runner, "wait_for_generation_memory", wait_and_check)

    def load(*args):
        assert events[-1] == "eligible"
        events.append("load")

    monkeypatch.setattr(runner.qwen, "load_instance", load)
    paths = []

    def retrieve(p, run_id, root):
        stage = staged.retrieve(p, run_id, root)
        paths.append(root)
        assert len({x["index"] for x in stage["receipts"]}) == 5
        for i in range(5):
            folder = root / str(i)
            assert folder.stat().st_mode & 0o077 == 0
            assert (folder / "index.faiss").is_file()
            assert "PRIVATE_" not in (folder / "state.json").read_text()
            assert f"PRIVATE_{i}".encode() in (folder / "local.db").read_bytes()
        events.append("retrieved")
        return stage

    monkeypatch.setattr(runner, "retrieval_process", retrieve)
    report = runner.run(profile, False, True, tmp_path)
    assert events == [4, "retrieved", "eligible", "load"]
    assert not paths[0].exists()
    assert report["status"] == "passed"
    assert report["generation_memory_checks"] == 4
    assert report["generation_memory_consecutive_safe_samples"] == 4
    assert report["generation_eligible"]
    assert not report["retrieval_repeated"]
    assert report["completion_attempts"] == len(calls) == 5
    assert report["prompt_tokens"] == 75 and report["completion_tokens"] == 20
    assert report["aggregates"][0]["supporting_clients"] == [list(range(5))]
    assert report["query_bytes"] == 5 * len(
        profile.queries()[0].model_dump_json().encode()
    )
    assert report["response_bytes"] > 0 and report["generation_failures"] == 0
    assert len({row["handle"] for row in calls}) == 5
    saved = (tmp_path / report["run_id"] / "report.json").read_text()
    assert json.loads(saved) == report
    for forbidden in ("PRIVATE_", "violet", "M31", calls[0]["handle"]):
        assert forbidden not in saved + caplog.text


@pytest.mark.parametrize(
    "change",
    ["query", "run", "corpus", "client", "index", "checkpoint", "version", "config"],
)
def test_reject_stale(profile, tmp_path, change):
    qs = profile.queries()
    stage = staged.retrieve(profile, "first", tmp_path)
    if change == "query":
        qs[0].query = "different"
    elif change == "corpus":
        profile.corpus(0).write_text("[]")
    elif change == "client":
        shutil.copyfile(tmp_path / "1/state.json", tmp_path / "0/state.json")
    elif change == "index":
        (tmp_path / "0/index.faiss").write_bytes(b"changed")
    elif change == "checkpoint":
        (tmp_path / "0/encoder.pt").write_bytes(b"foreign")
    elif change == "version":
        stage["version"] = "foreign"
    elif change == "config":
        profile.settings.candidates += 1
    with pytest.raises(ValueError):
        staged.verify(
            profile, "second" if change == "run" else "first", tmp_path, stage, qs
        )


@pytest.mark.parametrize(
    "answers,failures,abstentions",
    [
        (["violet", "cross", "copy", "truncated"], 3, 1),
        (["violet", "teal", "", ""], 0, 3),
        (["violet", "", "", ""], 0, 4),
    ],
)
def test_boundary(profile, tmp_path, monkeypatch, answers, failures, abstentions):
    profile.corpus(4).write_text("[]")
    calls = install_service(monkeypatch, answers)
    stage = staged.retrieve(profile, "x", tmp_path)
    report = staged.manifest(profile, "x")

    def send(i, n, wire, metric):
        frame = staged.local_response(
            profile, tmp_path, stage["receipts"][i], n, wire, metric
        )
        assert b"PRIVATE_" not in frame and b"Parcel" not in frame
        assert Packet.model_validate_json(frame).client_id == i
        return frame

    aggregates = staged.coordinate(profile, profile.queries(), report, send)
    assert aggregates[0]["abstain"]
    staged.summarize(report)
    assert report["generation_failures"] == failures
    assert report["local_abstentions"] == abstentions
    assert report["completion_attempts"] == len(calls) == 4
    assert report["aggregates"][0]["conflict"] == ("teal" in answers)
    assert report["global_abstentions"] == int(not failures)


def test_memory_block(runner, monkeypatch):
    monkeypatch.setattr(runner.qwen, "available_kib", lambda: 7.03 * 1024**2)
    with pytest.raises(runner.Blocked):
        runner.memory_gate({"windows_samples_kib": []}, 8.5)


def _fake_clock(monkeypatch, runner):
    now = [0.0]
    monkeypatch.setattr(runner.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(
        runner.time,
        "sleep",
        lambda seconds: now.__setitem__(0, now[0] + seconds),
    )
    return now


def _memory_report():
    return {
        "windows_samples_kib": [],
        "generation_memory_wait_duration_s": 0.0,
        "generation_memory_checks": 0,
        "generation_memory_min_available_kib": None,
        "generation_memory_max_available_kib": None,
        "generation_memory_final_available_kib": None,
        "generation_memory_consecutive_safe_samples": 0,
        "generation_memory_timed_out": False,
        "generation_eligible": None,
    }


def test_generation_memory_immediate_eligibility(runner, monkeypatch):
    now = _fake_clock(monkeypatch, runner)
    floor = int(8.5 * runner.GIB_KIB)
    monkeypatch.setattr(runner.qwen, "available_kib", lambda: floor)
    monkeypatch.setattr(runner.qwen, "windows", lambda _: "0")
    report = _memory_report()

    runner.wait_for_generation_memory(report, 8.5, 120, 5, 3, lambda: None)

    assert report["generation_eligible"]
    assert report["generation_memory_checks"] == 4
    assert report["generation_memory_wait_duration_s"] == 10
    assert now[0] == 10


def test_generation_memory_recovers(runner, monkeypatch):
    _fake_clock(monkeypatch, runner)
    floor = int(8.5 * runner.GIB_KIB)
    samples = iter([floor - 1, floor, floor, floor, floor])
    monkeypatch.setattr(runner.qwen, "available_kib", lambda: next(samples))
    monkeypatch.setattr(runner.qwen, "windows", lambda _: "0")
    report = _memory_report()

    runner.wait_for_generation_memory(report, 8.5, 120, 5, 3, lambda: None)

    assert report["generation_eligible"]
    assert report["generation_memory_checks"] == 5
    assert report["generation_memory_min_available_kib"] == floor - 1
    assert report["generation_memory_final_available_kib"] == floor


def test_generation_memory_fluctuation_resets_stability(runner, monkeypatch):
    now = _fake_clock(monkeypatch, runner)
    floor = int(8.5 * runner.GIB_KIB)
    samples = iter([floor, floor, floor - 1, floor, floor, floor, floor])
    monkeypatch.setattr(runner.qwen, "available_kib", lambda: next(samples))
    monkeypatch.setattr(runner.qwen, "windows", lambda _: "0")
    report = _memory_report()

    runner.wait_for_generation_memory(report, 8.5, 120, 5, 3, lambda: None)

    assert report["generation_eligible"]
    assert report["generation_memory_checks"] == 7
    assert report["generation_memory_wait_duration_s"] == 25
    assert now[0] == 25


def test_generation_memory_timeout(runner, monkeypatch):
    now = _fake_clock(monkeypatch, runner)
    monkeypatch.setattr(
        runner.qwen, "available_kib", lambda: int(8.5 * runner.GIB_KIB) - 1
    )
    report = _memory_report()

    with pytest.raises(runner.Blocked, match="generation timeout"):
        runner.wait_for_generation_memory(report, 8.5, 10, 5, 3, lambda: None)

    assert report["generation_memory_timed_out"]
    assert not report["generation_eligible"]
    assert report["generation_memory_checks"] == 3
    assert report["generation_memory_wait_duration_s"] == 10
    assert now[0] == 10


def test_generation_memory_paging_resets_stability(runner, monkeypatch):
    now = _fake_clock(monkeypatch, runner)
    floor = int(8.5 * runner.GIB_KIB)
    monkeypatch.setattr(runner.qwen, "available_kib", lambda: floor)
    paging = iter(["0", "1", "0", "0", "0", "0"])
    monkeypatch.setattr(runner.qwen, "windows", lambda _: next(paging))
    report = _memory_report()

    runner.wait_for_generation_memory(report, 8.5, 120, 5, 3, lambda: None)

    assert report["generation_eligible"]
    assert report["generation_memory_checks"] == 6
    assert report["generation_memory_consecutive_safe_samples"] == 4
    assert now[0] == 20


def test_generation_memory_persistent_paging_times_out(runner, monkeypatch):
    _fake_clock(monkeypatch, runner)
    floor = int(8.5 * runner.GIB_KIB)
    monkeypatch.setattr(runner.qwen, "available_kib", lambda: floor)
    monkeypatch.setattr(runner.qwen, "windows", lambda _: "1")
    report = _memory_report()

    with pytest.raises(runner.Blocked, match="generation timeout"):
        runner.wait_for_generation_memory(report, 8.5, 5, 5, 3, lambda: None)

    assert report["generation_memory_consecutive_safe_samples"] == 0
    assert not report["generation_eligible"]


@pytest.mark.parametrize(
    "field,value",
    [
        ("generation_memory_wait_seconds", -1),
        ("generation_memory_wait_seconds", float("inf")),
        ("generation_memory_poll_seconds", 0),
        ("generation_memory_stable_samples", 0),
    ],
)
def test_invalid_generation_memory_configuration(profile, field, value):
    config = profile.model_dump()
    config[field] = value
    with pytest.raises(ValueError):
        staged.Profile.model_validate(config)


@pytest.mark.parametrize("failure", ["privacy", "model"])
def test_generation_prerequisites_fail_before_wait(
    profile, runner, monkeypatch, tmp_path, failure
):
    monkeypatch.setattr(runner.qwen, "windows", lambda _: "C:\\Users\\fixture")
    monkeypatch.setattr(runner.subprocess, "check_output", lambda *a, **k: "/tmp")
    monkeypatch.setattr(runner.qwen, "monitor", lambda *_: None)
    monkeypatch.setattr(runner.bge, "prepare_files", lambda fetch: {})
    monkeypatch.setattr(runner, "memory_gate", lambda *_: None)

    def reject(*args, **kwargs):
        raise runner.Blocked(
            "Unsafe privacy controls" if failure == "privacy" else "Unexpected model"
        )

    monkeypatch.setattr(runner, "laptop_ready", reject)
    monkeypatch.setattr(
        runner, "retrieval_process", lambda *a: pytest.fail("retrieval must not run")
    )
    monkeypatch.setattr(
        runner.qwen, "load_instance", lambda *a: pytest.fail("Qwen must not load")
    )

    report = runner.run(profile, False, True, tmp_path)

    assert report["status"] == "blocked"
    assert report["generation_memory_checks"] == 0
    assert report["generation_eligible"] is None


def test_backend_rejection(profile):
    profile.settings.generator = "mock"
    with pytest.raises(ValueError):
        staged.Profile.model_validate(profile.model_dump())


def _offline_child(profile, run_id, root):
    from unittest.mock import patch

    with patch.object(staged, "Encoder", return_value=Encoder(Settings())):
        return staged.retrieve(profile, run_id, root)


def test_spawn_handoff(profile, runner, tmp_path, monkeypatch):
    with monkeypatch.context() as context:
        context.setattr(staged, "retrieve", _offline_child)
        stage = runner.retrieval_process(profile, "spawn", tmp_path)
    staged.verify(profile, "spawn", tmp_path, stage, profile.queries())
    assert len(stage["receipts"]) == 5


def test_dry_run_blocks_load(profile, runner, monkeypatch, tmp_path):
    monkeypatch.setattr(runner.qwen, "windows", lambda _: "0")
    monkeypatch.setattr(runner.subprocess, "check_output", lambda *a, **k: "/tmp")
    monkeypatch.setattr(runner.qwen, "available_kib", lambda: 5 * 1024**2)
    monkeypatch.setattr(runner.qwen, "monitor", lambda *_: None)
    monkeypatch.setattr(runner.bge, "prepare_files", lambda fetch: {})
    monkeypatch.setattr(runner, "laptop_ready", lambda home: None)
    monkeypatch.setattr(runner, "retrieval_process", lambda *a: pytest.fail())
    monkeypatch.setattr(runner.qwen, "load_instance", lambda *a: pytest.fail())
    report = runner.run(profile, True, False, tmp_path)
    assert report["status"] == "preflight_only"
    assert not report["generation_floor_met_at_preflight"]
    assert report["completion_attempts"] == 0
    assert report["generation_memory_checks"] == 0
    assert report["generation_memory_wait_duration_s"] == 0
    assert report["generation_eligible"] is None
    assert not report["retrieval_repeated"]


def test_research_services(profile, monkeypatch, tmp_path):
    profile.settings.clients = 2
    profile.settings.device = "cuda"
    profile.settings.batch = 4
    profile.profile = "research"
    profile.workers = 2
    profile.services = [
        staged.Service(
            url=f"http://127.0.0.1:{port}/v1", model="qwen3-8b", revision="fixture"
        )
        for port in (1234, 1235)
    ]
    p = staged.Profile.model_validate(profile.model_dump())
    stage = staged.retrieve(p, "x", tmp_path)

    def service(url, token):
        def respond(req):
            if req.method == "GET":
                return httpx.Response(200, json={"data": [{"id": "qwen3-8b"}]})
            assert f"PRIVATE_{req.url.port - 1234}".encode() in req.content
            return httpx.Response(
                200,
                json={
                    "model": "qwen3-8b",
                    "choices": [
                        {
                            "finish_reason": "stop",
                            "message": {"content": '{"claims":[]}'},
                        }
                    ],
                },
            )

        return httpx.Client(base_url=url, transport=httpx.MockTransport(respond))

    monkeypatch.setattr(endpoint, "loopback_client", service)
    report = staged.manifest(p, "x")
    staged.coordinate(
        p,
        p.queries(),
        report,
        lambda i, n, w, m: staged.local_response(
            p, tmp_path, stage["receipts"][i], n, w, m
        ),
    )
    staged.summarize(report)
    assert report["local_abstentions"] == 2 and report["prompt_tokens"] is None


def test_stop_after_pressure(profile, tmp_path, monkeypatch, runner):
    calls = install_service(monkeypatch, ["violet"])
    stage = staged.retrieve(profile, "run", tmp_path)
    report = staged.manifest(profile, "run")

    def send(i, n, wire, metric):
        if i == 1:
            raise runner.Blocked("Memory")
        return staged.local_response(
            profile, tmp_path, stage["receipts"][i], n, wire, metric
        )

    with pytest.raises(runner.Blocked):
        staged.coordinate(profile, profile.queries(), report, send)
    staged.summarize(report)
    assert len(calls) == report["completion_attempts"] == 1
    assert report["complete_queries"] == 0
