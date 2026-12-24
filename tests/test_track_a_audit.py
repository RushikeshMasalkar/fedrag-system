"""Offline characterization of the pinned development runs. No model or labels in voting."""

import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

import pytest

from fedrag.benchmark import answer_metrics
from fedrag.grounding import verified
from fedrag.schema import Claim, Packet, Query, Question
from fedrag.track_a import local, receipt, seal, study
from fedrag.track_a.verification import check, frame, literal


def proposal(value, site=0):
    return Packet(
        client_id=site,
        query_id="q",
        model_version="endpoint",
        claims=[Claim(key="answer", value=value, sources=[str(site) * 32])]
        if value
        else [],
    )


def screen(question, value, evidence):
    packet = proposal(value)
    h4 = verified(question, packet, [{"handle": "0" * 32, "text": evidence}])
    return h4, check(question, value, [evidence], h4)


@pytest.mark.parametrize(
    "question,value,positive,negative",
    [
        ("Who wrote Aurora?", "Mira", "Mira wrote Aurora.", "Mira edited Aurora."),
        (
            "Where was Mira born?",
            "Oslo",
            "Mira was born in Oslo.",
            "Mira moved to Oslo.",
        ),
        (
            "When was Mira born?",
            "4 May 1980",
            "Mira was born on 4 May 1980.",
            "Lea was born on 4 May 1980.",
        ),
        (
            "What is the length of Atlas?",
            "3.5 km",
            "The length of Atlas is 3.5 km.",
            "The length of Atlas is 13.5 km.",
        ),
        (
            "Who founded Orbit?",
            "Delta Labs",
            "Orbit was founded by Delta Labs.",
            "Orbit founded Delta Labs.",
        ),
    ],
)
def test_relation_branches_reachable(question, value, positive, negative):
    assert screen(question, value, positive)[1] == "supported"
    assert screen(question, value, negative)[1] != "supported"


@pytest.mark.parametrize(
    "question,value,evidence,reason",
    [
        ("Who wrote Aurora?", "Mira", "In 1990, Mira wrote Aurora.", "relation"),
        ("Who wrote No Exit?", "Mira", "Mira wrote No Exit.", "ambiguous"),
        (
            "Where was Mira born?",
            "District 9",
            "Mira was born in District 9.",
            "relation",
        ),
        ("Who wrote Aurora?", "Mira J. Vega", "Mira J. Vega wrote Aurora.", "relation"),
        ("When was Mira born?", "1980", "Mira was born on 4 May 1980.", "relation"),
        (
            "Who founded Orbit?",
            "Delta Labs",
            "Delta Labs, a firm, founded Orbit.",
            "relation",
        ),
        ("How many moons does Vega have?", "3", "Vega has 3 moons.", "relation"),
        (
            "Which city hosts Orbit?",
            "Oslo",
            "Oslo hosts Orbit, a city festival.",
            "relation",
        ),
        (
            "What is the length of Atlas?",
            "3 500 m",
            "The length of Atlas is 3,500 m.",
            "nonliteral",
        ),
        (
            "What color is the redwood badge?",
            "red",
            "The redwood badge color is red.",
            "relation",
        ),
    ],
)
def test_characterize_valid_evidence_lost_by_v1(question, value, evidence, reason):
    # These are frozen observations, not desired behavior for a future verifier.
    assert screen(question, value, evidence) == (True, reason)


def test_positive_paths_and_same_clause_fallback():
    assert screen("Who wrote Aurora?", "Mira", "Mira authored Aurora.") == (
        False,
        "supported",
    )
    assert frame("Which city hosts Orbit?", "oslo city hosts orbit.", "Oslo") is None
    assert screen("Which city hosts Orbit?", "Oslo", "Oslo city hosts Orbit.") == (
        True,
        "supported",
    )
    assert screen(
        "Which city hosts Orbit?", "Oslo", "Oslo city hosts Atlas. Rome hosts Orbit."
    ) == (True, "relation")
    assert (
        check(
            "Who wrote Aurora?",
            "Mira",
            ["Mira wrote Aurora.", "Mira edited Aurora."],
            True,
        )
        == "relation"
    )
    assert (
        screen("Who wrote Aurora?", "Mira", "Mira did not write Aurora.")[1]
        == "relation"
    )


def test_v1_does_not_bind_numeric_boundary_to_relation_occurrence():
    q = "What is the length of Atlas?"
    text = "The length of Atlas is 3.5 km, above 3 km."
    assert not literal("3", "3.5 km")
    # A second occurrence passes literal(), then frame() accepts the decimal prefix.
    assert screen(q, "3", text) == (True, "supported")
    assert screen(q, "3", "The length of Atlas is 3.5 km.")[1] == "nonliteral"


