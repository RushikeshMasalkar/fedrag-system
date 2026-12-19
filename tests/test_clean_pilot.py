import json
from types import SimpleNamespace
from zipfile import ZipFile

import httpx
import pytest
import torch
from flwr.app import ArrayRecord, MetricRecord, RecordDict
from flwr.serverapp.strategy import FedAvg

from fedrag.benchmark import answer_metrics, build, evaluate, plan, prepared
from fedrag.coordination import Envelope, approval, decide
from fedrag.data import demo, prepare
from fedrag.flower import checked_updates, rounds
from fedrag.local import Service
from fedrag.optimization import Pair, contrast, negatives, penalty, positive_texts
from fedrag.partitioning import assignment, isolate, native_feb
from fedrag.pilot import CheckedEncoder, Pilot
from fedrag.pilot_report import compare, read, run
from fedrag.retrieval import Store
from fedrag.schema import Claim, Packet, Query, Question
from fedrag.snapshots import opened, refresh, restore_state
from fedrag.training import questions


def config(root, **changes):
    data = Pilot.load("configs/pilot/smoke.yaml").model_dump()
    return Pilot.model_validate(dict(data, root=root, **changes))


Q = Query(id="q1", query="What city?")


def wire(i, key="answer", value="A"):
    packet = Packet(
        query_id=Q.id,
        client_id=i,
        model_version="mock",
        claims=[Claim(key=key, value=value, sources=[f"{i:032x}"])] if value else [],
    )
    return (
        i,
        Envelope(protocol="clean-claims.v1", packet=packet).model_dump_json().encode(),
    )


@pytest.mark.parametrize("count,threshold", [(5, 4), (10, 7), (20, 14)])
def test_quorum(count, threshold):
    ids = list(range(count))
    votes = [wire(i, value="A" if i < threshold else "B") for i in ids]
    assert decide(Q, ids, votes, 2)["abstain"]
    assert decide(Q, ids, votes, 2, "supermajority")["answer"] == "a"
    votes[threshold - 1] = wire(threshold - 1, value="")
    assert decide(Q, ids, votes, 2, "supermajority")["abstain"]
    assert decide(Q, ids, votes, 2, "majority")["answer"] == "a"


@pytest.mark.parametrize(
    "case",
    [
        "duplicate",
        "wrong",
        "missing",
        "field",
        "query",
        "handle",
        "protocol",
        "huge",
        "extra",
    ],
)
def test_invalid_wire(case):
    a, b = wire(0), wire(1)
    raw = json.loads(b[1])
    packet = raw["packet"]
    responses = [a, b]
    if case == "duplicate":
        responses[1] = a
    if case == "wrong":
        packet["client_id"] = 0
    if case == "missing":
        responses.pop()
    if case == "field":
        packet["prompt"] = "SENTINEL"
    if case == "query":
        packet["query_id"] = "q2"
    if case == "handle":
        packet["claims"][0]["sources"] = ["0" * 32]
    if case == "protocol":
        raw["protocol"] = "future"
    if case == "huge":
        packet["claims"][0]["value"] = "a" * 20000
    if case == "extra":
        packet["claims"] *= 2
    if case not in ("duplicate", "missing"):
        responses[1] = (1, json.dumps(raw).encode())
    with pytest.raises(ValueError):
        decide(Q, [0, 1], responses, 1)


def test_chain():
    responses = [wire(0, "bridge", "Ria"), wire(1, "via Ria", "Paris")]
    result = decide(Q, [0, 1], responses, 1, chain=True)
    assert result["answer"] == "paris" and result["path"] == ["bridge", "via ria"]
    assert [list(x["sources"]) for x in result["claims"]] == [[0], [1]]
    assert decide(Q, [0], responses[:1], 1, chain=True)["abstain"]
    with pytest.raises(ValueError):
        decide(Q, [0, 1], responses, 1)
    assert decide(Q, [0, 1], responses, 1, chain=True, select=lambda _: None)["abstain"]
    with pytest.raises(ValueError):
        decide(Q, [0, 1], responses, 1, chain=True, select=lambda _: 1)
    assert decide(Q, [0, 1, 2], responses + [wire(2, value="London")], 1, chain=True)[
        "abstain"
    ]


