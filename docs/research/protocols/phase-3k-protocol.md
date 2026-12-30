# Phase 3K · Frozen versus FedProx evidence retrieval

Registered 2026-12-21 before Kaggle execution. **Real runs pending.**
Can a small supervised federated update change evidence recall on the same
held questions? Improvement and regression are both plausible. The
[3J held-out study](../results/phase-3j-results.md) concerns synthetic generation and
verification. I6, H4, prompts and thresholds stay frozen. The control here
is the untouched BGE-small retriever.

## Sources and sample

Use [HotpotQA](https://hotpotqa.github.io/) by Yang et al., EMNLP 2018,
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Take records 0–9 in source order per split before exclusions. No replacements.
Use the [pinned distractor conversion](https://huggingface.co/datasets/hotpotqa/hotpot_qa/tree/1908d6afbbead072334abe2965f91bd2709910ab/distractor).
The [preceding loader](https://huggingface.co/datasets/hotpotqa/hotpot_qa/blob/087b2e421aa4e6999e5ec0cb486a1d5c35fc1d71/hotpot_qa.py)
enumerates train v1.1 and dev distractor v1 in JSON order. Only train
shard 0 and validation are needed. No blind test. [Source pins](../../../src/fedrag/hotpot_pilot.py)
include exact bytes and SHA-256 for both formats. Original JSON pins come
from [Datasets 1.18.4](https://github.com/huggingface/datasets/blob/1.18.4/datasets/hotpot_qa/dataset_infos.json).
The original host failed DNS here. Both pinned HTTPS shards returned 200
after redirects with expected sizes and linked hashes. Kaggle must verify
the downloaded bytes before parsing.

A bounded preview of the public Datasets Server rows for distractor train
and validation (offset 0, length 10 each) yielded these preparation checks.
No weights, inference, optimizer or retrieval ran on that preview.

| Check | Train | Dev |
|---|---|---|
| Ordered ID list SHA-256 | b620242f47dba1d9cf658c6fd27a634f8ac6d78b2aa3ab7def67b3b73fbca9e5 | 6aa56f52dd61cc1fd0238e34533b2b38e30b5d051aae64ec49c6d1aa804dae94 |
| Distinct titles | 100 | 100 |
| Aligned supporting facts | 30/30 | 25/25 |
| Missing evidence, duplicate titles | 0, 0 | 0, 0 |

No shared titles. The preview implies 10 train, **zero monitor**, 10 dev,
20 dev gold documents, 200 pooled documents and assignment SHA-256
`e9751bb5092caa54964f18e7218867bcb73c9548a47f90b4584fe2442e8dfe7e`.
Confirm again on the hash-verified files. Report actual counts from audit.
The preset hash bucket for monitoring can be empty. In that case the -1
local validation sentinel and null round mean indicate no monitor estimate.
Do not tune on dev.

## Matched design

- [Frozen](../../../configs/pilot/phase3k-frozen.yaml) runs before
  [FedProx](../../../configs/pilot/phase3k-fedprox.yaml). Five logical silos
  in one trusted process per arm, no network federation, no formal update
  privacy. Seeds 42. Separate roots and generations. Each arm independently
  shuffles sorted pooled title IDs and assigns them round-robin. Compare
  corpus, order, assignment, supervised partitions and held-label digests
  independent of names and models. Refuse mixed devices or revisions.
- Exclude training ID or normalized query collisions with dev and earlier
  training items. Drop answer text. Reserve bucket zero of ten by normalized
  query hash for monitoring. Train stores contain only train-source contexts
  at the same owners, with local facts and no dev questions. Evaluation
  stores contain the union of both splits and no training or monitor pairs.
  Collapse whitespace within sentences and use paragraph chunks of 180
  words, overlap 30. Duplicate identical titles coalesce. Conflicting
  documents or invalid sentence indexes block the run. Missing documents
  stay in recall denominators. Split or otherwise unaligned sentences do
  not qualify as exact positives.
- BAAI/bge-small-en-v1.5 at 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a,
  MIT. Verify all ten files with the [existing pins](../../../scripts/check_bge_small.py).
  Locked sentence-transformers 6.3.0 exposes pooling_mode on Pooling.
  Check normalized 384-dimensional CLS against direct BERT output on a
  probe with and without the BGE query prefix. No remote model code.
- Two FedProx rounds, full participation requested, μ 0.01. Last BERT
  block only, one epoch per round, fresh AdamW at 0.00002, batch one,
  temperature 0.05, clip 1, no weight decay. See [objective](clean-pilot-protocol.md).
  First four eligible local queries maximum, two distinct lexical negatives
  from other local documents. Unjudged negatives can be relevant. Preview
  opportunities by site are 1, 1, 2, 6, 4 before eligibility and caps.
  Expect up to 12 steps per round for this assignment, configured maximum
  20. A one-step client starts at zero proximal penalty. Weight by selected
  local queries. Report actual steps, trainers, losses, parameters changed
  and fingerprints. Fail on ineffective global updates or frozen changes.
- Refresh five train indexes per round and five pooled indexes per arm.
  Reject mismatched checkpoint, partition, model or index versions.
  Hybrid FAISS inner product and BM25, reciprocal rank fusion, 20 candidates,
  up to 10 scored chunks per site. No reranker, generator or LLM calls.

## Outcomes and interpretation

Technical completion requires all five successful site routes per question
(50 routes per arm). Primary retrieval measure is micro document Recall@10.
Secondary measures are document Recall@1 and @5, exact supporting-fact
recall@10 and fraction with all gold documents at five. Depth is per site.
Take the union of each site's first k chunks and credit each distinct
gold document once per question. Match facts by document and normalized
whole annotated sentence. Report hits over distinct question–document or
question–fact totals. Missing routes invalidate the question. Retain failures
and missing pairs separately. Report per-arm complete cases and common-set
micro totals. CSV effects are per-question FedProx minus frozen, blank
when either is incomplete. No EM comparison, QA accuracy, significance
test or superiority claim. One seed and a ten-question prefix cannot
establish generalization. This pooled-context pilot differs from official
distractor and fullwiki scoring.

Training seconds sum client train handlers including loading and server
aggregation. Index seconds cover build and reload, separate for training
and evaluation. Retrieval seconds sum route searches. These exclude some
orchestration and serialization. Cumulative round measures include reused
history. Attempt wall time and process peak RSS (KiB) and allocated CUDA
bytes are separate. Keep attempts distinct. Checkpoint tensors stay in
private temporary storage. Report ZIPs cannot restore them.

## Results awaiting Kaggle

| Outcome | Frozen | FedProx |
|---|---|---|
| Verified run ID, SHA-256 and completion | Pending | Pending |
| Document recall at 1, 5, 10 and all gold at 5 | Pending | Pending |
| Supporting facts at 10 | Pending | Pending |
| Actual timing, memory, updates and refreshes | Pending | Pending |

Common complete set, paired effects, failures and interpretation pending.
