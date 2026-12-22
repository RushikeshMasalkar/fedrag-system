"""Synthetic composition, privacy, accounting and recovery checks."""

import csv
import io
import json
from contextlib import ExitStack
from zipfile import ZipFile

import httpx
import pytest
import test_phase3l as fixtures
import test_phase3m as previous

from fedrag import composition as atom
from fedrag import phase3l_stage as stage
from fedrag import phase3m, staged
from fedrag import phase3n as n
from fedrag import phase3n_report as report
from fedrag.phase3l_report import save, verify
from fedrag.privacy import EgressRejection
from fedrag.retrieval import Store
from fedrag.schema import Document, Query

runner = fixtures.runner
simulation = fixtures.simulation
diagnostic = previous.diagnostic


@pytest.fixture
def profile():
    return n.plan()


@pytest.fixture
def sites(tmp_path):
    c = stage.config("frozen", tmp_path).model_copy(
        update=dict(
            generator="endpoint", disclose=True, contract="direct", hotpot_source=None
        )
    )
    sentences = [
        "Orchid was written by Morgan in spring.",
        "Morgan was born in Delft in winter.",
        "Orchid was written by Dana last year.",
        "Morgan was born in Paris in summer.",
        "Dana was born in Reno during autumn.",
    ]
    with ExitStack() as stack:
        result = []
        for i, text in enumerate(sentences):
            store = Store(tmp_path / str(i), c)
            stack.callback(store.db.close)
            lines = [text, "Other words here for a second chunk."]
            store.ingest(
                [
                    Document(
                        id=str(i),
                        title="Local record",
                        text="\n\n".join(lines),
                        metadata={"sentences": lines},
                    )
                ]
            )
            result.append(
                (
                    store,
                    store.db.execute("select * from chunks order by rowid").fetchall(),
                )
            )
        yield result


def bridge():
    return Query(
        id="q", query="Where was the author of Orchid written about and born?"
    ), atom.Plan(
        operation="bridge",
        left="Orchid",
        right="",
        relation_a="written",
        relation_b="born",
        kind="text",
    )


def packets(sites, q, p, claims):
    results = []
    for i, (store, rows) in enumerate(sites):
        facts = [
            atom.Fact(slot=k, join=j, value=v, source=rows[0]["handle"])
            for k, j, v in claims.get(i, [])
        ]
        results.append(
            (i, atom.approve(q, p, i, store, rows, atom.Extraction(facts=facts)))
        )
    return results


def test_join(sites):
    q, p = bridge()
    parts = {0: [("A", "", "Morgan")], 1: [("B", "Morgan", "Delft")]}
    wires = packets(sites, q, p, parts)
    result = atom.compose(q, p, wires)
    assert result["answer"] == "Delft" and list(map(len, result["links"])) == [1, 1]
    assert atom.compose(q, p, wires, 2)["reason"] == "link_quorum"
    for bad in (
        wires[:4],
        wires[:4] + wires[:1],
        [(1, wires[0][1]), (0, wires[1][1]), *wires[2:]],
    ):
        with pytest.raises(ValueError):
            atom.compose(q, p, bad)
    with pytest.raises(ValueError):
        atom.compose(q.model_copy(update={"id": "elsewhere"}), p, wires)
    assert (
        atom.compose(
            q,
            p,
            packets(
                sites,
                q,
                p,
                parts | {2: [("A", "", "Dana")], 4: [("B", "Dana", "Reno")]},
            ),
        )["reason"]
        == "ambiguous_join"
    )
    assert (
        atom.compose(
            q, p, packets(sites, q, p, parts | {3: [("B", "Morgan", "Paris")]})
        )["reason"]
        == "conflict"
    )
    assert (
        atom.compose(
            q, p, packets(sites, q, p, {0: parts[0], 4: [("B", "Dana", "Reno")]})
        )["reason"]
        == "unmatched_join"
    )
    assert atom.compose(q, p, packets(sites, q, p, {}))["reason"] == "missing_a"
    for key in ("left", "relation_a", "relation_b", "right"):
        with pytest.raises(ValueError):
            atom.validate(q, p.model_copy(update={key: "Secret"}))