def test_synthesis():
    report = {"central_calls": 0}

    def respond(request):
        assert "SENTINEL" not in request.content.decode()
        return httpx.Response(
            200,
            json=dict(
                model="qwen",
                choices=[
                    dict(finish_reason="stop", message=dict(content=json.dumps(body)))
                ],
            ),
        )

    with httpx.Client(
        base_url="http://127.0.0.1", transport=httpx.MockTransport(respond)
    ) as api:
        body = {"selection": "accept"}
        assert approval(api, "qwen", Q, ("ok",), report) == 0
        body["answer"] = "unapproved"
        with pytest.raises(ValueError):
            approval(api, "qwen", Q, ("ok",), report)
    assert report["central_calls"] == 2


def test_objective():
    assert contrast(torch.tensor([1000.0, 1000.0, 1000.0]), 2).item() == pytest.approx(
        0.405465, abs=1e-4
    )
    p = torch.tensor([3.0], requires_grad=True)
    origin = [torch.tensor([1.0])]
    penalty([p], origin, 0).backward()
    assert p.grad.item() == 0
    penalty([p], origin, 0.25).backward()
    assert p.grad.item() == 0.5 and origin[0].item() == 1
    a = Pair("a", ["yes"], ["no"], {"doc"}, {"doc"})
    b = Pair("b", ["also"], [], {"doc"}, {"doc"})
    c = Pair("c", ["yes", "other"], [], {"else"}, {"else"})
    assert negatives(a, [a, b, c]) == ["no", "other"]


def message(n, value):
    content = RecordDict(
        {
            "metrics": MetricRecord({"num-examples": n, "loss": 1.0}),
            "arrays": ArrayRecord(
                {"net.weight": torch.full((128, 128), value, dtype=torch.float)}
            ),
        }
    )
    return SimpleNamespace(
        content=content,
        has_error=lambda: False,
        metadata=SimpleNamespace(src_node_id=n),
    )


@pytest.mark.parametrize(
    "n,value", [(0, 1), (-1, 1), (2.5, 1), (100, 1), (2, float("nan"))]
)
def test_invalid_updates(tmp_path, n, value):
    with pytest.raises(ValueError):
        checked_updates(CheckedEncoder(config(tmp_path)), [message(n, value)], 5)


def test_weights(tmp_path):
    e = CheckedEncoder(config(tmp_path))
    e.register_buffer("counter", torch.tensor(7))
    updates = checked_updates(e, [message(1, 1), message(3, 3), message(0, 7)], 5)
    result, _ = FedAvg().aggregate_train(1, updates)
    assert result is not None
    state = result.to_torch_state_dict()
    assert list(state) == ["net.weight"] and float(state["net.weight"][0, 0]) == 2.5
    assert int(e.counter) == 7
    with pytest.raises(ValueError):
        restore_state(e, dict(reversed(list(e.state_dict().items()))))
    with pytest.raises(ValueError):
        restore_state(e, dict(e.state_dict(), counter=torch.ones(3)))


@pytest.mark.parametrize("algo", ["fedavg", "fedprox"])
def test_pilot_recovery(tmp_path, algo):
    c = config(tmp_path, algorithm=algo, refresh="final")
    m = prepare(c)
    dest = c.root / "server"
    hist = rounds(c, dest)
    assert hist[0]["validation"] == {} and len(hist[-1]["validation"]) == 5
    assert hist[-1]["participation"] == 0.8 and hist[0]["after"] == hist[1]["before"]
    assert (
        sum(x["prox"] for x in hist[0]["train"].values()) > 0
        if algo == "fedprox"
        else all(x["prox"] == 0 for x in hist[0]["train"].values())
    )
    (dest / "history.json").write_text(json.dumps(hist[:1]))
    assert rounds(c, dest)[1]["after"] == hist[1]["after"]
    with pytest.raises(ValueError):
        rounds(config(tmp_path, lr=0.1), dest)
    with pytest.raises(ValueError):
        opened(c, 0, m["partition"], hist[0]["after"])
    s = opened(c, 0, m["partition"], hist[1]["after"])
    assert s.search("beacon")
    s.db.close()


