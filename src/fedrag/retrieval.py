import hashlib
import json
import sqlite3
import time
import uuid
from pathlib import Path

import faiss
import numpy as np
import torch
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import HashingVectorizer

from .schema import Document, Settings, digest, models, words

BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class Encoder(torch.nn.Module):
    def __init__(self, c: Settings):
        super().__init__()
        self.c = c
        self.name = str(models.get(c.encoder, "tiny-v1"))
        from typing import Any

        self.net: Any
        if c.encoder == "tiny":
            self.hash = HashingVectorizer(n_features=128, alternate_sign=False)
            self.net = torch.nn.Linear(128, 128, bias=False)
            torch.nn.init.eye_(self.net.weight)
        else:
            from sentence_transformers import SentenceTransformer

            name, rev, *_ = models[c.encoder]
            self.net = SentenceTransformer(
                name,
                revision=rev,
                local_files_only=True,
                trust_remote_code=False,
                device=c.device,
            )
        self.to(c.device).eval()

    def forward(self, texts: list[str], query=False):
        if self.c.encoder == "tiny":
            x = torch.tensor(
                self.hash.transform(texts).toarray(),
                device=self.c.device,
                dtype=torch.float32,
            )
            y = self.net(x)
        else:
            if query:
                prefix = (
                    "Instruct: Retrieve relevant passages that answer the query\nQuery: "
                    if self.c.encoder == "embedding"
                    else BGE_QUERY_PREFIX
                )
                texts = [prefix + x for x in texts]
            features = {
                k: v.to(self.c.device) if torch.is_tensor(v) else v
                for k, v in self.net.preprocess(texts).items()
            }
            y = self.net(features)["sentence_embedding"]
        return torch.nn.functional.normalize(y.float(), dim=1)

    def index_format(self) -> dict:
        if self.c.encoder != "small":
            return {}
        name, revision, *_ = models["small"]
        return {
            "encoder": name,
            "revision": revision,
            "pooling": self.net[1].pooling_mode,
            "normalization": "L2",
            "query_prefix": BGE_QUERY_PREFIX,
            "passage": "whitespace collapsed, no prefix",
        }

    def version(self) -> str:
        return digest(
            (
                self.name
                + "".join(
                    digest(t.detach().cpu().contiguous().numpy().tobytes())
                    for t in self.state_dict().values()
                )
            ).encode()
        )


def chunks(d: Document, c: Settings):
    seen = set()
    for block in d.text.split("\n\n") if c.strategy == "paragraph" else [d.text]:
        tokens = block.split()
        for i in range(0, len(tokens), c.chunk - c.overlap):
            s = " ".join(tokens[i : i + c.chunk])
            if s not in seen and words(s):
                seen.add(s)
                yield s
            if i + c.chunk >= len(tokens):
                break


def fusion(rankings: list[list[int]]) -> list[int]:
    scores: dict[int, float] = {}
    for ranking in rankings:
        for i, j in enumerate(ranking):
            scores[j] = scores.get(j, 0) + 1 / (61 + i)
    return sorted(scores, key=lambda j: -scores[j])


def checksum(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


class Store:
    def __init__(self, path: Path, c: Settings):
        path.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.c = c
        self.db = sqlite3.connect(path / "local.db", check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""CREATE TABLE IF NOT EXISTS docs(id TEXT PRIMARY KEY,raw TEXT);
  CREATE TABLE IF NOT EXISTS chunks(handle TEXT PRIMARY KEY,doc TEXT,text TEXT,model TEXT,idx TEXT);""")
        self.active = ""

    def ingest(self, docs):
        self.active = ""
        with self.db:
            for d in docs:
                self.db.execute("DELETE FROM chunks WHERE doc=?", (d.id,))
                self.db.execute(
                    "INSERT OR REPLACE INTO docs VALUES(?,?)",
                    (d.id, d.model_dump_json()),
                )
                self.db.executemany(
                    'INSERT INTO chunks VALUES(?,?,?,"","")',
                    ((uuid.uuid4().hex, d.id, s) for s in chunks(d, self.c)),
                )
            self.db.execute('UPDATE chunks SET idx=""')

    def sources(self):
        for row in self.db.execute("SELECT raw FROM docs"):
            d = Document.model_validate_json(row[0])
            yield ("document", d.text)
            yield ("title", d.title)
        for row in self.db.execute("SELECT text FROM chunks"):
            yield ("chunk", row[0])

    def resolve(self, h: str):
        return self.db.execute("SELECT * FROM chunks WHERE handle=?", (h,)).fetchone()

    @torch.no_grad()
    def build(self, e: Encoder):
        self.active = ""
        e.eval()
        version = e.version()
        idx = uuid.uuid4().hex
        index = None
        cursor = self.db.execute("SELECT text FROM chunks ORDER BY rowid")
        while batch := cursor.fetchmany(self.c.batch):
            vec = e([r[0] for r in batch]).cpu().numpy()
            if index is None:
                index = faiss.IndexFlatIP(vec.shape[1])
            index.add(vec)
        f = self.path / "index.faiss"
        if index is None:
            index = faiss.IndexFlatIP(1)
        faiss.write_index(index, str(f))
        metadata: list = [version, idx, checksum(f)]
        if encoding := e.index_format():
            metadata.append(encoding)
        (self.path / "index.json").write_text(json.dumps(metadata))
        with self.db:
            self.db.execute("UPDATE chunks SET model=?,idx=?", (version, idx))
        self.load(e)

    def load(self, e: Encoder):
        self.active = ""
        v, i, sha, *formats = json.loads((self.path / "index.json").read_text())
        encoding = e.index_format()
        if formats != ([encoding] if encoding else []):
            raise ValueError("index encoding mismatch")
        f = self.path / "index.faiss"
        if v != e.version() or checksum(f) != sha:
            raise ValueError("index mismatch")
        self.rows = self.db.execute("SELECT * FROM chunks ORDER BY rowid").fetchall()
        self.index = faiss.read_index(str(f))
        if self.index.ntotal != len(self.rows) or any(
            r["model"] != v or r["idx"] != i for r in self.rows
        ):
            raise ValueError("stale chunks")
        self.lex = [words(r["text"]) for r in self.rows]
        if self.rows:
            self.bm = BM25Okapi(self.lex)
        self.encoder = e
        self.snapshot = [p._version for p in e.parameters()]
        self.active = i

    @torch.no_grad()
    def search(self, q: str, rerank=None, *, timing: dict | None = None):
        if not self.active or self.snapshot != [
            p._version for p in self.encoder.parameters()
        ]:
            raise ValueError("refresh required")
        t = words(q)
        if not t or not self.rows:
            return []
        ranks = []
        n = self.c.candidates
        if self.c.retrieval != "bm25":
            start = time.perf_counter()
            _, ids = self.index.search(
                self.encoder([" ".join(q.split())], True).cpu().numpy(), n
            )
            ranks.append([int(x) for x in ids[0] if x >= 0])
            if timing is not None:
                timing["dense_s"] = time.perf_counter() - start
        if self.c.retrieval != "dense":
            start = time.perf_counter()
            scores = self.bm.get_scores(t)
            ranks.append(
                [
                    int(x)
                    for x in np.argsort(-scores)
                    if set(t).intersection(self.lex[x])
                ][:n]
            )
            if timing is not None:
                timing["bm25_s"] = time.perf_counter() - start
        start = time.perf_counter()
        rows = [self.rows[x] for x in fusion(ranks)[:n]]
        if timing is not None:
            timing["fusion_s"] = time.perf_counter() - start
        if rerank:
            rows = sorted(rows, key=lambda r: -rerank(q, r["text"]))
        return rows
