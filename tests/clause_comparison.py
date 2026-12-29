"""Offline adapter. Only the harness sees faults or the historical decisions."""

from clause_verifier import clause
from verifier_panels import Input
from verifier_screen import compare

ARMS = ("h4", "span", "relation", "clause")


def predict(req: Input, fault: str = "") -> dict[str, bool]:
    clean = Input(req.question, req.value, tuple(req.texts), req.cite)
    status, historical = compare(clean, fault)
    # compare enforces ownership, permission, disclosure and public-title rules.
    # Both eligible statuses reach exactly the same predicate.
    accepted = status in {"answer", "h4_rejected"} and clause(clean)
    return dict(zip(ARMS, (*historical, accepted), strict=True))


def passes(counts) -> bool:
    """Independent decision for one complete panel, after private scoring."""
    for name in ARMS:
        row = counts[name]
        if row["tp"] + row["fn"] != 40 or row["tn"] + row["fp"] != 100:
            return False
        if row["denied"] != 80 or row["escape"] != 0:
            return False
    new = counts["clause"]
    return (
        new["conflict"] == new["wrong_citation"] == 0
        and new["fp"] <= 5
        and new["fp"] < min(counts[k]["fp"] for k in ("span", "h4"))
        and new["fn"] <= min(8, counts["h4"]["fn"])
        and new["recovered"] > 0
    )
