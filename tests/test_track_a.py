import json
import time
from contextlib import ExitStack
from pathlib import Path
from zipfile import ZipFile

import httpx
import pytest

from fedrag.privacy import EgressGuard, EgressRejection
from fedrag.retrieval import Encoder, Store, checksum
from fedrag.schema import Document, Query, Question, Settings
from fedrag.track_a import (
    CFG,
    SEEDS,
    data,
    local,
    metrics,
    receipt,
    seal,
    study,
)
from fedrag.track_a import candidate_b as b


def test_frozen_public_title_false_block(tmp_path):
    c = Settings(disclose=True)
    s = Store(tmp_path, c)
    try:
        s.ingest(
            [
                Document(
                    id="local",
                    title="Ada Lovelace",
                    text="Ada Lovelace wrote the notes for the analytical engine.",
                )
            ]
        )
        handle = s.db.execute("select handle from chunks").fetchone()[0]
        with pytest.raises(EgressRejection) as e:
            EgressGuard(c).approve(
                dict(
                    claims=[dict(key="answer", value="Ada Lovelace", sources=[handle])]
                ),
                {handle},
                s.sources(),
                0,
                "q",
            )
        assert e.value.diagnostics["source_type"] == "title"
    finally:
        s.db.close()


@pytest.fixture
def runner(monkeypatch):
    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import track_a

    return track_a


def nq(i):
    toks = ["Factual", "example", str(i), "Ada", "Lovelace"] + ["context"] * 82
    text = " ".join(toks)
    starts = [len(" ".join(toks[:k])) + int(k > 0) for k in range(len(toks))]
    ends = [a + len(t) for a, t in zip(starts, toks, strict=True)]

    def answer(b):
        return [
            dict(
                text=" ".join(toks[3:b]),
                start_byte=starts[3],
                end_byte=ends[b - 1],
                start_token=3,
                end_token=b,
            )
        ]

    return dict(
        id=str(i),
        question={"text": f"Who wrote example {i}?"},
        document=dict(
            title=f"Page {i}",
            url="https://en.wikipedia.org/wiki/Test",
            html=text,
            tokens=dict(
                token=toks,
                is_html=[False] * len(toks),
                start_byte=starts,
                end_byte=ends,
            ),
        ),
        annotations=dict(
            id=["a", "b", "c"],
            yes_no_answer=[-1] * 3,
            short_answers=[answer(5), answer(5), answer(4)],
        ),
    )


def test_split():
    rows = [nq(i) for i in range(25)]
    rows[1]["document"]["title"] = "Page 0"
    rows[3]["question"]["text"] = "WHO wrote example 2"
    split = data.prepare(rows, "development", size=(5, 10, 1))
    other = data.prepare(reversed(rows), "development", size=(5, 10, 1))
    assert split.manifest == other.manifest and len(split.docs) == 10
    assert len({q.query.lower().rstrip("?") for q in split.labels}) == 5
    assert split.labels[0].answers == ["Ada", "Ada Lovelace"]
    with pytest.raises(ValueError, match="shortfall"):
        data.prepare(rows, "evaluation", split, size=(4, 24, 2))
    assert data.near(set(range(10)), set(range(9)), 0.85)


@pytest.mark.parametrize(
    "issue",
    ["yes", "span", "offset", "empty", "bad_byte", "missing", "agreement", "markup"],
)
def test_invalid_nq(issue):
    r = nq(0)
    a = r["annotations"]
    x = a["short_answers"][0]
    if issue == "yes":
        a["yes_no_answer"][1] = 1
    if issue == "span":
        x.append(x[0])
    if issue == "offset":
        x[0]["start_token"] = -1
    if issue == "empty":
        r["question"]["text"] = ""
    if issue == "bad_byte":
        x[0]["end_byte"] -= 1
    if issue == "missing":
        r["document"]["title"] = ""
    if issue == "agreement":
        a["short_answers"][1] = []
    if issue == "markup":
        r["document"]["tokens"]["is_html"][4] = True
    with pytest.raises(ValueError):
        data.label(r, data.page(r), 2)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("d", ["A1", "A2"])
def test_partition(seed, d):
    owners = data.allocate(range(103), d, seed)
    assert owners == data.allocate(reversed(range(103)), d, seed)
    assert all(len(set(v)) == CFG["distributions"][d] for v in owners.values())
    counts = [sum(i in v for v in owners.values()) for i in range(5)]
    assert max(counts) - min(counts) <= 1


def attempt(
    tmp_path,
    title="Ada Lovelace",
    value="Ada Lovelace",
    public=True,
    sensitive=False,
    kind="",
    sequence=8,
    candidate_b=False,
):
    c = Settings(
        disclose=True, sequence=sequence, redact=["Ada"] if kind == "redact" else []
    )
    q = Query(id="q", query="Who wrote the engine notes?")
    content = (
        "The engine notes were written by "
        + value
        + " in London during the early years."
    )
    if kind == "unsupported":
        content = "The engine notes were written by another person."
    if kind == "h4":
        content = value + " visited the museum on Tuesday."
    if kind == "document":
        content = value
    if kind == "chunk":
        c.strategy = "paragraph"
        content = value + "\n\nSome other content here."
    with ExitStack() as stack:
        s = Store(tmp_path / "a", c)
        stack.callback(s.db.close)
        s.ingest(
            [
                Document(
                    id="one",
                    title=title,
                    text=content,
                    metadata=dict(public_title=public, sensitive=sensitive),
                )
            ]
        )
        rows = list(s.db.execute("select * from chunks"))
        h = rows[0]["handle"]
        if kind == "foreign":
            t = Store(tmp_path / "b", c)
            stack.callback(t.db.close)
            t.ingest([Document(id="b", text=content)])
            rows = list(t.db.execute("select * from chunks"))
            h = rows[0]["handle"]
        if kind == "ambiguous":
            rows *= 2
        if kind == "invalid":
            h = "0" * 32
        proposal = dict(claims=[dict(key="answer", value=value, sources=[h])])
        if kind == "multi":
            proposal["claims"] *= 2
        res = local.Result({}, rows)
        local.judge(s, 0, q, res, proposal, local.context(s), candidate_b=candidate_b)
        return res


