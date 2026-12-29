"""Test-only passage-first literal contract. No labels, retrieval or alternate search."""

import unicodedata
from unittest.mock import patch

from fedrag.track_a import arch_b, local

# The sequential mock harness swaps two hooks only during a single local request.
_v4_schema = arch_b.model_schema
_v4_judge = arch_b.judge


def schema(n: int) -> dict:
    result = _v4_schema(n)
    claim = result["$defs"]["DirectAnswerV4Claim"]
    original = claim["properties"]
    claim["properties"] = dict(
        key=original["key"],
        passage=original["sources"]["items"],
        literal_span=original["value"] | {"title": "Literal Span"},
    )
    claim["required"] = list(claim["properties"])
    return result


def _boundary(text: str, i: int) -> bool:
    if i == 0 or i == len(text):
        return True
    left, right = text[i - 1], text[i]
    if any(
        c in "\u200c\u200d" or unicodedata.category(c).startswith("M")
        for c in (left, right)
    ):
        return False
    if (left.isalnum() or left == "_") and (right.isalnum() or right == "_"):
        return False
    # Protect both sides of numeric separators and an attached sign.
    if right.isdecimal() and left in "+-−.,":
        return False
    # A signed decimal may omit the leading zero, as in −.75.
    if (
        (left.isdecimal() or left in "+-−")
        and right in ".,"
        and text[i + 1 : i + 2].isdecimal()
    ):
        return False
    return True


def witnessed(text: str, value: str) -> bool:
    """Exactly one eligible occurrence, counting overlapping starts."""
    if not value or value != value.strip():
        return False
    found = False
    i = text.find(value)
    while i >= 0:
        if _boundary(text, i) and _boundary(text, i + len(value)):
            if found:
                return False
            found = True
        i = text.find(value, i + 1)
    return found


def snapshot(rows: list) -> tuple:
    return tuple(
        tuple(r[k] for k in ("handle", "doc", "idx", "model", "text")) for r in rows
    )


def adapt(raw: str, store, shown: list, sent: tuple) -> dict:
    """Check the original client-local prefix before constructing a V4 claim."""
    if snapshot(shown) != sent:
        raise ValueError("display changed")
    visible = arch_b.display(store, shown)
    decoded = arch_b._decode(raw)
    claims = decoded.get("claims")
    if claims == []:
        return decoded
    if not isinstance(claims, list) or len(claims) != 1:
        raise ValueError("claim count")
    item = claims[0]
    if not isinstance(item, dict) or tuple(item) != ("key", "passage", "literal_span"):
        raise ValueError("claim shape")
    label, value = item["passage"], item["literal_span"]
    labels = [row["handle"] for row in visible]
    if label not in labels or not isinstance(value, str):
        raise ValueError("invalid pointer")
    if not witnessed(visible[labels.index(label)]["text"], value):
        raise ValueError("literal witness")
    return decoded | {"claims": [dict(key=item["key"], value=value, sources=[label])]}


def judge(store, site, q, result, raw, policy, *, sent, is_owner=False, aliases=True):
    assert aliases
    try:
        canonical = adapt(raw, store, result.shown, sent)
    except (ValueError, TypeError, KeyError, RecursionError):
        # Contract failures have no V4 proposal, wire, empty or added trace fields.
        result.stats.update(
            status="schema_invalid",
            failure_code="schema_invalid",
            outcome="schema_invalid",
            proposed=0,
            explicit_empty=0,
        )
        return
    _v4_judge(
        store, site, q, result, canonical, policy, is_owner=is_owner, aliases=True
    )


def infer(api, q, store, site, ranked, policy, **options):
    assert options["arch_b"] and options["aliases"]
    original = snapshot(ranked[:5])
    sent = ()

    def contract(n):
        nonlocal sent
        sent = original[:n]
        return schema(n)

    def receive(*args, **kwargs):
        judge(*args, sent=sent, **kwargs)

    with (
        patch.object(arch_b, "model_schema", contract),
        patch.object(arch_b, "judge", receive),
    ):
        return local.infer(api, q, store, site, ranked, policy, **options)
