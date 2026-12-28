"""Invented paired rankings and latent facts. No selector or scorer imports."""

import random
from dataclasses import dataclass, replace

SEEDS = (17, 43, 89)
FAMILIES = (
    "Deep identifier",
    "Separate identifiers",
    "Joint identifiers",
    "Deep fact",
    "Sufficient front",
    "Paraphrase",
    "Word repetition",
    "Wrong relation",
    "Neighboring code",
    "Split fact",
    "Duplicate page",
    "Different ranks",
    "Both deep",
    "One usable owner",
    "No support",
    "Near limit",
    "Long promotion",
    "Protected title",
    "Unicode dates",
    "Sparse query",
)


@dataclass(frozen=True)
class Fact:
    subject: str
    relation: str
    value: str


@dataclass(frozen=True)
class Passage:
    text: str
    page: str
    fact: Fact | None = None
    decoy: bool = False
    protected: bool = False


@dataclass(frozen=True)
class Pair:
    family: int
    seed: int
    variant: int
    query: str
    truth: Fact
    owners: tuple[tuple[Passage, ...], tuple[Passage, ...]]


def _case(family, seed, variant):
    serial = (SEEDS.index(seed) * 20 + family - 1) * 5 + variant
    rng = random.Random(seed * 10000 + serial)
    name = "Z" + chr(97 + serial // 26) + chr(97 + serial % 26) + "ora"
    kind, synonym = (
        ("beacon", "signal tower"),
        ("bridge", "crossing"),
        ("observatory", "sky station"),
        ("aqueduct", "water channel"),
        ("theater", "playhouse"),
    )[variant]
    builder = rng.choice(["Neri", "Aven", "Oska", "Tavi", "Rima"]) + " Kel"
    code, edition = f"V{serial + 110}", f"R{variant + 1}"
    subject = f"{name} {kind}"
    if family in (1, 9):
        subject += f" {code}"
    if family in (2, 3):
        subject += f" {code} {edition}"
    if family == 19:
        subject = f"Île-{name} {kind} on {2030 + variant}-03-06"
    truth = Fact(subject, "designed", builder)
    query = f"Who designed the {subject}?"
    if family == 20:
        query = "Who?" if variant % 2 == 0 else f"Who is {name}?"
        truth = Fact(name, "occupation", "glass engraver")

    def owner(side):
        # Candidate positions below are zero-based. Both stores share the target page.
        ranks = [
            Passage(
                rng.choice(
                    (
                        f"Journal {j} describes coastal paths near river {rng.randrange(100)}.",
                        f"An inventory lists the workshops on lane {j} by the docks.",
                        f"Ledger {j} records deliveries of kiln bricks to the town hall.",
                    )
                ),
                f"journal-{side}-{j}",
            )
            for j in range(10)
        ]
        deep = 5 + (variant + 2 * side) % 5
        front = rng.randrange(5)
        fact = Passage(
            f"{builder} designed the {subject} beside the tidal flats.",
            "archive",
            truth,
        )
        paraphrase = Passage(
            f"{builder} was the architect of the {name} {synonym}.", "archive", truth
        )
        wrong = Passage(
            f"Sela Nor repaired the {subject} after a winter storm.",
            "maintenance",
            Fact(subject, "repaired", "Sela Nor"),
            True,
        )
        echo = Passage(
            f"Who designed the {subject}? The {subject} design is still debated.",
            "index",
            decoy=True,
        )
        neighbor = Passage(
            f"Tola Ver designed the {name} {kind} {code}X in another district.",
            "neighbor",
            Fact(f"{name} {kind} {code}X", "designed", "Tola Ver"),
            True,
        )

        def lengthen(row, n):
            return replace(row, text=row.text + " flint-on-river" * n)

        if family == 1:
            ranks[front], ranks[deep] = neighbor, fact
        elif family == 2:
            ranks[front] = Passage(
                f"{builder} designed the {name} {kind} {code} in an unspecified edition.",
                "archive",
                decoy=True,
            )
            ranks[deep] = Passage(
                f"Edition {edition} lists changes to an unnamed structure.", "catalog"
            )
        elif family == 3:
            ranks[0] = Passage(f"The old catalog lists only {code}.", "catalog")
            ranks[1] = Passage(f"An unrelated permit is marked {edition}.", "permit")
            ranks[2 if variant == 0 else deep] = fact
            if variant % 2:
                ranks[4] = wrong
        elif family == 4:
            ranks[deep] = fact
            for j in range(variant):
                ranks[j] = replace(wrong, page=f"repair-{j}")
        elif family == 5:
            ranks[front], ranks[deep] = fact, wrong
            if variant % 2:
                ranks[7] = replace(fact, page="independent")
        elif family == 6:
            ranks[front] = paraphrase
            ranks[deep] = wrong
            if variant % 2:
                ranks[8] = echo
        elif family == 7:
            ranks[4] = paraphrase
            ranks[deep] = echo
            if variant in (1, 3):
                ranks[0] = fact
        elif family == 8:
            ranks[3 + side] = paraphrase
            ranks[5], ranks[8] = wrong, echo
            if variant == 4:
                ranks[7] = replace(fact, page="independent")
        elif family == 9:
            ranks[0], ranks[1], ranks[deep] = neighbor, neighbor, fact
            if variant % 2:
                ranks[3] = wrong
        elif family == 10:
            ranks[front] = Passage(
                f"The {subject} was designed by the winner of the cobalt contest.",
                "brief",
                decoy=True,
            )
            ranks[deep] = Passage(f"{builder} won the cobalt contest.", "award")
        elif family == 11:
            ranks[0], ranks[5], ranks[7] = wrong, wrong, wrong
            ranks[4] = fact if variant % 2 else paraphrase
            if variant % 2:
                ranks[9] = fact
        elif family == 12:
            ranks[front if side == 0 else deep] = fact
            ranks[6 if side == 0 else 1] = echo
        elif family == 13:
            ranks[deep] = fact
            ranks[front] = wrong
        elif family == 14:
            ranks[front] = echo
            ranks[deep] = fact if side == variant % 2 else wrong
        elif family == 15:
            ranks[front], ranks[deep] = wrong, echo
        elif family == 16:
            ranks[4 if not side or variant % 2 else deep] = fact
            ranks[2] = echo
            ranks = [lengthen(row, rng.randint(43, 64)) for row in ranks]
        elif family == 17:
            ranks[3] = paraphrase
            ranks = [lengthen(row, 49 + variant) for row in ranks]
            ranks[deep] = lengthen(wrong, 97 + variant)
        elif family == 18:
            ranks[front] = replace(fact, protected=True)
            ranks[deep] = replace(wrong, protected=True)
        elif family == 19:
            date = f"6 March {2030 + variant}"
            ranks[front] = replace(
                fact, text=f"On {date}, {builder} designed the Île–{name} {kind}."
            )
            ranks[deep] = wrong
            if variant % 2:
                ranks[6] = replace(fact, page="dated-record")
        else:
            assert family == 20
            if variant % 2:
                ranks[deep] = Passage(
                    f"{name} is a glass engraver at the quay.", "archive", truth
                )
            else:
                ranks[front] = Passage(
                    f"Unattributed sketch of the {subject} near the quay.", "archive"
                )
        return tuple(ranks)

    return Pair(family, seed, variant, query, truth, (owner(0), owner(1)))


def suite():
    for seed in SEEDS:
        for family in range(1, len(FAMILIES) + 1):
            for variant in range(5):
                yield _case(family, seed, variant)