def test_interruption(tmp_path, monkeypatch):
    c = config(tmp_path, algorithm="frozen")
    m = prepare(c)
    e = CheckedEncoder(c)

    def rebuild():
        refresh(c, 0, e, 0, e.version(), m["partition"])

    rebuild()
    active = tmp_path / "0/active.json"
    before = active.read_bytes()

    def crash(*args):
        raise RuntimeError("interrupt")

    monkeypatch.setattr(Store, "build", crash)
    with pytest.raises(RuntimeError):
        rebuild()
    assert active.read_bytes() == before
    s = opened(c, 0, m["partition"])
    assert s.search("beacon")
    s.db.close()
    (s.path / "index.faiss").write_bytes(b"corrupt")
    with pytest.raises(ValueError):
        opened(c, 0, m["partition"])


@pytest.mark.parametrize(
    "settings",
    [
        dict(algorithm="local"),
        dict(personalize=True),
        dict(algorithm="frozen", families=["tiny"] * 5),
    ],
)
def test_export(tmp_path, settings):
    c = config(tmp_path / "private", **settings)
    file = run(c, tmp_path)
    report = read(file)
    assert report["status"] == "complete" and report["calls"] == 0
    assert report["summary"]["recall10"]["value"] == 1
    assert report["summary"]["joint_em"] is None
    assert compare(report, report, "em")["difference"] == 0
    with pytest.raises(ValueError):
        compare(report, dict(report, held="bad"), "em")
    with ZipFile(file) as z:
        for name in z.namelist():
            assert b"SENTINEL" not in z.read(name) and b"beacon glows" not in z.read(
                name
            )
    with ZipFile(file, "a") as z:
        z.writestr("extra", "forbidden")
    with pytest.raises(ValueError):
        read(file)


def test_transport_failure(tmp_path, caplog):
    c = config(tmp_path, algorithm="frozen", selected=[0, 1])
    m = prepare(c)
    trained = build(c, m["partition"])
    report = {}
    service = Service(c)

    def fail(*args):
        raise ValueError("SENTINEL")

    service.generate = fail
    evaluate(c, m, trained, service, report, lambda: None, unavailable=(1,))
    assert report["completed"] == 0 and report["routes"][0]["status"] == "failed"
    assert "SENTINEL" not in json.dumps(report) + caplog.text


def test_hotpot(tmp_path):
    folder = tmp_path / "hotpot"
    folder.mkdir()
    for split in ("train", "dev"):
        data = [
            dict(
                _id=split,
                question=f"{split} question",
                answer="PRIVATE",
                context=[
                    ["First", ["extra noise", "fact here"]],
                    ["Second", ["also supported"]],
                    ["Other", ["ordinary text"]],
                ],
                supporting_facts=[["First", 1], ["Second", 0]],
            )
        ]
        (folder / f"{split}.json").write_text(json.dumps(data))
    c = config(
        tmp_path / "sites",
        dataset="hotpot",
        contract="retrieval",
        strategy="paragraph",
        algorithm="frozen",
        allocation="dispersed",
    )
    m = prepare(c, tmp_path)
    assert m["duplicates"] == 3 and m["dispersion"] == {2: 1}
    positives = []
    for i in range(c.clients):
        s = Store(c.root / str(i), c)
        for f in ("train", "valid"):
            for q in questions(s.path / f"{f}.json"):
                assert not q.answers and q.id == "train"
                positives.extend(positive_texts(s, q))
        s.db.close()
    assert sorted(positives) == ["also supported", "fact here"]
    report = read(run(c, tmp_path, tmp_path))
    assert (
        report["summary"]["fact_recall"]["numerator"] == 2
        and report["summary"]["em"]["value"] is None
    )
    assert (
        answer_metrics(Question(id="1", query="x", answers=["yes"]), "yes indeed")["f1"]
        == 0
    )
    (c.root / "0/train.json").write_text("[] ")
    with pytest.raises(ValueError):
        prepared(c, tmp_path)


