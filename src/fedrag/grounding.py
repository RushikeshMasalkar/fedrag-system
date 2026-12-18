"""Inference-only checks. No dataset or scorer imports."""

import json
import re

import httpx

from . import endpoint
from .schema import Packet, words

CONTRACT = "direct-answer.v2"
IMPROVED_CONTRACT = "direct-answer-evidence-v1"


def fit(
    api: httpx.Client, system: str, question: str, rows: list, reserve: int
) -> tuple[list, int]:
    """Keep the largest whole ranked prefix fitting the live server template."""
    root = str(api.base_url.copy_with(path="/"))
    for n in range(len(rows), 0, -1):
        evidence = [dict(handle=r["handle"], text=r["text"]) for r in rows[:n]]
        messages = [
            dict(role="system", content=system),
            dict(
                role="user",
                content=json.dumps(dict(question=question, evidence=evidence)),
            ),
        ]
        prompt = endpoint.request(
            api, "POST", root + "apply-template", json=dict(messages=messages)
        )["prompt"]
        tokens = endpoint.request(
            api,
            "POST",
            root + "tokenize",
            json=dict(content=prompt, add_special=True, parse_special=True),
        )["tokens"]
        if not isinstance(tokens, list) or not tokens:
            raise ValueError("Missing token count")
        if len(tokens) + reserve + 32 <= 2048:
            return rows[:n], len(tokens)
    raise ValueError("No whole passage fits")


def verified(question: str, packet: Packet, rows: list) -> bool:
    """Conservative lexical screen for identifiable records, not entailment."""
    if not packet.claims:
        return True
    claim = packet.claims[0]
    tokens = set(words(question))
    identifiers = {t for t in tokens if re.search(r"\d", t)}
    stop = set(
        "what which who when where how is are the a an of at by to in from for on and does do has".split()
    )
    content = tokens - identifiers - stop
    value = set(words(claim.value)) - stop
    cited = [set(words(r["text"])) for r in rows if r["handle"] in claim.sources]
    return bool(
        value
        and cited
        and all(
            identifiers <= passage
            and value <= passage
            and (bool(identifiers) or len(content & passage) >= min(2, len(content)))
            for passage in cited
        )
    )


def verify_evidence_v2(
    question: str, packet: Packet, rows: list
) -> dict:
    """Independently versioned, deterministic local evidence verifier."""
    if not packet.claims:
        return dict(accepted=True, reason="empty_abstention")
    if not rows:
        return dict(accepted=False, reason="empty_evidence")

    claim = packet.claims[0]
    cited = [r for r in rows if r["handle"] in claim.sources]
    if not cited:
        return dict(accepted=False, reason="insufficient_support")

    stop = set(
        "what which who when where how is are the a an of at by to in "
        "from for on and does do has did does is was were this that"
        .split()
    )
    query_tokens = set(words(question)) - stop
    value_tokens = set(words(claim.value)) - stop

    passage_tokens = set().union(*(set(words(r["text"])) for r in cited))
    identifiers = {t for t in query_tokens if re.search(r"\d", t)}
    relevant = bool(
        identifiers & passage_tokens
        or len(query_tokens & passage_tokens) >= min(2, len(query_tokens))
    )
    if not relevant:
        return dict(accepted=False, reason="irrelevant_evidence")

    if not value_tokens:
        return dict(accepted=False, reason="invalid_claim")
    if not value_tokens & passage_tokens:
        return dict(accepted=False, reason="insufficient_support")

    # Require attribute/key context where the question explicitly asks for
    # a named field, but do not require exact answer string matching.
    attribute_tokens = query_tokens - identifiers
    attribute_support = not attribute_tokens or bool(
        attribute_tokens & passage_tokens
    )
    if not attribute_support:
        return dict(accepted=False, reason="insufficient_support")

    claimed_text = " ".join(words(claim.value))
    contradiction_terms = ("not", "never", "incorrect", "no", "none")
    if any(
        term in words(r["text"])
        and claimed_text in " ".join(words(r["text"]))
        for r in cited
        for term in contradiction_terms
    ):
        return dict(accepted=False, reason="contradictory_evidence")

    return dict(
        accepted=True,
        reason="supported",
        cited=len(cited),
        evidence_tokens=min(len(passage_tokens), 4096),
    )
