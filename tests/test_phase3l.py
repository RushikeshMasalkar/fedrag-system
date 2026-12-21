import json
from contextlib import contextmanager, nullcontext
from pathlib import Path
from zipfile import ZipFile

import httpx
import pytest
from test_phase3k import records

from fedrag import hotpot_pilot as hp
from fedrag import phase3l_stage as stage
from fedrag import staged
from fedrag.benchmark import answer_metrics
from fedrag.coordination import Envelope
from fedrag.local import Service
from fedrag.phase3l import coordinate, infer, question
from fedrag.phase3l_report import export, restore, save, verify
from fedrag.pilot import CheckedEncoder
from fedrag.retrieval import Store, checksum
from fedrag.schema import Claim, Document, Packet, Query, Question


@pytest.fixture
def runner(monkeypatch):
    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import phase3l

    return phase3l


def test_plans_and_identity():
    p = stage.plan()
    assert (
        p["max_total_calls"] == 106
        and stage.plan("pilot", "retrain", True)["max_total_calls"] == 206
    )
    assert stage.plan("larger-dev")["max_total_calls"] == 256
    with pytest.raises(ValueError):
        stage.plan("larger-dev", "recover")
    with pytest.raises(ValueError):
        stage.validate_model("fedprox", p["reference"]["frozen"], p)
    with pytest.raises(ValueError):
        stage.validate_model("frozen", p["reference"]["trained"], p)
    with pytest.raises(ValueError):
        stage.validate_model("fedprox", "other", stage.plan(l3="recover"))
    assert answer_metrics(
        Question(id="0", query="x", answers=["The Red, Fox!"]), "red fox"
    ) == {"em": 1, "f1": 1}
    assert (
        answer_metrics(Question(id="0", query="x", answers=["yes"]), "yes please")["f1"]
        == 0
    )


def server(log, limit=10, invalid=False):
    def reply(req):
        if req.url.path.endswith("/models"):
            return httpx.Response(200, json=dict(data=[dict(id="qwen3-8b")]))
        data = json.loads(req.content)
        if req.url.path.endswith("/tokenize"):
            return httpx.Response(
                200,
                json=dict(tokens=[0] * (1800 if int(data["content"]) > limit else 140)),
            )
        user = json.loads(data["messages"][1]["content"])
        evidence = user["evidence"]
        if req.url.path.endswith("/apply-template"):
            return httpx.Response(200, json=dict(prompt=str(len(evidence))))
        log.append(data)
        assert "SECRET" not in req.content.decode()
        assert set(user) == {"question", "evidence"}
        assert data["temperature"] == 0 and data["max_tokens"] == 256
        assert data["model"] == "qwen3-8b"
        assert data["response_format"]["type"] == "json_schema"
        item = evidence[0]
        value = "blue"
        if "item code" in user["question"]:
            value = item["text"].split()[-1].rstrip(".")
        elif "parcel" in user["question"]:
            value = "violet"
        else:
            assert (
                "direct-answer.v3" in data["messages"][0]["content"]
                or "via ENTITY" in user["question"]
            )
        content = json.dumps(
            dict(
                claims=[
                    dict(
                        key="answer",
                        value=value,
                        sources=["0" * 32 if invalid else item["handle"]],
                    )
                ]
            )
        )
        return httpx.Response(
            200,
            json=dict(
                model="qwen3-8b",
                choices=[dict(finish_reason="stop", message=dict(content=content))],
                usage=dict(prompt_tokens=140, completion_tokens=20),
            ),
        )

    return httpx.Client(
        transport=httpx.MockTransport(reply), base_url="http://127.0.0.1/v1"
    )


