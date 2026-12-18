"""Offline policy and inference-boundary tests only."""

import hashlib
import json
import zipfile
from contextlib import contextmanager
from pathlib import Path

import httpx
import pytest
from test_scenario_evaluation import simulation as simulation

from fedrag import staged
from fedrag.aggregation import replay
from fedrag.comparison import diagnostic, export_study, paired
from fedrag.generation import generation_schema, system_prompt
from fedrag.grounding import fit, verified, verify_evidence_v2
from fedrag.schema import Packet, Query
from fedrag.study import Study, contracts, design

Q = Query(id="q", query="Where is course A123 held?")


def vote(i, v):
    return Packet(
        client_id=i,
        query_id="q",
        model_version="endpoint",
        claims=[dict(key="answer", value=v, sources=[str(i) * 32])] if v else [],
    )


def test_policies():
    def decide(pattern, policy):
        return replay(Q, [vote(i, v.strip()) for i, v in enumerate(pattern)], 2, policy)

    assert decide("aaabb", "strict")["abstain"]
    assert decide("aaabb", "majority")["answer"] == "a"
    assert decide("aaabb", "supermajority")["abstain"]
    assert decide("aaaab", "supermajority")["conflicts"]
    assert decide("aaaab", "supermajority")["answer"] == "a"
    assert decide("aabb ", "majority")["abstain"]
    assert decide("aa   ", "majority")["answer"] == "a"
    assert decide("a    ", "majority")["abstain"]
    with pytest.raises(ValueError):
        replay(Q, [vote(0, "a")] * 5, 2, "majority")
    with pytest.raises(ValueError):
        replay(Q, [vote(0, "a")], 2, "supermajority")


def test_grounded_contract_and_screen():
    args = dict(synthesis=False, direct_answer=True, qwen=True)
    v1 = system_prompt(generation_schema(True), **args)
    v2 = system_prompt(generation_schema(True), grounded=True, **args)
    assert "direct-answer.v1" in v1 and "direct-answer.v2" in v2
    assert "contradictory" in v2 and "irrelevant" in v2
    pkt = vote(0, "West hall")

    def check(text):
        return verified(Q.query, pkt, [dict(text=text, handle="0" * 32)])

    assert check("Hall West hosts the session A123.")
    assert not check("A123B meets at West Hall.")
    assert not check("A123 has an assigned building.")
    assert not verified(Q.query, pkt, [dict(text="West hall A123", handle="1" * 32)])
    assert verified(Q.query, vote(0, ""), [])


def test_improved_evidence_verifier():
    supported = vote(0, "West hall")
    rows = [dict(text="Hall West hosts course A123.", handle="0" * 32)]
    assert verify_evidence_v2(Q.query, supported, rows)["accepted"]
    assert verify_evidence_v2(
        Q.query, supported, [dict(text="Blue sky over Paris.", handle="0" * 32)]
    )["reason"] == "irrelevant_evidence"
    assert verify_evidence_v2(Q.query, vote(0, "West hall"), [])["reason"] == "empty_evidence"
    assert verify_evidence_v2(Q.query, vote(0, ""), [])["accepted"]


def test_whole_passage_budget():
    count = [1800, 1760, 1900]

    def respond(req):
        assert req.url.path in ("/apply-template", "/tokenize")
        if req.url.path == "/apply-template":
            return httpx.Response(200, json={"prompt": "private"})
        return httpx.Response(200, json={"tokens": [1] * count.pop(0)})

    with httpx.Client(
        base_url="http://127.0.0.1/v1", transport=httpx.MockTransport(respond)
    ) as api:
        rows = [dict(text="whole", handle=str(i) * 32) for i in range(2)]
        assert fit(api, "system", "q", rows, 256) == (rows[:1], 1760)
        with pytest.raises(ValueError, match="whole"):
            fit(api, "system", "q", rows[:1], 256)


