"""Offline only. Tiny encoder, synthetic documents and mock HTTP."""

import csv
import io
import json
from zipfile import ZipFile

import pytest
import test_phase3l as fixtures

from fedrag import hotpot_pilot as hp
from fedrag import phase3l as base
from fedrag import phase3l_stage as stage
from fedrag import phase3m as m
from fedrag import phase3m_report as report
from fedrag.coordination import Envelope
from fedrag.generation import RejectedPacket
from fedrag.phase3l_report import save, verify
from fedrag.schema import Claim, Packet, Query

runner = fixtures.runner
simulation = fixtures.simulation


@pytest.fixture
def profile():
    return m.plan()


@pytest.fixture
def diagnostic(tmp_path, profile, simulation):
    old, log = simulation
    p = profile
    p["reference"] = old["reference"]
    data = stage.data(stage.config("frozen", tmp_path), p)["audit"]
    p.update(
        documents=120,
        order=data["order"],
        sources={k: v[2] for k, v in hp.ORIGINAL.items()},
    )
    return p, log


def test_plan():
    p = m.plan()
    assert p["max_total_calls"] == 66 and p["max_study_calls"] == 60
    assert p["questions"] == 10 and p["documents"] == 200 and p["primary"] == "M0_H4"
    assert p["parent_plan"] == stage.plan()["signature"]
    assert set(p["arms"]) == {"M0", "M0_H4", "M1", "M1_H4"}
    assert m.plan(False)["max_total_calls"] == 56
    assert set(m.plan(False)["arms"]) == {"M0", "M0_H4"}


def launch(tmp_path, runner, p):
    if not (tmp_path / "stage.json").exists():
        result = m.prepare(tmp_path, p)
        result.update(signature=hp.fingerprint([p, "fixture"]))
        save(tmp_path / "stage.json", result)
    runner.run(tmp_path, tmp_path, p, "fixture", {"gpu": {"uuid": "mock"}})
    return verify(tmp_path / m.OUTPUT)


def test_full_diagnostic(tmp_path, runner, diagnostic, monkeypatch):
    p, log = diagnostic
    load_labels = stage.labels

    def guarded(*args):
        assert len(log) == 12  # checks and both first-question treatments finished
        return load_labels(*args)

    monkeypatch.setattr(stage, "labels", guarded)
    meta = launch(tmp_path, runner, p)
    assert meta["status"] == "complete" and meta["recorded_questions"] == 10
    assert len(log) == 66 and meta["check_calls"] == 6 and meta["study_calls"] == 60
    assert meta["retrieval"]["public"]["corpus"] == p["reference"]["corpus"]
    assert [meta["summary"][a]["cost"]["calls"] for a in p["arms"]] == [50, 0, 10, 0]
    assert meta["summary"]["M0"]["all"]["local"]["em"]["denominator"] == 50
    assert meta["summary"]["M1"]["all"]["response"]["coverage"]["denominator"] == 10
    seen = [json.loads(r["messages"][1]["content"])["evidence"] for r in log[6:]]
    assert list(map(len, seen)) == [5, 5, 5, 5, 5, 10] * 10
    handles = [{r["handle"] for rows in seen[i::6] for r in rows} for i in range(6)]
    assert sum(map(len, handles)) == len(set.union(*handles))
    launch(tmp_path, runner, p)
    assert len(log) == 66
    out = tmp_path / m.OUTPUT
    with ZipFile(out) as z:
        files = {n: z.read(n) for n in z.namelist()}
        assert all(
            x not in b"".join(files.values())
            for x in (
                b"SECRET",
                b"station",
                b"sentinel",
                b"blue",
                b"violet",
                str(tmp_path).encode(),
                seen[0][0]["handle"].encode(),
            )
        )

        def table(name):
            return list(csv.DictReader(io.StringIO(files[name + ".csv"].decode())))

        scores = table("scores")
        assert len(scores) == 80 and len(table("routes")) == 120
        assert all(
            not r["agreeing_votes"] and not r["conflict"]
            for r in scores
            if r["policy"] == "local"
        )
        assert all(r["agreeing_votes"] == "5" for r in scores if r["arm"] == "M0")
        assert all(
            r["n"] == "10" for r in table("paired") if r["metric"] != "selective_em"
        )
    with ZipFile(out, "w") as z:
        for k, v in files.items():
            z.writestr(k, v + b"x" if k == "scores.csv" else v)
    with pytest.raises(ValueError, match="hash"):
        verify(out)