def test_evidence_and_replay(tmp_path):
    c = stage.config("frozen", tmp_path).model_copy(
        update=dict(
            generator="endpoint", disclose=True, contract="direct", hotpot_source=None
        )
    )
    stores = []
    rows = []
    for i in range(5):
        s = Store(tmp_path / str(i), c)
        lines = [f"station signal blue number {i} passage {j}" for j in range(10)]
        s.ingest(
            [
                Document(
                    id=str(i),
                    title="station record",
                    text="\n\n".join(lines),
                    metadata={"sentences": lines},
                )
            ]
        )
        stores.append(s)
        rows.append(s.db.execute("select * from chunks order by rowid").fetchall())
    q = Query(id="q0", query="Which station signal?")
    label = Question(
        id="0",
        query=q.query,
        answers=["blue"],
        gold=["0", "1"],
        facts=[("0", 0), ("1", 7)],
    )
    log = []
    with server(log, limit=5) as api:
        service = Service(c, api)
        result = question(0, q, label, stores, rows, {False: service}, stage.plan())
        assert len(log) == 5
        assert all(r["provided"] == 5 for r in result["routes"])
        assert sum(r["calls"] for r in result["routes"]) == 5
        for r in result["scores"]:
            assert r["complete"] and r["placement"] == "distributed"
            assert r["fact_hits"] == 2 and r["shown_facts"] == 1
            assert r["em"] == 1 and r["unsupported"] == 1
        assert result["routes"][5]["preserved"] == 1
        label.answers = ["SECRET"]
        result = question(0, q, label, stores, rows, {False: service}, stage.plan())
        assert not result["scores"][0]["em"] and len(log) == 10
        assert log[0] == log[5]
    with server([], invalid=True) as api:
        result = question(
            0, q, label, stores, rows, {False: Service(c, api)}, stage.plan()
        )
        assert all(not r["complete"] and "abstained" not in r for r in result["scores"])
        assert result["routes"][0]["failure"] == "unknown_citation"
    with server([], limit=0) as api:
        local = infer(
            q, 0, stores[0], rows[0], {False: Service(c, api)}, stage.plan()["arms"]
        )
        assert all(not x.wire and not x.stats["calls"] for x in local.values())
    for s in stores:
        s.db.close()


def test_chain_quorum_failure_and_abstention():
    def wires(values):
        return [
            (
                i,
                Envelope(
                    protocol="clean-claims.v1",
                    packet=Packet(
                        client_id=i,
                        query_id="q",
                        model_version="endpoint",
                        claims=[Claim(key=k, value=v, sources=[f"{i:032x}"])]
                        if k
                        else [],
                    ),
                )
                .model_dump_json()
                .encode(),
            )
            for i, (k, v) in enumerate(values)
        ]

    q = Query(id="q", query="which?")
    policies = stage.plan()["policies"]
    empty = [("", "")] * 5
    assert coordinate(q, wires(empty), policies, True)["strict"]["abstain"]
    assert coordinate(q, wires(empty[:4]), policies, True)["strict"] is None
    claims = [("bridge", "x")] * 2 + [("via x", "blue")] * 2 + empty[:1]
    result = coordinate(q, wires(claims), policies, True)
    assert result["strict"]["answer"] == "blue" and result["supermajority"]["abstain"]
    claims[4] = ("via x", "red")
    assert coordinate(q, wires(claims), policies, True)["strict"]["abstain"]


def test_integrity(tmp_path):
    ck = tmp_path / "progress"
    state = dict(
        signature="bound",
        records=[],
        plan=stage.plan(),
        status="partial",
        placement={"distributed": 7, "co-located": 3},
    )
    save(ck, state)
    assert restore(ck, "bound") == state
    with pytest.raises(ValueError):
        restore(ck, "other")
    ck.write_text(ck.read_text().replace("partial", "complete"))
    with pytest.raises(ValueError):
        restore(ck, "bound")
    out = tmp_path / "a.zip"
    export(out, state)
    assert verify(out)["status"] == "partial"
    with ZipFile(out) as z:
        members = {k: z.read(k) for k in z.namelist()}
    with ZipFile(out, "w") as z:
        for name, blob in members.items():
            z.writestr(name, blob + b"x" if name == "routes.csv" else blob)
    with pytest.raises(ValueError, match="hash"):
        verify(out)
    with ZipFile(out, "a") as z:
        z.writestr("private", "")
    with pytest.raises(ValueError, match="archive"):
        verify(out)


