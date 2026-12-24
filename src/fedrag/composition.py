"""complementary-facts.v1. No scorer, label or training dependencies."""

import re
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field

from .privacy import EgressGuard, EgressReason, EgressRejection
from .schema import Handle, Query, Strict, digest, words

PROTOCOL = "complementary-facts.v1"
Span = Annotated[str, Field(max_length=80)]


class Plan(Strict):
    operation: Literal["bridge", "equal", "lower", "higher", "unsupported"]
    kind: Literal["text", "year", "number", "quantity"]
    left: Span
    right: Span
    relation_a: Span
    relation_b: Span


class Fact(Strict):
    slot: Literal["A", "B"]
    join: Span
    value: Annotated[str, Field(min_length=1, max_length=80)]
    source: Handle


class Extraction(Strict):
    facts: list[Fact] = Field(max_length=2)


class Receipt(Extraction):
    protocol: Literal["complementary-facts.v1"]
    site: int = Field(ge=0, le=4)
    query_id: str
    binding: str = Field(pattern="^[a-f0-9]{64}$")


def binding(q, plan):
    return digest(
        q.model_dump_json().encode() + b"\n" + plan.model_dump_json().encode()
    )


def span(part, text):
    if not 1 <= len(words(part)) <= 8 or not part.isprintable():
        raise ValueError("invalid span")
    match = re.search(r"(?<!\w)" + re.escape(part) + r"(?!\w)", text)
    if match is None:
        raise ValueError("unanchored span")
    return match.span()


def disjoint(parts):
    ordered = sorted(parts)
    if any(a[1] > b[0] for a, b in zip(ordered, ordered[1:])):
        raise ValueError("overlapping anchors")


def validate(q: Query, plan: Plan):
    if plan.operation == "unsupported":
        if any((plan.left, plan.right, plan.relation_a, plan.relation_b)):
            raise ValueError("unexpected anchors")
        return
    for rel in (plan.relation_a, plan.relation_b):
        if not set(words(rel)) - set(
            "a an the of to in by is was were are has have which when where what who and or".split()
        ):
            raise ValueError("missing predicate")
    anchors = [span(plan.left, q.query), span(plan.relation_a, q.query)]
    if plan.operation == "bridge":
        if plan.right or plan.relation_a.casefold() == plan.relation_b.casefold():
            raise ValueError("invalid lookup")
        anchors.append(span(plan.relation_b, q.query))
    else:
        anchors.append(span(plan.right, q.query))
        if (
            plan.left.casefold() == plan.right.casefold()
            or plan.relation_a != plan.relation_b
        ):
            raise ValueError("invalid comparison")
        if plan.operation != "equal" and plan.kind == "text":
            raise ValueError("unordered type")
    disjoint(anchors)


def typed(kind, value):
    if kind == "text":
        if not words(value):
            raise ValueError("empty text")
        return value.casefold(), ""
    if kind == "year" and not re.fullmatch("[0-9]{4}", value):
        raise ValueError("invalid year")
    match = re.fullmatch(r"(-?[0-9]+(?:\.[0-9]+)?)(?: ?([A-Za-z%°]+))?", value)
    if not match or bool(match[2]) != (kind == "quantity"):
        raise ValueError("invalid magnitude")
    return Decimal(match[1]), match[2]


def shape(plan, facts):
    if len({f.slot for f in facts}) != len(facts) or (
        plan.operation == "unsupported" and facts
    ):
        raise ValueError("invalid slots")
    for f in facts:
        bridge = plan.operation == "bridge"
        if bool(f.join) != (bridge and f.slot == "B") or (f.join and not words(f.join)):
            raise ValueError("invalid join")
        if bridge:
            entity = f.value if f.slot == "A" else f.join
            if entity.casefold() == plan.left.casefold() or not set(
                words(entity)
            ) - set(
                "a an the it its this that they their he him his she her who which them".split()
            ):
                raise ValueError("missing explicit intermediate entity")
        if not bridge and plan.kind == "text" and re.match(r"[-+]?\d", f.value):
            raise ValueError("numeric comparison needs a numeric type")
        typed("text" if bridge and f.slot == "A" else plan.kind, f.value)


def approve(q, plan, site, store, shown, extraction):
    """Local only. Every dynamic string goes through the guard before serialization."""
    check_local(q, plan, site, store, shown, extraction)
    return _serialize(q, plan, site, extraction.facts)


