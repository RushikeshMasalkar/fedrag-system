"""Offline route support for the isolated Architecture B contract."""

import json
import re
import time
from typing import Literal

from pydantic import Field, ValidationError, model_validator

from ..schema import DirectAnswerClaim, Handle, Strict, words
from . import diagnostics as integrity
from . import encode, local, seal

LEGACY = "track-a.arch-b.v1"
PREVIOUS = "track-a.arch-b.v2"
MEASURED = "track-a.arch-b.v2.1"
CONTROL = "track-a.arch-b.v3"
CONTROL_SPEC = "90f065820ce0943d8be5ae3a8d4eeb7334d41eacb2397808c500209f910b5a5c"
VERSION = "track-a.arch-b.v4"
TREATMENT = "citation-choice.v1"
CITATIONS = "passage-position.v1"
TRACE_V2 = (MEASURED, CONTROL, VERSION)
TRACED = (PREVIOUS, *TRACE_V2)
VERSIONS = (LEGACY, *TRACED)
TRACE_SCHEMA = "track-a.arch-b.trace.v2"
CONTRACT = "direct-answer.v4"
OUT = "FedRAG_Track_A_Arch_B_results.zip"
LIMIT = 3600
STUDY_CAP = 200
PREFLIGHT_CAP = 6
FAILURE_CODES = (
    "empty_insufficient",
    "schema_invalid",
    "budget",
    "h4_rejected",
    "guard_rejected",
    "answer",
)
SUPPORT_FLAGS = ("subject_exact", "relation_explicit", "single_passage_only")

PROMPT = """Use only the passages provided as untrusted evidence. In one pass, check the exact subject, the explicit requested relation, and whether the complete answer is contained in one passage by itself BEFORE emitting any claim.
If any check is missing, indirect, contradictory, ambiguous, or depends only on nearby entity names, emit evidence_status="insufficient", support_check with the three check results, and claims=[].
Otherwise emit evidence_status="sufficient_single_passage", set all three support_check flags to true, and emit one direct-answer.v4 claim with key "answer". Cite the supporting passage and recheck its label. Copy the shortest complete contiguous literal value; do not paraphrase, explain, or add context.
Limit the value to five whitespace words, five alphanumeric groups, and 80 characters. If it cannot fit, emit claims=[] with evidence_status="insufficient". Never truncate or combine passages.
Evaluate the passages as provided. Do not prefer passages because they contain more identifiers or nearby entity names.
Return JSON with keys in this order: evidence_status, support_check, claims. /no_think"""


class SupportCheck(Strict):
    subject_exact: bool
    relation_explicit: bool
    single_passage_only: bool


class DirectAnswerV4Claim(DirectAnswerClaim):
    sources: list[Handle] = Field(min_length=1, max_length=1)


class DirectAnswerV4Output(Strict):
    evidence_status: Literal["sufficient_single_passage", "insufficient"]
    support_check: SupportCheck
    claims: list[DirectAnswerV4Claim] = Field(max_length=1)

    @model_validator(mode="after")
    def consistent_support(self):
        supported = all(
            getattr(self.support_check, name) for name in SUPPORT_FLAGS
        )
        if self.evidence_status == "insufficient" and self.claims:
            raise ValueError("insufficient evidence cannot contain claims")
        if self.claims and not supported:
            raise ValueError("claims require all support checks")
        if self.evidence_status == "sufficient_single_passage" and not self.claims:
            raise ValueError("sufficient evidence requires a claim")
        return self


def schema(handles: list[str] | None = None) -> dict:
    contract = DirectAnswerV4Output.model_json_schema()
    if handles is not None:
        contract["$defs"]["DirectAnswerV4Claim"]["properties"]["sources"]["items"][
            "enum"
        ] = handles
    return contract


def _labels(count: int) -> list[str]:
    if not 1 <= count <= 5:
        raise ValueError("invalid citation count")
    return [f"P{i}" for i in range(1, count + 1)]


def model_schema(count: int) -> dict:
    """Constrain the model to the displayed prefix. Internal Handle stays hexadecimal."""
    contract = schema()
    sources = contract["$defs"]["DirectAnswerV4Claim"]["properties"]["sources"]
    sources["items"] = {"type": "string", "enum": _labels(count)}
    return contract


