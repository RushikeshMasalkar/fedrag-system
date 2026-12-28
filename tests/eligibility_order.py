"""question-eligibility-order.v1. Only a single site's ordered texts enter."""

import re

from fedrag.schema import words

_STOP = frozenset(
    "what which who when where how is are the a an of at by to in from for on and does do has".split()
)


def identifiers(question: str) -> set[str]:
    return {token for token in words(question) if re.search(r"\d", token)}


def eligible(question: str, text: str) -> bool:
    tokens = set(words(text))
    required = identifiers(question)
    if required:
        return required <= tokens
    content = set(words(question)) - _STOP
    return len(content & tokens) >= min(2, len(content))


def order(question: str, texts: tuple[str, ...]) -> tuple[int, ...]:
    first: list[int] = []
    rest: list[int] = []
    for i, text in enumerate(texts):
        (first if eligible(question, text) else rest).append(i)
    return tuple(first + rest)
