"""Small paired engineering counterexamples. All passages and proposals are scripted."""

import csv
import hashlib
import io
import json
import time
from contextlib import closing, nullcontext
from itertools import permutations
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import generation_grounding as gg
import httpx
import pytest
from behavior.predict import Memory

from fedrag.coordination import Envelope
from fedrag.retrieval import Encoder, checksum
from fedrag.schema import Document, Query, Question
from fedrag.track_a import arch_b, data, local, receipt, study


def output(value=None, label="P1", *, control=False):
    claim = (
        dict(key="answer", value=value, sources=[label])
        if control
        else dict(key="answer", passage=label, literal_span=value)
    )
    return dict(
        evidence_status="insufficient"
        if value is None
        else "sufficient_single_passage",
        support_check=dict.fromkeys(arch_b.SUPPORT_FLAGS, value is not None),
        claims=[] if value is None else [claim],
    )


def encode(obj):
    return json.dumps(obj, separators=(",", ":"))


def records(store, *texts, protected=None):
    store.db.execute("DELETE FROM chunks")
    store.db.execute("DELETE FROM docs")
    docs = [
        Document(id=str(i), text=t, title=protected or f"Dispatch {i}")
        for i, t in enumerate(texts)
    ]
    return [dict(r) for r in store.ordered(docs)]


@pytest.fixture
def store():
    memory = Memory(study.settings(Path(".")))
    with closing(memory.db):
        yield memory


def check(store, rows, question, value, expected, *, label="P1", blocked=False):
    query = Query(id="trial", query=question)
    policy = local.context(store)
    a, b = (local.Result({}, rows) for _ in range(2))
    args = store, 0, query
    arch_b.judge(
        *args,
        a,
        encode(output(value, label, control=True)),
        policy,
        is_owner=False,
        aliases=True,
    )
    gg.judge(*args, b, encode(output(value, label)), policy, sent=gg.snapshot(rows))
    assert a.stats["status"] == expected
    if blocked:
        assert b.stats["status"] == "schema_invalid"
        assert b.proposal is b.wire is None and not b.stats["explicit_empty"]
    else:
        assert b == a
        assert (b.wire is not None) == (expected in ("answer", "empty"))
    assert not b.wire or b.wire == a.wire


@pytest.mark.parametrize(
    "question,text,value,status",
    [
        ("Who led Kavi?", "The Kavi patrol was led by Jo Rell.", "Jo Rell", "answer"),
        ("Where is Tavi Hall?", "Tavi Hall stands in Nué.", "Nué", "answer"),
        (
            "When did the Lux Games open?",
            "The Lux Games opened on 12 May 1981.",
            "12 May 1981",
            "answer",
        ),
        (
            "What is the Ryn temperature?",
            "The Ryn temperature was −3.7 °C.",
            "−3.7 °C",
            "answer",
        ),
        ("Who owns Elva?", "North Fen Guild owns Elva.", "North Fen Guild", "answer"),
        (
            "Who wrote Red Moss?",
            "‘Red Moss’ was written by Ivo-Lee.",
            "Ivo-Lee",
            "answer",
        ),
        (
            "What gas does Dalo emit?",
            "The Dalo gas sample is xenon.",
            "xenon",
            "answer",
        ),
        (
            "Which basin contains Vale Tor?",
            "Vale Tor lies in the Sel Basin.",
            "Sel Basin",
            "answer",
        ),
        # Correct paraphrase, missing ID and wrong relation or subject.
        ("Who founded Neru?", "Neru began as Eda's venture.", "Eda", "h4_rejected"),
        ("Who led Ryn 18?", "Vee led Ryn during the crossing.", "Vee", "h4_rejected"),
        ("Who wrote Red Moss?", "Ula printed Red Moss. Ivo wrote it.", "Ula", "answer"),
        ("Who led Tavi?", "Tavi reported that Ilo led Oru.", "Ilo", "answer"),
        (
            "Where is Ena bank?",
            "Ena bank has a branch in Yel. The river bank lies in Res.",
            "Yel",
            "answer",
        ),
        (
            "What is Varo mass?",
            "Varo mass is 7 kg. The correction says 8 kg.",
            "7 kg",
            "answer",
        ),
        ("Who led Kavi?", "No one has established who led Kavi.", None, "empty"),
        ("Who led Kavi?", "Al Bo Co Do El Fo led Kavi.", "Al Bo Co Do El Fo", "budget"),
        ("Who led Kavi?", "X" * 81 + " led Kavi.", "X" * 81, "budget"),
    ],
)
def test_downstream_parity(store, question, text, value, status):
    check(store, records(store, text), question, value, status)


