import bz2
import csv
import gzip
import hashlib
import html
import json
import re
from collections import Counter
from itertools import islice
from pathlib import Path

import ijson
import numpy as np

from .retrieval import Store
from .schema import Document, Question, Settings, digest, words


def oid(s: str) -> str:
    return digest(html.unescape(s).strip().encode())[:32]


def demo(n: int):
    docs = []
    for i in range(n * 6):
        docs.append(
            Document(
                id=oid(str(i)),
                text=f"SENTINEL_{i} archive station {i} beacon glows blue during the winter season under cloudy skies.",
                topic=str(i % 4),
            )
        )
    train = [
        Question(id=str(i), query=f"Which archive contains station {i}?", gold=[d.id])
        for i, d in enumerate(docs)
    ]
    return (
        docs,
        train,
        [
            Question(
                id="held",
                query="What color is the beacon?",
                answers=["blue"],
                gold=[d.id for d in docs],
            )
        ],
    )


def hotpot(path: Path, limit: int | None):
    with path.open("rb") as f:
        for row in islice(ijson.items(f, "item"), limit):
            docs = [
                Document(
                    id=oid(title),
                    title=title,
                    text=" ".join(sentences),
                    metadata={"sentences": sentences},
                )
                for title, sentences in row["context"]
                if "".join(sentences).strip()
            ]
            facts = [(oid(title), int(i)) for title, i in row["supporting_facts"]]
            yield (
                docs,
                Question(
                    id=row["_id"],
                    query=row["question"],
                    answers=[row["answer"]],
                    gold=sorted({t for t, i in facts}),
                    facts=facts,
                ),
            )


def wiki(path: Path):
    for name in sorted(path.rglob("*.bz2")):
        with bz2.open(name, "rt") as f:
            for line in f:
                d = json.loads(line)
                sentences = d["text"]
                text = re.sub("<[^>]*>", "", " ".join(sentences))
                if text.strip():
                    yield Document(
                        id=oid(d["title"]),
                        title=d["title"],
                        text=html.unescape(text),
                        metadata={"sentences": sentences},
                    )


def nq(path: Path, limit: int | None):
    with gzip.open(path, "rt") as f:
        for line in islice(f, limit):
            r = json.loads(line)
            tokens = (
                r["document_text"].split()
                if "document_text" in r
                else [t["token"] for t in r["document_tokens"]]
            )

            def span(s):
                a, b = s["start_token"], s["end_token"]
                if not 0 <= a < b <= len(tokens):
                    raise ValueError("bad NQ offsets")
                return " ".join(tokens[a:b])

            answers = []
            for ann in r["annotations"]:
                if ann["yes_no_answer"] != "NONE":
                    answers.append(ann["yes_no_answer"].lower())
                if ann["short_answers"]:
                    answers.append(", ".join(map(span, ann["short_answers"])))
            if not answers:
                continue
            title = (
                r.get("document_title") or r.get("document_url") or str(r["example_id"])
            )
            d = Document(
                id=oid(title), title=title, text=re.sub("<[^>]*>", "", " ".join(tokens))
            )
            yield (
                [d],
                Question(
                    id=str(r["example_id"]),
                    query=r["question_text"],
                    gold=[d.id],
                    answers=answers,
                ),
            )


def allocate(docs: list[Document], c: Settings) -> dict:
    rng = np.random.default_rng(c.seed)
    if c.partition == "iid":
        return {
            docs[j].id: i % c.clients for i, j in enumerate(rng.permutation(len(docs)))
        }
    from sklearn.cluster import MiniBatchKMeans
    from sklearn.feature_extraction.text import TfidfVectorizer

    labels = [d.topic for d in docs]
    if not all(labels):
        x = TfidfVectorizer(max_features=8192).fit_transform(d.text for d in docs)
        labels = (
            MiniBatchKMeans(
                n_clusters=min(len(docs), 20), random_state=c.seed, n_init=3
            )
            .fit_predict(x)
            .tolist()
        )
    alpha = {"mild": 5, "moderate": 1, "strong": 0.1}[c.partition]
    probs = {k: rng.dirichlet([alpha] * c.clients) for k in sorted(set(labels))}
    return {d.id: int(rng.choice(c.clients, p=probs[k])) for d, k in zip(docs, labels)}


