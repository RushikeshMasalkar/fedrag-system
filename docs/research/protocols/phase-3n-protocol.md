# Phase 3N · Complementary facts across five clients

Prospective development candidate, 22 December 2026. Live results pending.
Can two sites provide different parts of one answer? [3M](../results/phase-3m-results.md)
motivates this test. No earlier responses or scores enter the run.

## Matched inputs and budget

Follow the [3M sampling protocol](phase-3m-protocol.md) and its SHA-256
pins for the first ten validation questions, 200 pooled public documents,
five IID sites, seed 42, order, assignment, partition and frozen
BGE-small-en-v1.5. [HotpotQA](https://hotpotqa.github.io/), Yang et al.
(2018), CC BY-SA 4.0. Use only the five site indexes. Share the ranked
local hybrid FAISS/BM25 RRF top five across conditions. Keep N0's longest
whole prefix for N1 wherever possible and trim its tail if needed.
Record shown and omitted counts. No label, placement, ordinal or answer
hints enter prompts or decisions. Use annotations for auditing the fixed
sample and trusted scoring after both conditions decide.

One loopback llama.cpp slot, GPU 0, pinned Qwen3-8B Q4_K_M, thinking off,
temperature zero, context 2048, completion cap 256 and margin 32. Require
the same smoke and five parcel checks. No training, public reference
store, extra model, alternate split or retries for accuracy.

| Condition | Prespecified rule | Maximum new calls |
|---|---|---:|
| N0 | Fresh direct-answer.v3 at each site | 50 |
| N0_H4 reference | Unchanged H4 on approved N0 responses | 0 |
| N1 planner | One schema-constrained question-only decomposition | 10 |
| N1 candidate | One extraction of zero to two cited facts per site | 50 |
| N1 two per link | Stricter replay of the same packets | 0 |

Strict N0 and N0_H4 require five responses, quorum two and conflict
veto. Report majority and supermajority separately. Instrument H4 reasons
without changing the decision. Total cap 116 including preflight.
Reserve each question durably. Skip uncertain questions on recovery,
block interrupted checks, retain partial archives and flag unknown costs.

## Experimental contract

`complementary-facts.v1` permits a linked lookup or a comparison of
two question options on the same attribute. All planner anchors must be
literal question spans. No proposed answer or new entity constant.
An explicit unsupported plan produces a protocol abstention with empty
local responses and no extraction calls. Malformed plans, invalid claims,
blocked egress and missing or duplicate envelopes prevent scoring.

Each slot fixes a subject and relation from the plan except the second
lookup subject, which must appear explicitly in that site's evidence.
A claim must identify one locally shown handle. Require short literal
subject, relation and object spans together in its cited sentence. Check
typed values and run EgressGuard on the outgoing fields and their combined
content. A redaction that changes a fact invalidates it. No local text
or fact from one client enters another's prompt. This lexical validation
is distinct from H4 and cannot verify entailment, direction or completeness.

The coordinator takes only question, validated plan and five addressed,
approved serialized envelopes. Require one unambiguous path, an exact
case-insensitive join for a lookup, two different sites and no conflicting
relevant values. Equality yields yes/no. Ordering yields a question
option and abstains on ties. Units must agree. Lookup returns an
approved second value. No central generation or fallback. One attestation
per link suffices in the candidate. Replay with two per link separately.
This changes trust in local extraction compared with answer voting and
chain.v1. Co-located evidence alone cannot qualify.

## Evaluation

Compare N1 minus strict N0_H4 on jointly complete questions. Report
all ten outcomes, separate technical completion and missing pairs,
coverage, abstentions, EM and mean token F1 on complete questions,
selective EM among answers and on jointly answered pairs. Distinguish
corrections, regressions and newly scorable answers. Bound all-planned
scores by assigning missing outcomes zero or one. Report prompt evidence
union, individual sufficiency, proxy support, accepted and wrong paths,
distinct sites, coverage of both links and all annotated facts, guard
categories, costs and placement after decisions. Proxies cannot certify
grounding. The reused sample, nonrandom missingness, changed prompt,
planning, validation and trust rule preclude causal or superiority claims.
Keep this candidate unfrozen pending fresh validation.
