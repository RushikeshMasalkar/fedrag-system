"""Local guarded generation and post-decision HotpotQA scoring for hotpot-e2e.v1."""

import time
from collections import defaultdict
from dataclasses import dataclass

from .aggregation import required_votes
from .benchmark import answer_metrics, observe
from .coordination import Envelope, decide, normalized
from .evaluation import normalize
from .generation import RejectedPacket, Silo, StructuredOutputError
from .grounding import fit
from .local import CHAIN, Service
from .optimization import sentence
from .privacy import EgressReason
from .retrieval import Store
from .schema import Document, Packet, Query, Question


@dataclass
class Local:
    """Ephemeral within one silo. Only wire may enter decide()."""

    ranked: list
    shown: list
    raw: Packet | None
    wire: bytes | None
    stats: dict


def guard_categories(exc: RejectedPacket):
    """Only fixed categories can cross the diagnostic boundary."""
    bins = ("1", "2-4", "5-8", "9-16", "17+")
    fields = dict(
        source_type=("title", "chunk", "document"),
        source_length=bins,
        claim_length=bins,
    )
    result = {}
    for key, allowed in fields.items():
        value = exc.diagnostics.get(key)
        result[key] = value if value in allowed else "unknown"
    return result


def infer(
    q: Query,
    site: int,
    store: Store,
    ranked: list,
    services: dict,
    arms: dict,
    *,
    diagnostics=False,
):
    outputs: dict[str, Local] = {}
    cache: dict = {}
    for name, spec in arms.items():
        chain = spec["contract"] == "chain.v1"
        service: Service = services[chain]
        if service.api is None:
            raise ValueError("missing local API")
        text = q.query + (CHAIN if chain else "")
        depth = spec["depth"]
        stats = dict(
            site=site,
            arm=name,
            status="failed",
            depth=depth,
            request_bytes=len(q.model_dump_json().encode()),
            response_bytes=0,
            calls=0,
            generation_s=0.0,
            filtered=0,
        )
        local = Local(ranked, [], None, None, stats)
        outputs[name] = local
        before = service.calls["completion_attempts"]
        for field in ("completion_s", "prompt_tokens", "completion_tokens"):
            service.calls.pop(field, None)
        started = time.perf_counter()
        key = None
        try:
            if "replay" in spec:
                source = outputs[spec["replay"]]
                local.shown = source.shown
                stats["prompt_estimate"] = source.stats.get("prompt_estimate")
            else:
                local.shown, stats["prompt_estimate"] = fit(
                    service.api, service.system, text, ranked[:depth], 256
                )
            key = (chain, tuple(r["handle"] for r in local.shown))
            if "replay" in spec or key in cache:
                source = outputs[spec["replay"]] if "replay" in spec else cache[key]
                stats["replay"] = source.stats["arm"]
                if source.raw is None:
                    stats["failure"] = "inherited_" + source.stats["failure"]
                    continue
                local.raw = source.raw
            else:
                cache[key] = local

                def invoke(_, evidence):
                    result = service.generate(text, evidence)
                    if (service.calls.get("prompt_tokens") or 0) + 256 > 2048:
                        raise ValueError("prompt overflow")
                    return result

                local.raw = Silo(site, store, invoke).answer(q, local.shown)
            packet = local.raw
            if spec["verifier"] != "none":
                packet = service.screen(q, packet, local.shown, stats)
            local.wire = (
                Envelope(protocol="clean-claims.v1", packet=packet)
                .model_dump_json()
                .encode()
            )
            stats.update(status="ok", response_bytes=len(local.wire))
        except (RejectedPacket, StructuredOutputError) as exc:
            if isinstance(exc, RejectedPacket):
                stats["failure"] = (
                    exc.reason
                    if exc.reason in tuple(r.value for r in EgressReason)
                    else "other_egress_rejection"
                )
                if diagnostics:
                    stats.update(guard_categories(exc))
            else:
                stats["failure"] = (
                    exc.stage
                    if exc.stage in ("missing_citation", "answer_key_schema_rejection")
                    else "invalid_structured_output"
                )
        except (ValueError, RuntimeError, KeyError, TypeError) as exc:
            stats["failure"] = (
                "budget_or_template"
                if key is None
                else {
                    "Incomplete model response": "completion_truncated",
                    "Truncated context": "context_truncated",
                    "Unexpected completion model": "wrong_model",
                    "prompt overflow": "prompt_overflow",
                }.get(
                    str(exc),
                    "transport"
                    if isinstance(exc, RuntimeError)
                    else "response_validation",
                )
            )
        finally:
            stats["calls"] = service.calls["completion_attempts"] - before
            if stats["calls"]:
                stats["generation_s"] = time.perf_counter() - started
                for k in ("prompt_tokens", "completion_tokens"):
                    stats[k] = service.calls.get(k)
            stats["provided"] = len(local.shown)
            stats["completion_s"] = (
                service.calls.get("completion_s") if stats["calls"] else None
            )
    return outputs


