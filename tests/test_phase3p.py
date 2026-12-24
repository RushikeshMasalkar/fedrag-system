"""Offline evidence selection through the real local guards and coordinator."""

import json
from zipfile import ZipFile

import httpx
import pytest
import test_phase3o as old

from fedrag import phase3p as p
from fedrag import staged
from fedrag.phase3l_report import save, verify
from fedrag.schema import Document, Query, Question

sites = old.sites


@pytest.mark.parametrize(
    "change",
    [
        {"subject": ""},
        {"subject": "orchid"},
        {"row": 2},
        {"slot": "B", "subject": "Absent"},
        {"slot": "B", "subject": ""},
    ],
)
def test_historical_subject_collapse(sites, monkeypatch, change):
    shared, arms, log = old.check(
        sites, monkeypatch, "Orchid was penned by Morgan in spring.", change=change
    )
    assert shared["failure"] == "subject"
    assert len(log) == 1 and all(not a.wire for a in arms.values())


a = p.atom
o = p.o
fixtures = old.fixtures
runner = old.runner
simulation = old.simulation
diagnostic = old.diagnostic


@pytest.fixture
def profile():
    return p.plan()


def choice(row="0", predicate="", value="", **kw):
    return dict(row=row, predicate=predicate, value=value, **kw)


def response(A=None, B=None):
    return dict(A=A or choice(), B=B or choice(join=""))


def transport(log, answers=None, planner=None, vote="yes", limit=5):
    base = old.fake_api(log, vote=vote)
    proposals = iter(answers or [])

    def reply(req):
        data = json.loads(req.content or b"{}")
        if req.url.path.endswith("/tokenize") and data.get("content", "").startswith(
            "size"
        ):
            return httpx.Response(
                200,
                json=dict(
                    tokens=[0] * (1800 if int(data["content"][4:]) > limit else 140)
                ),
            )
        system = data.get("messages", [{}])[0].get("content", "")
        if not system.startswith(p.EXTRACT) and not (
            planner and system == o.PROMPT and req.url.path.endswith("/completions")
        ):
            return base.send(req)
        assert "SECRET" not in str(data)
        user = json.loads(data["messages"][1]["content"])
        if req.url.path.endswith("/apply-template"):
            return httpx.Response(
                200, json=dict(prompt="size" + str(len(user["evidence"])))
            )
        log.append(data)
        if system == o.PROMPT:
            assert set(user) == {"question"}
            result = planner
        else:
            assert set(user) == {"question", "evidence"}
            assert [r["handle"] for r in user["evidence"]] == [
                str(i + 1) for i in range(len(user["evidence"]))
            ]
            result = next(proposals, response())
        if result is None:
            return httpx.Response(500)
        return httpx.Response(
            200,
            json=dict(
                model="qwen3-8b",
                choices=[
                    dict(finish_reason="stop", message=dict(content=json.dumps(result)))
                ],
                usage=dict(prompt_tokens=100, completion_tokens=20),
            ),
        )

    return httpx.Client(
        transport=httpx.MockTransport(reply), base_url="http://127.0.0.1/v1"
    )


def replace(sites, i, lines, title="Local record"):
    store, _ = sites[i]
    store.ingest(
        [
            Document(
                id=str(i),
                title=title,
                text="\n\n".join(lines),
                metadata={"sentences": lines},
            )
        ]
    )
    sites[i] = (
        store,
        store.db.execute("select * from chunks order by rowid").fetchall(),
    )


def run_case(sites, q, pick, answers, vote="yes"):
    groups = {"frozen": [(store, [rows]) for store, rows in sites]}
    log = []
    with transport(log, answers, pick, vote) as api:
        study = p.plan()
        outcome = p.decide(
            0, q, groups, {False: fixtures.Service(sites[0][0].c, api)}, study
        )
    return outcome, groups, log