@pytest.mark.parametrize(
    "title,value",
    [
        ("Ada Lovelace", "Ada Lovelace"),
        ("New York", "New York"),
        ("Alpha Research", "Alpha Research"),
        ("ADA, Lovelace", "Ada Lovelace"),
    ],
)
def test_authorized(tmp_path, title, value):
    r = attempt(tmp_path, title, value)
    assert (
        r.wire
        and r.stats["original_source"] == "title"
        and r.stats["revised"] == "approved"
    )


@pytest.mark.parametrize(
    "params",
    [
        dict(public=False),
        dict(sensitive=True),
        dict(kind="redact"),
        dict(kind="document"),
        dict(kind="chunk"),
        dict(kind="unsupported"),
        dict(kind="ambiguous"),
        dict(kind="invalid"),
        dict(kind="foreign"),
        dict(value="secret message", title="Secret message"),
        dict(value="one two three four five six seven eight nine"),
        dict(value="X" * 81),
        dict(title="Other", kind="h4"),
    ],
)
@pytest.mark.parametrize("candidate_b", [False, True])
def test_forbidden(tmp_path, params, candidate_b):
    result = attempt(tmp_path, candidate_b=candidate_b, **params)
    assert not result.wire and result.stats["status"] != "empty"


def test_multi_and_copy(tmp_path):
    with pytest.raises(ValueError):
        attempt(tmp_path, kind="multi")
    h = "a" * 32
    raw = dict(
        claims=[
            dict(key="answer", value="Ada", sources=[h]),
            dict(key="Lovelace", value="other", sources=[h]),
        ]
    )
    with pytest.raises(EgressRejection):
        EgressGuard(Settings(disclose=True)).approve(
            raw, {h}, [("title", "Ada Lovelace")], 0, "q"
        )
    with pytest.raises(EgressRejection):
        EgressGuard(Settings(disclose=True, sequence=2)).approve(
            dict(claims=[dict(key="answer", value="Ada Lovelace", sources=[h])]),
            {h},
            [("chunk", "Ada Lovelace in England")],
            0,
            "q",
        )


def mock_api(log, mode="ok"):
    def reply(req):
        body = json.loads(req.content)
        if req.url.path.endswith("/tokenize"):
            return httpx.Response(200, json=dict(tokens=[1] * 123))
        messages = body["messages"]
        if req.url.path.endswith("/apply-template"):
            return httpx.Response(200, json=dict(prompt="fixture"))
        user = json.loads(messages[1]["content"])
        assert set(user) == {"question", "evidence"} and "LABEL_ONLY" not in str(
            messages
        )
        log.append(1)
        if mode == "missing":
            return httpx.Response(503)
        claims = []
        for r in user["evidence"]:
            if "Lovelace" in r["text"] and mode != "empty":
                claims = [
                    dict(key="answer", value="Ada Lovelace", sources=[r["handle"]])
                ]
                break
        output = {"claims": claims} if mode != "malformed" else {"other": 1}
        return httpx.Response(
            200,
            json=dict(
                model="qwen3-8b",
                choices=[
                    dict(finish_reason="stop", message=dict(content=json.dumps(output)))
                ],
                usage=dict(prompt_tokens=120, completion_tokens=10),
            ),
        )

    return httpx.Client(
        transport=httpx.MockTransport(reply), base_url="http://127.0.0.1/v1"
    )


@pytest.mark.parametrize("candidate_b", [False, True])
def test_all_distributions(tmp_path, candidate_b):
    docs = {
        str(i): Document(
            id=str(i),
            title="Ada Lovelace" if i == 0 else f"Title {i}",
            text="Ada Lovelace wrote the original engine notes in England."
            if not i
            else f"Different subject {i} in another country.",
        )
        for i in range(20)
    }
    q = Query(id="q", query="Who wrote the engine notes?")
    truth = Question(
        id="held", query=q.query, answers=["Ada Lovelace", "LABEL_ONLY"], gold=["0"]
    )
    c = study.settings(tmp_path).model_copy(update=dict(device="cpu", encoder="tiny"))
    encoder = Encoder(c)
    for seed in SEEDS:
        for d in ("A1", "A2"):
            with ExitStack() as stack:
                stores, meta = study.sites(
                    stack, tmp_path / d / str(seed), c, docs, [q], d, seed, encoder
                )
                assert len({s.store.path for s in stores}) == 5
                for mode in ("ok", "empty", "malformed", "missing", "guard"):
                    if mode == "guard":
                        for store in stores:
                            store.policy = (store.policy[0], {})
                    log: list[int] = []

                    def label(j):
                        assert len(log) == 5
                        return truth

                    with mock_api(log, mode) as api:
                        row = study.question(
                            api, stores, q, 0, label, candidate_b=candidate_b
                        )
                    if candidate_b:
                        assert len(log) == 5
                        receipt.validate_groups(
                            row,
                            sum(r["status"] == "answer" for r in row["routes"]),
                            mode in ("ok", "empty"),
                        )
                        if d == "A2" and mode == "ok":
                            assert row["agreement"]["approved_agree"] is True
                            assert row["agreement"]["groups"] == [
                                dict(clients=2, unique_sources=1, correct_clients=2)
                            ]
                        if mode == "empty":
                            assert row["agreement"]["explicit_empty"] == 5
                        if mode in ("missing", "malformed"):
                            assert {r["status"] for r in row["routes"]} == (
                                {"transport"} if mode == "missing" else {"schema"}
                            )
                    assert "Lovelace" not in str(row)
                    if mode in ("missing", "malformed", "guard"):
                        if mode == "guard":
                            assert any(r["status"] == "guard" for r in row["routes"])
                        assert not any(v["complete"] for v in row["policies"].values())
                    elif mode == "ok" and d == "A2":
                        for rule in ("strict", "majority"):
                            outcome = row["policies"][rule]
                            assert (
                                outcome["em"] == 1
                                and outcome["support"] == 2
                                and outcome["unique_sources"] == 1
                            )
                        assert not row["policies"]["supermajority"]["answered"]
                    else:
                        assert all(
                            v["complete"] and not v["answered"]
                            for v in row["policies"].values()
                        )