@pytest.fixture
def simulation(tmp_path, monkeypatch, runner):
    raw = tmp_path / "hotpot"
    raw.mkdir()
    pins = {}
    for split in ("train", "dev"):
        path = raw / (split + ".json")
        path.write_text(json.dumps(records(split)))
        pins[split] = (path.name, path.stat().st_size, checksum(path))
    monkeypatch.setattr(stage, "RAW", tmp_path)
    monkeypatch.setattr(hp, "ORIGINAL", pins)
    original = stage.config

    def tiny(key, root):
        c = original(key, root)
        c.encoder = "tiny"
        c.device = "cpu"
        c.last_layers = 0
        return c

    monkeypatch.setattr(stage, "config", tiny)
    plan = stage.plan(l4=True)
    m = hp.prepare_contexts(tiny("frozen", tmp_path), raw)
    plan["reference"].update({k: m[k] for k in ("corpus", "held", "partition")})
    plan["reference"].update(
        {k: m["audit"][k] for k in ("assignment", "fit_partition")}
    )
    plan["reference"]["frozen"] = CheckedEncoder(tiny("frozen", tmp_path)).version()
    log = []

    def profile(port):
        base = original_profile(port)
        base.settings.encoder = "tiny"
        return base

    original_profile = runner.pilot.profile
    monkeypatch.setitem(staged.models, "tiny", ["fixture", "v1", "test", 128, 512])
    plan["reference"]["frozen"] = CheckedEncoder(tiny("frozen", tmp_path)).version()
    monkeypatch.setattr(runner.pilot, "profile", profile)
    monkeypatch.setattr(staged.Service, "connect", lambda self: server(log))
    monkeypatch.setattr(runner.kg, "backend", lambda *a: ("fake", {}))
    monkeypatch.setattr(runner, "model", lambda *a: ("mock", {}))
    monkeypatch.setattr(runner, "prepare_files", lambda *a: {})
    monkeypatch.setattr(runner.kg, "monitor", lambda *a: nullcontext())

    @contextmanager
    def serving(*args):
        args[-1]["layers_offloaded"] = 37
        yield

    monkeypatch.setattr(runner.kg, "serving", serving)
    return plan, log


def test_full_run_and_recovery(tmp_path, runner, simulation, monkeypatch):
    p, log = simulation
    result = stage.stage(tmp_path, p)
    result.update(signature=hp.fingerprint([p, "fixture"]))
    save(tmp_path / "stage.json", result)

    def run():
        runner.run(tmp_path, tmp_path, p, "fixture", {"gpu": {"uuid": "mock"}})

    original = runner.question

    def interrupted(*args):
        if args[0] == 2:
            raise KeyboardInterrupt
        return original(*args)

    with monkeypatch.context() as m:
        m.setattr(runner, "question", interrupted)
        with pytest.raises(KeyboardInterrupt):
            run()
    out = tmp_path / runner.OUTPUT
    assert verify(out)["recorded_questions"] == 2
    run()
    meta = verify(out)
    assert (
        meta["interrupted"] == [2]
        and meta["phase"] == "finished"
        and meta["status"] == "partial"
    )
    assert len(log) == 6 + 9 * 15
    assert meta["summary"]["L1"]["local"]["calls"] == 0
    assert meta["summary"]["L2"]["strict"]["completion"]["numerator"] == 9
    run()
    assert len(log) == 141
    with ZipFile(out) as z:
        for k in z.namelist():
            assert not any(
                x in z.read(k)
                for x in (b"SECRET", b"station", b"sentinel", b"violet", b"blue")
            )


def test_clean_complete(tmp_path, runner, simulation):
    p, log = simulation
    p["arms"].pop("L4")
    result = stage.stage(tmp_path, p)
    result["signature"] = hp.fingerprint([p, "fixture"])
    save(tmp_path / "stage.json", result)
    runner.run(tmp_path, tmp_path, p, "fixture", {"gpu": {"uuid": "mock"}})
    report = verify(tmp_path / runner.OUTPUT)
    assert len(log) == 106 and report["status"] == "complete"
    assert report["study_calls"] == 100 and report["check_calls"] == 6
    assert report["summary"]["L1"]["strict"]["em"]["denominator"] == 10
    assert report["summary"]["L1"]["strict"]["joint_f1"] is None
    assert report["use_hub_kernels"] == "0"
    with ZipFile(tmp_path / runner.OUTPUT) as z:
        import csv
        import io

        paired = list(csv.DictReader(io.StringIO(z.read("paired.csv").decode())))
        assert len(paired) == 8 and all(r["n"] == "10" and r["low95"] for r in paired)


def test_bad_handoff_and_checkpoint(tmp_path, simulation):
    from contextlib import ExitStack

    p, _ = simulation
    result = stage.stage(tmp_path, p)
    c = stage.config("frozen", tmp_path)
    m = stage.data(c, p)
    (c.root / "0/ranking.json").write_text("[]")
    with ExitStack() as stack, pytest.raises(ValueError, match="receipt"):
        stage.reopen(stack, c, m, result["models"]["frozen"], 0)
    with pytest.raises(ValueError, match="round-2"):
        stage.index(stage.config("fedprox", tmp_path), m, dict(p, l3="recover"), None)


