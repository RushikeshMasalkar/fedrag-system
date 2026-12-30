# Track A · single-hop protocol

**29 December 2026 · [Final development amendment](TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md)
pending only.** V4 is the fixed comparator. The sole remaining
source-bound candidate passed the native gate. The [release record](FEDRAG_BASELINE_FINAL.md#v5-release)
supersedes the amendment's historical engineering blocker only. The pinned
protocol, reporting obligations and stop rules remain unchanged.
No approval, threshold change or additional architecture cycle.

**28 December 2026 · The [v4 P2 pilot](#authorized-v4-p2-pilot) is closed.**
The [verified result](TRACK_A_RESULTS.md#v4-p2-pilot-closeout) failed both
primary criteria. All seven Architecture B authorizations are consumed.
The baseline remains unfrozen. No further benchmark execution is authorized.

The [v1 synthetic authorization](diagnostics/track-a-citation-behavior.md#single-use-authorization)
and [V2 authorization](diagnostics/track-a-citation-behavior.md#infrastructure-v2-authorization)
were consumed at setup with zero generations. The [V3 comparison](diagnostics/track-a-citation-closeout.md)
completed the [frozen 40-pair design](diagnostics/track-a-citation-first.md) with
88 checked calls. Its authorization is consumed and its outcome is
inconclusive. No new allocation, retry, resume or benchmark access.

**Status on 26 December 2026.** The original development authorization
closed after three receipts, 600 study calls and 18 checks. The first two
Architecture B attempts stopped before measurement and remain closed.
The [corrected pilot](#corrected-architecture-b-pilot) then stopped in Cell 7
after study calls began. Those three authorizations are consumed. The
[fresh repaired pilot](#fresh-repaired-architecture-b-pilot) consumed the
fourth authorization. Its [measured failure](TRACK_A_RESULTS.md#final-architecture-b-closeout)
closes Architectures A and B under the existing stopping rule.
See the [registration and budget record](baseline/track-a-freeze-record.md#checkpoint-decision) and [decision
report](TRACK_A_RESULTS.md#research-checkpoint).

Approved 23 December 2026 before dataset experiments. Version
`track-a.single-hop.v1`. [Machine specification](../../configs/track_a.json)
is immutable. Its file SHA-256 is
aecc593c6b4809434f52554514d893666d93a4f5d923c7491b40a542e801e1f6

## Population and selection

Use [Google Research Natural Questions](https://github.com/google-research-datasets/natural-questions),
Kwiatkowski et al. (2019), via the [pinned English Parquet mirror](https://huggingface.co/datasets/google-research-datasets/natural_questions/tree/e8103d566bef4154c2c12b17c6095ec5275840cc/default)
under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
Derived extracts are local only. This bounded-corpus experiment is not
official NQ, NQ-Open or a representative estimate of full Wikipedia.
Anonymous Google bucket access returned 403. The pinned public mirror
returned valid range responses and Parquet metadata. Check all shard
sizes and SHA-256 digests at acquisition including mounted copies.

Development uses default train shard 0 (1,071 rows). Evaluation uses
default validation shards 0 and 1 (2,238 rows together). Process entire
shards. Use an identifiable Wikipedia title and URL, canonicalize titles
by Unicode normalization, case and separators. Keep 80–12,000 whitespace
tokens per complete page after removing HTML tokens. Require a nonempty
factual short-answer annotation with valid half-open token and byte
offsets. Reject yes/no, multipart spans, markup in answers, malformed
offsets, empty or punctuation-only values and unsupported records.
Allow 1–5 source tokens, at most five lexical words and 80 characters.
Require one train annotation and agreement of at least two distinct
validation annotators on a normalized answer. Retain all eligible
single-span alternatives. This operationalizes single-hop by one-page
answerability, without claiming all questions require one reasoning step.

Order valid records by SHA-256 over seed 42731, split and example ID,
using deterministic ties. First unique eligible record wins per ID,
normalized question, page and exact text hash. Exclude evaluation
collisions with development. Audit word-set Jaccard at 0.80 for
questions and 0.85 for documents. Exclude detected near overlaps across
selected splits. Use 20 development and 100 fresh questions. Independently
hash-order the same shard page pool to fill common corpora to 200 and
1,000 distinct pages respectively, excluding duplicates. Reorder the
whole corpus without gold priority. Fail on shortfall. Store only
aggregate counts and manifest digests in receipts. Only trusted
preparation and scoring use labels. Never condition inference on them.

## Experimental unit

Development uses seed 42 for A1 and A2. Evaluation runs both at
42, 137 and 2026. Hash order the common corpus by seed and page key.
Assign consecutive cyclic primary sites among five. A2 adds the next
site, giving exactly two copies and balanced counts. No duplicates
inside a site. Each site gets private IDs and opaque citations.
A2 support can be correlated copies of one page. Report clients and
distinct supporting pages separately. Logical isolation on one trusted
host with a shared frozen encoder and sequential generator does not
supply physical isolation or formal privacy.

Use [I6 model pins](../../configs/baselines/i6_clean_v1.yaml), frozen
BGE-small-en-v1.5, 384-dimensional L2-normalized CLS, local SQLite,
FAISS and BM25, reciprocal rank fusion of 20 candidates per method.
Use overlapping 120-word chunks with stride 96, splitting further for
the encoder token cap. Rank ten for audit, fit up to five whole chunks.
Use local Qwen3-8B Q4_K_M, CUDA llama.cpp, one slot, temperature zero,
2,048 context, 256 completion and margin 32. Single-hop prompt, direct
answer v3 schema, no reasoning, zero or one answer. One model call per
route. Across both distributions plan 200 development calls. Reserve
another 200 only for a separately authorized, documented critical repair
before lock. Evaluation cap 3,000. At most six prechecks per fresh
session separately. No tuning on evaluation or automatic repair.

Check schema, one claim, local ownership, redaction and disclosure.
Replay original and revised guards on the same proposal locally.
Only an exact case/punctuation-normalized public NQ title may qualify
for the exception. Require explicit eligible nonsensitive title provenance,
a direct short value within limits, valid local citations, a contiguous
normalized value in each cited chunk and original H4 support. Never waive
private or sensitive title, body, chunk, sequence, redaction or combined
field protections. Guard errors remain technical failures. Apply original
H4 to approved claims before release. Explicit model empties are valid.
Rejected claims cannot count as legitimate model abstentions.
Report verified false blocks only where independent adjudication exists.
Otherwise report an annotation proxy among correct, cited, lexically
supported and disclosure-permitted proposals. Report uncertain cases
separately. An answer match alone cannot establish disclosure permission.

## Endpoints and decision

Require all five valid responses. Strict requires at least two distinct
clients and vetoes conflicting values. Majority requires the greater of
two and a strict majority of nonempty voters. Supermajority requires
four of five. Replay all policies with identical packets. Use existing
answer normalization and best alternative token F1. Correct delivery,
coverage and F1 use all planned questions. Missing or abstained items
contribute zero. Report selective EM among answered and technical
completion among planned separately. Conditional metrics with zero
denominator are unavailable. Report page rank, reciprocal rank, shown
evidence, quorum feasibility, client and source support, rejection
categories, guard and H4 proxies, tokens, latency, memory and bytes.

Report each seed, mean, sample SD, minimum and maximum. Bootstrap
5,000 resamples of question clusters with replacement (seed 73021),
keeping all seed and policy observations together. Use percentile 95%
intervals for mean unconditional EM and paired differences. Show
discordant counts. The unit is 100 questions, not 300 independent trials.
Three allocation seeds cannot establish robustness or superiority.

Pending until all six jobs and all 600 planned decisions per policy are
accounted for. Only locked, verified, separated real data qualify.
A2 strict must achieve mean EM at least 45%, each seed at least 40%,
and technical completion at least 95% each. Require zero confirmed
privacy violations or evaluation leaks. A1 remains visible regardless
of outcome. Failure closes this evaluation without changing thresholds.
No subsequent security experiment is authorized by this decision.

## Development amendment · 23 December 2026

Recorded after the first 200 study calls and before any corrected data
run or evaluation. The original text and pinned JSON above remain intact.
This is the one authorized correction. Its results must be reported even
if performance deteriorates. The observed score inconsistency and
verification failures motivating it are in the [evidence record](TRACK_A_RESULTS.md).

- Reconstruct exactly the original 20 training questions, 200 pages and
  both seed-42 assignments. Require the original manifest and assignment
  digests before inference. Limit the correction to 200 study requests
  total, plus the existing session prechecks. No fresh examples or
  label-driven generation changes during development.
- Keep direct-answer.v3 and require a single handle for a nonempty answer.
  Request a minimal literal value that preserves signs, dates, separators
  and units. Constrain the schema to 80 characters and one source. Retain
  the five-word, five-lexical-group and character checks after generation.
  Only explicit structured empties count as model abstentions.
- Keep citation ownership, redaction, disclosure and both guard paths.
  Public title exceptions still require historical H4. Measure both guards
  on identical local proposals. In addition to the permission-conditioned
  proxy, report rejection exposure among all citation proxy hits. No
  blocked match is presumed safe without adjudication.
- Apply `track-a.extractive.v1` after disclosure approval. Record historical
  H4 on the same claims. Require literal value support with numeric
  boundaries, exclude explicit negation and test relation direction within
  one clause for supported role, event and attribute constructions. A
  complete relation can admit a documented paraphrase that failed H4.
  Otherwise require H4 and all informative question words outside the
  answer in one clause. Record rejections as missing responses. This
  deterministic screen cannot establish general semantic entailment.
- Leave all three vote computations unchanged. After selection, use the
  most frequent exact approved value among winning supporters. Break ties
  by lowest supporting site. Verify each form maps to the winning key.
  Apply the unchanged reference scorer to that value. Also score the
  comparison key as a diagnostic on the same decisions. No labels or
  local correctness flags enter selection.
- Keep original estimates as recorded. Pair both runs on the same
  development ordinals for descriptive comparisons. Only same-proposal
  replays isolate verifier, guard or scoring differences. Development
  findings cannot establish held-out performance.

The one manual candidate review, fresh data selection, controls, five-site
completeness, seeds, 3,000-call evaluation limit and gate above are
unchanged. No automatic evaluation, further development iteration or
follow-on security work is authorized.

## Close of authorized development · 23 December 2026

The original plan and pre-run amendment above are historical records.
Both runs have been consumed. The [offline audit](TRACK_A_RESULTS.md#final-offline-architecture-audit)
uses archived development rows only. Its H4 availability counts are
post hoc diagnostics. They do not change the definition of a completed
decision or any observed estimate. At that checkpoint there were **zero**
remaining requests under the original development authorization. No
candidate is locked. The later, separate Architecture B authorization is
recorded below.

The unchanged held-out design uses the same 100 fresh questions and
1,000 pages in both layouts at seeds 42, 137 and 2026. Require all
planned jobs to be accounted for, integrity and separation checks, zero
confirmed violations and leakage, A2 strict unconditional EM averaging
at least 45%, no seed below 40%, and at least 95% technical completion
per seed. The 3,000-call ceiling does not authorize execution.

### Prospective amendment for review only

The [decision record](baseline/track-a-freeze-record.md#final-development-disposition)
recommends corrected generation with historical H4 for review. Keep the
same five logical sites, frozen models, retrieval, protected boundaries,
direct schema, aggregation policies and corrected surface scoring. Keep
rejections missing. No change to abstention or failure semantics is
proposed. The measured extractive candidate remains pinned. No runtime
change or execution has been authorized.

A new live observation would be necessary **before accepting that
alternative**, because the archives lack the approved surfaces and
normalized vote groups. It is unnecessary for diagnosing the regression.
Do not spend calls merely to attempt a more favorable repeat. First
require a reviewed rationale for why the observed guard and H4 losses
could meet the completion requirement without relaxing safeguards.
If no such case can be made, retain the negative result and stop.

If separately approved, authorize one fixed paired development run
on the same 20 questions, 200 pages, seed 42 and A1 and A2. No search,
new data, new verifier calls or validation-split inspection. Use a
single Tesla T4, one sequential Qwen server and one frozen BGE encoder.
Allow 20 × 5 × 2 = 200 study calls plus at most six prechecks, 206
total across the entire proposed run. Reserve at most one GPU-hour
including setup. The observed prior runner times were 10–12 minutes
excluding provisioning. Do not assume identical timing.

Fix the candidate and provenance before any future run. Retain anonymous
within-question vote-group sizes, conflict flags, selected site ordinal
and surface-versus-key scores after voting. Keep raw values, reusable
answer hashes, rejected outputs and passage text out of exports. Stop on
integrity, privacy or leakage failure, exhausted budget or the first
complete paired run. Do not repeat uncertain calls or relabel failures.
As a proposed development screen only, require at least 19/20 complete
and 9/20 correct on A2 strict, complete accounting for both layouts and
clean integrity checks to permit **manual review only**. Otherwise close
with a negative result. Passing that screen would establish neither
generalization nor permission for locking or evaluation.

## Candidate B amendment · 23 December 2026 · pending approval

This separate prospective amendment permits offline preparation only.
The initial and corrected development studies consumed 400 study requests
in total. The original preregistration and its JSON limits stand. No
additional model calls have been approved. Only explicit new approval
would allow the following one-time exception to the development budget.

**Fixed intervention.** Use `track-a.candidate-b.v1` with the same train
cohort, identical 200 pages, seed 42, both A1 and A2, and no evaluation
files. Verify the development manifest and both site assignments before
preflight. Retain the frozen encoder, retrieval, five sites, generation
parameters, corrected single-claim schema, exact-surface selection and
three voting policies above. Present at most five complete ranked passages
as separate handle/text pairs. Prompt for one passage containing subject,
relation, identifiers and value together, preserving a minimal contiguous
surface, punctuation, signs, units and dates. Require explicit empty
claims for inadequate evidence, ambiguity or an unrepresentable value.
No new text, hints, relation dictionaries or label-dependent filtering.
The prompt can change which whole passages fit. Preserve the existing
title exception and every other disclosure condition. Use historical
H4 alone after guard approval. The corrected extractive verifier stays
available for historical reproduction. See [rationale](baseline/track-a-freeze-record.md#candidate-b-implementation-decision).

**Primary response semantics.** An authorized supported claim votes.
An explicitly generated, validated empty response completes its route
without a vote. A failed H4 claim withholds the packet. A failed title
exception stays a guard block even when H4 was the failing prerequisite.
Keep disclosure, schema, attribution, context, response and transport
failures and interrupted reservations visible. Missing responses prevent
all three decisions. Five valid empties, insufficient support and a
strict conflict each allow technical completion without delivery.
Changing semantic rejection to an explicit empty would change the
estimand and hide generation failures. No alternative endpoint is adopted.
Every planned question remains in the unconditional denominator.

**Budget and stop.** One Tesla T4 for at most 3,600 seconds including
provisioning. One smoke call and five parcel checks, then at most
20 × 5 × 2 = 200 study calls. No extra calls for scoring, no retries.
Reserve five slots durably before each question. On interruption, keep
the reservation as uncertain and never repeat those routes. Resume
only within the original allocation with intact checks and latest
automatic checkpoint. Uncertain preflight, lost state, exhausted
allowance, integrity failure, privacy violation or leakage ends the
attempt. Stop at the first paired collection regardless of scores.
Record unused and uncertain slots separately.

**Development screen.** Require both finished layouts, verified identity,
receipts, cohort, assignment, full preflight, known accounting, compliance
with the resource limits, zero confirmed violations and zero leakage.
Require A2 strict unconditional EM ≥9/20 and technical completion ≥19/20.
A complete real run returns `DEVELOPMENT_PASS` for manual review only
or `DEVELOPMENT_FAIL`. A partial receipt remains `PENDING` and cannot
qualify. An exhausted or failed attempt closes without another run.
Neither locking nor evaluation is enabled. Independent evaluation still
requires 100 fresh questions, 1,000 documents, both layouts at seeds
42, 137 and 2026, A2 strict mean EM ≥45%, every seed EM ≥40% and
completion ≥95%, and zero leaks or confirmed privacy violations.

## Prospective validation

**24 December 2026 · Architecture B only · one pilot authorized.** This
post-development protocol does not amend the historical machine
specification or authorize work beyond the bounded pilot below. The
20-question cohort has already been used in three development receipts;
this pilot is a fourth exposure. It is a repeated-cohort engineering
feasibility check, not independent confirmation or evidence of
generalization. No evidence supports a performance forecast or a model
upgrade.

### Question and decision rule

Can a local decision about whether one displayed passage answers the
question preserve enough correct proposals while reducing failed routes
to pass both existing A2 strict criteria? Study the same bounded,
one-page task and correlated replication. Require an explicit scientific
reason for keeping two votes and five valid responses as the target
service contract. If the research target instead requires single-source
delivery without replication, stop this proposal and revisit the target
before implementation.

1. Keep the trusted public-data simulation. Only the scorer sees references,
   canonical ownership and question-level gold mappings after coordination.
   Neither the generator nor routing may use ownership, reference flags,
   example ordinals as hints, or data-dependent lists of entities or relations.
2. Under a new version, change the **local generation contract only**.
   Use a single constrained output with mutually exclusive branches.
   First declare whether any one displayed passage explicitly connects
   the requested subject, relation and complete value. For absent,
   ambiguous, contradictory or unrepresentable evidence choose a typed
   abstention with no claim or handle. Otherwise select one displayed
   handle and one literal short value. Require both word limits and the
   character limit. No free-form rationale, repair call or truncation.
   A branch label is a model decision, never proof of support.
3. Validate the local branch and map an explicit valid abstention to
   the existing empty claim list. Map a supported branch to exactly one
   direct claim. Keep the type internal. Apply full existing validation
   to both paths. Never convert malformed output, budget excess, invalid
   ownership, guard or H4 rejection, transport failure or interruption to
   an abstention. Never expose rejected text, local reason labels, scores
   or relevance signals to the coordinator.
4. Keep the frozen encoder, retrieval, chunking, top-five whole-passage
   fitting, model, decoding, context, sequential execution, title-specific
   H4, independent disclosure and post-guard H4. Preserve opaque handles,
   ownership and all redaction and overlap checks. Only authorized packets
   count. Five distinct valid packets are required. Two agreeing sites
   with no conflict win strict. Use modal approved surface and lowest-site
   tie break. Replay majority and supermajority secondarily. No change
   to the scorer, denominators or treatment of missing decisions.

### Review gates and prototype boundary

The offline prototype is the implementation authorized for this pilot.
Run that snapshot unchanged. Holding recorded owner outputs fixed leaves
at most 13/20 complete and only eight approved correct pairs. The
measurement must address answerability and representable extraction at
all sites without hiding failed checks; silencing non-owners alone cannot
meet either screen on those fixed outputs. This authorization does not
permit new code, prompt search, parallel candidates, a verifier change or
relaxing any guard.

The existing mocked positive, topical-distractor, alternative-source,
ambiguity, overlength, invalid-handle, protected-title, H4, conflict,
missing-route and all-empty cases, as well as the pinned specification,
remain required. Preserve historical readers, zero unauthorized fields,
identical release behavior on matched claims, reproducible manifests and
exact accounting. Stop on any failing invariant, unrepresentable schema
within the pinned backend or need to loosen controls. The written
authorization below is limited to one run of this reviewed prototype.

### Measurements and stopping conditions

- **Authorized primary check.** A2 alone would require 20 × 5 = 100
  study calls. It cannot satisfy the paired protocol. The minimum
  proposed admissible screen is one fixed paired collection, the same
  development manifest, 200 pages, seed 42, A1 and A2, five sites.
  One generation per route, no model verifier or central call. Cap at
  200 study calls and six preflight checks (one smoke and five regressions),
  206 total,
  one sequential T4 allocation of at most 3,600 seconds including setup.
  Prior runner times exclude provisioning. Record elapsed allocation,
  latency, tokens, bytes, peak memory and reserved, issued and unused calls.
- **Primary outcomes.** Report unconditional EM, mean best-reference
  token F1, five-packet completion and coverage over all 20 per layout
  and policy. Missing and abstained answers score zero. Selective EM is
  conditional on delivery and undefined at zero coverage. Show conflict,
  quorum and all-empty counts. Preserve a status for each of 100 routes
  per layout and each rejection stage. Separate model abstention from
  transport, parsing, ownership, disclosure, verification and reservation
  failures. No exclusions based on ease or availability.
- **Mechanism checks.** Recount owner Recall@5, displayed span pairs,
  submissions and local EM by ownership, branch counts, correct pairs
  before and after release, missing rosters, competing groups, delivered
  pairs and unique source counts. Report guard and H4 exposure among
  citation hits. Compare paired changes against Candidate B by question
  and site, including losses of useful owner votes. These are diagnostic.
  Do not optimize for silence or infer relevance from ownership. Semantic
  error rates require separately authorized, blinded local adjudication of
  question, passage and value. Leave them unknown otherwise.
- **Stop immediately** on missing approvals, source or cohort drift,
  isolation or ownership invariant breach, confirmed disclosure or
  leakage, failed preflight, corrupted state, uncertain accounting or
  impending time or call overrun. Charge outstanding reservations without
  retry. Ordinary safely blocked proposals remain recorded failures.
  Preserve partial data as incomplete. No rerun, tuning or automatic lock.
- **Stop at the first paired result** irrespective of score. Require
  full accounting, all integrity and resource checks, zero confirmed
  privacy violations and leaks, A2 strict ≥9/20 correct and ≥19/20
  complete. Failure closes the proposal. Passing permits manual review
  only. The development cohort cannot establish generalization.
- **Independent validation would need further approval and a separate
  lock.** Preserve the original six jobs on 100 fresh questions and
  1,000 pages, both layouts at 42, 137 and 2026. At most 3,000 study
  calls plus up to 18 checks assuming three sessions. No partial-result
  tuning. Require verified separation, identity, accounting, integrity,
  zero confirmed violations or leaks, A2 strict ≥135/300 correct overall,
  ≥40/100 correct and ≥95/100 complete per seed. Report A1, all policies,
  per-seed summaries and paired question-cluster intervals as specified
  [above](#endpoints-and-decision). Stop after that collection. A failed
  gate stays negative. Any freeze or later research needs separate review.

### Architecture B pilot amendment · Approved once · 24 December 2026

**Approval recorded:** one prospective Architecture B development pilot
is explicitly authorized on 24 December 2026. Scope is the existing
20-question development cohort, A1 and A2, seed 42, at most 200 study
calls, at most six preflight checks and one 3,600-second allocation.
Use one Tesla T4, one sequential server, the pinned model and unchanged
prototype. The repository notebook approval defaults remain false.

This is the cohort's fourth exposure after three development receipts
(600 prior study calls and 18 checks). Treat the result as repeated-cohort
feasibility only; it cannot establish generalization or independent
confirmation. A fresh/disjoint cohort, another run, a retry in a new
session, evaluation, lock or other experiment is not authorized here.

Retain the primary screen: A2 strict at least 9/20 EM, at least 19/20
complete, and zero privacy or leakage violations. Separately report the
diagnostic target that non-owner nonempty proposals do not exceed 10%
(at most 6/60 A2 non-owner routes). This target does not replace or relax
the primary screen.

Stop after this pilot's first result. A miss closes Architectures A and
B under this amendment. Do not automatically rerun Arch B; any pivot to
Architecture C, further model calls, evaluation, lock or other experiment
requires a separate future authorization.

### Infrastructure retry amendment · Authorized once · 25 December 2026

**Explicit human authorization recorded:** “I explicitly authorize one Architecture B development retry with a maximum of 200 study calls, 6 preflight calls and 3600 seconds, preserving all existing experimental criteria and privacy gates.”

**Closed 26 December 2026.** The one authorized retry stopped in Cell 5
before acquisition because the request lacked affirmative development
approval. This second infrastructure block yielded no measurements.
The first attempt remains separately closed. This amendment allowed no further retry.
The following terms are preserved as approved.

For this one authorized attempt, retain the existing 20-question
development cohort, 200-page corpus, five clients, A1 and A2 layouts,
seed 42, pinned source, dataset and models, and unchanged architecture and
privacy gates. Cap the entire attempt at 200 study calls, six preflight
calls and 3,600 seconds from GPU allocation, including setup, acquisition,
checks and study. Use one Tesla T4 and one sequential server. No fresh
examples, held-out data, evaluation, tuning, lock or follow-on is included.

Keep the approved Architecture B screen unchanged: fully account for both
layouts, verify integrity, require A2 strict at least 9/20 EM and at least
19/20 complete, and require zero confirmed privacy violations or leakage.
Also report the existing diagnostic target that non-owner nonempty
proposals do not exceed 10% (at most 6/60 A2 non-owner routes); it does
not replace or relax the primary screen. A pass permits manual review
only.

Stop immediately on any acquisition, integrity, privacy or accounting
failure, and at the first time or call cap. Preserve any verified partial
checkpoint; do not repeat uncertain calls, retry acquisition or restart
the attempt. Retain the existing ownership, redaction, disclosure, H4,
evidence and output-sanitization controls without exception.
See the [attempt records](archive/attempt-history.md).
The frozen machine specification and false approval defaults remain unchanged.

### Corrected Architecture B pilot

**26 December 2026 · Consumed, interrupted.** The [nonfinal checkpoint](TRACK_A_RESULTS.md#interrupted-architecture-b-pilot)
records 10 study calls and up to 5 uncertain after 6 preflight checks.
Preserve the interruption as incomplete. No new authority follows from
the offline repair. The original approval after fix `839131f` follows.

> I explicitly authorize one corrected Architecture B development
> attempt following the verified approval-order bug fix.

This authorization covers one paired development attempt using the
existing 20 questions, 200 pages, five clients, A1 and A2, and seed 42.
Across both layouts combined, allow at most **200 study calls, 6 preflight
calls and 3,600 seconds** from GPU allocation, including setup, acquisition,
preflight and study. Keep the pinned runtime, data, models and architecture.
Both [earlier infrastructure blocks](archive/attempt-history.md) remain closed.

Preserve all acceptance criteria and privacy gates. Require complete
accounting for both layouts, verified integrity, A2 strict EM of at least
9/20, at least 19/20 complete and zero confirmed privacy violations or
leaks. Report the existing A2 non-owner nonempty proposal target of at most 6/60
separately as a diagnostic. Keep ownership, redaction, disclosure, H4,
evidence and output-sanitization controls unchanged.

Stop at the first paired result, at any cap or on any approval, acquisition,
preflight, integrity, privacy or accounting failure. Preserve verified
checkpoints. Never repeat uncertain calls. A pass permits manual review
only. No restart, retry, tuning, held-out access, evaluation, lock or
follow-on experiment is authorized.

### Fresh repaired Architecture B pilot

**26 December 2026 · Prospective authorization consumed.** The user
explicitly authorized one fresh development experiment under the following
terms.

| Identity | Authorized value |
|---|---|
| Repaired repository commit | `bd149bf2b402b2a31bf6a35cf45929a78956302c` |
| Specification fingerprint | `c010e6d173197552f1f69a02fb3ceb7a2a9229fac8f743cb7cbb674bcb2ca337` |

Use the existing 20 development questions, 200 pages and five clients
for A1 and A2 at seed 42. Across both layouts combined, the maxima are
**200 study calls, 6 preflight calls and 3,600 seconds** from GPU allocation,
including setup, acquisition, preflight and study. Use a fresh session
with separate accounting. Never resume, merge or relabel prior checkpoints.

Keep the existing acceptance thresholds and privacy gates. Require full
accounting, integrity, A2 strict EM of at least 9/20, at least 19/20
complete and zero confirmed privacy violations or leaks. The A2 non-owner
nonempty proposal target of at most 6/60 remains diagnostic. Preserve
ownership, redaction, disclosure, evidence, H4 and output controls.
The existing stopping rules apply. Stop on any approval, acquisition,
preflight, integrity, privacy or accounting failure, at any cap or at the
first paired result. Preserve verified checkpoints. A pass permits manual
review only. No retry, tuning, held-out access, evaluation or lock is authorized.

The [three earlier attempts](archive/attempt-history.md) remain closed. The first
Cell 5 block had no preserved diagnostic. The second failed development
approval before acquisition. The third stopped in Cell 7 with 6 checks,
10 recorded study calls, up to 5 uncertain and 185 unused. The reservation
remains charged to that attempt. No calls or unused budget carry forward.

**Closed 26 December 2026.** The [verified final receipt](TRACK_A_RESULTS.md#final-architecture-b-closeout)
returned `DEVELOPMENT_FAIL` at the first paired result. A2 strict EM was
7/20 and technical completion was 14/20. The diagnostic target was met
at 1/60 non-owner proposals. The [pilot amendment](#architecture-b-pilot-amendment--approved-once--24-december-2026)
closes Architectures A and B. No further execution is authorized.

### Offline diagnostic amendment · 26 December 2026

After the [measured closeout](TRACK_A_RESULTS.md#final-architecture-b-closeout),
the user authorized offline investigation and evidence-supported engineering
only. Architecture A here denotes the five-client local-generation family.
Architecture B is its local-answerability variant. Candidate B remains a
separate historical prompt. Preserve all existing decisions and budgets.

Scope includes read-only development receipt audits, privacy-preserving
instrumentation, demonstrated correctness fixes, synthetic validation,
reproducibility checks and a local checkpoint. No live calls, acquisition,
Kaggle session, held-out access, evaluation, lock, freeze, security study,
Architecture C or publication is approved. Earlier authorizations remain
consumed. Keep labels outside prediction and withhold invalid packets.

**Prospective candidate** `track-a.arch-b.v2` adds optional bounded
diagnostics and corrects descriptive accounting. The local v4 generation
contract, model and dataset pins, H4, guards, coordinator and acceptance
thresholds remain fixed. The [engineering record](research-log.md#architecture-b-v2-offline-checkpoint)
identifies the build. Its diagnostic flag defaults false and enters the
execution identity. Never relabel or merge v1 receipts into v2.

### Full diagnostic pilot amendment

**Proposed 26 December 2026 · Authorized once and consumed on 27 December 2026.**
This historical amendment is closed.

The user explicitly approved one fresh development session at runtime commit
`a9e25c9d7d852c62c981843a9702776426eea893` using
[`track-a.arch-b.v2.1`](research-log.md#architecture-b-v21-readiness-checkpoint)
with schema `track-a.arch-b.trace.v2` and specification
`b4b8523dd5b2293530a2627cb1d5c6ba58906fd5642fda119f4ff7872121abdc`.
Retain the pinned Qwen3-8B Q4_K_M, BGE-small, Natural Questions revision,
checksums and cohort assignments. All four prior authorizations are
consumed. Carry no state, calls or time forward.

Collect the [missing diagnostics for prior failures](TRACK_A_RESULTS.md#diagnostic-evidence-matrix--26-december-2026)
on the same cohort. This repeated development sample cannot establish
independent confirmation. Require explicit diagnostics ON from Cell 2 through
verification. All seven repository switches remain false. Preserve the
existing citation, H4, permission, redaction and disclosure requirements.
Use one T4 session. Stop on failure or interruption with no retry or
resume. Preserve verified receipts and keep them private. This authorization
excludes behavioral changes, formal evaluation, baseline freezing and
all subsequent experiments.

Collect the observations without additional inference. Do not tune from
partial results. Compare
rank, provided count, reported usage, termination, support flags, limit
counters, title eligibility and H4 categories before proposing a behavioral
change. Do not infer semantic error from a proxy. Any subsequent behavior
change or experiment needs separate review and prospective approval.

* Use the existing 20 development questions, 200 pages, five logical clients,
  A1 and A2 at seed 42. A full paired collection requires the entire
  combined allowance of **200 study calls and six preflight calls**.
  Limit the session to **3,600 seconds from GPU allocation**, including
  setup. Stop immediately at any cap, control failure or the first paired
  result. Preserve incomplete reservations without retry.
* Require a verified final receipt, correct cohort and assignments, complete
  accounting, no uncertain calls or checks, all scientific, budget, privacy
  and integrity checks, zero reported violations or leaks, strict A2 EM
  at least 9/20 and technical completion at least 19/20. Report the A2
  non-owner nonempty proposal target of at most 6/60 separately as a
  diagnostic. A pass permits manual review only.
* Only after a pass, a separate authorization and a reproducible candidate
  lock could formal validation use 100 fresh untouched questions and
  1,000 pages, both layouts at seeds 42, 137 and 2026. Require mean A2
  strict EM ≥45%, ≥40% EM and ≥95% completion per seed, zero privacy
  violations or leaks, full integrity, separation, accounting, fixed
  policies and the preregistered paired analysis. The v2.1 pilot runtime
  disallows evaluation and lock.

### Isolated citation proposal

**27 December 2026 · Historical authorization consumed by the verified pilot.**
The authorization covered only `track-a.arch-b.v3` at runtime commit
`986fec5ab45d9b86365c25df5355cafac7ae75f9` with `passage-position.v1`.
Use the [recorded source, specification and patch](research-log.md#request-reproducibility)
and the v3 notebook pinned at that commit. Preserve v2.1 at
`a9e25c9d7d852c62c981843a9702776426eea893` as the historical comparator.

**Hypothesis.** Given identical ranked evidence, stable position labels
eliminate random citation-string variation in model requests. They may
improve reproducibility, citation selection and generation consistency.
Shorter labels can also change how many whole passages fit. Repeated
exposure to this development cohort precludes a generalization claim or
causal attribution from one comparison.

**Design and limits.** Use the same 20 Natural Questions development
questions and 200 corpus pages, five logical clients, A1 and A2 with
assignment seed 42, diagnostics ON throughout. Keep Qwen3-8B Q4_K_M,
BGE-small, the pinned llama.cpp backend, retrieval, v4 prompt, answer
limits, single-passage requirement, H4, privacy rules and strict aggregation
unchanged. Only P0 was authorized. Use one fresh T4 allocation capped at
3,600 seconds including setup, at most 200 study calls and six preflight
calls. Stop at the first paired result, any cap, interruption or control
failure. No checkpoint reuse, retry, resume, repair calls, subsequent
experiment, baseline freeze, lock or formal evaluation is authorized.

**Decision.** Require strict A2 EM ≥9/20 and technical completion ≥19/20,
a verified final receipt, full accounting, zero uncertain calls or checks,
zero privacy violations or leaks and all existing integrity, separation
and budget checks. Report the non-owner proposal target of ≤6/60 separately.
A pass permits manual review only. Keep incomplete receipts private and
report their reservations without imputing outcomes.

#### Prespecified v3 comparison with v2.1

Verify both archives separately under their original identities. Match
layout, seed and question index, adding site for route comparisons. Report
A2 strict first and A1 separately. Treat missing telemetry as unknown.
Keep all raw content, bindings and receipts private.

| Level | Record for each run and compare |
|---|---|
| Decisions | Strict EM, technical completion and coverage over 20, selective EM over answers. Tabulate transitions among correct, incorrect, empty, conflict, insufficient and incomplete. Count correct answers retained, lost and gained. |
| Local outcomes | Count explicit abstentions, budget failures, H4 rejections by recorded predicate and privacy rejections by guard reason. Separate schema failures and unchecked citations from valid and invalid citations. Report citation validity among proposals and non-owner proposals over non-owner routes. |
| Evidence | Compare matched prompt token counts, provided passage counts, first reference-bearing chunk rank, displayed reference visibility and cited rank. Distinguish page recall from value presence. |
| Agreement | Compare vote-group sizes, conflicts, supporting clients and distinct supporting pages. Group ordinals are local to each question and cannot identify equal answers across runs. |
| Resources | Compare generation latency per route, allocated GPU elapsed time and peak VRAM. Reconcile planned, recorded, reserved or uncertain and unused study calls, preflight checks and their uncertainty against the caps. |

The following hypotheses are excluded from v3. Review each against a
fixed control in isolation before any future amendment.

* **P1 · Answer limits.** First verify the pinned grammar offline on escaped
  Unicode, punctuation, whitespace, entities and complete dates. A schema
  ceiling of 80 could address character overflow alone. Test that a boundary
  cannot force an incomplete answer. Preserve all independent checks. Measure
  budget exits, invalid outputs, abstentions and correctness together.
* **P2 · Citation choice.** Test a single instruction to select one passage,
  copy its full literal answer, and check the selected label against that
  same passage before emitting. Measure wrong-rank and missing-value events.
  Preserve the emitted citation even when another rank would pass.
* **P3 · Answerability.** Test whether stating that one self-contained
  passage suffices among distractors changes unsupported abstentions.
  Do not combine information across chunks. Hold output order fixed.
  Changing assessment order would require a separate contract review.
  Evaluate empty responses alongside unsupported proposals and conflicts.
  Never treat displayed reference presence alone as an answerability label.

<a id="pending-p2-only-proposal"></a>

### Authorized v4 P2 pilot

**28 December 2026 · Authorization consumed.** The development decision
was `DEVELOPMENT_FAIL`. The following records the original scope.

**27 December 2026 · Seventh Architecture B authorization.**
The project owner explicitly authorized one fresh P2-only development
pilot under the existing amendment. Use only the [pinned notebook](https://github.com/RushikeshMasalkar/fedrag-system/blob/4cacb553cae7da943c6453c2423a2e17022443ee/notebooks/FedRAG_Track_A_Arch_B_v4_Kaggle.ipynb)
at runtime commit `4cacb553cae7da943c6453c2423a2e17022443ee` and specification
`295a94007865b68520f2a13a7c574d69e23e435f8eb3564d060100536adf004c`.
The notebook's pending notice predates this decision. The
[original instructions](https://github.com/RushikeshMasalkar/fedrag-system/blob/72075a29951dd99555fbf4e9b4c04074f8be6f49/docs/research/NEXT_SESSION.md#authorized-notebook-and-order) are closed.
Keep all seven switches false in Git. No retry, resume, additional
experiment, lock, baseline freeze or formal evaluation is authorized.

Compare `track-a.arch-b.v4` (`citation-choice.v1`) only with the measured
[v3 P0 runtime and receipt](TRACK_A_RESULTS.md#v3-p0-pilot-closeout)
at `986fec5ab45d9b86365c25df5355cafac7ae75f9`. The v4 amendment pins
the comparator specification to
`90f065820ce0943d8be5ae3a8d4eeb7334d41eacb2397808c500209f910b5a5c`.
See the [candidate fingerprints](research-log.md#v4-citation-choice-validation)
and [inert notebook](../../notebooks/FedRAG_Track_A_Arch_B_v4_Kaggle.ipynb).

**Hypothesis.** Asking for a label recheck on the selected supporting
passage may reduce citations missing the proposed value. Replace one
system sentence.

| Version | Exact sentence |
|---|---|
| v3 P0 | Cite only the passage that contains the complete answer. |
| v4 P2 | Cite the supporting passage and recheck its label. |

The [earlier test prototype](research-log.md#p2-citation-choice-feasibility)
used “Choose one passage, copy its full literal answer, and recheck the
citation label against that same passage before emitting the claim.”
Its “full” wording risked changing answer length and the longer request
displaced evidence in a boundary test. V4 retains the original requirement
to copy the shortest complete contiguous literal value. Keep all other
prompt bytes, including exact subject, explicit relation, complete answer
in a single passage, abstention, no paraphrase or explanation, limits and
output order. P1 answer limits and P3 answerability remain independent
future hypotheses.

Retain `passage-position.v1`, local ownership and random internal handles,
retrieval, ranking, fitting, generation, pinned data and models, schema,
privacy, H4, provenance, voting, reservations and interruption handling.
No citation substitution, repair, extra call, reference input, truncation,
fallback or conversion of a rejection to an abstention.

**Authorized scope.** One fresh private Kaggle T4 allocation, at most 3,600
seconds including setup. Use the same 20 development questions, 200 pages,
five clients, A1 and A2, seed 42, diagnostics ON. Cap study calls at 200
and preflight calls at six. Stop on the first paired result, interruption,
control failure or cap. Preserve verified partial and final receipts
privately. No historical reuse as input, retry or resumption.

**Primary decision.** Require strict A2 unconditional EM ≥9/20 and
technical completion ≥19/20. Retain the verified final receipt, full
accounting, zero uncertain calls or checks, integrity, separation, budget
and zero privacy violations or leaks requirements. Report non-owner
proposals against ≤6/60 separately. A pass permits manual review only.
V3 reached 7/20 and 15/20. Recovering Q11 alone would give at most 8/20
and 16/20 with everything else fixed.

**Secondary diagnostics.** Use the [paired endpoints](#prespecified-v3-comparison-with-v21)
with v3 as the fixed control. Match by layout, seed, question and site,
reporting A1 separately. Compare counts of `value_missing` per 100 routes
and rates among H4-checked proposals, normalized span presence, citation
validity versus unchecked, cited and reference ranks, visibility, prompt
tokens and fitted evidence. Separate changed prefixes or visibility from
matched observations. Equal counts alone cannot prove identical contents.
Compare all H4 predicates, privacy rejections, budget violations, explicit
abstentions, wrong-answer agreement and distinct pages, coverage and
selective EM. Tabulate per-question transitions and correct answers
retained, lost and gained. Keep missing telemetry unknown. Rank differences
alone cannot establish support. The repeated cohort and two v3 missing-value
routes on one question limit interpretation.
