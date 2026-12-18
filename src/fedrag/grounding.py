"""Inference-only checks. No dataset or scorer imports."""

import json
import re

import httpx

from . import endpoint
from .schema import Packet, words

CONTRACT = "direct-answer.v2"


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
