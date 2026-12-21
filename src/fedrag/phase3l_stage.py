"""Version-bound retrieval handoff. Private handles stay in per-site files."""

import json
import time
from contextlib import closing
from pathlib import Path

import torch
import yaml

from .benchmark import build, prepared
from .hotpot_pilot import fingerprint, prefix, prepare_contexts, sources
from .pilot import CheckedEncoder, Pilot
from .retrieval import Store, checksum
from .schema import Query
from .snapshots import opened, publish, refresh, restore_state
from .training import questions

CONFIG = Path("configs/pilot/phase3l.yaml")
RAW = Path("data/raw")


def plan(profile="pilot", l3="off", l4=False):
    cfg = yaml.safe_load(CONFIG.read_text())
    count = cfg.pop("profiles")[profile]
    if l3 not in ("off", "recover", "retrain") or profile != "pilot" and l3 != "off":
        raise ValueError("L3 requires the exact ten-question profile")
    if l3 == "off":
        del cfg["arms"]["L3"]
    if not l4:
        del cfg["arms"]["L4"]
    maximum = (len(cfg["arms"]) - 1) * 5 * count
    cfg.update(
        profile=profile,
        l3=l3,
        questions=count,
        max_study_calls=maximum,
        max_total_calls=maximum + 6,
        checks=6,
        configs={
            key: config(key, Path(".")).signature() for key in ("frozen", "fedprox")
        },
    )
    return dict(cfg, signature=fingerprint(cfg))


def config(key, root):
    c = Pilot.load(f"configs/pilot/phase3k-{key}.yaml")
    c.root = root / key
    return c


def data(c, p):
    if not (c.root / "manifest.json").exists():
        m = prepare_contexts(c, RAW / "hotpot", dev_count=p["questions"])
    else:
        m = prepared(c, RAW)
    audit = m["audit"]
    if audit["evaluation_count"] != p["questions"] or audit["missing_gold"]:
        raise ValueError("wrong sample or incomplete evidence")
    if p["profile"] == "pilot" and any(
        p["reference"][k] != obj[k]
        for obj, keys in (
            (m, ("partition", "held", "corpus")),
            (audit, ("assignment", "fit_partition")),
        )
        for k in keys
    ):
        raise ValueError("3K corpus or partition mismatch")
    return m


def labels(c, p):
    held = questions(c.root / "held.json")
    path = RAW / "hotpot"
    source = prefix(path / sources(path)["dev"][0], p["questions"])
    for q, row in zip(held, source, strict=True):
        if q.id != row["_id"] or q.query != row["question"].strip():
            raise ValueError("label identity mismatch")
        q.answers = [row["answer"]]
    return held


def validate_model(key, version, p):
    ref = p["reference"]
    if key == "frozen":
        if version != ref["frozen"]:
            raise ValueError("wrong frozen encoder")
    elif version == ref["frozen"] or (
        p["l3"] == "recover" and version != ref["trained"]
    ):
        raise ValueError("invalid trained encoder")


def index(c, m, p, checkpoint):
    if c.algorithm == "frozen" or p["l3"] == "retrain":
        result = build(c, m["partition"])
        history = result["rounds"]
        if c.algorithm != "frozen" and (
            len(history) != 2
            or history[0]["before"] != p["reference"]["frozen"]
            or history[0]["after"] != history[1]["before"]
            or any(
                r["steps"] != 12
                or r["before"] == r["after"]
                or r["partition"] != m["audit"]["fit_partition"]
                for r in history
            )
        ):
            raise ValueError("invalid reproduced training history")
        return result
    if checkpoint is None or checksum(checkpoint) != p["reference"]["checkpoint"]:
        raise ValueError("expected original round-2.pt")
    ck = torch.load(checkpoint, map_location="cpu", weights_only=True)
    meta = ck["metadata"]
    if (
        meta["configuration"] != c.signature()
        or meta["round"] != 2
        or meta["partition"] != m["audit"]["fit_partition"]
    ):
        raise ValueError("wrong training provenance")
    e = CheckedEncoder(c)
    restore_state(e, ck["state"], ck["version"])
    validate_model("fedprox", e.version(), p)
    return dict(
        rounds=[],
        recovered=checksum(checkpoint),
        sites=[refresh(c, i, e, 2, meta["parent"], m["partition"]) for i in range(5)],
    )


def stage(root, p, checkpoint=None):
    output: dict = {}
    shared = None
    for key in ["frozen", "fedprox"] if "L3" in p["arms"] else ["frozen"]:
        c = config(key, root)
        m = data(c, p)
        current = {
            k: m[k] for k in ("audit", "partition", "held", "corpus", "dispersion")
        }
        current["dispersion"] = {str(k): v for k, v in current["dispersion"].items()}
        if shared is not None and current != shared:
            raise ValueError("unmatched retrieval arms")
        shared = current
        queries = [
            Query(id=f"q{j}", query=x.query)
            for j, x in enumerate(questions(c.root / "held.json"))
        ]
        training = index(c, m, p, checkpoint)
        expected, receipts = rankings(c, m, p, key, queries, training)
        output[key] = dict(version=expected, training=training, sites=receipts)
    return dict(data=shared, models=output, plan=p["signature"])


def rankings(c, m, p, key, queries, training):
    receipts = []
    expected = (
        training["rounds"][-1]["after"]
        if training["rounds"]
        else p["reference"]["trained" if key == "fedprox" else "frozen"]
    )
    validate_model(key, expected, p)
    for i in range(c.clients):
        s = opened(c, i, m["partition"], expected)
        with closing(s.db):
            handles = []
            seconds = []
            for q in queries:
                start = time.perf_counter()
                rows = s.search(q.query)[:10]
                seconds.append(time.perf_counter() - start)
                if len(rows) != 10:
                    raise ValueError("short top ten")
                handles.append([r["handle"] for r in rows])
            path = c.root / str(i)
            publish(path / "ranking.json", handles)
            receipts.append(
                dict(
                    index=s.active,
                    seal=checksum(path / "ranking.json"),
                    active=checksum(path / "active.json"),
                    retrieval_s=seconds,
                )
            )
        del s
    return expected, receipts


def reopen(stack, c, m, receipt, i):
    path = c.root / str(i)
    entry = receipt["sites"][i]
    active = path / "active.json"
    ranking = path / "ranking.json"
    if checksum(active) != entry["active"] or checksum(ranking) != entry["seal"]:
        raise ValueError("changed retrieval receipt")
    info = json.loads(active.read_text())
    folder = path / "generations" / info["folder"]
    if (
        info["metadata"]["client"] != i
        or info["metadata"]["partition"] != m["partition"]
        or info["metadata"]["configuration"] != c.signature()
        or info["version"] != receipt["version"]
        or entry["index"] != info["index"]
        or any(
            checksum(folder / f) != info["files"][f]
            for f in ("local.db", "index.faiss", "index.json", "encoder.pt")
        )
    ):
        raise ValueError("stale retrieval state")
    service_config = c.model_copy(
        update=dict(
            disclose=True,
            generator="endpoint",
            min_support=2,
            contract="direct",
            hotpot_source=None,
        )
    )
    store = Store(folder, service_config)
    stack.callback(store.db.close)
    groups = []
    for handles in json.loads(ranking.read_text()):
        rows = [store.resolve(h) for h in handles]
        if len(set(handles)) != 10 or any(
            r is None or r["idx"] != info["index"] or r["model"] != receipt["version"]
            for r in rows
        ):
            raise ValueError("stale ranked citation")
        groups.append(rows)
    return store, groups
