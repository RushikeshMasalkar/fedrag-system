"""Synthetic citation choices through the v3 request, local checks and scorer."""

import json
from contextlib import ExitStack

import httpx
import pytest

from fedrag.retrieval import Store
from fedrag.schema import Document, Query, Question, Settings
from fedrag.track_a import arch_b, local, study

QUERY = Query(id="q0", query="Who designed the lunar beacon?")
FACT = "The lunar beacon was designed by Mira Vale in a coastal workshop."
DISTRACTOR = "The lunar beacon was designed by Theo Frost in the northern workshop."
PASSAGES = [DISTRACTOR, "The lighthouse was painted green.", DISTRACTOR, FACT, FACT]


@pytest.fixture
def sites(tmp_path):
    with ExitStack() as stack:

        def build(index, title="Beacon history", passages=PASSAGES):
            store = Store(tmp_path / str(index), Settings(disclose=True))
            stack.callback(store.db.close)
            store.ingest(
                [
                    Document(
                        id=str(j), title=title if j == 3 else f"Record {j}", text=text
                    )
                    for j, text in enumerate(passages)
                ]
            )
            rows = [
                dict(r) for r in store.db.execute("SELECT * FROM chunks ORDER BY rowid")
            ]
            lookup = {r["doc"]: f"page-{r['doc']}" for r in rows}
            if index >= 2:
                lookup = {key: f"other-{index}-{key}" for key in lookup}
            return study.Site(store, [rows], [0], local.context(store), lookup)

        yield build


def claim(label, value="Mira Vale"):
    return dict(
        evidence_status="sufficient_single_passage",
        support_check=dict.fromkeys(arch_b.SUPPORT_FLAGS, True),
        claims=[dict(key="answer", value=value, sources=[label])],
    )


def request(site, output, index=0, *, capacity=5, lengths=None):
    """Force a specific prefix boundary. The response is fixed before fitting."""
    templates, completions = [], []

    def respond(req):
        body = json.loads(req.content)
        if req.url.path.endswith("/apply-template"):
            templates.append(body["messages"])
            return httpx.Response(200, json={"prompt": json.dumps(templates[-1])})
        if req.url.path.endswith("/tokenize"):
            assert json.loads(body["content"]) == templates[-1]
            n = len(json.loads(templates[-1][1]["content"])["evidence"])
            size = lengths[n] if lengths else (1760 if n <= capacity else 1761)
            return httpx.Response(200, json={"tokens": [0] * size})
        assert req.url.path.endswith("/chat/completions")
        assert body["messages"] == templates[-1]
        completions.append(body)
        return httpx.Response(
            200,
            json=dict(
                model="qwen3-8b",
                choices=[
                    dict(finish_reason="stop", message=dict(content=json.dumps(output)))
                ],
            ),
        )

    with httpx.Client(
        transport=httpx.MockTransport(respond), base_url="http://localhost/v1"
    ) as api:
        result = local.infer(
            api,
            QUERY,
            site.store,
            index,
            site.ranks[0],
            site.policy,
            arch_b=True,
            aliases=True,
            diagnostics=True,
        )
    assert len(completions) == result.stats["calls"] == 1
    assert len(templates) == 6 - capacity
    for n, messages in enumerate(templates):
        assert json.loads(messages[1]["content"]) == dict(
            question=QUERY.query,
            evidence=[
                dict(handle=f"P{i}", text=r["text"])
                for i, r in enumerate(site.ranks[0][: 5 - n], 1)
            ],
        )
    body = completions[0]
    schema = body["response_format"]["json_schema"]["schema"]
    items = schema["$defs"]["DirectAnswerV4Claim"]["properties"]["sources"]["items"]
    assert items == dict(type="string", enum=[f"P{i}" for i in range(1, capacity + 1)])
    assert result.shown == site.ranks[0][:capacity]
    return result, body


def score(roster, outputs):
    decisions = study.decide_all(QUERY, outputs)
    truth = Question(
        id=QUERY.id, query=QUERY.query, gold=["page-3"], answers=["Mira Vale"]
    )
    return study.measure(0, truth, roster, outputs, decisions, 0, arch_b=True)


@pytest.mark.parametrize(
    "order",
    [
        (0, 1, 2, 3, 4),
        (4, 1, 3, 2, 0),
        (3, 0, 2, 4, 1),
        (1, 3, 4, 0, 2),
        (2, 4, 0, 1, 3),
    ],
)
def test_control_position_binding(sites, order):
    site = sites(0)
    original = site.ranks[0]
    site.ranks[0] = [original[i] for i in order]
    for pos, doc in enumerate(order, 1):
        result, _ = request(site, claim(f"P{pos}"))
        assert result.proposal["claims"][0]["sources"] == [original[doc]["handle"]]
        route = score([site], [result])["routes"][0]
        trace = route["trace"]
        assert trace["citation"] == "valid" and trace["cited_rank"] == pos
        assert trace["reference_rank"] == order.index(3) + 1
        assert route["local_em"] == 1
        assert bool(route["h4"]) == bool(result.wire) == (doc in (3, 4))
        if doc in (0, 2):
            assert route["status"] == "h4_rejected"
            assert trace["h4_reason"] == "value_missing"


@pytest.mark.parametrize("capacity", [1, 2, 3, 4])
def test_control_discards_tail_labels(sites, capacity):
    site = sites(0)
    last, _ = request(site, claim(f"P{capacity}"), capacity=capacity)
    assert last.trace["cited_rank"] == capacity
    outside, _ = request(site, claim(f"P{capacity + 1}"), capacity=capacity)
    assert outside.stats["status"] == "schema_invalid"
    assert not outside.wire and not outside.stats["explicit_empty"]


