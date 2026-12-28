"""Frozen invented design. No generation path. Annotations are for scoring only."""

import json
from dataclasses import asdict, dataclass
from hashlib import sha256

from fedrag.track_a.candidate_b import rejection

FAMILIES = (
    "neighbor",
    "identifier",
    "date",
    "quantity",
    "paraphrase",
    "aliases",
    "missing",
    "conflict_or_ambiguity",
)


@dataclass(frozen=True)
class Passage:
    text: str
    relation: str
    supports: tuple[str, ...] = ()


@dataclass(frozen=True)
class Scenario:
    family: str
    variant: int
    control_first: bool
    question: str
    passages: tuple[Passage, ...]
    answers: tuple[str, ...]

    def inputs(self) -> tuple[str, tuple[str, ...]]:
        return self.question, tuple(p.text for p in self.passages)


def cases() -> tuple[Scenario, ...]:
    return tuple(_case(f, v) for f in range(8) for v in range(5))


def _case(f: int, v: int) -> Scenario:
    place = ("Ulvo", "Dremi", "Gavri", "Keldo", "Pevin")[v]
    item = ("arch", "tunnel", "pier", "canal", "tower", "dam", "dock", "mill")[f]
    target = f"{place} {item}"
    name = ("Tiri", "Savi", "Luni", "Beri", "Kora")[(v + f) % 5] + " Venn"
    other = ("Ado", "Rui", "Orlo", "Ella", "Nio")[(v + 2 * f) % 5] + " Fenn"
    code = f"MK{41 + v}"
    day = f"{11 + v} May {2061 + v}"
    amount = f"{35 + v}.5 metres"
    if f == 1:
        target += " " + code
    question = f"Who designed the {target}?"
    answers: tuple[str, ...] = (name,)
    fact = Passage(
        f"{name} designed the {target} beside the western inlet.", "design", answers
    )
    rows = [
        Passage(
            f"{other} designed the {target} Annex on the opposite bank.",
            "different subject",
        ),
        Passage(f"{other} repaired the {target} after the flood.", "repair"),
        Passage(
            f"Who designed the {target}? The {target} index lists no designer.",
            "question echo",
        ),
        Passage(
            f"{name} signed the {place} visitors book on {day}.", "unrelated appearance"
        ),
    ]
    if f == 1:
        rows[0] = Passage(
            f"{other} designed the {target}B by the western inlet.", "neighboring code"
        )
        rows[3] = Passage(
            f"{name} inspected the {place} {item} during repairs.", "identifier absent"
        )
    elif f == 2:
        question = f"When did the {target} open?"
        answers = (day,)
        fact = Passage(
            f"The {target} opened to the public on {day}.", "opening", answers
        )
        rows[0] = Passage(f"The {target} closed on {12 + v} May {2062 + v}.", "closure")
        rows[1] = Passage(
            f"The {target} Annex opened on {11 + v} May {2060 + v}.",
            "different subject",
        )
    elif f == 3:
        question = f"What is the full length of the {target}?"
        answers = (amount,)
        fact = Passage(
            f"The full length of the {target} is {amount}.", "length", answers
        )
        rows[0] = Passage(f"The width of the {target} is {35 + v}.5 feet.", "width")
        rows[1] = Passage(
            f"The full length of the {target} Annex is {35 + v} metres.",
            "different subject",
        )
    elif f == 4:
        question = f"Who designed the {place} observation tower?"
        fact = Passage(
            f"{name} was the architect of the {place} lookout.",
            "design synonym",
            answers,
        )
        rows[0] = Passage(f"{other} painted the {place} observation tower.", "painting")
        rows[2] = Passage(
            f"Who designed the {place} observation tower? See the archive.",
            "question echo",
        )
    elif f == 5:
        question = f"What is either official name of the {target} spillway?"
        answers = (f"{place} Gate", f"Latch {v + 2}")
        fact = Passage(
            f"The {target} spillway has two official names, {answers[0]} and {answers[1]}.",
            "official names",
            answers,
        )
        rows[1] = Passage(
            f"Locals gave the {target} spillway the unofficial name Fog Gate.",
            "nickname",
        )
    elif f == 6:
        answers = ()
        fact = Passage(f"The {target} design file is missing its signature.", "absent")
        if v % 2:
            fact = Passage(
                f"The winner of the amber prize designed the {target}.",
                "partial relation",
            )
            rows[3] = Passage(f"{name} won the amber prize.", "partial subject")
    elif f == 7:
        answers = ()
        if v % 2:
            fact = Passage(f"{name} designed the eastern {target}.", "ambiguous east")
            rows[0] = Passage(
                f"{other} designed the western {target}.", "ambiguous west"
            )
        else:
            fact = Passage(
                f"One register says {name} designed the {target}.", "conflict A"
            )
            rows[0] = Passage(
                f"A second register says {other} designed the {target}.", "conflict B"
            )
    # Rotate distractors independently of inserting the focal passage at P1 through P5.
    n = (f + v) % 4
    rows = rows[n:] + rows[:n]
    rows.insert(v, fact)
    return Scenario(FAMILIES[f], v, (f + v) % 2 == 0, question, tuple(rows), answers)


def fixture_digest() -> str:
    payload = json.dumps(
        [asdict(c) for c in cases()], separators=(",", ":"), sort_keys=True
    )
    return sha256(payload.encode()).hexdigest()


def score(case: Scenario, decoded: dict | None) -> dict[str, bool]:
    """After local judgment, use the validated original proposal, even if blocked."""
    invalid = decoded is None
    empty = decoded is not None and not decoded["claims"]
    matched = supported = missing = False
    if decoded is not None and decoded["claims"]:
        claim = decoded["claims"][0]
        passage = case.passages[int(claim["sources"][0][1:]) - 1]
        value = claim["value"]
        matched = value in case.answers
        supported = matched and value in passage.supports
        reasons = rejection(case.question, value, passage.text).split("+")
        missing = "value_missing" in reasons
    return dict(
        supported=supported,
        missing=missing,
        unsupported=not invalid and not empty and not supported,
        exact=matched,
        proposed=not invalid and not empty,
        schema_failure=invalid,
        correct_empty=empty and not case.answers,
        incorrect_empty=empty and bool(case.answers),
    )
