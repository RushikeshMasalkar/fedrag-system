"""Deterministic fictional corpora. Prediction sees only queries and silo documents."""

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import yaml
from pydantic import Field, model_validator

from .schema import Document, Query, Strict, digest, words

VERSION = "synthetic-3f-v1"
COUNTS = {"diagnostic": 1, "pilot": 1, "standard": 5, "extended": 10}
DIAGNOSTIC_SCENARIOS = ("S01", "S02", "S06", "S11", "S14")
# + designated reference, - incompatible local record, . irrelevant, 0 empty,
# L/R two different edges of the route graph.
DESIGNS = {
    "S01": ("Full agreement", "+++++", "parcel", "status"),
    "S02": ("Four informed", "++++.", "seminar", "classroom"),
    "S03": ("Three informed", "+++..", "library volume", "shelf"),
    "S04": ("Quorum boundary", "++...", "product", "warehouse"),
    "S05": ("One informed", "+....", "shuttle", "departure bay"),
    "S06": ("No evidence", ".....", "conference", "venue"),
    "S07": ("Three versus two", "+++--", "project", "team"),
    "S08": ("Two versus two", "++--.", "device", "assigned lab"),
    "S09": ("Four versus one", "++++-", "policy", "review office"),
    "S10": ("Empty stores", "+++00", "shipment", "loading dock"),
    "S11": ("Near matches", "+++++", "campus building", "entrance"),
    "S12": ("Updated record", "+++++", "festival", "registration desk"),
    "S13": ("Repeated records", "++...", "instrument", "storage room"),
    "S14": ("Paraphrases", "+++++", "workshop", "venue"),
    "S15": ("Distributed route", "LR...", "dispatch", "destination"),
}


J_SOURCE = {"J0": "I0", "J1": "I5", "J2": "I6", "J3": "I7"}
J_REPLAY = {"J2": "J1", "J3": "J1"}
I_ARMS = tuple(f"I{i}" for i in range(8))
I_REPLAY = {"I2": "I1", "I3": "I1", "I4": "I1", "I6": "I5", "I7": "I5"}
H_REPLAY = {"H2": "H1", "H4": "H3", "H5": "H3"}
MINIMAL = {"I5", "I6", "I7"}


class Plan(Strict):
    profile: Literal["diagnostic", "pilot", "standard", "extended"]
    per_category: int
    seeds: list[int] = Field(min_length=1, max_length=20)
    clients: Literal[5] = 5
    retrieval: Literal["hybrid", "dense", "bm25"] = "hybrid"
    k: int = Field(ge=1, le=5, default=1)
    candidates: int = Field(ge=5, le=100, default=20)
    chunk: int = Field(ge=60, le=512, default=180)
    overlap: int = Field(ge=0, default=30)
    min_support: int = Field(ge=1, le=5, default=2)
    arm: (
        Literal[
            "E0",
            "E1",
            "E2",
            "E3",
            "E4",
            "IR",
            "H0",
            "H1",
            "H2",
            "H3",
            "H4",
            "H5",
            "I0",
            "I1",
            "I2",
            "I3",
            "I4",
            "I5",
            "I6",
            "I7",
        ]
        | None
    ) = None
    scenarios: list[str] | None = None
    replay: bool = False
    screen: bool = False
    compare: bool = False
    ablate: bool = False
    retrieval_only: bool = False

    @model_validator(mode="after")
    def validated(self):
        if (
            self.per_category != COUNTS[self.profile]
            or self.overlap >= self.chunk
            or len(set(self.seeds)) != len(self.seeds)
            or any(not 0 <= s < 2**32 for s in self.seeds)
            or (self.profile != "extended" and len(self.seeds) != 1)
            or (
                self.profile == "diagnostic"
                and tuple(self.scenarios or ()) != DIAGNOSTIC_SCENARIOS
            )
            or (self.profile != "diagnostic" and self.scenarios is not None)
            or (self.retrieval_only and self.ablate)
            or (self.arm and self.ablate)
            or (self.screen and self.arm != "E1")
            or (self.replay and (not self.arm or self.retrieval_only))
        ):
            raise ValueError("Invalid evaluation design")
        return self

    @classmethod
    def read(cls, profile: str, **options):
        if profile not in COUNTS:
            raise ValueError("Unknown evaluation profile")
        values = yaml.safe_load(Path(f"configs/evaluation/{profile}.yaml").read_text())
        return cls.model_validate({**values, **options})

    def methods(self) -> list[str]:
        return [str(self.retrieval)] + [
            m
            for m in ("dense", "bm25", "hybrid")
            if m != self.retrieval and self.compare
        ]

    def thresholds(self) -> list[int]:
        return (
            sorted({self.min_support, 1, 2, 3}) if self.ablate else [self.min_support]
        )


@dataclass(frozen=True)
class Group:
    scenario: str
    seed: int
    variant: int
    folder: Path
    queries: list[Query]
    fingerprint: str
    documents: int
    empty: int

    @property
    def name(self) -> str:
        return self.folder.name

    def verify(self) -> None:
        names = [
            "queries.json",
            "truth.json",
            *[f"{i}.json" for i in range(5)],
            *[f"gold-{i}.json" for i in range(5)],
        ]
        if (
            hashed(
                {name: json.loads((self.folder / name).read_text()) for name in names}
            )
            != self.fingerprint
        ):
            raise ValueError("Synthetic fixture changed")

    def labels(self, client: int | None = None) -> dict:
        return json.loads(
            (
                self.folder
                / ("truth.json" if client is None else f"gold-{client}.json")
            ).read_text()
        )


