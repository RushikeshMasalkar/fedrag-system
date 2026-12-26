"""Consistency checks on recorded observations. No labels, packets or inference."""

from ..aggregation import required_votes
from ..privacy import EgressReason
from . import POLICIES

_OVERLAP = {
    "complete_source_overlap",
    "normalized_source_overlap",
    "excessive_sequence_overlap",
}
_GUARD = {reason.value for reason in EgressReason} | {
    "approved",
    "redaction_or_disclosure",
}
_TITLE = ("title_match", "title_public", "title_sensitive")
_BINARY = {
    "calls",
    "available",
    "rr_owner",
    "shown",
    "shown_support",
    "span_support",
    "explicit_empty",
    "structured",
    "raw_response",
    "proposed",
    "ownership",
    "permission",
    "h4",
    "local_em",
    "citation_proxy",
    "permitted_proxy",
}


def _require(condition, category):
    if not condition:
        raise ValueError("inconsistent " + category + " diagnostic")


def _fields(record, keys, applicable):
    _require(all((key in record) == applicable for key in keys), "stage")


def _evidence(r, t):
    rank, count = r["rank"], r["provided"]
    retained = t["retrieved"] if t else 10
    _require(0 <= rank <= retained and 0 <= count <= min(5, retained), "evidence")
    _require(not rank or r["available"], "page")
    _require(
        type(r["rr"]) in (int, float) and r["rr"] == (1 / rank if rank else 0), "rank"
    )
    _require(
        r["shown"] == int(0 < rank <= count) and r["shown_support"] <= r["shown"],
        "display",
    )
    if t:
        ref = t["reference_rank"]
        _require(not ref or 0 < rank <= ref <= retained, "reference rank")
        _require(r["shown_support"] == int(0 < ref <= count), "reference visibility")
    _require(r["span_shown"] == bool(r.get("span_support")), "span")


def _parsing(r, t):
    status = r["status"]
    parsed = status not in ("transport", "context", "schema_invalid")
    empty = status == "empty"
    released = empty or status == "answer"
    _require(r["outcome"] == ("empty_insufficient" if empty else status), "outcome")
    _require(
        r["explicit_empty"] == int(empty)
        and r["proposed"] == int(parsed and not empty),
        "proposal",
    )
    _require((r["response_bytes"] > 0) == released, "packet")
    _fields(r, ["structured"], parsed)
    if parsed:
        _require(r["structured"] == r.get("raw_response") == 1, "parse")
        _require(
            r["evidence_status"]
            == ("insufficient" if empty else "sufficient_single_passage"),
            "answerability",
        )
        flags = r["support_check"].values()
        _require(
            all(type(v) is bool for v in flags) and (empty or all(flags)), "support"
        )
    if status in ("context", "transport"):
        _require(
            "raw_response" not in r and (not t or t["finish"] == "unknown"), "transport"
        )
        if status == "context":
            _require(not r["calls"] and not r["provided"], "context")
    else:
        _require(r["calls"] == 1, "request")
    if "estimated_tokens" in r:
        _require(
            r["provided"] > 0 and 0 < r["estimated_tokens"] <= 2048 - 288, "packing"
        )
    _fields(r, ["estimated_tokens"], bool(r["calls"]))
    _require(bool(r["provided"]) == bool(r["calls"]), "packed prefix")
    if status in ("context", "transport"):
        _fields(r, ["completion_tokens", "prompt_tokens"], False)
    if "raw_response" in r:
        _require(
            r["raw_response"] == 1
            and r.get("prompt_tokens", 0) <= 2048 - 288
            and r.get("completion_tokens", 0) <= 256,
            "usage",
        )
        _require(not t or t["finish"] != "truncated", "truncation")
    if t:
        if parsed or t["decoded_claim"] is not None:
            _require(
                t["finish"] == "stop" and r.get("raw_response") == 1, "termination"
            )
        if t["citation_error"] is not None:
            _require(
                status == "schema_invalid" and t["decoded_claim"] is True,
                "citation schema",
            )
    if "raw_response" not in r or (t and t["finish"] != "stop"):
        _require(
            r["evidence_status"] is None
            and all(v is None for v in r["support_check"].values()),
            "unparsed",
        )