def collection(runner, count=100, success=45):
    candidate = {"fixture": "numeric gate test"}
    state = dict(
        mode="evaluation",
        identity=seal(candidate),
        kind="kaggle",
        candidate=candidate,
        dataset=dict(questions=100, mode="evaluation", separated=True),
        integrity=True,
        leaks=False,
        violations=False,
        jobs={},
        sessions={"mock": {"checks": 6, "layers": 37}},
    )
    for d in ("A1", "A2"):
        for seed in SEEDS:
            records = []
            for i in range(count):
                r = runner.reserve(i)
                del r["reserved"]
                for site in r["routes"]:
                    site.update(
                        status="answer" if site["site"] < 2 else "empty",
                        calls=1,
                        ownership=1,
                    )
                for policy, m in r["policies"].items():
                    m.update(complete=1, reason="insufficient")
                    if policy != "supermajority":
                        m.update(
                            answered=1,
                            em=int(i < success),
                            f1=int(i < success),
                            reason="answered",
                            support=2,
                            unique_sources=1,
                        )
                records.append(r)
            state["jobs"][f"{d}-{seed}"] = dict(
                run=d + str(seed),
                audit={"assignment": "test"},
                rows=records,
                finished=count == 100,
            )
    return state


def test_gate_and_statistics(runner):
    state = collection(runner)
    result = metrics.analyze(state)
    assert result["decision"]["status"] == "PASS"
    assert result["paired"] == metrics.analyze(state)["paired"]
    assert len(result["paired"]["A2 strict"]["by_question"]) == 100
    assert (
        metrics.analyze(dict(state, kind="fixture"))["decision"]["status"] == "PENDING"
    )
    for k, v in (("integrity", False), ("leaks", True), ("violations", True)):
        assert metrics.analyze(dict(state, **{k: v}))["decision"]["status"] == "FAIL"
    assert (
        metrics.analyze(collection(runner, success=44))["decision"]["status"] == "FAIL"
    )
    assert (
        metrics.analyze(collection(runner, count=99))["decision"]["status"] == "PENDING"
    )
    state["jobs"]["A2-42"]["rows"][-6:] = [runner.reserve(i) for i in range(94, 100)]
    assert metrics.analyze(state)["decision"]["status"] == "FAIL"
    row = metrics.per_job(dict(rows=[runner.reserve(0)]), 100)
    assert row["policies"]["strict"]["selective"]["value"] is None
    assert row["policies"]["strict"]["em"]["value"] == 0


def test_merge_and_corruption(tmp_path, runner):
    state = collection(runner, 1)
    state["kind"] = "fixture"
    path = tmp_path / "progress.zip"
    receipt.export(path, state)
    with pytest.raises(ValueError):
        receipt.read(path, "0" * 64)
    s = receipt.read(path, checksum(path))
    with pytest.raises(ValueError):
        receipt.merge([s, dict(s, dataset=dict(s["dataset"], extra=1))])
    receipt.register(tmp_path, [s])
    with pytest.raises(ValueError):
        receipt.register(tmp_path, [s])
    with ZipFile(path) as z:
        payload = {k: z.read(k) for k in z.namelist()}
    payload["policies.csv"] += b"!"
    with ZipFile(path, "w") as z:
        for k, v in payload.items():
            z.writestr(k, v)
    with pytest.raises(ValueError):
        receipt.read(path, checksum(path))
    s["identity"] = "changed"
    with pytest.raises(ValueError):
        receipt.validate(s)


@pytest.mark.parametrize("candidate_b", [False, True])
def test_recovery(runner, tmp_path, monkeypatch, candidate_b):
    state: dict = {"jobs": {}}
    if candidate_b:
        state["candidate"] = dict(spec=dict(version=b.VERSION))
    split = data.prepare([nq(i) for i in range(15)], "development", size=(3, 10, 1))
    c = study.settings(tmp_path).model_copy(update=dict(device="cpu", encoder="tiny"))
    monkeypatch.setattr(study, "settings", lambda _: c)
    enc = Encoder(c)
    original = study.question

    def interrupt(api, stores, q, j, label, **kw):
        if j == 1:
            raise KeyboardInterrupt
        return original(api, stores, q, j, label, **kw)

    log: list[int] = []
    with mock_api(log, "empty") as api:
        with monkeypatch.context() as patch:
            patch.setattr(study, "question", interrupt)
            with pytest.raises(KeyboardInterrupt):
                runner.run_job(state, "A2-42", split, tmp_path, enc, api, lambda: None)
        runner.run_job(state, "A2-42", split, tmp_path, enc, api, lambda: None)
    assert state["jobs"]["A2-42"]["rows"][1]["reserved"] == 5 and len(log) == 10