def coordinate(q: Query, responses: list, policies: list, chain: bool):
    """No labels, local text, or scoring records enter this function."""
    results: dict = {}
    for policy in policies:
        try:
            results[policy] = decide(
                q, list(range(5)), responses, 2, policy, chain=chain
            )
        except (ValueError, RuntimeError):
            results[policy] = None
    return results


def answers(packet):
    return [c.value for c in packet.claims if normalized(c.key) == "answer"]


def local_score(store: Store, label: Question, outcome: Local):
    stats = outcome.stats.copy()
    empty = Packet(
        client_id=stats["site"], query_id="q", model_version="endpoint", claims=[]
    )
    packet = (
        Envelope.model_validate_json(outcome.wire).packet if outcome.wire else empty
    )
    stats.update(observe(store, label, outcome.ranked[:10], packet))
    stats["shown_docs"] = len({r["doc"] for r in outcome.shown} & set(label.gold))
    stats["shown_facts"] = observe(store, label, outcome.shown, packet)["fact_hits"]
    stats["retrieved_facts"] = observe(
        store, label, outcome.ranked[: stats["depth"]], packet
    )["fact_hits"]
    # Short-circuit proxy checks may skip later non-gold citations.
    facts: dict[str, set[tuple[str, int]]] = {r["handle"]: set() for r in outcome.shown}
    for doc, n in label.facts:
        row = store.db.execute("SELECT raw FROM docs WHERE id=?", (doc,)).fetchone()
        if row:
            target = sentence(Document.model_validate_json(row[0]), n)
            for r in outcome.shown:
                if r["doc"] == doc and r["text"] == target:
                    facts[r["handle"]].add((doc, n))
    if outcome.wire:
        raw = outcome.raw
        assert raw is not None
        for source, prefix in ((raw, "before_"), (packet, "")):
            direct = answers(source)
            correct = answer_metrics(label, direct[0] if direct else "")
            direct_refs = {
                h
                for claim in source.claims
                if normalized(claim.key) == "answer"
                for h in claim.sources
            }
            refs = {h for claim in source.claims for h in claim.sources}
            if not refs <= {r["handle"] for r in outcome.shown}:
                raise ValueError("unresolved citation")
            stats[prefix + "claims"] = len(source.claims)
            stats[prefix + "unsupported_claims"] = sum(
                not all(facts[h] for h in a.sources)
                or (normalized(a.key) == "answer" and not correct["em"])
                for a in source.claims
            )
            stats[prefix + "supported"] = int(
                bool(
                    correct["em"] and direct_refs and all(facts[h] for h in direct_refs)
                )
            )
            if not prefix:
                stats.update(
                    correct, answered=int(bool(direct)), valid_citations=len(refs)
                )
        stats["preserved"] = stats["supported"] * stats["before_supported"]
    return stats, facts, packet


