"""Trusted preparation of the two source-order HotpotQA prefixes."""

import json
from contextlib import closing
from itertools import islice
from pathlib import Path

import ijson

from .data import dump, oid
from .optimization import pairs, sentence
from .partitioning import assignment, isolate, seal
from .pilot import Pilot
from .retrieval import Store, checksum, chunks
from .schema import Document, Question, digest, words
from .snapshots import publish, verify_partition

HUB = "hotpotqa/hotpot_qa"
REV = "1908d6afbbead072334abe2965f91bd2709910ab"
# Only the first train shard and the labeled distractor validation shard.
PARQUET = {
    "train": (
        "train-00000-of-00002.parquet",
        165624177,
        "76d3bb3048a7cc73c1958107c0c5872a00d7e7d00c105b81e92f6769e7822e68",
    ),
    "dev": (
        "validation-00000-of-00001.parquet",
        27452575,
        "c20b638ca82b21d04fe12e14ff417ad05153d4d215a65de54497fca4e972f7c6",
    ),
}
# huggingface/datasets 1.18.4, hotpot_qa/dataset_infos.json, distractor.
ORIGINAL = {
    "train": (
        "hotpot_train_v1.1.json",
        566426227,
        "26650cf50234ef5fb2e664ed70bbecdfd87815e6bffc257e068efea5cf7cd316",
    ),
    "dev": (
        "hotpot_dev_distractor_v1.json",
        46320117,
        "4e9ecb5c8d3b719f624d66b60f8d56bf227f03914f5f0753d6fa1b359d7104ea",
    ),
}
VERSION = "HotpotQA train-v1.1/dev-distractor-v1 pooled contexts"


def sources(path: Path):
    options = [
        p
        for p in (PARQUET, ORIGINAL)
        if all((path / n).is_file() for n, _, _ in p.values())
    ]
    if len(options) != 1:
        raise ValueError("supply exactly one matched source pair")
    pins = options[0]
    for name, size, sha in pins.values():
        f = path / name
        if f.stat().st_size != size or checksum(f) != sha:
            raise ValueError("HotpotQA source checksum mismatch")
    return pins


def prefix(file: Path, count: int = 10) -> list:
    if file.suffix == ".json":
        with file.open("rb") as stream:
            return list(islice(ijson.items(stream, "item"), count))
    import pyarrow.parquet as pq

    def unpack(data, field):
        if isinstance(data, dict):
            return list(zip(data["title"], data[field], strict=True))
        return [(d["title"], d[field]) for d in data]

    batch = next(pq.ParquetFile(file).iter_batches(batch_size=count, use_threads=False))
    return [
        dict(
            _id=r["id"],
            question=r["question"],
            answer=r["answer"],
            context=unpack(r["context"], "sentences"),
            supporting_facts=unpack(r["supporting_facts"], "sent_id"),
        )
        for r in batch.to_pylist()
    ]


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def fingerprint(items):
    return digest(json.dumps(items, sort_keys=True).encode())


def parse(records: list, c: Pilot, count: int = 10):
    if len(records) != count:
        raise ValueError("unexpected record count")
    qs: list[Question] = []
    docs: dict[str, Document] = {}
    duplicates = missing = unaligned = 0
    for row in records:
        if not all(
            nonempty(row[k]) for k in ("_id", "question", "answer")
        ) or not words(row["question"]):
            raise ValueError("invalid labeled question")
        if not row["context"] or not row["supporting_facts"]:
            raise ValueError("empty annotations")
        local = {}
        for title, lines in row["context"]:
            if (
                not nonempty(title)
                or not isinstance(lines, list)
                or not lines
                or not all(isinstance(s, str) for s in lines)
            ):
                raise ValueError("invalid context")
            key = oid(title)
            d = Document(
                id=key,
                title=title,
                text="\n\n".join(" ".join(s.split()) for s in lines),
                metadata={"sentences": lines},
            )
            duplicates += int(key in docs)
            if docs.setdefault(key, d) != d:
                raise ValueError("conflicting title")
            local[key] = d
        facts = []
        for title, n in row["supporting_facts"]:
            if not nonempty(title) or type(n) is not int or n < 0:
                raise ValueError("invalid supporting fact")
            key = oid(title)
            if key not in local:
                missing += 1
            else:
                text = sentence(local[key], n)
                unaligned += int(text not in set(chunks(local[key], c)))
            facts.append((key, n))
        qs.append(
            Question(
                id=row["_id"],
                query=row["question"],
                facts=sorted(set(facts)),
                gold=sorted({k for k, _ in facts}),
            )
        )
    if len({q.id for q in qs}) != len(qs):
        raise ValueError("duplicate question ID")
    return (
        docs,
        qs,
        dict(
            ids=fingerprint([q.id for q in qs]),
            questions=fingerprint([q.query for q in qs]),
            documents=len(docs),
            duplicate_titles=duplicates,
            missing_support=missing,
            unaligned_support=unaligned,
            facts=sum(len(q.facts) for q in qs),
        ),
    )


