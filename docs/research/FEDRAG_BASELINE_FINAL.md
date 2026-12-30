# FedRAG engineering closeout

2026-12-30 · [Verified V5 comparison](results/track-a-v5-closeout.md) · [Consumed authorization](baseline/track-a-v5-authorization.md) · [Frozen criteria](TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md)

| Track A decision | Final status |
|---|---|
| Implementation | **COMPLETE** |
| Architecture optimization | **CLOSED** permanently for this cycle |
| Historical experimental comparator | **Architecture B V4** |
| Final experimental candidate | Architecture B V5 |
| Development acceptance | **FAILED** |
| Scientific baseline freeze | **NOT APPROVED** |
| Formal evaluation | **OUTSTANDING** |
| Further experimental authorization | **NONE** |

The implemented system ran both layouts to the end. The final candidate
returned enough packets to complete only 13 of 20 strict A2 questions,
and answered three correctly. Architecture B V4 remains the strongest
measured comparator at 8 correct and 16 complete. Neither reached the
unchanged gates of 9 correct and 19 complete. No execution authority
remains. The result closes optimization regardless of the shortfall.

## Research objective and architecture

Can five logical clients answer factual questions while sharing only
guarded claims with a coordinator? The [system reference](../system-architecture.md)
describes the client, shared inference service and decision boundary.
The [evaluation guide](../evaluation.md) defines the population, metrics
and stopping rule.

## Historical development evidence

[Full result ledger](TRACK_A_RESULTS.md) · Strict outcomes over 20
questions per layout. Every row had owner page Recall@5 of 40/40 in A2
and 20/20 in A1. All A1 runs had zero strict answers, EM and F1, so A1
selective EM is undefined. A2 selective EM is conditional on answering.

| Development run | A2 EM | A2 complete | A2 answered | A2 selective EM | A2 mean F1 | A1 complete |
|---|---:|---:|---:|---:|---:|---:|
| Original | 7 | 11 | 8 | 7/8 | 0.3500 | 11 |
| Corrected | 0 | 2 | 0 | Undefined | 0.0000 | 3 |
| Candidate B | 2 | 4 | 2 | 2/2 | 0.1000 | 4 |
| Architecture B v1 | 7 | 14 | 8 | 7/8 | 0.3833 | 13 |
| Architecture B v2.1 | 6 | 13 | 7 | 6/7 | 0.3333 | 15 |
| Architecture B v3 | 7 | 15 | 9 | 7/9 | 0.3833 | 16 |
| **Architecture B V4** | **8** | **16** | **11** | **8/11** | **0.4667** | **17** |
| Architecture B V5 | 3 | 13 | 8 | 3/8 | 0.2167 | 14 |

**Why retain V4?** It led unconditional strict A2 EM and completion,
the two development decision measures, as well as coverage and mean F1.
It was also the fixed comparator before V5 ran. Candidate B's 2/2
selective EM covered only two questions. V4's better coverage came with
three answered misses and four incomplete questions. Retaining it for
historical comparison confers no scientific acceptance.

