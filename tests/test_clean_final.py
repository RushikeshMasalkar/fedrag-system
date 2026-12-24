"""Synthetic silos, genuine guard and composition, fake inference transport."""

import csv
import io
import json
from zipfile import ZipFile

import httpx
import pytest
import test_phase3p as prior

from fedrag import clean_final as f
from fedrag import clean_report as report
from fedrag import clean_study as study
from fedrag import phase3l_report as base
from fedrag import staged
from fedrag.schema import Query, Question

sites = prior.sites


def test_historical_bad_b_and_misquoted_relation(sites):
    store, rows = sites[0]
    q, plan = prior.old.prior.bridge()
    for answer, reason, slot in (
        (
            prior.response(
                prior.choice("1", "written", "Morgan"),
                prior.choice("1", "written", "Morgan", join="Absent"),
            ),
            "join_unanchored",
            "B",
        ),
        (prior.response(prior.choice("1", "penned", "Morgan")), "relation", "A"),
    ):
        log = []
        with prior.transport(log, [answer]) as api:
            stats, arms = prior.p.site(
                q, plan, 0, store, rows, prior.fixtures.Service(store.c, api)
            )
        assert (stats["failure"], stats["slot"]) == (reason, slot)
        assert not arms["O1"].wire and len(log) == 1


runner = prior.runner
simulation = prior.simulation
diagnostic = prior.diagnostic
fixtures = prior.fixtures


@pytest.fixture
def profile():
    return f.plan()


def api(log, answers=(), planner=None, vote="yes", limit=5):
    other = prior.transport(log, planner=planner, vote=vote, limit=limit)
    replies = iter(answers)

    def respond(req):
        data = json.loads(req.content or b"{}")
        system = data.get("messages", [{}])[0].get("content", "")
        if not system.startswith(f.PROMPT):
            return other.send(req)
        user = json.loads(data["messages"][1]["content"])
        assert "SECRET" not in str(data)
        assert set(user) == {"question", "evidence"}
        if req.url.path.endswith("/apply-template"):
            return httpx.Response(
                200, json=dict(prompt="size" + str(len(user["evidence"])))
            )
        log.append(data)
        result = next(replies, {"pick": "0"})
        if result is None:
            return httpx.Response(503)
        return httpx.Response(
            200,
            json=dict(
                model="qwen3-8b",
                choices=[
                    dict(finish_reason="stop", message=dict(content=json.dumps(result)))
                ],
                usage=dict(prompt_tokens=99, completion_tokens=8),
            ),
        )

    return httpx.Client(
        transport=httpx.MockTransport(respond), base_url="http://127.0.0.1/v1"
    )


def pick(plan, rows, slot, subject, value):
    options, _ = f.menu(plan, rows)
    return dict(
        pick=next(
            k
            for k, (_, s, c) in options.items()
            if (s, c["subject"], c["value"]) == (slot, subject, value)
        )
    )


def bridge(sites, word="written", join="Morgan", vote="yes", extra=False):
    q, plan = prior.old.prior.bridge()
    prior.replace(sites, 0, [f"Orchid was {word} by Morgan in spring."])
    prior.replace(sites, 1, [f"{join} was born in Delft in winter."])
    for i in range(2, 5):
        prior.replace(sites, i, ["Amber was sold in Dublin in April."])
    answers = [
        pick(plan, sites[0][1], "A", "Orchid", "Morgan"),
        pick(plan, sites[1][1], "B", join, "Delft"),
    ]
    if extra:
        answers[0]["B"] = "0"
    log = []
    groups = {"frozen": [(s, [rows]) for s, rows in sites]}
    planner = dict(
        operation="bridge",
        kind="text",
        subject="Orchid",
        link_or_peer="written",
        attribute="born",
    )
    with api(log, answers, planner, vote) as client:
        result = f.decide(
            0, q, groups, {False: fixtures.Service(sites[0][0].c, client)}, f.plan()
        )
    assert all(r["handle"] not in str(log) for _, rows in sites for r in rows)
    return result, groups, q, log


