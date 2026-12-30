# Phase 3O private run

Import the [clean notebook](../../../notebooks/FedRAG_Phase3O_Hotpot_Verification_Kaggle.ipynb)
from disk. No publication, fork, uploads of artifacts or new commit required.
The notebook fetches parent f01dfd4304804ea5d6ff848e7aff742c9ab144ab
and applies its embedded SHA-256 checked runtime patch in a temporary
checkout. The expected tree is 6a8b69870064073f101cd4e2a0e15fbecf698ad1.
This is a local tree identifier. Never replace either pin with main.

Use a private Python notebook, Internet enabled, T4 ×2 (GPU 0 only),
persistence off, no datasets or secrets attached. Run interactively.
Allow roughly 20–60 minutes including acquisition, 10–25 GPU minutes,
7–10 GiB VRAM, 8–16 GiB host RAM and 25 GiB free disk. A source build
could add 10–30 minutes. These are estimates. No hosted 3O run yet.

1. Read the [development scope](../protocols/phase-3o-protocol.md) and privacy notice.
2. Run configuration unchanged. Confirm 10 questions and cap 116.
3. Check temporary storage, GPU and available memory. Stop on failure.
4. Set `ALLOW_SETUP = True`, run and inspect the checkout and plan.
5. Set `APPROVE_PLAN = True` only to accept the matched comparison,
   including experimental O1, and fetch verified public inputs.
6. Run backend, data and frozen retrieval checks. Wait for readiness.
7. Set `RUN_STUDY = True` and run once. One smoke and five regression
   calls precede the study. Download the verified ZIP immediately on
   completion or interruption. Record its printed SHA-256 and status.
8. Reverify and offer the current ZIP again with zero completions.

After interruption use cell 8 first if available. Preserve the partial
receipt before rerunning cell 7 in the intact session with identical
settings. Uncertain questions are skipped and uncertain preflight
blocks continuation. Never clear state to retry a failed route. A lost
temporary session cannot resume from a sanitized ZIP. Return only the
latest verified `FedRAG_Phase3O_results.zip`, status and matching digest.
Keep logs, temporary checkout, private state and outputs off GitHub.
