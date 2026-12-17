"""Small synthetic smoke comparison across matched seeds and partitions."""

import json
from pathlib import Path

from fedrag.experiment import execute
from fedrag.schema import Settings


def main():
    rows = []
    for seed in (42, 43, 44):
        for partition in ("iid", "moderate", "strong"):
            for algorithm in ("fedavg", "fedprox"):
                r = execute(
                    Settings(
                        clients=5,
                        disclose=True,
                        seed=seed,
                        partition=partition,
                        algorithm=algorithm,
                        rounds=2,
                    )
                )
                rows.append(
                    dict(
                        seed=seed,
                        partition=partition,
                        algorithm=algorithm,
                        held=r["manifest"]["held"],
                        metrics=r["global_metrics"],
                        sizes=[s["documents"] for s in r["manifest"]["clients"]],
                        rounds=[
                            {
                                k: v
                                for k, v in row.items()
                                if k not in ("train", "validation")
                            }
                            for row in r["rounds"]
                        ],
                    )
                )
    Path("results/comparison.json").write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
