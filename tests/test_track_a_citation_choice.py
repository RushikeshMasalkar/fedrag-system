"""Synthetic citation choices through v3 and v4 requests, local checks and scorer."""

import json
from collections import Counter
from contextlib import ExitStack
from copy import deepcopy

import httpx
import pytest
from lexical_probe import lexical_category, probe

from fedrag import grounding
from fedrag.retrieval import Store
from fedrag.schema import Document, Query, Question, Settings
from fedrag.track_a import arch_b, candidate_b, local, metrics, study

QUERY = Query(id="q0", query="Who designed the lunar beacon?")
FACT = "The lunar beacon was designed by Mira Vale in a coastal workshop."
DISTRACTOR = "The lunar beacon was designed by Theo Frost in the northern workshop."
PASSAGES = [DISTRACTOR, "The lighthouse was painted green.", DISTRACTOR, FACT, FACT]


@pytest.fixture
def sites(tmp_path):
    with ExitStack() as stack:

        def build(index, title="Beacon history", passages=PASSAGES, *, public=False):
            store = Store(tmp_path / str(index), Settings(disclose=True))
            stack.callback(store.db.close)
            store.ingest(
                [
                    Document(
                        id=str(j),
                        title=title if j == 3 else f"Record {j}",
                        text=text,
                        metadata={"public_title": public} if j == 3 else {},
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


def request(site, output, index=0, *, capacity=5, lengths=None, query=QUERY):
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
                    dict(
                        finish_reason="stop",
                        message=dict(
                            content=output
                            if isinstance(output, str)
                            else json.dumps(output)
                        ),
                    )
                ],
            ),
        )

    with httpx.Client(
        transport=httpx.MockTransport(respond), base_url="http://localhost/v1"
    ) as api:
        result = local.infer(
            api,
            query,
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
            question=query.query,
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
def test_v4_position_binding(sites, order):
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
def test_v4_discards_tail_labels(sites, capacity):
    site = sites(0)
    last, _ = request(site, claim(f"P{capacity}"), capacity=capacity)
    assert last.trace["cited_rank"] == capacity
    outside, _ = request(site, claim(f"P{capacity + 1}"), capacity=capacity)
    assert outside.stats["status"] == "schema_invalid"
    assert not outside.wire and not outside.stats["explicit_empty"]


CITATION = "Cite only the passage that contains the complete answer."
RECHECK = "Cite the supporting passage and recheck its label."
CONTROL = arch_b.PROMPT.replace(RECHECK, CITATION, 1)
PROTOTYPE = (
    "Choose one passage, copy its full literal answer, and recheck the citation "
    "label against that same passage before emitting the claim."
)
EMPTY = dict(
    evidence_status="insufficient",
    support_check=dict.fromkeys(arch_b.SUPPORT_FLAGS, False),
    claims=[],
)


def test_only_citation_sentence_changes():
    # Seal of the measured v3 system prompt, independent of current source hashes.
    assert arch_b.seal(CONTROL) == (
        "b50455462c5e83aa0cb65d1fe2c4681ef19758f8b99378fefcf66d3471833288"
    )
    assert CONTROL.count(CITATION) == 1
    assert CONTROL.replace(CITATION, RECHECK) == arch_b.PROMPT
    assert arch_b.seal([arch_b.model_schema(n) for n in range(1, 6)]) == (
        "4ba6057ae6257d2357a0dd256daab811e2d8946a0f6841f61a71bb86d61f3f31"
    )


def paired_request(monkeypatch, site, output, index=0, **fit):
    with monkeypatch.context() as patch:
        patch.setattr(arch_b, "PROMPT", CONTROL)
        control, first = request(site, output, index, **fit)
    trial, second = request(site, output, index, **fit)
    assert first["messages"][0] == dict(role="system", content=CONTROL)
    assert second["messages"][0] == dict(role="system", content=arch_b.PROMPT)
    assert len(json.dumps(second).encode()) - len(json.dumps(first).encode()) == -6
    assert control.shown == trial.shown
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
        ("", "schema_invalid", 0),
        ("{", "schema_invalid", 0),
        (dict(claim("P4"), evidence_status="insufficient"), "schema_invalid", 0),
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


@pytest.mark.parametrize(
    ("fixture", "lengths", "capacity"),
    [
        ("ordinary", {5: 371}, 5),
        ("unicode", {5: 666}, 5),
        ("repeated", {5: 380}, 5),
        ("edge", {5: 1751}, 5),
        ("limit", {5: 1760}, 5),
        ("over", {5: 1761, 4: 1445}, 4),
        ("long", {5: 2871, 4: 2345, 3: 1819, 2: 1294}, 2),
    ],
)
def test_p2_packing_replay(monkeypatch, sites, fixture, lengths, capacity):
    # Replay equal v3/v4 counts from the local template probe, without model assets.
    passages = PASSAGES.copy()
    if fixture in ("edge", "limit", "over"):
        passages = [
            t + " arc123xyz" * (55 + int(i == 4)) for i, t in enumerate(PASSAGES)
        ]
        if fixture == "limit":
            passages[-1] += " arc123xyz" + " hi" * 4
        elif fixture == "over":
            passages[-1] += " arc123xyz" * 2
    elif fixture == "long":
        passages = [t + " arc123xyz" * 100 for t in PASSAGES]
    elif fixture == "unicode":
        passages = ["北京, café — ऋषि “🚀”?! " + t for t in PASSAGES]
    elif fixture == "repeated":
        passages = [FACT] * 5
    site = sites(0, passages=passages)
    assert [row["text"] for row in site.ranks[0]] == passages
    control, trial = paired_request(
        monkeypatch, site, claim("P5"), capacity=capacity, lengths=lengths
    )
    assert trial.stats["estimated_tokens"] == lengths[capacity]
    if capacity == 5:
        assert control.trace["cited_rank"] == 5
    else:
        assert trial.stats["status"] == "schema_invalid" and not trial.wire
    if fixture == "edge":
        # Retain the earlier, longer feasibility probe as a separate negative case.
        with monkeypatch.context() as patch:
            patch.setattr(arch_b, "PROMPT", CONTROL.replace(CITATION, PROTOTYPE))
            earlier, _ = request(
                site, claim("P5"), capacity=4, lengths={5: 1765, 4: 1459}
            )
        assert earlier.shown == control.shown[:4]
        assert earlier.stats["status"] == "schema_invalid" and not earlier.wire


# All passages, claims and identifiers below are invented.
UNRELATED = "Mira Vale painted the harbor gates during a winter festival."
OTHER = "The solar tower was designed by Mira Vale in a coastal workshop."
RELATION = "Mira Vale photographed the lunar beacon during its dedication."
NUMBERED = Query(id=QUERY.id, query="Who designed the lunar beacon B42?")


@pytest.mark.parametrize(
    ("query", "chosen", "other", "title", "public", "status", "reason", "category"),
    [
        # The same proposed value occurs in another displayed passage.
        (
            QUERY,
            DISTRACTOR,
            FACT,
            "",
            False,
            "h4_rejected",
            "value_missing",
            "elsewhere",
        ),
        # Each passage has at most one relevant question term.
        (
            QUERY,
            UNRELATED,
            OTHER,
            "",
            False,
            "h4_rejected",
            "question_overlap",
            "no_question_match",
        ),
        # The intended page describes the right fact using different wording.
        (
            QUERY,
            "Mira Vale was the architect of the moon signal tower.",
            OTHER,
            "",
            False,
            "h4_rejected",
            "question_overlap",
            "no_question_match",
        ),
        # Value and question overlap are present only in separate rows.
        (
            QUERY,
            DISTRACTOR,
            UNRELATED,
            "",
            False,
            "h4_rejected",
            "value_missing",
            "question_only",
        ),
        # A lexical pass can describe a different relation.
        (QUERY, RELATION, OTHER, "", False, "answer", None, "selected"),
        (
            NUMBERED,
            FACT,
            OTHER,
            "Mira Vale",
            True,
            "guard_rejected",
            "identifier_missing",
            "no_question_match",
        ),
        (QUERY, FACT, OTHER, "Mira Vale", False, "guard_rejected", None, "selected"),
        (QUERY, FACT, OTHER, "", False, "answer", None, "selected"),
    ],
    ids=[
        "elsewhere",
        "no-overlap",
        "right-page-paraphrase",
        "split",
        "wrong-relation",
        "title-id",
        "protected",
        "supported",
    ],
)
def test_post_decision_lexical_matrix(
    sites, monkeypatch, query, chosen, other, title, public, status, reason, category
):
    passages = [other, other, other, chosen, other]
    roster = [sites(i, title or "History", passages, public=public) for i in range(5)]
    checks = []

    def observe(question, packet, rows):
        passed = grounding.verified(question, packet, rows)
        checks.append(passed)
        return passed

    monkeypatch.setattr(local, "verified", observe)
    outputs = [
        request(site, claim("P4") if i < 2 else EMPTY, i, query=query)[0]
        for i, site in enumerate(roster)
    ]
    decisions = study.decide_all(query, outputs)
    fixed = deepcopy((outputs, decisions))
    counts = Counter(lexical_category(query, result) for result in outputs)
    assert counts == {category: 2, "unassessed": 3}
    for result in outputs[:2]:
        checks_for_site = probe(query, result)
        assert checks_for_site.privacy_blocked == bool(title and not public)
        assert checks_for_site.identifiers_together is (
            False if query == NUMBERED else None
        )
        assert checks_for_site.split == (category == "question_only")
    assert fixed == (outputs, decisions)
    # Only issued packets reach H4. Protected titles never reach it.
    assert checks == ([] if title and not public else [category == "selected"] * 2)

    truth = Question(
        id=query.id, query=query.query, gold=["page-3"], answers=["Mira Vale"]
    )
    row = study.measure(0, truth, roster, outputs, decisions, 0, arch_b=True)
    arch_b.validate_diagnostics(row, True, copies=2)
    for result, route in zip(outputs[:2], row["routes"][:2], strict=True):
        assert route["status"] == status
        assert route["trace"]["cited_rank"] == 4
        assert route["trace"]["h4_reason"] == reason
        assert bool(result.wire) == (status == "answer")
        if reason:
            assert candidate_b.rejection(query.query, "Mira Vale", chosen) == reason
        if title:
            assert route["permission"] == int(public) and "h4" not in route
            assert route["revised"] == (
                "title_unsupported" if public else "complete_source_overlap"
            )

    if status != "answer":
        assert row["policies"]["strict"]["reason"] == "incomplete"
        state = dict(
            mode="development",
            kind="fixture",
            dataset=dict(separated=True),
            candidate=dict(spec=dict(version=arch_b.VERSION)),
            sessions={},
            jobs={"A2-42": dict(rows=[row], finished=False)},
            violations=False,
            leaks=False,
            integrity=True,
        )
        failures = metrics.analyze(state, final=False)["decision"]["primary_failures"]
        assert failures == {("verification" if reason else "privacy"): 1}


def test_lexical_pass_can_repeat_one_wrong_page(sites):
    roster = [sites(i) for i in range(5)]
    outputs = [
        request(site, claim("P3", "Theo Frost") if i < 2 else EMPTY, i)[0]
        for i, site in enumerate(roster)
    ]
    row = score(roster, outputs)
    arch_b.validate_diagnostics(row, True, copies=2)
    decision = row["policies"]["strict"]
    assert decision["answered"] and not decision["em"]
    assert decision["support"] == 2 and decision["unique_sources"] == 1
    assert Counter(lexical_category(QUERY, r) for r in outputs) == {
        "selected": 2,
        "unassessed": 3,
    }


def test_probe_excludes_discarded_passages_and_unchecked_claims(sites):
    roster = [sites(i) for i in range(5)]
    scripted = [
        claim("P3"),
        claim("P4"),
        claim("P1", "one two three four five six"),
        EMPTY,
        EMPTY,
    ]
    outputs = [
        request(site, output, i, capacity=3)[0]
        for i, (site, output) in enumerate(zip(roster, scripted, strict=True))
    ]
    assert study.decide_all(QUERY, outputs) == {}
    # Both supporting passages were omitted from this prefix.
    assert Counter(lexical_category(QUERY, result) for result in outputs) == {
        "question_only": 1,
        "unassessed": 4,
    }


@pytest.mark.parametrize(
    ("passages", "selected", "other", "together", "split", "reason"),
    [
        # Both identifiers required on one row even when topic words overlap.
        (
            [FACT, "B42 C17 recorded Mira Vale in the harbor log."],
            False,
            True,
            True,
            False,
            "identifier_missing",
        ),
        (
            [
                "B42 listed Mira Vale at the workshop.",
                "C17 listed Mira Vale at the workshop.",
            ],
            False,
            False,
            False,
            True,
            "identifier_missing",
        ),
        (
            ["B42 listed Mira Vale at the workshop.", FACT],
            False,
            False,
            False,
            False,
            "identifier_missing",
        ),
        (
            ["B42 C17 listed Mira at the workshop.", "Vale worked at the studio."],
            False,
            False,
            True,
            True,
            "value_missing",
        ),
        (
            ["B42 C17 listed Theo Frost at the workshop.", DISTRACTOR],
            False,
            False,
            True,
            False,
            "value_missing",
        ),
        (
            ["B42 C17 listed Mira Vale at the workshop."] * 2,
            True,
            True,
            True,
            False,
            None,
        ),
        (
            ["B42 C17 listed Mira and Vale separately.", DISTRACTOR],
            True,
            False,
            True,
            False,
            None,
        ),
    ],
    ids=[
        "other",
        "split-ids",
        "absent-id",
        "split-value",
        "unsupported",
        "duplicate",
        "noncontiguous",
    ],
)
def test_independent_passages(
    sites, passages, selected, other, together, split, reason
):
    query = Query(id="q0", query="Who designed the lunar beacon B42 C17?")
    roster = [sites(i, passages=passages + [DISTRACTOR] * 3) for i in range(5)]
    outputs = [
        request(site, claim("P1") if i < 2 else EMPTY, i, query=query)[0]
        for i, site in enumerate(roster)
    ]
    decisions = study.decide_all(query, outputs)
    before = deepcopy((outputs, decisions))
    for result in outputs[:2]:
        checks = probe(query, result)
        assert checks.selected == selected and checks.other == other
        assert checks.identifiers_together == checks.question == together
        assert checks.split == split and not checks.privacy_blocked
        assert checks.span_with_question == (
            other or "Mira Vale" in passages[0] and selected
        )
        assert result.trace["h4_reason"] == reason
        assert bool(result.wire) == selected
    assert before == (outputs, decisions)


def test_probe_ignores_invalid_bindings(sites):
    roster = [sites(i) for i in range(5)]
    outputs = [request(s, claim("P4"), i)[0] for i, s in enumerate(roster)]
    decisions = study.decide_all(QUERY, outputs)
    fixed = deepcopy((outputs, decisions))
    for sources in (None, [], ["P4"], ["invalid"], [outputs[1].shown[3]["handle"]]):
        broken = deepcopy(outputs[0])
        broken.proposal["claims"][0]["sources"] = sources
        assert probe(QUERY, broken) is None
    broken = deepcopy(outputs[0])
    broken.shown[1].pop("text")
    assert probe(QUERY, broken) is None
    broken = deepcopy(outputs[0])
    broken.shown[0] = broken.shown[3]
    assert probe(QUERY, broken) is None
    broken = deepcopy(outputs[0])
    broken.trace["cited_rank"] = 2
    assert probe(QUERY, broken) is None
    assert (outputs, decisions) == fixed


def test_probe_result_has_only_transient_flags(sites):
    query = Query(id="q0", query="Who designed the QuerySentinel beacon?")
    value = "AnswerSentinel"
    text = f"{value} designed the QuerySentinel beacon at PassageSentinel."
    roster = [sites(i, "TitleSentinel", [text] * 5) for i in range(5)]
    outputs = [
        request(s, claim("P4", value), i, query=query)[0] for i, s in enumerate(roster)
    ]
    decisions = study.decide_all(query, outputs)
    fixed = deepcopy((outputs, decisions))
    for output in outputs:
        checks = probe(query, output)
        assert checks.selected and checks.other
        assert all(type(flag) is bool or flag is None for flag in checks)
        # Adversarial serialization in memory only. No writer or diagnostic export.
        payload = json.dumps(checks._asdict())
        assert "Sentinel" not in payload
        assert all(row["handle"] not in payload for row in output.shown)
    assert (outputs, decisions) == fixed