@pytest.mark.parametrize("word", ["penned", "written"])
def test_composed(sites, word):
    (routes, arms), groups, q, log = bridge(sites, word)
    local, decisions = arms["O1"]
    assert decisions[1]["answer"] == "Delft" and decisions[2]["reason"] == "link_quorum"
    assert (arms["O0"][1][1] is None) == (word == "penned")
    assert len(log) == 8 and sum(r.get("outcome") == "model_empty" for r in routes) == 3
    assert all(b"spring" not in x.wire and b"Choices" not in x.wire for x in local)
    truth = Question(
        id="SECRET",
        query=q.query,
        answers=["Delft"],
        gold=["0", "1"],
        facts=[("0", 0), ("1", 0)],
    )
    record = f.p.score(0, truth, groups, (routes, arms), f.plan())
    out, *_ = report.summarize([record], 10)
    assert out["O1"]["compose"]["grounded_delivery"]["numerator"] == 1
    assert "Morgan" not in str(record) and "Delft" not in str(record)


def test_rejection_and_uncertainty(sites):
    for kwargs in (
        dict(extra=True),
        dict(word="not written", vote="no"),
        dict(vote="uncertain"),
    ):
        (_, arms), *_ = bridge(sites, **kwargs)
        assert not arms["O1"][0][0].wire and arms["O1"][1][1] is None
    (_, arms), *_ = bridge(sites, join="Robin")
    assert arms["O1"][1][1]["reason"] == "unmatched_join"


def test_only_a(sites):
    q, plan = prior.old.prior.bridge()
    plan = plan.model_copy(update={"kind": "year"})
    store, rows = sites[0]
    with api([], [pick(plan, rows, "A", "Orchid", "Morgan")]) as client:
        stats, arms = f.site(q, plan, 0, store, rows, fixtures.Service(store.c, client))
    assert stats["candidates_B"] == 0 and arms["O1"].wire
    assert not list(f.candidates(plan, "A quiet place by the water."))


@pytest.mark.parametrize(
    "block", ["transport", "shape", "title", "ownership", "budget"]
)
def test_bad_packet(sites, block):
    q, plan = prior.old.prior.bridge()
    if block == "title":
        prior.replace(sites, 0, ["Orchid was written by Morgan."], "Morgan")
    store, rows = sites[0]
    if block == "ownership":
        rows = [dict(rows[0], handle=sites[1][1][0]["handle"])]
    answer = {"transport": None, "shape": {"pick": "B999"}}.get(
        block, pick(plan, rows, "A", "Orchid", "Morgan")
    )
    with api([], [answer], limit=0 if block == "budget" else 5) as client:
        stats, arms = f.site(q, plan, 0, store, rows, fixtures.Service(store.c, client))
    assert stats["failure"] == {"title": "guard", "ownership": "citation"}.get(
        block, block
    )
    assert not any(x.wire for x in arms.values())


@pytest.mark.parametrize("case", ["correct", "unit", "conflict", "missing"])
def test_comparison(sites, case):
    q = Query(id="q", query="Which has higher altitude, Elm or Pine?")
    plan = f.atom.Plan(
        operation="higher",
        kind="quantity",
        left="Elm",
        right="Pine",
        relation_a="altitude",
        relation_b="altitude",
    )
    packets = []
    for i in range(5):
        name = "Pine" if i == 1 else "Elm"
        value = str(10 + i) + ("ft" if case == "unit" and i == 1 else "m")
        relevant = i < 2 or (case == "conflict" and i == 2)
        prior.replace(
            sites,
            i,
            [f"{name} has altitude {value}." if relevant else "No usable reading."],
        )
        store, rows = sites[i]
        answers = (
            [pick(plan, rows, "B" if i == 1 else "A", name, value)] if relevant else []
        )
        with api([], answers) as client:
            stats, arms = f.site(
                q, plan, i, store, rows, fixtures.Service(store.c, client)
            )
        if not relevant:
            assert stats["outcome"] == "no_candidate" and stats["calls"] == 0
        packets.append((i, arms["O1"].wire))
    if case == "missing":
        with pytest.raises(ValueError):
            f.atom.compose(q, plan, packets[:-1])
    else:
        decision = f.atom.compose(q, plan, packets)
        assert (
            decision["reason"]
            == {"correct": "accepted", "unit": "unit_mismatch", "conflict": "conflict"}[
                case
            ]
        )
        if case == "correct":
            assert decision["answer"] == "Pine"