def test_kernel_guard():
    launcher = Path("notebooks/FedRAG_Phase3K_Hotpot_Kaggle.ipynb")
    cells = json.loads(launcher.read_text())["cells"]
    assert 'os.environ["USE_HUB_KERNELS"] = "0"' in "".join(cells[1]["source"])
    assert 'USE_HUB_KERNELS="0"' in "".join(cells[2]["source"])
    code = Path("scripts/phase3l.py").read_text()
    assert code.index('os.environ["USE_HUB_KERNELS"] = "0"') < code.index(
        "import phase3k"
    )


def test_verified_l3_snapshot(tmp_path, simulation):
    import torch

    from fedrag.snapshots import identity, save_model

    p, _ = simulation
    p["l3"] = "recover"
    c = stage.config("fedprox", tmp_path)
    m = stage.data(c, p)
    e = CheckedEncoder(c)
    with torch.no_grad():
        e.net.weight[0, 1] += 0.1
    ck = tmp_path / "round-2.pt"
    save_model(e, ck, identity(c, e, 2, "previous", m["audit"]["fit_partition"]))
    with pytest.raises(ValueError, match="original"):
        stage.index(c, m, p, ck)
    p["reference"].update(checkpoint=checksum(ck), trained=e.version())
    result = stage.index(c, m, p, ck)
    assert result["recovered"] == checksum(ck) and len(result["sites"]) == 5
    for i in range(5):
        assert (
            json.loads((c.root / str(i) / "active.json").read_text())["version"]
            == e.version()
        )


def notebook_host(tmp_path, runner, monkeypatch, env, diagnostic=False):
    import io
    import sys
    from contextlib import redirect_stdout
    from types import SimpleNamespace

    monkeypatch.setattr(runner.kg, "resources", lambda root: {"gpu": {"uuid": "mock"}})
    monkeypatch.setattr(
        runner.kg,
        "backend",
        lambda *a: ("fake", dict(kind="mock", commit="mock", binary_sha256="mock")),
    )
    monkeypatch.setattr(
        runner.phase3k, "fetch", lambda *_: dict(dataset="mock", model_hashes={})
    )
    monkeypatch.setattr(runner.phase3k, "check", lambda *_: dict(device="cuda"))
    monkeypatch.setattr(
        runner.subprocess,
        "check_output",
        lambda args, **kw: env["REF"] if "rev-parse" in args else b"",
    )
    actions = []

    class Process:
        def __init__(self, args, **kw):
            assert kw["env"]["USE_HUB_KERNELS"] == "0"
            assert kw["env"]["HF_HUB_OFFLINE"] == ("0" if args[2] == "fetch" else "1")
            actions.append(args[2])
            buf = io.StringIO()
            with monkeypatch.context() as m, redirect_stdout(buf):
                m.setattr(sys, "argv", list(map(str, args[1:])))
                m.setenv("HF_HUB_OFFLINE", kw["env"]["HF_HUB_OFFLINE"])
                m.setenv("TRANSFORMERS_OFFLINE", kw["env"]["TRANSFORMERS_OFFLINE"])
                print(json.dumps(runner.main(diagnostic)))
            self.stdout = buf.getvalue().splitlines()
            self.returncode = 0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

    def setup(args, **kw):
        assert kw["env"]["USE_HUB_KERNELS"] == "0"
        return SimpleNamespace(
            returncode=0, stdout=env["REF"] if "rev-parse" in args else ""
        )

    env.update(
        subprocess=SimpleNamespace(
            run=setup,
            Popen=Process,
            PIPE=-1,
            DEVNULL=-3,
            check_output=lambda *a, **kw: "T4, 1, 16000, 15000",
        ),
        shutil=SimpleNamespace(disk_usage=lambda *_: SimpleNamespace(free=50 * 2**30)),
        tempfile=SimpleNamespace(mkdtemp=lambda **kw: tmp_path),
    )
    return actions


