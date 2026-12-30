# Can one passage and a literal improve grounding?

29 December 2026 · **GROUNDING_PROTOTYPE_READY_FOR_REVIEW** · Offline only

The bottleneck is getting both owners to produce usable packets while
preserving correct agreement. A literal contract can contain copying
errors. On fixed proposals it can only preserve or remove packets.
With this contract, recovery needs different model behavior. No estimate of that effect
is available. Keep [V4](../TRACK_A_RESULTS.md#v4-p2-pilot-closeout) at
**DEVELOPMENT_FAIL** and leave the baseline unfrozen.

## What actually runs

Paths below are relative to `src/fedrag` except for the runner.

1. [scripts/track_a.py](../../../scripts/track_a.py) builds the specification
   and checks the cohort. `run` performs preflight and `run_job` reserves
   five calls before each question. [data.allocate](../../../src/fedrag/track_a/data.py)
   assigns one A1 or two A2 owners per page by seeded ring.
   [study.sites / index_site](../../../src/fedrag/track_a/study.py) assign
   separate local IDs and check disjoint handles. [Store.search](../../../src/fedrag/retrieval.py)
   fuses FAISS and BM25 ranks. Sites retain ten results.
2. `study.question` sends only a Query to five sequential
   [local.infer](../../../src/fedrag/track_a/local.py) calls.
   [arch_b.display](../../../src/fedrag/track_a/arch_b.py) validates the first
   five rows against the store. [grounding.fit](../../../src/fedrag/grounding.py)
   templates and tokenizes the V4 system instruction and JSON question
   plus evidence. It keeps the longest whole prefix fitting 1,760 tokens.
   `arch_b.model_schema` limits labels to that prefix. One temperature-zero
   request reserves 256 output tokens and 32 tokens of margin.
3. `arch_b.judge` decodes ordered JSON, resolves the sole position with
   `_resolve`, validates status and support checks, and applies `_limited`
   (80 characters, at most five each of word tokens, whitespace words
   and ASCII groups). `local.judge` checks ownership again and calls
   [EgressGuard.approve](../../../src/fedrag/privacy.py). A unique public,
   nonsensitive matching title needs a cited normalized span for the
   narrow replay. That replay also requires H4. Permission is checked
   independently. Ordinary H4 gates answer release.
4. `grounding.verified` requires a nonempty set of non-stop answer words
   present on the cited row and every digit-bearing question token.
   Without identifiers it requires at least min(2, content word count)
   overlapping content words. [candidate_b.rejection](../../../src/fedrag/track_a/candidate_b.py)
   explains failures. Neither word sets nor self-reported flags establish
   attribution. Only a permitted answer or valid explicit empty has a wire.
5. `study.decide_all` requires all five wires. [coordination.decide](../../../src/fedrag/coordination.py)
   requires two distinct sites agreeing under casefolded word normalization
   for strict release and vetoes any competing value. Two replicas can
   count even on one page. The coordinator selects the modal approved
   surface and breaks ties by lowest site. Only then does `study.question`
   fetch truth for `study.measure`. [EM](../../../src/fedrag/evaluation.py)
   lowercases, deletes ASCII punctuation and removes articles, unlike
   voting or the normalized reference substring proxy.
6. [metrics.per_job / analyze](../../../src/fedrag/track_a/metrics.py) keep
   all 20 questions in the denominator. `arch_b.screen` applies strict A2
   and operational gates. [receipt.read](../../../src/fedrag/track_a/receipt.py)
   checks archive and member digests, validates state, diagnostics and
   roster, regenerates summaries and recounts final tables. It cannot
   recover withheld text or independently rejudge meaning.

## Verified failure matrix

Reopened the private final V4 ZIP by its [recorded digest](../TRACK_A_RESULTS.md#v4-p2-pilot-closeout)
with the production reader. Strict A2 had 8/20 EM, 16/20 complete,
11/20 answered, 8/11 selective EM, 40/40 owner page Recall@5 and 36/40
displayed reference hits. All 30 proposals had valid bindings. There were
22 released votes, 70 explicit empties and no proposals from 60 nonowners.
Agreement missed EM on Q0, Q12 and Q13. All 11 pairs used one
distinct page apiece.

Each site listed below independently has the indicated metadata. Every
owner had its page at rank one, five rows displayed, a visible first
reference hit and **no packet**. Span denotes normalized contiguous
presence on the cited row. EM is local proposal EM.

| A2 | Owner sites | First reference | Cited | EM | Permission | Span | Terminal path |
|---|---|---|---|---|---|---|---|
| Q6 | 3, 4 | 1 | P1 | 0 | 1 | 1 | Public title replay failed H4 identifier_missing, guard title_unsupported |
| Q7 | 2, 3 | 1 | P3 | 1 | 1 | 1 | Guard approved, H4 question_overlap |
| Q8 | 2 | 1 | P1 | 0 | 1 | 1 | Guard approved, H4 question_overlap |
| Q8 | 3 | 1 | P1 | 0 | 0 | 0 | Title overlap blocked, no H4 |
| Q11 | 2, 3 | 4 | P3 | 1 | 1 | 0 | Guard approved, H4 value_missing |

Each of the three nonowners per question supplied an explicit empty.
They had no owner page or displayed reference, claim, citation,
claim permission test or H4. Thus each row had three packets and no decision. Q6 accounts for
two secondary checks, separate from the five ordinary H4 failures.
Q8 site 3 matched a public title but lacked the span required for replay.
A1 was separate at 17 complete and zero answered. Q6 site 3, Q7 site 2
and Q8 site 2 failed respectively at secondary identifier, overlap and
title protection. Q11 site 2 sent an empty with the first hit at six.

Q11's P3 labels resolved correctly. A P4 reference cannot certify a viable
P4 citation, an exact surface, H4 eligibility or agreement. The same
limitation applies to P1 on Q7. No alternative passage contents, rejected
vote identities or model rationale can be reconstructed.

## What recovery would require

Hold the other 16 questions and the 12 affected nonowners fixed. Let
`k` be failed owner routes newly supplying valid packets. The number of
restored rows lies in `[max(0,k−4), floor(k/2)]`. One first packet can
land on each of four questions. Enumerating all 256 placements confirms
both endpoints. Six packets are necessary. Seven force three pairs.
Six split 2+2+1+1 fail. At least one of Q6 and Q8 must complete.

Let R count restored rows, L lost completions, G new strict hits and H
lost hits across all questions. The two numeric gates hold exactly when
`R−L ≥ 3` and `G−H ≥ 1`. One lost completion requires all four recoveries.
A lost hit requires two gains. With other rows frozen, three paired
recoveries including one correct strict release suffice for these two
gates. A singleton, conflict, wrong agreement or five valid empties can
complete without scoring. Local hits can be different aliases. Only the
winning surface is scored. Accounting, integrity, separation, privacy
and budget remain independent requirements.

### Conditional ceilings out of 20

These are upper bounds, with no assurance that the required alternatives
exist. First hold proposal presence fixed on the eight routes. Require
every restored claim to pass its applicable gates. Letters in this table
describe what can vary, independent of the design names below.

| Change | Potentially completable rows | Completion | EM | Binding constraint |
|---|---|---:|---:|---|
| A. Verifier only, keep title replay H4 fixed | Q7, Q11 | 18 | 10 | Even this allows accepting missing value words on Q11 |
| A. Change both H4 calls but retain cited value words | Q6, Q7 | 18 | 9 | Q8 still denied, Q11 still missing, Q6 EM zero |
| A. Outer bound if both H4 calls could accept anything | Q6, Q7, Q11 | 19 | 10 | Q8 permission fixed, two possible hit pairs only |
| B. Citation only, same values | All four | 20 | 10 | Only Q7 and Q11 have local hits on both sites |
| C. Value only, same citations and H4 | Q11 | 17 | 9 | Q6 identifiers and Q7/Q8 overlap do not depend on value |
| D. New values and positions, same H4 | All four | 20 | 12 | Need eligible alternatives and agreement |
| E. Source-bound generation, same H4 | All four | 20 | 12 | Also need a unique exact copy for each new claim |

The permissive A bounds are mathematical stress cases, never acceptable
repairs. Keeping secondary H4 **and** the value requirement leaves only
Q7 (17 complete, nine correct). Under B permission must be recomputed if a cited span changes.
If Q8 site 3 stays denied, B reaches at most 19 complete and needs all
other pairs. Under C the P3 observation cannot exclude another EM-equivalent
surface given different scoring and reference predicates. If fresh, genuine
insufficiency decisions are allowed under C, completion alone can reach
20, still at most nine hits. This requires newly generated packets. No
rejection is recoded. On unchanged V4 proposals E cannot improve on
16 complete or eight correct.

Allowing changes elsewhere breaks the four-row EM ceilings. For example
fixing one wrong agreement can supply the extra hit but cannot improve
completion. With unrestricted fresh generations the trivial ceiling is
20/20 for each metric. The receipt supplies no open-domain success rate.

## Why stop extending lexical rules

[Panels C and D](track-a-clause-results.md) gave H4 117/200 false accepts
and 18/80 false rejects. The clause verifier reduced false accepts to
5/200 but raised false rejects to 29/80. All five escapes were contradictory
attributions. Pooled counts describe the tradeoff only. Both panel
decisions remain HOLD. Incremental CPU medians of 44.5 and 46.5 µs
were small. The larger costs are lost packets, unsafe agreement and
maintaining role, direction, negation and conflict rules across domains.
Illustration and depth do not cover open QA. Another grammar expansion on
spent A–D would reward memorization. Keep the [relation verifier](track-a-verifier-results.md)
on HOLD, [question-only reordering](track-a-evidence-selection.md)
REJECTED, [citation first](track-a-citation-closeout.md) INCONCLUSIVE
and H4 fixed as the historical comparator.

## Generation choices

All options keep the same ranked local evidence, outer status, three
checks, explicit empty and single claim maximum. One request per fitted
route, no extra evidence or cross-client disclosure. Qwen3-8B Q4_K_M and
llama.cpp b13435 used the V4 path. [Native evidence](track-a-server-grammar.md)
covers A and B only. C and D use ordinary JSON strings and enums but
their actual template, grammar activation, emitted order, completion
tokens and cost remain unverified.

| Option | Ordered nonempty claim after key=answer | Mechanism and cost | Main limitation and confounding |
|---|---|---|---|
| A. V4 | value, sources=[Pn] | Direct copy then label, existing grammar and prompt | Free value can precede a mistaken citation. Existing support flags can be overconfident |
| B. Citation first | sources=[Pn], value | Same fields and messages, order-only grammar change. Synthetic median 85 completion tokens in both arms | Early position commitment can lock in a distractor. Order and family imbalance limit the 18→21 supported result. Missing stayed 1→1 |
| C. Passage and literal | passage=Pn, literal_span | Scalar enum then string, identical messages, one local occurrence scan, no schema text from evidence | Separates copying from release. Order, field cues, array removal and rejection policy change together. Repeats can cost completion |
| D. Qualification then extraction | passage=Pn, subject_quote, relation_quote, literal_span | Require two extra nonempty verbatim substrings of the same row before value, validate locally, discard both quotes | Longer completion, two more string rules and scans, more sensitive local output and truncation risk. Quotes can concern different facts |

A–C add zero message bytes over V4. D would need qualification instructions
and space for two copied phrases under the same cap. Any prompt growth
can displace evidence. All are single-pass designs. A future matched
comparison on N synthetic inputs costs 2N study calls per pair of arms,
4N for all four together, plus separately budgeted setup checks. The
historical pilot envelope was 200 study calls and six checks for **one**
arm across two layouts. There is no available allocation.

A left all four rows incomplete. B could change position on Q7/Q11 and
would still need suitable alternatives on Q6/Q8. C targets the same
choice plus the missing copy on Q11. It cannot supply an absent Q6
identifier, change Q7 overlap, or grant Q8 permission. D might focus
attention on Q6 subjects and Q7/Q8 relations. It cannot guarantee the
identifier, reconcile contradictions or rescue Q11 without a better
copy. For open QA, A/B permit unsupported synthesis, C favors short
extractive answers and D particularly penalizes paraphrases. None proves
the requested relation. No fifth design is needed to test this mechanism.

## What the prototype establishes

[Protocol 9ca496c](../TRACK_A_GENERATION_GROUNDING_PROTOCOL.md) preceded
[the adapter](../../../tests/generation_grounding.py) and
[scripted tests](../../../tests/test_generation_grounding.py). C is the
smallest of these new designs pairing a generation cue with an enforceable
local copy check. The schema constrains the position and field structure.
It cannot force the string to come from the named passage.

The sequential harness temporarily substitutes the schema and response
adapter inside one call to the original client. Capture the ranked
bindings before fitting, retain the exact prefix at schema construction,
compare the immutable snapshot on return and revalidate ownership.
Search only the named text. Count overlapping occurrences with eligible
edges. Reject ambiguity within one row. Repetition elsewhere cannot
supply or replace the citation. Translate a valid literal unchanged to
V4 value and the chosen position to a singleton sources list. The original
ordered validator, budgets, title replay, H4 and wire construction still
decide. A failed witness is a contract failure with no proposal or packet.
Mock receipts use the existing schema_invalid bucket, so they cannot
identify which structural check failed. No extra export is proposed.

Offsets would require agreement about bytes, code points, graphemes,
escaped JSON and the coordinate origin after packing. This design needs
none. Ingestion joins whitespace before the displayed chunk is checked.
The adapter performs no Unicode normalization or case repair.
Protect word edges, marks, joiners, attached signs and ordinary decimal
cuts. This is incomplete for graphemes, locale-specific numbers, hyphens,
units and names. Exact copying of many words also competes with the
unchanged disclosure and completion limits.

| Scripted probe | Observation |
|---|---|
| Unique exact surface or genuine empty | Identical downstream results and serialized packets where released. Protected title, missing identifier, paraphrase overlap failure and overlong copies stayed blocked |
| Two names separated by other words, changed case or spacing, dropped minus or decimal fraction | H4 released the scripted value. The new contract refused it |
| Same correct name twice in one row | Valid V4 packet lost. A full decomposed name ending in a combining mark before punctuation can also fail the conservative edge rule |
| Answer only on P3, cited P1 | Denied. A separate P3 proposal passes. No fallback |
| Same name on two rows with different roles | The wrong citation can still pass. A printer mistaken for an author, another subject's leader, ambiguous bank and superseded mass also passed |
| Invalid keys, order, flags, duplicate or stale binding, invalid or foreign position | No wire. Reordering valid rows after display also failed |
| Scripted 1,760 / 1,761 token boundary | Identical template inputs and retained prefixes for lengths 1–5, no generation when none fits |

For the five ASCII boundary examples HTTPX request sizes were 2,652–2,924
bytes in V4 and 2,604–2,876 in C (−48 each). Compact nonempty output
was 197 → 202 bytes, empty unchanged. Bytes do not predict token deltas.
The extra work is bounded by five row checks and substring searches on
one chunk. The test hooks assume sequential execution. No process isolation
or serving latency claim follows.

### Five-client accounting

The study tests use invented documents, CPU hashing retrieval, HTTP mocks,
synthetic cohort pins and a marked simulation manifest. They exercise the
production reservation, store, fitting, validation, voting, measurement,
export and verification code. Mock preflight uses one smoke and five
single-site responses. Neither preflight nor a synthetic receipt attests
a real backend or a new authorized runtime.

- Complete run verified 20 questions × two layouts × five sites at seed
  42, six checks, 200 distinct study calls, zero uncertain or unused.
  Both layouts withheld completion on the four injected error rows
  (malformed, failed copy, H4 and title guard). A valid empty row completed.
  A1 singletons withheld. A2 disagreement vetoed and two identical wrong
  votes from one page still won. Authorized wires were checked for site,
  query, local provenance, permission and H4. No tested private text or
  local handle appeared in receipt members.
- A fresh interruption at call 13 verified a nonfinal PENDING receipt,
  ten accounted calls, five reserved as uncertain, 185 unused and six
  completed checks. No resume. The rejected outputs never supplied empties.

## Validation and decision

Used `bash run run --offline --frozen --no-sync` throughout. The focused
selection passed 309 tests including 36 new checks. Full pytest passed
910 tests and 15 subtests with three dependency warnings. Mypy passed
152 files and a separate check of untyped bodies in the two new files.
Ruff's seven findings on the immutable V1 citation notebook matched the
starting tree exactly. All other lint checks, new-file formatting and
Git whitespace checks passed.

The production reader accepted all four final Architecture B receipts
privately. The V4 notebook remained
`351f0f83d5b39327eadefd303bba7de5300562fec6858ad533356274f635f0fe`
with all seven switches false. Verified the embedded patch digest and
applied it to an isolated export of `f01dfd4`. The reconstructed and
current `python scripts/track_a.py plan --arch-b` outputs matched byte
for byte, including both [original pins](../TRACK_A_GENERATION_GROUNDING_PROTOCOL.md).
No runtime, notebook, settings or experimental data changed.

**Recommended next decision** · Advance C only to a model-free check
of the pinned native server path. Require the new ordered grammar to
reach the sampler, mask invalid positions and preserve V4 prompt token
IDs at all five prefix lengths. That would test the server assumptions
before considering model behavior. No execution is authorized.