@pytest.mark.parametrize(
    "text,value,control",
    [
        ("Nia and then Tev led Kavi.", "Nia Tev", "answer"),
        ("Nia led Kavi. Nia retired.", "Nia", "answer"),
        ("Nia led Kavi.", "nia", "answer"),
        ("Léo led Kavi.", "Le\u0301o", "h4_rejected"),
        ("Vee led Kavi.", "Ilo", "h4_rejected"),
        ("Team −3.7 led Kavi.", "3.7", "answer"),
        ("Team 3.7 led Kavi.", "3", "answer"),
        ("Jo Rell led Kavi.", "Jo  Rell", "answer"),
    ],
)
def test_copy_failures(store, text, value, control):
    check(store, records(store, text), "Who led Kavi?", value, control, blocked=True)


def test_only_named_source(store):
    q = "Who led Kavi?"
    rows = records(store, "Kavi was led by Jo.", "Rell led Kavi.", "Jo Rell led Kavi.")
    check(store, rows, q, "Jo Rell", "h4_rejected", blocked=True)
    check(store, rows, q, "Jo Rell", "answer", label="P3")
    rows = records(store, "Jo Rell led Kavi.", "Jo Rell observed Kavi and led Voss.")
    # Same literal on both rows. Even the semantically wrong citation passes.
    for label in ("P1", "P2"):
        check(store, rows, q, "Jo Rell", "answer", label=label)
    rows = records(store, "Jo Rell led Kavi.", protected="Jo Rell")
    check(store, rows, q, "Jo Rell", "guard_rejected")


def test_edges():
    for text, value in [
        ("Liaison", "Lia"),
        ("_Ven", "Ven"),
        ("a\u0301", "a"),
        ("a\u200db", "b"),
        ("-12", "12"),
        ("+12", "12"),
        ("1,420", "420"),
        ("1.5", "5"),
        ("1.5", "1."),
        ("A A A", "A A"),
        ("A × B", "A B"),
        ("‘O’Ree’", "O'Ree"),
    ]:
        assert not gg.witnessed(text, value)
    for value in ("O’Ree", "Lin-Vey", "−3.7 °C", "1,420", "Jo Rell"):
        assert gg.witnessed("(" + value + ").", value)
    # Conservative loss even at the end of a full decomposed surface.
    assert not gg.witnessed("(a\u0301).", "a\u0301")
    # The edge test alone cannot tell whether units or a surname are required.
    assert gg.witnessed("7 kg", "7") and gg.witnessed("Jo Rell", "Jo")


def test_fail_closed(store):
    rows = records(store, "Nia led Kavi.", "Nia led Kavi for years.")
    sent = gg.snapshot(rows)
    q = Query(id="trial", query="Who led Kavi?")
    policy = local.context(store)

    def denied(raw):
        result = local.Result({}, rows)
        gg.judge(store, 0, q, result, raw, policy, sent=sent)
        assert result.stats["status"] == "schema_invalid"
        assert result.wire is None and not result.stats["explicit_empty"]

    good = output("Nia")
    claim = good["claims"][0]
    raw = encode(good)
    for order in permutations(claim):
        if order != tuple(claim):
            denied(encode(good | dict(claims=[{k: claim[k] for k in order}])))
    label: object
    for label in (None, False, 1, [], {}, ["P1"], "p1", "P0", "P3", "P1 ", "a" * 32):
        denied(encode(output("Nia", label)))
    for invalid in (
        "{",
        raw.replace('"passage":', '"passage":"P2","passage":'),
        encode(output("Nia", control=True)),
        encode(good | dict(claims=[claim, claim])),
        encode(good | dict(claims=[])),
        encode(good | dict(evidence_status="insufficient")),
        encode(good | dict(support_check=dict.fromkeys(arch_b.SUPPORT_FLAGS, False))),
        encode(good | dict(extra=True)),
        encode(output(["Nia"])),
        encode(output(" Nia")),
        encode(good | dict(claims=[claim | {"key": "other"}])),
    ):
        denied(invalid)
    rows.reverse()
    denied(raw)
    rows.reverse()
    rows[0]["text"] += " Edited."
    denied(raw)
    # Even a fresh snapshot of an unowned or stale row fails store validation.
    for bad in (rows, [rows[1], rows[1]], [rows[1] | {"handle": "f" * 32}]):
        with pytest.raises(ValueError):
            gg.adapt(raw, store, bad, gg.snapshot(bad))


