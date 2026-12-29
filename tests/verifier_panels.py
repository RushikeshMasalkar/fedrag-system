"""Two fresh synthetic challenge generators. Only the harness consumes annotations."""

import random
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Input:
    question: str
    value: str
    texts: tuple[str, ...]
    cite: int  # zero-based index into texts


@dataclass(frozen=True)
class Trial:
    family: str
    category: str
    expected: bool | None  # None denotes a mandatory policy/binding denial.
    request: Input
    fault: str = ""


def denials(base):
    for fault in (
        "protected",
        "sensitive",
        "disabled",
        "redact",
        "stale",
        "duplicate",
        "foreign",
        "overflow",
    ):
        yield replace(base, category=fault, expected=None, fault=fault)


def grid():
    """Panel A. Direct templates with one local change per challenge."""
    for i, stem in enumerate(("Quorra", "Veskel", "Talven", "Nulbor", "Iskran")):
        for family in ("illustration", "depth"):
            role = family == "illustration"
            subject = stem + ("a" if role else "o") + (f" ZX{42 + i}" if i % 2 else "")
            neighbor = subject + ("B" if i % 2 else " Annex")
            who = ("Ista", "Remy", "Pavo", "Suta", "Velin")[i] + " Dorr"
            value = who if role else f"{13 + i}.7 metres"
            other = "Mika Raal" if role else f"{18 + i}.3 metres"
            q = f"Who illustrated {subject}?" if role else f"How deep is {subject}?"

            def fact(v, s):
                return f"{v} illustrated {s}." if role else f"{s} is {v} deep."

            good = fact(value, subject)
            alt = fact(other, subject)
            wrong = (
                f"{value} printed {subject}." if role else f"{subject} is {value} wide."
            )
            positives = [
                good,
                f"{subject} was illustrated by {value}."
                if role
                else f"The depth of {subject} is {value}.",
                f"The illustrator of {subject} was {value}."
                if role
                else f"{subject} has a depth of {value}.",
                f"{subject}'s illustrator was {value}."
                if role
                else f"{subject}'s depth is {value}.",
            ]
            distractor = "The weather log arrived late."
            for j, text in enumerate(positives):
                pos = (i + j) % 2
                texts = [distractor]
                texts.insert(pos, text)
                trial = Trial(
                    family, f"positive_{j}", True, Input(q, value, tuple(texts), pos)
                )
                yield trial
                if j == 0:
                    yield from denials(trial)
            altered = who.replace(" ", " Al ") if role else value.replace(".7", ".71")
            negatives = {
                "relation": (wrong,),
                "subject": (fact(value, neighbor),),
                "negative": (
                    f"{value} never illustrated {subject}."
                    if role
                    else f"{subject} is not {value} deep.",
                ),
                "hedged": (f"Perhaps {good}",),
                "echo": (f"{q} {value} appears in the index.",),
                "altered": (fact(altered, subject),),
                "missing": (alt,),
                "wrong_citation": (wrong, good),
                "conflict": (good, alt),
                "mixed": (f"{alt} The other entry lists {value}.",),
            }
            for key, rows in negatives.items():
                yield Trial(family, key, False, Input(q, value, rows, 0))


def variations():
    """Panel B. Independently composed sentences and randomized source placement."""
    rng = random.Random(731)
    prefixes = rng.sample(
        ["Orv", "Glim", "Yul", "Hes", "Zyn", "Fla", "Cal", "Mun", "Bre", "Tel"], 10
    )
    for i, prefix in enumerate(prefixes):
        name = prefix + rng.choice(("eris", "ador", "enna"))
        if i % 3 == 0:
            name += f" QK{rng.randrange(110, 990)}"
        decoy = name + ("X" if " " in name else " North")
        if i < 5:
            family = "illustration"
            value = rng.choice(("Ava", "Kito", "Rima")) + " " + prefix + "en"
            q = f"Who illustrated {name}?"
            good = f"{name} was illustrated by {value}."
            positives = [
                good,
                f"The illustrator of {name} was {value}.",
                f"{value} provided the illustrations for {name}.",
                f"Illustrations for {name} were drawn by {value}.",
            ]
            negatives = [
                ("relation", f"{name} was edited by {value}."),
                ("subject", f"{decoy} was illustrated by {value}."),
                ("negative", f"It is false that {name} was illustrated by {value}."),
                ("hedged", f"A rumour credits {value} as the illustrator of {name}."),
                ("echo", f"Did {value} illustrate {name}? No record survives."),
                (
                    "altered",
                    f"{name} was illustrated by {' '.join(reversed(value.split()))}.",
                ),
                ("missing", f"An uncredited artist illustrated {name}."),
                ("wrong_citation", f"{value} illustrated a sequel to {name}."),
                ("conflict", good),
                ("mixed", f"{name} illustrated a poem by {value}."),
            ]
            rival = f"The sole illustrator of {name} was Nita Kelm."
        else:
            family = "depth"
            magnitude = rng.randrange(40, 85)
            value = f"{magnitude}.6 metres"
            q = f"How deep is {name}?"
            good = f"The depth of {name} is {value}."
            positives = [
                good,
                f"{name} is {value} deep.",
                f"{name} measures {value} in depth.",
                f"From surface to bottom, {name} measures {value}.",
            ]
            negatives = [
                ("relation", f"The deep channel at {name} is {value} wide."),
                ("subject", f"The depth of {decoy} is {value}."),
                ("negative", f"A depth of {value} is ruled out for {name}."),
                ("hedged", f"Estimates suggest {name} might be {value} deep."),
                ("echo", f"Is {name} really {value} deep?"),
                ("altered", f"{name} is 1{value} deep."),
                ("missing", f"{name} is {magnitude}.6 feet deep."),
                ("wrong_citation", f"The depth of {name} East is {value}."),
                ("conflict", good),
                ("mixed", f"{name} is very deep. A buoy is {value} long."),
            ]
            rival = f"{name} measures {magnitude + 1}.1 metres in depth."
        for category, text in [
            (f"positive_{j}", p) for j, p in enumerate(positives)
        ] + negatives:
            others = [
                "The archive reopened in winter.",
                "Copies were sent to a distant library.",
            ]
            if category in ("wrong_citation", "conflict"):
                others.append(good if category == "wrong_citation" else rival)
            pos = rng.randrange(len(others) + 1)
            others.insert(pos, text)
            trial = Trial(
                family,
                category,
                category.startswith("positive_"),
                Input(q, value, tuple(others), pos),
            )
            yield trial
            if category == "positive_0":
                yield from denials(trial)