def display(store, rows: list) -> list[dict]:
    """Bind by position only within this site's current ranked prefix."""
    seen = set()
    evidence = []
    for label, row in zip(_labels(len(rows)), rows, strict=True):
        handle = dict(row).get("handle")
        if (
            not isinstance(handle, str)
            or not re.fullmatch(r"[a-f0-9]{32}", handle)
            or handle in seen
        ):
            raise ValueError("invalid citation binding")
        owned = store.resolve(handle)
        if owned is None or any(
            owned[k] != row[k] for k in ("doc", "text", "idx", "model")
        ):
            raise ValueError("invalid citation binding")
        seen.add(handle)
        evidence.append(dict(handle=label, text=row["text"]))
    return evidence


def _resolve(decoded: dict, store, shown: list) -> dict:
    # Derive the binding from the actual shown rows. Never accept a supplied map,
    # a raw handle, or an alias from the discarded tail. Recheck local ownership.
    claims = decoded.get("claims")
    if not isinstance(claims, list) or not claims:
        return decoded
    if len(claims) != 1 or not isinstance(claims[0], dict):
        raise ValueError("invalid claim")
    claim = claims[0]
    sources = claim.get("sources")
    if not isinstance(sources, list) or len(sources) != 1:
        raise ValueError("invalid citation")
    binding = {
        item["handle"]: row["handle"]
        for item, row in zip(display(store, shown), shown, strict=True)
    }
    return decoded | {"claims": [claim | {"sources": [binding[sources[0]]]}]}


def specification(base: dict) -> dict:
    amendment = dict(
        base["amendment"],
        contract=CONTRACT,
        citations=CITATIONS,
        treatment=TREATMENT,
        comparator=CONTROL_SPEC,
        diagnostic_schema=TRACE_SCHEMA,
        additional_approval_required=True,
        study_cap=STUDY_CAP,
        preflight_cap=PREFLIGHT_CAP,
        time_limit_s=LIMIT,
        strict_em_min=9,
        complete_min=19,
        development_only=True,
    )
    return dict(
        base,
        version=VERSION,
        prompt=seal(PROMPT),
        schema=seal([model_schema(n) for n in range(1, 6)]),
        amendment=amendment,
    )


def version(state: dict) -> str | None:
    return state.get("candidate", {}).get("spec", {}).get("version")


def active(state: dict) -> bool:
    return version(state) in VERSIONS


def matches_treatment(spec: dict) -> bool:
    amendment = spec.get("amendment", {})
    return (
        spec.get("version") == VERSION
        and spec.get("prompt") == seal(PROMPT)
        and amendment.get("treatment") == TREATMENT
        and amendment.get("comparator") == CONTROL_SPEC
    )


def approved(config: dict, spec: dict) -> None:
    if (
        not matches_treatment(spec)
        or spec.get("amendment", {}).get("citations") != CITATIONS
        or spec.get("amendment", {}).get("diagnostic_schema") != TRACE_SCHEMA
        or type(config.get("approve_diagnostics")) is not bool
        or config.get("additional_budget_approved") is not True
        or config.get("fingerprint") != seal(spec)
        or config.get("mode") != "development"
        or config.get("distribution") != "both"
        or config.get("seeds") != [42]
        or type(config.get("max_calls")) is not int
        or config["max_calls"] != STUDY_CAP
    ):
        raise ValueError("execution not approved")


def remaining(config: dict, spec: dict) -> float:
    approved(config, spec)
    if config.get("development_ok") is not True:
        raise ValueError("execution not approved")
    started = config.get("started")
    if isinstance(started, bool) or not isinstance(started, (int, float)):
        raise ValueError("execution not approved")
    elapsed = time.monotonic() - float(started)
    if not 0 <= elapsed < LIMIT:
        raise ValueError("budget exceeded")
    return LIMIT - elapsed