def feb(path: Path, limit: int | None):
    with (path / "engines/engines.csv").open(encoding="utf-8-sig") as f:
        names = [r["name"] for r in csv.DictReader(f)]
    qs = []
    for line in islice((path / "queries/requests.tsv").read_text().splitlines(), limit):
        i, q = line.split("\t", 1)
        qs.append(Question(id=i, query=q))
    return names, qs


def beir(file: Path, limit: int | None):
    with file.open() as f:
        for line in islice(f, limit):
            r = json.loads(line)
            if r["text"].strip():
                yield Document(
                    id=oid(str(r["_id"])),
                    title=r.get("title", ""),
                    text=r["text"],
                    metadata={"original": str(r["_id"])},
                )


def dump(path: Path, items: list[Question]):
    path.write_text(json.dumps([q.model_dump() for q in items]))


def prepare(c: Settings, raw=Path("data/raw")):
    path = raw / c.dataset
    train: list[Question] = []
    docs: list[Document] = []
    names = []
    if c.dataset == "demo":
        docs, train, held = demo(5)
    elif c.dataset == "feb":
        names, held = feb(path, c.limit)
        if c.clients != len(names):
            raise ValueError("one worker per official resource required")
    else:
        parser = hotpot if c.dataset == "hotpot" else nq
        suffix = ".json" if c.dataset == "hotpot" else ".jsonl.gz"
        by_id = {}
        held = []
        for split, target in [("train", train), ("dev", held)]:
            files = sorted(path.glob(split + "*" + suffix))
            if not files:
                raise FileNotFoundError(split)
            for file in files:
                for ds, q in parser(file, c.limit):
                    target.append(q)
                    by_id.update({d.id: d for d in ds})
        if c.dataset == "hotpot" and c.fullwiki:
            if not any((path / "wiki").rglob("*.bz2")):
                raise FileNotFoundError("missing processed wiki")
            for d in islice(wiki(path / "wiki"), c.limit):
                by_id[d.id] = d
        docs = list(by_id.values())
    if not held:
        raise ValueError("no evaluation questions")
    excluded = {tuple(words(q.query)) for q in held}
    ids = {q.id for q in held}
    train = [
        q for q in train if q.id not in ids and tuple(words(q.query)) not in excluded
    ]
    # Reserve training questions for round monitoring. Never tune on the dev set.
    validation = [q for q in train if int(oid(" ".join(words(q.query))), 16) % 10 == 0]
    train = [q for q in train if int(oid(" ".join(words(q.query))), 16) % 10 != 0]
    if c.baseline == "central":
        c = c.model_copy(update={"clients": 1})
    mapping = allocate(docs, c) if docs else {}
    root = c.root
    if root.exists() and any(root.iterdir()):
        raise FileExistsError("choose a fresh local root")
    root.mkdir(parents=True, exist_ok=True)
    dump(root / "held.json", held)
    counts = []
    for i in range(c.clients):
        s = Store(root / str(i), c)
        if names:
            s.ingest(beir(path / "corpora" / names[i] / "corpus.jsonl", c.limit))
        else:
            s.ingest(d for d in docs if mapping[d.id] == i)
        local = {r[0] for r in s.db.execute("SELECT id FROM docs")}
        pairs = [
            q.model_copy(update={"gold": sorted(local.intersection(q.gold))})
            for q in train
            if local.intersection(q.gold)
        ]
        valid = [
            q.model_copy(update={"gold": sorted(local.intersection(q.gold))})
            for q in validation
            if local.intersection(q.gold)
        ]
        dump(s.path / "train.json", pairs)
        dump(s.path / "valid.json", valid)
        counts.append(
            dict(
                documents=len(local),
                validation=len(valid),
                topics=dict(
                    Counter(d.topic or "unlabelled" for d in docs if d.id in local)
                ),
                pairs=len(pairs),
                assignment=digest("".join(sorted(local)).encode()),
            )
        )
        s.db.close()
    hashes = {}
    if c.dataset != "demo":
        for f in path.rglob("*"):
            if f.is_file():
                with f.open("rb") as stream:
                    hashes[str(f)] = hashlib.file_digest(stream, "sha256").hexdigest()
    manifest = dict(
        config=c.model_dump(mode="json"),
        files=hashes,
        version={
            "hotpot": "train-v1.1/dev-fullwiki-v1",
            "feb": "b0fe9e19eddac3586fd54d30aebbb5d3d0d72118",
            "nq": "v1.0",
            "demo": "beacon-v1",
        }[c.dataset],
        resources=names,
        clients=counts,
        held=digest((root / "held.json").read_bytes()),
    )
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest
