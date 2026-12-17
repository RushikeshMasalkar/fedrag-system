"""Opt-in CPU pilot. Only --fetch may populate the pinned Hugging Face cache."""

import argparse
import hashlib
import json
import resource
import tempfile
import time
import uuid
from pathlib import Path

import numpy as np
import torch
from huggingface_hub import hf_hub_download

from fedrag.retrieval import Encoder, Store, checksum
from fedrag.schema import Document, Settings, digest, models

MODEL = "BAAI/bge-small-en-v1.5"
REVISION = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"
# Git blob IDs for small files and the LFS SHA-256 for the weights.
FILES = {
    "1_Pooling/config.json": (190, "1da070f0993788c8851a652170ff013aa54dd519"),
    "config.json": (743, "3992bf890728a92476c700e6e657fd696eb94160"),
    "config_sentence_transformers.json": (
        124,
        "dcb0c0d97d09b930d13600b1a773ddb27e441aab",
    ),
    "model.safetensors": (
        133466304,
        "3c9f31665447c8911517620762200d2245a2518d6e7208acc78cd9db317e21ad",
    ),
    "modules.json": (349, "952a9b81c0bfd99800fabf352f69c7ccd46c5e43"),
    "sentence_bert_config.json": (52, "ea85692bff64b0d1917833c31ddbca8ab10f5455"),
    "special_tokens_map.json": (125, "a8b3208c2884c4efb86e49300fdd3dc877220cdf"),
    "tokenizer.json": (711396, "688882a79f44442ddc1f60d70334a7ff5df0fb47"),
    "tokenizer_config.json": (366, "37fca74771bc76a8e01178ce3a6055a0995f8093"),
    "vocab.txt": (231508, "fb140275c155a9c7c5a3b3e0e77a9e839594a938"),
}
PASSAGES = {
    "water": "A desalination plant removes salt from seawater to produce drinking water.",
    "book": "Library members can renew borrowed books online for another fortnight.",
    "rail": "Train KZ719 departs from platform eight at noon.",
    "plant": "Sunflower seeds germinate in warm soil during spring.",
    "music": "A violinist draws a bow across four strings to create music.",
    "space": "The telescope tracks distant galaxies using infrared light.",
}
QUERIES = (
    ("How can the ocean be made safe to drink?", "water"),
    ("Which platform serves KZ719?", "rail"),
    ("How do I renew library books online?", "book"),
)
FIXTURE_HASH = digest(json.dumps([PASSAGES, QUERIES]).encode())


def verify_file(path: Path, size: int, fingerprint: str) -> str:
    if path.stat().st_size != size:
        raise ValueError(f"Size mismatch for {path.name}")
    sha = checksum(path)
    actual = sha
    if len(fingerprint) == 40:
        actual = hashlib.sha1(f"blob {size}\0".encode() + path.read_bytes()).hexdigest()
    if actual != fingerprint:
        raise ValueError(f"Fingerprint mismatch for {path.name}")
    return sha


def prepare_files(fetch: bool) -> dict:
    if models["small"] != [MODEL, REVISION, "MIT", 384, 512]:
        raise ValueError("Unexpected model pin")
    hashes = {}
    for filename, (size, fingerprint) in FILES.items():
        path = Path(
            hf_hub_download(
                MODEL,
                filename,
                revision=REVISION,
                local_files_only=not fetch,
                token=False,
            )
        )
        hashes[filename] = verify_file(path, size, fingerprint)
    return hashes


def check_vectors(vectors: np.ndarray) -> None:
    if vectors.ndim != 2 or vectors.shape[1] != 384 or not np.isfinite(vectors).all():
        raise ValueError("Invalid BGE vectors")
    np.testing.assert_allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5)


def check_order(scores: np.ndarray, order: list[int]) -> None:
    if sorted(order) != list(range(len(scores))):
        raise ValueError("Incomplete FAISS ranking")
    np.testing.assert_allclose(scores[order], np.sort(scores)[::-1], atol=1e-6, rtol=0)


@torch.no_grad()
def evaluate(store: Store, encoder: Encoder) -> dict:
    if encoder.index_format()["pooling"] != "cls" or encoder.net.max_seq_length != 512:
        raise ValueError("Unexpected pooling or sequence length")
    store.ingest([Document(id=k, text=v) for k, v in PASSAGES.items()])
    store.build(encoder)
    vectors = store.index.reconstruct_n(0, len(PASSAGES))
    check_vectors(vectors)
    positions = {row["doc"]: i for i, row in enumerate(store.rows)}
    counts = {
        mode: {"top1": 0, "recall_at_3": 0} for mode in ("dense", "bm25", "hybrid")
    }
    for question, expected in QUERIES:
        query = encoder([question], True).cpu().numpy()
        check_vectors(query)
        for mode, metrics in counts.items():
            store.c = store.c.model_copy(update={"retrieval": mode})
            ids = [row["doc"] for row in store.search(question)]
            if mode == "dense":
                check_order(vectors @ query[0], [positions[x] for x in ids])
            metrics["top1"] += int(expected in ids[:1])
            metrics["recall_at_3"] += int(expected in ids[:3])
    metadata = store.path / "index.json"
    version, _, _, encoding = json.loads(metadata.read_text())
    metadata.write_text(json.dumps(["wrong", *json.loads(metadata.read_text())[1:]]))
    try:
        store.load(encoder)
    except ValueError as error:
        if str(error) != "index mismatch":
            raise
    else:
        raise AssertionError("Mismatched index accepted")
    return dict(
        counts=counts, version=version, encoding=encoding, mismatch_rejected=True
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="Allow pinned downloads before local inference",
    )
    args = parser.parse_args()
    start = time.monotonic()
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    hashes = prepare_files(args.fetch)
    config = Settings(encoder="small", clients=1, batch=1, candidates=len(PASSAGES))
    with tempfile.TemporaryDirectory() as tmp:
        store = Store(Path(tmp), config)
        try:
            report = evaluate(store, Encoder(config))
        finally:
            store.db.close()
    report.update(
        fixture_sha256=FIXTURE_HASH,
        files=hashes,
        questions=len(QUERIES),
        settings=config.model_dump(mode="json"),
        elapsed=time.monotonic() - start,
        peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    dest = Path("results") / uuid.uuid4().hex
    dest.mkdir(parents=True)
    (dest / "report.json").write_text(json.dumps(report, indent=2))
    print(dest, report["counts"])


if __name__ == "__main__":
    main()
