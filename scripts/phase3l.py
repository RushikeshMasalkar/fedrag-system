"""Private Kaggle runner. One shared server, sequential requests, no raw logging."""

import os

os.environ["USE_HUB_KERNELS"] = "0"

import argparse
import json
import subprocess
import tempfile
import time
import uuid
from contextlib import ExitStack
from importlib.metadata import version
from pathlib import Path

import check_fedrag_kaggle as pilot
import phase3k
from check_bge_small import prepare_files

from fedrag import kaggle as kg
from fedrag import phase3l_stage as stage
from fedrag import staged
from fedrag.hotpot_pilot import fingerprint
from fedrag.local import CHAIN, Service
from fedrag.phase3l import question
from fedrag.phase3l_report import export, restore, save, verify
from fedrag.retrieval import checksum
from fedrag.schema import Query, digest

OUTPUT = "FedRAG_Phase3L_results.zip"


def model(root, fetch):
    path, sha = pilot.obtain(
        pilot.REPO,
        pilot.REV,
        pilot.GGUF,
        pilot.SIZE,
        pilot.SHA,
        root / "weights",
        None,
        fetch,
    )
    return path, dict(repo=pilot.REPO, revision=pilot.REV, sha256=sha)


def regression(base, root):
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        folder = Path(tmp)
        result = staged.manifest(base, "parcel")
        receipt = staged.retrieve(base, "parcel", folder)
        staged.verify(base, "parcel", folder, receipt, base.queries())
        pilot.experiment(base, folder, receipt, result)
        if (
            result["valid_packets"] != 5
            or result["correct_queries"] != 1
            or result["successful_calls"] != 5
            or result["citations_valid_count"] != 5
            or result["aggregates"][0]["support_count"] != 5
            or result["aggregates"][0]["conflict"]
        ):
            raise kg.Blocked(
                "Original parcel regression failed. Preserve diagnostics and check the pinned runtime."
            )
        return {
            k: result[k]
            for k in (
                "valid_packets",
                "correct_queries",
                "successful_calls",
                "prompt_tokens",
                "completion_tokens",
                "fixture_sha256",
            )
        }


def checks(base, root, state, persist):
    for name in ("smoke", "regression"):
        if name in state:
            continue
        if state.get("pending_check"):
            raise kg.Blocked(
                "Interrupted preflight call. Preserve the partial ZIP and start a newly approved session."
            )
        state.update(pending_check=name, phase=name)
        persist()
        if name == "smoke":
            smoke: dict = {}
            pilot.smoke(base, smoke)
            state[name] = smoke["smoke"]
        else:
            state[name] = regression(base, root)
        state.pop("pending_check")
        persist()
        print(json.dumps({name: state[name]}), flush=True)


def open_sites(stack, root, p, handoff):
    groups = {}
    for key, receipt in handoff["models"].items():
        stage.validate_model(key, receipt["version"], p)
        c = stage.config(key, root)
        m = stage.data(c, p)
        if any(
            m[k] != handoff["data"][k] for k in ("partition", "corpus", "held", "audit")
        ):
            raise ValueError("changed data")
        groups[key] = [stage.reopen(stack, c, m, receipt, i) for i in range(5)]
    return groups


def execute_questions(state, groups, held, api, persist):
    p = state["plan"]
    c = groups["frozen"][0][0].c
    services = {False: Service(c, api)}
    if "L4" in p["arms"]:
        services[True] = Service(c.model_copy(update={"contract": "chain.v1"}), api)
    state["system_prompts"] = {
        s.c.contract: digest(s.system.encode()) for s in services.values()
    }
    if True in services:
        state["chain_suffix"] = digest(CHAIN.encode())
    state["phase"] = "questions"
    if state.get("pending_question") is not None:
        # A process loss may have occurred after sending a request. Never reissue it.
        state.setdefault("interrupted", []).append(state.pop("pending_question"))
        state["records"].append(dict(routes=[], scores=[]))
        persist()
    for j in range(len(state["records"]), len(held)):
        state["pending_question"] = j
        persist()
        q = Query(id=f"q{j}", query=held[j].query)
        record: dict = dict(routes=[], scores=[])
        for key, sites in groups.items():
            arms = {a: v for a, v in p["arms"].items() if v["encoder"] == key}
            result = question(
                j,
                q,
                held[j],
                [s for s, _ in sites],
                [r[j] for _, r in sites],
                services,
                dict(p, arms=arms),
            )
            for kind in record:
                record[kind].extend(result[kind])
        state["records"].append(record)
        state.pop("pending_question")
        persist()
        print(
            json.dumps(
                dict(
                    processed=j + 1,
                    questions=len(held),
                    calls=sum(r["calls"] for r in record["routes"]),
                    failed_routes=sum(r["status"] != "ok" for r in record["routes"]),
                )
            ),
            flush=True,
        )
    complete = sum(
        r["complete"] for record in state["records"] for r in record["scores"]
    )
    state["status"] = (
        "complete"
        if complete == p["questions"] * len(p["arms"]) * len(p["policies"])
        else "partial"
    )
    state["phase"] = "finished"


