import json
from zipfile import ZipFile

import httpx
import pytest
import test_phase3l as fixtures
import test_phase3m as prev
import test_phase3n as prior

from fedrag import phase3o as o
from fedrag import staged
from fedrag.phase3l_report import save, verify

runner = fixtures.runner
simulation = fixtures.simulation
diagnostic = prev.diagnostic
sites = prior.sites


@pytest.fixture
def profile():
    return o.plan()


def fake_api(log, proposal=None, vote="yes", limit=140):
    direct = fixtures.server(log)

    def reply(req):
        if req.url.path.endswith("/models"):
            return direct.send(req)
        data = json.loads(req.content)
        if req.url.path.endswith("/tokenize"):
            return httpx.Response(200, json=dict(tokens=[0] * limit))
        system = data["messages"][0]["content"]
        if not system.startswith((o.PROMPT, o.EXTRACT, o.VERIFY)):
            return direct.send(req)
        if req.url.path.endswith("/apply-template"):
            return httpx.Response(200, json=dict(prompt="1"))
        user = json.loads(data["messages"][1]["content"])
        assert "SECRET" not in str(data)
        log.append(data)
        if system == o.PROMPT:
            assert set(user) == {"question"}
            answer = dict(
                operation="bridge",
                kind="text",
                subject="dev",
                link_or_peer="signal",
                attribute="beacon",
            )
        elif system == o.VERIFY:
            assert set(user) == {"question", "claims"}
            answer = {k: vote for k in user["claims"]}
        else:
            assert [x["handle"] for x in user["evidence"]] == list(
                map(str, range(1, len(user["evidence"]) + 1))
            )
            answer = dict(facts=proposal or [])
        return httpx.Response(
            200,
            json=dict(
                model="qwen3-8b",
                choices=[
                    dict(finish_reason="stop", message=dict(content=json.dumps(answer)))
                ],
                usage=dict(prompt_tokens=100, completion_tokens=20),
            ),
        )

    return httpx.Client(
        transport=httpx.MockTransport(reply), base_url="http://127.0.0.1/v1"
    )


def check(
    sites,
    monkeypatch,
    text,
    vote="yes",
    predicate="penned",
    change=None,
    duplicate=False,
    limit=140,
    title="Record",
):
    q, p = prior.bridge()
    store, rows = sites[0]
    lines = [text, "This other line has no useful information."]
    store.ingest(
        [
            prior.Document(
                id="0",
                title=title,
                text="\n\n".join(lines),
                metadata={"sentences": lines},
            )
        ]
    )
    rows = store.db.execute("select * from chunks order by rowid").fetchall()
    f = dict(
        slot="A",
        row=1,
        subject="Orchid",
        predicate=predicate,
        value="Morgan",
        kind="text",
    ) | (change or {})
    log = []
    with fake_api(log, [f] * (2 if duplicate else 1), vote, limit) as api:
        return (*o.site(q, p, 0, store, rows, fixtures.Service(store.c, api)), log)


@pytest.mark.parametrize(
    "text,vote",
    [
        ("Orchid was penned by Morgan during spring.", "yes"),
        ("Orchid was not penned by Morgan.", "no"),
        ("Orchid penned Morgan during spring.", "no"),
        ("Orchid may have been penned by Morgan.", "uncertain"),
        ("Orchid is near Morgan in the library.", "no"),
        ("Orchid was penned by Morgan.", "invalid"),
    ],
)
def test_support(sites, monkeypatch, text, vote):
    shared, variants, log = check(
        sites, monkeypatch, text, vote, "near" if "near" in text else "penned"
    )
    assert len(log) == 2 and shared["status"] == "ok"
    assert variants["O0"].stats["failure"] == "relation"
    candidate = variants["O1"]
    assert bool(candidate.wire) == (vote == "yes")
    if candidate.wire:
        assert b"penned" not in candidate.wire
    else:
        assert (
            candidate.stats["failure"]
            == {
                "invalid": "shape",
                "no": "support_rejection",
                "uncertain": "uncertain",
            }[vote]
        )


@pytest.mark.parametrize(
    "kwargs,reason",
    [
        (dict(change={"row": 4}), "citation"),
        (dict(change={"subject": "Foreign"}), "subject"),
        (dict(change={"kind": "quantity"}), "type"),
        (dict(change={"value": "Missing"}), "value"),
        (dict(duplicate=True), "shape"),
        (dict(limit=1800), "budget"),
        (dict(title="Morgan"), "guard"),
        (dict(predicate="Orchid"), "window"),
        (dict(change={"foreign": "x"}), "shape"),
    ],
)
def test_invalid(sites, monkeypatch, kwargs, reason):
    shared, variants, log = check(
        sites, monkeypatch, "Orchid was penned by Morgan during spring.", **kwargs
    )
    assert shared["failure"] == reason
    assert all(
        not x.wire and x.stats["failure"] == "inherited_" + reason
        for x in variants.values()
    )
    assert len(log) <= 1


