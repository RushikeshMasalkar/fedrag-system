import hashlib
import re
from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, PositiveInt, model_validator

models = yaml.safe_load(Path("configs/models.yaml").read_text())


def digest(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def words(s: str) -> list[str]:
    return re.findall(r"\w+", s.casefold())


class Strict(BaseModel):
    model_config = ConfigDict(
        extra="forbid", hide_input_in_errors=True, str_strip_whitespace=True
    )


class Settings(Strict):
    clients: PositiveInt = 5
    seed: int = 42
    encoder: Literal["tiny", "small", "base", "embedding"] = "tiny"
    generator: Literal["mock", "endpoint", "transformers"] = "mock"
    device: Literal["cuda", "cpu"] = "cpu"
    retrieval: Literal["dense", "bm25", "hybrid"] = "hybrid"
    rerank: bool = False
    synthesis: bool = False
    disclose: bool = False
    redact: list[str] = []
    sequence: PositiveInt = 8
    min_support: PositiveInt = 1
    k: PositiveInt = 4
    candidates: PositiveInt = 20
    chunk: PositiveInt = 180
    overlap: int = Field(ge=0, default=30)
    strategy: Literal["words", "paragraph"] = "words"
    max_tokens: PositiveInt = 512
    algorithm: Literal["fedavg", "fedprox", "local", "frozen"] = "frozen"
    epochs: PositiveInt = 1
    rounds: PositiveInt = 1
    pairs: PositiveInt = 64
    negatives: PositiveInt = 4
    batch: PositiveInt = 2
    optimizer: Literal["adamw", "sgd"] = "adamw"
    lr: float = Field(gt=0, default=0.005)
    mu: float = Field(ge=0, default=0.01)
    update_protection: Literal["plain"] = "plain"
    fraction: float = Field(gt=0, le=1, default=1)
    dataset: Literal["demo", "hotpot", "nq", "feb"] = "demo"
    limit: PositiveInt | None = 100
    partition: Literal["iid", "mild", "moderate", "strong"] = "iid"
    baseline: Literal["distributed", "independent", "central"] = "distributed"
    fullwiki: bool = False
    root: Path = Path("local_data")

    @model_validator(mode="after")
    def valid(self):
        if self.fullwiki and self.dataset != "hotpot":
            raise ValueError("fullwiki requires HotpotQA")
        if self.chunk <= self.overlap or self.k > self.candidates:
            raise ValueError("invalid retrieval budget")
        if self.encoder == "embedding" and self.algorithm != "frozen":
            raise ValueError("frozen encoder")
        if self.dataset == "feb" and (
            self.algorithm != "frozen"
            or self.baseline != "distributed"
            or self.partition != "iid"
        ):
            raise ValueError("preserve resources")
        return self

    @classmethod
    def load(cls, path: str):
        return cls.model_validate(yaml.safe_load(Path(path).read_text()))


class Document(Strict):
    id: str = Field(min_length=1)
    text: str = Field(min_length=1)
    title: str = ""
    topic: str = ""
    metadata: dict = {}


class Question(Strict):
    id: str
    query: str
    answers: list[str] = []
    gold: list[str] = []
    facts: list[tuple[str, int]] = []


class Query(Strict):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,80}$")
    query: str = Field(max_length=4096)


Handle = Annotated[str, Field(pattern="^[a-f0-9]{32}$")]
Short = Annotated[str, Field(min_length=1, max_length=160)]


class Claim(Strict):
    key: Short
    value: Short
    sources: list[Handle] = Field(min_length=1, max_length=10)


class Output(Strict):
    claims: list[Claim] = Field(max_length=8)


class DirectAnswerClaim(Claim):
    key: Literal["answer"]


class DirectAnswerOutput(Strict):
    claims: list[DirectAnswerClaim] = Field(max_length=1)


class Packet(Output):
    client_id: int = Field(ge=0)
    query_id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,80}$")
    model_version: Literal["mock", "endpoint", "transformers"]

    @property
    def abstain(self) -> bool:
        return not self.claims
