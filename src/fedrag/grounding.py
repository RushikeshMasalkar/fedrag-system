"""Inference-only checks. No dataset or scorer imports."""

import json
import re

import httpx

from . import endpoint
from .schema import Packet, words

CONTRACT = "direct-answer.v2"
MINIMAL_CONTRACT = "direct-answer.v3"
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


# Small, domain-independent equivalences for structured field questions.
RELATION_CONTRACT = "local-relation.v1"
_EQUIVALENTS = {
    alias: group[0]
    for group in (
        ("location", "venue", "where", "site", "located"),
        ("price", "cost", "costs"),
        ("author", "writer"),
        ("date", "when"),
        ("kilometers", "kilometres", "km"),
        ("kilograms", "kilogram", "kg"),
        ("metres", "meters"),
    )
    for alias in group
}
_NEGATIVE = set(
    "no never not none incorrect unknown unconfirmed possibly may might either or former previously".split()
)


def _terms(text: str) -> list[str]:
    return [_EQUIVALENTS.get(w, w) for w in words(text)]


def _field(question: str) -> tuple[list[str], list[str]]:
    """Parse one field and one explicit identity. Decline ambiguous requests."""
    tokens = _terms(question)
    ids = [w for w in tokens if any(c.isdigit() for c in w)]
    if not tokens or len(ids) > 1:
        return [], []
    if tokens[0] in ("location", "date") and words(question)[0] in ("where", "when"):
        attr, subject = tokens[:1], tokens[1:]
    elif "of" in tokens or "for" in tokens:
        split = next(i for i, w in enumerate(tokens) if w in ("of", "for"))
        attr, subject = tokens[:split], tokens[split + 1 :]
    elif ids:
        split = tokens.index(ids[0])
        attr = tokens[split + 1 :] or tokens[:split]
        subject = ids
    else:
        return [], []
    stop = set("what which who is are was were the a an s does do has".split())
    if ids and not set(ids) <= set(subject):
        return [], []
    if ids and ids[0].isdigit():
        # Bare record numbers need their associated name or namespace.
        ids = []
    return [w for w in attr if w not in stop], ids or [
        w for w in subject if w not in stop
    ]


def _contains(tokens: list[str], phrase: list[str]) -> bool:
    return any(
        tokens[i : i + len(phrase)] == phrase
        for i in range(len(tokens) - len(phrase) + 1)
    )


def verify_relation(question: str, packet: Packet, rows: list) -> dict:
    """Conservative single-relation screen. Never pool tokens across citations."""
    if not packet.claims:
        return dict(accepted=True, reason="empty_abstention")
    attr, entity = _field(question)
    claim = packet.claims[0]
    value = _terms(claim.value)
    if not entity or not attr or not value or len(packet.claims) != 1:
        return dict(accepted=False, reason="insufficient_support")
    supported = set()
    for row in rows:
        for sentence in re.split(r"[!?;\n]|\.(?!\d)", row["text"]):
            tokens = _terms(sentence)
            if not _contains(tokens, entity):
                continue
            # Other alphanumeric record codes make the binding ambiguous.
            if any(
                re.search(r"\d", w)
                and re.search(r"[a-z]", w)
                and w not in entity + value
                for w in tokens
            ):
                continue
            explicit = _contains(tokens, attr)
            spatial = attr == ["location"] and bool(
                set(tokens) & {"at", "hosts", "house", "houses", "held"}
            )
            if not (explicit or spatial):
                continue
            if set(tokens) & {"and", "but", "while", "although"}:
                return dict(accepted=False, reason="insufficient_support")
            if _NEGATIVE.intersection(tokens) or re.search(r"n['’]t\b", sentence, re.I):
                return dict(accepted=False, reason="contradictory_evidence")
            # Require a complete value in a relation slot. A shared word or
            # an answer appearing only inside the subject is insufficient.
            tail = tokens[: -len(value)]
            end = (
                tokens[-len(value) :] == value
                and _contains(tail, entity)
                and (
                    (
                        _contains(tail, attr)
                        and tail[-1]
                        in {"is", "are", "was", "were", "of", "at", "in", attr[-1]}
                    )
                    or (spatial and tail[-1] in {"at", "in"})
                )
            )
            rest = tokens[len(value) :]
            reverse = (
                tokens[: len(value)] == value
                and _contains(rest, entity)
                and (
                    (_contains(rest, attr) and rest[0] in {"is", "was", "are", "were"})
                    or (spatial and (rest[0] in {"hosts", "houses"} or rest[:2] in (["will","house"],["will","host"])))
                )
            )
            place = attr == ["location"] and (
                _contains(tokens, ["at", *value, "for"])
                or (tokens[:1+len(value)] == ["location", *value]
                    and _contains(tokens[1+len(value):], entity)
                    and bool(set(tokens) & {"booked","reserved","assigned","allocated"}))
            )
            if not (end or reverse or place):
                return dict(accepted=False, reason="insufficient_support")
            supported.add(row["handle"])
    ok = set(claim.sources) <= supported
    return dict(accepted=ok, reason="supported" if ok else "insufficient_support")
