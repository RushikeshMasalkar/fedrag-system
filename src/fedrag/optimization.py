"""Local optimization for clean-pilot.v1. No held-out inputs."""

import heapq
import random
from dataclasses import dataclass
from itertools import islice

import torch

from .pilot import Pilot
from .retrieval import Encoder, Store
from .schema import Document, Question, words
from .training import questions


@dataclass
class Pair:
    query: str
    positives: list[str]
    negatives: list[str]
    gold: set[str]
    positive_docs: set[str]


def sentence(d: Document, n: int) -> str:
    sentences = d.metadata.get("sentences", [])
    if not 0 <= n < len(sentences):
        raise ValueError("invalid supporting fact")
    return " ".join(sentences[n].split())


def positive_texts(store: Store, q: Question) -> dict[str, str]:
    pos = {}
    for doc in q.gold:
        row = store.db.execute("SELECT raw FROM docs WHERE id=?", (doc,)).fetchone()
        if row is None:
            continue
        d = Document.model_validate_json(row[0])
        valid = {sentence(d, n) for key, n in q.facts if key == doc}
        if store.c.dataset == "hotpot" and not valid:
            raise ValueError("missing sentence annotation")
        for (chunk,) in store.db.execute("SELECT text FROM chunks WHERE doc=?", (doc,)):
            if not q.facts or chunk in valid:
                pos[chunk] = doc
    return pos


def pairs(store: Store, c: Pilot, seed: int):
    rng = random.Random(seed)
    seen = set()
    for q in questions(store.path / "train.json"):
        key = tuple(words(q.query))
        if key in seen:
            continue
        seen.add(key)
        pos = positive_texts(store, q)
        if not pos:
            continue
        gold = set(q.gold)
        terms = set(key)
        candidates = (
            (
                rng.random()
                if c.sampling == "random"
                else len(terms.intersection(words(t))),
                t,
            )
            for doc, t in store.db.execute("SELECT doc,text FROM chunks ORDER BY rowid")
            if doc not in gold and t not in pos
        )
        neg = list(dict.fromkeys(t for _, t in heapq.nlargest(c.negatives, candidates)))
        if c.hotpot_source and len(neg) != c.negatives:
            continue
        if neg:
            yield Pair(q.query, list(pos), neg, gold, set(pos.values()))


def negatives(pair: Pair, batch: list[Pair]) -> list[str]:
    extra = [
        t
        for p in batch
        if pair.gold.isdisjoint(p.positive_docs)
        for t in p.positives
        if t not in pair.positives
    ]
    return list(dict.fromkeys(pair.negatives + extra))


def contrast(logits: torch.Tensor, n: int) -> torch.Tensor:
    if not 0 < n < len(logits) or not torch.isfinite(logits).all():
        raise ValueError("invalid contrastive set")
    return torch.logsumexp(logits, 0) - torch.logsumexp(logits[:n], 0)


def penalty(params: list, origin: list, mu: float) -> torch.Tensor:
    return (mu / 2) * torch.stack(
        [(p - p0).square().sum() for p, p0 in zip(params, origin, strict=True)]
    ).sum()


def layers_for_training(e: Encoder, c: Pilot):
    if c.last_layers:
        if c.encoder == "tiny":
            raise ValueError("no transformer layers")
        layers = e.net[0].auto_model.encoder.layer
        if c.last_layers > len(layers):
            raise ValueError("invalid layer count")
        e.requires_grad_(False)
        for layer in layers[-c.last_layers :]:
            layer.requires_grad_(True)


def train(e: Encoder, s: Store, c: Pilot, seed: int) -> dict:
    if c.algorithm == "frozen" or c.encoder == "embedding":
        raise ValueError("frozen encoder")
    if c.bf16 and not torch.cuda.is_bf16_supported():
        raise ValueError("bf16 unavailable")
    layers_for_training(e, c)
    samples = list(islice(pairs(s, c, seed), c.pairs))
    n = len(samples)
    metrics = {
        "num-examples": n,
        "processed": n * c.epochs,
        "steps": 0,
        "loss": 0.0,
        "prox": 0.0,
    }
    if not n:
        return metrics
    params = [p for p in e.parameters() if p.requires_grad]
    mu = c.mu if c.algorithm == "fedprox" else 0
    origin = [p.detach().clone() for p in params] if mu else []
    opt = (torch.optim.AdamW if c.optimizer == "adamw" else torch.optim.SGD)(
        params, lr=c.lr, weight_decay=c.weight_decay
    )
    e.train()
    rng = random.Random(seed)
    width = c.batch * c.accumulate
    for _ in range(c.epochs):
        rng.shuffle(samples)
        for offset in range(0, n, width):
            group = samples[offset : offset + width]
            opt.zero_grad()
            for j in range(0, len(group), c.batch):
                batch = group[j : j + c.batch]
                for pair in batch:
                    docs = pair.positives + negatives(pair, batch if c.in_batch else [])
                    with torch.autocast(c.device, dtype=torch.bfloat16, enabled=c.bf16):
                        docs_vec = e(docs)
                        query = e([pair.query], True)
                    loss = contrast(
                        (docs_vec @ query.T).flatten() / c.temperature,
                        len(pair.positives),
                    )
                    metrics["loss"] += loss.item() / (n * c.epochs)
                    (loss / len(group)).backward()
            if mu:
                prox = penalty(params, origin, mu)
                metrics["prox"] += prox.item()
                prox.backward()
            torch.nn.utils.clip_grad_norm_(params, c.clip, error_if_nonfinite=True)
            opt.step()
            metrics["steps"] += 1
    e.eval()
    return metrics
