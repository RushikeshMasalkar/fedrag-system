"""Test-only synthetic oracle. No model weights, GPU, network or external calls."""

import csv
import hashlib
import json
import re
import zipfile
from contextlib import contextmanager
from pathlib import Path
from xml.etree import ElementTree

import httpx
import pytest

from fedrag import evaluation_runner as runner
from fedrag import staged
from fedrag.aggregation import aggregate
from fedrag.comparison import export_study
from fedrag.reporting import Recovery, analyze, export, validate
from fedrag.retrieval import Encoder, Store
from fedrag.scenarios import Plan, estimate, generate
from fedrag.schema import Packet, Query, Settings
from fedrag.study import Study, contracts, design


@pytest.fixture
def simulation(tmp_path, monkeypatch):
    # Run the real indexing, search, handoff, generation contract, guard and reducer.
    # Rank the exact entity first after search for the independent policy oracle.
    calls: list[str] = []
    events = []
    config = {"fault": ""}
    base = staged.Profile.read(Path("configs/kaggle.yaml"))
    original = Store.search

    def rank(self, q, **kw):
        rows = original(self, q, **kw)
        target = re.findall(r"[A-Z]\d{4}\b", q)[0]
        return sorted(
            rows, key=lambda row: target not in row["text"].rstrip(".").split()
        )

    def respond(req):
        if req.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "qwen3-8b"}]})
        body = json.loads(req.content)
        user = json.loads(body["messages"][1]["content"])
        assert set(user) == {"evidence", "question"}
        row = user["evidence"][0]
        assert set(row) == {"handle", "text"}
        calls.append(row["handle"])
        target = re.findall(r"[A-Z]\d{4}\b", user["question"])[0]
        text = row["text"].rstrip(".")
        value = None
        if target in text.split() and "dispatch" not in user["question"]:
            if "workshop" in user["question"]:
                value = text.split()[
                    2
                    if text.startswith(("Meet", "Go"))
                    else 1
                    if text.startswith("Location")
                    else 0
                ]
            elif " uses " in text:
                value = text.split()[3]
            else:
                value = text.split()[-1]
        if config["fault"] == "wrong":
            value = "unrelated"
        if config["fault"] == "copy_once" and len(calls) == 1:
            value = row["text"]
        source = calls[0] if config["fault"] == "cross" else row["handle"]
        content: dict = dict(
            claims=[dict(key="answer", value=value, sources=[source])] if value else []
        )
        if config["fault"] == "schema":
            content = {"wrong": "PRIVATE_MARKER"}
        if config["fault"] == "api":
            return httpx.Response(500, text="PRIVATE_MARKER")
        return httpx.Response(
            200,
            json=dict(
                model="qwen3-8b",
                usage=dict(prompt_tokens=10, completion_tokens=3),
                choices=[
                    dict(
                        finish_reason="stop", message=dict(content=json.dumps(content))
                    )
                ],
            ),
        )

    def child(*args):
        events.append("encoder")
        result = runner.prepare(*args)
        events.append("released")
        return result

    @contextmanager
    def service():
        events.append("start")
        try:
            yield
        finally:
            events.append("stop")

    monkeypatch.setattr(runner, "child", child)
    monkeypatch.setattr(runner, "Encoder", lambda c: Encoder(Settings()))
    monkeypatch.setattr(Store, "search", rank)
    monkeypatch.setattr(
        staged.Service,
        "connect",
        lambda self: httpx.Client(
            base_url=self.url, transport=httpx.MockTransport(respond)
        ),
    )

    def run(groups, plan, session, checkpoint, progress=lambda *a: None):
        recovery = Recovery(checkpoint, "test-only", plan, groups)
        recovery.load()
        root = tmp_path / session
        root.mkdir()
        meta = dict(
            run_id="mock",
            plan=plan.model_dump(),
            signature="test-only",
            budget=estimate(plan, groups),
            phase="complete",
            status="offline_mock",
        )
        runner.pipeline(
            base,
            plan,
            groups,
            root,
            meta,
            recovery.records,
            service,
            recovery.save,
            progress,
        )
        return recovery, meta

    return run, calls, events, config


