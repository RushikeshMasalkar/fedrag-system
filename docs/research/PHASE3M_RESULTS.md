# Phase 3M | HotpotQA evidence and voting diagnostic

22 December 2026 · Development pilot · Finished with partial results

**Decision.** Keep BGE-small and Qwen3-8B fixed. Test whether a coordinator can combine two complementary, locally cited facts. Preserve the original strict voting baseline. The strongest immediate finding is that the H4 filter left no scored question with two agreeing exact answers. Changing voting thresholds alone cannot recover a two-client exact answer from those surviving votes.

## What ran

Five logical clients searched separate stores on one Tesla T4 system. Each M0 request used up to five local results. M1 independently indexed the same public corpus and used up to ten results in one prompt. Both used frozen BGE-small, hybrid retrieval, Qwen3-8B Q4_K_M, direct-answer.v3 and the same disclosure checks. H4 replay filtered the approved outputs without new generation. M0_H4 with strict voting was the prespecified primary system.

Ten previously inspected development questions used 200 pooled HotpotQA documents. Seven questions had evidence distributed across sites. Three had both gold documents at one site. These are descriptive results on a small sample, with no held-out performance or security claim.

## Matched results

All four main conditions scored the same six zero-based questions 0, 3, 4, 5, 7 and 9. Coverage and exact match (EM) use those six as the denominator. Valid abstentions count as zero for EM and token F1. The four missing cases are excluded. Selective EM uses only answered cases.

| Condition | Scored | Answered | EM | Selective EM | Mean token F1 |
|---|---:|---:|---:|---:|---:|
| M0 five clients, strict | 6/10 | 2/6 | 0/6 | 0/2 | 0.125 |
| M0_H4 five clients, strict | 6/10 | 1/6 | 0/6 | 0/1 | 0.125 |
| M1 independent public index | 6/10 | 6/6 | 4/6 | 4/6 | 0.792 |
| M1_H4 public index | 6/10 | 2/6 | 1/6 | 1/2 | 0.292 |

M0_H4 had three no-vote abstentions, one conflict, one below quorum and one answer with F1 0.75. M1 lost three exact matches after H4, a 50 percentage point drop in conditional EM. M1 and M0 differ in retrieval pool, ranking, context, guard scope and voting. Their difference cannot isolate the effect of distributing evidence.

## Evidence for the next design

- **Access to facts.** Across all ten questions, clients collectively saw all supporting facts on 8/10, but an individual client prompt contained all facts on only 3/10. The public prompt had all facts on 6/10. On the six jointly scored questions the respective counts were 6/6, 2/6 and 4/6. Before filtering M1 matched the answer on one question despite missing an annotated fact. Exact match alone does not prove grounding.
- **Local screening.** Of 50 M0 routes, 46 were valid. H4 retained 14 of 36 claims, including 2 of 4 exact claims that also met the citation proxy. Across the 30 local routes from scored questions, exact answers fell from 6 to 1. H4 checks for required words in every cited passage. The archive does not identify which rule rejected each answer.
- **Voting.** Before H4, questions 3 and 9 had at least two agreeing exact votes, but competing answers triggered a strict veto. Majority achieved 2/6 EM with four answers, three of which failed the global support proxy. After H4 no question retained two agreeing exact votes. All three voting rules then scored 0/6. At question 4, all five sites agreed on an answer with F1 0.75 and EM 0.
- **Guard blocks.** Questions 1, 2, 6 and 8 each had one blocked client and one blocked public response. All eight original complete_source_overlap events identified a title. Eight more records were inherited through replay. No rejected wording is available. A detected title match neither establishes an improper disclosure nor proves a false positive. Keep the guard and count these as technical failures. Never silently convert them into abstentions.

### Question-level audit

| Question | Placement | M0 union facts | M0 complete prompt | M0 agreeing exact votes before / after H4 | Public EM before / after H4 |
|---|---|---:|---|---|---|
| 0 | Split | 2/2 | No | 0 / 0 | 1 / 0 |
| 3 | Split | 2/2 | No | 2 / 0 | 1 / 0 |
| 4 | Split | 2/2 | No | 0 / 0 | 0 / 0 |
| 5 | Split | 2/2 | No | 1 / 1 | 1 / 1 |
| 7 | Together | 2/2 | Yes | 0 / 0 | 0 / 0 |
| 9 | Together | 2/2 | Yes | 3 / 0 | 1 / 0 |

## Reproduction record

- Run ID `3489f628343e4138a541698004bf16c1`. The archive reports finished, partial, 10/10 recorded, no unknown calls.
- Received ZIP SHA-256 `665aac0d4910e1d78706990033cdb84b2f5775cc0283d6a93e30d347f8f0a6cf`. Calculated on receipt. No separate Kaggle digest was supplied.
- Runtime `92f3beb195936b43264c4339365c417f3e24012b`. Plan `ec830ab283b040ea83ba2cd431e0b92dc2a1bdb967af5b9405ae41ab3b9bf44b`. Partition `a7e7e90b4fd05a6040671adda8f148bdc59b9130b8868896c28e00a9c7158274`.
- CRC and five internal hashes passed. Recounted 120 route rows (104 valid), 80 policy and public result rows (48 complete), 16 paired differences. Replays share outputs. They are not independent observations.
- Study usage was 50 client calls plus 10 public calls, 52,595 prompt tokens and 3,068 completion tokens. The six prechecks bring total calls to 66. Reported attempt time was 327.71 seconds. Peak VRAM was 4,981 MiB with 37 layers offloaded.
- [Protocol](https://github.com/RushikeshMasalkar/fedrag-system/blob/ac8fed56010f22c66debb2bced80dcc817fb0b77/docs/research/PHASE3M_PROTOCOL.md) · [Scoring](https://github.com/RushikeshMasalkar/fedrag-system/blob/92f3beb195936b43264c4339365c417f3e24012b/src/fedrag/phase3m.py) · [H4 logic](https://github.com/RushikeshMasalkar/fedrag-system/blob/92f3beb195936b43264c4339365c417f3e24012b/src/fedrag/grounding.py) · [HotpotQA](https://hotpotqa.github.io/) (Yang et al., 2018, CC BY-SA 4.0)

The plan, runtime pin, lock, source attribution, run signature, assignment,
partition, model versions and all 16 paired rows matched the archived
measurements and pinned implementation. The independent public reference
is a separate diagnostic. The ZIP has no reusable responses. On the six
common questions M0 produced six local exact matches before H4 compared
with seven on the earlier 3L run. Keep both measurements. Neither
determinism nor independence of these runs has been established.

The audit checks internal consistency and recomputes aggregates from archived rows. It cannot re-grade raw responses, independently attest to the runtime, or predict whether composition will improve performance.
