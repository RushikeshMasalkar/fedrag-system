import json

import pytest
import torch
from fastapi.testclient import TestClient

from fedrag.aggregation import aggregate, route
from fedrag.api import admin, coordinator, silo
from fedrag.data import allocate, demo, prepare
from fedrag.evaluation import retrieval
from fedrag.experiment import worker
from fedrag.flower import load, rounds
from fedrag.generation import Silo, generator, mock
from fedrag.privacy import EgressGuard
from fedrag.retrieval import Encoder, Store, chunks
from fedrag.schema import Document, Packet, Query, Settings

Q = Query(id="q", query="What color is the beacon?")
H = "a" * 32


def output(value, h=H):
    return dict(claims=[dict(key="answer", value=value, sources=[h])])


@pytest.mark.parametrize(
    "text",
    [
        "unique hidden",
        "one two three four five six seven eight nine",
        "one TWO, three four five six seven eight",
    ],
)
def test_block(text):
    source = (
        text
        if "unique" in text
        else "start one two three four five six seven eight nine end"
    )
    with pytest.raises(ValueError):
        EgressGuard(Settings(disclose=True)).approve(
            output(text), {H}, [source], 0, "q"
        )


def test_policy():
    g = EgressGuard(Settings())
    assert g.approve(output("secret"), {H}, [], 0, "q").abstain
    g = EgressGuard(Settings(disclose=True, redact=["secret"]))
    assert (
        "secret" not in g.approve(output("secret"), {H}, [], 0, "q").model_dump_json()
    )
    for data in [
        dict(output("x"), passage="hidden"),
        output("x", "b" * 32),
        output("a" * 161),
    ]:
        with pytest.raises(ValueError):
            g.approve(data, {H}, [], 0, "q")


def test_typed_egress_rejection_categories():
    guard = EgressGuard(Settings(disclose=True))
    cases = [
            (dict(claims=[dict(key="answer", value="violet", sources=["b" * 32])]),
             "unknown_citation"),
            (dict(claims=[dict(key="answer", value="one two three four five six seven eight", sources=[H])]),
             "excessive_sequence_overlap"),
    ]
    for data, expected in cases:
            try:
                guard.approve(
                    data,
                    {H},
                    ["zero one two three four five six seven eight"],
                    0,
                    "q",
                )
            except ValueError as exc:
                assert getattr(exc, "reason").value == expected
            else:
                raise AssertionError("Expected egress rejection")


def test_config():
    with pytest.raises(ValueError):
        Settings(chunk=10)
    c = Settings(chunk=3, overlap=0)
    assert list(chunks(Document(id="x", text="a b c a b c d"), c)) == ["a b c", "d"]


@pytest.mark.parametrize("mode", ["dense", "hybrid", "bm25"])
def test_retrieve(tmp_path, mode):
    c = Settings(retrieval=mode)
    e = Encoder(c)
    s = Store(tmp_path, c)
    s.build(e)
    assert not s.search("anything")
    s.ingest([Document(id="x", text="blue sea"), Document(id="y", text="green sea")])
    s.build(e)
    assert not s.search("  ")
    assert s.search("blue")[0]["doc"] == "x"
    assert s.search("sea", lambda q, d: int("green" in d))[0]["doc"] == "y"
    if mode == "bm25":
        assert not s.search("absent")
    with torch.no_grad():
        next(e.parameters()).add_(1)
    with pytest.raises(ValueError):
        s.search("blue")
    with pytest.raises(ValueError):
        s.load(e)
    s.build(e)
    (tmp_path / "index.faiss").write_bytes(b"bad")
    with pytest.raises(ValueError):
        s.load(e)


def test_five(tmp_path, caplog, monkeypatch):
    c = Settings(root=tmp_path, disclose=True)
    prepare(c)
    stores = [worker(c, i, True) for i in range(5)]

    def checked(s):
        def gen(q, evidence):
            assert all(s.resolve(x["handle"])["text"] == x["text"] for x in evidence)
            return mock(q, evidence)

        return gen

    clients = {i: Silo(i, s, checked(s)).ask for i, s in enumerate(stores)}
    packets = route(Q, clients, list(clients))
    assert "SENTINEL" not in "".join(p.model_dump_json() for p in packets) + caplog.text
    out = aggregate(Q, packets)
    assert out["answer"] == "blue"
    for i, hs in out["claims"][0]["sources"].items():
        assert all(
            stores[i].resolve(h) and not stores[(i + 1) % 5].resolve(h) for h in hs
        )

    def leak(q, evidence):
        return output(evidence[0]["text"], evidence[0]["handle"])

    assert Silo(0, stores[0], leak).ask(Q).abstain

    def synth(q, payload):
        assert "SENTINEL" not in json.dumps(payload)
        return {"claims": payload[0]["claims"]}

    assert aggregate(Q, packets, 1, synth)["answer"] == "blue"
    monkeypatch.setenv("FED_CLIENT", "0")
    monkeypatch.setattr("fedrag.api.settings", lambda: c)
    r = TestClient(silo).post("/query", json=Q.model_dump())
    assert not Packet.model_validate_json(r.content).abstain
    assert "SENTINEL" not in r.text + caplog.text
    assert TestClient(admin).post("/ingest", json=[{"text": "SENTINEL"}]).json() == {
        "error": "invalid input"
    }
    assert "/ingest" not in coordinator.openapi()["paths"]
    assert (
        TestClient(silo).post("/query", json={"query": "SENTINEL"}).status_code == 422
    )
    assert not (tmp_path / "index.faiss").exists()


def test_conflict():
    packets = [
        Packet(client_id=i, query_id="q", model_version="mock", **output(v))
        for i, v in enumerate(["blue", "red"])
    ]
    assert aggregate(Q, packets)["abstain"]
    assert aggregate(Q, packets[:1], 2)["abstain"]
    with pytest.raises(ValueError):
        aggregate(Q, packets, 1, lambda q, p: output("x", "b" * 32))


def test_endpoint(monkeypatch):
    monkeypatch.setenv("LM_URL", "https://example.org/v1")
    with pytest.raises(ValueError):
        generator(Settings(generator="endpoint"))


@pytest.mark.parametrize("algo", ["fedavg", "fedprox"])
def test_training(tmp_path, algo):
    c = Settings(root=tmp_path / "local", clients=2, algorithm=algo, rounds=2)
    prepare(c)
    hist = rounds(c, tmp_path / "global")
    assert hist[0]["after"] == hist[1]["before"]
    for row in hist:
        assert (
            row["before"] != row["after"]
            and len(row["train"]) == 2
            and row["bytes"] > 0
            and row["loss"] > 0
        )
    for i in range(2):
        s = worker(c, i)
        assert s.encoder.version() == hist[-1]["after"]
        assert s.search("beacon")[0]["model"] == hist[-1]["after"]
    e = Encoder(c)
    file = tmp_path / "global/round-2.pt"
    load(e, file)
    assert e.version() == hist[-1]["after"]
    torch.save(dict(state={}, version="bad"), file)
    with pytest.raises(ValueError):
        load(e, file)


@pytest.mark.parametrize("p", ["iid", "mild", "moderate", "strong"])
def test_partition(p):
    docs, *_ = demo(5)
    c = Settings(partition=p)
    assert allocate(docs, c) == allocate(docs, c)
    assert len(allocate(docs, c)) == len(docs)


def test_metrics():
    assert retrieval(["a", "b"], {"b": 1})["mrr10"] == 0.5
