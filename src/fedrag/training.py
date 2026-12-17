import json
from pathlib import Path

import torch

from .retrieval import Encoder, Store
from .schema import Question, words


def questions(path: Path) -> list[Question]:
    return [Question.model_validate(x) for x in json.loads(path.read_text())]


def examples(store: Store):
    c = store.c
    rows = store.db.execute("SELECT doc,text FROM chunks").fetchall()
    for q in questions(store.path / "train.json"):
        gold = set(q.gold)
        pos = list(dict.fromkeys(r["text"] for r in rows if r["doc"] in gold))
        if not pos:
            continue
        terms = set(words(q.query))
        neg = list(
            dict.fromkeys(
                r["text"] for r in rows if r["doc"] not in gold and r["text"] not in pos
            )
        )
        neg.sort(key=lambda x: -len(terms.intersection(words(x))))
        if neg:
            yield q.query, pos, neg[: c.negatives]


def fit(e: Encoder, store: Store) -> dict:
    from itertools import islice

    c = store.c
    if c.encoder == "embedding" or c.algorithm == "frozen":
        raise ValueError("frozen")
    pairs = list(islice(examples(store), c.pairs))
    if not pairs:
        return {"num-examples": 0, "loss": 0.0}
    e.train()
    start = (
        [x.detach().clone() for x in e.parameters()] if c.algorithm == "fedprox" else []
    )
    opt = (torch.optim.AdamW if c.optimizer == "adamw" else torch.optim.SGD)(
        e.parameters(), lr=c.lr
    )
    total = 0.0
    for _ in range(c.epochs):
        for i in range(0, len(pairs), c.batch):
            opt.zero_grad()
            batch = pairs[i : i + c.batch]
            for query, pos, neg in batch:
                logits = (e(pos + neg) @ e([query], True).T).flatten() / 0.05
                loss = torch.logsumexp(logits, 0) - torch.logsumexp(
                    logits[: len(pos)], 0
                )
                if not torch.isfinite(loss):
                    raise ValueError("invalid loss")
                total += loss.item()
                (loss / len(batch)).backward()
            if start:
                prox = torch.stack(
                    [(p - p0).square().sum() for p, p0 in zip(e.parameters(), start)]
                ).sum()
                (c.mu / 2 * prox).backward()
            opt.step()
    e.eval()
    return {"loss": total / (len(pairs) * c.epochs), "num-examples": len(pairs)}


def validate(store: Store) -> dict:
    recalls = []
    for q in questions(store.path / "valid.json"):
        gold = set(q.gold)
        if gold:
            retrieved = {r["doc"] for r in store.search(q.query)[:10]}
            recalls.append(len(retrieved & gold) / len(gold))
    return {
        "recall10": sum(recalls) / len(recalls) if recalls else -1.0,
        "num-examples": len(recalls),
    }
