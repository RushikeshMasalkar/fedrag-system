# Track A · Post-decision diagnostic review

28 December 2026 · **Synthetic feasibility demonstrated. No additional
diagnostic export recommended.** The [v4 result](../TRACK_A_RESULTS.md#v4-p2-pilot-closeout)
stands. All seven authorizations are consumed. This review changes no
runtime, experiment, metric, receipt or approval.

The useful question is whether an unchanged rejected proposal already
had a lexical match in another displayed passage. A site can compute that
fact on invented inputs. V4 did not record it. The existing reports cannot
tell us which treatment would recover the failed pairs.

## Boundary and data flow

| Step | What the pinned code does | Consequence for a diagnostic |
|---|---|---|
| 1. Retrieval | [study.sites and index_site](../../../src/fedrag/track_a/study.py) assign pages, create separate stores, check ownership and retain up to ten ranked chunks per question. | The harness holds all stores and canonical lookups. Never pass them to the check. |
| 2. Fitting | [local.infer](../../../src/fedrag/track_a/local.py) takes at most five ranked rows. [grounding.fit](../../../src/fedrag/grounding.py) fits a whole prefix under the existing context and reserves. | Only the actual displayed prefix counts. A discarded hit cannot rescue a proposal. |
| 3. Generation | One request uses the fitted text and the response schema for that prefix. [arch_b.judge](../../../src/fedrag/track_a/arch_b.py) checks the structured response and limits. | The check gets no request path, model, sampler, retry or repair capability. |
| 4. Binding | The adapter resolves the emitted position against the local displayed rows. Local validation checks ownership and row consistency. | Use the resolved selection as given. Reject ambiguous inputs from analysis. Never search for a replacement binding. |
| 5. Privacy | [local.judge](../../../src/fedrag/track_a/local.py) applies the [egress guard](../../../src/fedrag/privacy.py), permission screen and narrowly eligible title replay. | Read the original decision only. A lexical match cannot grant permission. No titles or policy source lists enter the lexical calculation. |
| 6. Verification | [grounding.verified](../../../src/fedrag/grounding.py) checks cited evidence. [candidate_b.rejection](../../../src/fedrag/track_a/candidate_b.py) explains failures. A title replay can fail H4 inside the guard path. | Keep permission denial distinct from secondary verification failure. Ordinary H4 can be absent on both paths. |
| 7. Coordination | [study.decide_all](../../../src/fedrag/track_a/study.py) requires five released packets, including valid abstentions. Voting uses only their authorized contents. A missing packet fixes an incomplete outcome. | The test runs after this function returns, even for an incomplete decision. No observations enter voting. |
| 8. Scoring | In `study.question`, `truth = label(j)` follows coordination. Then `measure` reads gold, aliases and page lookups for EM, rank, span proxies and vote groups. | Finish the check before the label callback. Never supply labels, scores, ownership of the reference page or other clients' data. |
| 9. Persistence | [run_job](../../../scripts/track_a.py) reserves five calls before a question and saves progress. [Diagnostics](../../../src/fedrag/track_a/diagnostics.py) validate routes and groups. [Metrics](../../../src/fedrag/track_a/metrics.py) assign failure categories. [Receipt](../../../src/fedrag/track_a/receipt.py) writes state, summary and final [reports](../../../src/fedrag/track_a/report.py), then verifies hashes and recounts. | No probe fields in state, checkpoints, traces, packet schemas, reports, console events or exceptions. Adding to route stats risks propagation into client tables. |

**Safest logical point.** After the last policy decision and before
`label(j)`, the synthetic harness evaluates each site separately. The
calculation takes immutable strings, a tuple of displayed rows marked
only by selection, and the existing permission denial bit. It has no
access to mutable decisions or packets. The adapter relies on the
existing ownership checks and validates the selection against the prefix.
It cannot authenticate an untrusted client or a forged local result.

**Isolation limitation.** All five logical clients, a shared inference
service, trusted scorer and orchestration code run on one host. The Python
harness has access to all local results and the label callback. Even the
approved coordinator interface is a software convention here. Timing an
operation before scoring does not enforce client isolation. A genuinely
separated design would keep each prefix and proposal inside its originating
client, signal decision completion without revealing other clients' votes,
and discard transient state locally. It would require access controls,
separate failure domains and a reviewed aggregation boundary before
considering any cross-client measurement.

The measured question time includes the interval before scoring. An
extra scan could change latency, memory pressure, deadlines, subsequent
calls or the survival of a checkpoint. A match-dependent early exit,
error, log line, progress event or different output size can reveal
information even with no text export. The probe scans every eligible row.
It is neither constant time nor isolated from process failure. A production
design would need bounded work, nonblocking failure isolation and tests
that no probe failure affects scheduling or saves. Existing timers, budgets
and approval gates cannot be bypassed. The offline comparison establishes
behavior for scripted inputs only.

## What can be measured

[Tests only](../../../tests/lexical_probe.py). For a resolved proposal,
evaluate question and value conditions on each displayed row independently.
With digit-bearing query terms require all of them together. Otherwise
require the existing overlap minimum. Require nonempty value content and
all its content terms in the same row. Track normalized contiguous span
presence separately. The latter is stricter in some cases and does not
establish the correct relation.

| Local question | Interpretation |
|---|---|
| Does the selected row pass both checks? | A lexical pass can still be wrong or blocked. |
| Does any different row pass both? | A possible selection failure only if the chosen row failed. A duplicate can make both true. |
| Neither passes? | No single displayed lexical match for this proposal. The answer may itself be wrong. |
| Are all identifiers together? | Distinguish a missing conjunction from a complete question match. With no identifiers this field is inapplicable. |
| Is the proposed span present on a question-matching row? | Distinguish an ordered span from scattered value terms. |
| Are terms distributed? | When no row passes, test whether all required terms and the overlap minimum occur across rows in total. This negative control cannot establish support. |
| Is privacy independently blocking release? | Keep observed permission denial separate from H4. Eligible title replay with permission followed by H4 failure is a verification failure. |

Invalid, unchecked, over-budget and empty proposals remain unassessed.
Synthetic tests exercise the richer flags for validation. The **minimum**
selection question needs only an eligible, permission-cleared lexical
failure and one transient bit indicating a joint match elsewhere. Keep
ineligible cases out of that denominator. No need to retain the matching
position, specific missing terms, title, query, answer or identifiers.
The bit cannot tell whether another passage would support a different
answer, entail the requested relation or satisfy every release gate.

## Disclosure decision

The protected fact includes the existence of support in another local
row, even without text. An observer can link question indices, clients,
rank, title status, failure reasons and repeated assignments across the
[published history](../TRACK_A_RESULTS.md#recurring-a2-incompleteness).
A released alternative-match count for the two missing-value failures
could reveal both owners' flags at either extreme. One known contribution
could identify the other. A pooled count plus overlapping subtotals or
successive versions can expose a suppressed cell by subtraction. Replicated
pages and a shared generator undermine an assumption of independent people
or independent observations.

| Design | Utility | Residual risk and decision |
|---|---|---|
| Transient client-local check | Distinguishes selection from lack of a joint match within one prefix. | Useful for synthetic validation. Shared memory, timing and failures prevent a strong isolation claim. |
| Restricted aggregate only | A single pooled numerator and eligible denominator could estimate prevalence. | Small or extreme counts reveal contributions. Cannot identify recoverable pairs. No release on this cohort. |
| Suppressed or coarsened categories | Pooling reasons or withholding sparse and complementary cells reduces linkage. | Prior exact counts and future differences can undo suppression. Broad categories lose the question needed for treatment choice. |
| No additional export | Synthetic tests can establish separability and non-interference with fixed inputs. | No new empirical estimate or historical reconstruction. Recommended for this cohort. |

**Use transient synthetic checks with no new export.** No fixed minimum
cell size is defensible from the available threat model. Even a large
unanimous group can reveal a known member's bit. A private recipient
does not remove differencing risk. A future proposal would need an
explicit purpose and audience, review of past and planned releases as a
whole, bounded contributions, retention and deletion rules, disclosure
testing including complements and linkage, and a decision on whether
pair-level utility justifies any release. Do not publish intersections
of failure reason and alternative support. No raw inspection mechanism
is proposed.

## Synthetic evidence

The [matrix](../../../tests/test_track_a_citation_choice.py) reproduced a
wrong citation with another passing row and the same failure without
another passing row. A paraphrase on the intended page failed question
overlap. A wrong relation passed. Two agreeing wrong votes on one
replicated page still yielded an incorrect answer. The probe identified
an identifier conjunction only on another row, absent identifiers,
identifiers or value terms split across rows, unsupported answers,
duplicates and noncontiguous matches. It distinguished protected titles
from title replay followed by H4 failure. It excluded abstentions,
malformed or inconsistent bindings and discarded rows. A sentinel test
restricted the in-memory result to booleans and inapplicable values and
checked that invented sensitive strings and handles were absent.

In the [paired mock](../../../tests/test_track_a_arch_b.py), the new probe
was OFF then ON with the original v4 diagnostics ON in both arms. Each
arm used 20 invented questions, 200 synthetic pages, five sites, A1/A2,
seed 42, 200 routes and six simulated preflight checks. All 40 label
callbacks followed the five site checks for that question. Equality checks
covered ranked and fitted evidence, template and tokenization messages,
completion requests including sampling and schema, parsed proposals,
released packets, H4 calls, privacy decisions, voting, EM, completion,
existing traces and accounting. The query, proposals, selected sources,
passages, packets and decisions compared equal before and after observation.
The verified receipt identities agreed. Wall times were excluded.
Existing receipt tests also check for synthetic sentinels and hashes.
These simulations cannot establish backend parity, model gains, production
isolation or the actual prevalence of alternative support.

## Conditional recovery bounds

Start at 16 complete and eight correct out of 20. Assume all current
completions and hits survive, the other three sites on each incomplete
question continue to abstain validly, and only the eight failed owner
routes can change. A recovered route must supply a valid packet. One
packet alone cannot complete a pair. For exactly *k* recovered routes
the number of newly complete questions lies between
`max(0, k − 4)` and `floor(k / 2)`. At most one first recovery can be
placed on each of four questions before a pair is forced.

| Recovered owner routes | Newly complete questions | Total completion | Optimistic total EM if every recovered pair is correct |
|---|---|---|---|
| 0–1 | 0 | 16 | 8 |
| 2–3 | 0–1 | 16–17 | 9 |
| 4 | 0–2 | 16–18 | 10 |
| 5 | 1–2 | 17–18 | 10 |
| 6 | 2–3 | 18–19 | 11 |
| 7 | 3 | 19 | 11 |
| 8 | 4 | 20 | 12 |

Six is necessary but insufficient without pairing. At least three
questions must recover, including at least one of the identifier or
mixed privacy cases. One existing completion lost would require all four
pairs. One hit lost would require two new hits. If other completed answers
may change, the required new hit can come from elsewhere, but an extra
hit on a completed question does nothing for completion.

Under the stricter assumption of unchanged proposed values, only two
recurring pairs have two local EM hits. At most two new correct answers
are possible from those four questions, even before agreement and
permission are checked. If only those two pairs recover, completion is
capped at 18. If one privacy-denied route remains blocked, the ceiling is
19 and every remaining pair must recover. An unaltered replication with
identical outputs stays at 16 and eight. No bound is an expected gain.

## Decision among four options

No model-call budget is available. A comparable future single-arm pilot
against the fixed historical v4 comparator would require separate review
and authorization for up to 200 study calls and six checks on one T4,
up to 3,600 seconds including setup. These are planning units only.
A fresh matched control would require its own budget. All four options
can begin with zero-call synthetic work.

| Option and hypothesis | Mechanisms and gate feasibility | Engineering and budget | Disclosure, overfitting and evidence needed |
|---|---|---|---|
| A. Diagnostic-only v4 replication. Some rejected values already fit another row. | Could distinguish selection from missing lexical support on the new draw. No correction mechanism. Fixed predictions cannot clear either gate. | Moderate to high for safe isolation, auditing and release controls. One pilot unit for an empirical replication. | Highest linkage risk if results are released. Reuse invites tuning to a few failures. Needs a reviewed population, release policy and a prespecified decision that the permitted statistic can change. |
| B. Isolated evidence selection. A question-only ordering before fitting might retain more independently usable passages. | Could improve identifier and overlap coverage or present a useful value more prominently. Cannot create missing facts, guarantee a correct label or override a guard. Completion is plausible only if three owner pairs can recover. | Moderate. First a synthetic comparison, zero calls. A later isolated behavioral test would require one pilot unit. | Changing the displayed prefix can expose different material to the shared service. High tuning risk if tailored to known questions. Require unseen invented scenarios, preserved answer-bearing rows, bounded fitting and semantic distractor checks. |
| C. P3 answerability. Clarifying that one self-contained passage suffices may reduce unnecessary abstentions. | Could improve coverage or EM on already complete empty questions. All eight failed owners proposed values. An abstention-only change leaves completion at 16 and could induce wrong agreement. | Low prompt effort plus packing and safety regressions. One pilot unit for a later isolated test. | More proposals create more disclosure opportunities. High prompt-selection bias. Need independent evidence that supported abstentions are limiting and that new non-owner proposals stay controlled. |
| D. Local selection and generation redesign. Stronger client separation and explicit evidence selection may reduce several failure classes together. | Could address selection, answer generation and isolation. Cannot make unavailable evidence sufficient or guarantee permission to release. Three recovered pairs remain necessary. Multiple changes obscure attribution. | High. Needs separated clients, protocol and fault tests plus staged ablations. No defensible total estimate yet. Each comparable live arm would cost another pilot unit. | Real separation could reduce shared access while new messages and traces add risks. Highest design freedom and overfitting risk. Require a threat model, provenance and privacy invariants, independent synthetic tasks and separate component baselines. |

**Pursue B on invented fixtures only.** A 200-call diagnostic
replication would measure a new sample of outputs on the same cohort.
With no export it cannot inform the researcher about alternative support.
Even a pooled count of six potentially recoverable routes would not
distinguish two from three complete pairs. A more revealing breakdown
would still lack semantic validation and would not establish that the
generator would choose a better row. That information does not justify
a new allocation.

Compare the frozen rank order with one predeclared, question-only ordering
of the same synthetic top ten before the unchanged five-passage fit.
Keep the rule blind to answers, references, owner status and prior failure
IDs. Vary identifiers, paraphrases, misleading neighbors, duplicates,
replication and prefix limits. Lock the rule before scoring fresh invented
cases. Score both owners together after fitting using synthetic truth kept
outside selection. Reject the direction if gains come only from lexical
decoys, if useful single-passage evidence is displaced, or if joint
availability cannot improve without changing another component. This is
an offline feasibility proposal. No implementation or live pilot is
authorized by this record.

**Follow-up, 28 December 2026.** The [synthetic comparison](track-a-evidence-selection.md)
has now closed Option B. Repeated displacement of sufficient evidence
met the locked rejection criterion. The diagnostic export decision stands.
