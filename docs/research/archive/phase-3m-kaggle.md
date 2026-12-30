# Phase 3M · Private Kaggle runbook

[Download the launcher](https://raw.githubusercontent.com/RushikeshMasalkar/fedrag-system/main/notebooks/FedRAG_Phase3M_Hotpot_Diagnostic_Kaggle.ipynb).
It checks out runtime `92f3beb195936b43264c4339365c417f3e24012b` and verifies the
[prospective plan](../protocols/phase-3m-protocol.md). Live results remain pending.

Import into a fresh **private** Python notebook. Select T4 (T4 ×2
is fine, only device 0 is used), Internet on for setup and acquisition,
persistence off, no datasets, secrets or API keys. No external LLM.
Run one cell at a time. The flags default to stopping at each gate.

| Cell | Action |
|---|---|
| 1 | Read scope, privacy and recovery. |
| 2 | Keep `PUBLIC = True`. Run to display the pin and budget. |
| 3 | Check GPU 0, driver, available host memory, free VRAM and disk. |
| 4 | Set `ALLOW_SETUP = True`. Run checkout, locked Python 3.11 setup and plan. Check ten questions, M0_H4 primary, 66 calls and signature below. |
| 5 | Set `APPROVE_PLAN = True`. Run to acquire checked public shards and model files. |
| 6 | Run CUDA preparation, data validation and separate rankings. Check partition, 3 co-located / 7 distributed, frozen version and public status. |
| 7 | Set `RUN_STUDY = True`. Run smoke, parcel regression and study. Download the verified ZIP immediately, including on partial completion. |
| 8 | Run to reverify, display the report and download the same ZIP again if needed. No model requests. |

Default signature `ec830ab283b040ea83ba2cd431e0b92dc2a1bdb967af5b9405ae41ab3b9bf44b`.
Partition `a7e7e90b4fd05a6040671adda8f148bdc59b9130b8868896c28e00a9c7158274`.
One smoke plus five checks precede up to 50 site and ten public calls.
H4 and policy replays add none. Up to 16,896 completion tokens.
If public isolation cannot be verified, expect a flagged partial report.
A separately approved M0-only plan uses `PUBLIC = False` and at most 56
calls. Never switch treatments mid-run.

## Budget and recovery

Allow roughly 15–45 minutes total on a T4, including 5–10 minutes for
GPU preparation, retrieval and generation after downloads. A source build
may add 10–30 minutes. This estimate uses the 274-second 3L attempt as
a reference. Reserve 8–16 GiB RAM, 7–10 GiB VRAM and 25 GiB free
temporary storage. Public data and weights total about 5.36 GB plus
the environment and backend. Network speed and GPU availability vary.

The private worker atomically replaces the verified progress ZIP before
and after each question. Return only **FedRAG_Phase3M_results.zip** and
the corresponding 64-character SHA-256 printed by cell 7 or 8. Compare
the downloaded file with that value using PowerShell
`Get-FileHash .\FedRAG_Phase3M_results.zip -Algorithm SHA256`.
Use the latest verified file and digest together. Keep partial receipts
separate. Never share private state or the entire Kaggle output directory.

If interrupted, use cell 8 first to preserve the current verified
receipt. If it exists under Kaggle Output, the ZIP is also available
there. Rerun cell 7 only in the same session with unchanged variables
and intact private state. An uncertain question is skipped. Uncertain
checks block continuation. A finished partial run stays closed. A lost
workspace requires a fresh reviewed plan. The ZIP cannot resume execution.