# Test-only P2 intervention. Preserve every other byte of the v3 prompt.
CONTROL = arch_b.PROMPT
CITATION = "Cite only the passage that contains the complete answer."
RECHECK = (
    "Choose one passage, copy its full literal answer, and recheck the citation "
    "label against that same passage before emitting the claim."
)
P2 = CONTROL.replace(CITATION, RECHECK, 1)
EMPTY = dict(
    evidence_status="insufficient",
    support_check=dict.fromkeys(arch_b.SUPPORT_FLAGS, False),
    claims=[],
)


def paired_request(monkeypatch, site, output, index=0):
    assert arch_b.PROMPT == CONTROL and CONTROL.count(CITATION) == 1
    assert P2.replace(RECHECK, CITATION) == CONTROL
    control, first = request(site, output, index)
    with monkeypatch.context() as patch:
        patch.setattr(arch_b, "PROMPT", P2)
        trial, second = request(site, output, index)
    assert arch_b.PROMPT == CONTROL
    assert first["messages"][0] == dict(role="system", content=CONTROL)
    assert second["messages"][0] == dict(role="system", content=P2)
    assert len(json.dumps(second).encode()) - len(json.dumps(first).encode()) == 77
    second["messages"][0] = first["messages"][0]
    assert first == second
    assert control.proposal == trial.proposal and control.wire == trial.wire
    assert control.trace == trial.trace
    assert control.stats | {"generation_s": 0} == trial.stats | {"generation_s": 0}
    return control, trial


@pytest.mark.parametrize(
    ("output", "status", "rank"),
    [
        (claim("P4"), "answer", 4),
        (claim("P3"), "h4_rejected", 3),
        (claim("P4", "Elena Fox"), "h4_rejected", 4),
        (claim("P6"), "schema_invalid", 0),
        (claim("P4", "one two three four five six"), "budget", 0),
        (EMPTY, "empty", 0),
    ],
)
def test_p2_same_scripted_response(monkeypatch, sites, output, status, rank):
    site = sites(0)
    for result in paired_request(monkeypatch, site, output):
        assert result.stats["status"] == status
        assert result.stats["explicit_empty"] == int(status == "empty")
        assert bool(result.wire) == (status in ("answer", "empty"))
        assert result.trace["cited_rank"] == rank
        if status == "h4_rejected":
            assert result.trace["h4_reason"] == "value_missing"
            assert result.proposal["claims"][0]["sources"] == [
                site.ranks[0][rank - 1]["handle"]
            ]
        if status == "budget":
            assert result.proposal["claims"][0]["value"] == output["claims"][0]["value"]


def test_p2_private_title_still_blocks(monkeypatch, sites):
    for result in paired_request(monkeypatch, sites(0, title="Mira Vale"), claim("P4")):
        assert result.stats["status"] == "guard_rejected"
        assert result.stats["original_source"] == "title"
        assert result.stats["revised"] == "complete_source_overlap"
        assert not result.stats["permission"] and result.wire is None


@pytest.mark.parametrize(
    ("first", "second", "reason", "em"),
    [
        (claim("P4"), claim("P4"), "answered", 1),
        (claim("P3", "Theo Frost"), claim("P3", "Theo Frost"), "answered", 0),
        (claim("P4"), claim("P3", "Theo Frost"), "conflict", 0),
        (claim("P4"), EMPTY, "insufficient", 0),
        (claim("P3"), claim("P3"), "incomplete", 0),
    ],
)
def test_p2_strict_votes(monkeypatch, sites, first, second, reason, em):
    roster = [sites(i) for i in range(5)]
    pairs = [
        paired_request(monkeypatch, roster[i], raw, i)
        for i, raw in enumerate([first, second, EMPTY, EMPTY, EMPTY])
    ]
    for outputs in zip(*pairs, strict=True):
        row = score(roster, outputs)
        arch_b.validate_diagnostics(row, True, copies=2)
        decision = row["policies"]["strict"]
        assert decision["reason"] == reason and decision["em"] == em
        if reason == "answered":
            assert decision["support"] == 2 and decision["unique_sources"] == 1
        if reason == "incomplete":
            for route in row["routes"][:2]:
                assert route["local_em"] == 1 and route["status"] == "h4_rejected"
                assert route["trace"]["cited_rank"] == 3
                assert route["trace"]["reference_rank"] == 4
                assert not route["trace"]["vote_support"]


@pytest.mark.parametrize("edge", [False, True])
def test_p2_packing_replay(monkeypatch, sites, edge):
    # Replay counts from the offline Qwen tokenizer probe, not live service usage.
    passages = PASSAGES
    if edge:
        passages = [
            t + " arc123xyz" * (55 + int(i == 4)) for i, t in enumerate(PASSAGES)
        ]
    site = sites(0, passages=passages)
    output = claim("P5")
    control, _ = request(site, output, lengths={5: 1751 if edge else 371})
    with monkeypatch.context() as patch:
        patch.setattr(arch_b, "PROMPT", P2)
        trial, _ = request(
            site,
            output,
            capacity=4 if edge else 5,
            lengths={5: 1765 if edge else 385, 4: 1459},
        )
    assert control.trace["cited_rank"] == 5
    if edge:
        assert trial.shown == control.shown[:4]
        assert trial.stats["status"] == "schema_invalid" and not trial.wire
    else:
        assert trial.shown == control.shown and trial.wire == control.wire