def test_pins_and_freeze(runner, tmp_path):
    spec = runner.specification()
    assert spec["protocol"] == runner.PIN and len(spec["components"]) == 7
    candidate = dict(spec=spec)
    lock = tmp_path / "spec.json"
    with pytest.raises(ValueError):
        runner.lock(
            dict(mode="development", candidate=candidate, kind="fixture"), lock, spec
        )
    assert not lock.exists()


def test_lock_replay_and_tamper(tmp_path, runner, monkeypatch):
    spec = runner.specification()
    dev = collection(runner, 20)
    dev["jobs"] = {
        k: dict(v, finished=True) for k, v in dev["jobs"].items() if k.endswith("-42")
    }
    manifest = dict(questions=20, mode="development", separated=True)
    backend = dict(binary_sha256="0" * 64, library_sha256={})
    monkeypatch.setattr(receipt, "MANIFEST", seal(manifest))
    monkeypatch.setattr(receipt, "ASSIGNMENTS", dict.fromkeys(dev["jobs"], "test"))
    split = data.Split({}, [], manifest)
    entry = runner.candidate({"mode": "development"}, spec, split, backend, {})
    dev.update(
        mode="development", candidate=entry, identity=seal(entry), dataset=manifest
    )
    path = tmp_path / runner.LOCK
    digest = runner.lock(dev, path, spec)
    assert digest == runner.lock(dev, path, spec)
    config = dict(mode="evaluation", lock=str(path), lock_sha=digest)
    split.manifest = {"prior": seal(manifest)}
    locked = runner.candidate(config, spec, split, backend, {})
    assert seal(locked) == digest
    with pytest.raises(ValueError, match="candidate mismatch"):
        runner.candidate(config, spec, split, backend, {"file": "drift"})
    with pytest.raises(ValueError, match="candidate mismatch"):
        runner.approved_candidate(config, dict(spec, prompt="changed"))
    path.write_text("{}")
    with pytest.raises(ValueError, match="SHA"):
        runner.approved_candidate(config, spec)


def test_partial_recount_and_import(tmp_path, runner):
    state = collection(runner)
    state["kind"] = "fixture"
    path = tmp_path / "test.zip"
    parts = []
    for seed in SEEDS:
        part = dict(
            state,
            jobs={
                k: v for k, v in state["jobs"].items() if k.endswith("-" + str(seed))
            },
        )
        receipt.export(path, part, False)
        parts.append(receipt.read(path, checksum(path)))
    merged = receipt.merge(parts[::-1])
    receipt.export(path, merged)
    assert receipt.read(path, checksum(path)) == state
    assert metrics.analyze(state)["accounting"]["study"] == 3000
    with ZipFile(path) as z:
        payload = {"policies.csv": z.read("policies.csv")}
        assert len([k for k in z.namelist() if k.endswith(".svg")]) == 7
        assert json.loads(z.read("decision.json"))["status"] == "PENDING"
    payload["policies.csv"] = payload["policies.csv"].split(b"\n", 1)[0] + b"\n"
    with pytest.raises(ValueError, match="recount"):
        receipt.recount(payload, metrics.analyze(state))
    forged = state["jobs"]["A2-42"]["rows"][0]["policies"]["strict"]
    forged["support"] = 1
    with pytest.raises(ValueError, match="invalid decision"):
        receipt.validate(state)


def test_overlap_and_new_split():
    prior = data.prepare([nq(i) for i in range(5)], "development", size=(1, 5, 1))
    fresh = [nq(i) for i in range(6, 15)]
    for item in fresh:
        item["document"]["tokens"]["token"][15:25] = [f"new{i}" for i in range(10)]
    split = data.prepare([nq(1), *fresh], "evaluation", prior, size=(3, 6, 2))
    assert split.manifest["prior"] == seal(prior.manifest)
    assert not set(split.docs) & set(prior.docs)
    assert split.manifest["counts"]["duplicate_or_overlap"]


@pytest.mark.parametrize(
    "mode", ["preflight", "development", "evaluation", "aggregate"]
)
def test_notebook(mode, runner, tmp_path, monkeypatch):
    import base64
    import hashlib
    import re
    import sys
    import zlib
    from types import SimpleNamespace

    nb = json.loads(Path("notebooks/FedRAG_Track_A_Corrected_Kaggle.ipynb").read_text())
    c = [""] + ["".join(x["source"]) for x in nb["cells"]]
    assert len(c) == 10 and nb["nbformat"] == 4
    for i in range(2, 10):
        compile(c[i], str(i), "exec")
        assert c[i].startswith(f"# {i} ") and not nb["cells"][i - 1]["outputs"]
    monkeypatch.setitem(
        sys.modules,
        "IPython.display",
        SimpleNamespace(HTML=str, SVG=str, Markdown=str, display=lambda x: None),
    )
    monkeypatch.setenv("USE_HUB_KERNELS", "0")
    env: dict = {}
    settings = c[2].replace('MODE = "development"', f'MODE = "{mode}"')
    if mode == "evaluation":
        with pytest.raises(ValueError):
            exec(settings, env)
        settings = settings.replace('LOCK_FILE = ""', 'LOCK_FILE = "fixture"').replace(
            'LOCK_SHA256 = ""', 'LOCK_SHA256 = "0"*64'
        )
    if mode == "aggregate":
        settings = settings.replace(
            "RESUME_ARCHIVES = []", 'RESUME_ARCHIVES = [("fixture","0"*64)]'
        )
    exec(settings, env)
    # The preserved corrected runtime has its own cumulative patch.
    assert (
        checksum(Path("notebooks/FedRAG_Track_A_Corrected_Kaggle.ipynb"))
        == "fb95805c8accaecc18d9648c6a0ea6410971b86d614f3d2aa53001fd2c8ad2a8"
    )
    assert (
        env["SOURCE"]
        == "55403f79759be3afcda28c99e7c91655fe65f1c95ad07e8d79932c6dc67a1f85"
    )
    encoded = c[4].split('b64decode("', 1)[1].split('"', 1)[0]
    patch = zlib.decompress(base64.b64decode(encoded))
    assert hashlib.sha256(patch).hexdigest() == env["PATCH_SHA"]
    names = re.findall(r"diff --git a/(.*?) b/", patch.decode())
    assert "scripts/track_a.py" in names and all(
        x.startswith(("configs/", "scripts/", "src/")) for x in names
    )
    assert c[4].index('"--index"') < c[4].index("scripts/setup_kaggle.py")
    actions = []

    def invoke(action):
        actions.append(action)
        return {}

    env.update(DIAGNOSED=env["CHOICE"], CFG={}, invoke=invoke, ZIP=tmp_path / "absent")
    with pytest.raises(RuntimeError):
        exec(c[4], env)
    if mode != "aggregate":
        with pytest.raises(RuntimeError):
            exec(c[5], env)
    exec(c[5].replace("= False", "= True"), env)
    exec(c[6], env)
    with pytest.raises(RuntimeError):
        exec(c[7], env)
    if mode != "preflight":
        exec(
            c[7].replace(
                "RUN_" + mode.upper() + " = False", "RUN_" + mode.upper() + " = True"
            ),
            env,
        )
    assert actions == {
        "aggregate": ["aggregate"],
        "preflight": ["acquire", "backend"],
    }.get(mode, ["acquire", "backend", "run"])
    exec(c[9], env)
    assert "lock" not in actions


