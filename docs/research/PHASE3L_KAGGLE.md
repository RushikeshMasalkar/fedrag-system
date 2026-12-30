# Phase 3L · Private Kaggle runbook

[Download the notebook](https://raw.githubusercontent.com/RushikeshMasalkar/fedrag-system/main/notebooks/FedRAG_Phase3L_Hotpot_EndToEnd_Kaggle.ipynb)
and import into a new private Python notebook. Turn Internet on and persistence
off. Select T4. If T4 ×2 is offered, only GPU 0 is visible to the workers.
No API key or attached data is required for the default route.

Pinned runtime `0223ca0914e22b6edd718fbbb7fb31d8a4c19bed`. Default
plan `ccd70d420fc0cd4ef6afa544283bffe14f91493232a82d52bb1be79d23d2a529`.
Read the [protocol](protocols/phase-3l-protocol.md) before approving a run. The plan
signature covers arm choices and retrieval configurations. The private
checkpoint also binds the runtime, files, backend and retrieval receipts.

| Cell | Action |
|---|---|
| 1 | Read scope and privacy limitations. |
| 2 | Keep PROFILE="pilot", L3="off", L4=False, CHECKPOINT="" and INPUT="". Run to see the cap. |
| 3 | Check GPU 0, VRAM and temporary disk. |
| 4 | Set ALLOW_SETUP=True here. Run the pinned checkout, isolated Python 3.11 installation, dependency check and plan. |
| 5 | After reviewing the plan set APPROVE_PLAN=True here. Run verified public acquisition. |
| 6 | Run CUDA llama.cpp preparation, local model and source validation. Check the 3K fingerprints, ten questions and 3/7 placement. |
| 7 | Run retrieval and optional training. The worker exits and releases its GPU allocations. |
| 8 | Set RUN_STUDY=True here. Run the smoke, original regression and study on one sequential server. Download the verified report immediately. |
| 9 | Inspect technical completion, evidence supply, placement, local outcomes and policies. |
| 10 | Inspect paired differences and visual comparison. Download the same verified ZIP if needed. |
| 11 | Optional. Only after saving the ZIP, set DELETE_PRIVATE_STATE=True to remove this private temporary workspace. |

## Budget and optional profiles

The default is 50 original top-five routes, 50 H4 replays and up to
50 new top-ten calls. **106 Qwen requests maximum** including one smoke
and five parcel checks, up to 27,136 generated tokens. Expect up to 90
arm-question-policy decisions. No central completion. A T4 planning
allowance is 5–20 minutes for setup and 10–30 minutes for retrieval,
checks and generation, about 20–60 minutes overall with download overhead.
The optional source build can add 10–30 minutes. These are estimates
based on prior separate retrieval and synthetic studies. Reserve
8–16 GiB RAM, 7–10 GiB VRAM and 25 GiB free temporary disk. Transfer
about 5.36 GB of models and source shards plus the locked environment
and backend. Disk and network availability vary.

Use a new session and review a new plan for any changed treatment.

- L3="recover" takes CHECKPOINT pointing to a private Kaggle Input copy
  of the original 3K FedProx server round-2.pt. Do not upload it publicly.
  The sanitized ZIP is insufficient. If unavailable, choose L3="retrain"
  explicitly for two rounds and record the new model fingerprint.
  Reserve 29 GiB disk and allow extra time. Either L3 adds up to 50 calls.
- L4=True adds the separate chain.v1 evaluation, up to 50 calls.
  Both optional arms together raise the ten-question ceiling to 206.
- PROFILE="larger-dev" selects 25 dev questions, 256 maximum calls
  including checks, or 381 with L4. L3 is disabled for that assignment.

## Diagnostics and recovery

The CUDA environment sets USE_HUB_KERNELS=0 before Transformers loads.
Model and data acquisition is online. Subsequent model resolution is
offline. The backend cell may access GitHub for the pinned CUDA build.
For data download issues use [the same verified Input pair](PHASE3K_KAGGLE.md#kaggle-input-fallback-for-data)
and set INPUT to its mounted directory in cell 2. Qwen and BGE still
require Hub access. For CUDA or disk failure, use a fresh T4 session.
Never bypass integrity, offload, smoke or regression checks.

Save **FedRAG_Phase3L_results.zip** and its printed SHA-256 from cell 8
or 10. Kaggle Output also contains the file under the printed
`/kaggle/working/fedrag-3l-*/` folder. It is refreshed before and after
each question. The CLI checks membership and SHA-256 for manifest.json,
routes.csv, scores.csv, paired.csv and results.md against SHA256SUMS.
A partial ZIP is valid evidence of a partial attempt. Do not share raw
outputs, mounted files, session keys, private stores or training tensors.

Interruptions after successful checks can resume by rerunning cell 8 in
the same live session. A fully recorded attempt is re-exported. A question
with uncertain call status stays missing. A preflight interruption during
a check requires a new approval in a fresh session. For interruption
during retrieval rerun cell 7 with identical settings. The optional
training path uses completed round history. If private state is lost or
mismatched, retain the last report and start fresh. Report ZIPs are
evidence only. Never add repeated attempts together as independent trials.