@pytest.mark.parametrize("variant", ["literal", "paraphrase", "mismatch", "invalid"])
def test_bridge(sites, variant):
    q, _ = old.prior.bridge()
    pick = dict(
        operation="bridge",
        kind="text",
        subject="Orchid",
        link_or_peer="written",
        attribute="born",
    )
    relation = "penned" if variant == "paraphrase" else "written"
    join = "Dana" if variant == "mismatch" else "Morgan"
    replace(sites, 0, [f"Orchid was {relation} by Morgan during spring."])
    replace(sites, 1, [f"{join} was born in Delft during winter."])
    for i in range(2, 5):
        replace(sites, i, ["A different book was published last week."])
    proposals = [
        response(choice("1", relation, "Morgan")),
        response(B=choice("1", "born", "Delft", join=join)),
        None if variant == "invalid" else response(),
        response(),
        response(),
    ]
    outcome, groups, log = run_case(sites, q, pick, proposals)
    routes, arms = outcome
    assert len(log) == 6 + (variant == "paraphrase")
    local, decisions = arms["O1"]
    assert sum(r.get("outcome") == "model_empty" for r in routes) == (
        2 if variant == "invalid" else 3
    )
    assert not any(r["handle"] in str(log) for _, rows in sites for r in rows)
    if variant == "invalid":
        assert decisions[1] is None and routes[3]["failure"] == "transport"
    elif variant == "mismatch":
        assert decisions[1]["reason"] == "unmatched_join"
    else:
        assert (
            decisions[1]["answer"] == "Delft"
            and decisions[2]["reason"] == "link_quorum"
        )
        assert local[0].stats["calls"] == (variant == "paraphrase")
        assert bool(arms["O0"][1][1]) == (variant == "literal")
        label = Question(
            id="SECRET",
            query=q.query,
            answers=["Delft"],
            gold=["0", "1"],
            facts=[("0", 0), ("1", 0)],
        )
        record = p.score(0, label, groups, outcome, p.plan())
        from fedrag.phase3p_report import summarize

        s, _, _, _ = summarize(dict(records=[record], placement={"distributed": 10}))
        assert s["O1"]["compose"]["correct_grounded_proxy"]["value"] == 1
        assert s["shared"]["by_shown_annotation"]["shown"]["nonempty"] == 2
        assert s["paired"]["matched"] == (variant == "literal")


def test_comparison(sites):
    q = Query(id="q", query="Which was earlier in publication, Orchid or Rose?")
    pick = dict(
        operation="lower",
        kind="year",
        subject="Orchid",
        link_or_peer="Rose",
        attribute="publication",
    )
    for i, name in enumerate(("Orchid", "Rose")):
        replace(sites, i, [f"{name} publication took place in {1990 + i}."])
    outcome, groups, log = run_case(
        sites,
        q,
        pick,
        [
            dict(A=choice("1", "publication", "1990"), B=choice()),
            dict(A=choice(), B=choice("1", "publication", "1991")),
            dict(A=choice(), B=choice()),
        ],
    )
    assert len(log) == 4
    assert sum(r.get("outcome") == "no_candidate" for r in outcome[0]) == 2
    for local, decisions in outcome[1].values():
        assert decisions[1]["answer"] == "Orchid"


@pytest.mark.parametrize(
    "proposal,why,slot",
    [
        (response(choice("2", "written", "Morgan")), "row_not_allowed", "A"),
        (response(choice("9", "written", "Morgan")), "row_not_allowed", "A"),
        (response(choice("0", "written", "Morgan")), "nonempty_sentinel", "A"),
        (
            response(
                choice("1", "written", "Morgan"),
                choice("1", "written", "Morgan", join="Absent"),
            ),
            "join_unanchored",
            "B",
        ),
        (response(B=choice("1", "written", "Morgan", join="")), "join_missing", "B"),
        (response(choice("1", "written", "Absent")), "value", "A"),
        (response(choice("1", "penned", "Morgan")), "relation", "A"),
        (response(choice("1", "written", "Morgan", subject="Orchid")), "shape", "A"),
    ],
)
def test_malformed(sites, proposal, why, slot):
    store, rows = sites[0]
    log = []
    with transport(log, [proposal]) as api:
        shared, arms = p.site(
            *old.prior.bridge(), 0, store, rows, fixtures.Service(store.c, api)
        )
    assert (shared["failure"], shared["slot"]) == (why, slot)
    assert len(log) == 1 and all(not x.wire for x in arms.values())