def test_citation_ownership_and_anchoring(sites):
    q, p = bridge()
    store, rows = sites[0]
    f = atom.Fact(slot="A", value="Morgan", join="", source=rows[0]["handle"])

    def check(facts, shown=rows):
        atom.approve(q, p, 0, store, shown, atom.Extraction(facts=facts))

    with pytest.raises(EgressRejection):
        check([f.model_copy(update={"source": sites[1][1][0]["handle"]})])
    with pytest.raises(EgressRejection):
        check([f.model_copy(update={"source": sites[1][1][0]["handle"]})], sites[1][1])
    for facts in [
        [f, f],
        [f.model_copy(update={"value": "invented"})],
        [f.model_copy(update={"join": "Dana"})],
        [f.model_copy(update={"source": rows[1]["handle"]})],
    ]:
        with pytest.raises(ValueError):
            check(facts)
    with pytest.raises(ValueError):
        atom.approve(
            q,
            p.model_copy(update={"relation_a": "author"}),
            0,
            store,
            rows,
            atom.Extraction(facts=[f]),
        )


@pytest.mark.parametrize("title", ["Morgan", "Delft", "Morgan Delft"])
def test_guard_dynamic_and_combined(title, sites, monkeypatch):
    q, p = bridge()
    monkeypatch.setattr(sites[1][0], "sources", lambda: [("title", title)])
    with pytest.raises(EgressRejection) as error:
        packets(sites, q, p, {1: [("B", "Morgan", "Delft")]})
    assert error.value.diagnostics["source_type"] == "title" and title not in str(
        error.value
    )
    sites[0][0].c.redact = ["Morgan"]
    with pytest.raises(EgressRejection):
        packets(sites, q, p, {0: [("A", "", "Morgan")]})


def test_comparison(sites):
    q = Query(id="q", query="Which has lower mass, Cedar or Larch?")
    p = atom.Plan(
        operation="lower",
        kind="quantity",
        left="Cedar",
        right="Larch",
        relation_a="mass",
        relation_b="mass",
    )

    def compare(x, y, operation="lower", single=False, minimum=1):
        plan = p.model_copy(update={"operation": operation})
        requests = {}
        for i, (store, rows) in enumerate(sites):
            lines = [f"Cedar mass was {x} and Larch mass was {y} according to surveys."]
            store.ingest(
                [
                    Document(
                        id=str(i),
                        title="Results",
                        text=lines[0],
                        metadata={"sentences": lines},
                    )
                ]
            )
            rows[:] = store.db.execute("select * from chunks").fetchall()
            if i < 4 and not single:
                requests[i] = [("A", "", x)] if i % 2 == 0 else [("B", "", y)]
        if single:
            requests[0] = [("A", "", x), ("B", "", y)]
        return atom.compose(q, plan, packets(sites, q, plan, requests), minimum)

    assert compare("10 kg", "3 kg", minimum=2)["answer"] == "Larch"
    assert compare("10 kg", "3 kg", "higher")["answer"] == "Cedar"
    assert compare("10 kg", "10 kg", "equal")["answer"] == "yes"
    assert compare("10 kg", "3 kg", "equal")["answer"] == "no"
    assert compare("10 kg", "3 lb")["reason"] == "unit_mismatch"
    assert compare("10 kg", "10 kg")["reason"] == "tie"
    assert compare("10 kg", "3 kg", single=True)["reason"] == "one_site"
    for field, value in [
        ("right", "Cedar"),
        ("right", "Maple"),
        ("relation_b", "Cedar"),
        ("kind", "text"),
    ]:
        with pytest.raises(ValueError):
            atom.validate(q, p.model_copy(update={field: value}))