def test_literal(sites, monkeypatch):
    _, variants, log = check(
        sites, monkeypatch, "Orchid was written by Morgan at home.", predicate="written"
    )
    assert (
        variants["O0"].wire == variants["O1"].wire
        and variants["O0"].wire
        and len(log) == 1
    )


def test_recover(tmp_path, runner, diagnostic, monkeypatch):
    p, log = diagnostic
    monkeypatch.setattr(staged.Service, "connect", lambda self: fake_api(log))
    handoff = prev.m.prepare(tmp_path, p)
    save(
        tmp_path / "stage.json",
        dict(handoff, signature=runner.fingerprint([p, "fixture"])),
    )

    def run():
        return runner.run(tmp_path, tmp_path, p, "fixture", {"gpu": {"uuid": "mock"}})

    score = o.score

    def stop(j, *args):
        if j == 2:
            raise KeyboardInterrupt
        return score(j, *args)

    with monkeypatch.context() as patch:
        patch.setattr(o, "score", stop)
        with pytest.raises(KeyboardInterrupt):
            run()
    path = tmp_path / o.OUTPUT
    assert verify(path)["unknown_calls"]
    run()
    run()
    meta = verify(path)
    assert meta["interrupted"] == [2] and len(log) == 66
    assert meta["summary"]["paired"]["matched"] == 9
    with ZipFile(path) as z:
        body = b"".join(z.read(k) for k in z.namelist())
        assert all(
            x not in body
            for x in (
                b"station",
                b"SECRET",
                b"sentinel",
                b"link_or_peer",
                str(tmp_path).encode(),
            )
        )
    with pytest.raises(ValueError):
        runner.restore(tmp_path / "progress.json", "different")


def test_notebook(tmp_path, runner, diagnostic, monkeypatch):
    import sys
    from pathlib import Path
    from types import SimpleNamespace

    p, log = diagnostic
    cells = json.loads(
        Path("notebooks/FedRAG_Phase3O_Hotpot_Verification_Kaggle.ipynb").read_text()
    )["cells"]
    assert len(cells) == 8 and cells[0]["cell_type"] == "markdown"
    code = {}
    for i, cell in enumerate(cells[1:], 2):
        assert cell["execution_count"] is None and not cell["outputs"]
        code[i] = "".join(cell["source"])
        compile(code[i], f"cell {i}", "exec")
    monkeypatch.setattr(staged.Service, "connect", lambda self: fake_api(log))
    monkeypatch.setattr(o, "plan", lambda: p)
    links = []
    monkeypatch.setitem(
        sys.modules,
        "IPython.display",
        SimpleNamespace(HTML=str, Markdown=str, display=links.append),
    )
    env = {}
    exec(code[2], env)
    assert len(env["REF"]) == 40 and env["CAP"] == 116
    actions = fixtures.notebook_host(tmp_path, runner, monkeypatch, env, "3o")
    exec(code[3], env)
    for i, gate in [(4, "ALLOW_SETUP"), (5, "APPROVE_PLAN"), (7, "RUN_STUDY")]:
        with pytest.raises(RuntimeError, match=gate):
            exec(code[i], env)
        exec(code[i].replace(gate + " = False", gate + " = True"), env)
        if i == 4:
            env["OUT"] = tmp_path / "out"
            env["ZIP"] = env["OUT"] / o.OUTPUT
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
    assert len(links) == 3 and links[0] == links[1] and o.OUTPUT in links[0]


def test_two_slots_share_verification(sites):
    store, _ = sites[0]
    lines = [
        "Orchid was penned by Morgan at home.",
        "Morgan entered the world in Delft during spring.",
    ]
    store.ingest(
        [
            prior.Document(
                id="0",
                title="Literary history",
                text="\n\n".join(lines),
                metadata={"sentences": lines},
            )
        ]
    )
    rows = store.db.execute("select * from chunks order by rowid").fetchall()
    facts = [
        dict(
            slot="A",
            row=1,
            subject="Orchid",
            predicate="penned",
            value="Morgan",
            kind="text",
        ),
        dict(
            slot="B",
            row=2,
            subject="Morgan",
            predicate="entered the world",
            value="Delft",
            kind="text",
        ),
    ]
    log = []
    with fake_api(log, facts) as api:
        shared, arms = o.site(
            *prior.bridge(), 0, store, rows, fixtures.Service(store.c, api)
        )
    assert shared["calls"] == arms["O1"].stats["calls"] == 1 and len(log) == 2
    assert arms["O0"].stats["calls"] == 0 and not arms["O0"].wire
    assert arms["O1"].wire and b"penned" not in arms["O1"].wire
    assert set(json.loads(log[-1]["messages"][1]["content"])["claims"]) == {"A", "B"}
    assert all(r["handle"] not in str(log) for r in rows)