def run(root, out, p, revision, info):
    handoff = restore(root / "stage.json", fingerprint([p, revision]))
    binary, backend = kg.backend(root, info, False)
    gguf, generator = model(root, False)
    hashes = prepare_files(False)
    signature = fingerprint([p, revision, handoff, backend, generator, hashes])
    progress = root / "progress.json"
    dest = out / OUTPUT
    if progress.exists():
        state = restore(progress, signature)
    else:
        dispersion = handoff["data"]["dispersion"]
        state = dict(
            signature=signature,
            run_id=uuid.uuid4().hex,
            git=revision,
            lock=checksum(Path("uv.lock")),
            plan=p,
            placement={
                "distributed": int(dispersion.get("2", 0)),
                "co-located": int(dispersion.get("1", 0)),
            },
            retrieval=handoff,
            packages={
                k: version(k)
                for k in (
                    "torch",
                    "sentence-transformers",
                    "transformers",
                    "flwr",
                    "faiss-cpu",
                    "pyarrow",
                )
            },
            device={k: v for k, v in info["gpu"].items() if k != "uuid"},
            backend=backend,
            generator=generator,
            bge_files=hashes,
            use_hub_kernels=os.environ["USE_HUB_KERNELS"],
            phase="preflight",
            status="partial",
            records=[],
            attempts=[],
        )
    if state["phase"] == "finished":
        export(dest, state)
        return

    def persist():
        save(progress, state)
        export(dest, state)

    attempt: dict = {}
    state["attempts"].append(attempt)
    start = time.perf_counter()
    try:
        with ExitStack() as stack:
            groups = open_sites(stack, root, p, handoff)
            held = stage.labels(stage.config("frozen", root), p)
            base = pilot.profile(0)
            device = info["gpu"]["uuid"]
            state["phase"] = "server"
            persist()
            with (
                kg.monitor(device, attempt),
                kg.serving(binary, gguf, base.services[0], root, device, attempt),
            ):
                if attempt["layers_offloaded"] != 37:
                    raise kg.Blocked(
                        "Expected 37 GPU layers. Inspect CUDA compatibility."
                    )
                checks(base, root, state, persist)
                with base.services[0].connect() as api:
                    execute_questions(state, groups, held, api, persist)
    except (Exception, KeyboardInterrupt) as exc:
        attempt["error"] = type(exc).__name__
        state["status"] = "partial"
        raise
    finally:
        attempt["seconds"] = time.perf_counter() - start
        persist()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action", choices=["plan", "fetch", "backend", "data", "stage", "run", "verify"]
    )
    parser.add_argument("--profile", choices=["pilot", "larger-dev"], default="pilot")
    parser.add_argument("--l3", choices=["off", "recover", "retrain"], default="off")
    parser.add_argument("--l4", action="store_true")
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mount", type=Path)
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--approve")
    args = parser.parse_args()
    p = stage.plan(args.profile, args.l3, args.l4)
    action = args.action
    if action == "plan":
        return p
    if action == "verify":
        path = args.output / OUTPUT
        meta = verify(path)
        if meta["plan"] != p:
            raise ValueError("plan mismatch")
        return dict(
            sha256=checksum(path),
            status=meta["status"],
            signature=meta["signature"],
            phase=meta["phase"],
        )
    if args.approve != p["signature"]:
        raise kg.Blocked("Review and approve the exact plan before setup or execution.")
    if subprocess.check_output(["git", "status", "--porcelain"]):
        raise kg.Blocked("Dirty checkout. Start a fresh pinned session.")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    root = args.workspace / p["signature"]
    root.mkdir(parents=True, mode=0o700, exist_ok=True)
    if action == "fetch":
        result = phase3k.fetch(args.mount)
        result["qwen"] = model(root, True)[1]
        return result
    info = kg.resources(root)
    if action == "backend":
        return kg.backend(root, info, True)[1]
    if (
        os.environ.get("HF_HUB_OFFLINE") != "1"
        or os.environ.get("TRANSFORMERS_OFFLINE") != "1"
    ):
        raise kg.Blocked("Offline mode required after acquisition.")
    c = stage.config("frozen", root)
    if action == "data":
        probe = phase3k.check(c)
        m = stage.data(c, p)
        return dict(
            probe=probe,
            **{k: m[k] for k in ("partition", "held", "corpus", "audit", "dispersion")},
        )
    if action == "stage":
        phase3k.check(c)
        path = root / "stage.json"
        identity = fingerprint([p, revision])
        if path.exists():
            handoff = restore(path, identity)
        else:
            usage: dict = {}
            with kg.monitor(info["gpu"]["uuid"], usage):
                handoff = stage.stage(root, p, args.checkpoint)
            handoff.update(signature=identity, resources=usage)
            save(path, handoff)
        return {
            key: dict(
                version=v["version"],
                retrieval_s=sum(sum(i["retrieval_s"]) for i in v["sites"]),
            )
            for key, v in handoff["models"].items()
        }
    run(root, args.output, p, revision, info)
    return dict(saved=True)


if __name__ == "__main__":
    try:
        print(json.dumps(main()), flush=True)
    except kg.Blocked as exc:
        print(json.dumps(dict(blocked=str(exc))), flush=True)
        raise SystemExit(1) from None
    except Exception as exc:
        safe = {
            "expected original round-2.pt",
            "wrong training provenance",
            "invalid trained encoder",
            "wrong frozen encoder",
            "3K corpus or partition mismatch",
            "changed retrieval receipt",
            "stale retrieval state",
            "unmatched retrieval arms",
            "invalid reproduced training history",
            "Smoke contract failed",
            "Incomplete generation",
            "incompatible checkpoint",
            "HotpotQA source checksum mismatch",
            "wrong sample or incomplete evidence",
            "changed sources",
            "CUDA matrix check failed",
            "insufficient VRAM",
            "encoder token budget exceeded",
            "no training pairs",
            "plan mismatch",
            "invalid study archive",
            "invalid study hashes",
            "L3 requires the exact ten-question profile",
        }
        code = str(exc) if str(exc) in safe else type(exc).__name__
        print(json.dumps(dict(error=code)), flush=True)
        raise SystemExit(1) from None
