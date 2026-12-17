import json
import math
import os
import random
import statistics
import time
from pathlib import Path

import torch
from flwr.app import (
    ArrayRecord,
    ConfigRecord,
    Context,
    Message,
    MetricRecord,
    RecordDict,
)
from flwr.clientapp import ClientApp
from flwr.serverapp import ServerApp
from flwr.serverapp.strategy import FedAvg

from .retrieval import Encoder, Store
from .schema import Settings
from .training import fit, validate

client = ClientApp()
server = ServerApp()


def restore(e: Encoder, state: dict, version: str | None = None):
    current = e.state_dict()
    if state.keys() != current.keys() or any(
        x.shape != current[k].shape
        or x.dtype != current[k].dtype
        or not torch.isfinite(x).all()
        for k, x in state.items()
    ):
        raise ValueError("incompatible weights")
    e.load_state_dict(state)
    if version and version != e.version():
        raise ValueError("checkpoint mismatch")


def save(e: Encoder, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(dict(state=e.state_dict(), version=e.version()), path)


def load(e: Encoder, path: Path):
    ck = torch.load(path, map_location="cpu", weights_only=True)
    restore(e, ck["state"], ck["version"])


def handle(msg: Message, ctx: Context) -> Message:
    t = time.perf_counter()
    c = (
        Settings.model_validate_json(str(ctx.run_config["settings"]))
        if "settings" in ctx.run_config
        else Settings.load(os.environ["FED_CONFIG"])
    )
    i = int(
        ctx.node_config["partition-id"]
        if "partition-id" in ctx.node_config
        else os.environ["FED_CLIENT"]
    )
    cfg = msg.content["config"]
    torch.manual_seed(c.seed + i + int(str(cfg["round"])))
    if cfg["algorithm"] != c.algorithm or cfg["mu"] != c.mu:
        raise ValueError("round configuration mismatch")
    e = Encoder(c)
    restore(
        e,
        msg.content.array_records["arrays"].to_torch_state_dict(),
        str(cfg["version"]),
    )
    store = Store(c.root / str(i), c)
    out = RecordDict()
    if msg.metadata.message_type == "train":
        metrics = fit(e, store)
        out["arrays"] = ArrayRecord(e.state_dict())
    else:
        save(e, store.path / "encoder.pt")
        store.build(e)
        metrics = validate(store)
    store.db.close()
    metrics["seconds"] = time.perf_counter() - t
    out["metrics"] = MetricRecord(metrics)
    return Message(content=out, reply_to=msg)


client.train()(handle)
client.evaluate()(handle)


def rounds(c: Settings, dest: Path, grid=None) -> list[dict]:
    if c.algorithm not in ("fedavg", "fedprox"):
        raise ValueError("select a federated algorithm")
    torch.manual_seed(c.seed)
    e = Encoder(c)
    rng = random.Random(c.seed)
    if grid is None:
        from flwr.supercore.task_identity import TaskIdentity

        TaskIdentity.run_id, TaskIdentity.node_id, TaskIdentity.task_id = 1, 0, 1
    nodes = list(range(1, c.clients + 1))
    if grid is not None:
        deadline = time.monotonic() + 300
        while len(nodes_now := list(grid.get_node_ids())) < c.clients:
            if time.monotonic() > deadline:
                raise TimeoutError("insufficient nodes")
            time.sleep(1)
        nodes = sorted(nodes_now)[: c.clients]
    strategy = FedAvg()
    history = []
    for r in range(1, c.rounds + 1):
        start = time.perf_counter()
        selected = rng.sample(nodes, math.ceil(c.fraction * len(nodes)))
        before = e.version()

        def send(kind: str, ids: list[int]):
            arrays = ArrayRecord(e.state_dict())
            config = ConfigRecord(
                {
                    "version": e.version(),
                    "round": r,
                    "algorithm": c.algorithm,
                    "mu": c.mu,
                }
            )
            messages = [
                Message(
                    content=RecordDict({"arrays": arrays, "config": config}),
                    message_type=kind,
                    dst_node_id=i,
                )
                for i in ids
            ]
            if grid is None:
                replies = [
                    client(
                        m,
                        Context(
                            1,
                            i,
                            {"partition-id": i - 1},
                            RecordDict(),
                            {"settings": c.model_dump_json()},
                        ),
                    )
                    for m, i in zip(messages, ids)
                ]
            else:
                replies = list(grid.send_and_receive(messages))
            if (
                {m.metadata.src_node_id for m in replies} != set(ids)
                or len(replies) != len(ids)
                or any(m.has_error() for m in replies)
            ):
                raise RuntimeError("missing client")
            size = sum(
                record.count_bytes()
                for m in messages + replies
                for record in m.content.values()
            )
            return replies, size

        replies, upload = send("train", selected)
        valid = [m for m in replies if m.content["metrics"]["num-examples"] > 0]
        for m in valid:
            restore(e, m.content["arrays"].to_torch_state_dict())
        if not valid:
            raise ValueError("no training pairs")
        t = time.perf_counter()
        aggregated, metrics = strategy.aggregate_train(r, valid)
        if aggregated is None or metrics is None:
            raise RuntimeError("aggregation failed")
        restore(e, aggregated.to_torch_state_dict())
        server_time = time.perf_counter() - t
        save(e, dest / f"round-{r}.pt")
        results, download = send("evaluate", nodes)
        scores = [
            float(x.content["metrics"]["recall10"])
            for x in results
            if x.content["metrics"]["num-examples"]
        ]
        history.append(
            dict(
                round=r,
                before=before,
                after=e.version(),
                loss=metrics["loss"],
                bytes=upload + download,
                aggregation_seconds=server_time,
                round_seconds=time.perf_counter() - start,
                participation=len(valid) / len(nodes),
                train={
                    x.metadata.src_node_id: dict(x.content["metrics"]) for x in replies
                },
                validation={
                    x.metadata.src_node_id: dict(x.content["metrics"]) for x in results
                },
                mean=statistics.mean(scores) if scores else None,
                worst=min(scores, default=None),
                variance=statistics.pvariance(scores) if scores else None,
            )
        )
        (dest / "history.json").write_text(json.dumps(history, indent=2))
    return history


@server.main()
def main(grid, context: Context):
    rounds(
        Settings.load(os.environ["FED_CONFIG"]),
        Path("checkpoints") / str(context.run_id),
        grid,
    )