def test_pairing_and_failure_denominators():
    rows = [
        dict(query_id=str(i), a=a, b=b)
        for i, (a, b) in enumerate(
            [
                (True, True),
                (True, False),
                (False, True),
                (False, False),
                (False, True),
                (None, None),
            ]
        )
    ]
    d = diagnostic(rows, "a", "b", "test")
    assert d["test_f1"] == 2 / 5 and d["test_false_positive_rate"] == 2 / 3
    assert diagnostic([], "a", "b", "test")["test_precision"] is None
    diff = paired(rows, [dict(query_id="1", b=True), dict(query_id="4", b=True)], "b")
    assert diff["n"] == 2 and diff["delta"] == 0.5 and diff["low95"] is None


def test_heldout_and_pilot(tmp_path):
    _, pilot, b = design(
        "pilot", tmp_path / "p", ["E0", "E1", "E2", "E3", "E4"], True, True
    )
    _, test, h = design("standard", tmp_path / "h", ["E0", "E1"], True, True)
    assert b["max_calls"] == 312 and h["max_calls"] == 780
    assert (
        b["dataset_sha256"]
        == "b0ad8941d58bc454519c3a3fadc573c6ef584d40563107c419759eb72b84fba3"
    )
    assert h["questions"] == 80
    assert not {q.query for g in pilot for q in g.queries} & {
        q.query for g in test for q in g.queries
    }
    with pytest.raises(ValueError):
        design("pilot", tmp_path / "bad", ["E4"], False, False)


def test_matched_pilot(simulation, tmp_path, monkeypatch):
    _, calls, events, _ = simulation
    monkeypatch.setattr(staged, "fit", lambda api, s, q, rows, m: (rows, 650))
    plans, groups, b = design(
        "pilot", tmp_path, ["E0", "E1", "E2", "E3", "E4"], True, True
    )
    study = Study(plans, groups, tmp_path / "ck", "sig")
    base = staged.Profile.read(Path("configs/kaggle.yaml"))
    meta = dict(
        status="offline_mock",
        run_id="mock",
        actual_calls=0,
        contracts=contracts(plans),
        budget=b,
    )

    @contextmanager
    def server():
        events.append("started")
        yield
        events.append("stopped")

    study.run(base, tmp_path, meta, server, lambda *_: None)
    assert events == ["encoder", "released", "started", "stopped"]
    assert len(calls) == meta["actual_calls"] == 312
    assert study.counts() == (80, 80)
    for a, p in plans.items():
        rows = study.records[a]
        assert len(rows) == 16
        assert all(len(r["aggregation"]) == 3 for r in rows.values())
        assert (
            max(m["effective_k"] for r in rows.values() for m in r["generation"]) == p.k
        )
        assert sum(r["aggregation"][0]["em"] is True for r in rows.values()) == 10
    archive = export_study(tmp_path / "mock", meta, study)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for line in z.read("SHA256SUMS").decode().splitlines():
            sha, name = line.split("  ")
            body = z.read(name)
            assert sha == hashlib.sha256(body).hexdigest()
            assert b"PRIVATE_MARKER" not in body and calls[0].encode() not in body
        assert "comparison_metrics.csv" in z.namelist()
        report = json.loads(z.read("summary.json"))["arms"]
        assert report["E1"]["policies"]["majority"]["correct"] == 12
        assert report["E1"]["policies"]["supermajority"]["correct"] == 7
        assert sorted(
            q[:3] for q, r in study.records["E1"].items() if r["aggregation"][2]["em"]
        ) == ["S01", "S02", "S09", "S11", "S12", "S12", "S14"]
    other = Study(plans, groups, tmp_path / "restored", "sig")
    other.load(tmp_path / "mock/checkpoint.json")
    other.run(base, tmp_path, meta, server, lambda *_: None)
    assert other.records == study.records and len(calls) == 312
    with pytest.raises(ValueError):
        Study(plans, groups, tmp_path / "restored", "other")


