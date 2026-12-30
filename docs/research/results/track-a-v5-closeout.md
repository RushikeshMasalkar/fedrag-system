# Final Architecture B development comparison

30 December 2026 · **DEVELOPMENT_FAIL · AUTHORIZATION_CONSUMED**

V5 lost five strict A2 hits and gained none against V4. Four previously
correct questions lost a required packet. One still received two agreeing
votes but missed exact match. The only newly complete A2 question was
answered incorrectly. Both primary thresholds failed. Architecture
optimization is permanently closed for this cycle.

[Final baseline](../FEDRAG_BASELINE_FINAL.md) · [Frozen comparison](../TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md) · [Consumed authorization](../baseline/track-a-v5-authorization.md) · [V4 record](../TRACK_A_RESULTS.md#v4-p2-pilot-closeout)

## Receipt verification

| Verified input | V4 control | V5 final candidate |
|---|---|---|
| Runtime commit | `4cacb553cae7da943c6453c2423a2e17022443ee` | `8222533b0a857936572ac9afa2546dc83850ba76` |
| Specification | `295a94007865b68520f2a13a7c574d69e23e435f8eb3564d060100536adf004c` | `0b3d134ee2b58a7c4661bf4776f6623fb0d1101933335cfeed66f862dabfd969` |
| Private ZIP bytes | 40,876 | 41,011 |
| Private ZIP SHA-256 | `52825815e04160cb89bc665c21d788a44e2e201f660ad9ae4c623bbe4af2a48b` | `f09ac82231987f969723735787d3c5b79a4b95e8781043ccff161f739e215367` |

Matched the original archives by digest, retained byte-identical read-only
copies outside Git and verified each separately. The pinned notebook
patches were applied to their historical bases without running cells.
The production readers and independent ZIP checks verified the exact
specification, cohort, both
assignment seals, diagnostics ON, final flag, 21 unique members, CRCs,
20 member hashes, tables, accounting and decision. The V5 worker also
verified the archive against the authorized plan. Candidate identities
differed only in the specification. Backend binary, libraries, encoder
weights, model pins, machine protocol, prompt and scoring code matched.

Independently joined checkpoint rows, clients and policy CSVs by layout,
seed 42, zero-based question and site. Each archive had 200 unique client
rows and 120 policy rows. Recounted packet presence, explicit empties,
vote groups, two-site agreement, represented pages, strict decisions and
policy totals. The vote correctness field counts matching votes in a group.
Every group here was unanimous on local EM. Gold strings were unavailable,
so this recount checks recorded scores and consistency without rescoring
private text. No historical state was merged, imported or resumed.

## Strict A2 first

All deltas are V5 minus V4. EM, completion, coverage and mean token F1
use all 20 questions. Selective EM uses only answered questions.

| Strict endpoint | A2 V4 | A2 V5 | A2 change | A1 V4 | A1 V5 | A1 change |
|---|---:|---:|---:|---:|---:|---:|
| EM | 8/20 | 3/20 | −25 pp | 0/20 | 0/20 | 0 pp |
| Complete | 16/20 | 13/20 | −15 pp | 17/20 | 14/20 | −15 pp |
| Coverage | 11/20 | 8/20 | −15 pp | 0/20 | 0/20 | 0 pp |
| Selective EM | 8/11 | 3/8 | −35.23 pp | Undefined | Undefined | Undefined |
| Mean F1 | 0.4667 | 0.2167 | −0.2500 | 0 | 0 | 0 |
| Answered without EM | 3 | 5 | +2 | 0 | 0 | 0 |
| All empty / insufficient votes | 5 / 0 | 5 / 0 | 0 / 0 | 6 / 11 | 6 / 8 | 0 / −3 |
| Conflicts | 0 | 0 | 0 | 0 | 0 | 0 |

The A2 thresholds were ≥9 EM and ≥19 complete. V5 fell six questions
short of each. Both receipts passed the other recorded checks for real
execution, accounting, preflight, separation, privacy, leakage, integrity
and budget. The A2 nonowner proposal target was met separately at 0/60
in both. Secondary majority replay matched strict. Supermajority retained
the same completion counts but answered nothing in either layout or run.

| Paired endpoint | Gained | Lost | Stable positive | Stable negative |
|---|---:|---:|---:|---:|
| A2 EM | 0 | 5 | 3 | 12 |
| A2 complete | 1 | 4 | 12 | 3 |
| A1 EM | 0 | 0 | 0 | 20 |
| A1 complete | 0 | 3 | 14 | 3 |

Stable negative for EM includes abstentions and incomplete questions.
Resampling the 20 paired question indices with replacement 5,000 times
(NumPy default RNG, seed 73021) gave descriptive 95% percentile ranges
of −45 to −5 percentage points for A2 EM, −35 to +5 for A2 completion
and −30 to 0 for A1 completion. The same small development set informed
multiple interventions. These ranges describe within-cohort variability.
They do not establish generalization or a causal effect of any one change.

## Matched question and site outcomes

The table covers every owner route. Site numbers are zero-based. Each
arrow compares V4 with V5. A single status means both runs agreed on that
status. All remaining sites returned explicit empty packets in both runs.
A released hit or miss refers to local EM. In these two runs A1 never supplied
the second vote required for a strict answer.

| Q | A2 sites | A2 local outcomes | A2 strict outcome | A1 site | A1 local outcome |
|---:|---|---|---|---:|---|
| 0 | 0, 4 | Two misses | Wrong | 4 | Miss |
| 1 | 2, 3 | Empty | Empty | 2 | Empty |
| 2 | 0, 4 | Two hits | Correct | 4 | Hit |
| 3 | 0, 1 | Empty | Empty | 0 | Empty |
| 4 | 1, 2 | Two hits → two misses | Correct → wrong | 1 | Hit → miss |
| 5 | 2, 3 | Empty | Empty | 2 | Empty |
| 6 | 3, 4 | Title H4 | Incomplete | 3 | Title H4 |
| 7 | 2, 3 | Overlap H4 | Incomplete | 2 | Overlap H4 |
| 8 | 2, 3 | Site 2 overlap H4, site 3 title block → overlap H4 | Incomplete | 2 | Title block → overlap H4 |
| 9 | 3, 4 | Two hits → two schema rejections | Correct → incomplete | 3 | Hit → schema rejection |
| 10 | 0, 1 | Two hits → two schema rejections | Correct → incomplete | 0 | Hit → schema rejection |
| 11 | 2, 3 | Missing value H4 → two misses | Incomplete → wrong | 2 | Empty |
| 12 | 0, 1 | Two misses | Wrong | 0 | Miss |
| 13 | 2, 3 | Two misses | Wrong | 1 | Miss |
| 14 | 3, 4 | Two hits | Correct | 3 | Hit |
| 15 | 0, 1 | Site 0 hit → schema rejection, site 1 hit | Correct → incomplete | 0 | Hit |
| 16 | 0, 4 | Empty | Empty | 4 | Empty |
| 17 | 0, 4 | Two hits → two schema rejections | Correct → incomplete | 4 | Hit → schema rejection |
| 18 | 0, 1 | Empty | Empty | 0 | Empty |
| 19 | 3, 4 | Two hits | Correct | 3 | Hit |

A2 retained Q2, Q14 and Q19. Each strict answer used two distinct sites
agreeing on **one underlying page**. There were 11 → 8 such groups, with
8 → 3 correct and 3 → 5 incorrect. V5 also had one correct singleton at
Q15, where the missing packet prevented a decision. A1 had 11 → 8
singletons on one page each, 8 → 4 correct and 3 → 4 incorrect. All A1
released votes ended in insufficient support. A1 Q6–8 remained incomplete
and Q9, Q10 and Q17 became incomplete. No A1 question regained completion.

- **Q4** kept P2 at both owners in A2 and the sole A1 owner. P2 was also
  the first reference-bearing position. Local EM changed from one to zero
  throughout. A position match cannot establish that the right value was
  selected.
- **Q9, Q10, Q15 and Q17** account for all seven A2 schema rejections.
  Every affected route previously released a correct vote. A1 had three
  analogous losses. All ten V5 routes ended with a normal stop and no
  packet. The approved trace records `schema_invalid` before a checked
  proposal. Malformed structure, a bad binding, an absent literal and
  multiple eligible occurrences cannot be separated. The literal-specific
  failure count is unknown.
- **Q11** kept the first A2 reference at rank 4. Both owners previously
  proposed EM hits at P3 that failed `value_missing`. Both now cited P1,
  passed the span and H4 checks and agreed on an EM miss. Completion
  recovered without a correct answer. A1 stayed empty with rank 6 outside
  the displayed prefix.
- **Q6** moved from P1 to P4 and still failed `identifier_missing` inside
  title replay. **Q7** kept P3 and local EM hits but failed
  `question_overlap`. **Q8** kept P1. The former title blocks at A2 site 3
  and A1 site 2 became ordinary overlap failures. All three V5 owner
  proposals at Q8 matched a reference by EM and none passed H4.
- **Q14** retained hits despite moving from P1 to P2. Q15's surviving
  A2 vote and its A1 vote made the same move. Q0, Q12 and Q13 retained
  wrong agreement. No cross-run answer identity can be inferred from
  anonymous vote groups.

## Retrieval, release and failure accounting

Each column covers 100 routes. An owner holds the designated page. A
reference hit requires a normalized reference span on that page. The
citation proxy additionally requires local EM and normalized support for
the proposal in the cited evidence.

| Observation | A2 V4 | A2 V5 | A1 V4 | A1 V5 |
|---|---:|---:|---:|---:|
| Owner page Recall@5 | 40/40 | 40/40 | 20/20 | 20/20 |
| First reference in top ten / displayed | 36 / 36 | 36 / 36 | 18 / 17 | 18 / 17 |
| Five / four passages displayed | 100 / 0 | 100 / 0 | 99 / 1 | 99 / 1 |
| Nonowner proposals | 0/60 | 0/60 | 0/80 | 0/80 |
| Parsed proposals / explicit empties | 30 / 70 | 23 / 70 | 14 / 86 | 11 / 86 |
| Schema failures | 0 | 7 | 0 | 3 |
| Valid / invalid / unchecked citations | 30 / 0 / 70 | 23 / 0 / 77 | 14 / 0 / 86 | 11 / 0 / 89 |
| Cited P1 / P2 / P3 / P4 / P5 | 18 / 4 / 8 / 0 / 0 | 10 / 7 / 4 / 2 / 0 | 9 / 2 / 3 / 0 / 0 | 4 / 4 / 2 / 1 / 0 |
| Matches first reference rank / valid | 20/30 | 10/23 | 10/14 | 5/11 |
| Missing normalized span / checked | 3/30 | 0/23 | 1/14 | 0/11 |
| Local EM / citation proxy hits | 20 / 18 | 11 / 11 | 9 / 9 | 6 / 6 |
| Ordinary H4 failures / checked | 5/27 | 4/21 | 1/12 | 2/10 |
| Question overlap / missing value | 3 / 2 | 4 / 0 | 1 / 0 | 2 / 0 |
| Guard status / unresolved title / secondary H4 | 3 / 1 / 2 | 2 / 0 / 2 | 2 / 1 / 1 | 1 / 0 / 1 |
| Successful title replays | 4 | 2 | 2 | 1 |
| Released votes / complete packets including empties | 22 / 92 | 17 / 87 | 11 / 97 | 8 / 94 |

All 200 paired routes retained owner status, page rank, depth, first
reference rank, displayed reference visibility, prefix size and prompt
token count. All owners ranked the page first. Only A1 Q2 site 2 fitted
four passages. Q16 and Q18 lacked reference hits through ten. Matching
counts do not demonstrate identical text. All generations stopped
normally. No context, transport or answer-budget failures were recorded.

Among paired A2 routes, 15 kept a released vote, seven lost one to
schema rejection and two changed from H4 rejection to a release. Three
kept ordinary H4 rejection, two kept guard status and one changed from
guard status to H4 rejection. A1 retained eight votes, lost three to
schema rejection, retained one guard and one H4 rejection and moved one
guard rejection to H4. All 70 A2 and 86 A1 explicit empties were paired.
There were no missing roster entries or newly empty routes.

Of 23 A2 proposals checked in both arms, 20 retained normalized span
support and three gained it. Seven other previously supported proposals
had no V5 check. A1 had ten retained, one gained and three unavailable.
The refusals removed seven A2 and
three A1 routes with V4 citation proxy hits. The other paired routes
included two gains and two losses of this proxy in A2, one gain and one
loss in A1. Checking only survivors hides the cost of earlier rejection. Unchecked
citations include empties and schema failures. Invalid citations among
checked proposals were zero. Invalid binding among early failures is
unobservable. None of these proxies measures semantic entailment.

Counting each proposal once, including secondary-only title checks,
A2 H4 failures were 7/29 → 6/23 and A1 failures were 2/13 → 3/11.
Successful title replays also passed ordinary H4. Unresolved protection
prevented one H4 check per layout in V4. No privacy violations or leaks
were recorded. The production A2 primary attribution changed from six
generation, three verification, two retrieval and one privacy miss to
eight generation, four technical, three verification and two retrieval
misses. These labels apply precedence to questions and cannot identify
semantic causes. A1 has no production primary attribution.

## Cost and accounting

| Matched measure | A2 V4 | A2 V5 | Change | A1 V4 | A1 V5 | Change |
|---|---:|---:|---:|---:|---:|---:|
| Study calls | 100 | 100 | 0 | 100 | 100 | 0 |
| Prompt tokens | 111,299 | 111,299 | 0 | 110,686 | 110,686 | 0 |
| Completion tokens | 6,000 | 6,036 | +36 | 5,474 | 5,494 | +20 |
| Generation seconds | 370.307 | 334.667 | −35.640 | 329.086 | 296.418 | −32.668 |
| Retrieval seconds | 3.029 | 2.940 | −0.089 | 1.877 | 1.928 | +0.051 |
| Total question seconds | 374.098 | 338.378 | −35.720 | 331.716 | 299.094 | −32.621 |
| Query bytes | 6,610 | 6,610 | 0 | 6,610 | 6,610 | 0 |
| Returned packet bytes | 12,072 | 11,132 | −940 | 11,672 | 11,105 | −567 |
| Site index bytes | 55,888,204 | 55,904,588 | +16,384 | 28,047,692 | 28,043,596 | −4,096 |

No missing timing, token or byte pairs. Question time includes retrieval,
local inference and decision work. Query and packet bytes measure client
messages, excluding model traffic. A failed route returned zero bytes.
V5 generation was faster on 100/100 matched routes per layout and total
question time was lower on 20/20 in each. Median paired generation changes
were −0.326 s in A2 and −0.299 s in A1. Separate sessions and setup
conditions preclude attributing the latency difference to the contract.

| Session measure | V4 | V5 | Change |
|---|---:|---:|---:|
| Recorded GPU elapsed seconds | 2,427.692 | 1,229.839 | −1,197.853 |
| Runner seconds | 1,009.404 | 923.366 | −86.038 |
| Peak process RSS GiB | 7.363 | 7.380 | +0.016 |
| Peak host used GiB | 4.442 | 4.483 | +0.041 |
| Peak VRAM MiB | 5,889 | 6,337 | +448 |
| Peak GPU utilization | 100% | 100% | 0 pp |

Changes use unrounded observations. Each run reported one session,
37 layers offloaded, six preflight and 200 study generations, zero
unused study slots, zero outstanding reservations and zero uncertain
checks or calls. The elapsed field includes setup through the receipt
save. The archive cannot independently establish subsequent manual
shutdown time. No other allocation or experimental work is authorized.
