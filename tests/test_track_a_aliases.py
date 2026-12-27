"""Request reproducibility and fail-closed citation tests. No live services."""

import json
import random
import uuid
from contextlib import ExitStack
from copy import deepcopy

import httpx
import pytest

from fedrag.coordination import Envelope
from fedrag.retrieval import Encoder, Store
from fedrag.schema import Document, Query, Settings
from fedrag.track_a import arch_b, local, study

QUESTION = Query(id="q", query="Who wrote the engine notes?")
FACT = "Ada Lovelace wrote the engine notes in England during the early years."


def response(label, value="Ada Lovelace"):
    return dict(
        evidence_status="sufficient_single_passage",
        support_check=dict.fromkeys(arch_b.SUPPORT_FLAGS, True),
        claims=[dict(key="answer", value=value, sources=[label])],
    )


def sources(schema):
    return schema["$defs"]["DirectAnswerV4Claim"]["properties"]["sources"]["items"]


def test_rebuilt_stores_and_fitted_prefix(tmp_path, monkeypatch):
    docs = {
        str(i): Document(id=str(i), title=f"Notes {i}", text=f"Volume {i}. {FACT}")
        for i in range(25)
    }
    config = study.settings(tmp_path).model_copy(
        update=dict(encoder="tiny", device="cpu")
    )
    encoder = Encoder(config)

    def rebuild(stack, seed):
        # Independent reproducible UUID4 streams, fixed assignment and ranking.
        rng = random.Random(seed)
        with monkeypatch.context() as patch:
            patch.setattr(
                uuid, "uuid4", lambda: uuid.UUID(int=rng.getrandbits(128), version=4)
            )
            sites, audit = study.sites(
                stack, tmp_path / str(seed), config, docs, [QUESTION], "A2", 42, encoder
            )
        return sites[0], audit["assignment"]

    def capture(site, aliases):
        bodies = []

        def respond(req):
            body = json.loads(req.content)
            bodies.append(body)
            if req.url.path.endswith("apply-template"):
                return httpx.Response(
                    200, json={"prompt": json.dumps(body["messages"])}
                )
            if req.url.path.endswith("tokenize"):
                messages = json.loads(body["content"])
                count = len(json.loads(messages[1]["content"])["evidence"])
                # Simulate a hard boundary at four whole passages.
                return httpx.Response(
                    200, json={"tokens": [0] * (1761 if count > 4 else 1760)}
                )
            assert body["messages"] == json.loads(bodies[-2]["content"])
            evidence = json.loads(body["messages"][1]["content"])["evidence"]
            labels = [r["handle"] for r in evidence]
            assert (
                labels
                == sources(body["response_format"]["json_schema"]["schema"])["enum"]
            )
            if aliases:
                assert labels == ["P1", "P2", "P3", "P4"]
            raw = response(labels[-1])
            return httpx.Response(
                200,
                json=dict(
                    model="qwen3-8b",
                    choices=[
                        dict(
                            finish_reason="stop", message=dict(content=json.dumps(raw))
                        )
                    ],
                ),
            )

        with httpx.Client(
            transport=httpx.MockTransport(respond), base_url="http://localhost/v1"
        ) as api:
            result = local.infer(
                api,
                QUESTION,
                site.store,
                0,
                site.ranks[0],
                site.policy,
                arch_b=True,
                aliases=aliases,
                diagnostics=True,
            )
        assert len(bodies) == 5 and result.stats["estimated_tokens"] == 1760
        assert result.shown == site.ranks[0][:4] and result.trace["cited_rank"] == 4
        packet = Envelope.model_validate_json(result.wire).packet
        assert packet.claims[0].sources == [result.shown[3]["handle"]]
        return bodies

    with ExitStack() as stack:
        a, assignment = rebuild(stack, 42)
        b, other = rebuild(stack, 43)
        assert assignment == other
        assert [r["text"] for r in a.ranks[0]] == [r["text"] for r in b.ranks[0]]
        assert set(a.lookup).isdisjoint(b.lookup)
        first, second = (capture(site, False) for site in (a, b))
        assert first[-1] != second[-1]
        assert first[-1]["messages"][0] == second[-1]["messages"][0]
        for bodies, site in ((first, a), (second, b)):
            payload = json.dumps(bodies)
            for i, row in enumerate(site.ranks[0][:5], 1):
                assert row["handle"] in payload
                payload = payload.replace(row["handle"], f"P{i}")
            bodies[:] = json.loads(payload)
        assert (
            first == second
        )  # Only handles in the template, tokenizer input and enum.
        current = capture(a, True)
        assert current == capture(b, True)
        assert current[:-1] == first[:-1]
        assert current[-1]["messages"] == first[-1]["messages"]
        for site in (a, b):
            for r in site.ranks[0]:
                for key in ("handle", "doc", "idx"):
                    assert r[key] not in json.dumps(current)