def score_question(
    j: int, label: Question, arm: str, outcomes: list, decisions: dict, stores: list
):
    routes = []
    references = {}
    values = defaultdict(set)
    votes = defaultdict(set)
    for i, (s, o) in enumerate(zip(stores, outcomes, strict=True)):
        row, facts, packet = local_score(s, label, o)
        routes.append(dict(row, question=j))
        references.update(facts)
        for claim in packet.claims:
            k = normalized(claim.key)
            values[k].add(tuple(normalize(claim.value)))
            votes[k, normalized(claim.value)].add(i)
    placement = (
        "distributed" if sum(r["local_gold"] > 0 for r in routes) > 1 else "co-located"
    )
    for r in routes:
        r["placement"] = placement
    records = []
    for policy, d in decisions.items():
        row = dict(
            question=j,
            arm=arm,
            policy=policy,
            placement=placement,
            complete=d is not None,
        )
        records.append(row)
        if d is None:
            continue
        hits = {
            k: sum(r[k] for r in routes)
            for k in (
                "hits1",
                "hits5",
                "hits10",
                "fact_hits",
                "shown_docs",
                "shown_facts",
                "retrieved_facts",
            )
        }
        gold = len(set(label.gold))
        facts_n = len(set(label.facts))
        cited = {
            h for a in d["claims"] for handles in a["sources"].values() for h in handles
        }
        for claim in d["claims"]:
            for owner, handles in claim["sources"].items():
                if not set(handles) <= {
                    r["handle"] for r in outcomes[int(owner)].shown
                }:
                    raise ValueError("unresolved citation")
        covered = set().union(*(references[h] for h in cited))
        correct = answer_metrics(label, d["answer"])
        conflict = bool(d["conflicts"])
        linked = "bridge" in d["path"]
        cross = linked and len({i for a in d["claims"] for i in a["sources"]}) > 1
        disagreement = any(len(v) > 1 for v in values.values())
        sufficient = any(
            len(sites)
            >= required_votes(
                policy, 2, sum(len(v) for (k, _), v in votes.items() if k == key), 5
            )
            for (key, _), sites in votes.items()
        )
        row.update(
            hits,
            **correct,
            gold=gold,
            facts=facts_n,
            all5=int(hits["hits5"] == gold),
            all10=int(hits["hits10"] == gold),
            all_shown=int(hits["shown_facts"] == facts_n),
            missing_facts=facts_n - hits["shown_facts"],
            answered=int(not d["abstain"]),
            abstained=int(d["abstain"]),
            insufficient=int(
                d["abstain"] and not conflict and bool(votes) and not sufficient
            ),
            no_votes=int(not votes),
            incomplete_path=int(
                linked is False
                and arm == "L4"
                and d["abstain"]
                and sufficient
                and not conflict
            ),
            conflict=int(conflict),
            composition_conflict=int("composition" in d["conflicts"]),
            value_disagreement=int(conflict and disagreement),
            normalization_conflict=int(
                conflict and not disagreement and "composition" not in d["conflicts"]
            ),
            unsupported=int(
                not d["abstain"] and (not correct["em"] or len(covered) != facts_n)
            ),
            cited_facts=len(covered),
            composed=int(linked),
            cross_client=int(cross),
            correct_composition=int(cross and correct["em"]),
            evidenced_composition=int(
                cross and correct["em"] and len(covered) == facts_n
            ),
        )
    return routes, records


def question(j, q, label, stores, rankings, services, plan):
    local = [
        infer(q, i, s, rankings[i], services, plan["arms"])
        for i, s in enumerate(stores)
    ]
    decisions = {}
    for arm, config in plan["arms"].items():
        wires = [
            (i, site[arm].wire)
            for i, site in enumerate(local)
            if site[arm].wire is not None
        ]
        decisions[arm] = coordinate(
            q, wires, plan["policies"], config["contract"] == "chain.v1"
        )
    routes = []
    scores = []
    for arm in plan["arms"]:
        rows, results = score_question(
            j, label, arm, [s[arm] for s in local], decisions[arm], stores
        )
        routes.extend(rows)
        scores.extend(results)
    return dict(routes=routes, scores=scores)
