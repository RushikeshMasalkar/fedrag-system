import re
from enum import Enum

from pydantic import ValidationError

from .schema import Output, Packet, Settings, words


class EgressReason(str, Enum):
    UNKNOWN_CITATION = "unknown_citation"
    CITATION_OWNERSHIP_FAILURE = "citation_ownership_failure"
    COMPLETE_SOURCE_OVERLAP = "complete_source_overlap"
    EXCESSIVE_SEQUENCE_OVERLAP = "excessive_sequence_overlap"
    NORMALIZED_SOURCE_OVERLAP = "normalized_source_overlap"
    INVALID_PACKET_SCHEMA = "invalid_packet_schema"
    DISCLOSURE_LIMIT_EXCEEDED = "disclosure_limit_exceeded"
    INVALID_CLAIM = "invalid_claim"
    OTHER_EGRESS_REJECTION = "other_egress_rejection"


class EgressRejection(ValueError):
    """Typed policy failure; export only reason and bounded diagnostics."""

    def __init__(self, reason: EgressReason, cause: Exception | None = None) -> None:
        super().__init__(reason.value)
        self.reason = reason
        self.cause = cause
        self.diagnostics: dict[str, str] = {}


def bucket(n: int) -> str:
    return (
        "1"
        if n == 1
        else "2-4"
        if n <= 4
        else "5-8"
        if n <= 8
        else "9-16"
        if n <= 16
        else "17+"
    )


def overlap(
    reason: EgressReason,
    kind: str,
    tokens: list[str],
    parts: list[list[str]],
    match: list[str],
) -> EgressRejection:
    compact = reason == EgressReason.NORMALIZED_SOURCE_OVERLAP

    def render(seq):
        return "".join(seq) if compact else " " + " ".join(seq) + " "

    location = next(
        (
            "value" if i % 2 else "key"
            for i, part in enumerate(parts)
            if render(match) in render(part)
        ),
        "across_fields",
    )
    error = EgressRejection(reason, ValueError(reason.value))
    error.diagnostics = dict(
        source_type=kind,
        source_length=bucket(len(tokens)),
        claim_length=bucket(sum(map(len, parts))),
        match_location=location,
        match_extent="partial"
        if reason == EgressReason.EXCESSIVE_SEQUENCE_OVERLAP
        else "full",
    )
    return error


class EgressGuard:
    def __init__(self, c: Settings):
        self.c = c

    def approve(
        self, raw: dict, handles: set[str], sources, client: int, qid: str
    ) -> Packet:
        try:
            data = Output.model_validate(raw)
        except ValidationError as exc:
            reason = (
                EgressReason.INVALID_CLAIM
                if any(error["loc"][0] == "claims" for error in exc.errors())
                else EgressReason.INVALID_PACKET_SCHEMA
            )
            raise EgressRejection(reason, exc) from exc
        claims = data.claims if self.c.disclose else []
        for claim in claims:
            if not set(claim.sources) <= handles:
                unknown = set(claim.sources) - handles
                if unknown:
                    raise EgressRejection(
                        EgressReason.UNKNOWN_CITATION,
                        ValueError("citation handle absent from retrieved evidence"),
                    )
                raise EgressRejection(
                    EgressReason.CITATION_OWNERSHIP_FAILURE,
                    ValueError("citation ownership could not be established"),
                )
            for pattern in self.c.redact:
                for field in ("key", "value"):
                    try:
                        setattr(
                            claim,
                            field,
                            re.sub(
                                pattern,
                                "[redacted]",
                                getattr(claim, field),
                                flags=re.IGNORECASE,
                            ),
                        )
                    except re.error as exc:
                        raise EgressRejection(
                            EgressReason.OTHER_EGRESS_REJECTION, exc
                        ) from exc
            if len(claim.key) > 160 or len(claim.value) > 160:
                raise EgressRejection(
                    EgressReason.DISCLOSURE_LIMIT_EXCEEDED,
                    ValueError("claim field exceeds disclosure limit"),
                )
        if claims:
            n = self.c.sequence
            parts = [words(s) for item in claims for s in (item.key, item.value)]
            flat = sum(parts, [])
            joined = " " + " ".join(flat) + " "
            grams = {tuple(flat[i : i + n]) for i in range(len(flat) - n + 1)}
            for source in sources:
                kind, text = (
                    source if isinstance(source, tuple) else ("unknown", source)
                )
                tokens = words(text)
                if not tokens:
                    continue
                source_phrase = " " + " ".join(tokens) + " "
                if source_phrase in joined:
                    raise overlap(
                        EgressReason.COMPLETE_SOURCE_OVERLAP,
                        kind,
                        tokens,
                        parts,
                        tokens,
                    )
                for i in range(len(tokens) - n + 1):
                    if tuple(tokens[i : i + n]) in grams:
                        raise overlap(
                            EgressReason.EXCESSIVE_SEQUENCE_OVERLAP,
                            kind,
                            tokens,
                            parts,
                            tokens[i : i + n],
                        )
                if len("".join(tokens)) >= 12 and "".join(tokens) in "".join(flat):
                    raise overlap(
                        EgressReason.NORMALIZED_SOURCE_OVERLAP,
                        kind,
                        tokens,
                        parts,
                        tokens,
                    )
        try:
            return Packet.model_validate(
                dict(
                    client_id=client,
                    query_id=qid,
                    claims=[x.model_dump() for x in claims],
                    model_version=self.c.generator,
                )
            )
        except ValidationError as exc:
            raise EgressRejection(EgressReason.INVALID_PACKET_SCHEMA, exc) from exc