def test_lock_and_gate():
    def row(j):
        return dict(
            _id=str(j),
            question=f"Question {j}",
            context=[(f"Title {j}", [f"Article {j}"])],
        )

    profile = f.plan(True)
    rows = [row(i) for i in range(55)]
    train = [row(i + 100) for i in range(25)]
    for index, field in enumerate(("_id", "question", "context")):
        rows[25 + index][field] = train[index][field]
    chosen = study.select(train, rows, profile)
    assert len(chosen) == 20 and not any(r in rows[:28] for r in chosen)
    with pytest.raises(ValueError):
        study.select(train, rows[:42], profile)
    records = [
        dict(
            checked=True,
            scores=[
                dict(
                    arm="O1",
                    policy="compose",
                    operation="bridge",
                    annotation_type="bridge",
                    complete=True,
                    em=1,
                    answered=1,
                    distinct_sites=2,
                    all_cited=1,
                    both_links_proxy=1,
                )
            ],
        )
        for i in range(10)
    ]
    state = dict(
        plan=profile, records=records, retrieval={"split": {"status": "verified"}}
    )
    assert not report.gate(state)["advance"]
    records[0]["scores"][0].update(operation="equal")
    assert not report.gate(state)["advance"]
    records[0]["scores"][0].update(annotation_type="comparison")
    assert report.gate(state)["advance"]
    assert not report.gate(dict(state, invariant_failure=True))["advance"]
    assert not report.gate(dict(state, plan=f.plan()))["advance"]
    assert not report.gate(
        dict(state, retrieval={"split": {"status": "split_unverified"}})
    )["advance"]


def test_recovery(tmp_path, runner, diagnostic, monkeypatch):
    profile, log = diagnostic
    monkeypatch.setattr(staged.Service, "connect", lambda self: api(log))
    handoff = prior.old.prev.m.prepare(tmp_path, profile)
    base.save(
        tmp_path / "stage.json",
        dict(
            handoff,
            signature=runner.fingerprint([profile, "fixture"]),
            split=study.lock(profile),
        ),
    )

    def run():
        runner.run(tmp_path, tmp_path, profile, "fixture", {"gpu": {"uuid": "mock"}})

    path = tmp_path / f.OUTPUT

    def stop(*args):
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(f.p, "score", stop)
        with pytest.raises(KeyboardInterrupt):
            run()
    assert report.verify(path)["unknown_calls"]
    run()
    run()
    meta = report.verify(path)
    assert meta["phase"] == "finished" and not meta["decision"]["advance"]
    assert meta["status"] == "partial" and meta["recorded_questions"] == 9
    assert len(log) <= 116
    with pytest.raises(ValueError):
        base.restore(tmp_path / "progress.json", "other")
    with ZipFile(path) as z:
        routes = list(csv.DictReader(io.StringIO(z.read("routes.csv").decode())))
        assert sum(int(r["calls"]) for r in routes) == meta["study_calls"]
        assert all(
            s not in b"".join(z.read(k) for k in z.namelist())
            for s in (b"SECRET", b"station", b"sentinel")
        )
    import import_clean

    monkeypatch.setattr(f, "plan", lambda *_: profile)
    receipt = import_clean.checksum(path)
    dest = import_clean.ingest(path, receipt, tmp_path / "notes")
    assert dest.exists()
    with pytest.raises(ValueError):
        import_clean.ingest(path, receipt, tmp_path / "notes")
    with pytest.raises(ValueError):
        import_clean.ingest(path, "wrong", tmp_path / "notes")


