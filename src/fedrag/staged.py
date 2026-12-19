"""Local staged inference. Only serialized packets enter the reducer."""

import json
import os
import resource
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from typing import Callable, Literal

import torch
import yaml
from pydantic import Field, PositiveInt, model_validator

from . import endpoint
from .aggregation import aggregate
from .generation import (
    DIRECT_ANSWER_CONTRACT_VERSION,
    RejectedPacket,
    Silo,
    StructuredOutputError,
    generation_schema,
    generator,
    schema_fingerprint,
    system_prompt,
)
from .grounding import fit, verified, verify_evidence_v2, verify_relation
from .retrieval import Encoder, Store, checksum
from .schema import Document, Packet, Query, Settings, Strict, digest, models


class Service(Strict):
    url: str
    model: str = Field(min_length=1)
    revision: str = Field(min_length=1)
    key_env: str | None = None

    def connect(self):
        return endpoint.loopback_client(
            self.url, os.environ[self.key_env] if self.key_env else None
        )


class Profile(Strict):
    profile: Literal["laptop", "research"]
    fixture: Path
    settings: Settings
    services: list[Service] = []
    workers: PositiveInt = 1
    threads: PositiveInt = 1
    generation_memory_wait_seconds: float = Field(
        ge=0, allow_inf_nan=False, default=120
    )
    generation_memory_poll_seconds: PositiveInt = 5
    generation_memory_stable_samples: PositiveInt = 3

    @model_validator(mode="after")
    def validate_profile(self):
        c = self.settings
        if (
            c.encoder == "tiny"
            or c.generator != "endpoint"
            or c.algorithm != "frozen"
            or c.dataset != "demo"
            or c.synthesis
            or c.rerank
            or not c.disclose
            or c.baseline != "distributed"
            or c.min_support > c.clients
        ):
            raise ValueError("Expected frozen synthetic endpoint inference")
        if self.profile == "laptop":
            if (
                c.encoder != "small"
                or c.device != "cpu"
                or c.batch != 1
                or c.retrieval != "hybrid"
                or self.workers != 1
                or self.threads > 2
                or self.services
            ):
                raise ValueError("Invalid laptop settings")
        elif len(self.services) not in (1, c.clients) or self.workers > c.clients:
            raise ValueError("Configure one shared service or one service per client")
        return self

    @classmethod
    def read(cls, path: Path):
        return cls.model_validate(yaml.safe_load(path.read_text()))

    def queries(self) -> list[Query]:
        items = json.loads((self.fixture / "queries.json").read_text())
        qs = [Query.model_validate(item) for item in items]
        if not qs or len({q.id for q in qs}) != len(qs) or any(not q.query for q in qs):
            raise ValueError("Invalid query set")
        return qs

    def corpus(self, i: int) -> Path:
        return self.fixture / f"{i}.json"

    def fingerprint(self) -> str:
        files = [
            self.fixture / "queries.json",
            *(self.corpus(i) for i in range(self.settings.clients)),
        ]
        return digest("".join(checksum(p) for p in files).encode())


def manifest(profile: Profile, run_id: str) -> dict:
    c = profile.settings
    name, revision, *_ = models[c.encoder]
    return dict(
        run_id=run_id,
        profile=profile.profile,
        clients=c.clients,
        fixture_sha256=profile.fingerprint(),
        config_sha256=digest(profile.model_dump_json().encode()),
        encoder=name,
        encoder_revision=revision,
        retrieval=c.model_dump(
            include={
                "device",
                "batch",
                "retrieval",
                "k",
                "candidates",
                "chunk",
                "overlap",
                "strategy",
            }
        ),
        min_support=c.min_support,
        max_tokens=c.max_tokens,
        threads=profile.threads,
        workers=profile.workers,
        contract=DIRECT_ANSWER_CONTRACT_VERSION,
        schema_sha256=schema_fingerprint(generation_schema(True)),
        template_sha256=checksum(Path("prompts/local.v2")),
        communication="simulated JSON payload bytes",
        query_count=len(profile.queries()),
        retrieval_clients=[],
        responses=[],
        aggregates=[],
    )


def binding(p: Profile, run_id: str, i: int, qs: list[Query]) -> dict:
    return dict(
        run=run_id,
        client=i,
        corpus=checksum(p.corpus(i)),
        config=digest(p.model_dump_json().encode()),
        queries=[digest(q.model_dump_json().encode()) for q in qs],
    )


