# Phase 3M · Where does multi-hop evidence reach a generator?

Prospective exploratory development, 21 December 2026. Live results pending.
[Phase 3L](../results/phase-3l-results.md) motivates a fresh measurement. Keep its
observations out of this study. No private packet recovery, training,
chain arm, larger split, security intervention or model selection.

## Matched design

The [profile](../../../configs/pilot/phase3m.yaml) binds the default 3L plan
and [frozen configuration](../../../configs/pilot/phase3k-frozen.yaml).
Use the two SHA-256 checked distractor Parquet shards at HotpotQA revision
1908d6afbbead072334abe2965f91bd2709910ab (Yang et al., 2018,
[HotpotQA](https://hotpotqa.github.io/), CC BY-SA 4.0). Take the first ten
train and ten validation contexts, 200 documents and ten validation
questions in source order. Verify corpus, held set, assignment, partition,
source files, order and encoder. Five IID logical clients, seed 42.
Frozen BGE-small-en-v1.5, normalized CLS, FAISS and BM25 with RRF
(20 candidates). Keep the largest whole ranked prefix fitting 2048
tokens with 256 reserved for completion and 32 for margin. Use 3L's
Qwen3-8B Q4_K_M, direct-answer.v3, temperature zero and thinking off,
one authenticated sequential llama.cpp slot on GPU 0, 37 layers offloaded.
Keep the original smoke and five parcel checks and EgressGuard.

| Arm | Input and decision | New calls |
|---|---|---:|
| M0 | Five separate top-5 prompts, strict aggregation | ≤50 |
| M0_H4 primary | Same approved responses after H4, strict aggregation | 0 |
| M1 | One independent public top-10 prompt, local response | ≤10 |
| M1_H4 | Same approved public response after H4, local response | 0 |

M0 requires exactly one addressed envelope from each site, two distinct
agreeing voters and no conflict. Replay majority and supermajority
separately as descriptive checks only, using 3L thresholds. Invalid or
missing routes prevent scoring. A valid empty response counts as an
abstention. M1 uses a separate store rebuilt solely from pinned public
contexts, fresh handles, its own index and its own guard over that store.
No client rankings, handles, packets or documents enter M1. It has no
vote. Disable and flag it if isolation or integrity fails. M0 can also
be approved alone. M1 changes the candidate pool, ranking, available
context, guard scope and decision rule together. It is an exploratory
public reference with no oracle information or production role.

## Analysis fixed before execution

Use only question strings and fixed inputs for retrieval and generation.
Keep labels in trusted preparation and post-decision scoring. Score every
valid local route and the common complete subset separately. Record
union and single-prompt fact coverage even on incomplete questions,
distinct local EM and proxy-supported EM counts, normalized agreement,
conflicts, below-quorum and empty votes. Use [metric definitions](../METRIC_DEFINITIONS.md).
Stratify by original M0 placement after decisions (seven distributed,
three co-located). Report technical completion, coverage, selective EM,
EM and mean token F1. Compare after minus before within each setting
and public minus five-site at each filter setting on complete pairs.
Report missing pairs and both sides of each comparison. No significance
or causal conclusions from this selected, previously inspected sample.

Charge only original calls, at most 60 plus six checks. No correctness
retries. Seal private state before and after each question, skip an
uncertain question on resume, block interrupted checks and treat unknown
costs as lower bounds. Preserve partial receipts. Export only sanitized
measurements and provenance. No prompt, text, citation handle, token IDs,
raw response, weights, private paths or credentials in study reports.
