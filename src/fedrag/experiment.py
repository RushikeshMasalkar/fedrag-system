import json
import os
import platform
import random
import sys
import time
import uuid
from pathlib import Path

import numpy as np
import psutil
import torch

from .aggregation import aggregate, route
from .data import prepare
from .evaluation import average, judgments, qa, resource_metrics, retrieval
from .flower import load, rounds, save
from .generation import Silo, generator, reranker
from .retrieval import Encoder, Store
from .schema import Query, Settings, digest, models
from .training import fit, questions


def worker(c: Settings, i: int, build=False):
    s = Store(c.root / str(i), c)
    e = Encoder(c)
    if (s.path / "encoder.pt").exists():
        load(e, s.path / "encoder.pt")
    if build:
        s.build(e)
    else:
        s.load(e)
    return s


def evaluate(c: Settings, dest: Path, manifest: dict) -> dict:
    feb = c.dataset == "feb"
    names = manifest["resources"]
    if feb:
        rs, rm = [
            judgments(Path("data/raw/feb/qrels") / f"BEIR-QRELS-{task}.txt")
            for task in ("RS", "RM")
        ]
    else:
        generate = generator(c)
    synth = generator(c, True) if c.synthesis and not feb else None
    rank = reranker(c) if c.rerank else None
    records = []
    local: dict = {i: [] for i in range(c.clients)}
    runs: dict[str, list[str]] = {"RS": [], "RM": []}
    held = questions(c.root / "held.json")
    for question in held:
        q = Query(id=question.id, query=question.query)
        gold = dict.fromkeys(question.gold, 1)
        packets = []
        stores = {}
        combined: list[tuple[int, int, str]] = []
        resources = []
        for i in range(c.clients):
            s = worker(c, i)
            rows = s.search(q.query, rank)
            ids = list(dict.fromkeys(r["doc"] for r in rows))
            if feb:
                ids = [
                    str(
                        json.loads(
                            s.db.execute(
                                "SELECT raw FROM docs WHERE id=?", (d,)
                            ).fetchone()[0]
                        )["metadata"]["original"]
                    )
                    for d in ids
                ]
                if rows:
                    scores = s.bm.get_scores(q.query.lower().split())
                    resources.append((-float(max(scores)), names[i]))
            else:
                local[i].append(retrieval(ids, gold))
                packets.extend(route(q, {i: Silo(i, s, generate, rank).ask}, [i]))
            combined.extend((j, i, d) for j, d in enumerate(ids))
            stores[i] = s
            del s.encoder, s.index, s.rows, s.lex
            if hasattr(s, "bm"):
                del s.bm
        union = list(dict.fromkeys(d for _, _, d in sorted(combined)))
        if feb:
            metrics = {}
            for task, items, labels in [
                ("RS", [n for _, n in sorted(resources)], rs),
                ("RM", union, rm),
            ]:
                metrics.update(
                    {
                        task + "_" + k: v
                        for k, v in retrieval(items, labels[q.id]).items()
                    }
                )
                if task == "RS":
                    metrics.update(
                        {
                            "RS_" + k: v
                            for k, v in resource_metrics(items, labels[q.id]).items()
                        }
                    )
                runs[task].extend(
                    f"{q.id} Q0 {item} {j} {1 / j} fedrag"
                    for j, item in enumerate(items, 1)
                )
            records.append(metrics)
        else:
            groups = (
                [[p] for p in packets] if c.baseline == "independent" else [packets]
            )
            for batch in groups:
                out = aggregate(q, batch, c.min_support, synth)
                if c.dataset == "demo" and len(held) == 1:
                    (dest / "answer.json").write_text(json.dumps(out, indent=2))
                scores = (
                    local[batch[0].client_id][-1]
                    if c.baseline == "independent"
                    else retrieval(union, gold)
                )
                records.append(
                    {
                        **scores,
                        **qa(question, out, stores),
                        "answer_bytes": sum(
                            len(p.model_dump_json().encode()) for p in batch
                        ),
                    }
                )
        for s in stores.values():
            s.db.close()
    for key, lines in runs.items():
        if lines:
            (dest / f"{key}.run").write_text("\n".join(lines) + "\n")
    return dict(
        global_metrics=average(records),
        local={i: average(v) for i, v in local.items()},
        questions=len(held),
    )


def execute(c: Settings, action="run", dest: Path | None = None):
    t = time.perf_counter()
    random.seed(c.seed)
    np.random.seed(c.seed)
    torch.manual_seed(c.seed)
    if c.baseline == "central":
        c = c.model_copy(update={"clients": 1})
    if dest is None:
        dest = Path("results") / uuid.uuid4().hex
    dest.mkdir(parents=True, exist_ok=True)
    if action == "run":
        c = c.model_copy(update={"root": dest / "clients"})
    if action in ("prepare", "run"):
        manifest = prepare(c)
    else:
        manifest = json.loads((c.root / "manifest.json").read_text())
    for k in (
        "dataset",
        "clients",
        "seed",
        "partition",
        "strategy",
        "chunk",
        "overlap",
        "limit",
        "fullwiki",
    ):
        if getattr(c, k) != manifest["config"].get(k, False):
            raise ValueError("partition mismatch")
    if digest((c.root / "held.json").read_bytes()) != manifest["held"]:
        raise ValueError("held set changed")
    report = dict(
        action=action,
        path=str(dest),
        manifest=manifest,
        settings=c.model_dump(mode="json"),
        models=models,
        endpoint={
            k: os.getenv(k)
            for k in (
                "LM_STUDIO_MODEL",
                "LM_MODEL",
                "LM_REVISION",
                "SYNTH_MODEL",
                "SYNTH_REVISION",
            )
        },
        host=platform.platform(),
        ram=psutil.virtual_memory().total,
        cpu=os.cpu_count(),
        gpu=torch.cuda.get_device_name() if torch.cuda.is_available() else None,
        python=sys.version,
        prompts={p.name: digest(p.read_bytes()) for p in Path("prompts").glob("*.v*")},
        lock=digest(Path("uv.lock").read_bytes()),
    )
    (dest / "events.jsonl").write_text(
        json.dumps({"event": "started", "action": action}) + "\n"
    )
    if action in ("train", "run") and c.algorithm in ("fedavg", "fedprox"):
        report["rounds"] = rounds(c, dest / "checkpoints")
    elif action in ("build", "run", "train"):
        for i in range(c.clients):
            s = Store(c.root / str(i), c)
            e = Encoder(c)
            if c.algorithm == "local" and action != "build":
                for _ in range(c.rounds):
                    fit(e, s)
                save(e, s.path / "encoder.pt")
            elif action == "build" and (s.path / "encoder.pt").exists():
                load(e, s.path / "encoder.pt")
            elif action == "train":
                raise ValueError("frozen profile")
            s.build(e)
            s.db.close()
            del s, e
    if action in ("run", "evaluate"):
        report.update(evaluate(c, dest, manifest))
    report["elapsed"] = time.perf_counter() - t
    (dest / "report.json").write_text(json.dumps(report, indent=2))
    with (dest / "events.jsonl").open("a") as stream:
        stream.write(
            json.dumps({"event": "finished", "seconds": report["elapsed"]}) + "\n"
        )
    return report