Original, Corrected and Candidate B remain distinct from Architecture B.
The corrected extractive check rejected every one of the 50 proposals
that reached it across the two layouts. Candidate B restored historical
H4 but still completed only four A2 questions. The [first three Architecture B
attempts](TRACK_A_RESULTS.md#interrupted-architecture-b-pilot) were two
setup blocks and a live interruption. They supply no completed score.
All eight Architecture B allocations, including five final schedules,
are consumed. The historical decisions stand under their original rules.

## What changed in V5

V5 required a passage position followed by a unique literal span.
The same 200 routes retained page rank, displayed reference visibility,
prefix length and prompt token count. All 200 calls returned normally.
A complete decision still required a packet from every site.

- **Four lost completions.** Seven A2 routes that formerly released
  correct votes stopped at the schema stage on Q9, Q10, Q15 and Q17.
  Q15 retained one correct vote. No rejection was converted to an empty.
- **One lost hit with full participation.** Both Q4 voters cited P2 in
  both runs, yet their V5 answers missed EM. Q2, Q14 and Q19 were the
  only retained hits. V5 gained no correct question.
- **One recovered completion.** Q11 changed from two H4 missing-value
  failures to two agreeing EM misses. The two votes came from replicas
  of one page. Q6, Q7 and Q8 remained incomplete. The net change was
  −5 hits and −3 complete questions.
- **The checked population changed.** Missing normalized spans fell
  from 3/30 to 0/23 checked A2 proposals. Seven earlier proposals were
  no longer observable. The receipt cannot distinguish an absent or
  ambiguous witness from other early failures. The span result cannot
  demonstrate an improvement in semantic support.

See the [question and site comparison](results/track-a-v5-closeout.md#matched-question-and-site-outcomes)
for both layouts, all stage denominators, paired uncertainty, privacy,
bytes, timings and call accounting.

### Other interventions and limits

- [Question-only reordering](diagnostics/track-a-evidence-selection.md) was rejected
  after 54/300 invented pairs lost semantic availability. The
  `OPTION_B_REJECTED` decision stands.
- [Citation first](diagnostics/track-a-citation-closeout.md) was inconclusive.
  Synthetic support rose from 18 to 21 of 40 while missing stayed 1 to 1.
  All three citation-first authorizations are consumed. The two infrastructure
  stops remain separate from the completed comparison.
- The [relation](diagnostics/track-a-verifier-results.md) and [clause](diagnostics/track-a-clause-results.md)
  prototypes stayed test-only. On C/D, clause rules reduced false accepts
  from 117 to 5 of 200 but increased false rejects from 18 to 29 of 80.
  Five conflicts escaped. A–D are development evidence only.

## Native gate

The [recorded CPU checks](../reproducibility.md#native-gate) passed all
30 sampler handoffs and 2,730 mask checks before release. The earlier
blocker in the frozen amendment is historical.

## V5 release

The [release identities](../reproducibility.md#v5-release) bind the final
notebook to the reviewed runtime. The [external authorization](baseline/track-a-v5-authorization.md)
superseded the pending label once and was consumed.

## Engineering audit

The [assembler](../../experiments/v5/build.py) applies a reviewed
[integration patch](../../experiments/v5/integration.patch) to a private
copy of the pinned base. It adds the explicit `track-a.arch-b.v5`
route and a [dedicated worker](../../experiments/v5/worker.py). The
original I6 files, V4 planner and historical notebooks remain intact.
The prototype's monkeypatches play no part in execution.

The sole treatment, [source-bound-literal.v1](../../experiments/v5/literal.py),
keeps the original V4 messages including the direct-answer.v4 wording.
After the unchanged status and support flags, require ordered key,
scalar passage and literal_span. Check one exact eligible occurrence
in that cited row of the originating site's immutable fitted prefix.
Only then map the unchanged value and singleton label to V4 checks.
No search elsewhere, rewriting, extra generation or conversion to empty.
The original explicit empty remains available.

Local validation distinguishes malformed output, invalid binding, absent
or invalid literal and ambiguous literal. These early failures remain
`schema_invalid` on export with citations unchecked. The existing trace
retains budget, H4, guard, explicit empty and answer outcomes. It cannot
recover separate witness counts. No new fields, raw text, handles or
reusable answer hashes are exported. The reader requires the V5 plan,
checks canonical state, exact members and hashes, regenerates reports
including the seven SVGs and recounts policy totals. Optional PNG files
are excluded. Partial receipts remain nonfinal. No session can be merged
or resumed.

Three new regressions first reproduced sign loss when a signed decimal
omitted the leading zero. The integrated check rejects dropping an attached
plus, hyphen-minus or Unicode minus before a decimal separator. This
enforces the existing signed-number requirement without changing schema,
prompts or semantic criteria. Unsigned literals and complete signed
measurements still pass. Repeated legitimate names and combining marks
can cost packets. Partial dates, surnames, omitted units, the same name
on a wrong-relation row and contradictory measurements can survive.
Neither literal copying nor replicated agreement proves correctness.

[Scripted tests](../../tests/test_generation_grounding.py) used invented
documents, CPU hashing retrieval, mock HTTP and a simulation manifest in both
the prototype and [integrated pilot](../../experiments/v5/checks.py).
Each complete run verified six simulated checks and 200 unique
routes, CRCs, all member hashes, the production reader, strict CSV totals
and zero uncertain calls. An injected threshold case passed at 9 EM and
19 complete. A fault case failed at 11 EM and 14 complete. Both verify
decision logic only. The latter included malformed structure, invalid and
ambiguous literals, invalid P6, H4 and privacy failures. No refusal gained
an empty packet. Interrupting call 13 left ten recorded and five reserved
with a nonfinal PENDING receipt. These fixtures supply no measured model result.

## Reproduction

See the [offline checks and release history](../reproducibility.md) for
both reconstructions, previous test counts and private receipt requirements.

## Engineering achievements and scientific limits

The verified system implements all five client paths, local ownership
checks, bounded generation, private release, strict voting and separate
post-decision scoring. The [GPU safeguards](diagnostics/track-a-citation-behavior.md#gpu-discovery-v3)
recheck device identity and resources in a restricted worker. The run
reached 37-layer offload and completed six checks and 200 study calls
without uncertain reservations. Atomic checkpoints and independently
recountable final receipts preserve accounting even when a route fails.

The shared host and generator limit isolation. Zero recorded disclosure
violations do not prove formal privacy. Literal occurrence and lexical
H4 can miss relations or block reference-matching proposals. Two clients
can agree on an incorrect answer from one replicated page. Twenty reused
development questions and one seed cannot establish performance on fresh
questions, unseen distributions or independent hardware. Sanitized
records preclude reconstructing model text or adjudicating entailment.

## Remaining evaluation

Development acceptance failed. No candidate was locked or scientifically
frozen. Formal evaluation remains outstanding and unauthorized. The
original design specifies 100 fresh questions, 1,000 pages, both layouts,
seeds 42, 137 and 2026, question-clustered uncertainty and strict A2
mean EM ≥45%, each seed ≥40% and each seed completion ≥95%, with all
integrity and privacy gates. No formal result can be inferred from the
development runs. This cycle is closed with no further optimization,
allocation, retry, resume or Track B work.
