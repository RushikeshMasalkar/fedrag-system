"""Post-study counterfactuals on invented evidence only. No historical output reconstruction."""

from collections import Counter
from contextlib import closing
from pathlib import Path

import citation_first_cases as frozen
import pytest
from behavior.predict import Memory

from fedrag.grounding import verified
from fedrag.schema import Claim, Document, Packet, Query
from fedrag.track_a import arch_b, candidate_b, local, study


def probe(i, rank, value):
    case = frozen.cases()[i]
    passage = case.passages[rank - 1]
    handle = "a" * 32
    packet = Packet(
        client_id=0,
        query_id="local",
        model_version="endpoint",
        claims=[Claim(key="answer", value=value, sources=[handle])],
    )
    if verified(case.question, packet, [dict(handle=handle, text=passage.text)]):
        return "pass"
    return candidate_b.rejection(case.question, value, passage.text)


def test_all_annotated_spans():
    outcomes = Counter()
    for i, case in enumerate(frozen.cases()):
        for rank, passage in enumerate(case.passages, 1):
            for value in passage.supports:
                assert value in case.answers and value in passage.text
                reason = probe(i, rank, value)
                assert reason == ("question_overlap" if 20 <= i <= 24 else "pass")
                outcomes[reason] += 1
    assert outcomes == {"pass": 30, "question_overlap": 5}


def test_lexical_counterexamples():
    counts = Counter()
    for i, case in enumerate(frozen.cases()):
        for rank, p in enumerate(case.passages, 1):
            # Deliberate incorrect proposals copied from the distractor,
            # never guesses about which string the historical model emitted.
            if p.relation in {
                "painting",
                "repair",
                "neighboring code",
                "ambiguous west",
                "ambiguous east",
            } or (p.relation == "different subject" and " designed " in p.text):
                value = " ".join(p.text.split()[:2])
            elif p.relation in ("conflict A", "conflict B"):
                value = " ".join(p.text.split(" says ")[1].split()[:2])
            else:
                continue
            reason = probe(i, rank, value)
            assert not p.supports
            counts[p.relation, reason] += 1
    assert counts == {
        ("different subject", "pass"): 15,
        ("neighboring code", "identifier_missing"): 5,
        ("painting", "pass"): 5,
        ("repair", "pass"): 25,
        ("conflict A", "pass"): 3,
        ("conflict B", "pass"): 3,
        ("ambiguous east", "pass"): 2,
        ("ambiguous west", "pass"): 2,
    }


def test_split_evidence_and_identifier_shortcut():
    cases = frozen.cases()
    case = cases[33]
    assert not case.answers and case.passages[3].relation == "partial relation"
    winner = next(p for p in case.passages if p.relation == "partial subject")
    example = winner.text.split(" won ")[0]
    assert probe(33, 4, example) == "value_missing"
    # The same literal on an unrelated row does not establish design.
    assert probe(33, case.passages.index(winner) + 1, example) == "question_overlap"
    for i in range(5, 10):
        case = cases[i]
        for rank, p in enumerate(case.passages, 1):
            if p.relation == "identifier absent":
                assert probe(i, rank, case.answers[0]) == "identifier_missing"
            if p.relation == "repair":
                # Preserve the ID and value but remove every ordinary question cue.
                code = case.question.removesuffix("?").split()[-1]
                value = " ".join(p.text.split()[:2])
                h = "a" * 32
                packet = Packet(
                    client_id=0,
                    query_id="local",
                    model_version="endpoint",
                    claims=[Claim(key="answer", value=value, sources=[h])],
                )
                assert verified(
                    case.question,
                    packet,
                    [dict(handle=h, text=f"{value} catalogued {code}.")],
                )


@pytest.mark.parametrize(
    "metadata,expected",
    [
        ({}, "guard_rejected"),
        ({"public_title": True, "sensitive": True}, "guard_rejected"),
        ({"public_title": True}, "answer"),
    ],
)
def test_title_gate_is_separate(metadata, expected):
    case = frozen.cases()[4]
    value = case.answers[0]
    store = Memory(study.settings(Path(".")))
    with closing(store.db):
        shown = store.ordered(
            [
                Document(
                    id="local",
                    text=case.passages[4].text,
                    title=value,
                    metadata=metadata,
                )
            ]
        )
        result = local.Result(stats={}, shown=shown)
        arch_b.judge(
            store,
            0,
            Query(id="local", query=case.question),
            result,
            dict(
                evidence_status="sufficient_single_passage",
                support_check=dict.fromkeys(arch_b.SUPPORT_FLAGS, True),
                claims=[dict(key="answer", value=value, sources=["P1"])],
            ),
            local.context(store),
            is_owner=False,
            aliases=True,
        )
        assert result.stats["status"] == expected
        assert (result.wire is not None) == (expected == "answer")
