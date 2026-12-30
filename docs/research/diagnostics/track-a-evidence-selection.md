# Track A · Question-only evidence selection

28 December 2026 · **OPTION_B_REJECTED** · Offline synthetic study only

The rule helped when sufficient evidence matched the question literally
but sat deep in the ranking. It systematically displaced other sufficient
evidence. After fitting, 113 pairs gained the primary endpoint, while
54 pairs lost semantic availability. Five families lost semantic support
under every seed. That meets the [locked rejection criterion](../TRACK_A_EVIDENCE_SELECTION_PROTOCOL.md).
Retire this ordering and retain v4 as the immutable comparator.

## What was fixed

The [protocol](../TRACK_A_EVIDENCE_SELECTION_PROTOCOL.md) was committed at
`ca679e81413236c341fe326a387971ae3d289db4` before generating or scoring
the comparison. The generator and selector were frozen before scoring.
SHA-256 identities follow.

| Input | Digest |
|---|---|
| Protocol | `168788792cb31720c85454fb4c9e2739df8500f59c7a2cafed1d4cc4ed87dd22` |
| [Generator](../../../tests/selection_fixtures.py) | `af445e8e7320dd4429a2ef81944f44f6ca0e78d9ee856e11e8730bc34866baac` |
| [Selector](../../../tests/eligibility_order.py) | `5020036a6a0f7cca1db65ca5d7db2d14aeb60d82efc78f09344d66fab899eded` |
| V4 source | `429cd869df14b8b294439250373e0a9b8a2f91ae4a12a0792f505a904aecb5ba` |
| V4 specification | `295a94007865b68520f2a13a7c574d69e23e435f8eb3564d060100536adf004c` |

For a question and each ordered local text use sets of production
`schema.words()` tokens. Let I contain query tokens matching `\d` anywhere.
Let C contain the remaining query terms after removing the exact H4 stop
set in the protocol. For a passage token set P the sole predicate is

```text
E(P) = [I ⊆ P]                   if |I| > 0
       [|C ∩ P| ≥ min(2, |C|)]   otherwise
```

Control takes the original first five. `question-eligibility-order.v1`
concatenates the eligible positions in rank order and the remaining
positions in rank order, then takes five. Both use fewer when necessary.
Uniform eligibility preserves the entire order, including the zero-content
case where all rows qualify. No answer, proposed value or relation check
enters selection. The question-side predicate alone cannot verify a claim.

### Boundary and invariants

[Retrieval](../../../src/fedrag/retrieval.py) produces a fused ranking.
[Study](../../../src/fedrag/track_a/study.py) retains up to ten per client in
`index_site`. The hypothetical boundary is inside
[local.infer](../../../src/fedrag/track_a/local.py) immediately before
`ranked[:5]`. The test harness supplies invented rankings at this point.
It keeps the raw tuple and returns separate indices. The selector sees
only one question and one ordered tuple of texts. Each arm uses the same
local resolver, [v4 prompt and aliases](../../../src/fedrag/track_a/arch_b.py)
and [whole-prefix fitter](../../../src/fedrag/grounding.py). An in-memory
transport implements only template and token counting. It joins roles
and contents with newlines and counts `\w+|[^\w\s]` matches on the rendered
request. The 2,048 context reserves 256 completion and 32 safety tokens.

The comparison ends at fitting. No inference, votes, experimental receipts
or diagnostic exports are created. Separate [invariant tests](../../../tests/test_track_a_selection.py)
exercise local bindings, truncated aliases, foreign handles, privacy checks,
H4 parity on all 6,000 texts with a known present value, stable ties, short
lists, duplicates, and a row too long to fit. Changing gold, page and
support annotations, swapping owner labels or changing the other client's
texts leaves each unchanged local input's order and cost intact.

**Integration limitation.** V4 scoring uses raw retrieval ranks.
[Diagnostics](../../../src/fedrag/track_a/diagnostics.py) infer visibility
from rank within the provided count and constrain reference versus cited
positions. A promoted rank-eight row can be displayed first. Those
assumptions would break. This simulation tracks membership explicitly
without overwriting raw ranks or altering historical receipt checks.

## Constructed population

Twenty equally weighted families × seeds 17, 43 and 89 × five variants
give 300 distinct paired scenarios, 600 owner lists and ten rows per list.
There are 300 target subjects and 292 distinct query strings. Nine sparse
cases deliberately reuse the underspecified “Who?” with different contexts.
Both original top tens contain a sufficient fact in 231 pairs, only one
does in 15, and neither does in 54. The mix balances family counts,
with unequal prevalence of support. There was no sampling from a benchmark.