def retrieve(
    p: Profile,
    run_id: str,
    root: Path,
    *,
    shared_encoder: Encoder | None = None,
    methods: tuple[str, ...] = (),
) -> dict:
    """Child process owns a single frozen encoder and one open index at a time."""
    torch.set_num_threads(p.threads)
    encoder = shared_encoder if shared_encoder is not None else Encoder(p.settings)
    version = encoder.version()
    qs = p.queries()
    receipts = []
    for i in range(p.settings.clients):
        path = root / str(i)
        path.mkdir(mode=0o700)
        state = binding(p, run_id, i, qs)
        payload = p.corpus(i).read_bytes()
        if digest(payload) != state["corpus"]:
            raise ValueError("Corpus changed")
        docs = [Document.model_validate(d) for d in json.loads(payload)]
        if len({d.id for d in docs}) != len(docs):
            raise ValueError("Duplicate local document")
        store = Store(path, p.settings)
        with closing(store.db):
            started = time.perf_counter()
            store.ingest(docs)
            ingestion = time.perf_counter() - started
            start = time.perf_counter()
            store.build(encoder)
            build = time.perf_counter() - start
            handles = []
            latencies = []
            extra: dict = {}
            if methods:
                # Deeper rankings stay inside the sealed client state. Reuse this index.
                state["rankings"] = {method: [] for method in methods}
                extra = dict(ingest_s=ingestion, documents=len(docs), timings={})
            for method in methods or (p.settings.retrieval,):
                store.c = p.settings.model_copy(update={"retrieval": method})
                timings = []
                for q in qs:
                    timing: dict = {}
                    start = time.perf_counter()
                    rows = (
                        store.search(q.query, timing=timing)
                        if methods
                        else store.search(q.query)
                    )
                    timing["retrieval_s"] = time.perf_counter() - start
                    timings.append(timing)
                    if methods:
                        state["rankings"][method].append([r["handle"] for r in rows])
                    if method == p.settings.retrieval:
                        handles.append([r["handle"] for r in rows[: p.settings.k]])
                        latencies.append(timing["retrieval_s"])
                if methods:
                    extra["timings"][method] = timings
            index = store.active
        state.update(
            handles=handles,
            version=version,
            index=index,
            files={
                name: checksum(path / name)
                for name in ("local.db", "index.json", "index.faiss")
            },
        )
        file = path / "state.json"
        file.write_text(json.dumps(state))
        receipts.append(
            dict(
                client=i,
                seal=checksum(file),
                index=index,
                build_s=build,
                retrieval_s=latencies,
                **extra,
            )
        )
        del store, docs, payload, rows
    return dict(
        version=version,
        receipts=receipts,
        peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )


def verify(p: Profile, run_id: str, root: Path, stage: dict, qs: list[Query]) -> None:
    receipts = stage["receipts"]
    if len(receipts) != p.settings.clients or qs != p.queries():
        raise ValueError("Incomplete stage")
    for i, receipt in enumerate(receipts):
        path = root / str(i)
        file = path / "state.json"
        if (
            receipt["client"] != i
            or checksum(file) != receipt["seal"]
            or (path / "encoder.pt").exists()
        ):
            raise ValueError("Unexpected checkpoint or stale state")
        state = json.loads(file.read_bytes())
        for key, value in binding(p, run_id, i, qs).items():
            if state[key] != value:
                raise ValueError("Stale binding")
        for name in ("local.db", "index.faiss", "index.json"):
            if checksum(path / name) != state["files"][name]:
                raise ValueError("Staged file changed")
        version, index, sha, *_ = json.loads((path / "index.json").read_bytes())
        if (
            version != stage["version"]
            or version != state["version"]
            or index != receipt["index"]
            or index != state["index"]
            or sha != state["files"]["index.faiss"]
            or len(state["handles"]) != len(qs)
        ):
            raise ValueError("Index mismatch")


def local_response(
    p: Profile,
    root: Path,
    receipt: dict,
    number: int,
    wire: bytes,
    metrics: dict,
    *,
    study: bool = False,
    grounded: bool = False,
    screen: bool = False,
    verify_both: bool = False,
    minimal: bool = False,
    relations: bool = False,
) -> bytes:
    """The service boundary for a future isolated silo implementation."""
    i = receipt["client"]
    q = Query.model_validate_json(wire)
    path = root / str(i)
    state_bytes = (path / "state.json").read_bytes()
    if digest(state_bytes) != receipt["seal"]:
        raise ValueError("Staged references changed")
    state = json.loads(state_bytes)
    if (
        state["client"] != i
        or state["queries"][number] != digest(wire)
        or checksum(path / "local.db") != state["files"]["local.db"]
    ):
        raise ValueError("Wrong local state")
    store = Store(path, p.settings)
    with closing(store.db):
        rows = [store.resolve(h) for h in state["handles"][number]]
        if any(
            r is None or r["model"] != state["version"] or r["idx"] != state["index"]
            for r in rows
        ):
            raise ValueError("Stale citation")

        if study:
            rows = rows[: p.settings.k]
            metrics.update(
                effective_k=None if rows else 0,
                budget_tokens=None,
                verifier_rejected=None,
                verifier_s=None,
            )
            if rows:
                prompt = system_prompt(
                    generation_schema(True),
                    synthesis=False,
                    direct_answer=True,
                    qwen=True,
                    grounded=grounded,
                    minimal=minimal,
                )
                with p.services[0].connect() as api:
                    rows, count = fit(api, prompt, q.query, rows, p.settings.max_tokens)
                metrics.update(effective_k=len(rows), budget_tokens=count)

        def generate(q: str, evidence: list[dict]) -> dict:
            service = p.services[i % len(p.services)] if p.services else None
            with service.connect() if service else endpoint.client() as api:
                model = service.model if service else endpoint.model_id()
                local = generator(
                    p.settings,
                    direct_answer=True,
                    grounded=grounded,
                    minimal=minimal,
                    local_api=api,
                    local_model=model,
                    metrics=metrics,
                )
                result = local(q, evidence)
                if (
                    study
                    and (metrics.get("prompt_tokens") or 0) + p.settings.max_tokens
                    > 2048
                ):
                    raise ValueError("Server prompt exceeded reserved budget")
                return result

        packet = Silo(i, store, generate).answer(q, rows)
        if screen or verify_both or relations:
            start = time.perf_counter()
            metrics["verifier_rejected"] = not verified(q.query, packet, rows)
            metrics["verifier_s"] = time.perf_counter() - start
        if verify_both:
            start = time.perf_counter()
            result = verify_evidence_v2(q.query, packet, rows)
            metrics["improved_verifier_s"] = time.perf_counter() - start
            metrics["improved_verifier_rejected"] = not result["accepted"]
            metrics["improved_verifier_reason"] = result["reason"]
        if relations:
            start = time.perf_counter()
            result = verify_relation(q.query, packet, rows)
            metrics["relation_verifier_s"] = time.perf_counter() - start
            metrics["relation_verifier_rejected"] = not result["accepted"]
            metrics["relation_verifier_reason"] = result["reason"]
        if any(
            store.resolve(h) is None for claim in packet.claims for h in claim.sources
        ):
            raise ValueError("Invalid local citation")
        metrics.update(
            egress_valid=True,
            citations_valid=True if packet.claims else None,
            abstained=packet.abstain,
            empty_retrieval=not rows,
        )
        return packet.model_dump_json().encode()


