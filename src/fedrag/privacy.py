import re

from .schema import Output, Packet, Settings, words


class EgressGuard:
    def __init__(self, c: Settings):
        self.c = c

    def approve(
        self, raw: dict, handles: set[str], sources, client: int, qid: str
    ) -> Packet:
        data = Output.model_validate(raw)
        claims = data.claims if self.c.disclose else []
        for claim in claims:
            if not set(claim.sources) <= handles:
                raise ValueError("unknown citation")
            for pattern in self.c.redact:
                for field in ("key", "value"):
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
                if (
                    " " + " ".join(tokens) + " " in joined
                    or any(
                        tuple(tokens[i : i + n]) in grams
                        for i in range(len(tokens) - n + 1)
                    )
                    or (len("".join(tokens)) >= 12 and "".join(tokens) in "".join(flat))
                ):
                    raise ValueError("source overlap")
        return Packet.model_validate(
            dict(
                client_id=client,
                query_id=qid,
                claims=[x.model_dump() for x in claims],
                model_version=self.c.generator,
            )
        )
