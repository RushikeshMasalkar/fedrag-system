"""Opt-in clean pilot. Never imported by the frozen evaluation runner."""

import json
from pathlib import Path
from typing import Literal

import torch
import yaml
from pydantic import Field, PositiveInt, model_validator

from .retrieval import BGE_QUERY_PREFIX, Encoder, checksum
from .schema import Settings, digest, models

WEIGHTS = {
    "small": "3c9f31665447c8911517620762200d2245a2518d6e7208acc78cd9db317e21ad",
    "base": "c7c1988aae201f80cf91a5dbbd5866409503b89dcaba877ca6dba7dd0a5167d7",
    "embedding": "0437e45c94563b09e13cb7a64478fc406947a93cb34a7e05870fc8dcd48e23fd",
    "reranker": "27cd75a405b9c1b46b59abfd88aaa209e6fed2a1972cde9b70e7659537c5e65b",
}


class Pilot(Settings):
    protocol: Literal["clean-pilot.v1"]
    experiment: str = Field(pattern=r"^[a-z0-9-]{1,60}$")
    hotpot_source: Literal["distractor-v1"] | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    wiki_documents: PositiveInt | None = None
    partition_seed: int = 42
    selected: list[int] = []
    allocation: Literal[
        "standard", "quantity", "topic", "entity", "mixed", "together", "dispersed"
    ] = "standard"
    skew: float = Field(default=1, gt=0, le=10)
    temperature: float = Field(default=0.05, gt=0, le=1)
    weight_decay: float = Field(default=0, ge=0, le=1)
    accumulate: PositiveInt = 1
    clip: float = Field(default=1, gt=0, le=100)
    sampling: Literal["lexical", "random"] = "lexical"
    in_batch: bool = False
    bf16: bool = False
    last_layers: int = Field(default=0, ge=0)
    refresh: Literal["every", "final"] = "every"
    personalize: bool = False
    families: list[Literal["small", "base", "embedding", "tiny"]] = []
    evidence: int = Field(default=5, ge=1, le=5)
    contract: Literal["direct", "chain.v1", "retrieval"] = "direct"
    policy: Literal["strict", "majority", "supermajority"] = "strict"
    model_alias: Literal["qwen3-8b", "qwen3-4b"] = "qwen3-8b"
    lr: float = Field(default=2e-5, gt=0, le=1)
    k: PositiveInt = 10
    max_tokens: PositiveInt = 256

    @model_validator(mode="after")
    def check_pilot(self):
        if self.hotpot_source and (
            self.dataset != "hotpot"
            or self.wiki_documents
            or self.limit != 10
            or self.contract != "retrieval"
            or self.algorithm not in ("frozen", "fedprox")
            or self.personalize
            or self.families
            or self.selected
            or self.rerank
            or self.partition != "iid"
            or self.allocation != "standard"
            or self.k != 10
            or self.refresh != "every"
        ):
            raise ValueError("invalid paired HotpotQA profile")
        if self.wiki_documents and (
            self.dataset != "hotpot"
            or self.partition != "iid"
            or self.allocation != "standard"
        ):
            raise ValueError("streaming supports hash IID HotpotQA only")
        if self.selected and (
            len(set(self.selected)) != len(self.selected)
            or min(self.selected) < 0
            or max(self.selected) >= self.clients
            or self.min_support > len(self.selected)
        ):
            raise ValueError("invalid selection")
        if (
            self.dataset == "feb"
            or self.fullwiki
            or self.baseline != "distributed"
            or self.limit is None
        ):
            raise ValueError("bounded distributed QA only")
        if self.families and (
            len(self.families) != self.clients or self.algorithm != "frozen"
        ):
            raise ValueError("heterogeneous comparison must be frozen")
        if self.personalize and self.algorithm not in ("fedavg", "fedprox"):
            raise ValueError("personalization requires global training")
        if self.bf16 and self.device != "cuda":
            raise ValueError("bf16 requires CUDA")
        if self.min_support > self.clients or self.k < 10 or self.max_tokens > 512:
            raise ValueError("invalid pilot budgets")
        if self.generator == "transformers" or (
            self.synthesis
            and (self.generator != "endpoint" or self.contract == "retrieval")
        ):
            raise ValueError("use local endpoint and validated claim selection only")
        if (
            self.dataset != "demo"
            and self.generator == "mock"
            and self.contract != "retrieval"
        ):
            raise ValueError("benchmark generation needs real endpoint")
        if self.contract != "retrieval" and not self.disclose:
            raise ValueError("explicit disclosure permission required")
        if self.dataset == "hotpot" and self.strategy != "paragraph":
            raise ValueError("sentence boundaries required")
        if self.algorithm != "frozen" and self.dataset == "nq":
            raise ValueError("no verified training spans for NQ")
        return self

    def signature(self):
        return digest(
            json.dumps(
                self.model_dump(mode="json", exclude={"root"}),
                sort_keys=True,
                allow_nan=False,
            ).encode()
        )


