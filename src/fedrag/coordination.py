"""Pure coordinator. Input consists of addressed serialized envelopes only."""

from collections import defaultdict
from collections.abc import Callable
from typing import Literal

from .aggregation import aggregate, required_votes
from .schema import Packet, Query, Strict, words


class Envelope(Strict):
    protocol: Literal["clean-claims.v1"]
    packet: Packet


def normalized(s: str) -> str:
    return " ".join(words(s))


def decide(
    q: Query,
    selected: list[int],
    responses: list[tuple[int, bytes]],
    minimum: int,
    policy: str = "strict",
    *,
    chain: bool = False,
    select: Callable[[tuple[str, ...]], int | None] | None = None,
) -> dict:
    if (
        not 1 <= minimum <= len(selected)
        or len(set(selected)) != len(selected)
        or min(selected) < 0
    ):
        raise ValueError("invalid roster")
    if len(responses) != len(selected) or {i for i, _ in responses} != set(selected):
        raise ValueError("missing or duplicate response")
    packets = []
    owners: dict[str, int] = {}
    votes: dict[str, dict[str, set[int]]] = defaultdict(lambda: defaultdict(set))
    for sender, wire in responses:
        if len(wire) > 16384:
            raise ValueError("oversize envelope")
        p = Envelope.model_validate_json(wire, strict=True).packet
        if p.client_id != sender or p.query_id != q.id:
            raise ValueError("misdirected response")
        keys = set()
        for a in p.claims:
            key, val = normalized(a.key), normalized(a.value)
            if not val or not (
                key == "answer" or chain and (key == "bridge" or key.startswith("via "))
            ):
                raise ValueError("invalid claim")
            if key in keys:
                raise ValueError("duplicate or contradictory voter")
            keys.add(key)
            for handle in a.sources:
                if owners.setdefault(handle, sender) != sender:
                    raise ValueError("ambiguous provenance")
            votes[key][val].add(sender)
        packets.append(p)
    reference = aggregate(q, packets, minimum)
    winners = {}
    for key, values in votes.items():
        threshold = required_votes(
            policy, minimum, sum(map(len, values.values())), len(selected)
        )
        if policy == "strict" and len(values) > 1:
            continue
        for value, ids in values.items():
            if len(ids) >= threshold:
                winners[key] = value
    filtered = [
        p.model_copy(
            update={
                "claims": [
                    a
                    for a in p.claims
                    if winners.get(normalized(a.key)) == normalized(a.value)
                ]
            }
        )
        for p in packets
    ]
    out = aggregate(q, filtered, minimum)
    out["conflicts"] = reference["conflicts"]
    bridge = winners.get("bridge")
    via = "via " + bridge if bridge else ""
    composed = winners.get(via)
    direct = winners.get("answer")
    if chain and (
        reference["conflicts"] or (direct and composed and direct != composed)
    ):
        if direct and composed and direct != composed:
            out["conflicts"].append("composition")
        direct = composed = None
    answer = direct or composed or ""
    path = ["answer"] if direct else ["bridge", via] if composed else []
    # Synthesis can withhold or select a complete provenanced candidate only.
    if select and answer:
        choice = select((answer,))
        if choice is None:
            answer, path = "", []
        elif type(choice) is not int or choice != 0:
            raise ValueError("unapproved synthesis")
    out.update(
        answer=answer,
        abstain=not answer,
        path=path,
        claims=[a for a in out["claims"] if a["key"] in path],
    )
    return out


def approval(
    api, model: str, q: Query, options: tuple[str, ...], report: dict
) -> int | None:
    """Constrained central synthesis. The model has no free-text output channel."""
    import json

    from . import endpoint
    from .generation import completion_content
    from .schema import digest

    prompt = "Select the supplied approved answer if sufficient. Otherwise abstain. Return only the JSON selection. /no_think"
    schema = dict(
        type="object",
        properties={"selection": {"type": "string", "enum": ["accept", "abstain"]}},
        required=["selection"],
        additionalProperties=False,
    )
    report["central_prompt"] = digest(prompt.encode())
    report["central_calls"] += 1
    response = endpoint.request(
        api,
        "POST",
        "chat/completions",
        json=dict(
            model=model,
            temperature=0,
            max_tokens=32,
            messages=[
                dict(role="system", content=prompt),
                dict(
                    role="user",
                    content=json.dumps(dict(question=q.query, approved=options)),
                ),
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "approval", "schema": schema},
            },
        ),
    )
    if response.get("model") != model or response.get("truncated"):
        raise ValueError("synthesis model mismatch")
    choice = json.loads(completion_content(response))
    if choice == {"selection": "abstain"}:
        return None
    if choice != {"selection": "accept"}:
        raise ValueError("invalid synthesis")
    return 0