def test_notebook_offline_plan(tmp_path, monkeypatch):
    import subprocess
    import sys

    book = json.loads(Path("notebooks/FedRAG_Baseline_V2_Kaggle.ipynb").read_bytes())
    cells = book["cells"]
    assert book["nbformat"] == 4 and len({c["id"] for c in cells}) == len(cells) == 23
    for c in cells[1:]:
        assert c["execution_count"] is None and not c["outputs"]
        compile("".join(c["source"]), "notebook", "exec")
    env: dict = {}
    config = (
        "".join(cells[1]["source"])
        .replace("CONFIRM_SYNTHETIC_ONLY = False", "CONFIRM_SYNTHETIC_ONLY = True")
        .replace("/tmp/fedrag-pilot", str(tmp_path))
    )
    exec(config, env)
    assert env["ARMS"] == ["E0", "E1", "E2", "E3"]
    env.update(
        PROJECT=Path.cwd(),
        python=sys.executable,
        commit="test",
        launch=lambda cmd, env, progress: subprocess.call(
            cmd, env=env, stdout=subprocess.DEVNULL
        ),
    )
    source = "".join(cells[5]["source"])
    assert 'print(stage("imports")["dependencies"])' in source
    exec(source.replace('print(stage("imports")["dependencies"])', ""), env)
    assert env["plan"]["max_calls"] == 312


def test_cli_verifier_and_resume(simulation, tmp_path, monkeypatch):
    import sys
    import time
    from contextlib import nullcontext

    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import run_scenario_evaluation as cli

    _, calls, _, config = simulation
    config["fault"] = "wrong"
    previous = staged.Service.connect

    def connect(self):
        def transport(request):
            if request.url.path == "/apply-template":
                assert (
                    "direct-answer.v2"
                    in json.loads(request.content)["messages"][0]["content"]
                )
                return httpx.Response(200, json={"prompt": "PRIVATE_MARKER"})
            if request.url.path == "/tokenize":
                return httpx.Response(200, json={"tokens": [1] * 500})
            with previous(self) as api:
                return api.send(request)

        return httpx.Client(base_url=self.url, transport=httpx.MockTransport(transport))

    monkeypatch.setattr(staged.Service, "connect", connect)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "runner",
            "run",
            "--arms",
            "E1",
            "E4",
            "--confirm-synthetic",
            "--resume",
            "--replay",
            "--cache",
            str(tmp_path / "cache"),
            "--output",
            str(tmp_path / "output"),
            "--progress",
            str(tmp_path / "progress"),
        ],
    )
    args = cli.parse()
    monkeypatch.setattr(cli.pilot, "compatibility", lambda: {"test": "offline"})

    def weights(args, root, manifest):
        manifest["encoder_files_sha256"] = {"test": "mock"}
        return tmp_path

    monkeypatch.setattr(cli.pilot, "weights", weights)
    monkeypatch.setattr(
        cli.kg, "resources", lambda *a: dict(gpu=dict(name="mock", uuid="hidden"))
    )
    monkeypatch.setattr(cli.kg, "monitor", lambda *a: nullcontext())
    monkeypatch.setattr(cli.kg, "backend", lambda *a: (tmp_path, {}))
    monkeypatch.setattr(cli.kg, "serving", lambda *a: nullcontext())
    monkeypatch.setattr(
        cli.subprocess,
        "check_output",
        lambda cmd, **kw: "" if "status" in cmd else "a" * 40,
    )
    for name, expected in [("first", 78), ("resumed", 0)]:
        meta = dict(run_id=name, _start=time.perf_counter())
        cli.execute(args, tmp_path / name, meta)
        assert meta["status"] == "completed" and meta["actual_calls"] == expected
        assert len(calls) == 78
        with zipfile.ZipFile(args.output / meta["archive"]) as z:
            scores = json.loads(z.read("summary.json"))["arms"]
            assert scores["E1"]["generation"]["unsupported"] == 1
            assert scores["E4"]["generation"]["abstention_recall"] == 1
            assert scores["E4"]["generation"]["abstentions"] == 80
            assert scores["E4"]["generation"]["unsupported"] is None
            assert b"PRIVATE_MARKER" not in z.read("checkpoint.json")


def test_paired_cluster_bounds_are_reproducible():
    # Five repeated items in each scenario, with a common one-point change.
    a = [
        dict(query_id=f"S{i:02}-{j}", em=False) for i in range(1, 11) for j in range(5)
    ]
    b = [dict(row, em=True) for row in a]
    d = paired(a, b, "em")
    assert d["n"] == 50 and d["clusters"] == 10
    assert d["low95"] == d["high95"] == 1
    assert paired(a, b[::-1], "em") == d
