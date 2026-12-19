"""Trusted preparation. No model or prompt inputs are constructed here."""

import json
from collections import Counter
from pathlib import Path

import numpy as np

from .data import allocate
from .pilot import Pilot
from .retrieval import checksum
from .schema import Document, Question, digest, words
from .snapshots import publish


def assignment(docs: list[Document], held: list[Question], c: Pilot) -> dict[str, int]:
    ordered = sorted(docs, key=lambda d: d.id)
    base = allocate(ordered, c.model_copy(update={"seed": c.partition_seed}))
    rng = np.random.default_rng(c.partition_seed)
    weights = np.arange(1, c.clients + 1, dtype=float) ** -c.skew
    weights /= weights.sum()
    controlled: dict[str, int] = {}
    if c.allocation in ("together", "dispersed"):
        for q in held:
            keys = sorted(set(q.gold) & base.keys())
            if c.allocation == "dispersed" and len(keys) > c.clients:
                raise ValueError("insufficient silos")
            origin = int(rng.integers(c.clients))
            for j, key in enumerate(keys):
                site = (origin + (j if c.allocation == "dispersed" else 0)) % c.clients
                if controlled.setdefault(key, site) != site:
                    raise ValueError("incompatible placement constraints")
        base.update(controlled)
    for d in ordered:
        if c.allocation in ("topic", "entity"):
            tag = d.topic if c.allocation == "topic" else d.title
            if not tag:
                raise ValueError("missing partition label")
            base[d.id] = (
                int(digest(f"{c.partition_seed}|{tag.casefold()}".encode()), 16)
                % c.clients
            )
        if c.allocation == "quantity" or (
            c.allocation == "mixed" and rng.random() < 0.5
        ):
            base[d.id] = int(rng.choice(c.clients, p=weights))
    return base


def isolate(train: list[Question], held: list[Question]):
    ids = set()
    normalized = set()
    for q in held:
        key = tuple(words(q.query))
        if not key or key in normalized or q.id in ids:
            raise ValueError("duplicate or empty evaluation question")
        ids.add(q.id)
        normalized.add(key)
    for q in train:
        key = tuple(words(q.query))
        if key and key not in normalized and q.id not in ids:
            ids.add(q.id)
            normalized.add(key)
            yield q.model_copy(update={"answers": []})


def seal(
    c: Pilot,
    manifest: dict,
    docs: list[Document],
    mapping: dict,
    held: list[Question],
    duplicates: int,
    streamed: str | None = None,
):
    version = streamed or digest(
        json.dumps(
            sorted((d.id, digest(d.model_dump_json().encode())) for d in docs)
        ).encode()
    )
    sites = []
    for i in range(c.clients):
        path = c.root / str(i)
        sites.append(
            {f: checksum(path / f) for f in ("train.json", "valid.json", "local.db")}
        )
        manifest["clients"][i]["covered"] = sum(
            any(mapping.get(x) == i for x in q.gold) for q in held
        )
    payload = [
        version,
        manifest["held"],
        [client["assignment"] for client in manifest["clients"]],
        [(s["train.json"], s["valid.json"]) for s in sites],
    ]
    partition = digest(json.dumps(payload).encode())
    distribution = Counter(
        len({mapping[d] for d in q.gold if d in mapping}) for q in held
    )
    manifest.update(
        protocol=c.protocol,
        signature=c.signature(),
        partition=partition,
        corpus=version,
        duplicates=duplicates,
        dispersion=dict(distribution),
        empty=sum(not x["documents"] for x in manifest["clients"]),
    )
    if c.dataset == "hotpot":
        manifest["version"] = (
            "restricted-wiki-prefix" if streamed else "restricted-context-union"
        )
    if c.dataset == "nq":
        manifest["version"] = "nq-v1-answerable-page-subset"
    for i, files in enumerate(sites):
        publish(
            c.root / str(i) / "site.json", dict(files, client=i, partition=partition)
        )
    (c.root / "partition.sha256").write_text(partition)


def native_feb(path: Path) -> dict:
    from .data import feb
    from .evaluation import judgments

    names, qs = feb(path, None)
    if (
        len(set(names)) != 16
        or len(names) != 16
        or any(Path(n).name != n or n in ("", ".", "..") for n in names)
    ):
        raise ValueError("expected 16 distinct native resources")
    ids = {q.id for q in qs}
    if len(ids) != len(qs) or not ids:
        raise ValueError("invalid request IDs")
    rs, rm = (judgments(path / f"qrels/BEIR-QRELS-{task}.txt") for task in ("RS", "RM"))
    if (
        set(rs) != ids
        or set(rm) != ids
        or any(set(row) - set(names) for row in rs.values())
    ):
        raise ValueError("qrel mismatch")
    files = [path / "corpora" / n / "corpus.jsonl" for n in names]
    if any(not p.is_file() or not p.stat().st_size for p in files):
        raise ValueError("missing corpus")
    return dict(resources=16, requests=len(ids), corpora=[checksum(p) for p in files])


def stream_wiki(c: Pilot, path: Path, needed: set[str]) -> dict:
    """One pass over processed shards, one disk-backed spool per site."""
    import hashlib
    import html
    import re
    from contextlib import ExitStack
    from itertools import islice

    from .data import wiki
    from .retrieval import Store

    version = hashlib.sha256()
    mapping = {}
    duplicates = 0
    with ExitStack() as stack:
        sites = []
        for i in range(c.clients):
            store = Store(c.root / str(i), c)
            stack.callback(store.db.close)
            store.db.execute("CREATE TABLE spool(id TEXT PRIMARY KEY,raw TEXT)")
            sites.append(store)
        for d in islice(wiki(path), c.wiki_documents):
            clean = [
                " ".join(html.unescape(re.sub("<[^>]*>", "", t)).split())
                for t in d.metadata["sentences"]
            ]
            d.metadata["sentences"] = clean
            d.text = "\n\n".join(clean)
            site = int(digest(f"{c.partition_seed}/{d.id}".encode()), 16) % c.clients
            if d.id in needed:
                mapping[d.id] = site
            db = sites[site].db
            raw = d.model_dump_json()
            if not db.execute(
                "INSERT OR IGNORE INTO spool VALUES(?,?)", (d.id, raw)
            ).rowcount:
                if (
                    db.execute("SELECT raw FROM spool WHERE id=?", (d.id,)).fetchone()[
                        0
                    ]
                    != raw
                ):
                    raise ValueError("conflicting wiki revision")
                duplicates += 1
                continue
            version.update(digest(raw.encode()).encode())
        if not any(
            s.db.execute("SELECT 1 FROM spool LIMIT 1").fetchone() for s in sites
        ):
            raise ValueError("empty wiki subset")
        for s in sites:
            s.ingest(
                Document.model_validate_json(r[0])
                for r in s.db.execute("SELECT raw FROM spool ORDER BY id")
            )
            s.db.execute("DROP TABLE spool")
            s.db.commit()
    return dict(version=version.hexdigest(), mapping=mapping, duplicates=duplicates)