def test_local_hits_cannot_identify_a_vote():
    # Same two correct local flags, different strict outcomes. Only approved wires vote.
    q = Query(id="q", query="What was the value?")
    truth = Question(id="q", query=q.query, answers=["3.50", "350"])
    for answers, delivered in [(["3.50", "3.50"], True), (["3.50", "350"], False)]:
        outputs = []
        for i, value in enumerate([*answers, "", "", ""]):
            packet = proposal(value, i)
            wire = (
                local.Envelope(protocol="clean-claims.v1", packet=packet)
                .model_dump_json()
                .encode()
            )
            outputs.append(local.Result({}, [], wire=wire))
        strict = study.decide_all(q, outputs)["strict"]
        assert all(answer_metrics(truth, x)["em"] for x in answers)
        assert bool(strict["answer"]) == delivered
        assert bool(strict["conflicts"]) != delivered
        if delivered:
            assert strict["answer"] == "3.50"
            assert answer_metrics(truth, strict["comparison_key"])["em"] == 0
        assert not study.decide_all(q, outputs[:-1])


def h4_bounds(rows):
    """Use status flags for availability. Read local EM only after eligibility."""
    complete, quorum, paired, possible = [], [], [], []
    for row in rows:
        rs = row["routes"]
        assert [r["site"] for r in rs] == list(range(5))
        approved = [
            r
            for r in rs
            if r.get("h4") == 1
            and r["revised"] == "approved"
            and r["permission"]
            and r["ownership"]
        ]
        if len(approved) + sum(r["status"] == "empty" for r in rs) != 5:
            continue
        i = row["question"]
        complete.append(i)
        if len(approved) < 2:
            continue
        quorum.append(i)
        correct = sum(r["local_em"] for r in approved)
        if correct >= 2:
            paired.append(i)
        if correct:
            possible.append(i)
    return complete, quorum, paired, possible


def test_registered_development_recount():
    # Never open other receipts. Check only these two immutable development checkpoints.
    expected = {
        receipt.ORIGINAL: receipt.CHECKPOINT,
        "4766d003dfee54a87217f9771e715d206e1b039704778e32276e1fe84bd17e0f": "ed67534da454e647289d7e0df76a1459428bc40819966df6bbddd082f1a4d154",
    }
    folder = Path("local_data/track_a")
    if not all((folder / (name + ".zip")).is_file() for name in expected):
        pytest.skip("requires both private development receipts")
    outcomes = []
    for name, digest in expected.items():
        with ZipFile(folder / (name + ".zip")) as z:
            state = json.loads(z.read("checkpoint.json"))
        assert seal(state) == digest and seal(state["candidate"]) == name
        assert (
            state["mode"] == "development"
            and seal(state["dataset"]) == receipt.MANIFEST
        )
        assert sum(s["checks"] for s in state["sessions"].values()) == 6
        for key, assignment in receipt.ASSIGNMENTS.items():
            job = state["jobs"][key]
            assert job["finished"] and job["audit"]["assignment"] == assignment
            rows = job["rows"]
            assert [r["question"] for r in rows] == list(range(20))
            routes = [r for row in rows for r in row["routes"]]
            assert sum(r["calls"] for r in routes) == 100
            owners = sum(r["available"] for r in routes)
            assert (
                owners
                == sum(0 < r["rank"] <= 5 for r in routes)
                == (20 if key == "A1-42" else 40)
            )
            complete, quorum, paired, possible = h4_bounds(rows)
            checked = [r for r in routes if "h4" in r]
            approved = [r for r in checked if r["h4"]]
            strict = [r["policies"]["strict"] for r in rows]
            assert all(
                bool(r["policies"]["strict"]["complete"])
                == all(x["status"] in ("empty", "answer") for x in r["routes"])
                for r in rows
            )
            outcomes.append(
                (
                    tuple(
                        sum(d[k] for d in strict)
                        for k in ("complete", "answered", "em")
                    ),
                    (
                        len(checked),
                        len(approved),
                        sum(r["citation_proxy"] for r in checked),
                        sum(r["citation_proxy"] for r in approved),
                    ),
                    (len(complete), len(quorum), len(paired)),
                )
            )
            if name != receipt.ORIGINAL:
                assert all(r["extractive"] == 0 for r in checked)
                assert Counter(r["verification"] for r in checked) == dict(
                    relation=14 if key == "A1-42" else 31,
                    ambiguous=1 if key == "A1-42" else 2,
                    nonliteral=1,
                )
                if key == "A2-42":
                    assert paired == possible == [2, 3, 4, 9, 10, 14, 15, 17, 19]
                    assert set(range(20)) - set(complete) == {6, 7, 8, 11}
    assert outcomes == [
        ((11, 0, 0), (20, 14, 10, 8), (11, 3, 0)),
        ((11, 8, 7), (33, 25, 22, 17), (11, 9, 8)),
        ((3, 0, 0), (16, 14, 9, 8), (16, 1, 0)),
        ((2, 0, 0), (34, 30, 22, 19), (16, 13, 9)),
    ]


def test_thousands_separator_changes_h4_tokens():
    assert screen(
        "What is the length of Atlas?", "3500 m", "The length of Atlas is 3,500 m."
    ) == (False, "nonliteral")