def test_recovery(tmp_path, runner, diagnostic, monkeypatch):
    p, log = diagnostic
    score = m.score

    def interrupt(j, *args):
        if j == 2:
            raise KeyboardInterrupt
        return score(j, *args)

    with monkeypatch.context() as patch:
        patch.setattr(m, "score", interrupt)
        with pytest.raises(KeyboardInterrupt):
            launch(tmp_path, runner, p)
    assert verify(tmp_path / m.OUTPUT)["unknown_calls"]
    meta = launch(tmp_path, runner, p)
    assert meta["interrupted"] == [2] and meta["status"] == "partial"
    assert meta["recorded_questions"] == 9 and meta["unknown_calls"]
    assert len(log) == 66 and meta["study_calls"] == 54
    assert (
        meta["summary"]["M0"]["all"]["matched_local"]["completion"]["numerator"] == 45
    )


def test_public_failure_keeps_m0(tmp_path, runner, diagnostic):
    p, log = diagnostic
    handoff = m.prepare(tmp_path, p)
    save(
        tmp_path / "stage.json", dict(handoff, signature=hp.fingerprint([p, "fixture"]))
    )
    (tmp_path / "public/0/ranking.json").write_text("[]")
    meta = launch(tmp_path, runner, p)
    assert meta["public_disabled"] == "public_verification_failed" and len(log) == 56
    assert meta["summary"]["M1"]["all"]["response"]["completion"]["numerator"] == 0
    assert meta["summary"]["M0"]["all"]["strict"]["completion"]["numerator"] == 10


def test_diagnostics_are_bounded(monkeypatch, runner, capsys):
    error = RejectedPacket("SECRET")
    for kind in ("title", "document", "chunk", "unknown", "SECRET"):
        error.diagnostics = dict(
            source_type=kind,
            source_length="2-4",
            claim_length="private/path",
            key="SECRET",
        )
        assert base.guard_categories(error) == dict(
            source_type="unknown" if kind == "SECRET" else kind,
            source_length="2-4",
            claim_length="unknown",
        )

    def crash(*a):
        raise KeyError("SECRET/hidden/path")

    monkeypatch.setattr(runner, "main", crash)
    with pytest.raises(SystemExit):
        runner.cli(True)
    assert json.loads(capsys.readouterr().out) == {"error": "KeyError"}


def test_missing_duplicate_and_vote_normalization():
    q = Query(id="q", query="Where?")
    outcomes = []
    for i in range(5):
        packet = Packet(
            client_id=i,
            query_id="q",
            model_version="endpoint",
            claims=[
                Claim(
                    key="answer",
                    value="The station" if i else "station",
                    sources=[str(i) * 32],
                )
            ],
        )
        wire = (
            Envelope(protocol="clean-claims.v1", packet=packet)
            .model_dump_json()
            .encode()
        )
        outcomes.append(base.Local([], [], packet, wire, {}))
    wires = [(i, o.wire) for i, o in enumerate(outcomes)]
    for invalid in (wires[:-1], wires[:-1] + wires[:1]):
        assert base.coordinate(q, invalid, ["strict"], False)["strict"] is None
    vote = base.coordinate(q, wires, ["strict"], False)["strict"]
    assert vote["conflicts"] and vote["abstain"]
    from fedrag.schema import Question

    label = Question(id=q.id, query=q.query, answers=["station"])
    rows = [
        dict(answered=1, **base.answer_metrics(label, o.raw.claims[0].value))
        for o in outcomes
    ]
    counts = m.agreement(outcomes, rows)
    assert counts["exact_sites"] == 5 and counts["agreeing_exact_votes"] == 4
    assert (
        m.evidence([dict(shown_facts=1, status="ok")] * 2, 2)["single_prompt_all"] == 0
    )
    assert (
        m.evidence([dict(shown_facts=2, status="failed")], 2)["single_prompt_all"] == 1
    )