def test_notebook_offline(tmp_path, runner, simulation, monkeypatch):
    """Run all cells. Substitute only hosting, hardware, public resources and model responses."""
    import sys
    from types import SimpleNamespace

    notebook = Path("notebooks/FedRAG_Phase3L_Hotpot_EndToEnd_Kaggle.ipynb")
    cells = json.loads(notebook.read_text())["cells"]
    assert len(cells) == 11
    code = {}
    for i, c in enumerate(cells[1:], 2):
        assert not c["outputs"] and c["execution_count"] is None
        code[i] = "".join(c["source"])
        compile(code[i], f"cell {i}", "exec")
    links = []
    monkeypatch.setitem(
        sys.modules, "IPython.display", SimpleNamespace(HTML=str, display=links.append)
    )
    env: dict = {}
    exec(code[2], env)
    with pytest.raises(RuntimeError, match="ALLOW_SETUP"):
        exec(code[4], env)
    plan, log = simulation
    plan["arms"].pop("L4")
    plan.update(
        max_total_calls=106,
        max_study_calls=100,
        signature="ccd70d420fc0cd4ef6afa544283bffe14f91493232a82d52bb1be79d23d2a529",
    )
    monkeypatch.setattr(stage, "plan", lambda *a: plan)
    actions = notebook_host(tmp_path, runner, monkeypatch, env)
    exec(code[3], env)
    exec(code[4].replace("ALLOW_SETUP = False", "ALLOW_SETUP = True"), env)
    env["OUT"] = tmp_path / "out"
    env["ZIP"] = env["OUT"] / runner.OUTPUT
    with pytest.raises(RuntimeError, match="APPROVE_PLAN"):
        exec(code[5], env)
    exec(code[5].replace("APPROVE_PLAN = False", "APPROVE_PLAN = True"), env)
    for i in (6, 7):
        exec(code[i], env)
    with pytest.raises(RuntimeError, match="RUN_STUDY"):
        exec(code[8], env)
    exec(code[8].replace("RUN_STUDY = False", "RUN_STUDY = True"), env)
    for i in (9, 10, 11):
        exec(code[i], env)
    assert actions == [
        "plan",
        "plan",
        "fetch",
        "backend",
        "data",
        "stage",
        "plan",
        "run",
        "verify",
        "verify",
    ]
    assert len(log) == 106 and len(links) == 3
    assert verify(env["ZIP"])["status"] == "complete"


def test_notebook_default_pin():
    launcher = Path("notebooks/FedRAG_Phase3L_Hotpot_EndToEnd_Kaggle.ipynb")
    assert stage.plan()["signature"] in launcher.read_text()


def test_shown_non_gold_citations_and_ownership(tmp_path):
    from contextlib import ExitStack

    from fedrag.phase3l import Local, score_question

    c = stage.config("frozen", tmp_path)
    q = Query(id="q0", query="Which signal?")
    label = Question(
        id="0", query=q.query, answers=["blue"], gold=["0"], facts=[("0", 1)]
    )
    stores, outcomes = [], []
    with ExitStack() as stack:
        for i in range(5):
            s = Store(tmp_path / str(i), c)
            stack.callback(s.db.close)
            lines = [f"Signal {i} at station {j}" for j in range(3)]
            s.ingest(
                [
                    Document(
                        id=str(i),
                        title="Signal record",
                        text="\n\n".join(lines),
                        metadata={"sentences": lines},
                    )
                ]
            )
            rows = s.db.execute("select * from chunks order by rowid").fetchall()
            stores.append(s)
            outcomes.append(Local(rows, rows, None, None, dict(site=i, depth=5)))

        def score(indices, extra=None):
            for i, o in enumerate(outcomes):
                refs = [o.shown[j]["handle"] for j in indices]
                if i == 0 and extra:
                    refs.append(extra)
                o.raw = Packet(
                    client_id=i,
                    query_id=q.id,
                    model_version="endpoint",
                    claims=[Claim(key="answer", value="blue", sources=refs)],
                )
                o.wire = (
                    Envelope(protocol="clean-claims.v1", packet=o.raw)
                    .model_dump_json()
                    .encode()
                )
            d = coordinate(
                q, [(i, o.wire) for i, o in enumerate(outcomes)], ["strict"], False
            )
            return score_question(0, label, "L0", outcomes, d, stores)

        for indices, hits in [([0, 1, 2], 1), ([0, 2], 0)]:
            routes, scores = score(indices)
            assert scores[0]["cited_facts"] == hits and scores[0]["em"] == 1
            assert not any(r["supported"] for r in routes)
        for bad in ("0" * 32, outcomes[1].shown[1]["handle"]):
            with pytest.raises(ValueError, match="^unresolved citation$"):
                score([0, 2], bad)