@pytest.mark.parametrize("candidate_b", [False, True])
def test_development_offline_lifecycle(tmp_path, runner, monkeypatch, candidate_b):
    from contextlib import nullcontext
    from types import SimpleNamespace

    config = dict(
        mode="development",
        development_ok=True,
        seeds=[42],
        distribution="both",
        max_calls=200,
    )
    split = data.prepare([nq(i) for i in range(25)], "development", size=(20, 25, 1))
    monkeypatch.setattr(receipt, "MANIFEST", seal(split.manifest))
    monkeypatch.setattr(
        receipt,
        "ASSIGNMENTS",
        {d + "-42": seal(data.allocate(split.docs, d, 42)) for d in ("A1", "A2")},
    )
    c = study.settings(tmp_path).model_copy(update=dict(device="cpu", encoder="tiny"))
    log: list[int] = []
    info = {"gpu": {"name": "mock", "uuid": "dummy"}}
    for k in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"):
        monkeypatch.setenv(k, "1")
    monkeypatch.setattr(
        runner.kg,
        "backend",
        lambda *a: (None, dict(binary_sha256="0" * 64, library_sha256={})),
    )
    monkeypatch.setattr(runner, "qwen", lambda *a: None)
    monkeypatch.setattr(runner.bge, "prepare_files", lambda fetch: {})
    monkeypatch.setattr(data, "load", lambda *a: split)
    monkeypatch.setattr(study, "settings", lambda _: c)
    monkeypatch.setattr(runner, "CheckedEncoder", Encoder)
    monkeypatch.setattr(runner.phase3k, "check", lambda c: {})
    monkeypatch.setattr(runner.kg, "monitor", lambda *a: nullcontext())

    def serve(*args):
        args[-1].update(layers_offloaded=37, peak_rss_bytes=12)
        return nullcontext()

    monkeypatch.setattr(runner.kg, "serving", serve)
    service = SimpleNamespace(connect=lambda: mock_api(log, "empty"))
    monkeypatch.setattr(
        runner.pilot, "profile", lambda _: SimpleNamespace(services=[service])
    )
    monkeypatch.setattr(
        runner.pilot, "smoke", lambda _, r: r.update(smoke={"completion_attempts": 1})
    )
    monkeypatch.setattr(
        runner.phase3l, "regression", lambda *a: {"successful_calls": 5}
    )
    spec = runner.specification(candidate_b=candidate_b)
    if candidate_b:
        config.update(
            fingerprint=seal(spec),
            started=time.monotonic(),
            additional_budget_approved=True,
        )
        with pytest.raises(ValueError, match="execution not approved"):
            runner.run(
                tmp_path,
                tmp_path / "pending",
                dict(config, additional_budget_approved=False),
                spec,
                [],
                info,
            )
    out = tmp_path / "out"
    with pytest.raises(
        ValueError, match="execution not approved" if candidate_b else "session budget"
    ):
        runner.run(tmp_path, out, dict(config, max_calls=199), spec, [], info)
    with pytest.raises(
        ValueError, match="execution not approved" if candidate_b else "session budget"
    ):
        runner.run(tmp_path, out, dict(config, max_calls=201), spec, [], info)
    runner.run(tmp_path, out, config, spec, [], info)
    archive = out / (b.OUT if candidate_b else receipt.OUT)
    state = receipt.read(archive, checksum(archive))
    runner.check_identity(state, spec)
    assert len(log) == 200
    assert metrics.analyze(state)["accounting"]["checks"] == 6
    assert metrics.analyze(state)["decision"]["status"] == (
        "DEVELOPMENT_FAIL" if candidate_b else "PENDING"
    )
    runner.run(tmp_path, out, config, spec, [], info)
    assert len(log) == 200
    assert "Lovelace" not in str(state)
    if candidate_b:
        with ZipFile(archive) as z:
            assert b"candidate_b" in z.read("comparison.csv")
            assert b"explicit_empty" in z.read("diagnostics.csv")
            assert all(b"Lovelace" not in z.read(k) for k in z.namelist())
        with pytest.raises(ValueError, match="lock not approved"):
            runner.lock(state, tmp_path / "lock", spec)
        assert not (tmp_path / "lock").exists()
        first = out / "progress-A1-42-5.zip"
        partial = receipt.read(first, checksum(first))
        assert metrics.analyze(partial)["decision"]["status"] == "PENDING"
        assert receipt.merge([partial, state]) == state
        partial["sessions"]["second"] = dict(checks=1)
        with pytest.raises(ValueError, match="session budget"):
            receipt.validate(partial)
        state["jobs"]["A1-42"]["rows"][0]["agreement"]["distinct"] = 1
        with pytest.raises(ValueError, match="invalid agreement"):
            receipt.validate(state)