def fit_config(c: Pilot) -> Pilot:
    return c.model_copy(update={"root": c.root / "fit"})


def stores(
    c: Pilot,
    docs: dict,
    owners: dict,
    train: list,
    valid: list,
    held: list,
    duplicates: int,
):
    c.root.mkdir(parents=True, exist_ok=True)
    dump(c.root / "held.json", held)
    clients = []
    mapping = {k: owners[k] for k in docs}
    for i in range(c.clients):
        store = Store(c.root / str(i), c)
        keys = sorted(k for k, site in mapping.items() if site == i)

        def subset(questions):
            return [
                q.model_copy(
                    update={
                        "gold": sorted(set(q.gold) & set(keys)),
                        "facts": [(d, n) for d, n in q.facts if d in keys],
                    }
                )
                for q in questions
                if set(q.gold).intersection(keys)
            ]

        with closing(store.db):
            store.ingest(docs[k] for k in keys)
            training, monitor = subset(train), subset(valid)
            dump(store.path / "train.json", training)
            dump(store.path / "valid.json", monitor)
            eligible = list(pairs(store, c, c.seed))
            clients.append(
                dict(
                    documents=len(keys),
                    assignment=fingerprint(keys),
                    validation=len(monitor),
                    pairs=len(training),
                    eligible=len(eligible),
                    selected=min(len(eligible), c.pairs),
                )
            )
    manifest = dict(clients=clients, held=checksum(c.root / "held.json"))
    seal(c, manifest, list(docs.values()), mapping, held, duplicates)
    return manifest


def prepare_contexts(c: Pilot, path: Path, *, dev_count: int = 10):
    pins = sources(path)
    train_docs, train, a = parse(prefix(path / pins["train"][0]), c)
    dev_docs, held, b = parse(prefix(path / pins["dev"][0], dev_count), c, dev_count)
    pool = dict(train_docs)
    for key, d in dev_docs.items():
        if pool.setdefault(key, d) != d:
            raise ValueError("conflicting split documents")
    for q in train + held:
        for key, n in q.facts:
            if key in pool:
                sentence(pool[key], n)
    clean = list(isolate(train, held))
    valid = [q for q in clean if int(oid(" ".join(words(q.query))), 16) % 10 == 0]
    fit = [q for q in clean if q not in valid]
    owners = assignment(list(pool.values()), [], c)
    if c.root.exists() and any(c.root.iterdir()):
        raise FileExistsError("choose a fresh root")
    training = stores(
        fit_config(c), train_docs, owners, fit, valid, [], a["duplicate_titles"]
    )
    shared = len(train_docs.keys() & dev_docs.keys())
    duplicates = shared + a["duplicate_titles"] + b["duplicate_titles"]
    m = stores(c, pool, owners, [], [], held, duplicates)
    audit = dict(
        attribution="Yang et al., EMNLP 2018, https://hotpotqa.github.io/ CC BY-SA 4.0",
        source=f"https://huggingface.co/datasets/{HUB}/tree/{REV}/distractor"
        if pins is PARQUET
        else "https://hotpotqa.github.io/",
        revision=VERSION,
        files={
            k: dict(name=n, bytes=size, sha256=sha)
            for k, (n, size, sha) in pins.items()
        },
        train=a,
        dev=b,
        train_count=len(fit),
        monitor_count=len(valid),
        evaluation_count=len(held),
        excluded=len(train) - len(clean),
        shared_titles=shared,
        dev_only=len(dev_docs) - shared,
        missing_gold=sum(k not in pool for q in held for k in q.gold),
        fit_partition=training["partition"],
        fit_sites=training["clients"],
        assignment=fingerprint(owners),
        order=fingerprint([q.id for q in held]),
    )
    m.update(
        version=VERSION, audit=audit, files={n: sha for n, _, sha in pins.values()}
    )
    publish(c.root / "manifest.json", m)
    return m


def check_inputs(c: Pilot, path: Path, m: dict):
    pins = sources(path)
    if m["files"] != {n: sha for n, _, sha in pins.values()}:
        raise ValueError("changed sources")
    fit = fit_config(c)
    partition = m["audit"]["fit_partition"]
    if (fit.root / "partition.sha256").read_text() != partition:
        raise ValueError("changed training partition")
    for i in range(c.clients):
        verify_partition(fit, i, partition)