@pytest.fixture
def client(tmp_path):
    with ExitStack() as stack:

        def build(name, texts):
            store = Store(tmp_path / name, Settings(disclose=True))
            stack.callback(store.db.close)
            store.ingest(
                [
                    Document(id=str(i), title=f"Notes {i}", text=t)
                    for i, t in enumerate(texts)
                ]
            )
            return store, [
                dict(r) for r in store.db.execute("SELECT * FROM chunks ORDER BY rowid")
            ]

        yield build


def judge(store, rows, raw, site=0):
    result = local.Result(stats={}, shown=rows)
    arch_b.judge(
        store,
        site,
        QUESTION,
        result,
        raw,
        local.context(store),
        is_owner=False,
        aliases=True,
    )
    return result


def test_alias_scope_and_stale_bindings(client):
    a, left = client("a", [FACT])
    b, right = client("b", [FACT])
    proposal = response("P1")
    for i, (store, rows) in enumerate(((a, left), (b, right))):
        result = judge(store, rows, proposal, i)
        packet = Envelope.model_validate_json(result.wire).packet
        assert packet.client_id == i
        assert packet.claims[0].sources == [rows[0]["handle"]]
    assert proposal == response("P1")
    assert left[0]["handle"] != right[0]["handle"]
    for bad in ([], right, left + left, [{}], [dict(left[0], text="changed")]):
        with pytest.raises(ValueError):
            arch_b.display(a, bad)
        assert judge(a, bad, proposal).wire is None
    a.db.execute("DELETE FROM chunks")
    assert judge(a, left, proposal).wire is None


@pytest.mark.parametrize(
    "invalid",
    [None, [], ["P0"], ["P2"], ["P1", "P1"], [" P1"], ["p1"], [1], [{}], ["raw"]],
)
def test_invalid_citation_never_becomes_abstention(client, invalid):
    store, rows = client("one", [FACT])
    raw = response("P1")
    if invalid is None:
        del raw["claims"][0]["sources"]
    else:
        raw["claims"][0]["sources"] = (
            [rows[0]["handle"]] if invalid == ["raw"] else invalid
        )
    result = judge(store, rows, raw)
    assert result.stats["status"] == "schema_invalid"
    assert not result.stats["explicit_empty"] and result.wire is None


def test_single_passage_challenges(client):
    store, rows = client(
        "silo",
        [
            "The engine notes were written by another author in an earlier edition.",
            "Ada Lovelace was an English mathematician.",
            "The engine notes were printed in France in the same year.",
            FACT,
        ],
    )
    # The value in another passage cannot rescue a bad citation.
    wrong = judge(store, rows, response("P1"))
    assert wrong.stats["status"] == "h4_rejected" and not wrong.stats["span_support"]
    assert wrong.wire is None and wrong.proposal["claims"][0]["sources"] == [
        rows[0]["handle"]
    ]
    assert judge(store, rows, response("P2")).stats["status"] == "h4_rejected"
    assert judge(store, rows, response("P4", "Bristol")).wire is None
    assert judge(store, rows, response("P4")).stats["status"] == "answer"
    assert judge(store, rows[::-1], response("P1")).stats["status"] == "answer"
    # Scripted responses test the contract, not model comprehension.
    empty = dict(
        evidence_status="insufficient",
        support_check=dict(
            subject_exact=True, relation_explicit=True, single_passage_only=False
        ),
        claims=[],
    )
    assert judge(store, rows[:2], empty).stats["status"] == "empty"
    ambiguous, pair = client(
        "ambiguous", [FACT, FACT.replace("Ada Lovelace", "Charles Babbage")]
    )
    assert judge(ambiguous, pair, empty).stats["status"] == "empty"
    inconsistent = deepcopy(empty)
    inconsistent["claims"] = response("P1")["claims"]
    assert judge(ambiguous, pair, inconsistent).stats["status"] == "schema_invalid"


@pytest.mark.parametrize(
    ("value", "status"),
    [
        ("Émilie du Châtelet", "answer"),
        ("12 March 1843", "answer"),
        ("É" * 80, "answer"),
        ("É" * 81, "budget"),
        ("a b c d e !", "budget"),
        ("a_b_c_d_e_f", "budget"),
        ("甲-乙-丙-丁-戊-己", "budget"),
    ],
)
def test_literal_limits(client, value, status):
    store, rows = client("silo", [FACT.replace("Ada Lovelace", value)])
    schema = arch_b.model_schema(1)
    assert sources(schema) == dict(type="string", enum=["P1"])
    assert sources(arch_b.schema())["pattern"] == "^[a-f0-9]{32}$"
    assert (
        schema["$defs"]["DirectAnswerV4Claim"]["properties"]["value"]["maxLength"]
        == 160
    )
    result = judge(store, rows, response("P1", value))
    assert result.stats["status"] == status
    assert result.proposal["claims"][0]["value"] == value
    assert bool(result.wire) == (status == "answer")