def test_complete_mock_pilot_and_archive(simulation, tmp_path, monkeypatch):
    run, calls, events, config = simulation
    plan = Plan.read("pilot", compare=True, ablate=True)
    groups = generate(plan, tmp_path / "fixtures")
    recovery, meta = run(groups, plan, "session", tmp_path / "ck")
    summary, tables = analyze(plan, groups, recovery.records)
    assert events == ["encoder", "released", "start", "stop"]
    assert len(calls) == len(set(calls)) == 78
    assert (
        summary["completed"] == 16 and summary["generation"]["total_tokens"] == 78 * 13
    )
    assert summary["primary"]["abstentions"] == 6
    assert summary["primary"]["correct"] == 10 and summary["primary"]["em_n"] == 15
    assert summary["changed_consistency"] == 1 and summary["changed_pairs"] == 1
    assert summary["primary"]["policy_ok"] == 1
    assert (
        summary["primary"]["abstention_precision"]
        == summary["primary"]["correct_abstain"]
        == 1
    )
    assert [summary["by_threshold"][str(i)]["correct"] for i in (1, 2, 3)] == [
        11,
        10,
        8,
    ]
    assert len(tables["retrieval"]) == 240 and len(tables["index"]) == 80
    assert (
        len(tables["aggregation"]) == 48
        and sum(r["conflict"] for r in tables["aggregation"]) == 9
    )
    assert {r["support"] for r in tables["aggregation"] if r["scenario"] == "S13"} == {
        0,
        2,
    }
    assert all(not r["completion_attempts"] for r in tables["generation"] if r["empty"])
    assert sum(r["empty"] for r in tables["generation"]) == 2
    assert summary["query_bytes"] == sum(
        len(q.model_dump_json().encode()) * 5 for g in groups for q in g.queries
    )
    archive = export(tmp_path / "test-export", meta, recovery, groups)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        names = z.namelist()
        assert len([n for n in names if n.endswith(".svg")]) >= 12
        for name in names:
            assert Path(name).suffix in (".json", ".csv", ".md", ".svg", ".png")
            body = z.read(name)
            if name.endswith(".svg"):
                ElementTree.fromstring(body)
            if name.endswith(".png"):
                assert body.startswith(b"\x89PNG")
            if name.endswith((".json", ".csv", ".md")):
                assert all(
                    s not in body.decode()
                    for s in [
                        calls[0],
                        "PRIVATE_MARKER",
                        "The status of parcel",
                        "gold-0",
                        "state.json",
                        '"claims":',
                        "local.db",
                    ]
                )
        assert (
            len(
                list(csv.DictReader(z.read("client_metrics.csv").decode().splitlines()))
            )
            == 5
        )
        assert json.loads(z.read("summary.json")) == summary | {
            "status": "offline_mock"
        }
    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import analyze_evaluation

    assert analyze_evaluation.verify(archive) == summary
    restored = Recovery(tmp_path / "other", "test-only", plan, groups)
    restored.load(tmp_path / "test-export/checkpoint.json")
    assert restored.records == recovery.records
    again, _ = run(groups, plan, "second", tmp_path / "ck")
    assert again.records == recovery.records and len(events) == 4


def test_interrupt_resume_and_incompatibility(simulation, tmp_path):
    run, calls, events, _ = simulation
    plan = Plan.read("pilot")
    groups = generate(plan, tmp_path / "fixtures")[:2]

    def stop(*_):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        run(groups, plan, "one", tmp_path / "ck", stop)
    assert len(calls) == 5 and events[-1] == "stop"
    with pytest.raises(ValueError, match="Incompatible"):
        Recovery(tmp_path / "ck", "different", plan, groups)
    recovery, _ = run(groups, plan, "two", tmp_path / "ck")
    assert len(calls) == 10 and len(recovery.records) == 2
    assert not list((tmp_path / "ck").glob("*.pending"))
    qid = groups[0].queries[0].id
    record = recovery.records[qid]
    record["query"]["private"] = "PRIVATE_MARKER"
    with pytest.raises(ValueError):
        validate(qid, record, plan, {qid})


