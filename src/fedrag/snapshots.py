"""Single-writer, per-site publication of verified model/index generations."""

import json
import os
import shutil
import tempfile
import time
import uuid
from pathlib import Path

import torch

from .pilot import CheckedEncoder, Pilot
from .retrieval import Encoder, Store, checksum
from .schema import models
from .training import validate


def publish(path: Path, data: dict | list):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w") as f:
        json.dump(data, f, sort_keys=True, allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)


def save_model(e: Encoder, path: Path, metadata: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(uuid.uuid4().hex + ".pt")
    torch.save(dict(state=e.state_dict(), version=e.version(), metadata=metadata), tmp)
    os.replace(tmp, path)


def identity(c: Pilot, e: Encoder, r: int, parent: str, partition: str) -> dict:
    name, rev, _, dim, _ = models.get(c.encoder, ["tiny", "v1", "", 128, 0])
    return dict(
        model=name,
        revision=rev,
        tokenizer=rev,
        width=dim,
        pooling=getattr(e, "pool", "projection"),
        normalization="L2",
        round=r,
        parent=parent,
        partition=partition,
        configuration=c.signature(),
        training=c.model_dump(mode="json", exclude={"root", "redact"}),
    )


def restore_state(e: Encoder, state: dict, version: str | None = None):
    current = e.state_dict()
    if list(state) != list(current) or any(
        x.shape != current[k].shape
        or x.dtype != current[k].dtype
        or not torch.isfinite(x).all()
        for k, x in state.items()
    ):
        raise ValueError("incompatible weights")
    e.load_state_dict(state)
    if version and version != e.version():
        raise ValueError("checkpoint mismatch")


def verify_partition(c: Pilot, i: int, partition: str):
    path = c.root / str(i)
    meta = json.loads((path / "site.json").read_text())
    if (
        meta["partition"] != partition
        or meta["client"] != i
        or any(
            checksum(path / f) != meta[f]
            for f in ("local.db", "train.json", "valid.json")
        )
    ):
        raise ValueError("local partition mismatch")


def refresh(c: Pilot, i: int, e: Encoder, r: int, parent: str, partition: str) -> dict:
    start = time.perf_counter()
    path = c.root / str(i)
    verify_partition(c, i, partition)
    folder = path / "generations" / uuid.uuid4().hex
    folder.mkdir(parents=True)
    # Source database is immutable after preparation. Training never writes it.
    for name in ("local.db", "valid.json"):
        shutil.copyfile(path / name, folder / name)
    s = Store(folder, c)
    try:
        meta = dict(identity(c, e, r, parent, partition), client=i)
        save_model(e, folder / "encoder.pt", meta)
        build = time.perf_counter()
        s.build(e)
        elapsed = time.perf_counter() - build
        metrics = validate(s)
        metrics.update(
            index_bytes=(folder / "index.faiss").stat().st_size, build_s=elapsed
        )
        index = s.active
    finally:
        s.db.close()
    version = e.version()
    files = {
        f: checksum(folder / f)
        for f in ("encoder.pt", "local.db", "index.faiss", "index.json")
    }
    publish(
        path / "active.json",
        dict(
            folder=folder.name, version=version, metadata=meta, index=index, files=files
        ),
    )
    return dict(
        metrics,
        refresh_s=time.perf_counter() - start,
        checkpoint_bytes=filesize(folder),
    )


def filesize(folder: Path) -> int:
    return (folder / "encoder.pt").stat().st_size


def opened(
    c: Pilot,
    i: int,
    partition: str,
    expected: str | None = None,
    shared: CheckedEncoder | None = None,
) -> Store:
    path = c.root / str(i)
    active = json.loads((path / "active.json").read_text())
    folder = path / "generations" / active["folder"]
    if folder.parent != path / "generations" or not folder.is_dir():
        raise ValueError("invalid generation")
    meta = active["metadata"]
    if (
        meta["configuration"] != c.signature()
        or meta["partition"] != partition
        or meta["client"] != i
        or (expected and active["version"] != expected)
    ):
        raise ValueError("stale generation")
    if any(
        checksum(folder / f) != active["files"][f]
        for f in ("encoder.pt", "local.db", "index.faiss", "index.json")
    ):
        raise ValueError("damaged generation")
    if shared is None:
        e = CheckedEncoder(c)
        ck = torch.load(folder / "encoder.pt", map_location="cpu", weights_only=True)
        if ck["metadata"] != meta or ck["version"] != active["version"]:
            raise ValueError("metadata mismatch")
        restore_state(e, ck["state"], active["version"])
    else:
        if (
            c.algorithm != "frozen"
            or shared.c.encoder != c.encoder
            or shared.version() != active["version"]
        ):
            raise ValueError("unsafe model sharing")
        e = shared
    store = Store(folder, c)
    try:
        store.load(e)
        if store.active != active["index"]:
            raise ValueError("generation mismatch")
        return store
    except Exception:
        store.db.close()
        raise