def check_local(q, plan, site, store, shown, extraction, *, quotes=None):
    """All shared checks. This function never releases a packet."""
    validate(q, plan)
    facts = extraction.facts
    shape(plan, facts)
    rows = {r["handle"]: r for r in shown}
    guard = EgressGuard(store.c)

    def check(claims):
        packet = guard.approve(
            dict(claims=claims), set(rows), store.sources(), site, q.id
        )
        if [c.model_dump() for c in packet.claims] != claims:
            raise EgressRejection(EgressReason.OTHER_EGRESS_REJECTION)

    check(
        [
            dict(key=(f.slot + " " + f.join).strip(), value=f.value, sources=[f.source])
            for f in facts
        ]
    )
    # Keep redaction patterns anchored to the actual dynamic subject too.
    for f in facts:
        if f.join:
            check([dict(key=f.join, value=f.value, sources=[f.source])])
    if len(facts) == 2:
        # Also check concatenation without the intervening slot tag.
        check(
            [
                dict(
                    key=(facts[0].join + " " + facts[0].value).strip(),
                    value=(facts[1].join + " " + facts[1].value).strip(),
                    sources=[f.source for f in facts],
                )
            ]
        )
    for f in facts:
        row = store.resolve(f.source)
        if row is None or any(row[k] != rows[f.source][k] for k in ("doc", "text")):
            raise EgressRejection(EgressReason.CITATION_OWNERSHIP_FAILURE)
        subject = plan.left if f.slot == "A" else f.join or plan.right
        predicate = plan.relation_a if f.slot == "A" else plan.relation_b
        if quotes is not None:
            predicate = quotes[f.slot]
        text = row["text"]
        positions = []
        for stage, part in zip(
            ("subject", "relation", "value"), (subject, predicate, f.value), strict=True
        ):
            try:
                positions.append(span(part, text))
            except ValueError as exc:
                raise SpanFailure(stage, str(exc)) from None
        disjoint(positions)
        # A substring of a signed/decimal magnitude is not a comparable value.
        if plan.operation != "bridge" and plan.kind != "text":
            a, b = positions[-1]
            if re.search(r"(?:[-+]|[0-9][.,])$", text[:a]) or re.match(
                r"[.,][0-9]", text[b:]
            ):
                raise ValueError("partial magnitude")
            if plan.kind == "number" and re.match(r"\s*(?:[%°]|[A-Za-z])", text[b:]):
                raise ValueError("possible omitted unit")
        start = min(a for a, b in positions)
        end = max(b for a, b in positions)
        if len(words(text[start:end])) > 40:
            raise ValueError("span window")


class SpanFailure(ValueError):
    def __init__(self, stage, message):
        super().__init__(message)
        self.stage = stage


def _serialize(q, plan, site, facts):
    return (
        Receipt(
            protocol=PROTOCOL,
            site=site,
            query_id=q.id,
            binding=binding(q, plan),
            facts=facts,
        )
        .model_dump_json()
        .encode()
    )


def compose(q: Query, plan: Plan, responses, minimum=1):
    """Trusted local validation, addressed serialized packets only. No model calls."""
    validate(q, plan)
    if (
        minimum not in (1, 2)
        or len(responses) != 5
        or {i for i, _ in responses} != set(range(5))
    ):
        raise ValueError("invalid roster")
    seen: dict[str, int] = {}
    slots: dict[str, list] = {"A": [], "B": []}
    for sender, wire in responses:
        if not isinstance(wire, bytes) or len(wire) > 4096:
            raise ValueError("invalid envelope")
        packet = Receipt.model_validate_json(wire, strict=True)
        if (packet.site, packet.query_id, packet.binding) != (
            sender,
            q.id,
            binding(q, plan),
        ):
            raise ValueError("misdirected packet")
        shape(plan, packet.facts)
        for f in packet.facts:
            if seen.setdefault(f.source, sender) != sender:
                raise ValueError("ambiguous citation")
            slots[f.slot].append((sender, f))

    def stop(reason):
        return dict(answer="", reason=reason, links=[])

    if plan.operation == "unsupported":
        return stop("unsupported")
    first, second = slots["A"], slots["B"]
    bridge = plan.operation == "bridge"
    if not first:
        return stop("missing_a")
    left = {typed("text" if bridge else plan.kind, f.value) for _, f in first}
    if len(left) != 1:
        return stop("ambiguous_join" if bridge else "conflict")
    x, unit = left.pop()
    if bridge:
        second = [(i, f) for i, f in second if f.join.casefold() == x]
    if not second:
        return stop("unmatched_join" if bridge and slots["B"] else "missing_b")
    right = {typed(plan.kind, f.value) for _, f in second}
    if len(right) != 1:
        return stop("conflict")
    y, other = right.pop()
    links = [{i: f.source for i, f in group} for group in (first, second)]
    if len(links[0].keys() | links[1].keys()) < 2:
        return stop("one_site")
    if min(map(len, links)) < minimum:
        return stop("link_quorum")
    if bridge:
        answer = min(f.value for _, f in second)
    elif unit != other:
        return stop("unit_mismatch")
    elif plan.operation == "equal":
        answer = "yes" if x == y else "no"
    elif x == y:
        return stop("tie")
    else:
        answer = plan.left if (x < y) == (plan.operation == "lower") else plan.right
    return dict(answer=answer, reason="accepted", links=links)
