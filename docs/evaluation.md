# Track A evaluation

[Preregistration](research/TRACK_A_PREREGISTRATION.md) · [Final amendment](research/TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md) · [Paired results](research/results/track-a-v5-closeout.md)

The development question was whether five clients could deliver correct
short answers under strict disclosure and voting rules. The primary
endpoint was unconditional exact match in A2. A1 provides a comparison
with less replication. Both layouts use the same questions.

## Population and allocation

The [machine protocol](../configs/track_a.json) fixes a bounded English
Natural Questions sample from the training split. The [selection rules](research/TRACK_A_PREREGISTRATION.md#population-and-selection)
use seed 42731 for 20 single-page short-answer questions and 200 distinct
pages. The [allocator](../src/fedrag/track_a/data.py) sorts pages by a
seeded digest and assigns them around a ring of five clients with seed 42.

| Layout | Owners of each page | Pages per client | Owner routes | Nonowner routes |
|---|---|---:|---:|---:|
| A1 | One site | 40 | 20 | 80 |
| A2 | A1 site and its next neighbor | 80 | 40 | 60 |

Each layout has 100 routes, one per question and client. An owner stores
the question's reference page. That designation is used in analysis.
The predictor sees no reference label. A2 changes both index size and
evidence availability. Two owners can vote from one underlying page.

### Ownership example

Suppose the first owners of two invented pages are clients 1 and 4.
The A2 ring goes from 0 to 4 and wraps back to 0.

| Layout | Client 0 | Client 1 | Client 2 | Client 3 | Client 4 |
|---|---|---|---|---|---|
| A1 | — | Atlas | — | — | Cedar |
| A2 | Cedar | Atlas | Atlas | — | Cedar |

If Atlas names Oslo, clients 1 and 2 can each cite their local copy.
With three valid empty packets, that yields [two agreeing votes](system-architecture.md#aggregation)
from one underlying source. An error in Atlas can therefore survive the vote.

## Scoring

The [study harness](../src/fedrag/track_a/study.py) decides every policy
before looking up labels. Strict aggregation is primary. Majority and
supermajority reuse the same packets. [Answer scoring](../src/fedrag/benchmark.py)
compares the returned surface to accepted references. [Reporting](../src/fedrag/track_a/metrics.py)
keeps different denominators separate.

| Measure | Numerator | Denominator per layout |
|---|---|---|
| Exact match (EM) | Answers equal to a reference after normalization | 20 planned questions |
| Mean token F1 | Sum of the best token F1 per question | 20 planned questions |
| Technical completion | Questions with five valid packets | 20 planned questions |
| Coverage | Questions answered by the coordinator | 20 planned questions |
| Selective EM | Exact matches | Answered questions, undefined if none |
| Owner Recall@5 | Owner routes retrieving the reference page in the first five ranked chunks | 20 in A1, 40 in A2 |

Abstentions and incomplete questions contribute zero to unconditional
EM and F1. An explicit empty packet counts toward completion. A failed
route does not. Page retrieval alone says nothing about whether a useful
span survived fitting, whether the model selected it or whether a claim
expresses the correct relation.

## Decision and paired comparison

The frozen gates required at least **9/20 EM and 19/20 complete** in
strict A2, a verified final receipt, both schedules, zero uncertain calls,
zero confirmed privacy violations or leaks and all identity, integrity,
separation, provenance, operational and budget checks. The nonowner
diagnostic target of at most 6/60 proposals could not replace either gate.

V5 used a single development allocation with a 3,600-second limit including
setup and shutdown, six preflight calls and 200 study calls. The control
was the original V4 receipt. The [paired analysis](research/results/track-a-v5-closeout.md#matched-question-and-site-outcomes)
matched layout, seed, question and site. Questions are the units for
paired uncertainty. Site replicas are correlated. A change in the number
of claims reaching H4 also changes the population checked for missing spans.

Both candidates failed. [Formal evaluation](research/FEDRAG_BASELINE_FINAL.md#remaining-evaluation)
remains outstanding. No new execution is authorized.
