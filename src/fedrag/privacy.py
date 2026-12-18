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
    """Typed policy failure; only ``reason`` is safe to export."""

    def __init__(
        self, reason: EgressReason, cause: Exception | None = None
    ) -> None:
        super().__init__(reason.value)
        self.reason = reason
        self.cause = cause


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
                tokens = words(source)
                if not tokens:
                    continue
                source_phrase = " " + " ".join(tokens) + " "
                if source_phrase in joined:
                    raise EgressRejection(
                        EgressReason.COMPLETE_SOURCE_OVERLAP,
                        ValueError("complete source overlap"),
                    )
                if any(
                    tuple(tokens[i : i + n]) in grams
                    for i in range(len(tokens) - n + 1)
                ):
                    raise EgressRejection(
                        EgressReason.EXCESSIVE_SEQUENCE_OVERLAP,
                        ValueError("excessive token sequence overlap"),
                    )
                if (
                    len("".join(tokens)) >= 12
                    and "".join(tokens) in "".join(flat)
                ):
                    raise EgressRejection(
                        EgressReason.NORMALIZED_SOURCE_OVERLAP,
                        ValueError("normalized source overlap"),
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
            raise EgressRejection(
                EgressReason.INVALID_PACKET_SCHEMA, exc
            ) from exc
