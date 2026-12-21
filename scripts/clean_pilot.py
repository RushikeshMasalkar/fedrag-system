"""Run from the project root using bash run run --no-sync python."""

import argparse
import json
import platform
from pathlib import Path

import torch

from fedrag.benchmark import plan, prepared
from fedrag.pilot import Pilot
from fedrag.pilot_report import compare, read, run
from fedrag.retrieval import checksum


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["plan", "prepare", "run", "verify", "compare"])
    p.add_argument("-c", "--config", default="configs/pilot/smoke.yaml")
    p.add_argument("--approve", help="Exact SHA-256 of the reviewed plan configuration")
    p.add_argument("--output", type=Path, default=Path("results/pilot"))
    p.add_argument("--archive", type=Path)
    p.add_argument("--right", type=Path)
    p.add_argument(
        "--metric", choices=["em", "f1", "answered", "conflict"], default="em"
    )
    args = p.parse_args()
    if args.action in ("verify", "compare"):
        report = read(args.archive)
        print(
            json.dumps(
                compare(report, read(args.right), args.metric)
                if args.action == "compare"
                else dict(
                    status=report["status"],
                    stage=report.get("stage"),
                    error=report.get("error_type"),
                    config=report["plan"]["config"],
                    git=report["git"],
                    dirty=report["dirty"],
                    partition=report.get("partition"),
                    rounds=[
                        {
                            k: r[k]
                            for k in (
                                "round",
                                "steps",
                                "trainers",
                                "before",
                                "after",
                                "indexes",
                                "changed",
                            )
                            if k in r
                        }
                        for r in report.get("training", {}).get("rounds", [])
                    ],
                    reused_rounds=report.get("reused_rounds"),
                    timings=report.get("timings"),
                    sha256=checksum(args.archive),
                    summary=report.get("summary"),
                )
            )
        )
        return
    c = Pilot.load(args.config)
    if args.action == "plan":
        print(json.dumps(plan(c), indent=2))
        return
    heavy = (
        c.dataset != "demo"
        or c.encoder != "tiny"
        or c.generator != "mock"
        or c.families
        or c.rerank
        or c.device == "cuda"
    )
    if heavy and args.approve != c.signature():
        p.error("review plan and explicitly approve its configuration fingerprint")
    if args.action == "prepare":
        data = prepared(c, Path("data/raw"))
        if c.hotpot_source:
            print(
                json.dumps(
                    {
                        k: data[k]
                        for k in ("partition", "held", "audit", "corpus", "duplicates")
                    }
                )
            )
        else:
            print(data["partition"])
        return
    if heavy and "microsoft" in platform.release().lower():
        import check_fedrag
        import psutil

        if c.generator == "endpoint":
            p.error(
                "WSL generation requires the existing guarded staged service lifecycle"
            )
        if psutil.virtual_memory().available < 2 * 1024**3:
            p.error("WSL memory below retrieval floor")
        check_fedrag.memory_gate({"windows_samples_kib": []}, 4)
    if c.device == "cuda" and not torch.cuda.is_available():
        p.error("requested CUDA unavailable")
    path = run(c, args.output)
    report = read(path)
    print(
        json.dumps(
            dict(
                archive=str(path),
                sha256=checksum(path),
                status=report["status"],
                calls=report["calls"],
                central_calls=report["central_calls"],
                summary=report.get("summary"),
            )
        )
    )
    if report["status"] != "complete":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