def fake_api(log, mode="valid"):
    direct = fixtures.server(log)

    def handle(request):
        if request.url.path.endswith(("/models", "/tokenize")):
            return direct.send(request)
        data = json.loads(request.content)
        system = data["messages"][0]["content"]
        if not system.startswith(("Question decomposition", "Extract local atomic")):
            return direct.send(request)
        user = json.loads(data["messages"][1]["content"])
        assert "SECRET" not in str(data)
        planning = system == n.PLANNER
        if planning:
            assert list(user) == ["question"] and "evidence" not in user
        if request.url.path.endswith("/apply-template"):
            return httpx.Response(200, json=dict(prompt="1"))
        assert data["temperature"] == 0 and data["max_tokens"] == 256
        assert data["response_format"]["json_schema"]["name"] == (
            "Plan" if planning else "Extraction"
        )
        log.append(data)
        if planning:
            answer = dict(
                operation="bridge",
                kind="text",
                left="dev",
                right="",
                relation_a="signal",
                relation_b="beacon",
            )
            if mode == "unsupported":
                answer.update(
                    operation="unsupported", left="", relation_a="", relation_b=""
                )
            if mode == "bad":
                answer.update(left="invented")
        else:
            assert "sentinel" not in system and set(user) == {"question", "evidence"}
            facts = []
            for row in user["evidence"]:
                if "dev signal beacon station" in row["text"]:
                    facts = [
                        dict(slot="A", join="", value="station", source=row["handle"]),
                        dict(
                            slot="B",
                            join="station",
                            value="sentinel",
                            source=row["handle"],
                        ),
                    ]
                    break
            answer = dict(facts=facts)
        return httpx.Response(
            200,
            json=dict(
                model="qwen3-8b",
                choices=[
                    dict(finish_reason="stop", message=dict(content=json.dumps(answer)))
                ],
                usage=dict(prompt_tokens=104, completion_tokens=40),
            ),
        )

    return httpx.Client(
        transport=httpx.MockTransport(handle), base_url="http://127.0.0.1/v1"
    )


def launch(tmp_path, runner, p):
    if not (tmp_path / "stage.json").exists():
        handoff = phase3m.prepare(tmp_path, p)
        assert "public" not in handoff
        save(
            tmp_path / "stage.json",
            dict(handoff, signature=runner.fingerprint([p, "fixture"])),
        )
    runner.run(tmp_path, tmp_path, p, "fixture", {"gpu": {"uuid": "mock"}})
    return verify(tmp_path / n.OUTPUT)


@pytest.mark.parametrize(
    "mode,expected", [("valid", 116), ("unsupported", 66), ("bad", 66)]
)
def test_study(mode, expected, tmp_path, runner, diagnostic, monkeypatch):
    p, log = diagnostic
    monkeypatch.setattr(staged.Service, "connect", lambda self: fake_api(log, mode))
    original = stage.labels

    def labels(*args):
        assert len(log) == (17 if mode == "valid" else 12)
        return original(*args)

    monkeypatch.setattr(stage, "labels", labels)
    meta = launch(tmp_path, runner, p)
    assert (
        len(log) == expected
        and meta["study_calls"] == expected - 6
        and meta["check_calls"] == 6
    )
    assert meta["status"] == ("partial" if mode == "bad" else "complete")
    summary = meta["summary"]
    assert summary["N0_H4"]["cost"]["calls"] == 0
    assert (
        summary["N0"]["cost"]["calls"] == 50
        and summary["planner"]["cost"]["calls"] == 10
    )
    assert summary["paired"]["missing"] == (10 if mode == "bad" else 0)
    if mode == "valid":
        assert summary["N1"]["compose"]["accepted_two_sites"] > 0
        assert summary["N1"]["compose"]["incorrect_accepted"] > 0
        for j in range(10):
            batch = log[6 + j * 11 : 17 + j * 11]
            for i in range(5):
                a, b = [
                    json.loads(x["messages"][1]["content"])
                    for x in (batch[i], batch[6 + i])
                ]
                assert a == b
    elif mode == "unsupported":
        assert summary["N1"]["compose"]["abstentions"] == 10
    else:
        assert summary["N1"]["compose"]["em_bounds"] == [0, 1]
    launch(tmp_path, runner, p)
    assert len(log) == expected
    with ZipFile(tmp_path / n.OUTPUT) as z:
        body = (
            b"".join(z.read(k) for k in z.namelist())
            + (tmp_path / "progress.json").read_bytes()
        )
        handle = json.loads(log[6]["messages"][1]["content"])["evidence"][0]["handle"]
        assert not any(
            x in body
            for x in (
                b"station",
                b"sentinel",
                b"SECRET",
                b"violet",
                b"blue",
                b"invented",
                b"beacon",
                b"relation_a",
                handle.encode(),
                str(tmp_path).encode(),
            )
        )
        assert (
            len(list(csv.DictReader(io.StringIO(z.read("paired.csv").decode())))) == 10
        )


