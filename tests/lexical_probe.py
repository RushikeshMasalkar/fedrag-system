"""Transient checks for invented fixtures only. No scorer or receipt integration."""

import re
from typing import NamedTuple

from fedrag.coordination import normalized
from fedrag.schema import words


class Checks(NamedTuple):
    selected: bool
    other: bool
    question: bool
    identifiers_together: bool | None
    span_with_question: bool
    split: bool
    privacy_blocked: bool

    @property
    def category(self):
        if self.selected:
            return "selected"
        if self.other:
            return "elsewhere"
        return "question_only" if self.question else "no_question_match"


def _check(
    question: str, value: str, evidence: tuple[tuple[bool, str], ...], blocked: bool
) -> Checks:
    """Only immutable inputs from one fitted prefix. No identifiers leave this function."""
    stop = set(
        "what which who when where how is are the a an of at by to in from for on and does do has".split()
    )
    terms = set(words(question))
    ids = {term for term in terms if re.search(r"\d", term)}
    content = terms - stop - ids
    required = min(2, len(content))
    answer = set(words(value)) - stop
    phrase = normalized(value)
    selected = other = any_question = span = False
    missing_ids, missing_answer, overlap = ids.copy(), answer.copy(), set()
    for cited, text in evidence:
        passage = set(words(text))
        question_ok = ids <= passage if ids else len(content & passage) >= required
        joint = question_ok and bool(answer) and answer <= passage
        selected |= cited and joint
        other |= not cited and joint
        any_question |= question_ok
        span |= (
            question_ok and bool(phrase) and f" {phrase} " in f" {normalized(text)} "
        )

        # Negative control only. These accumulators can never make a row pass.
        missing_ids -= passage
        missing_answer -= passage
        overlap.update(content & passage)
    split = (
        not (selected or other)
        and bool(answer)
        and not missing_answer
        and (not missing_ids if ids else len(overlap) >= required)
    )
    return Checks(
        selected,
        other,
        any_question,
        any_question if ids else None,
        span,
        split,
        blocked,
    )


def probe(query, result):
    """Project one already adjudicated synthetic result. Never resolve a new source."""
    stats = result.stats
    if (
        stats.get("status") not in ("answer", "h4_rejected", "guard_rejected")
        or stats.get("ownership") != 1
        or stats.get("permission") not in (0, 1)
        or not isinstance(result.proposal, dict)
        or not 1 <= len(result.shown) <= 5
    ):
        return None
    claims = result.proposal.get("claims")
    if (
        not isinstance(claims, list)
        or len(claims) != 1
        or not isinstance(claims[0], dict)
    ):
        return None
    value = claims[0].get("value")
    sources = claims[0].get("sources")
    if not isinstance(value, str) or not isinstance(sources, list) or len(sources) != 1:
        return None
    if any(
        not isinstance(row, dict) or not isinstance(row.get("text"), str)
        for row in result.shown
    ):
        return None
    handles = [row.get("handle") for row in result.shown]
    if (
        not all(isinstance(h, str) and re.fullmatch("[a-f0-9]{32}", h) for h in handles)
        or len(set(handles)) != len(handles)
        or sources[0] not in handles
        or (
            result.trace is not None
            and (
                result.trace.get("citation") != "valid"
                or result.trace.get("cited_rank") != handles.index(sources[0]) + 1
            )
        )
    ):
        return None
    evidence = tuple((row["handle"] == sources[0], row["text"]) for row in result.shown)
    return _check(query.query, value, evidence, stats["permission"] == 0)


def lexical_category(query, result):
    checks = probe(query, result)
    return checks.category if checks is not None else "unassessed"