def response(raw):
    return httpx.Response(
        200,
        json=dict(
            model="qwen3-8b",
            choices=[dict(finish_reason="stop", message=dict(content=raw))],
        ),
    )


@pytest.mark.parametrize("n", range(6))
def test_packing_and_cost(store, n):
    rows = records(store, *(f"Nia led Kavi in sector {j}." for j in range(5)))
    calls = []
    templates = []
    for control in (True, False):
        attempts: list = []
        templates.append(attempts)

        def reply(req):
            body = json.loads(req.content)
            if req.url.path.endswith("/apply-template"):
                attempts.append(req.content)
                return httpx.Response(
                    200, json=dict(prompt=body["messages"][1]["content"])
                )
            if req.url.path.endswith("/tokenize"):
                count = len(json.loads(body["content"])["evidence"])
                return httpx.Response(
                    200, json=dict(tokens=[1] * (1760 + int(count > n)))
                )
            assert req.url.path.endswith("/chat/completions")
            assert json.loads(attempts[-1])["messages"] == body["messages"]
            assert body["max_tokens"] == 256
            contract = body["response_format"]["json_schema"]["schema"]
            if not control:
                node = contract["$defs"]["DirectAnswerV4Claim"]
                assert (
                    node["required"]
                    == list(node["properties"])
                    == ["key", "passage", "literal_span"]
                )
                assert node["properties"]["passage"]["enum"] == [
                    f"P{i + 1}" for i in range(n)
                ]
            raw = encode(output("Nia", f"P{n}", control=control))
            calls.append((req.content, raw))
            return response(raw)

        with httpx.Client(
            transport=httpx.MockTransport(reply), base_url="http://mock/v1"
        ) as api:
            result = (local.infer if control else gg.infer)(
                api,
                Query(id="trial", query="Who led Kavi?"),
                store,
                0,
                rows,
                local.context(store),
                arch_b=True,
                aliases=True,
            )
        assert result.shown == rows[:n]
        assert result.stats["status"] == ("answer" if n else "context")
    assert templates[0] == templates[1] and len(templates[0]) == min(5, 6 - n)
    assert len(calls) == (2 if n else 0)
    if n:
        (a, x), (b, y) = calls
        a_body, b_body = json.loads(a), json.loads(b)
        del a_body["response_format"], b_body["response_format"]
        assert a_body == b_body
        assert (len(b) - len(a), len(y) - len(x)) == (-48, 5)
        assert encode(output()) == encode(output(control=True))


@pytest.mark.parametrize("scenario", ["fail", "pass", "interrupted"])
def test_mock_study(tmp_path, monkeypatch, scenario):
    mock_study(tmp_path, monkeypatch, scenario)