def test_faults_are_not_abstentions_and_can_retry(simulation, tmp_path):
    run, calls, events, config = simulation
    plan = Plan.read("pilot")
    groups = generate(plan, tmp_path / "fixtures")[:1]
    for fault, error in [
        ("cross", "invalid_citation"),
        ("schema", "invalid_structured_output"),
        ("api", "api_failure"),
    ]:
        config["fault"] = fault
        recovery, _ = run(groups, plan, fault, tmp_path / "ck")
        s, t = analyze(plan, groups, recovery.records)
        assert s["failed"] == 1 and s["primary"] is None and error in s["failures"]
        assert not t["aggregation"] and "PRIVATE_MARKER" not in json.dumps(t)
    config["fault"] = "wrong"
    recovery, _ = run(groups, plan, "wrong", tmp_path / "ck")
    s, t = analyze(plan, groups, recovery.records)
    assert s["primary"]["unsupported"] == 1 and s["primary"]["em"] == 0
    assert (
        s["generation"]["citation_valid"] == s["generation"]["citation_relevance"] == 1
    )
    assert s["generation"]["claim_supported"] == 0


def test_duplicate_sender():
    q = Query(id="id", query="question")
    p = Packet(client_id=1, query_id=q.id, claims=[], model_version="endpoint")
    with pytest.raises(ValueError, match="routing"):
        aggregate(q, [p, p], 2)


def test_retrieval_only_multiquery_index_reuse(simulation, tmp_path):
    run, calls, events, _ = simulation
    plan = Plan.read("standard", compare=True, retrieval_only=True)
    groups = generate(plan, tmp_path / "fixtures")[:1]
    recovery, meta = run(groups, plan, "session", tmp_path / "ck")
    summary, tables = analyze(plan, groups, recovery.records)
    assert not calls and events == ["encoder", "released"]
    assert len(tables["index"]) == 5 and len(tables["retrieval"]) == 5 * 5 * 3
    assert summary["generation"] is None and summary["primary"] is None
    assert summary["completed"] == 5
    assert all(r["documents"] == 30 for r in tables["retrieval"])
    assert len({r["query_id"] for r in tables["retrieval"]}) == 5


def test_offline_runner_control_flow(simulation, tmp_path, monkeypatch):
    import argparse
    from contextlib import nullcontext

    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import run_scenario_evaluation as cli

    _, calls, events, _ = simulation
    monkeypatch.setattr(cli.pilot, "compatibility", lambda: {"test": "mock"})

    def weights(args, root, manifest):
        manifest["encoder_files_sha256"] = {"test": "mock"}
        return tmp_path / "mock"

    monkeypatch.setattr(cli.pilot, "weights", weights)
    monkeypatch.setattr(
        cli.kg,
        "resources",
        lambda *args: dict(gpu=dict(uuid="GPU-private", name="mock")),
    )
    monkeypatch.setattr(cli.kg, "monitor", lambda *args: nullcontext())
    monkeypatch.setattr(cli.kg, "backend", lambda *args: (tmp_path, {}))
    monkeypatch.setattr(cli.kg, "serving", lambda *args: nullcontext())
    monkeypatch.setattr(
        cli.subprocess,
        "check_output",
        lambda cmd, **kwargs: "" if "status" in cmd else "a" * 40,
    )
    args = argparse.Namespace(
        profile="pilot",
        action="run",
        cache=tmp_path / "cache",
        output=tmp_path / "output",
        port=0,
        confirm_synthetic=True,
        setup_seconds=1,
        checkpoint=tmp_path / "checkpoint",
        resume=True,
        progress=tmp_path / "progress.json",
        resume_from=None,
    )
    manifest = dict(run_id="test-only", _start=cli.time.perf_counter())
    root = tmp_path / "private"
    root.mkdir()
    cli.execute(args, root, manifest)
    assert manifest["status"] == "completed" and len(calls) == 78
    assert json.loads(args.progress.read_text())["percent"] == 100
    assert "GPU-private" not in json.dumps(manifest)
    assert manifest["system_prompt_sha256"]
    with zipfile.ZipFile(args.output / manifest["archive"]) as z:
        assert json.loads(z.read("summary.json"))["primary"]["correct"] == 10
        assert json.loads(z.read("manifest.json"))["resumed"] == 0
    args.resume_from = args.output / "test-only" / "checkpoint.json"
    resumed = dict(run_id="test-resume", _start=cli.time.perf_counter())
    cli.execute(args, tmp_path / "repeat", resumed)
    assert resumed["resumed"] == 16 and len(calls) == 78
    assert resumed["system_prompt_sha256"] == manifest["system_prompt_sha256"]
    assert resumed["signature"] == manifest["signature"]
    assert len(events) == 2  # Only the original encoder ran. Serving is mocked.
    args.profile = "standard"
    args.allow_large = False
    with pytest.raises(cli.kg.Blocked):
        cli.execute(args, tmp_path / "b", {})


