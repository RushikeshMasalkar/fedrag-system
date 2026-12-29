"""Offline predicates over invented inputs. No label, model, reference or packet output."""

import re
from contextlib import closing
from pathlib import Path

from behavior.predict import Memory
from verifier_panels import Input

from fedrag.schema import Document, Query
from fedrag.track_a import arch_b, local, study
from fedrag.track_a.verification import literal


def relation(req: Input) -> bool:
    """Positive recognition only. A second mention can veto but never supply evidence."""
    text = req.texts[req.cite]
    if not literal(req.value, text):
        return False
    role = re.fullmatch(r"Who illustrated (.+)\?", req.question)
    depth = re.fullmatch(r"How deep is (.+)\?", req.question)
    matched = role or depth
    if not matched:
        return False
    target = matched[1]
    if not re.fullmatch(r"[A-Z][a-z]+(?: [A-Z]+[0-9]+)?", target):
        return False
    if any(
        target.casefold() in row.casefold()
        for i, row in enumerate(req.texts)
        if i != req.cite
    ):
        return False
    v = req.value
    if role:
        if not re.fullmatch(r"[A-Z][a-z]+ [A-Z][a-z]+", v):
            return False
        return text in (
            f"{v} illustrated {target}.",
            f"{target} was illustrated by {v}.",
            f"The illustrator of {target} was {v}.",
            f"{target}'s illustrator was {v}.",
        )
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)? metres", v):
        return False
    return text in (
        f"{target} is {v} deep.",
        f"The depth of {target} is {v}.",
        f"{target} has a depth of {v}.",
        f"{target}'s depth is {v}.",
        f"{target} measures {v} in depth.",
    )


def compare(req: Input, fault: str = "") -> tuple[str, tuple[bool, bool, bool]]:
    """Exercise real local gates before scoring a hypothetical alternative to H4."""
    config = study.settings(Path("."))
    if fault == "disabled":
        config.disclose = False
    if fault == "redact":
        config.redact = [re.escape(req.value)]
    docs = [
        Document(id=f"record{i}", text=t, title=f"Local source {i}")
        for i, t in enumerate(req.texts)
    ]
    if fault in ("protected", "sensitive"):
        docs[req.cite].title = req.value
        if fault == "sensitive":
            docs[req.cite].metadata = {"public_title": True, "sensitive": True}
    value = (
        req.value
        if fault != "overflow"
        else req.value + " beyond the permitted disclosure boundary"
    )
    label = "P6" if fault == "foreign" else f"P{req.cite + 1}"
    raw = dict(
        evidence_status="sufficient_single_passage",
        support_check=dict.fromkeys(arch_b.SUPPORT_FLAGS, True),
        claims=[dict(key="answer", value=value, sources=[label])],
    )
    store = Memory(config)
    with closing(store.db):
        shown = [dict(r) for r in store.ordered(docs)]
        if fault == "duplicate":
            shown.append(shown[req.cite])
        if fault == "stale":
            shown[req.cite]["text"] += " Superseded."
        result = local.Result(stats={}, shown=shown)
        arch_b.judge(
            store,
            0,
            Query(id="local", query=req.question),
            result,
            raw,
            local.context(store),
            is_owner=False,
            aliases=True,
        )
        stats = result.stats
        status = stats["status"]
        if status not in ("answer", "h4_rejected"):
            assert result.wire is None
            return status, (False, False, False)
        assert stats["permission"] == stats["ownership"] == 1
        assert result.proposal == dict(
            claims=[
                dict(key="answer", value=req.value, sources=[shown[req.cite]["handle"]])
            ]
        )
        assert tuple(r["text"] for r in shown) == req.texts
        assert (result.wire is not None) == (status == "answer") == bool(stats["h4"])
        return status, (
            bool(stats["h4"]),
            literal(req.value, req.texts[req.cite]),
            relation(req),
        )