def test_confirmation_branch(tmp_path, diagnostic, monkeypatch):
    profile, log = diagnostic
    profile.update(confirm=True, max_total_calls=336, max_study_calls=330)
    rows = fixtures.records("dev") + fixtures.records("dev2")
    monkeypatch.setattr(study, "sample", lambda *_: rows)
    receipt = study.lock(profile)
    assert receipt["status"] == "verified"
    # Feed the gate an already checked synthetic development pass.
    records = [
        dict(
            checked=True,
            routes=[],
            scores=[
                dict(
                    arm="O1",
                    policy="compose",
                    operation="bridge",
                    annotation_type="bridge",
                    complete=True,
                    em=1,
                    answered=1,
                    distinct_sites=2,
                    all_cited=1,
                    both_links_proxy=1,
                )
            ],
        )
        for _ in range(10)
    ]
    records[0]["scores"][0].update(operation="equal", annotation_type="comparison")
    state = dict(plan=profile, records=records, retrieval=dict(split=receipt))
    with api(log) as client:
        study.execute(state, tmp_path, None, None, None, client, lambda: None)
    assert state["confirmation"] == "finished" and len(state["fresh_records"]) == 20
    summary, *_ = report.summarize(state["fresh_records"], 20)
    assert summary["calls"] == len(log) <= 220
    assert summary["O1"]["compose"]["correct_delivery"]["numerator"] == 0


def test_notebook(tmp_path, runner, diagnostic, monkeypatch):
    import sys
    from pathlib import Path
    from types import SimpleNamespace

    study, log = diagnostic
    cells = json.loads(Path("notebooks/FedRAG_Clean_Final_Kaggle.ipynb").read_text())[
        "cells"
    ]
    assert len(cells) == 8 and cells[0]["cell_type"] == "markdown"
    code = {}
    for i, cell in enumerate(cells[1:], 2):
        assert cell["execution_count"] is None and not cell["outputs"]
        code[i] = "".join(cell["source"])
        compile(code[i], f"cell {i}", "exec")
    monkeypatch.setattr(staged.Service, "connect", lambda self: api(log))
    monkeypatch.setattr(f, "plan", lambda *_: study)
    links = []
    monkeypatch.setitem(
        sys.modules,
        "IPython.display",
        SimpleNamespace(HTML=str, Markdown=str, SVG=str, display=links.append),
    )
    env = {}
    exec(code[2], env)
    import base64
    import hashlib
    import re
    import zlib

    patch = zlib.decompress(
        base64.b64decode(re.search(r'b64decode\("([^"]+)"', code[4])[1])
    )
    assert hashlib.sha256(patch).hexdigest() == env["PATCH_SHA"]
    assert b"phase3o_input" not in patch and b"clean_final.py" in patch
    assert study["signature"] in code[4]
    assert len(env["REF"]) == 40 and env["CAP"] == 116
    actions = fixtures.notebook_host(tmp_path, runner, monkeypatch, env, "final")
    exec(code[3], env)
    for i, gate in [(4, "ALLOW_SETUP"), (5, "APPROVE_PLAN"), (7, "RUN_STUDY")]:
        with pytest.raises(RuntimeError, match=gate):
            exec(code[i], env)
        exec(code[i].replace(gate + " = False", gate + " = True"), env)
        if i == 4:
            env["OUT"] = tmp_path / "out"
            env["ZIP"] = env["OUT"] / f.OUTPUT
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
    assert len(log) <= 116 and report.verify(env["ZIP"])["status"] == "partial"
    assert len(links) == 4 and links[0] == links[1] and f.OUTPUT in links[0]


def test_fitted_selector_and_source_bounds(sites):
    q, plan = prior.old.prior.bridge()
    store, rows = sites[0]
    with api([], [dict(pick="A1")], limit=1) as client:
        shared, arms = f.site(
            q, plan, 0, store, list(reversed(rows)), fixtures.Service(store.c, client)
        )
    assert shared["provided"] == 1 and shared["outcome"] == "no_candidate"
    assert not shared["calls"] and all(x.wire for x in arms.values())
    assert not list(f.spans("Height 20km.", "number"))
    assert not list(f.spans("The number 1997.25.", "year"))
    assert not list(f.candidates(plan, "Unrelated words only."))