def hashed(value: object) -> str:
    return digest(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def generate(plan: Plan, root: Path, *, opaque=False) -> list[Group]:
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    scenarios = plan.scenarios or tuple(DESIGNS)
    return [
        _group(root, scenario, seed, variant, plan.per_category, opaque)
        for seed in plan.seeds
        for scenario in scenarios
        for variant in range(2 if scenario == "S12" else 1)
    ]


def _group(
    root: Path, sid: str, seed: int, variant: int, count: int, opaque=False
) -> Group:
    _, pattern, noun, field = DESIGNS[sid]
    rng = random.Random(f"{VERSION}/{sid}/{seed}")
    roles = list(pattern)
    rng.shuffle(roles)
    prefix = "S" + hashed([seed, sid])[:12] if opaque else sid
    folder = root / f"{prefix}-{seed}-{variant}"
    folder.mkdir(mode=0o700)
    # Values are sampled without replacement in each isolated corpus.
    palette = rng.sample(
        "cedar iris bronze indigo ivory moss coral willow silver maple pine opal birch topaz amber quartz jade lilac sienna pearl plum spruce cobalt hazel ruby ash ochre dune teal violet".split(),
        2 * count,
    )
    ids = rng.sample(range(1000, 9999), count)
    relays = rng.sample(range(10000, 99999), count)
    queries = []
    docs: list[list[dict]] = [[] for _ in roles]
    local: list[dict] = [{} for _ in roles]
    truth: dict = {}
    for j, number in enumerate(ids):
        target = f"{noun[0].upper()}{number}"
        first, other = palette[2 * j : 2 * j + 2]
        value = other if variant else first
        qid = f"{folder.name}-{j}"
        question = f"What is the {field} of {noun} {target}?"
        if sid == "S15":
            question = f"Which destination does dispatch {target} reach through its assigned relay?"
        queries.append(Query(id=qid, query=question))
        truth[qid] = dict(
            aliases=[] if sid == "S06" else [value],
            conflict="-" in pattern,
            supporting=pattern.count("+"),
            relevant=sum(r in "+-LR" for r in roles),
        )
        for i, role in enumerate(roles):
            answer = value if role == "+" else other if role == "-" else None
            gold: list[str] = []
            local[i][qid] = dict(answer=answer, gold=gold)
            if role == "0":
                continue

            def add(text: str, relevant: bool = False) -> None:
                key = f"r{len(docs[i])}"
                if relevant:
                    gold.append(key)
                elif target.casefold() in words(text) or set(words(text)) & set(
                    palette
                ):
                    raise ValueError("Distractor leaked a target or answer")
                docs[i].append(Document(id=key, text=text).model_dump())

            for d in range(5):
                neighbor = f"{target}B{d}" if sid == "S11" else f"Z{number}-{d}"
                add(f"The {field} of {noun} {neighbor} is zone {d + 1}.")
            if answer:
                text = f"The {field} of {noun} {target} is {answer}."
                if sid == "S14":
                    text = (
                        "Meet at {} for training session {}.",
                        "{} hosts course {}.",
                        "Go to {} for class {}.",
                        "{} will house practicum {}.",
                        "Location {} has been booked for tutorial {}.",
                    )[i].format(answer, target)
                add(text, True)
                if sid == "S13":
                    add(text, True)
                    add(f"{noun.title()} {target} uses {answer} as its {field}.", True)
            elif role == "L":
                add(f"Dispatch {target} uses relay H{relays[j]}.", True)
            elif role == "R":
                add(f"Relay H{relays[j]} leads to destination {value}.", True)
    files = {"queries.json": [q.model_dump() for q in queries], "truth.json": truth}
    for i, items in enumerate(docs):
        rng.shuffle(items)
        files[f"{i}.json"] = items
        files[f"gold-{i}.json"] = local[i]
        keys = {doc["id"] for doc in items}
        if len(keys) != len(items) or any(
            not set(g["gold"]) <= keys for g in local[i].values()
        ):
            raise ValueError("Invalid local judgments")
    for name, data in files.items():
        (folder / name).write_text(json.dumps(data, sort_keys=True))
    return Group(
        sid,
        seed,
        variant,
        folder,
        queries,
        hashed(files),
        sum(map(len, docs)),
        docs.count([]),
    )


def estimate(plan: Plan, groups: list[Group]) -> dict:
    questions = sum(len(g.queries) for g in groups)
    empty = sum(g.empty * len(g.queries) for g in groups)
    pairs = questions * plan.clients
    calls = 0 if plan.retrieval_only else pairs - empty
    documents = sum(g.documents for g in groups)
    # Historical one-query pilot timings, allowing one index per client per group.
    seconds = (
        len(groups) * 5 * 0.835
        + pairs * 0.03241 * len(plan.methods())
        + calls * 2.042
        + (2.53 if calls else 0)
        + 8
    )
    return dict(
        version=VERSION,
        profile=plan.profile,
        dataset_sha256=hashed([VERSION, *[g.fingerprint for g in groups]]),
        categories=len(DESIGNS),
        groups=len(groups),
        questions=questions,
        clients=plan.clients,
        documents=documents,
        client_queries=pairs,
        empty_store_skips=empty,
        max_calls=calls,
        estimated_prompt_tokens=round(calls * 2346 / 5),
        estimated_completion_tokens=round(calls * 321 / 5),
        completion_cap=calls * 256,
        estimated_seconds=round(seconds, 1),
        reference_peak_rss_gib=5.51,
        reference_peak_vram_mib=4973 if calls else None,
        cpu_threads=1,
        model_download_gb=0.13441 if plan.retrieval_only else 5.1622,
        recommended_disk_gib=20,
        estimated_index_mib=round(documents * 384 * 4 / 2**20, 2),
        methods=plan.methods(),
        thresholds=plan.thresholds() if calls else [],
    )
