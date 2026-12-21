"""Site-local retrieval, prompt budgeting and guarded egress."""

import math
import time
from collections.abc import Callable

import httpx

from . import endpoint
from .coordination import Envelope, normalized
from .generation import Silo, generation_schema, generator, reranker, system_prompt
from .grounding import fit, verified
from .pilot import Pilot, verify_weights
from .retrieval import Store
from .schema import Query, words

CHAIN = (
    '\nFor two linked facts use key "bridge" for the intermediate entity, '
    'and key "via ENTITY" for the answer supported through that entity, replacing ENTITY '
    'with its exact name. Report only supported links. Direct answers use key "answer".'
)


class Service:
    def __init__(self, c: Pilot, api: httpx.Client | None = None):
        self.c = c
        self.calls: dict = dict(completion_attempts=0, completion_responses=0)
        self.api = api
        self.rank: Callable | None = None
        if c.rerank:
            verify_weights("reranker")
            score = reranker(c)

            def checked(q: str, d: str) -> float:
                # Byte-level BPE upper bound, including fixed control text.
                if len(q.encode()) + len(d.encode()) + 512 > 32768:
                    raise ValueError("reranking budget exceeded")
                result = score(q, d)
                if not math.isfinite(result):
                    raise ValueError("invalid reranking score")
                return result

            self.rank = checked
        self.system = ""
        if c.contract == "retrieval":
            return
        direct = c.contract == "direct"
        remote = c.generator == "endpoint"
        if remote and api is None:
            raise ValueError("missing local transport")
        self.system = system_prompt(
            generation_schema(direct),
            synthesis=False,
            direct_answer=direct,
            qwen=True,
            grounded=direct,
            minimal=direct,
        )
        if not remote:
            self.system = "mock-v1"
        self.generate = generator(
            c,
            direct_answer=direct,
            grounded=direct and remote,
            minimal=direct and remote,
            local_api=api,
            local_model=c.model_alias,
            metrics=self.calls,
        )

    def respond(
        self, i: int, store: Store, q: Query, stats: dict, observe: Callable
    ) -> bytes:
        start = time.perf_counter()
        rows = store.search(q.query, timing=stats)
        stats.update(
            retrieval_s=time.perf_counter() - start,
            candidates=len(rows),
            requested=self.c.k,
            effective=min(self.c.k, len(rows)),
            rerank_s=0.0,
        )
        if self.rank:
            rank = self.rank
            start = time.perf_counter()
            rows = sorted(rows, key=lambda r: -rank(q.query, r["text"]))
            stats["rerank_s"] = time.perf_counter() - start
        evidence = rows[: self.c.evidence] if self.c.contract != "retrieval" else []
        text = q.query + (CHAIN if self.c.contract == "chain.v1" else "")
        if evidence and self.api:
            evidence, stats["prompt_estimate"] = fit(
                self.api, self.system, text, evidence, self.c.max_tokens
            )
        stats.update(
            excluded=min(len(rows), self.c.evidence) - len(evidence)
            if self.c.contract != "retrieval"
            else 0,
            provided=len(evidence),
        )

        def invoke(q: str, evidence: list[dict]) -> dict:
            return self.generate(text, evidence)

        start = time.perf_counter()
        p = Silo(i, store, invoke).answer(q, evidence)
        stats["generation_guard_s"] = time.perf_counter() - start
        packet = self.screen(q, p, evidence, stats)
        wire = (
            Envelope(protocol="clean-claims.v1", packet=packet)
            .model_dump_json()
            .encode()
        )
        observe(rows[: self.c.k], packet)
        return wire

    def screen(self, q: Query, p, evidence: list, stats: dict):
        passed = []
        for claim in p.claims:
            key = normalized(claim.key)
            cited = [r for r in evidence if r["handle"] in claim.sources]
            if key.startswith("via ") and self.c.contract == "chain.v1":
                terms = set(words(key[4:])) | set(words(claim.value))
                ok = all(terms <= set(words(r["text"])) for r in cited)
            else:
                ok = verified(
                    q.query, p.model_copy(update={"claims": [claim]}), evidence
                )
            if ok:
                passed.append(claim)
        keys = [normalized(a.key) for a in passed]
        stats["filtered"] = len(p.claims) - len(passed)
        if len(keys) != len(set(keys)):
            stats["local"] = "contradiction"
            passed = []
        else:
            stats["local"] = (
                "direct" if "answer" in keys else "partial" if keys else "insufficient"
            )
        packet = p.model_copy(update={"claims": passed})
        return packet


def transport(c: Pilot) -> httpx.Client | None:
    return (
        endpoint.client()
        if c.generator == "endpoint" and c.contract != "retrieval"
        else None
    )