def _citation(r, t):
    # The short-answer check runs before store resolution. A later disclosure
    # check can also return budget for a value with no Unicode word content.
    budget = r["status"] == "budget"
    early = budget and "ownership" not in r
    invalid = r["status"] == "guard_rejected" and "ownership" not in r
    resolved = bool(r["proposed"]) and not (early or invalid)
    owned = resolved or r["status"] == "empty"
    _fields(r, ["ownership", "original", "revised"], owned)
    _require(not owned or r["ownership"] == 1, "ownership")
    _fields(r, ["span_support", "permission"], resolved and not budget)
    _fields(r, ["local_em", "citation_proxy", "permitted_proxy"], resolved or early)
    if not owned:
        _fields(r, ["original_source", "revised_source"], False)
    if resolved or early:
        proxy = r["citation_proxy"]
        _require(
            not proxy
            or (r["local_em"] and r.get("span_support") and r["shown_support"]),
            "citation proxy",
        )
        _require(
            r["permitted_proxy"]
            == int(
                bool(
                    proxy
                    and r.get("permission")
                    and r.get("revised") != "title_unsupported"
                )
            ),
            "permission proxy",
        )
    if not t:
        return
    _require(
        t["citation"]
        == ("valid" if resolved else "invalid" if invalid else "unchecked"),
        "citation",
    )
    _require(
        all((t[k] is not None) == (resolved and not budget) for k in _TITLE), "title"
    )
    if not r["proposed"]:
        return
    # Each whitespace field or ASCII run needs at least one character,
    # and adjacent ones need a separator. Overflow counts are lower bounds.
    _require(t["characters"] >= 2 * max(t["whitespace"], t["groups"]) - 1, "length")
    _require(not t["groups"] or t["tokens"] > 0, "tokens")
    overflow = (
        t["characters"] > 80 or max(t["tokens"], t["whitespace"], t["groups"]) > 5
    )
    _require(overflow == early, "length budget")
    if resolved:
        _require((t["tokens"] == 0) == budget, "disclosure budget")
    if r.get("citation_proxy"):
        _require(0 < t["reference_rank"] <= t["cited_rank"], "citation rank")


def _guard(r, t):
    status = r["status"]
    evaluated = status in ("answer", "h4_rejected")
    _fields(r, ["h4"], evaluated)
    if not r.get("ownership"):
        return
    original, revised = r["original"], r["revised"]
    _require(
        original in _GUARD
        and revised in _GUARD | {"title_unsupported", "disclosure_budget"},
        "guard",
    )
    for stage in ("original", "revised"):
        source = stage + "_source"
        if source in r:
            _require(r[source] in ("title", "document", "chunk", "other"), "source")
            _require(
                r[stage] in _GUARD - {"approved", "redaction_or_disclosure"}, "source"
            )
        if r[stage] in _GUARD - {"approved", "redaction_or_disclosure"} - _OVERLAP:
            _require(
                r.get(source, r.get("original_source") if original == revised else None)
                == "other",
                "guard source",
            )
        if r[stage] in _OVERLAP:
            # Unchanged rejections inherit their original source.
            kind = r.get(
                source, r.get("original_source") if original == revised else None
            )
            _require(kind in ("title", "document", "chunk"), "overlap")
    if status == "budget":
        _require(
            revised == "disclosure_budget" and "revised_source" not in r, "disclosure"
        )
        return
    if status == "empty":
        _require(original == revised == "approved", "empty")
        return
    title = r.get("original_source") == "title"
    replay = original != revised or "revised_source" in r
    _require(not replay or title, "guard replay")
    if t:
        reason = t["h4_reason"]
        if reason:
            parts = reason.split("+")
            ordered = (
                "no_content",
                "identifier_missing",
                "value_missing",
                "question_overlap",
                "other_h4",
            )
            _require(
                parts == [p for p in ordered if p in parts]
                and not ("no_content" in parts and "value_missing" in parts)
                and not ("identifier_missing" in parts and "question_overlap" in parts)
                and not ("other_h4" in parts and len(parts) > 1)
                and not ("value_missing" in parts and r["span_support"]),
                "H4 predicates",
            )
        _require(not t["title_match"] or original in _OVERLAP, "title protection")
        _require(not t["title_public"] or t["title_match"], "public title")
        eligible = t["title_public"] and not t["title_sensitive"] and r["span_support"]
        _require(replay == bool(title and eligible), "title replay")
    if evaluated:
        _require(revised == "approved" and r["permission"] == 1, "release")
    else:
        _require(
            status == "guard_rejected"
            and revised not in ("approved", "disclosure_budget"),
            "rejection",
        )
        if revised == "title_unsupported":
            _require(title and r["permission"] == 1, "title verification")
        elif revised in _OVERLAP:
            _require(r["permission"] == 0, "protected source")