Each variant changes the entity type, wording and placement. Seeded
variation covers names, backgrounds, ranks and lengths. A row is sufficient
only if its annotated subject, relation and object equal the latent target.
Synonyms and equivalent date forms can qualify. A repair is a different
relation from design. A partial identifier, nearby entity, question echo
or two individually incomplete facts cannot qualify through pooled terms.
Duplicate copies keep their original indices and share a page label.
Explicit distractor and protected flags are separate from the lexical test.
Scoring starts after both owners and arms have been fitted.

The [full before/after tables](track-a-selection-tables.md) give every
family, seed and intersection. Variants share templates, subject patterns,
repeated distractors and deliberately padded lengths. The mock tokenizer
can price punctuation and JSON escapes differently from a model tokenizer.
No live retrieval distribution, generation behavior, causal effect on
completion, or independent-sample uncertainty estimate follows.

## Paired transitions

Each owner needs one sufficient row for semantic availability, one
eligible row for lexical availability, and one **same** row satisfying
both for joint availability. A pair succeeds when both owners succeed.
The primary is the mean over all 300 pairs of the product of the two
owner indicators for joint availability after fitting.

| Stage and endpoint | Control | Treatment | Both | Lost | Gained | Neither |
|---|---:|---:|---:|---:|---:|---:|
| Before · semantic | 129 | 192 | 90 | 39 | 102 | 69 |
| Before · lexical | 177 | 285 | 177 | 0 | 108 | 15 |
| Before · joint | 51 | 162 | 51 | 0 | 111 | 138 |
| Fitted · semantic | 127 | 177 | 73 | 54 | 104 | 69 |
| Fitted · lexical | 177 | 285 | 177 | 0 | 108 | 15 |
| **Fitted · joint** | **49 (16.3%)** | **162 (54.0%)** | **49** | **0** | **113** | **138** |

**Why zero primary losses can mislead.** For an already eligible row,
the reordered prefix ending there is a subsequence of its original
prefix. Only ineligible predecessors can disappear. Under this mock
counter each P1–P5 label costs the same and removing a row reduces cost.
A previously fitted eligible fact therefore stays fitted. This structural
advantage protects the primary even when an equally sufficient paraphrase
fails the lexical condition and disappears. The decoys alone cannot earn
joint credit. Gains occurred in ten families, including deep identifiers,
deep facts and different owner ranks.

| Per-owner or row measure | Before control | Before treatment | Fitted control | Fitted treatment |
|---|---:|---:|---:|---:|
| Owners with semantic support / 600 | 282 | 406 | 279 | 376 |
| Owners with lexical eligibility / 600 | 354 | 570 | 354 | 570 |
| Owners with joint availability / 600 | 126 | 339 | 123 | 339 |
| All identifiers together / 150 applicable owners | 30 | 120 | 30 | 120 |
| Same condition on both sides / 75 applicable pairs | 15 | 60 | 15 | 60 |
| Sufficient rows | 294 | 438 | 291 | 408 |
| Distinct supporting pages summed by owner | 282 | 426 | 279 | 396 |
| Distinct supporting pages summed by pair, union | 153 | 226 | 152 | 211 |
| Repeated page slots beyond first per owner | 42 | 102 | 42 | 102 |
| Marked distractors | 399 | 757 | 399 | 757 |
| Wrong relations | 174 | 420 | 174 | 420 |
| Protected rows | 30 | 60 | 30 | 60 |
| First sufficient rank 1 / 2 / 3 / 4 / 5 / absent | 40/24/30/75/113/318 | 180/147/16/13/50/194 | 40/24/30/75/110/321 | 180/147/16/13/20/224 |
| Display slots | 3,000 | 3,000 | 2,994 | 2,963 |
| Prefixes of length 4 / 5 | 0/600 | 0/600 | 6/594 | 37/563 |
| Total mock prompt tokens | 303,643 | 311,816 | 301,775 | 301,191 |
| Maximum prompt | 1,847 | 1,942 | 1,760 | 1,760 |

## Displacement and regressions

Count row entries and exits by original position within a client. Before
fitting, 237 useful rows entered and 93 left. After fitting, 240 entered
and 123 left. Of 600 owners, 198 gained semantic support, 101 lost it,
178 kept it and 123 lacked it in both arms. Among owners retaining support,
first support moved later in 68 before fitting and 38 after fitting.
The latter comprise 21 paraphrase and 17 date cases. Local supporting
page identities lost totalled 81 before and 111 after fitting.