def mock_study(tmp_path, monkeypatch, scenario, *, candidate=False):
    """Only synthetic cohort pins, tiny hashing retrieval and in-process HTTP."""
    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import track_a as runner

    interrupt = scenario == "interrupted"
    threshold = scenario == "pass"
    failures = {1: "schema_invalid"}
    if not threshold:
        failures.update(
            {
                2: "schema_invalid",
                3: "h4_rejected",
                4: "guard_rejected",
                13: "schema_invalid",
                14: "schema_invalid",
            }
        )

    docs = {
        str(i): Document(
            id=str(i),
            title="Faron" if i == 4 else f"Record {i}",
            metadata={"sensitive": i == 4},
            text=f"Archive entry{i} was filed by Mira Venn at Faron during the winter."
            + (" Mira Venn returned." if i == 13 else ""),
        )
        for i in range(200)
    }
    questions = [
        Question(
            id=f"q{i}",
            query=f"Who filed entry{i}?",
            gold=[str(i)],
            answers=["Mira Venn"],
        )
        for i in range(20)
    ]
    manifest = dict(
        questions=20, mode="development", separated=True, simulation="literal mock"
    )
    owners = {d + "-42": data.allocate(docs, d, 42) for d in ("A1", "A2")}
    config = study.settings(tmp_path).model_copy(
        update=dict(device="cpu", encoder="tiny")
    )
    monkeypatch.setattr(data, "load", lambda *_: data.Split(docs, questions, manifest))
    monkeypatch.setattr(receipt, "MANIFEST", runner.seal(manifest))
    monkeypatch.setattr(
        receipt, "ASSIGNMENTS", {k: runner.seal(v) for k, v in owners.items()}
    )
    monkeypatch.setattr(study, "settings", lambda _: config)
    monkeypatch.setattr(runner, "CheckedEncoder", Encoder)
    weights = {
        name: pin if len(pin) == 64 else "0" * 64
        for name, (_, pin) in runner.bge.FILES.items()
    }
    runtime = dict(
        free_disk_gib=30,
        available_ram_gib=8,
        device="cuda",
        torch="2.15.0",
        cuda_build="12.8",
        gpu="Tesla T4",
        free_vram_gib=10,
        vram_gib=15,
        model_hashes=weights,
        pooling="normalized CLS",
        width=384,
        query_prefix=runner.phase3k.BGE_QUERY_PREFIX,
    )
    monkeypatch.setattr(runner.phase3k, "check", lambda _: runtime)
    monkeypatch.setattr(
        runner.kg,
        "backend",
        lambda *_: (None, dict(binary_sha256="0" * 64, library_sha256={})),
    )
    monkeypatch.setattr(runner, "qwen", lambda *_: None)
    monkeypatch.setattr(runner.bge, "prepare_files", lambda _: weights)
    monkeypatch.setattr(runner.kg, "monitor", lambda *_: nullcontext())

    def serve(*args):
        args[-1]["layers_offloaded"] = 37
        return nullcontext()

    monkeypatch.setattr(runner.kg, "serving", serve)
    for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"):
        monkeypatch.setenv(key, "1")

    # Six separate simulated preflight responses, one smoke and five site checks.
    checks = []
    calls = []
    routes: list[tuple[str, str, int]] = []
    handles: set[bytes] = set()

    def reply(req):
        if req.url.path.endswith("/apply-template"):
            return httpx.Response(200, json=dict(prompt="mock"))
        if req.url.path.endswith("/tokenize"):
            return httpx.Response(200, json=dict(tokens=[1] * 120))
        assert req.url.path.endswith("/chat/completions")
        body = json.loads(req.content)
        assert body["messages"][0]["content"] == arch_b.PROMPT
        user = json.loads(body["messages"][1]["content"])
        assert set(user) == {"question", "evidence"}
        evidence = user["evidence"]
        assert [p["handle"] for p in evidence] == [
            f"P{i + 1}" for i in range(len(evidence))
        ]
        assert all(set(p) == {"text", "handle"} for p in evidence)
        assert encode(body["response_format"]["json_schema"]["schema"]) == encode(
            gg.schema(len(evidence))
        )
        if user["question"] == "Who led Kavi?":
            checks.append(1)
            return response(encode(output("Nia")))
        assert len(checks) == 6
        calls.append(user["question"])
        if interrupt and len(calls) == 13:
            raise KeyboardInterrupt
        marker = user["question"].split()[-1].rstrip("?")
        site = routes[-1][2]
        if marker == "entry1" and site == 0:
            return response("{")
        if threshold and int(marker.removeprefix("entry")) > 12:
            return response(encode(output()))
        if not threshold and marker == "entry3" and site == 0:
            other = next(p for p in evidence if marker not in p["text"].split())
            return response(encode(output("Mira Venn", other["handle"])))
        for p in evidence:
            if marker in p["text"].split() and marker != "entry0":
                value = "Mira Venn"
                if not threshold and marker == "entry2":
                    value = "Mira Winter"
                if not threshold and marker == "entry4":
                    value = "Faron"
                if marker == "entry6" or (marker == "entry5" and site % 2):
                    value = "winter"
                if marker == "entry13":
                    assert p["text"].count(value) == 2
                if marker == "entry14":
                    return response(encode(output(value, "P6")))
                return response(encode(output(value, p["handle"])))
        return response(encode(output()))

    def connect():
        return httpx.Client(
            transport=httpx.MockTransport(reply), base_url="http://mock/v1"
        )

    def simulate(n):
        with connect() as api:
            for site in range(n):
                memory = Memory(config)
                with closing(memory.db):
                    result = (local.infer if candidate else gg.infer)(
                        api,
                        Query(id="check", query="Who led Kavi?"),
                        memory,
                        site,
                        records(memory, "Nia led Kavi at the summer games."),
                        local.context(memory),
                        arch_b=True,
                        aliases=True,
                        **({"source_bound": True} if candidate else {}),
                    )
                    assert result.wire and result.stats["status"] == "answer"
        return n

    monkeypatch.setattr(
        runner.pilot,
        "profile",
        lambda _: SimpleNamespace(services=[SimpleNamespace(connect=connect)]),
    )
    monkeypatch.setattr(
        runner.pilot,
        "smoke",
        lambda _, r: r.update(smoke={"completion_attempts": simulate(1)}),
    )
    monkeypatch.setattr(
        runner.phase3l, "regression", lambda *_: {"successful_calls": simulate(5)}
    )

    layout = ""

    def instrument(api, q, store, site, ranked, policy, **options):
        assert type(q) is Query
        routes.append((layout, q.id, site))
        handles.update(r["handle"].encode() for r in ranked)
        if candidate:
            assert options["source_bound"] is True
        result = (local.infer if candidate else gg.infer)(
            api, q, store, site, ranked, policy, **options
        )
        if result.wire:
            packet = Envelope.model_validate_json(result.wire, strict=True).packet
            assert packet.client_id == site and packet.query_id == q.id
            for claim in packet.claims:
                assert result.stats["permission"] == result.stats["h4"] == 1
                assert claim.value in ("Mira Venn", "winter")
                assert (
                    len(claim.sources) == 1
                    and store.resolve(claim.sources[0]) is not None
                )
        return result

    run_job = runner.run_job

    def job(state, key, *args):
        nonlocal layout
        layout = key
        return run_job(state, key, *args)

    monkeypatch.setattr(runner, "run_job", job)
    monkeypatch.setattr(study, "infer", instrument)
    spec = runner.specification(arch_b=True)
    settings = dict(
        mode="development",
        development_ok=True,
        seeds=[42],
        distribution="both",
        max_calls=200,
        additional_budget_approved=True,
        approve_diagnostics=True,
        started=time.monotonic(),
        fingerprint=runner.seal(spec),
        source=spec["source"],
        gpu=True,
    )
    out = tmp_path / "mock"
    with pytest.raises(KeyboardInterrupt) if interrupt else nullcontext():
        runner.run(
            tmp_path,
            out,
            settings,
            spec,
            [],
            {"gpu": {"uuid": "fixture", "name": "Tesla T4"}},
        )
    archive = out / arch_b.OUT
    state = receipt.read(
        archive, checksum(archive), **({"expected": spec} if candidate else {})
    )
    if candidate:
        runner.check_identity(state, spec)
        with pytest.raises(ValueError, match="reuse"):
            runner.run(tmp_path, out, settings, spec, [], {})
        with pytest.raises(ValueError, match="merge"):
            receipt.merge([state, state])
    with ZipFile(archive) as z:
        assert z.testzip() is None
        assert json.loads(z.read("manifest.json"))["final"] is not interrupt
        summary = json.loads(z.read("summary.json"))
        members = [k for k in z.namelist() if k != "SHA256SUMS"]
        assert len(set(members)) == len(members) == (4 if interrupt else 20)
        expected = "".join(
            f"{hashlib.sha256(z.read(k)).hexdigest()}  {k}\n" for k in sorted(members)
        )
        assert z.read("SHA256SUMS") == expected.encode()
        if not interrupt:
            scores = list(csv.DictReader(io.StringIO(z.read("policies.csv").decode())))
            strict = [
                r for r in scores if r["job"] == "A2-42" and r["policy"] == "strict"
            ]
            assert len(strict) == len({r["question"] for r in strict}) == 20
            counts = tuple(
                sum(int(r[field]) for r in strict) for field in ("em", "complete")
            )
            assert counts == ((9, 19) if threshold else (11, 14))
            assert summary["decision"]["status"] == (
                "DEVELOPMENT_PASS" if threshold else "DEVELOPMENT_FAIL"
            )

        payload = b"\n".join(z.read(k) for k in z.namelist())
        assert not any(
            t in payload
            for t in (
                *handles,
                b"Mira",
                b"Who filed",
                b"Archive entry",
                b"Faron",
                b"winter",
                b"literal_span",
            )
        )
    assert len(checks) == 6
    assert calls == [questions[int(qid[1:])].query for _, qid, _ in routes]
    assert len(calls) == len(routes) == len(set(routes)) == (13 if interrupt else 200)
    assert summary["accounting"] == dict(
        planned=200,
        checks=6,
        study=10 if interrupt else 200,
        unknown_max=5 if interrupt else 0,
        uncertain_checks_max=0,
        unused=185 if interrupt else 0,
    )
    if interrupt:
        assert state["jobs"]["A1-42"]["rows"][-1] == runner.reserve(2)
        assert summary["decision"]["status"] == "PENDING"
        return
    assert set(routes) == {
        (k, q.id, i) for k in owners for q in questions for i in range(5)
    }
    for key, assignment in owners.items():
        rows = state["jobs"][key]["rows"]
        assert len(rows) == 20
        for j, row in enumerate(rows):
            assert {r["site"] for r in row["routes"] if r["available"]} == set(
                assignment[str(j)]
            )
            assert all(r["calls"] == 1 for r in row["routes"])
            assert row["policies"]["strict"]["complete"] == int(j not in failures)
        assert rows[0]["policies"]["strict"]["reason"] == "empty"
        for j, status in failures.items():
            failed = [r for r in rows[j]["routes"] if r["status"] == status]
            assert len(failed) == (1 if j in (1, 3) else len(assignment[str(j)]))
            assert all(
                not r["response_bytes"] and not r["explicit_empty"] for r in failed
            )
        assert rows[7]["policies"]["strict"]["em"] == int(key == "A2-42")
        if key == "A1-42":
            assert rows[7]["policies"]["strict"]["reason"] == "insufficient"
    rows = state["jobs"]["A2-42"]["rows"]
    assert rows[5]["policies"]["strict"]["reason"] == "conflict"
    wrong = rows[6]["policies"]["strict"]
    assert (
        wrong["answered"]
        and not wrong["em"]
        and wrong["support"] == 2
        and wrong["unique_sources"] == 1
    )