def test_resume(tmp_path, runner, diagnostic, monkeypatch):
    p, log = diagnostic
    monkeypatch.setattr(staged.Service, "connect", lambda self: fake_api(log))
    score = n.score

    def interrupt(j, *a):
        if j == 2:
            raise KeyboardInterrupt
        return score(j, *a)

    with monkeypatch.context() as patch:
        patch.setattr(n, "score", interrupt)
        with pytest.raises(KeyboardInterrupt):
            launch(tmp_path, runner, p)
    partial = verify(tmp_path / n.OUTPUT)
    assert (
        partial["recorded_questions"] == 2
        and partial["unknown_calls"]
        and partial["summary"]["paired"]["missing"] == 8
    )
    meta = launch(tmp_path, runner, p)
    assert (
        meta["status"] == "partial"
        and meta["recorded_questions"] == 9
        and meta["study_calls"] == 99
    )
    assert meta["interrupted"] == [2] and len(log) == 116
    assert meta["summary"]["paired"]["missing"] == 1


def test_pairs_and_bounds():
    rows = []
    for i, (x, y) in enumerate([(0, 1), (1, 0), (None, 1), (0, None)]):
        for a, k, v in [("N0_H4", "strict", x), ("N1", "compose", y)]:
            r = dict(arm=a, question=i, policy=k, complete=v is not None)
            if v is not None:
                r.update(answered=1, em=v, f1=v)
            rows.append(r)
    m = report.paired_metrics(report.compare(rows, 4))
    assert (
        m["corrected"]
        == m["regressed"]
        == m["newly_scorable"]
        == m["newly_missing"]
        == 1
    )
    assert m["delta_em_bounds"] == [0, 0.5] and m["matched"] == 2


def test_plan():
    p = n.plan()
    assert (
        p["max_total_calls"] == 116 and p["max_study_calls"] == 110 and not p["public"]
    )
    assert p["reference"] == phase3m.plan()["reference"]
    assert set(p["arms"]) == {"N0", "N0_H4", "N1"}


def test_guard_failure_is_missing(tmp_path, runner, diagnostic, monkeypatch):
    p, log = diagnostic
    monkeypatch.setattr(staged.Service, "connect", lambda self: fake_api(log))
    original = atom.approve

    def block(q, plan, site, store, shown, extraction):
        if site == 0:
            with monkeypatch.context() as patch:
                patch.setattr(store, "sources", lambda: [("title", "station")])
                return original(q, plan, site, store, shown, extraction)
        return original(q, plan, site, store, shown, extraction)

    monkeypatch.setattr(atom, "approve", block)
    meta = launch(tmp_path, runner, p)
    out = meta["summary"]["N1"]
    assert out["guard_blocks"] == out["title_blocks"] > 0
    assert (
        out["compose"]["missing"]
        == out["title_blocks"]
        == meta["summary"]["paired"]["missing"]
    )
    assert (
        out["compose"]["abstentions"] + out["compose"]["coverage"]["numerator"]
        == 10 - out["title_blocks"]
    )
    assert meta["status"] == "partial" and len(log) == 116
    with ZipFile(tmp_path / n.OUTPUT) as z:
        assert all(b"station" not in z.read(k) for k in z.namelist())


