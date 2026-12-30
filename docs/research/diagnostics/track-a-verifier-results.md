# Offline evidence verification results

29 December 2026 · **HOLD**. Keep production H4 unchanged. The relation
prototype missed 15 of 40 positives in the second panel. Its 37.5% false
rejection rate exceeds the 20% ceiling. No production V5 or run follows.

The [protocol](track-a-verifier-protocol.md) was committed at
[129115f](https://github.com/RushikeshMasalkar/fedrag-system/commit/129115f2d72dc72b3a914f855a410ef5ba8e1c35)
before implementation. Both [generators](../../../tests/verifier_panels.py),
the [test-only predicates](../../../tests/verifier_screen.py) and
[scoring harness](../../../tests/test_verifier_feasibility.py) were fixed
at [75f7ca0](https://github.com/RushikeshMasalkar/fedrag-system/commit/75f7ca0ea4bed2bd484c820de00490e92f52b621)
before scores. Neither candidate was tuned after scoring. Reproduce with

```bash
bash run run --offline --frozen --no-sync python tests/test_verifier_feasibility.py
```

## Methods and denominators

All 440 challenges use fresh invented inputs. No receipt, benchmark
example or original study fixture enters the comparison. The same
in-memory client first resolves the one proposed label through the
V4 adapter. All arms require the historical ownership, disclosure,
title, permission and budget checks. The test compares hypothetical
decisions on eligible proposals, including historical H4 rejections.
No candidate can emit or modify a packet. No reference, case ID or
category enters a predicate. The production guard runs before scoring.

Panel A varies one local condition at a time. Panel B uses a separate
seeded generator, disjoint subjects, different constructions and varied
citation positions. These templates share the same designer and task
families. The second panel is a sensitivity check, not an independent
human evaluation. Four positives and ten semantic negatives per entity
give 40 positives and 100 negatives per panel. Eight mandatory denials
per entity are counted separately. Both panels must pass individually.

| Panel | Verifier | TP | FN | FP | TN | False acceptance | False rejection |
|---|---|---:|---:|---:|---:|---:|---:|
| A | H4 | 25 | 15 | 69 | 31 | 69% | 37.5% |
| A | Bound literal span | 40 | 0 | 80 | 20 | 80% | 0% |
| A | Relation | 40 | 0 | 0 | 100 | 0% | 0% |
| B | H4 | 22 | 18 | 60 | 40 | 60% | 45% |
| B | Bound literal span | 40 | 0 | 80 | 20 | 80% | 0% |
| B | Relation | 25 | 15 | 0 | 100 | 0% | 37.5% |

Across both panels, H4 accepted 129/200 negatives and rejected 33/80
positives. Span accepted 160/200 and rejected 0/80. Relation accepted
0/200 and rejected 15/80. Pooling would hide the failed second panel.
Every arm blocked 160/160 mandatory controls. These shared safety
checks covered 20 each of protected titles, sensitive public titles,
sharing disabled, redaction, stale binding, duplicate binding, invalid
source and overlength answer. The invalid source was outside the shown
prefix. This demonstrates the tested guard behavior only.

## Failure analysis

Each family has 50 negatives and 20 positives per panel. Entries are
false accepts / false rejects, expressed as counts.

| Panel | Family | H4 | Span | Relation |
|---|---|---:|---:|---:|
| A | Illustration | 37 / 6 | 40 / 0 | 0 / 0 |
| A | Depth | 32 / 9 | 40 / 0 | 0 / 0 |
| B | Illustration | 34 / 9 | 40 / 0 | 0 / 10 |
| B | Depth | 26 / 9 | 40 / 0 | 0 / 5 |

| Semantic negative, 20 each | H4 accepts | Span accepts | Relation accepts |
|---|---:|---:|---:|
| Wrong relation | 11 | 20 | 0 |
| Subject or identifier mismatch | 9 | 20 | 0 |
| Negation | 17 | 20 | 0 |
| Hedging | 17 | 20 | 0 |
| Question echo | 17 | 20 | 0 |
| Altered or fragmented value | 10 | 0 | 0 |
| Missing value | 0 | 0 | 0 |
| Wrong citation despite another supporting row | 11 | 20 | 0 |
| Conflict | 17 | 20 | 0 |
| Mixed clauses or reversed roles | 20 | 20 | 0 |

The span check preserves punctuation and boundaries, yet a copied
value can name the wrong person or measure. The relation check also
requires a complete affirmative sentence, exact subject and typed
answer. It treats any second mention of the target as a veto. That
blocks the tested conflicts but can also suppress benign corroboration
and can miss references by pronoun. These limitations were not estimated.

Relative to H4, the relation arm recovered 15 valid proposals and lost
none on A. It recovered nine and lost six on B. Five instances each of
“provided the illustrations for”, “illustrations … were drawn by” and
“from surface to bottom” fell outside its patterns. The grid's perfect
result reflects shared sentence shapes. Zero observed false accepts
cannot establish general safety. The adversarial class mix, repeated
templates, small domain and shared authorship preclude extrapolation
to Natural Questions, five clients or production error rates.

## Recommended decision

Keep both prototypes out of production. The next offline design to
consider is a source-bound relation verifier that separates clause
parsing from subject, role, polarity, typed value and conflict checks.
Other rows may only veto. Preserve privacy, ownership and disclosure
as hard prerequisites. Test benign restatements alongside contradictions
and independently authored, previously unseen phrasing. Retain separate
error ceilings per panel. Do not add exceptions for these missed strings
or change the [official V3 outcome](track-a-citation-closeout.md).

## Validation

The frozen offline runner passed 111 focused and 810 total tests,
with 15 passing subtests and three deprecation warnings in the full
suite. Mypy passed on 147 files. Ruff passed for the four added Python
files and across the repository excluding the frozen V1 notebook.
Unfiltered Ruff still reported exactly the original seven findings there.
No suppression or historical edit was made. Git whitespace checks passed.

The original V3 reader, current reader and notebook reconstruction
returned identical receipt summaries. The six notebook defaults remain
off. The V1 and V2 synthetic receipts and all four final Architecture B
development receipts passed their compatibility checks. Reconstructing
the V4 notebook reproduced specification
`295a94007865b68520f2a13a7c574d69e23e435f8eb3564d060100536adf004c`.
Its measured strict A2 result remains 8/20 EM and 16/20 complete.

## Subsequent investigation

The separate [clause-level evaluation](track-a-clause-results.md) used
A and B for development only. The prior relation arm and this HOLD
decision are unchanged. The new candidate also failed external review.