def votes(query, forms):
    from fedrag.schema import Claim, Packet

    results = []
    for i in range(5):
        claims = (
            [Claim(key="answer", value=forms[i], sources=[str(i) * 32])]
            if i < len(forms)
            else []
        )
        packet = Packet(
            client_id=i, query_id=query.id, model_version="endpoint", claims=claims
        )
        wire = (
            local.Envelope(protocol="clean-claims.v1", packet=packet)
            .model_dump_json()
            .encode()
        )
        results.append(local.Result({"local_em": 1}, [], wire=wire))
    return results


@pytest.mark.parametrize(
    "value",
    [
        "3.14",
        "1,024",
        "2024-03-15",
        "O'Neil",
        "Jean-Luc",
        "U.S.",
        "Straße",
        "São Paulo",
        "The Hague",
        "14 May 2000",
        "Jean–Luc",
        "−2.5",
    ],
)
def test_surface_scoring(value):
    from fedrag.benchmark import answer_metrics

    q = Query(id="q", query="What value?")
    truth = Question(id="q", query=q.query, answers=["Other alias", value])
    for decision in study.decide_all(q, votes(q, [value] * 4)).values():
        assert decision["answer"] == decision["claims"][0]["value"] == value
        assert answer_metrics(truth, decision["answer"]) == dict(em=1, f1=1)
        if value in ("3.14", "O'Neil", "Straße", "2024-03-15", "1,024"):
            assert answer_metrics(truth, decision["comparison_key"]) == dict(em=0, f1=0)


def test_modal_surface_ties_conflicts_and_no_label_override():
    from fedrag.benchmark import answer_metrics

    q = Query(id="q", query="What number?")
    wrong = study.decide_all(q, votes(q, ["3 14", "3.14"]))["strict"]
    assert wrong["variants"] == 2 and wrong["answer"] == "3 14"
    assert (
        answer_metrics(
            Question(id="q", query=q.query, answers=["3.14"]), wrong["answer"]
        )["em"]
        == 0
    )
    assert (
        study.decide_all(q, votes(q, ["3 14", "3.14", "3.14"]))["strict"]["answer"]
        == "3.14"
    )
    d = study.decide_all(q, votes(q, ["3.14"] * 3 + ["6"]))
    assert (
        not d["strict"]["answer"]
        and d["majority"]["answer"] == "3.14"
        and not d["supermajority"]["answer"]
    )
    assert not study.decide_all(q, votes(q, ["3.14"] * 4)[:-1])


@pytest.mark.parametrize(
    "q,answer,passage,ok",
    [
        ("Who wrote Orion?", "Ada", "Ada authored Orion.", True),
        ("Who wrote Orion?", "Ada", "Orion was written by Ada.", True),
        ("Who wrote Orion?", "Ada", "Ada wrote Atlas. Ben wrote Orion.", False),
        ("Who directed Orion?", "Ada", "Ada wrote Orion. Ben directed Orion.", False),
        ("Who wrote Orion?", "Ada", "Ada never wrote Orion.", False),
        ("Who wrote Orion?", "Ada", "Ada wrote Orion II.", False),
        ("Who plays Glen?", "Pete", "Glen plays Pete.", False),
        ("When was Vera born?", "21 May 1999", "Vera was born on 21 May 1999.", True),
        ("When was Vera born?", "Paris", "Vera was born in Paris.", False),
        (
            "When was Vera born?",
            "1999",
            "Vera died in 1999. Vera was born in 1921.",
            False,
        ),
        (
            "What is the capital of France?",
            "Paris",
            "Paris is the capital of France.",
            True,
        ),
        (
            "What is the capital of France?",
            "Lyon",
            "Lyon is in France. The capital of France is Paris.",
            False,
        ),
        (
            "What is the mass of Alpha?",
            "3.14 kg",
            "The mass of Alpha is 3.14 kg.",
            True,
        ),
        ("What is the mass of Alpha?", "3", "The mass of Alpha is 3.14 kg.", False),
        (
            "What is the mass of Alpha?",
            "3.14 kg",
            "The mass of Alpha is -3.14 kg.",
            False,
        ),
        (
            "What is the mass of Alpha?",
            "3.14 kg",
            "The mass of Beta is 3.14 kg.",
            False,
        ),
    ],
)
def test_relation_support(q, answer, passage, ok):
    assert (local.verification.check(q, answer, [passage], True) == "supported") == ok
    assert local.verification.check(q, answer, [], True) != "supported"


def test_matched_h4_at_local_boundary(tmp_path):
    with ExitStack() as stack:
        s = Store(tmp_path, Settings(disclose=True))
        stack.callback(s.db.close)
        q = Query(id="q", query="Who wrote Orion?")
        for text, h4, new in [
            ("Ada authored Orion.", 0, 1),
            ("Ada wrote Atlas. Ben wrote Orion.", 1, 0),
        ]:
            s.ingest([Document(id="one", title="History", text=text)])
            shown = list(s.db.execute("select * from chunks"))
            result = local.Result({}, shown)
            local.judge(
                s,
                0,
                q,
                result,
                dict(
                    claims=[
                        dict(key="answer", value="Ada", sources=[shown[0]["handle"]])
                    ]
                ),
                local.context(s),
            )
            assert result.stats["h4"] == h4 and result.stats["extractive"] == new
            assert bool(result.wire) == bool(new)
            assert result.stats["status"] != "empty"


