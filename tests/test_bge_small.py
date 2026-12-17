import json
import runpy

import numpy as np
import pytest

from fedrag.retrieval import Encoder, Store
from fedrag.schema import Settings

pilot = runpy.run_path("scripts/check_bge_small.py")


def test_frozen_fixture():
    assert len(pilot["PASSAGES"]) >= 6
    assert len(pilot["QUERIES"]) >= 3
    assert all(expected in pilot["PASSAGES"] for _, expected in pilot["QUERIES"])
    assert (
        pilot["FIXTURE_HASH"]
        == "56b6dd22fff1cc5253abcb354d3736079e2fc5787bfdc531252f511898961113"
    )


def test_reference_order():
    scores = np.array([0.8, 0.8, 0.2])
    pilot["check_order"](scores, [1, 0, 2])
    with pytest.raises(AssertionError):
        pilot["check_order"](scores, [2, 0, 1])
    with pytest.raises(ValueError):
        pilot["check_order"](scores, [0, 0, 2])


def test_fingerprint_and_vectors(tmp_path):
    path = tmp_path / "model.safetensors"
    path.write_bytes(b"bad")
    with pytest.raises(ValueError, match="Fingerprint"):
        pilot["verify_file"](path, 3, "0" * 64)
    vectors = np.eye(1, 384)
    pilot["check_vectors"](vectors)
    with pytest.raises(AssertionError):
        pilot["check_vectors"](vectors * 2)
    vectors[0, 0] = np.nan
    with pytest.raises(ValueError):
        pilot["check_vectors"](vectors)


def test_index_binding(tmp_path, monkeypatch):
    c = Settings()
    encoder = Encoder(c)
    store = Store(tmp_path, c)
    try:
        monkeypatch.setattr(encoder, "index_format", lambda: {"pooling": "cls"})
        store.build(encoder)
        path = tmp_path / "index.json"
        data = json.loads(path.read_text())
        data[3]["pooling"] = "mean"
        path.write_text(json.dumps(data))
        with pytest.raises(ValueError, match="encoding mismatch"):
            store.load(encoder)
        data[3]["pooling"] = "cls"
        data[0] = "wrong"
        path.write_text(json.dumps(data))
        with pytest.raises(ValueError, match="index mismatch"):
            store.load(encoder)
    finally:
        store.db.close()