def test_retrieval_archive_without_generation(simulation, tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import analyze_evaluation

    run, calls, _, _ = simulation
    plan = Plan.read("pilot", retrieval_only=True, compare=True)
    groups = generate(plan, tmp_path / "fixtures")
    recovery, meta = run(groups, plan, "session", tmp_path / "ck")
    archive = export(tmp_path / "retrieval", meta, recovery, groups)
    summary = analyze_evaluation.verify(archive)
    assert not calls and summary["completed"] == 16
    assert all(r["pairs"] == 80 for r in summary["retrieval"].values())
    with zipfile.ZipFile(archive) as z:
        assert "figures/retrieval.svg" in z.namelist()
        assert "figures/latency.svg" not in z.namelist()
        assert "generation_metrics.csv" not in z.namelist()
    altered = tmp_path / "altered.zip"
    with zipfile.ZipFile(archive) as z, zipfile.ZipFile(altered, "w") as copy:
        for name in z.namelist():
            data = z.read(name)
            if name == "query_metrics.csv":
                data = data.replace(b"S01", b"S99", 1)
            copy.writestr(name, data)
    with pytest.raises(ValueError, match="Different metric"):
        analyze_evaluation.verify(altered)
    with zipfile.ZipFile(archive, "a") as z:
        z.writestr("private/local.db", "PRIVATE_MARKER")
    with pytest.raises(ValueError, match="Unexpected archive"):
        analyze_evaluation.verify(archive)


def test_interrupted_before_first_record(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import analyze_evaluation

    plan = Plan.read("pilot")
    groups = generate(plan, tmp_path / "fixtures")
    recovery = Recovery(tmp_path / "ck", "test-only", plan, groups)
    meta = dict(
        run_id="mock",
        status="interrupted",
        phase="retrieval",
        signature="test-only",
        plan=plan.model_dump(),
        budget=estimate(plan, groups),
    )
    for private in (
        {"backend": {"logs": "PRIVATE_MARKER"}},
        {"resources": {"gpu": {"uuid": "PRIVATE_MARKER"}}},
    ):
        with pytest.raises(ValueError, match="Unreviewed"):
            export(tmp_path / "rejected", meta | private, recovery, groups)
        assert not (tmp_path / "rejected").exists()
    archive = export(tmp_path / "interrupted", meta, recovery, groups)
    summary = analyze_evaluation.verify(archive)
    assert summary["pending"] == 16 and summary["recorded"] == 0
    assert summary["primary"] is summary["generation"] is None


def test_phase3h_config_cell_and_cli_builder(tmp_path, monkeypatch):
    import sys

    book = json.loads(Path("notebooks/FedRAG_Phase3H_Kaggle.ipynb").read_bytes())
    cell = "".join(book["cells"][1]["source"])
    assert cell.count("CONFIRM_SYNTHETIC_ONLY =") == 1
    assignments = re.findall(r"^PROFILE = .*$", cell, flags=re.MULTILINE)
    assert assignments == ['PROFILE = "diagnostic"']
    for default in (
        'MODE = "experiment"',
        "CLIENTS = 5",
        "CONFIRM_SYNTHETIC_ONLY = False",
        "RUN_HELDOUT = False",
        "ALLOW_LARGE_RUN = False",
        "REQUIRE_GPU = True",
    ):
        assert default in cell
    monkeypatch.setenv("FEDRAG_SESSION", str(tmp_path / "session"))
    monkeypatch.setenv("FEDRAG_WORK", str(tmp_path / "work"))
    with pytest.raises(RuntimeError, match="synthetic-only"):
        exec(compile(cell, "phase3h-unconfirmed-config", "exec"), {})
    assert not (tmp_path / "session").exists()
    cell = cell.replace(
        "CONFIRM_SYNTHETIC_ONLY = False", "CONFIRM_SYNTHETIC_ONLY = True"
    )
    env = {}
    exec(compile(cell, "phase3h-config", "exec"), env)
    env["python"] = Path(sys.executable)
    argv = env["build_evaluation_args"](
        "run", tmp_path / "report.json", tmp_path / "progress.json"
    )
    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import run_scenario_evaluation as cli

    parsed = cli.parse(argv[2:])
    assert parsed.profile == "diagnostic"
    assert parsed.arms == ["H0", "H1", "H2", "H3", "H4", "H5"]
    assert parsed.replay and parsed.confirm_synthetic
    assert env["PROFILE"] == "diagnostic" and env["CLIENTS"] == 5


def test_phase3h_mocked_end_to_end_and_checkpoint_resume(
    simulation, tmp_path, monkeypatch
):
    _, calls, _, config = simulation
    config["fault"] = "copy_once"
    monkeypatch.setattr(staged, "fit", lambda api, s, q, rows, reserve: (rows, 650))
    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import run_scenario_evaluation as cli

    args = cli.parse(
        [
            "run",
            "--profile",
            "diagnostic",
            "--arms",
            "H0",
            "H1",
            "H2",
            "H3",
            "H4",
            "H5",
            "--replay",
            "--confirm-synthetic",
        ]
    )
    plans, groups, budget = design(
        args.profile, tmp_path, args.arms, args.replay, args.compare
    )
    assert [g.scenario for g in groups] == ["S01", "S02", "S06", "S11", "S14"]
    assert sum(len(g.queries) for g in groups) == 5
    assert budget["max_calls"] == budget["study_completion_calls"] == 75
    assert budget["verifier_replay_calls"] == budget["aggregation_replay_calls"] == 0
    assert set(plans) == {"H0", "H1", "H2", "H3", "H4", "H5"}
    assert {arm: plans[arm].k for arm in plans} == {
        "H0": 1,
        "H1": 1,
        "H2": 1,
        "H3": 5,
        "H4": 5,
        "H5": 5,
    }

    base = staged.Profile.read(Path("configs/kaggle.yaml"))
    checkpoint = tmp_path / "diagnostic-checkpoint"
    root = tmp_path / "run-root"
    root.mkdir()
    study = Study(plans, groups, checkpoint, "diagnostic-signature")
    manifest = dict(
        run_id="offline-diagnostic",
        status="partial",
        phase="complete",
        actual_calls=0,
        contracts=contracts(plans),
        budget=budget,
    )

    @contextmanager
    def fake_server():
        yield

    study.run(base, root, manifest, fake_server, lambda *_: None)
    assert manifest["actual_calls"] == len(calls) == 75
    assert all(len(study.records[arm]) == 5 for arm in plans)
    assert study.records["H0"]["S01-42-0-0"]["generation"][0]["egress_reason"] == (
        "complete_source_overlap"
    )
    archive = export_study(tmp_path / "export", manifest, study)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        failures = json.loads(z.read("failures.json"))
        assert any(
            route.get("egress_reason") == "complete_source_overlap"
            for route in failures["routes"]
        )
        arms = json.loads(z.read("summary.json"))["arms"]
        assert set(arms) == {"H0", "H1", "H2", "H3", "H4", "H5"}
        assert all(arm["planned"] == 5 for arm in arms.values())
        assert arms["H2"]["inference_source"] == "H1"
        assert arms["H4"]["inference_source"] == arms["H5"]["inference_source"] == "H3"
        assert all(
            set(arm["policies"]) == {"strict", "majority", "supermajority"}
            for arm in arms.values()
        )
        assert all(
            arms[a]["generation"]["attempts"]
            == arms[b]["generation"]["attempts"]
            for a, b in (("H1", "H2"), ("H3", "H4"), ("H3", "H5"))
        )
        assert b"PRIVATE_MARKER" not in z.read("failures.json")
        for line in z.read("SHA256SUMS").decode().splitlines():
            sha, name = line.split("  ")
            assert hashlib.sha256(z.read(name)).hexdigest() == sha

    recovered = Study(plans, groups, checkpoint, "diagnostic-signature")
    recovered.load()
    before = len(calls)
    retry_root = tmp_path / "retry-root"
    retry_root.mkdir()
    with pytest.raises(RuntimeError, match="budget exhausted"):
        recovered.run(base, retry_root, manifest, fake_server, lambda *_: None)
    assert len(calls) - before == 0
    assert sum(len(items) for items in recovered.records.values()) == 30
    assert recovered.records["H0"]["S01-42-0-0"]["generation"][0]["egress_reason"] == (
        "complete_source_overlap"
    )


def test_phase3h_does_not_change_legacy_dataset_sizes(tmp_path):
    _, groups, budget = design(
        "diagnostic",
        tmp_path / "diagnostic",
        ["H0", "H1", "H2", "H3", "H4", "H5"],
        True,
        False,
    )
    assert len(groups) == 5 and budget["questions"] == 5
    pilot = generate(Plan.read("pilot"), tmp_path / "pilot")
    heldout = generate(Plan.read("standard"), tmp_path / "heldout")
    assert sum(len(g.queries) for g in pilot) == 16
    assert sum(len(g.queries) for g in heldout) == 80


def test_phase3h_complete_checkpoint_resume_uses_no_generation(
    simulation, tmp_path, monkeypatch
):
    _, calls, _, _ = simulation
    monkeypatch.setattr(staged, "fit", lambda api, s, q, rows, reserve: (rows, 650))
    plans, groups, budget = design(
        "diagnostic",
        tmp_path,
        ["H0", "H1", "H2", "H3", "H4", "H5"],
        True,
        False,
    )
    base = staged.Profile.read(Path("configs/kaggle.yaml"))
    checkpoint = tmp_path / "checkpoint"
    root = tmp_path / "first"
    root.mkdir()
    study = Study(plans, groups, checkpoint, "complete-diagnostic")
    manifest = dict(
        run_id="offline-complete",
        status="completed",
        phase="complete",
        actual_calls=0,
        max_completion_calls=budget["max_calls"],
        contracts=contracts(plans),
        budget=budget,
    )

    @contextmanager
    def fake_server():
        yield

    study.run(base, root, manifest, fake_server, lambda *_: None)
    assert manifest["actual_calls"] == len(calls) == 75
    archive = export_study(tmp_path / "completed-export", manifest, study)
    checkpoint_file = tmp_path / "imported-checkpoint.json"
    with zipfile.ZipFile(archive) as z:
        checkpoint_file.write_bytes(z.read("checkpoint.json"))
    recovered = Study(plans, groups, checkpoint, "complete-diagnostic")
    recovered.load(checkpoint_file)
    assert recovered.actual_calls == 75
    retry_root = tmp_path / "resumed"
    retry_root.mkdir()
    recovered.run(base, retry_root, manifest, fake_server, lambda *_: None)
    assert len(calls) == 75
    assert all(len(recovered.records[arm]) == 5 for arm in plans)