@pytest.mark.parametrize(
    "method", ["standard", "quantity", "topic", "mixed", "together"]
)
def test_splits(tmp_path, method):
    docs, train, held = demo(5)
    c = config(tmp_path, allocation=method, clients=10)
    assert assignment(docs, held, c) == assignment(docs[::-1], held, c)
    assert not list(isolate([held[0], held[0].model_copy(update={"id": "x"})], held))
    with pytest.raises(ValueError):
        list(isolate(train, held * 2))
    if method == "together":
        assert len(set(assignment(docs, held, c).values())) == 1


def test_native_feb(tmp_path):
    for d in ["engines", "queries", "qrels"]:
        (tmp_path / d).mkdir()
    names = [f"r{i}" for i in range(16)]
    (tmp_path / "engines/engines.csv").write_text("name\n" + "\n".join(names))
    (tmp_path / "queries/requests.tsv").write_text("1\trequest")
    for task, item in [("RS", "r1"), ("RM", "doc")]:
        (tmp_path / f"qrels/BEIR-QRELS-{task}.txt").write_text(f"1 Q0 {item} 1")
    for n in names:
        path = tmp_path / "corpora" / n
        path.mkdir(parents=True)
        (path / "corpus.jsonl").write_text('{"_id":"doc","text":"example"}')
    assert native_feb(tmp_path)["resources"] == 16
    (tmp_path / "qrels/BEIR-QRELS-RS.txt").write_text("1 Q0 missing 1")
    with pytest.raises(ValueError):
        native_feb(tmp_path)


def test_plans():
    assert plan(Pilot.load("configs/pilot/hotpot.yaml"))["optimizer_steps_max"] == 10
    assert plan(Pilot.load("configs/pilot/frozen.yaml"))["local_calls_max"] == 50


@pytest.mark.parametrize("case", ["missing", "stale", "valid"])
def test_grid_delivery(tmp_path, case):
    from flwr.app import Context
    from flwr.supercore.task_identity import TaskIdentity

    from fedrag.flower import client

    c = config(tmp_path, clients=2, rounds=1)
    prepare(c)
    TaskIdentity.run_id, TaskIdentity.node_id, TaskIdentity.task_id = 1, 0, 1

    class Grid:
        def get_node_ids(self):
            return [8, 9]

        def send_and_receive(self, messages, timeout):
            assert timeout == 300
            if case == "missing":
                return []
            result = []
            for m in messages:
                i = m.metadata.dst_node_id
                reply = client(
                    m,
                    Context(
                        1,
                        i,
                        {"partition-id": i - 8},
                        RecordDict(),
                        {"settings": c.model_dump_json()},
                    ),
                )
                if case == "stale":
                    reply.content["receipt"]["round"] = 0
                result.append(reply)
            return result

    if case == "valid":
        assert rounds(c, tmp_path / "server", Grid())[0]["execution"] == "grid"
    else:
        with pytest.raises((RuntimeError, ValueError)):
            rounds(c, tmp_path / "server", Grid())


def test_transformer_adapter(tmp_path, monkeypatch):
    from sentence_transformers import SentenceTransformer
    from sentence_transformers.sentence_transformer.modules import Pooling
    from transformers import BertConfig, BertModel, BertTokenizer

    from fedrag import pilot
    from fedrag.schema import models

    root = tmp_path / "model"
    root.mkdir()
    (root / "vocab.txt").write_text(
        "\n".join(
            [
                "[PAD]",
                "[UNK]",
                "[CLS]",
                "[SEP]",
                "[MASK]",
                "archive",
                "station",
                "beacon",
                "blue",
            ]
            + [str(i) for i in range(31)]
        )
    )
    BertTokenizer(vocab=str(root / "vocab.txt")).save_pretrained(root)
    torch.manual_seed(42)
    BertModel(
        BertConfig(
            vocab_size=40,
            hidden_size=16,
            num_hidden_layers=1,
            num_attention_heads=2,
            intermediate_size=32,
        )
    ).save_pretrained(root)
    net = SentenceTransformer(str(root), device="cpu", local_files_only=True)
    net[1] = Pooling(16, pooling_mode="cls")
    target = tmp_path / "bert"
    net.save_pretrained(str(target))
    monkeypatch.setitem(models, "small", [str(target), "fixture", "fixture", 16, 512])
    monkeypatch.setattr(pilot, "verify_weights", lambda _: None)
    c = config(
        tmp_path / "sites", encoder="small", clients=2, rounds=1, last_layers=1, pairs=2
    )
    m = prepare(c)
    hist = rounds(c, c.root / "server")
    assert hist[0]["before"] != hist[0]["after"]
    s = opened(c, 0, m["partition"], hist[0]["after"])
    assert s.search("station")
    with pytest.raises(ValueError):
        s.search("station " * 600)
    s.db.close()