def configuration(path: str) -> Settings:
    data = yaml.safe_load(Path(path).read_text())
    return (Pilot if "protocol" in data else Settings).model_validate(data)


def verify_weights(key: str) -> None:
    from huggingface_hub import hf_hub_download

    name, rev, *_ = models[key]
    path = hf_hub_download(
        name, "model.safetensors", revision=rev, local_files_only=True
    )
    if checksum(Path(path)) != WEIGHTS[key]:
        raise ValueError("weight checksum mismatch")


class CheckedEncoder(Encoder):
    def __init__(self, c: Settings):
        if c.device == "cuda" and not torch.cuda.is_available():
            raise ValueError("CUDA unavailable")
        if c.encoder != "tiny":
            verify_weights(c.encoder)
        super().__init__(c)
        if next(self.parameters()).device.type != c.device:
            raise ValueError("incorrect encoder device")
        self.width = 128 if c.encoder == "tiny" else models[c.encoder][3]
        self.pool = {"tiny": "projection", "embedding": "lasttoken"}.get(
            c.encoder, "cls"
        )
        if c.encoder != "tiny" and self.net[1].pooling_mode != self.pool:
            raise ValueError("pooling mismatch")

    def forward(self, texts: list[str], query=False):
        if self.c.encoder != "tiny":
            prefix = (
                (
                    "Instruct: Retrieve relevant passages that answer the query\nQuery: "
                    if self.c.encoder == "embedding"
                    else BGE_QUERY_PREFIX
                )
                if query
                else ""
            )
            ids = self.net.tokenizer([prefix + t for t in texts], truncation=False)[
                "input_ids"
            ]
            if max(map(len, ids)) > min(
                self.net.max_seq_length, models[self.c.encoder][4]
            ):
                raise ValueError("encoder token budget exceeded")
        y = super().forward(texts, query)
        if (
            y.shape != (len(texts), self.width)
            or not torch.isfinite(y).all()
            or (y.norm(dim=1) - 1).abs().max() > 1e-4
        ):
            raise ValueError("invalid embeddings")
        return y


GENERATORS = {
    "qwen3-8b": dict(
        repo="lmstudio-community/Qwen3-8B-GGUF",
        revision="07ebe812301319d9947477e3a94ab8aa587bb3af",
        filename="Qwen3-8B-Q4_K_M.gguf",
        size=5027783968,
        sha256="a7676d257b10f3ce23aedba45e64ba61a5aa295f0009d87c5627f6c026a8f35f",
    ),
    "qwen3-4b": dict(
        repo="lmstudio-community/Qwen3-4B-GGUF",
        revision="aaffcf9c16d545f8a889846b98676ddf359aa9e9",
        filename="Qwen3-4B-Q4_K_M.gguf",
        size=2497280704,
        sha256="d0c2ac093a77c402f2ddc23a64f68b7c70cfef151899b33e3a6066247104ced3",
    ),
}


def generator_file(alias: str, path: Path) -> dict:
    pin = GENERATORS[alias]
    if path.stat().st_size != pin["size"] or checksum(path) != pin["sha256"]:
        raise ValueError("GGUF integrity failure")
    return pin