@pytest.mark.parametrize("sign", ["-", "−", "+"])
def test_leading_decimal_sign_is_part_of_measurement(store, sign):
    full = sign + ".75 kg"
    rows = records(store, f"The Ryn mass change was {full}.")
    query = "What was the Ryn mass change?"
    check(store, rows, query, full, "answer")
    check(store, rows, query, ".75 kg", "answer", blocked=True)
    assert gg.witnessed("Mass change was .75 kg.", ".75 kg")


@pytest.mark.parametrize(
    "prompt,generated,finish,truncated,accepted",
    [
        (1760, 256, "stop", False, True),
        (1761, 256, "stop", False, False),
        (1760, 257, "stop", False, False),
        (1760, 256, "length", False, False),
        (1760, 256, "stop", True, False),
    ],
)
def test_completion_limits(store, prompt, generated, finish, truncated, accepted):
    calls = []

    def reply(req):
        if req.url.path.endswith("/apply-template"):
            return httpx.Response(200, json=dict(prompt="mock"))
        if req.url.path.endswith("/tokenize"):
            return httpx.Response(200, json=dict(tokens=[1] * 1760))
        assert req.url.path.endswith("/chat/completions")
        calls.append(1)
        body = response(encode(output("Nia"))).json()
        body.update(
            usage=dict(prompt_tokens=prompt, completion_tokens=generated),
            truncated=truncated,
        )
        body["choices"][0]["finish_reason"] = finish
        return httpx.Response(200, json=body)

    with httpx.Client(
        transport=httpx.MockTransport(reply), base_url="http://mock/v1"
    ) as api:
        result = gg.infer(
            api,
            Query(id="trial", query="Who led Kavi?"),
            store,
            0,
            records(store, "Nia led Kavi at the games."),
            local.context(store),
            arch_b=True,
            aliases=True,
        )
    assert len(calls) == 1 and bool(result.wire) == accepted
    assert result.stats["status"] == ("answer" if accepted else "schema_invalid")
    assert not result.stats["explicit_empty"]


def test_foreign_site_and_repeated_value(store):
    rows = records(store, "Nia led Kavi at the games.")
    other = Memory(store.c)
    with closing(other.db):
        foreign = records(other, rows[0]["text"])
        assert foreign[0]["handle"] != rows[0]["handle"]
        for sent in (gg.snapshot(rows), gg.snapshot(foreign)):
            with pytest.raises(ValueError):
                gg.adapt(encode(output("Nia")), store, foreign, sent)
    # An adjacent unit, surname or date component can still be omitted.
    assert gg.witnessed("Recorded 2026-05-12.", "2026")
    assert gg.witnessed("Nia-Vale led Kavi.", "Nia")
    assert gg.witnessed("Change was 12.5 metres.", "12.5")