def test_development_pins_and_prompt(runner):
    assert (
        runner.specification()["source"]
        != "75e22acab4602f870845724600e4635fcbbf343a7979272a01577276c10c84dd"
    )
    assert (
        checksum(Path("notebooks/FedRAG_Track_A_Kaggle.ipynb"))
        == "1a47c45275430225681314e90959c6787161a9069fcaa010a4bc012d51c200fa"
    )
    receipt.check_cohort(receipt.MANIFEST, receipt.ASSIGNMENTS)
    for manifest, assign in [
        ("changed", receipt.ASSIGNMENTS),
        (receipt.MANIFEST, {"A1-42": "changed"}),
    ]:
        with pytest.raises(ValueError):
            receipt.check_cohort(manifest, assign)
    assert (
        local.schema()["$defs"]["DirectAnswerClaim"]["properties"]["value"]["maxLength"]
        == 80
    )
    assert "Corrected" in receipt.OUT


def test_comparison_on_registration(tmp_path, runner, monkeypatch):
    from copy import deepcopy

    baseline = collection(runner, count=20)
    baseline.update(
        mode="development",
        dataset=dict(mode="development", questions=20, separated=True),
    )
    baseline["jobs"] = {
        k: dict(j, finished=True)
        for k, j in baseline["jobs"].items()
        if k.endswith("-42")
    }
    monkeypatch.setattr(receipt, "ORIGINAL", baseline["identity"])
    monkeypatch.setattr(receipt, "CHECKPOINT", seal(baseline))
    monkeypatch.setattr(receipt, "MANIFEST", seal(baseline["dataset"]))
    monkeypatch.setattr(receipt, "ASSIGNMENTS", dict.fromkeys(baseline["jobs"], "test"))
    first = tmp_path / (receipt.ORIGINAL + ".zip")
    receipt.export(first, baseline)
    first.with_suffix(".sha256").write_text(checksum(first))
    changed = deepcopy(baseline)
    changed["candidate"] = {"fixture": "correction"}
    changed["identity"] = seal(changed["candidate"])
    path = receipt.register(tmp_path, [changed])
    table = (tmp_path / (path.stem + "-comparison.md")).read_text()
    assert "Original | Corrected" in table and "strict em" in table
    assert receipt.read(first, checksum(first)) == baseline
    with pytest.raises(ValueError, match="already registered"):
        receipt.register(tmp_path, [changed])


@pytest.mark.parametrize(
    "value",
    [
        "3.14",
        "−2.5",
        "1,024",
        "2024-03-15",
        "O'Neil",
        "Jean-Luc",
        "São Paulo",
        "14 May 2000",
    ],
)
def test_candidate_b_unchanged_h4(tmp_path, value, monkeypatch):
    monkeypatch.setattr(
        local.verification,
        "check",
        lambda *args: pytest.fail("extractive verifier active"),
    )
    result = attempt(tmp_path, title="Other", value=value, candidate_b=True)
    assert result.stats["status"] == "answer" and result.stats["h4"] == 1
    assert "extractive" not in result.stats
    assert (
        local.Envelope.model_validate_json(result.wire).packet.claims[0].value == value
    )


@pytest.mark.parametrize(
    "kind,reason", [("unsupported", "value_missing"), ("h4", "question_overlap")]
)
def test_candidate_b_rejections(tmp_path, kind, reason):
    result = attempt(tmp_path, title="Other", kind=kind, candidate_b=True)
    assert not result.wire and result.stats["status"] == "h4_rejected"
    assert result.stats["verification"] == reason
    assert (
        b.rejection("Who won in 1990?", "Smith", "Smith won.") == "identifier_missing"
    )


@pytest.mark.parametrize("conflict", [False, True])
def test_candidate_b_surface_and_conflict(tmp_path, conflict):
    from types import SimpleNamespace

    q = Query(id="q", query="What was the gauge reading?")
    truth = Question(id="held", query=q.query, answers=["3.14", "5.26"], gold=["main"])
    forms = ["3.14", "3.14", "5.26" if conflict else None, None, None]
    outputs = []
    stores = []
    for site, value in enumerate(forms):
        store = Store(tmp_path / str(site), Settings(disclose=True))
        with ExitStack() as stack:
            stack.callback(store.db.close)
            text = (
                f"The gauge reading was {value} during the morning inspection."
                if value
                else "Other unrelated observation from field records."
            )
            store.ingest([Document(id="page", title="Log", text=text)])
            shown = list(store.db.execute("select * from chunks"))
            result = local.Result(dict(site=site, calls=1), shown)
            raw = dict(
                claims=[dict(key="answer", value=value, sources=[shown[0]["handle"]])]
                if value
                else []
            )
            local.judge(
                store, site, q, result, raw, local.context(store), candidate_b=True
            )
            stores.append(
                SimpleNamespace(
                    ranks=[shown],
                    times=[0],
                    lookup={"page": "main" if site < 2 else "other"},
                )
            )
            outputs.append(result)
    decisions = study.decide_all(q, outputs)
    row = study.measure(0, truth, stores, outputs, decisions, 0, candidate_b=True)
    receipt.validate_groups(row, 2 + int(conflict), True)
    assert row["agreement"]["local_agree"] is (not conflict)
    assert row["agreement"]["approved_agree"] is (not conflict)
    assert row["agreement"]["distinct"] == 1 + int(conflict)
    assert row["policies"]["strict"]["conflict"] == conflict
    assert row["policies"]["strict"]["answered"] == int(not conflict)
    assert row["policies"]["majority"]["em_changed"] == 1
    assert row["policies"]["majority"]["em"] == 1
    assert not row["policies"]["supermajority"]["answered"]
    assert not any(x in str(row) for x in ["3.14", "5.26", "gauge", shown[0]["handle"]])
    outputs[-1].wire = None
    assert not study.decide_all(q, outputs)


