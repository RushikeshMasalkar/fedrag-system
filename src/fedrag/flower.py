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

from .optimization import train
from .pilot import CheckedEncoder, Pilot, configuration
from .retrieval import Encoder, Store, checksum
from .schema import Settings, digest
from .snapshots import (
    identity,
    publish,
    refresh,
    restore_state,
    save_model,
    verify_partition,
)
from .training import fit, validate

client = ClientApp()
server = ServerApp()


restore = restore_state


def save(e: Encoder, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    save_model(e, path, {})


def load(e: Encoder, path: Path):
    ck = torch.load(path, map_location="cpu", weights_only=True)
    restore(e, ck["state"], ck["version"])


def handle(msg: Message, ctx: Context) -> Message:
    t = time.perf_counter()
    c = (
        (
            Pilot
            if "protocol" in json.loads(str(ctx.run_config["settings"]))
            else Settings
        ).model_validate_json(str(ctx.run_config["settings"]))
        if "settings" in ctx.run_config
        else configuration(os.environ["FED_CONFIG"])
    )
    i = int(
        ctx.node_config["partition-id"]
        if "partition-id" in ctx.node_config
        else os.environ["FED_CLIENT"]
    )
    cfg = msg.content.config_records["config"]
    torch.manual_seed(c.seed + i + int(str(cfg["round"])))
    if cfg["algorithm"] != c.algorithm or cfg["mu"] != c.mu:
        raise ValueError("round configuration mismatch")
    e = CheckedEncoder(c) if isinstance(c, Pilot) else Encoder(c)
    restore(
        e,
        msg.content.array_records["arrays"].to_torch_state_dict(),
        str(cfg["version"]),
    )
    if isinstance(c, Pilot):
        partition = str(cfg["partition"])
        if cfg["configuration"] != c.signature() or not 0 <= i < c.clients:
            raise ValueError("configuration mismatch")
        verify_partition(c, i, partition)
    store = Store(c.root / str(i), c)
    out = RecordDict()
    try:
        if msg.metadata.message_type == "train":
            metrics = (
                train(e, store, c, c.seed + i + int(str(cfg["round"])))
                if isinstance(c, Pilot)
                else fit(e, store)
            )
            out["arrays"] = ArrayRecord(
                {
                    name: p.detach()
                    for name, p in e.named_parameters()
                    if p.requires_grad
                }
            )
        elif isinstance(c, Pilot):
            metrics = refresh(
                c, i, e, int(str(cfg["round"])), str(cfg["parent"]), partition
            )
        else:
            save(e, store.path / "encoder.pt")
            store.build(e)
            metrics = validate(store)
        out["receipt"] = ConfigRecord(
            dict(
                round=cfg["round"],
                version=cfg["version"],
                client=i,
                configuration=cfg["configuration"],
                partition=cfg["partition"],
            )
        )
    finally:
        store.db.close()
    metrics["seconds"] = time.perf_counter() - t
    out["metrics"] = MetricRecord(metrics)
    return Message(content=out, reply_to=msg)


client.train()(handle)
client.evaluate()(handle)


def checked_updates(e: Encoder, replies: list[Message], maximum: int) -> list[Message]:
    expected = {k: p for k, p in e.named_parameters() if p.requires_grad}
    valid = []
    for msg in replies:
        metrics = msg.content.metric_records["metrics"]
        count = metrics["num-examples"]
        if (
            type(count) is not int
            or not 0 <= count <= maximum
            or any(
                not isinstance(n, (int, float)) or not math.isfinite(n)
                for n in metrics.values()
            )
        ):
            raise ValueError("invalid training metrics")
        state = msg.content.array_records["arrays"].to_torch_state_dict()
        if list(state) != list(expected) or any(
            t.shape != expected[k].shape
            or t.dtype != expected[k].dtype
            or not torch.isfinite(t).all()
            for k, t in state.items()
        ):
            raise ValueError("invalid parameter update")
        if count:
            valid.append(msg)
    if not valid:
        raise ValueError("no training pairs")
    return valid


def parameter_hashes(e: Encoder) -> dict[str, str]:
    return {
        k: digest(p.detach().cpu().contiguous().numpy().tobytes())
        for k, p in e.named_parameters()
    }


def changed_parameters(e: Encoder, previous: dict[str, str]) -> dict:
    current = parameter_hashes(e)
    changed = sorted(k for k in previous if current[k] != previous[k])
    trainable = sorted(k for k, p in e.named_parameters() if p.requires_grad)
    if not changed or not set(changed) <= set(trainable):
        raise ValueError("zero update or frozen weights changed")
    return dict(
        changed=changed,
        trainable=trainable,
        trainable_count=sum(p.numel() for p in e.parameters() if p.requires_grad),
    )


def rounds(c: Settings, dest: Path, grid=None) -> list[dict]:
    if c.algorithm not in ("fedavg", "fedprox"):
        raise ValueError("select a federated algorithm")
    torch.manual_seed(c.seed)
    e = CheckedEncoder(c) if isinstance(c, Pilot) else Encoder(c)
    from .optimization import layers_for_training

    if isinstance(c, Pilot):
        layers_for_training(e, c)
    audited = isinstance(c, Pilot) and bool(c.hotpot_source)
    if audited and c.encoder == "small":
        last = e.net[0].auto_model.encoder.layer[-1]
        if {id(p) for p in last.parameters()} != {
            id(p) for p in e.parameters() if p.requires_grad
        }:
            raise ValueError("expected only final encoder block")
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
        if len(nodes_now) != c.clients:
            raise ValueError("unexpected federation membership")
        nodes = sorted(nodes_now)
    strategy = FedAvg()
    history: list[dict] = []
    config_id = c.signature() if isinstance(c, Pilot) else "legacy"
    partition = (
        (c.root / "partition.sha256").read_text().strip()
        if isinstance(c, Pilot)
        else "legacy"
    )
    if isinstance(c, Pilot) and (dest / "history.json").exists():
        history = json.loads((dest / "history.json").read_text())
        last = history[-1]
        if (
            last["round"] != len(history)
            or last["configuration"] != config_id
            or last["partition"] != partition
            or last["nodes"] != nodes
            or last.get("execution") != ("grid" if grid is not None else "in-process")
        ):
            raise ValueError("incompatible recovery")
        checkpoint = dest / f"round-{len(history)}.pt"
        if checksum(checkpoint) != last["checkpoint_sha256"]:
            raise ValueError("corrupt checkpoint")
        load(e, checkpoint)
        if e.version() != last["after"]:
            raise ValueError("stale checkpoint")
    for r in range(1, c.rounds + 1):
        start = time.perf_counter()
        selected = rng.sample(nodes, math.ceil(c.fraction * len(nodes)))
        if r <= len(history):
            continue
        before = e.version()
        previous = parameter_hashes(e) if audited else {}

        def send(kind: str, ids: list[int]):
            arrays = ArrayRecord(e.state_dict())
            config = ConfigRecord(
                {
                    "version": e.version(),
                    "round": r,
                    "algorithm": c.algorithm,
                    "mu": c.mu,
                    "configuration": config_id,
                    "partition": partition,
                    "parent": before,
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
                replies = list(grid.send_and_receive(messages, timeout=300))
            if (
                {m.metadata.src_node_id for m in replies} != set(ids)
                or len(replies) != len(ids)
                or any(m.has_error() for m in replies)
            ):
                raise RuntimeError("missing client")
            sites = set()
            for m in replies:
                receipt = m.content["receipt"]
                if (
                    any(
                        receipt[k] != config[k]
                        for k in ("round", "version", "partition", "configuration")
                    )
                    or receipt["client"] in sites
                    or type(receipt["client"]) is not int
                    or not 0 <= int(str(receipt["client"])) < c.clients
                    or (
                        grid is None
                        and m.metadata.src_node_id != int(str(receipt["client"])) + 1
                    )
                ):
                    raise ValueError("stale or duplicate reply")
                sites.add(receipt["client"])
            if kind == "evaluate" and sites != set(range(c.clients)):
                raise ValueError("incomplete distribution")

            def size(items):
                return sum(
                    record.count_bytes() for m in items for record in m.content.values()
                )

            return replies, size(messages), size(replies)

        replies, down, up = send("train", selected)
        valid = checked_updates(e, replies, c.pairs)
        t = time.perf_counter()
        aggregated, metrics = strategy.aggregate_train(r, valid)
        if aggregated is None or metrics is None:
            raise RuntimeError("aggregation failed")
        state = e.state_dict()
        state.update(aggregated.to_torch_state_dict())
        restore(e, state)
        server_time = time.perf_counter() - t
        audit = {}
        if audited:
            steps = sum(int(str(x.content["metrics"]["steps"])) for x in valid)
            if steps <= 0 or any(
                x.content["metrics"]["steps"] != x.content["metrics"]["num-examples"]
                for x in valid
            ):
                raise ValueError("ineffective local training")
            audit = dict(
                **changed_parameters(e, previous), steps=steps, trainers=len(valid)
            )
        checkpoint = dest / f"round-{r}.pt"
        save_model(
            e,
            checkpoint,
            identity(c, e, r, before, partition) if isinstance(c, Pilot) else {},
        )
        results, dist, ack = (
            ([], 0, 0)
            if isinstance(c, Pilot) and c.refresh == "final" and r < c.rounds
            else send("evaluate", nodes)
        )
        scores = [
            float(x.content["metrics"]["recall10"])
            for x in results
            if x.content["metrics"]["num-examples"]
        ]
        if audited:
            indexes = []
            for i in range(c.clients):
                active = json.loads((c.root / str(i) / "active.json").read_text())
                if active["version"] != e.version() or active["metadata"]["round"] != r:
                    raise ValueError("stale round index")
                indexes.append(active["index"])
            audit["indexes"] = indexes
        history.append(
            dict(
                round=r,
                before=before,
                **audit,
                after=e.version(),
                loss=metrics["loss"],
                bytes=up + down + dist + ack,
                upload_bytes=up + ack,
                download_bytes=down + dist,
                execution="grid" if grid is not None else "in-process",
                configuration=config_id,
                partition=partition,
                nodes=nodes,
                checkpoint_bytes=checkpoint.stat().st_size,
                checkpoint_sha256=checksum(checkpoint),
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
        publish(dest / "history.json", history)
    return history


@server.main()
def main(grid, context: Context):
    rounds(
        configuration(os.environ["FED_CONFIG"]),
        Path("checkpoints") / str(context.run_id),
        grid,
    )