| Family with displacement | Fitted useful exits | Owners losing all support | Pairs losing support by seed 17 / 43 / 89 | Mechanism |
|---|---:|---:|---:|---|
| 6 Paraphrase | 9 | 9 | 3 / 1 / 3 | Subject synonyms miss the overlap threshold |
| 7 Repetition | 30 | 18 | 3 / 3 / 3 | Echo pushes out a paraphrase, sometimes a second fact survives |
| 8 Wrong relation | 30 | 24 | 4 / 4 / 4 | Repair and question echo outrank design expressed indirectly |
| 11 Duplicate page | 18 | 18 | 3 / 3 / 3 | Repeated maintenance passages occupy multiple positions |
| 17 Long promotion | 30 | 30 | 5 / 5 / 5 | Fitting drops the short useful row after promotion |
| 19 Unicode dates | 6 | 2 | 1 / 0 / 1 | Equivalent written dates lack the exact numeric tokens |

The two isolated date losses occurred on side 0 at seed 17 variant 4
and seed 89 variant 2. Variants and sides start at zero. Neither protected
family (5 or 18) lost a sufficient row. All 30 duplicate-family lists
increased repeated slots. No other family displaced sufficient rows.

In both stages 363 distractors entered and 166 retained distractors
moved earlier. Wrong relations account for 246 entries and 73 moves.
The 15 split-fact pairs and 15 no-support pairs all had lexical eligibility
on both sides in both arms without joint support. Lexical availability
rose while semantic availability fell for 53 owners and 30 pairs before
fitting, then 83 owners and 45 pairs after fitting. The other nine lost
pairs already had lexical matches from duplicate-page distractors.

**Packing cost.** Treatment used more / equal / fewer tokens in
301 / 159 / 140 lists before fitting (delta −31 to +242), then
271 / 156 / 173 (−180 to +69). The net changed from +8,173 to −584.
Fitting removed six control rows including three eligible facts in family
16 at (seed, variant, side) (43,1,1), (43,2,0), (89,3,0).
Treatment lost 37 rows including 30 sufficient but ineligible rows in
family 17. All 30 long promotions and one near-limit case (43,2,1) made
the fitted prefix shorter than control. None made it longer. Lower fitted
cost can reflect lost evidence.

**Privacy.** All 30 family 18 lists gained another protected row and 24
retained protected rows moved earlier. These are exposure opportunities
at a hypothetical shared generator. A title flag is a stress annotation,
not a measured disclosure. Separate scripted proposals using real local
checks blocked a private title and a sensitive title marked public in
both orders. No permission, H4 or release policy changed. The test
harness shares one process and can see both lists during scoring.
It establishes neither process isolation nor privacy under live generation.

## Applicability to the four incomplete v4 questions

[Published history](../TRACK_A_RESULTS.md#recurring-a2-incompleteness)
summarizes v4 strict A2 at 8/20 EM, 16/20 completion, coverage 11/20,
selective EM 8/11, owner Recall@5 40/40 and evidence quorum 18/20.
There were five ordinary H4 rejections, three guard statuses, zero budget
failures and zero reported privacy violations. Page recall does not
establish single-passage sufficiency.

| Question | What the receipt establishes | What ordering could change and what would remain |
|---|---|---|
| Q6 | Both public-title replays failed secondary identifier verification at P1. Neither proposal matched a reference. | A row containing all identifiers might move up if present. Correct value, relation, permission and replay verification must still coincide. |
| Q7 | Both P3 proposals matched a reference locally and contained the span but failed question overlap. | An alternative with enough overlap and the full value would have to exist and be chosen. The first reference hit at P1 cannot establish that. |
| Q8 | Site 2 failed overlap at P1. Site 3 remained title-blocked. Neither had local EM. | Better overlap on one side cannot clear the other site's denial. Both need usable, independently releasable evidence and suitable generation. |
| Q11 | Both P3 proposals matched a reference locally but failed the cited-value check. A reference match was already displayed at P4. | The rule sees no proposed value. It may leave P3 ahead of P4. The reference match does not establish support for the exact proposal, and the generator may still cite incorrectly. |

For each question an alternative may be absent, may be a decoy, or may
introduce new protected content. The historical records cannot identify
the full alternatives, their semantics or counterfactual generation and
agreement. No recovery is claimed. V4 remains a development failure
against **≥9/20 strict A2 EM and ≥19/20 completion**. All seven prior
authorizations are consumed. No new runtime, approval, freeze or formal
evaluation follows.

## Reproduction

Run the [test-only harness](../../../tests/selection_study.py) from the
repository root. The default regenerates the linked tables. Totals are
before then after fitting. The ledger lists all 1,200 stage-by-owner
comparisons including every isolated cost, rank, support, protection and
duplicate regression. A missing transition key means zero and first rank
zero indicates absence. These outputs contain only synthetic counts and
case coordinates.

```bash
bash run run --offline --frozen --no-sync python tests/selection_study.py
bash run run --offline --frozen --no-sync python tests/selection_study.py --totals
bash run run --offline --frozen --no-sync python tests/selection_study.py --ledger
```