def test_accounting_limits(profile, runner):
    with pytest.raises(ValueError, match="plan mismatch"):
        runner.execute_questions(
            dict(plan=dict(profile, max_study_calls=111)),
            {"frozen": [None] * 5},
            [None] * 10,
            None,
            None,
        )
    with pytest.raises(ValueError, match="call cap"):
        report.report(dict(study_calls=111, check_calls=6), [])
    with pytest.raises(ValueError, match="call cap"):
        report.summarize(
            dict(
                plan=profile,
                records=[
                    dict(
                        scores=[],
                        routes=[dict(question=0, arm="N0_H4", site=1, calls=1)],
                    )
                ],
                placement={},
            )
        )


def test_approved_proxy_scoring(sites):
    from fedrag.schema import Question

    q, p = bridge()
    parts = {0: [("A", "", "Morgan")], 1: [("B", "Morgan", "Delft")]}
    wires = packets(sites, q, p, parts)
    groups = {"frozen": [(s, [rows]) for s, rows in sites]}
    local = [
        n.base.Local(
            rows, rows, None, wire, dict(site=i, arm="N1", depth=5, status="ok")
        )
        for (i, wire), (_, rows) in zip(wires, sites, strict=True)
    ]
    with fixtures.server([]) as api:
        service = fixtures.Service(sites[0][0].c, api)
        control = [
            n.base.infer(
                q,
                i,
                s,
                rows,
                {False: service},
                {"N0": dict(contract="direct-answer.v3", depth=5, verifier="none")},
            )
            for i, (s, rows) in enumerate(sites)
        ]
    result = (
        (control, {"N0": {"strict": None}}, {}),
        dict(operation="bridge"),
        local,
        {1: atom.compose(q, p, wires)},
    )
    label = Question(
        id="q",
        query=q.query,
        gold=["0", "1"],
        facts=[("0", 0), ("1", 0)],
        answers=["Delft"],
    )
    row = n.score(0, label, groups, result, dict(public=False))["scores"][-1]
    assert row["em"] == row["both_links_proxy"] == row["all_cited"] == 1
    assert row["distinct_sites"] == row["union_facts"] == row["cited_facts"] == 2
    assert not row["single_prompt_all"] and not row["wrong_composition"]
    assert row["placement"] == "distributed"
    with pytest.raises(ValueError):
        atom.shape(p, [atom.Fact(slot="B", join="she", value="Delft", source="1" * 32)])


def test_notebook(tmp_path, runner, diagnostic, monkeypatch):
    import sys
    from pathlib import Path
    from types import SimpleNamespace

    p, log = diagnostic
    cells = json.loads(
        Path("notebooks/FedRAG_Phase3N_Hotpot_Composition_Kaggle.ipynb").read_text()
    )["cells"]
    assert len(cells) == 8 and cells[0]["cell_type"] == "markdown"
    code = {}
    for i, cell in enumerate(cells[1:], 2):
        assert cell["execution_count"] is None and not cell["outputs"]
        code[i] = "".join(cell["source"])
        compile(code[i], f"cell {i}", "exec")
    monkeypatch.setattr(staged.Service, "connect", lambda self: fake_api(log))
    monkeypatch.setattr(n, "plan", lambda: p)
    links = []
    monkeypatch.setitem(
        sys.modules,
        "IPython.display",
        SimpleNamespace(HTML=str, Markdown=str, display=links.append),
    )
    env = {}
    exec(code[2], env)
    assert len(env["REF"]) == 40 and env["CAP"] == 116
    actions = fixtures.notebook_host(tmp_path, runner, monkeypatch, env, "3n")
    exec(code[3], env)
    for i, gate in [(4, "ALLOW_SETUP"), (5, "APPROVE_PLAN"), (7, "RUN_STUDY")]:
        with pytest.raises(RuntimeError, match=gate):
            exec(code[i], env)
        exec(code[i].replace(gate + " = False", gate + " = True"), env)
        if i == 4:
            env["OUT"] = tmp_path / "out"
            env["ZIP"] = env["OUT"] / n.OUTPUT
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
    assert len(log) == 116 and verify(env["ZIP"])["status"] == "complete"
    assert len(links) == 3 and links[0] == links[1] and n.OUTPUT in links[0]