def test_streamed_wiki(tmp_path):
    import bz2

    folder = tmp_path / "hotpot"
    (folder / "wiki").mkdir(parents=True)
    for split in ("train", "dev"):
        item = dict(
            _id=split,
            question=split,
            answer="x",
            context=[["missing", ["leak"]]],
            supporting_facts=[["Real", 0], ["missing", 0]],
        )
        (folder / f"{split}.json").write_text(json.dumps([item]))
    with bz2.open(folder / "wiki/data.bz2", "wt") as f:
        for _ in range(2):
            print(
                json.dumps(
                    dict(title="Real", text=["Some <b>text</b>", "next sentence"])
                ),
                file=f,
            )
    c = config(
        tmp_path / "local",
        dataset="hotpot",
        strategy="paragraph",
        contract="retrieval",
        algorithm="frozen",
        wiki_documents=2,
    )
    report = read(run(c, tmp_path, tmp_path))
    assert report["version"] == "restricted-wiki-prefix"
    assert (
        report["duplicates"] == 1 and report["summary"]["fact_recall"]["value"] == 0.5
    )


def test_local_endpoint(tmp_path):
    from fedrag.schema import Document

    c = config(tmp_path, algorithm="frozen", generator="endpoint", evidence=2)
    e = CheckedEncoder(c)
    store = Store(tmp_path, c)
    store.ingest(
        [
            Document(
                id=str(i),
                text=f"Archive P1 signal blue near the harbour number {i} now.",
            )
            for i in range(3)
        ]
    )
    store.build(e)

    def respond(req):
        if req.url.path.endswith("models"):
            return httpx.Response(200, json={"data": [{"id": c.model_alias}]})
        payload = json.loads(req.content)
        if req.url.path.endswith("apply-template"):
            return httpx.Response(
                200, json={"prompt": payload["messages"][1]["content"]}
            )
        if req.url.path.endswith("tokenize"):
            n = len(json.loads(payload["content"])["evidence"])
            return httpx.Response(200, json={"tokens": [1] * (n * 900)})
        evidence = json.loads(payload["messages"][1]["content"])["evidence"]
        assert len(evidence) == 1
        content = json.dumps(
            {
                "claims": [
                    {
                        "key": "answer",
                        "value": "blue",
                        "sources": [evidence[0]["handle"]],
                    }
                ]
            }
        )
        return httpx.Response(
            200,
            json=dict(
                model=c.model_alias,
                choices=[dict(finish_reason="stop", message=dict(content=content))],
            ),
        )

    try:
        with httpx.Client(
            base_url="http://127.0.0.1/v1/", transport=httpx.MockTransport(respond)
        ) as api:
            service = Service(c, api)
            stats = {}
            packet = service.respond(
                0,
                store,
                Query(id="q", query="What signal for P1?"),
                stats,
                lambda *_: None,
            )
            assert b"blue" in packet and b"harbour" not in packet
            assert stats["excluded"] == 1 and service.calls["completion_attempts"] == 1
    finally:
        store.db.close()


def test_gguf_guard(tmp_path):
    from fedrag.pilot import generator_file

    f = tmp_path / "wrong.gguf"
    f.write_text("test")
    with pytest.raises(ValueError):
        generator_file("qwen3-4b", f)
