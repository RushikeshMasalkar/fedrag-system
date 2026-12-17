# Reproduction checklist

Run from the root using the checked-in lock and README commands. The CPU tests use one OpenMP thread. The runner seeds Python, NumPy and PyTorch. Allocation and participation have independent seeded generators. CUDA kernels and inference servers can be nondeterministic. Citation handles, index identifiers, run paths, timings and hardware metadata vary.

A run records settings, model register, endpoint identifiers, prompt hashes, uv.lock hash, software and host details, assignments and raw file hashes, metrics, event records and checkpoint histories. Preserve the entire private run directory with the exact source revision. Compare the held digest before comparing systems. Replay a report by passing its settings dictionary as JSON via --set. The run command always chooses a fresh output root. Avoid publishing private metadata or absolute paths.

```bash
bash run lock --check
bash scripts/verify.sh
bash run run --no-sync ruff check src tests scripts
bash run run --no-sync mypy src
bash run run --no-sync pytest -q
bash run run --no-sync python scripts/compare.py
```

The curated comparison stores only synthetic metrics and digests. A single trivial held question gives no meaningful estimate of model performance. Results from live endpoints, private data, GPUs or production clusters are not included.