@pytest.mark.parametrize(
    "block",
    ["title", "document", "negation", "direction", "type", "prefix", "ownership"],
)
def test_checks(sites, block):
    q, plan = old.prior.bridge()
    text = {
        "direction": "Orchid penned Morgan during spring.",
        "negation": "Orchid was not penned by Morgan.",
    }.get(block, "Orchid was penned by Morgan during spring.")
    replace(
        sites,
        0,
        [text, "More words here."],
        "Morgan" if block == "title" else "Local record",
    )
    if block == "document":
        store = sites[0][0]
        store.ingest(
            [
                Document(
                    id="extra",
                    title="Extra",
                    text="Morgan",
                    metadata={"sentences": ["Morgan"]},
                )
            ]
            + [
                Document(
                    id="0",
                    title="Local record",
                    text=text,
                    metadata={"sentences": [text]},
                )
            ]
        )
        sites[0] = (
            store,
            store.db.execute("select * from chunks where doc='0'").fetchall(),
        )
    store, rows = sites[0]
    if block == "ownership":
        rows = [dict(rows[0], handle=sites[1][1][0]["handle"])]
    f = response(choice("1", "penned", "Morgan"))
    if block == "type":
        plan = plan.model_copy(update={"kind": "year"})
        f = response(B=choice("1", "born", "Delft", join="Morgan"))
        store, rows = sites[1]
    if block == "prefix":
        f = response(B=choice("2", "born", "Delft", join="Morgan"))
    log = []
    with transport(log, [f], vote="no", limit=1) as api:
        shared, arms = p.site(q, plan, 0, store, rows, fixtures.Service(store.c, api))
    assert shared["provided"] == 1 and not arms["O1"].wire
    if block in ("title", "document"):
        assert shared["source_type"] == block and shared["failure"] == "guard"
    elif block in ("direction", "negation"):
        assert arms["O1"].stats["failure"] == "support_rejection" and len(log) == 2
    else:
        assert (
            shared["failure"]
            == dict(type="type", prefix="row_not_allowed", ownership="citation")[block]
        )


@pytest.mark.parametrize("case", ["failed", "empty", "interrupted"])
def test_archive(tmp_path, runner, diagnostic, monkeypatch, case):
    study, log = diagnostic
    monkeypatch.setattr(
        staged.Service,
        "connect",
        lambda self: transport(log, [None] * 50 if case == "failed" else None),
    )
    handoff = old.prev.m.prepare(tmp_path, study)
    save(
        tmp_path / "stage.json",
        dict(handoff, signature=runner.fingerprint([study, "fixture"])),
    )

    def run():
        runner.run(tmp_path, tmp_path, study, "fixture", {"gpu": {"uuid": "mock"}})

    path = tmp_path / p.OUTPUT
    if case == "interrupted":

        def stop(j, *args):
            raise KeyboardInterrupt

        with monkeypatch.context() as patch:
            patch.setattr(p, "score", stop)
            with pytest.raises(KeyboardInterrupt):
                run()
        assert verify(path)["unknown_calls"]
    run()
    run()
    meta = verify(path)
    s = meta["summary"]
    assert (
        len(log) == 66 and meta["status"] == "partial" and meta["phase"] == "finished"
    )
    assert s["O1"]["calls"] == 0 and not s["O0"]["nonempty"]
    if case == "failed":
        assert s["shared"]["outcomes"] == {"technical": 50}
        assert s["O1"]["dispatch"] == {"shared_failure": 50}
        assert s["O1"]["compose"]["em"]["value"] is None
        assert s["paired"]["matched"] == 0 and not s["O1"]["compose"]["abstentions"]
    else:
        n = 9 if case == "interrupted" else 10
        assert s["paired"]["matched"] == n and s["O1"]["compose"]["abstentions"] == n
        assert s["shared"]["empty"] == 5 * n and s["O1"]["dispatch"] == {
            "model_empty": 5 * n
        }
    with pytest.raises(ValueError):
        runner.restore(tmp_path / "progress.json", o.plan()["signature"])
    with ZipFile(path) as z:
        data = {k: z.read(k) for k in z.namelist()}
        body = b"".join(data.values())
        assert all(
            x not in body
            for x in (
                b"SECRET",
                b"station",
                b"sentinel",
                b"link_or_peer",
                str(tmp_path).encode(),
                b"Local inference",
            )
        )
    data["routes.csv"] += b"!"
    with ZipFile(path, "w") as z:
        for k, v in data.items():
            z.writestr(k, v)
    with pytest.raises(ValueError, match="hashes"):
        verify(path)


