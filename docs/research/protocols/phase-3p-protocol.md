# Phase 3P · row-selection.v1

Prospective development pilot on the same ten questions. [Historical
3O](../results/phase-3o-results.md) is separate. Both replays use a new shared
extractor. No held-out tuning, training, added controls or baseline freeze.

## Inference

Keep five logical BGE-small hybrid top-five stores and one Qwen3-8B
Q4_K_M server, 37 CUDA layers, temperature zero, 2,048 context, 256
completion and 32 margin. Six prechecks, ten private span plans, at
most 50 shared extractions and 50 verifier batches. Hard cap 116.

Fit a whole ranked prefix and regenerate allowed IDs if it shrinks.
Use exact left for A, right for comparison B. Bridge B permits every
shown row and requires an explicit intermediate join. No predicate
prefilter. Local row zero requires every other string empty. Skip
generation for an unsupported plan or if neither slot has any allowed
row. Keep these separate from explicit model empties. A malformed
selection or rejected slot invalidates the packet. Resolve only local
handles and require the original ownership, typed values, disjoint
exact spans, 40-word window, single and combined disclosure checks.

O0 replays literal approval. O1 retains the historical local support
judgment for changed predicates, batching both slots. Reject no or
uncertain judgments. Identical wording still bypasses semantic review
and can miss reversed or negated facts. Shared-model errors may
correlate. Require five valid packets and two distinct supporting sites.
Keep exact case-folded joins, conflict handling and two-per-link replay.

## Readout

First failures use slot A, B or batch. Shared failures propagate once
per replay. Dispatch distinguishes calls, blocked attempts, literal
matches, empty reasons and inherited failures. Failed plans preclude
five routes. Annotation strata refer to the fitted local evidence,
including rows inspected for deterministic skips. Labels enter only
after decisions. Zero denominators are unavailable. A finished run
without answers stays partial even when five valid empties produced
scorable abstentions. Report matched pairs, failure bounds, coverage,
EM and F1 with [existing definitions](../METRIC_DEFINITIONS.md).
The grounded correctness proxy requires EM, two distinct clients, hits
on both links and all annotated facts cited among complete decisions.
This proxy cannot establish entailment or official benchmark performance.

## Reproduction

Use the [private notebook](../../../notebooks/FedRAG_Phase3P_Hotpot_Selection_Kaggle.ipynb).
Existing parent f01dfd4304804ea5d6ff848e7aff742c9ab144ab, local runtime
tree 32d0217ad980a3928044de6c02427cad806f9df1,
patch SHA-256 82f01ceac44f685729fc8075ad10918e926bb9b28661b93e109c8f24bcfca417,
plan a399bf341086806670f06111badfa6ba6a30fff1732df5d570b3b0ba37eff2ed.

Private Python T4 ×2, GPU 0, Internet on, persistence off, no attachments
or secrets. Read cell 1, run 2–3 unchanged, set ALLOW_SETUP in 4 and
APPROVE_PLAN in 5 to True after review. Run 6. Set RUN_STUDY in 7 to
True once ready. Save the immediate verified download. Cell 8 verifies
and downloads again without inference. After interruption use 8 before
7 in the same intact session. Unknown questions are skipped and uncertain
prechecks block execution. Keep private state local. Return only
`FedRAG_Phase3P_results.zip`, status and printed SHA-256.