def validate_route(r, t):
    """Validate common route metadata even when the optional trace is off."""
    try:
        for k in _BINARY.intersection(r):
            _require(type(r[k]) is int and r[k] in (0, 1), "binary")
        for k in (
            "site",
            "rank",
            "provided",
            "response_bytes",
            "request_bytes",
            "estimated_tokens",
            "prompt_tokens",
            "completion_tokens",
        ):
            if k in r:
                _require(type(r[k]) is int and r[k] >= 0, "integer")
        _fields(
            r,
            [
                "failure_code",
                "evidence_status",
                "rr_owner",
                "support_check",
                "span_shown",
            ],
            True,
        )
        _require(0 <= r["site"] < 5, "route")
        for k in ("retrieval_s", "generation_s"):
            if k in r:
                _require(type(r[k]) in (float, int) and r[k] >= 0, "timing")
        _evidence(r, t)
        _parsing(r, t)
        _citation(r, t)
        _guard(r, t)
    except (KeyError, TypeError):
        raise ValueError("invalid route metadata") from None


def _groups(routes, copies):
    groups: dict[int, list] = {}
    for r in routes:
        t = r["trace"]
        group = t["vote_group"]
        if r["status"] != "answer":
            _require(
                not any(
                    t[k]
                    for k in (
                        "vote_group",
                        "vote_support",
                        "vote_pages",
                        "vote_correct",
                    )
                ),
                "non-voter",
            )
            continue
        _require(1 <= group <= len(groups) + 1, "vote ordinal")
        groups.setdefault(group, []).append(r)
    for members in groups.values():
        n = len(members)
        correct = sum(r["local_em"] for r in members)
        pages = members[0]["trace"]["vote_pages"]
        _require(1 <= pages <= n <= copies * pages, "replication")
        for r in members:
            t = r["trace"]
            _require(
                (t["vote_support"], t["vote_correct"], t["vote_pages"])
                == (n, correct, pages),
                "group",
            )
    return list(groups.values())


def validate_question(row, enabled, copies):
    _require(
        type(row["question"]) is int and type(row.get("reserved", 0)) is int, "question"
    )
    routes = row["routes"]
    _require(
        [r["site"] for r in routes] == list(range(5))
        and all(type(r["site"]) is int and type(r["calls"]) is int for r in routes),
        "roster",
    )
    reserved = bool(row.get("reserved"))
    if reserved:
        _require(
            all(r["status"] == "interrupted" and r["calls"] == 0 for r in routes),
            "reservation",
        )
    else:
        _require(sum(r["available"] for r in routes) == copies, "replica count")
    valid = all(r["status"] in ("answer", "empty") for r in routes)
    groups = _groups(routes, copies) if enabled and not reserved else []
    voters = sum(r["status"] == "answer" for r in routes)
    winning_score = None
    for policy in POLICIES:
        m = row["policies"][policy]
        expected_fields = {
            "complete",
            "em",
            "answered",
            "f1",
            "support",
            "unique_sources",
            "conflict",
            "reason",
        }
        if m.get("answered"):
            expected_fields.update(("variants", "comparison_em", "comparison_f1"))
        _require(set(m) == expected_fields, "policy fields")
        for k in (
            "complete",
            "em",
            "answered",
            "conflict",
            "support",
            "unique_sources",
            "variants",
            "comparison_em",
        ):
            if k in m:
                _require(type(m[k]) is int, "policy")
        _require(m["conflict"] in (0, 1) and type(m["f1"]) in (int, float), "policy")
        if not valid:
            reason = "interrupted" if reserved else "incomplete"
            _require(m["reason"] == reason and not m["conflict"], "incomplete")
        if not m["answered"]:
            _require(m["support"] == m["unique_sources"] == m["f1"] == 0, "abstention")
        if m["answered"]:
            _require(
                m["comparison_em"] in (0, 1)
                and type(m["comparison_f1"]) in (int, float)
                and 0 <= m["comparison_f1"] <= 1,
                "comparison",
            )
            if winning_score is None:
                winning_score = m
            # With five sites at most one group can win any of the policies.
            _require(m == winning_score, "policy agreement")
        if not enabled or not valid:
            continue
        conflict = len(groups) > 1
        threshold = required_votes(policy, 2, voters, len(routes))
        winner = next((g for g in groups if len(g) >= threshold), None)
        if policy == "strict" and conflict:
            winner = None
        reason = (
            "answered"
            if winner
            else "conflict"
            if conflict
            else "insufficient"
            if voters
            else "empty"
        )
        _require(
            m["reason"] == reason
            and m["conflict"] == int(conflict)
            and m["answered"] == int(bool(winner)),
            "policy decision",
        )
        if winner:
            _require(
                m["support"] == len(winner)
                and m["unique_sources"] == winner[0]["trace"]["vote_pages"],
                "winner",
            )
            _require(
                1 <= m["variants"] <= len(winner)
                and m["em"] in {r["local_em"] for r in winner},
                "winner score",
            )
            if m["variants"] == 1:
                _require(all(r["local_em"] == m["em"] for r in winner), "surface")
