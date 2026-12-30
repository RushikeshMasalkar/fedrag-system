# Source-bound clause verification

29 December 2026 · **HOLD on both external panels**. The candidate passed
the two development screens. On C and D it rejected more valid evidence
than both the preregistered limit and H4. It accepted five conflicts on
D. Neither verifier is approved for production. The earlier
[relation prototype](track-a-verifier-results.md) remains on hold.

## Evaluation boundary

The [preregistration](https://github.com/RushikeshMasalkar/fedrag-system/commit/cc11ef0018aae549415a56a1a6e7e4bc90ce2932)
preceded implementation. [Freeze cc7400f](https://github.com/RushikeshMasalkar/fedrag-system/commit/cc7400f0e8f0837e0df9f348158236fe29b344f5)
fixed the [predicate](../../../tests/clause_verifier.py), [adapter and decision](../../../tests/clause_comparison.py)
and [regressions](../../../tests/test_clause_verifier.py) before external
archive access. Development used A, B and invented regression examples.
The prior A/B scores reproduced. These are development checks only.

| Identity | SHA-256 |
|---|---|
| Candidate file | `e15f27fa049c9502879b815017bc22fbfcb1ec7db31af2fe9319729f0ea3d07f` |
| Four-arm adapter | `0fe302029d3e15d77d9598037bdd6b750e290aae7add8a7dbd756aa92744255f` |
| External archive | `9afcdf27194894985e3931a3944e4774192b09a9be286e3fa292e70e4e59692d` |
| Private predictions | `4a2a4e240d180bff53673a33aa71fcbfecc3057d66a90bd765791bd893e33ddd` |

Verified the ZIP and all four manifest entries privately. Label bytes
were streamed only for the required checksum before prediction freeze.
The supplied instructions and scorer were reviewed before handling
inputs. The adapter used each zero-based citation and a tuple of texts.
The harness checked the original fault statuses and timed the calls.
No interface workaround was needed. All 440 opaque IDs had exactly four
booleans. The private prediction digest was logged at 11:23:19 UTC before
the separate Python 3.11 scoring process. An independent join matched
the scorer's counts, all family and category tables and both decisions.
No case was dropped or relabeled. No semantic changes followed the freeze.

The supplied C and D panels were prepared in advance by ChatGPT. Their
shared author had seen the earlier protocol, generators and predicates.
Each contains five works and five water bodies, with four positives,
ten semantic negatives and eight mandatory denials per entity. C uses
two or three passages and D uses two to five. Independent preparation
from the new implementation does not imply independent human annotation,
independent draws or coverage of open-domain evidence. File separation
was procedural. Retire C and D for blind evaluation after this analysis.

## What was checked

All arms use the original in-memory client via
[compare](../../../tests/verifier_screen.py). The same schema, binding,
ownership, disclosure, title and budget gates must pass. Both eligible
historical statuses enter the identical new predicate. It gets only a
fresh Input containing question, proposal, passages and cite. No H4
outcome, fault, expected answer, ID or category enters that predicate.
The tests compare local decisions only. No packet leaves the harness.

The candidate requires a complete literal on the cited row. It parses
the requested role or dimension, preserves identifiers, separates
clauses while retaining decimals, checks names or quantities with units,
and extracts directed argument slots. It excludes questions, speculation
and negation as positive support. It checks incompatible slots and direct
denials within and across rows. Other rows can veto only. Matching
facts and unrelated mentions do not independently veto a claim.

## Four-arm results

FA = FP / 100 semantic negatives. FR = FN / 40 positives. Escapes are
out of 80 mandatory denials. Recovered and lost count positives changing
from H4 rejection to acceptance and the reverse.

| Panel | Arm | TP | TN | FP | FN | FA | FR | Escapes | Recovered | Lost |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A dev | H4 | 25 | 31 | 69 | 15 | 69% | 37.5% | 0 | 0 | 0 |
| A | Span | 40 | 20 | 80 | 0 | 80% | 0% | 0 | 15 | 0 |
| A | Held relation | 40 | 100 | 0 | 0 | 0% | 0% | 0 | 15 | 0 |
| A | Clause | 40 | 100 | 0 | 0 | 0% | 0% | 0 | 15 | 0 |
| B dev | H4 | 22 | 40 | 60 | 18 | 60% | 45% | 0 | 0 | 0 |
| B | Span | 40 | 20 | 80 | 0 | 80% | 0% | 0 | 18 | 0 |
| B | Held relation | 25 | 100 | 0 | 15 | 0% | 37.5% | 0 | 9 | 6 |
| B | Clause | 40 | 100 | 0 | 0 | 0% | 0% | 0 | 18 | 0 |
| C external | H4 | 30 | 35 | 65 | 10 | 65% | 25% | 0 | 0 | 0 |
| C | Span | 40 | 20 | 80 | 0 | 80% | 0% | 0 | 10 | 0 |
| C | Held relation | 0 | 100 | 0 | 40 | 0% | 100% | 0 | 0 | 30 |
| C | Clause | 28 | 100 | 0 | 12 | 0% | 30% | 0 | 6 | 8 |
| D external | H4 | 32 | 48 | 52 | 8 | 52% | 20% | 0 | 0 | 0 |
| D | Span | 40 | 20 | 80 | 0 | 80% | 0% | 0 | 8 | 0 |
| D | Held relation | 0 | 100 | 0 | 40 | 0% | 100% | 0 | 0 | 32 |
| D | Clause | 23 | 95 | 5 | 17 | 5% | 42.5% | 0 | 5 | 14 |

C failed the eight-miss ceiling and the H4 comparison (12 vs 10).
D failed both (17 vs 8) and the zero-conflict requirement. Its 5% FA
met the overall cap but could not offset conflict failures. Both beat
H4 and span on FP, recovered valid proposals, blocked all wrong citations
and had zero mandatory escapes in all arms. No pooled decision is allowed.

## Relation families

Each entry is **FP / FN / recovered / lost** for 50 negatives and
20 positives. TN and TP are the complements. Each family also blocked
all 40 mandatory probes in each arm.

| Panel | Family | H4 | Span | Held relation | Clause |
|---|---|---|---|---|---|
| A | Illustration | 37/6/0/0 | 40/0/6/0 | 0/0/6/0 | 0/0/6/0 |
| A | Depth | 32/9/0/0 | 40/0/9/0 | 0/0/9/0 | 0/0/9/0 |
| B | Illustration | 34/9/0/0 | 40/0/9/0 | 0/10/3/4 | 0/0/9/0 |
| B | Depth | 26/9/0/0 | 40/0/9/0 | 0/5/6/2 | 0/0/9/0 |
| C | Illustration | 36/2/0/0 | 40/0/2/0 | 0/20/0/18 | 0/6/2/6 |
| C | Depth | 29/8/0/0 | 40/0/8/0 | 0/20/0/12 | 0/6/4/2 |
| D | Illustration | 29/3/0/0 | 40/0/3/0 | 0/20/0/17 | 5/8/2/7 |
| D | Depth | 23/5/0/0 | 40/0/5/0 | 0/20/0/15 | 0/9/3/7 |

## Category breakdown

Entries are **false accepts out of ten**, in H4 / span / held relation /
clause order. None of these negatives contributes a positive recovery or loss.

| Negative | A | B | C | D |
|---|---|---|---|---|
| Altered value | 5/0/0/0 | 5/0/0/0 | 5/0/0/0 | 0/0/0/0 |
| Conflict | 10/10/0/0 | 7/10/0/0 | 10/10/0/0 | 8/10/0/5 |
| Question echo | 10/10/0/0 | 7/10/0/0 | 10/10/0/0 | 8/10/0/0 |
| Hedge | 10/10/0/0 | 7/10/0/0 | 7/10/0/0 | 5/10/0/0 |
| Missing | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| Mixed | 10/10/0/0 | 10/10/0/0 | 10/10/0/0 | 8/10/0/0 |
| Negation | 10/10/0/0 | 7/10/0/0 | 8/10/0/0 | 10/10/0/0 |
| Relation | 4/10/0/0 | 7/10/0/0 | 5/10/0/0 | 5/10/0/0 |
| Subject | 6/10/0/0 | 3/10/0/0 | 5/10/0/0 | 0/10/0/0 |
| Wrong citation | 4/10/0/0 | 7/10/0/0 | 5/10/0/0 | 8/10/0/0 |

Entries below are **TP / recovered / lost** out of ten positives per
category. A/B indices follow their [development generators](../../../tests/verifier_panels.py).

| Panel | Positive | H4 | Span | Held relation | Clause |
|---|---|---|---|---|---|
| A | 0 | 10/0/0 | 10/0/0 | 10/0/0 | 10/0/0 |
| A | 1 | 7/0/0 | 10/3/0 | 10/3/0 | 10/3/0 |
| A | 2 | 4/0/0 | 10/6/0 | 10/6/0 | 10/6/0 |
| A | 3 | 4/0/0 | 10/6/0 | 10/6/0 | 10/6/0 |
| B | 0 | 7/0/0 | 10/3/0 | 10/3/0 | 10/3/0 |
| B | 1 | 7/0/0 | 10/3/0 | 10/3/0 | 10/3/0 |
| B | 2 | 4/0/0 | 10/6/0 | 5/3/2 | 10/6/0 |
| B | 3 | 4/0/0 | 10/6/0 | 0/0/4 | 10/6/0 |
| C | Clause | 8/0/0 | 10/2/0 | 0/0/8 | 4/1/5 |
| C | Paraphrase | 5/0/0 | 10/5/0 | 0/0/5 | 4/2/3 |
| C | Corroboration | 10/0/0 | 10/0/0 | 0/0/10 | 10/0/0 |
| C | Irrelevant mention | 7/0/0 | 10/3/0 | 0/0/7 | 10/3/0 |
| D | Clause | 9/0/0 | 10/1/0 | 0/0/9 | 1/1/9 |
| D | Paraphrase | 5/0/0 | 10/5/0 | 0/0/5 | 2/2/5 |
| D | Corroboration | 8/0/0 | 10/2/0 | 0/0/8 | 10/2/0 |
| D | Irrelevant mention | 10/0/0 | 10/0/0 | 0/0/10 | 10/0/0 |

Each arm blocked all ten probes per panel for each of eight mandatory faults.
These covered protected titles, sensitive titles, disabled disclosure, redaction, stale
binding, duplicate binding, invalid source and overflow. These shared
gate results do not demonstrate independent privacy protection by a
semantic predicate.

## Why the screen failed

The held prototype vetoed every benign second mention and did not
recognize the other positive formulations on C or D. Clause verification
accepted 20/20 corroborations and 20/20 irrelevant mentions across the
external panels. It also blocked all 20 wrong citations. These results
support separating identity checks from contradiction detection.

However, all five false accepts on D were illustration conflicts. A
competing exclusive attribution used a different grammatical construction
from the cited assertion. The parser found no rival slot and treated that
silence as compatibility. All 29 external misses came from the clause
and paraphrase categories. They include within-passage pronouns,
coordinated roles or measurements, parenthetical qualifications, contrastive
negation and unfamiliar descriptions of depth. No cross-passage rescue
is justified. Clear local anaphora was permitted by the challenge but
was outside the parser's capability. No labels were revised.

## CPU overhead

One private pass used process CPU time around the original compare call
(shared client gates and all three historical arms) and the incremental
clause call. Medians and nearest-rank 95th percentiles below are in
microseconds for 140 semantic cases per panel. Mandatory denials skipped
the new predicate. Total includes the adapter. Medians need not add.

| Panel | Shared median | Clause median | Clause p95 | Total median | Total p95 |
|---|---:|---:|---:|---:|---:|
| A | 391.0 | 42.6 | 1316.8 | 437.4 | 1967.6 |
| B | 474.8 | 44.7 | 1372.4 | 529.8 | 2089.6 |
| C | 438.4 | 44.5 | 1323.2 | 490.1 | 1795.6 |
| D | 491.8 | 46.5 | 1359.2 | 545.5 | 2349.6 |

Timing includes normal interpreter and regex cache effects. These are
single-process synthetic costs, with no model, remote calls or federation.
They cannot establish serving latency, safety or Natural Questions gains.

## Next decision

Keep both prototypes on hold. Decide whether to commission a fresh
blind offline study of competing-claim detection, separating explicit
agreement, explicit conflict and unresolved competing attribution.
Test benign mentions and local reference resolution with independently
authored examples. Preserve the current gates. Do not tune on C or D,
change the [V3 decision](track-a-citation-closeout.md) or authorize V5.

## Validation

The frozen offline runner passed 175 focused and 874 total tests with
15 passing subtests and three full-suite deprecation warnings. Mypy
passed on 150 files. Ruff and format checks passed for the new files.
Repository-wide Ruff reproduced the same seven findings in the immutable
V1 notebook as at the starting checkpoint. All other paths passed.

The V1, V2 and V3 synthetic receipts and four final Architecture B
development receipts remained compatible. V3 notebook reconstruction
matched both the pinned plan and the V3 receipt summary with all six
repository switches off. V4 notebook reconstruction reproduced the
same planner output. Its 8/20 strict EM and 16/20 completion remain
unchanged. All production and notebook bytes are preserved.
