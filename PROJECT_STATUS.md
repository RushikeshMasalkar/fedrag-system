# FedRAG implementation status

Audit base on main `a23c370ec71e14d5533290577f3648a321d84148`. The clean
system is **partially implemented**. [Capability audit](docs/research/IMPLEMENTATION_AUDIT.md)
and [historical evidence](docs/research/EXPERIMENT_REGISTRY.md) have different scopes.

## Frozen track

I6 is provisional. The [development study](docs/research/FULL_DEVELOPMENT_RESULTS.md)
finished 119/128 observations with 234 calls. I6 completed 16/16, scored
10/15 factual EM and let one unsupported S15 answer through. These synthetic
results say nothing about benchmark accuracy. All five prior ZIPs from
3F through full development returned Already registered on dry run.
No live 3J archive was located in the artifact or downloads directories.

[Phase 3J](docs/research/PHASE3J_HELDOUT_PROTOCOL.md) stays manual on Kaggle at
`3991aa4c2e7e3ba68160cdb600f847d22260468e`. The CLI reproduced I6
`37b2e81361fae392a45977ee53f9d409ce3906b8c1dfbf3ebf77fcc9022e8909`
and held-out `9994ca823f673f3de425e28345fdf47e36dcd1e75182b1aef594c89b6e2345f2`.
Seed 20261220 gives 80 fresh instances on shared templates, five update pairs,
2,250 documents, 800 routes minus 20 skips, at most 780 study + 6 check calls,
320 observations and 960 policy decisions. J2 and J3 replay J1. Pre-change
offline suite passed 193 tests with three dependency warnings, including
mock recovery, partial export and call accounting. No additional inference.

## Host snapshot · 2026-12-19 UTC

Windows 11 Home, Ultra 5 125H and integrated Arc. Mirrored WSL2 Ubuntu
26.04.1, affinity 0–17, wrapper uses one OpenMP thread, Python 3.11.18
under ~/.venvs/fedrag311 via .venv, uv 0.13.9 lock check passed.
Torch 2.15.0+cu132 reports CUDA unavailable. WSL available 7.1 GiB,
12 GiB swap unused, E drive 171 GiB free. Windows available **1.27 GiB**
of 15.61 GiB. Sampled Windows paging and WSL swap rates zero. Shared GPU
memory adds no headroom. Below both 4 GiB retrieval and 8.5 GiB generation
floors. Optional Chrome and Brave windows accounted for about 1.5 GiB
working set in the largest processes. Budget zero guaranteed recovery,
save work before manually closing unused windows and remeasure.

LM Studio 0.4.31+1 installed, configured alias qwen3-8b, loopback
1234 /v1/models timed out, loaded identity unverified. Local 5,027,783,968
byte GGUF and cached BGE-small safetensors matched both SHA-256 values in
[the freeze](configs/baselines/i6_clean_v1.yaml). No benchmark raw directory.

## Current checkpoint · clean-pilot.v1

[Protocol, commands, resource estimates and limitations](docs/research/CLEAN_PILOT.md).
Offline tested for a bounded clean pilot. New local support, training,
publication, benchmark and privacy checks are separate from J. LM Studio
preferences show numeric loopback, CORS off, sensitive/token logging off
and file logging off. Live listener ownership remains unverified.

1. Run the CPU smoke with `bash run run --no-sync python scripts/clean_pilot.py run`.
2. Review a small authorized HotpotQA development subset on a dedicated
   host. Start with the small retriever before scaling to base. Real model
   and dataset results are blocked by data, compute and approval.
3. Validate real Flower transport, multi-site recovery, empirical memory
   and calibration, matched seeds, official scoring and larger partitions.
4. Keep [synthetic sensitivity](docs/research/extensions/SYNTHETIC_RESTORE.md)
   disabled outside its test. The mathematical research design is pending.

## Reproducibility record

Implementation eec19dc6d53e2cad34a2ed0b09f5946010f7d628 was pushed
and verified from a fresh remote checkout. [P01](docs/research/FINDINGS.md)
completed two in-process FedProx rounds, 16 optimizer steps and ten site
refreshes. The single mock QA case completed with an abstention. The
[notebook](notebooks/FedRAG_Clean_Pilot_v1_Kaggle.ipynb) pins this runtime.
See [handoff and remaining gates](docs/research/NEXT_SESSION.md).

Final launcher checkpoint on main passed 239 tests including 46 new
cases, zero failed, zero skipped and three dependency warnings (two
Typer/Click, one Starlette/AnyIO). Whole-tree Ruff passed. No notebook
output, model, DB, private prompt or raw archive is tracked by this change.
Mypy reported no issues in 66 files under the repository defaults.
Untyped function bodies are outside the default check.
