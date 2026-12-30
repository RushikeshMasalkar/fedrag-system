# Phase 3L · End-to-end HotpotQA development baseline

Registered 21 December 2026 before live execution. All Phase 3L scores,
costs and error counts are **pending**. The [3K observations](../results/phase-3k-results.md)
motivate a question. When the evidence union is complete, do missing
local facts, filtering, disagreement or quorum explain abstention?

## Fixed design

Use [hotpot-e2e.v1](../../../configs/pilot/phase3l.yaml) with the same
[HotpotQA](https://hotpotqa.github.io/) train v1.1 and distractor dev v1
prefixes, conversion, ordered questions, pooled 200 documents, sentence
chunking, seed 42 and five IID sites as [3K](phase-3k-protocol.md).
Yang et al. (2018), CC BY-SA 4.0. Validate file bytes and hashes, corpus,
held questions without answers, training split, assignment and partition
against the 3K archive. Evaluate all ten dev questions. Three have gold
documents at one site and seven span sites. Never select routes or arms
using this information. No test data or label-based tuning.

BGE-small-en-v1.5 frozen fingerprint and model revision follow 3K.
Use normalized CLS (384), FAISS and BM25 with reciprocal rank fusion
over 20 candidates. Cache the first ten handles per site once per encoder.
Budget the largest whole ranked prefix fitting the live llama.cpp template
plus 256 completion tokens and 32 tokens of margin within 2048.
Qwen3-8B Q4_K_M (07ebe812301319d9947477e3a94ab8aa587bb3af), temperature
zero, thinking off, one sequential server slot. Use pinned CUDA llama.cpp
b13435 and verify all 37 layers offloaded. The original smoke and parcel
regression must pass before the study. No central generation.

| Arm | Retriever and local depth | Treatment | New requests at most |
|---|---|---|---:|
| L0 | Frozen 5 | direct-answer.v3 and EgressGuard | 50 |
| L1 primary | Frozen 5 | Replay L0 after guard through unchanged H4 | 0 |
| L2 | Frozen 10 | Same contract and H4 with larger evidence budget | 50 |
| L3 optional | FedProx 5 | L1 settings on trained weights | 50 |
| L4 optional | Frozen 5 | Existing chain.v1 multi-claim path | 50 |

Reuse a generation when the same question, site, encoder, contract and
ordered evidence handles match. Propagate shared failures. Count usage
only at the original route. Recompute strict, majority and supermajority
on identical serialized packets. Strict with minimum two independent
clients is primary. A conflicting value vetoes that key. Majority requires
more than half of voters on a key, supermajority four of five eligible
sites, both subject to the same minimum. Keep all historical I6 files
unchanged. L4 may propose bridge and via claims. Retain the existing
two-vote threshold per link, local lexical checks and conflict veto.
A link supported by only one site is insufficient. Evaluate L4 for all
questions and analyze distributed cases afterward.

## Optional training and scaling

L3 recovery requires the original private server round-2.pt matching the
registered file SHA, metadata, model digest and training partition.
The 3K ZIP contains metrics only. Explicit retraining uses the original
approved FedProx configuration with train-only stores. Check two rounds,
12 steps each, active indexes and model lineage. Report the resulting
fingerprint even if it differs from 3K. Reproduction may vary on GPU.
Never substitute frozen weights. The separate larger-dev profile takes
the first 25 development records and ten training records. It recomputes
the pool and assignment, disables L3 and requires a new plan. Its results
are separate from the paired ten-question analysis.

## Estimands and stopping

Primary outcomes are technical completion and conditional answer EM
under strict L1, interpreted alongside answer coverage and selective
accuracy. Report F1, recall, citation and support proxies, local failures,
conflicts, missing votes, placement and costs using the
[metric definitions](../METRIC_DEFINITIONS.md). Compare L1 minus L0,
L2 minus L1 and optional arms minus L1 on common technically complete
questions. Report missing pairs. L2 may change both retrieval depth and
supplied context. L4 changes the contract and inference checks. Differences
are descriptive, with exploratory paired uncertainty only. Small,
nonrandom, previously inspected development data cannot establish
superiority, equivalence, production privacy or official QA leaderboard
performance.

Reserve at most 100 study calls plus six checks by default. Persist
sanitized progress atomically before and after each question. If a
question was in flight at interruption, mark it missing and never retry
its uncertain requests automatically. Incomplete checks block study
execution. Archive observed calls as lower bounds where attempts are
unknown. No retries selected by accuracy. Preserve partial attempts.

## Live results

| Arm | Completion | EM and token F1 | Coverage and selective accuracy | Evidence and conflicts |
|---|---|---|---|---|
| L0 | Pending | Pending | Pending | Pending |
| L1 | Pending | Pending | Pending | Pending |
| L2 | Pending | Pending | Pending | Pending |
| L3 | Optional | Pending | Pending | Pending |
| L4 | Optional | Pending | Pending | Pending |