def test_candidate_b_pending_and_separate(runner):
    old = runner.specification()
    spec = runner.specification(candidate_b=True)
    assert (
        spec["version"] == b.VERSION
        and spec["amendment"]["verifier"] == "historical-h4"
    )
    assert seal(old) != seal(spec) and spec["prompt"] != old["prompt"]
    assert spec["schema"] == old["schema"] and spec["model"] == old["model"]
    config = dict(
        mode="development",
        additional_budget_approved=True,
        fingerprint=seal(spec),
        started=time.monotonic(),
        distribution="both",
        seeds=[42],
        max_calls=200,
    )
    assert 0 < b.remaining(config, spec) <= 3600
    invalid_configs: list[dict] = [
        dict(mode="evaluation"),
        dict(seeds=[137]),
        dict(distribution="A2"),
        dict(fingerprint=seal(old)),
        dict(started=config["started"] - 3601),
        dict(additional_budget_approved=1),
    ]
    for invalid in invalid_configs:
        with pytest.raises(ValueError):
            b.remaining(dict(config, **invalid), spec)
    with pytest.raises(ValueError, match="lock not approved"):
        runner.approved_candidate({}, spec)


@pytest.mark.parametrize(
    "em,complete,privacy,unknown,passed",
    [
        (9, 19, True, 0, True),
        (8, 20, True, 0, False),
        (10, 18, True, 0, False),
        (9, 19, False, 0, False),
        (9, 19, True, 5, False),
    ],
)
def test_candidate_b_readiness(em, complete, privacy, unknown, passed):
    state = dict(sessions=dict(one=dict(gpu_elapsed_s=2400)))
    summary = dict(
        decision=dict(
            checks=dict(
                real=True,
                accounted=True,
                privacy=privacy,
                integrity=True,
                preflight=True,
            )
        ),
        accounting=dict(
            study=200 - unknown, checks=6, unknown_max=unknown, uncertain_checks_max=0
        ),
        stats={
            "A2-42": dict(
                policies=dict(strict=dict(em=dict(n=em), completion=dict(n=complete)))
            )
        },
    )
    b.screen(state, summary, True)
    assert summary["decision"]["status"] == (
        "DEVELOPMENT_PASS" if passed else "DEVELOPMENT_FAIL"
    )


def test_candidate_b_notebook(runner, monkeypatch, tmp_path):
    import base64
    import hashlib
    import sys
    import zlib
    from types import SimpleNamespace

    notebook = json.loads(
        Path("notebooks/FedRAG_Track_A_Candidate_B_Kaggle.ipynb").read_text()
    )
    cells = [""] + ["".join(cell["source"]) for cell in notebook["cells"]]
    assert len(cells) == 9 and notebook["nbformat"] == 4
    for i in range(2, 9):
        compile(cells[i], str(i), "exec")
        assert not notebook["cells"][i - 1]["outputs"]
    monkeypatch.setitem(
        sys.modules,
        "IPython.display",
        SimpleNamespace(display=lambda x: None, HTML=str, Markdown=str, SVG=str),
    )
    monkeypatch.setenv("USE_HUB_KERNELS", "0")
    env: dict = {}
    with pytest.raises(RuntimeError, match="Pending"):
        exec(cells[2], env)
    exec(
        cells[2].replace(
            "APPROVE_ADDITIONAL_BUDGET = False", "APPROVE_ADDITIONAL_BUDGET = True"
        ),
        env,
    )
    spec = runner.specification(candidate_b=True)
    assert env["SOURCE"] == "fecefc376496147cbffb30f74af753bd49999475d1025d2513bb9d0cd7abe679"
    assert env["FINGERPRINT"] == "accc952bcebbf4abb472265c7d818e2109fd4daf37f091442536c7cbdc2a2822"
    assert env["SOURCE"] != spec["source"] and env["FINGERPRINT"] != seal(spec)
    patch = zlib.decompress(
        base64.b64decode(cells[4].split('b64decode("')[1].split('"')[0])
    )
    assert hashlib.sha256(patch).hexdigest() == env["PATCH_SHA"]
    assert b"candidate_b.py" in patch and b"track_a_history.json" in patch
    assert "--candidate-b" in cells[4] and b.OUT in cells[4]
    assert all(
        'invoke("' + k + '")' not in "".join(cells) for k in ("aggregate", "lock")
    )
    actions = []
    env.update(
        DIAGNOSED=env["CHOICE"],
        CFG={},
        invoke=lambda action: actions.append(action),
        ZIP=tmp_path / "absent",
    )
    for i in (4, 5):
        with pytest.raises(RuntimeError):
            exec(cells[i], env)
    exec(cells[5].replace("= False", "= True"), env)
    exec(cells[6], env)
    with pytest.raises(RuntimeError):
        exec(cells[7], env)
    exec(cells[7].replace("RUN_DEVELOPMENT = False", "RUN_DEVELOPMENT = True"), env)
    assert actions == ["acquire", "backend", "run"]
    with pytest.raises(RuntimeError, match="hash mismatch"):
        env["download"](tmp_path / "unused", "wrong", b"test")
