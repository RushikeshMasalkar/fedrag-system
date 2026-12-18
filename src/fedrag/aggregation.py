from .schema import Output, Packet, Query, words


def aggregate(
    q: Query, packets: list[Packet], minimum: int = 1, synthesize=None
) -> dict:
    seen = set()
    groups: dict[str, dict] = {}
    handles: dict[str, int] = {}
    for p in packets:
        if p.query_id != q.id or p.client_id in seen:
            raise ValueError("routing mismatch")
        seen.add(p.client_id)
        for a in p.claims:
            key = " ".join(words(a.key))
            val = " ".join(words(a.value))
            if not key or not val:
                continue
            votes = groups.setdefault(key, {}).setdefault(val, {})
            votes.setdefault(p.client_id, set()).update(a.sources)
            for h in a.sources:
                if h in handles and handles[h] != p.client_id and synthesize:
                    raise ValueError("ambiguous source")
                handles[h] = p.client_id
    conflicts = [k for k, v in groups.items() if len(v) > 1]
    accepted = []
    for key, values in sorted(groups.items()):
        for value, votes in values.items():
            if key not in conflicts and len(votes) >= minimum:
                accepted.append(
                    dict(
                        key=key,
                        value=value,
                        agreement=len(votes) / len(seen),
                        sources={i: sorted(v) for i, v in votes.items()},
                    )
                )
    if synthesize and len({p.client_id for p in packets if p.claims}) >= minimum:
        out = Output.model_validate(
            synthesize(q.query, [p.model_dump() for p in packets if p.claims])
        )
        accepted = []
        for a in out.claims:
            if not set(a.sources) <= handles.keys():
                raise ValueError("invalid citation")
            if len({handles[h] for h in a.sources}) < minimum:
                continue
            accepted.append(
                dict(
                    key=a.key,
                    value=a.value,
                    sources={
                        i: [h for h in a.sources if handles[h] == i]
                        for i in set(handles.values())
                        if any(handles[h] == i for h in a.sources)
                    },
                )
            )
    answer = " ".join(x["value"] for x in accepted if x["key"] == "answer")
    return dict(
        answer=answer,
        claims=accepted,
        abstain=not answer,
        conflicts=conflicts,
        participants=sorted(seen),
    )


def route(q: Query, clients: dict, selected: list[int]) -> list[Packet]:
    packets = []
    for i in dict.fromkeys(selected):
        p = Packet.model_validate_json(clients[i](q).model_dump_json())
        if p.client_id != i or p.query_id != q.id:
            raise ValueError("unexpected sender")
        packets.append(p)
    return packets


def required_votes(policy: str, minimum: int, voters: int, eligible: int) -> int:
    if policy == "strict":
        return minimum
    if policy == "majority":
        return max(minimum, voters // 2 + 1)
    if policy == "supermajority":
        return max(minimum, (2 * eligible + 2) // 3)
    raise ValueError("Unknown voting policy")


def replay(q: Query, packets: list[Packet], minimum: int, policy: str) -> dict:
    """Five validated direct-answer packets. Preserve observed conflicts even on acceptance."""
    if {p.client_id for p in packets} != set(range(5)) or any(
        len(p.claims) > 1
        or any(c.key != "answer" or not words(c.value) for c in p.claims)
        for p in packets
    ):
        raise ValueError("Incomplete or ambiguous votes")
    reference = aggregate(q, packets, minimum)
    if policy == "strict":
        return reference
    votes = [p for p in packets if p.claims]
    threshold = required_votes(policy, minimum, len(votes), 5)
    groups: dict[tuple[str, ...], list[Packet]] = {}
    for p in votes:
        groups.setdefault(tuple(words(p.claims[0].value)), []).append(p)
    winner = max(groups.values(), key=len, default=[])
    result = aggregate(q, winner, threshold)
    result.update(
        participants=reference["participants"], conflicts=reference["conflicts"]
    )
    for claim in result["claims"]:
        claim["agreement"] = len(winner) / 5
    return result
