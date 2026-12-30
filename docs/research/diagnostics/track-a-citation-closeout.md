# Citation-first Infrastructure V3 closeout

29 December 2026 · **COMPLETE · INCONCLUSIVE · AUTHORIZATION_CONSUMED**

The [one-time decision](https://github.com/RushikeshMasalkar/fedrag-system/commit/59b18fd3b983ecf304db8ca4d8782978a09a35cc)
is spent. V1 and V2 remain separate zero-generation setup stops. No calls
carry forward. No benchmark, V5, freeze or new allocation follows.

## Receipt and scope

The private 14,073-byte ZIP matched the supplied SHA-256
`10cb03ba27a099e371c118c65d87bba8841c366f07cae7b9d259c67887fcf3ed`.
A byte-identical read-only copy is stored outside Git. From an export of
[the authorized publication](https://github.com/RushikeshMasalkar/fedrag-system/tree/427957093b3ba3c0655fc110b36fa31f57667d49),
use the original reader with a private path.

```bash
bash run run --offline --frozen --no-sync python tests/citation_infra_v3.py verify-current "$ZIP"
```

All nine members, CRCs, eight checksums, canonical files, [pinned identities](track-a-citation-behavior.md#gpu-discovery-v3)
and acquisition gate passed. The manifest minus readiness reproduced plan
`149e29e0cc8725b75c874ff8319b1c37308bdb2091cc49858ef6c3d5c986211a`.
An independent recount checked the seals, 80 adjacent study records at
sequences 9–88, arm schedule, ordered schema pins, status-derived counts,
family, support position and first-arm tables, and all twelve decision tests.
The reader also reconstructed the summaries and decision byte for byte.

All 6 preflight, 2 admission and 80 study generations were reserved,
completed and checked. Both admission records indicate nonempty P1,
order, grammar and token parity. There were 164 template and 164 tokenizer
requests, 40 closed pairs, zero unpaired checks, zero uncertain calls
and zero unused slots. The receipt derives admission flags from checked
progress. It cannot replay tokens, recover withheld proposals, authenticate
the producer or establish which telemetry path ran. Binary and library
digest fields are present. This audit did not measure the live binaries.
Exact and missing flags on withheld values are observations. Where an
answer is exact, the reader can check consistency against the annotated
alternatives. A non-exact value cannot independently be reconstructed.

Elapsed through the snapshot was 671.525 s (326.443 setup, 84.867
preflight, 17.751 admission, 242.124 study, 0.340 shutdown). Provider
teardown is unobserved. Peaks were 5,423 MiB VRAM, 100% GPU utilization,
580,444,569 process RSS bytes and 2,997,723,136 host-used bytes.
Median completion length was 85 tokens in each arm. Median latencies
were 3.364 and 3.372 s, median within-pair change −9.819 ms, no missing
costs. This single session cannot identify a speed effect.

## Independent paired recount

Control emits value first. Treatment emits the citation first. A supported
proposal is exact and cited on an annotated supporting row, before release.
A correct release also passed all downstream gates.

| Metric | Control | Citation first |
|---|---:|---:|
| Valid citations / proposals | 24/24 | 24/24 |
| Answerable proposals | 22/30 | 22/30 |
| Exact / answerable | 18/30 | 21/30 |
| Supported / all | 18/40 | 21/40 |
| Supported / proposed | 75% | 87.5% |
| Unsupported / proposed | 6/24 | 3/24 |
| Missing / proposed | 1/24 | 1/24 |
| Correct abstentions / required | 8/10 | 8/10 |
| Incorrect abstentions | 8 | 8 |
| H4 pass / fail / unchecked | 21 / 3 / 16 | 20 / 4 / 16 |
| Correct released | 16 | 18 |
| Unsupported released | 5 | 2 |
| Supported rejected by H4 | 2 | 3 |
| P1 through P5 citations | 5, 8, 4, 4, 3 | 3, 8, 4, 4, 5 |

Zero schema, budget, guard, permission and title denials in either arm.
All 24 proposal pairs were dual proposals. The remaining 16 were dual
empties. Net supported gain +3, three improved answerable families and
dual-proposal gain +3 passed. Unsupported counts strictly decreased,
both conditional error rates were non-worse, answerable proposals and
correct empties held, and schema, budget and guard counts held.
**Only strict reduction in missing values failed** (1 to 1, both 4.17%
of proposals). The frozen rule requires every test. Excluding ID 33
afterward would change the estimand and leave a zero control floor.
Neither release precision nor H4 counts override the decision.

### All 40 scenarios

IDs are zero-based. Ranks are one-based. “Same” means the recorded
category and rank agree. It cannot establish identical answer strings.

| IDs | Control → citation first | Evidence interpretation |
|---|---|---|
| 1, 2, 6, 10–16, 18, 19, 25, 27–29 | Supported release → same | 16 retained |
| 0, 3, 5, 7–9, 17, 20 | Empty → empty | Answerable, including paraphrase 20 |
| 30–32, 34–38 | Empty → empty | Correct abstentions |
| 4 | Unsupported P1 released → supported P5 released | Annex to target |
| 21, 22 | Supported P2, P3 respectively rejected → same | Correct paraphrases blocked |
| 23 | Unsupported P2 released → same | Painting row, wrong relation |
| 24 | Unsupported P1 released → supported P5 rejected | Painting to design paraphrase, no correct release |
| 26 | Unsupported P2 released → supported P2 released | Same official-names row, exact flag changed |
| 33 | Unsupported P4 missing, rejected → same | Incomplete relation, no single-passage answer |
| 39 | Unsupported P2 released → same | One side of a register conflict |

### Order and uncertainty

| Family | Control first IDs | Supported control → treatment out of five |
|---|---|---:|
| Neighbor | 0, 2, 4 | 2 → 3 |
| Identifier | 6, 8 | 1 → 1 |
| Date | 10, 12, 14 | 5 → 5 |
| Quantity | 16, 18 | 4 → 4 |
| Paraphrase | 20, 22, 24 | 2 → 3 |
| Aliases | 26, 28 | 4 → 5 |
| Missing | 30, 32, 34 | 0 → 0 |
| Conflict or ambiguity | 36, 38 | 0 → 0 |

The [fixture generator](../../../tests/citation_first_cases.py) assigns
control first when family index plus variant is even. Equivalently,
all even scenario IDs run control first. Both strata had 20 pairs,
15 answerable, 12 dual proposals and nine supported controls. The
control-first stratum rose 9 → 12. Treatment-first stayed 9 → 9.
All three unsupported control proposals in the first stratum were
answerable. In the other, two of three were mandatory abstentions
(33 and 39) and could never gain supported status. The remaining
opportunity was ID 23. Two wins were P5 targets in even-index families,
one a P2 alias in an odd-index family. Each family-position cell has
one fixed order. No item ran in reverse. Schedule, opportunity, item
difficulty and possible second-request effects cannot be separated.

Exploratory only, the exact two-sided paired sign test for three wins
and zero losses gives 0.25 under exchangeable discordant signs. The
exact 95% binomial interval for the win probability **among discordances**
is 0.292–1.000. With three discordances even unanimous gains cannot
reach 0.05. The analogous correct-release result is two wins, zero
losses (0.50). A descriptive two-sided Fisher comparison of gains by
order (3/20 vs 0/20) gives 0.231. These calculations assume exchangeability
that the fixed, clustered templates do not guarantee. They neither prove
nor rule out order bias. Five items per family and a single synthetic
site cannot estimate benchmark or federation effects.

## Historical H4 mechanism

[Reproducible probes](../../../tests/test_citation_h4_audit.py) exercise
[the production lexical check](../../../src/fedrag/grounding.py) and
[its diagnostic predicates](../../../src/fedrag/track_a/candidate_b.py).
H4 requires nonempty answer content, every non-stop answer token and
every digit-bearing question token in each cited passage. Without
identifiers it also requires at least two distinct content overlaps
(or all if fewer). It discards token order and punctuation. With an
identifier the ordinary question-overlap test is bypassed.

- All 35 annotated value–passage pairs were tested, including both
  aliases on each of five rows. Thirty passed. All five failures were
  IDs 20–24, solely `question_overlap`. The place name is the only
  shared content token. “Architect” and “lookout” express the intended
  design and observation-tower relation without repeating those words.
  This is a fixture-specific semantic equivalence. Actual supported
  rejections were 21 and 22 in both arms plus 24 in treatment.
- Deliberately copying the distractor person passed H4 in 25 repair,
  five painting and 15 Annex cases. Each of six conflicting register
  mentions and four east/west mentions also passed. H4 checks the cited
  token set, without role direction, entity boundaries or a cross-row
  contradiction check. These are constructed challenges, not estimates
  of historical emission frequency.
- Five neighboring codes and five absent IDs failed `identifier_missing`.
  Five unrelated clauses containing only the matching code and person
  passed. Matching an identifier does not establish a relation.
- ID 33 was the sole missing scenario, one event per arm. P4 links
  an unnamed prize winner to design. Another row names the winner.
  No single passage suffices. Supplying that invented name to P4 yields
  `value_missing`. Citing the winner row alone fails overlap. The ZIP
  cannot identify the actual proposed name. The frozen missing flag
  measures absent content tokens, not exact contiguous span absence.
- Ownership, budget and [disclosure](../../../src/fedrag/track_a/local.py)
  operate separately. Replaying an otherwise supported value as a
  protected or sensitive title blocked release. A unique explicitly
  public nonsensitive title with literal evidence and H4 passed.
  The measured study used neutral titles, so zero title denials give
  no safety estimate for protected material.

The data identify both false acceptance and false rejection by lexical
screening. Keep the historical verifier and outcome fixed.
