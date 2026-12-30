# Phase 3N · Private Kaggle runbook

[Download the notebook](https://raw.githubusercontent.com/RushikeshMasalkar/fedrag-system/main/notebooks/FedRAG_Phase3N_Hotpot_Composition_Kaggle.ipynb).
It checks out runtime `c7fa3e82f4397ec06f19ceed4093f216c7355c80` and verifies the
[prospective protocol](../protocols/phase-3n-protocol.md). Hosting and live inference
are untested. This remains a development candidate.

Import into a new private Python notebook. Select T4 (T4 ×2 works with
only GPU 0 visible to workers), Internet on for setup and acquisition,
persistence off. No attached datasets, secrets, tokens or external model
service. Run one cell at a time.

| Cell | Action |
|---|---|
| 1 | Read the privacy, budget and recovery notes. |
| 2 | Keep the pin and fixed configuration. Run to display the 116-call limit. |
| 3 | Run GPU, driver, memory and temporary disk diagnostics. |
| 4 | Set `ALLOW_SETUP = True`. Run isolated checkout and locked Python 3.11 setup. Check the plan signature, N1 against N0_H4, ten questions, five sites and no public index. |
| 5 | Set `APPROVE_PLAN = True` after review. Run verified acquisition of HotpotQA, BGE-small and the Qwen GGUF. |
| 6 | Run CUDA setup, source verification and frozen retrieval. Check the partition, three co-located and seven distributed cases and the frozen model fingerprint. |
| 7 | Set `RUN_STUDY = True`. Run the smoke, original regression and study. Save the verified ZIP immediately, even on partial completion. |
| 8 | Run to reverify, read the summary and download the current ZIP again without model calls. |

Plan `f24faef1dc8de5af480ac34f92732f86d9e3e77dfe4b08e8bd3f5c1a82af8c4e`.
Partition `a7e7e90b4fd05a6040671adda8f148bdc59b9130b8868896c28e00a9c7158274`.
One smoke and five parcel checks precede up to 50 direct calls, ten
question-only plans and 50 atomic extractions. All replays cost zero
calls. No training. Maximum 29,696 completion tokens including checks.

## Resources and recovery

Estimate 20–55 minutes overall, including about 8–20 minutes for GPU work
after downloads. This is a planning allowance extrapolated from the
328-second 3M attempt and the larger call and output budgets. A CUDA
source build can add 10–30 minutes. Reserve 8–16 GiB RAM, 7–10 GiB
VRAM and 25 GiB free temporary disk. Allow about 5.36 GB of public data
and weights plus the locked environment and backend.

The worker verifies and replaces the progress archive before and after
each question. Use the link in cell 7 or 8, or the corresponding ZIP in
Kaggle Output. Return only **FedRAG_Phase3N_results.zip** and its printed
64-character SHA-256. Verify the downloaded copy in PowerShell with
`Get-FileHash .\FedRAG_Phase3N_results.zip -Algorithm SHA256`.
Keep file and digest from the same export. Never share the private
workspace or all notebook outputs.

If interrupted, run cell 8 first to preserve the latest verified receipt.
Resume with cell 7 only in the same session with unchanged settings
and intact state. Uncertain questions stay missing. Interrupted checks
block execution. A finished partial attempt stays closed. Losing private
state requires a fresh session and approval. The metrics ZIP cannot resume
inference. Keep prior receipts separate and never rerun for accuracy.