def coordinate(p: Profile, qs: list[Query], report: dict, send: Callable) -> list[dict]:
    """Dispatch query bytes. Neither source records nor retrieval state enter here."""

    def invoke(i: int):
        metric: dict = dict(
            client=i,
            query_number=number,
            query_bytes=len(wire),
            response_bytes=0,
            prompt_tokens=None,
            completion_tokens=None,
            completion_attempts=0,
            completion_responses=0,
            completion_s=None,
            abstained=None,
            egress_valid=None,
            citations_valid=None,
            failure=None,
        )
        start = time.perf_counter()
        try:
            frame = send(i, number, wire, metric)
            metric["response_bytes"] = len(frame)
            packet = Packet.model_validate_json(frame)
            if (
                packet.client_id != i
                or packet.query_id != q.id
                or packet.model_version != "endpoint"
            ):
                raise ValueError("Unexpected sender")
            return packet, metric
        except RejectedPacket as exc:
            failure = (
                "invalid_citation"
                if metric.get("fault") == "invalid_citation"
                else "egress_rejection"
            )
            metric.update(
                egress_valid=False,
                failure=failure,
                egress_reason=exc.reason,
                **exc.diagnostics,
            )
        except StructuredOutputError as exc:
            metric["failure"] = exc.stage
        except (ValueError, RuntimeError, TypeError, KeyError, IndexError):
            metric["failure"] = "generation_or_validation"
        finally:
            metric["generation_stage_s"] = time.perf_counter() - start
        return None, metric

    answers = []
    for number, q in enumerate(qs):
        wire = q.model_dump_json().encode()
        clients = range(p.settings.clients)
        if p.workers == 1:
            results = []
            for i in clients:
                result = invoke(i)
                report["responses"].append(result[1])
                results.append(result)
        else:
            with ThreadPoolExecutor(max_workers=p.workers) as pool:
                results = list(pool.map(invoke, clients))
            report["responses"].extend(m for _, m in results)
        packets = [packet for packet, _ in results if packet is not None]
        start = time.perf_counter()
        answer = aggregate(q, packets, p.settings.min_support)
        answers.append(answer)
        report["aggregates"].append(
            dict(
                query_number=number,
                aggregation_s=time.perf_counter() - start,
                participants=answer["participants"],
                conflict=bool(answer["conflicts"]),
                abstained=answer["abstain"] if len(packets) == len(clients) else None,
                supporting_clients=[sorted(a["sources"]) for a in answer["claims"]],
            )
        )

    return answers


def summarize(report: dict) -> None:
    rows = report["responses"]
    report.update(
        client_queries_planned=report["clients"] * report["query_count"],
        client_queries_processed=len(rows),
        generation_failures=sum(m["failure"] is not None for m in rows),
        local_abstentions=sum(m["abstained"] is True for m in rows),
        valid_packets=sum(m["failure"] is None for m in rows),
        global_abstentions=sum(a["abstained"] is True for a in report["aggregates"]),
        complete_queries=sum(a["abstained"] is not None for a in report["aggregates"]),
    )
    for field in (
        "query_bytes",
        "response_bytes",
        "completion_attempts",
        "completion_responses",
    ):
        report[field] = sum(row[field] for row in rows)
    for field in ("prompt_tokens", "completion_tokens"):
        values = [row[field] for row in rows if row["completion_attempts"]]
        report[field] = sum(values) if None not in values else None