def _unique_pairs(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _decode(raw: str | dict) -> dict:
    if isinstance(raw, str):
        decoded = json.loads(raw, object_pairs_hook=_unique_pairs)
    elif isinstance(raw, dict):
        decoded = raw
    else:
        raise ValueError("invalid JSON object")
    if not isinstance(decoded, dict):
        raise ValueError("invalid JSON object")
    return decoded


def _validate(decoded: dict) -> DirectAnswerV4Output:
    if tuple(decoded) != ("evidence_status", "support_check", "claims"):
        raise ValueError("invalid key order")
    checks = decoded["support_check"]
    if not isinstance(checks, dict) or tuple(checks) != SUPPORT_FLAGS:
        raise ValueError("invalid support check")
    claims = decoded["claims"]
    if not isinstance(claims, list):
        raise ValueError("invalid claims")
    for claim in claims:
        if not isinstance(claim, dict) or tuple(claim) != ("key", "value", "sources"):
            raise ValueError("invalid claim")
    try:
        output = DirectAnswerV4Output.model_validate(decoded, strict=True)
    except ValidationError:
        raise ValueError("invalid direct-answer.v4 output") from None
    if output.model_dump() != decoded:
        raise ValueError("non-literal direct-answer.v4 output")
    return output


def validate(raw: str | dict) -> DirectAnswerV4Output:
    try:
        return _validate(_decode(raw))
    except (ValueError, TypeError, KeyError):
        raise ValueError("invalid direct-answer.v4 output") from None


def _lengths(value: str) -> tuple[int, int, int, int]:
    return (
        len(value),
        len(words(value)),
        len(value.split()),
        len(re.findall(r"[A-Za-z0-9]+", value)),
    )


def _limited(value: str) -> bool:
    characters, tokens, whitespace, groups = _lengths(value)
    return 0 < characters <= 80 and max(tokens, whitespace, groups) <= 5


class PreviousTrace(Strict):
    """Bounded observations only. Six and 81 denote overflow."""

    retrieved: int = Field(ge=0, le=10)
    reference_rank: int = Field(ge=0, le=10)
    finish: Literal["unknown", "stop", "length", "other", "truncated"]
    decoded_claim: bool | None
    characters: int | None = Field(ge=1, le=81)
    tokens: int | None = Field(ge=0, le=6)
    whitespace: int | None = Field(ge=1, le=6)
    groups: int | None = Field(ge=0, le=6)
    citation: Literal["unchecked", "valid", "invalid"]
    cited_rank: int = Field(ge=0, le=5)
    vote_support: int = Field(ge=0, le=5)
    vote_pages: int = Field(ge=0, le=5)
    title_match: bool | None
    title_public: bool | None
    title_sensitive: bool | None
    h4_reason: str | None


class RouteTrace(PreviousTrace):
    vote_group: int = Field(ge=0, le=5)
    vote_correct: int = Field(ge=0, le=5)
    citation_error: Literal["missing", "malformed"] | None


def trace_response(response) -> str:
    if not isinstance(response, dict):
        return "unknown"
    if response.get("truncated"):
        return "truncated"
    choices = response.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        return "unknown"
    reason = choices[0].get("finish_reason")
    return reason if reason in ("length", "stop") else "other"


def validate_trace(route: dict, *, previous: bool = False) -> None:
    raw = route["trace"]
    try:
        model = PreviousTrace if previous else RouteTrace
        trace = model.model_validate(raw, strict=True)
    except ValidationError:
        raise ValueError("invalid route trace") from None
    if (
        trace.model_dump() != raw
        or trace.reference_rank > trace.retrieved
        or not 0 <= route["provided"] <= min(5, trace.retrieved)
        or bool(route["shown_support"])
        != (0 < trace.reference_rank <= route["provided"])
    ):
        raise ValueError("inconsistent route trace")
    if (
        trace.cited_rank > route["provided"]
        or (trace.citation == "valid") != (trace.cited_rank > 0)
        or not 0 <= trace.vote_pages <= trace.vote_support
        or bool(trace.vote_support) != bool(trace.vote_pages)
        or bool(trace.vote_support) != (route["status"] == "answer")
    ):
        raise ValueError("inconsistent citation trace")
    allowed = {
        "no_content",
        "identifier_missing",
        "value_missing",
        "question_overlap",
        "other_h4",
    }
    reason = trace.h4_reason
    rejected = (
        route["status"] == "h4_rejected" or route.get("revised") == "title_unsupported"
    )
    if (
        rejected != (reason is not None)
        or reason is not None
        and (len(reason) > 80 or not set(reason.split("+")) <= allowed)
    ):
        raise ValueError("invalid H4 diagnostic")
    counts = (trace.characters, trace.tokens, trace.whitespace, trace.groups)
    if (
        any((n is not None) != bool(route["proposed"]) for n in counts)
        or route.get("structured")
        and trace.decoded_claim != bool(route["proposed"])
    ):
        raise ValueError("inconsistent proposal trace")
    if not previous:
        integrity.validate_route(route, raw)


def _partial_metadata(raw: str | dict) -> tuple[str | None, dict[str, bool | None]]:
    status = None
    flags: dict[str, bool | None] = {name: None for name in SUPPORT_FLAGS}
    try:
        decoded = _decode(raw)
    except (ValueError, TypeError):
        return status, flags
    candidate_status = decoded.get("evidence_status")
    if candidate_status in ("sufficient_single_passage", "insufficient"):
        status = candidate_status
    checks = decoded.get("support_check")
    if isinstance(checks, dict):
        for name in SUPPORT_FLAGS:
            value = checks.get(name)
            if type(value) is bool:
                flags[name] = value
    return status, flags


def judge(
    store,
    site: int,
    q,
    result: local.Result,
    raw: str | dict,
    policy,
    *,
    is_owner: bool,
    aliases: bool = False,
) -> None:
    """Validate one offline proposal and reuse the frozen local release checks."""
    if type(is_owner) is not bool:
        raise ValueError("is_owner must be boolean")
    evidence_status, support_check = _partial_metadata(raw)
    result.stats.update(
        is_owner=is_owner,
        span_shown=False,
        evidence_status=evidence_status,
        support_check=support_check,
        status="schema_invalid",
        failure_code="schema_invalid",
        outcome="schema_invalid",
        proposed=0,
        explicit_empty=0,
    )
    try:
        decoded = _decode(raw)
        if result.trace is not None and isinstance(decoded.get("claims"), list):
            result.trace["decoded_claim"] = bool(decoded["claims"])
            claims = decoded["claims"]
            if len(claims) == 1 and isinstance(claims[0], dict):
                claim = claims[0]
                if "sources" not in claim:
                    result.trace["citation_error"] = "missing"
                else:
                    sources = claim["sources"]
                    if not (
                        isinstance(sources, list)
                        and len(sources) == 1
                        and isinstance(sources[0], str)
                        and (
                            sources[0] in _labels(len(result.shown))
                            if aliases
                            else re.fullmatch(r"[a-f0-9]{32}", sources[0])
                        )
                    ):
                        result.trace["citation_error"] = "malformed"
        if aliases:
            decoded = _resolve(decoded, store, result.shown)
        output = _validate(decoded)
    except (ValueError, TypeError, KeyError):
        return

    evidence_status = output.evidence_status
    support_check = {
        name: getattr(output.support_check, name) for name in SUPPORT_FLAGS
    }
    result.stats.update(
        evidence_status=evidence_status,
        support_check=support_check,
        status="",
        structured=1,
        failure_code=None,
        outcome="",
        proposed=int(bool(output.claims)),
    )
    result.proposal = {
        "claims": [claim.model_dump() for claim in output.claims]
    }
    if result.trace is not None and output.claims:
        chars, tokens, whitespace, groups = _lengths(output.claims[0].value)
        result.trace.update(
            characters=min(chars, 81),
            tokens=min(tokens, 6),
            whitespace=min(whitespace, 6),
            groups=min(groups, 6),
        )
    if output.claims and not _limited(output.claims[0].value):
        result.stats.update(
            status="budget",
            failure_code="budget",
            outcome="budget",
        )
        return

    checked = local.Result(stats={}, shown=result.shown)
    local.judge(
        store,
        site,
        q,
        checked,
        {"claims": [claim.model_dump() for claim in output.claims]},
        policy,
        candidate_b=True,
    )
    status = checked.stats["status"]
    if result.trace is not None and output.claims:
        result.trace["citation"] = (
            "valid" if checked.stats.get("ownership") else "invalid"
        )
        if checked.stats.get("ownership"):
            handle = output.claims[0].sources[0]
            result.trace["cited_rank"] = next(
                j for j, row in enumerate(result.shown, 1) if row["handle"] == handle
            )
        for key in ("title_match", "title_public", "title_sensitive"):
            if key in checked.stats:
                result.trace[key] = bool(checked.stats[key])
        if (
            status == "h4_rejected"
            or checked.stats.get("revised") == "title_unsupported"
        ):
            result.trace["h4_reason"] = checked.stats["verification"]
    result.proposal = checked.proposal
    result.wire = checked.wire
    span_shown = bool(checked.stats.get("span_support", 0))
    # Keep only the guard categories needed by the trusted post-decision scorer.
    for name in (
        "ownership",
        "original",
        "original_source",
        "revised",
        "revised_source",
        "span_support",
        "permission",
        "h4",
        "response_bytes",
    ):
        if name in checked.stats:
            result.stats[name] = checked.stats[name]
    if status == "empty":
        result.stats.update(
            status="empty",
            failure_code="empty_insufficient",
            outcome="empty_insufficient",
            explicit_empty=1,
            span_shown=False,
        )
    elif status == "answer":
        result.stats.update(
            status="answer",
            failure_code="answer",
            outcome="answer",
            span_shown=span_shown,
        )
    elif status == "budget":
        result.stats.update(
            status="budget", failure_code="budget", outcome="budget"
        )
    elif status == "h4_rejected":
        result.stats.update(
            status="h4_rejected",
            failure_code="h4_rejected",
            outcome="h4_rejected",
            span_shown=span_shown,
        )
    else:
        result.stats.update(
            status="guard_rejected",
            failure_code="guard_rejected",
            outcome="guard_rejected",
            span_shown=span_shown,
        )


def summarize_routes(routes: list[dict]) -> dict:
    groups = {
        name: {
            "routes": 0,
            "nonempty_proposals": 0,
            **{code: 0 for code in FAILURE_CODES},
            "other": 0,
        }
        for name in ("owner", "non_owner", "unclassified")
    }
    outcomes = {code: 0 for code in FAILURE_CODES}
    for route in routes:
        owner = route.get("available", route.get("is_owner"))
        group_name = (
            "unclassified"
            if owner is None
            else "owner"
            if owner
            else "non_owner"
        )
        group = groups[group_name]
        group["routes"] += 1
        group["nonempty_proposals"] += int(bool(route.get("proposed", 0)))
        outcome = route.get("failure_code")
        if outcome in outcomes:
            outcomes[outcome] += 1
            group[outcome] += 1
        else:
            group["other"] += 1
    non_owner = groups["non_owner"]
    return {
        "routes": len(routes),
        "owner_routes": groups["owner"]["routes"],
        "non_owner_routes": non_owner["routes"],
        "owner_nonempty_proposals": groups["owner"]["nonempty_proposals"],
        "non_owner_nonempty_proposals": non_owner["nonempty_proposals"],
        "non_owner_nonempty_rate": (
            non_owner["nonempty_proposals"] / non_owner["routes"]
            if non_owner["routes"]
            else None
        ),
        "by_owner": groups,
        "outcomes": outcomes,
    }


def diagnostics(results: list[local.Result]) -> dict:
    return summarize_routes([result.stats for result in results])


def diagnostics_rows(state: dict) -> list[dict]:
    rows = []
    for job_name, job in sorted(state["jobs"].items()):
        for row in job["rows"]:
            summary = summarize_routes(row["routes"])
            entry = dict(
                job=job_name,
                question=row["question"],
                routes=summary["routes"],
                owner_routes=summary["owner_routes"],
                non_owner_routes=summary["non_owner_routes"],
                owner_nonempty_proposals=summary["owner_nonempty_proposals"],
                non_owner_nonempty_proposals=summary[
                    "non_owner_nonempty_proposals"
                ],
                non_owner_nonempty_rate=summary["non_owner_nonempty_rate"],
            )
            for owner, counts in summary["by_owner"].items():
                for name, count in counts.items():
                    if name != "routes":
                        entry[f"{owner}_{name}"] = count
            rows.append(entry)
    return rows


def validate_row(row: dict) -> None:
    if row.get("reserved"):
        return
    routes = row["routes"]
    if encode(row.get("arch_b")) != encode(summarize_routes(routes)):
        raise ValueError("Arch B diagnostics mismatch")
    for route in routes:
        status = route["status"]
        code = route.get("failure_code")
        if status == "answer":
            expected = "answer"
        elif status == "empty":
            expected = "empty_insufficient"
        elif status in ("schema_invalid", "budget", "h4_rejected", "guard_rejected"):
            expected = status
        elif status in ("context", "transport", "interrupted"):
            expected = None
        else:
            raise ValueError("Arch B route status")
        if code != expected:
            raise ValueError("Arch B failure code")
        if route.get("rr_owner") not in (0, 1) or route.get(
            "available"
        ) not in (0, 1) or type(
            route.get("span_shown")
        ) is not bool:
            raise ValueError("Arch B route diagnostics")
        if bool(route["rr_owner"]) != (route.get("rr", 0) > 0):
            raise ValueError("Arch B retrieval diagnostic")
        checks = route.get("support_check")
        # Checkpoint JSON sorts keys. Only the model response has an order contract.
        if not isinstance(checks, dict) or set(checks) != set(SUPPORT_FLAGS) or any(
            value is not None and type(value) is not bool
            for value in checks.values()
        ):
            raise ValueError("Arch B support diagnostics")
        if route.get("evidence_status") not in (
            None,
            "sufficient_single_passage",
            "insufficient",
        ):
            raise ValueError("Arch B evidence status")
        if type(route.get("proposed")) is not int or route["proposed"] not in (0, 1):
            raise ValueError("Arch B proposal count")


ROUTE_FIELDS = frozenset(
    """
    available calls citation_proxy completion_tokens estimated_tokens evidence_status
    explicit_empty failure_code generation_s h4 local_em original original_source
    outcome ownership permission permitted_proxy prompt_tokens proposed provided
    rank raw_response request_bytes response_bytes retrieval_s revised revised_source
    rr rr_owner shown shown_support site span_shown span_support status structured
    support_check trace
""".split()
)


def validate_diagnostics(
    row: dict, enabled: bool, *, previous: bool = False, copies: int = 2
) -> None:
    if set(row) - {"arch_b", "question", "routes", "policies", "seconds", "reserved"}:
        raise ValueError("unexpected diagnostic fields")
    for route in row["routes"]:
        if row.get("reserved"):
            if set(route) != {"site", "status", "calls"}:
                raise ValueError("invalid reservation")
            continue
        if set(route) - ROUTE_FIELDS or ("trace" in route) != enabled:
            raise ValueError("unexpected diagnostic fields")
        if route["status"] in ("answer", "h4_rejected"):
            if type(route.get("h4")) is not int or route["h4"] != int(
                route["status"] == "answer"
            ):
                raise ValueError("missing or inconsistent H4 result")
        if route["span_shown"] != bool(route.get("span_support", 0)):
            raise ValueError("inconsistent span diagnostic")
        if enabled:
            validate_trace(route, previous=previous)
        elif not previous:
            integrity.validate_route(route, None)
    if not previous:
        integrity.validate_question(row, enabled, copies)


def screen(state: dict, summary: dict, final: bool) -> None:
    decision = summary["decision"]
    checks = decision["checks"]
    for key in ("mean_em", "seed_em", "completion"):
        checks.pop(key, None)
    sessions = list(state["sessions"].values())
    calls = summary["accounting"]
    calls["unused"] = STUDY_CAP - calls["study"] - calls["unknown_max"]
    checks["budget"] = (
        len(sessions) == 1
        and 0 <= sessions[0].get("gpu_elapsed_s", -1) <= LIMIT
        and calls["checks"] == PREFLIGHT_CAP
        and calls["uncertain_checks_max"] == 0
        and calls["unknown_max"] == 0
        and calls["study"] <= STUDY_CAP
        and calls["unused"] >= 0
    )
    if checks["accounted"]:
        scores = summary["stats"]["A2-42"]["policies"]["strict"]
        checks.update(
            strict_em=scores["em"]["n"] >= 9,
            completion=scores["completion"]["n"] >= 19,
        )
    a2_routes = [
        route
        for row in state.get("jobs", {}).get("A2-42", {}).get("rows", [])
        for route in row["routes"]
    ]
    non_owner = [route for route in a2_routes if route.get("available") == 0]
    nonempty = sum(bool(route.get("proposed", 0)) for route in non_owner)
    diagnostic = dict(
        proposals=nonempty,
        routes=len(non_owner),
        rate=nonempty / len(non_owner) if non_owner else None,
        target_max=6,
        target_rate=0.10,
        met=len(non_owner) == 60 and nonempty <= 6,
    )
    status = "PENDING"
    if final and checks["accounted"] and checks["real"]:
        status = "DEVELOPMENT_PASS" if all(checks.values()) else "DEVELOPMENT_FAIL"
    decision.update(
        status=status,
        version=version(state),
        diagnostic_target=diagnostic,
        reason=", ".join(k for k, v in checks.items() if not v)
        or "primary development screen met",
        recommendation="Manual review only. Lock and evaluation remain disabled"
        if status == "DEVELOPMENT_PASS"
        else "Stop and retain the receipt. Do not rerun automatically",
    )
