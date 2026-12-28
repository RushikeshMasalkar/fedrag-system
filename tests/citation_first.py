"""Test-only citation-first.v1 wire contract. No transport or inference."""

import json
from typing import Literal

from pydantic import Field

from fedrag.schema import Short, Strict
from fedrag.track_a import arch_b
from fedrag.track_a.arch_b import model_schema as control_schema

CONTROL = ("key", "value", "sources")
TREATMENT = ("key", "sources", "value")
OUTER = ("evidence_status", "support_check", "claims")


def schema(count: int) -> dict:
    """Keep even the required array unchanged. Only permute properties."""
    result = control_schema(count)
    claim = result["$defs"]["DirectAnswerV4Claim"]
    claim["properties"] = {key: claim["properties"][key] for key in TREATMENT}
    return result


class _PositionClaim(Strict):
    key: Literal["answer"]
    sources: list[str] = Field(min_length=1, max_length=1)
    value: Short


class _Response(Strict):
    evidence_status: Literal["sufficient_single_passage", "insufficient"]
    support_check: arch_b.SupportCheck
    claims: list[_PositionClaim] = Field(max_length=1)


def normalize(raw: str, count: int) -> dict:
    """Require original JSON text. Leave binding, budgets and judgment to v4."""
    labels = arch_b._labels(count)
    if not isinstance(raw, str):
        raise ValueError("original response text required")
    data = json.loads(raw, object_pairs_hook=arch_b._unique_pairs)
    if not isinstance(data, dict) or tuple(data) != OUTER:
        raise ValueError("invalid response order")
    checks = data["support_check"]
    if not isinstance(checks, dict) or tuple(checks) != arch_b.SUPPORT_FLAGS:
        raise ValueError("invalid support order")
    claims = data["claims"]
    if not isinstance(claims, list) or any(
        not isinstance(c, dict) or tuple(c) != TREATMENT for c in claims
    ):
        raise ValueError("invalid claim order")
    output = _Response.model_validate(data, strict=True)
    if output.model_dump() != data:
        raise ValueError("nonliteral response")
    if bool(claims) != (output.evidence_status == "sufficient_single_passage"):
        raise ValueError("inconsistent evidence status")
    if claims and (not all(checks.values()) or claims[0]["sources"][0] not in labels):
        raise ValueError("invalid support or label")
    # Reuse only literal decoded members after validation, including the source list.
    return data | {"claims": [{key: c[key] for key in CONTROL} for c in claims]}