def test_two_changed_slots_one_call(sites):
    replace(
        sites,
        0,
        [
            "Orchid was penned by Morgan in spring.",
            "Morgan entered the world in Delft in winter.",
        ],
    )
    store, rows = sites[0]
    f = response(
        choice("1", "penned", "Morgan"),
        choice("2", "entered the world", "Delft", join="Morgan"),
    )
    log = []
    with transport(log, [f]) as api:
        shared, arms = p.site(
            *old.prior.bridge(), 0, store, rows, fixtures.Service(store.c, api)
        )
    assert shared["proposed"] == 2 and arms["O1"].wire and not arms["O0"].wire
    assert len(log) == 2 and arms["O1"].stats["calls"] == 1
    assert b"penned" not in arms["O1"].wire
    assert set(json.loads(log[-1]["messages"][1]["content"])["claims"]) == {"A", "B"}


def test_notebook(tmp_path, runner, diagnostic, monkeypatch):
    import sys
    from pathlib import Path
    from types import SimpleNamespace

    study, log = diagnostic
    cells = json.loads(
        Path("notebooks/FedRAG_Phase3P_Hotpot_Selection_Kaggle.ipynb").read_text()
    )["cells"]
    assert len(cells) == 8 and cells[0]["cell_type"] == "markdown"
    code = {}
    for i, cell in enumerate(cells[1:], 2):
        assert cell["execution_count"] is None and not cell["outputs"]
        code[i] = "".join(cell["source"])
        compile(code[i], f"cell {i}", "exec")
    monkeypatch.setattr(staged.Service, "connect", lambda self: transport(log))
    monkeypatch.setattr(p, "plan", lambda: study)
    links = []
    monkeypatch.setitem(
        sys.modules,
        "IPython.display",
        SimpleNamespace(HTML=str, Markdown=str, display=links.append),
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
    assert b"phase3o_input" not in patch and b"phase3p.py" in patch
    assert study["signature"] in code[4]
    assert len(env["REF"]) == 40 and env["CAP"] == 116
    actions = fixtures.notebook_host(tmp_path, runner, monkeypatch, env, "3p")
    exec(code[3], env)
    for i, gate in [(4, "ALLOW_SETUP"), (5, "APPROVE_PLAN"), (7, "RUN_STUDY")]:
        with pytest.raises(RuntimeError, match=gate):
            exec(code[i], env)
        exec(code[i].replace(gate + " = False", gate + " = True"), env)
        if i == 4:
            env["OUT"] = tmp_path / "out"
            env["ZIP"] = env["OUT"] / p.OUTPUT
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
    assert len(log) == 66 and verify(env["ZIP"])["status"] == "partial"
    assert len(links) == 3 and links[0] == links[1] and p.OUTPUT in links[0]