def test_caps_and_pending_check(runner):
    p = m.plan()
    with pytest.raises(ValueError, match="plan mismatch"):
        runner.execute_questions(
            {"plan": dict(p, max_study_calls=61)},
            {"frozen": [None] * 5},
            [None] * 10,
            None,
            None,
        )
    with pytest.raises(runner.kg.Blocked):
        runner.checks(None, None, {"pending_check": "smoke"}, None)
    with pytest.raises(ValueError, match="call cap"):
        report.report(dict(check_calls=6, study_calls=61, plan=p), [])
    with pytest.raises(ValueError, match="accounting"):
        report.summarize(
            dict(
                plan=p,
                placement={},
                records=[dict(scores=[], routes=[dict(arm="M0_H4", calls=1)])],
            )
        )


def test_guard_missingness_and_pairs(tmp_path, runner, diagnostic, monkeypatch):
    p, log = diagnostic
    real = base.Silo.answer

    def reject(self, q, rows):
        if q.id == "q2" and self.i == 1:
            raw = dict(
                claims=[dict(key="answer", value="SECRET", sources=[rows[0]["handle"]])]
            )
            with monkeypatch.context() as patch:
                patch.setattr(self.store, "sources", lambda: [("title", "SECRET")])
                patch.setattr(self, "generate", lambda *a: raw)
                return real(self, q, rows)
        return real(self, q, rows)

    monkeypatch.setattr(base.Silo, "answer", reject)
    meta = launch(tmp_path, runner, p)
    assert len(log) == 65 and meta["status"] == "partial"
    info = meta["summary"]["M0"]
    assert info["guard_sources"] == {"title": 1}
    assert info["all"]["strict"]["coverage"]["denominator"] == 9
    assert info["all"]["local"]["em"]["denominator"] == 49
    assert info["all"]["matched_local"]["em"]["denominator"] == 45
    assert meta["summary"]["M0_H4"]["failures"] == {
        "inherited_complete_source_overlap": 1
    }
    assert meta["summary"]["M1"]["all"]["matched_local"]["em"]["denominator"] == 9
    with ZipFile(tmp_path / m.OUTPUT) as z:
        assert all(b"SECRET" not in z.read(k) for k in z.namelist())
        pairs = list(csv.DictReader(io.StringIO(z.read("paired.csv").decode())))
        assert pairs[0]["missing"] == "1" and pairs[0]["n"] == "9"
        assert pairs[4]["missing"] == "0" and pairs[4]["n"] == "10"


def test_notebook(tmp_path, runner, diagnostic, monkeypatch):
    import sys
    from pathlib import Path
    from types import SimpleNamespace

    p, log = diagnostic
    cells = json.loads(
        Path("notebooks/FedRAG_Phase3M_Hotpot_Diagnostic_Kaggle.ipynb").read_text()
    )["cells"]
    assert len(cells) == 8 and cells[0]["cell_type"] == "markdown"
    code = {}
    for i, cell in enumerate(cells[1:], 2):
        assert cell["execution_count"] is None and not cell["outputs"]
        code[i] = "".join(cell["source"])
        compile(code[i], f"cell {i}", "exec")
    links = []
    monkeypatch.setitem(
        sys.modules,
        "IPython.display",
        SimpleNamespace(HTML=str, Markdown=str, display=links.append),
    )
    monkeypatch.setattr(m, "plan", lambda public: p)
    env = {}
    exec(code[2], env)
    assert len(env["REF"]) == 40 and env["CAP"] == 66 and env["PUBLIC"]
    actions = fixtures.notebook_host(tmp_path, runner, monkeypatch, env, True)
    exec(code[3], env)
    for i, gate in [(4, "ALLOW_SETUP"), (5, "APPROVE_PLAN"), (7, "RUN_STUDY")]:
        with pytest.raises(RuntimeError, match=gate):
            exec(code[i], env)
        exec(code[i].replace(gate + " = False", gate + " = True"), env)
        if i == 4:
            env["OUT"] = tmp_path / "out"
            env["ZIP"] = env["OUT"] / m.OUTPUT
        if i == 5:
            exec(code[6], env)
    exec(code[8], env)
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
    assert len(log) == 66 and verify(env["ZIP"])["status"] == "complete"
    assert len(links) == 3 and links[0] == links[1] and m.OUTPUT in links[0]
