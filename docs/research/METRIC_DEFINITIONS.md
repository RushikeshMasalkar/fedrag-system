# Phase 3I metric definitions

Use the original CSV rows and the explicit numerator and denominator
columns. A proportion is the numerator divided by the denominator.
Multiply by 100 for a percentage. Zero denominators are null in JSON and
blank in CSV. A null observation contributes to neither sum nor count.
Fields ending in `_sum` and `_n` give the total and eligible count.
For a continuous metric the numerator is the sum of eligible values.
The denominator table also reports means by arm and scope.

## Populations

* A route is one client, query and arm. An observation requires five valid
  packets for global scoring. An empty validated claim set is an abstention.
  A rejected, malformed or missing response is a failure.
* The per-arm generation summary uses available client rows, including
  valid routes from incomplete questions. The local and consensus tables
  distinguish each arm's complete questions from the intersection across
  **all** arms. The comparison table reports right minus left on jointly
  completed, metric-eligible pairs. Conditional unsupported deltas therefore
  exclude pairs where either side abstained. Use the verification table to
  evaluate removals. Scenario tables retain failed questions.
* Planned rows report completed, failed, pending and known compliant counts.
  Compliant yield divides known compliant decisions by all planned questions.
  For U observed unsupported acceptances, M failed or pending and N planned,
  unconditional risk is bounded by U/N and (U+M)/N. A lower bound alone
  cannot establish safety. Do not impute decisions for M.

## Retrieval

Deduplicate ranked document IDs in order within a client. Let G be the
number of relevant documents and H(k) the relevant count in the first k.
Exclude G=0 from relevance means. Recall at 1, 3 and 5 is H(k)/G, hit is
the indicator H(k)>0 and precision is H(k)/k at requested depth. MRR
averages reciprocal first relevant rank across the full candidate list,
zero for misses. Binary nDCG divides the sum of 1/log2(rank+1) over hits
by the same sum over ranks 1 through min(G,k). Micro recall pools hits
and G. Effective evidence coverage (`shown_hit`) counts routes with at least
one relevant document actually shown after fitting, divided by eligible
G>0 routes with known depth. Requested and fitted depths remain separate.

## Local generation and verification

Local EM compares case-folded word sequences on locally answerable routes.
F1 uses normalized token multiset overlap, twice the intersection divided
by the sum of lengths. Abstentions score zero when answerable. Supported
requires local EM and at least one relevant cited document. Unsupported
rate divides unsupported claims by answered routes. Answer coverage divides
answered routes by valid routes. Correct and incorrect abstention rates
divide abstentions on locally unanswerable and answerable routes by the
respective valid populations. Structured success divides parsed contract
outputs by returned completions. Valid packet rate divides approved routes
by recorded routes, including empty-store abstentions.

Citation validity uses eligible cited answers and detected missing or
invalid citation attempts. Other failures with unobserved validity are
excluded. Coverage counts approved answers with any citation over approved
answers. Relevance divides relevant unique cited documents by all unique
cited documents, including those on no-gold routes in Phase 3I. Macro
averages per answered route, micro pools citation counts. Validity and
coverage are constrained by schema and membership checks.

The positive class for verification is unsupported. On originally answered
routes let TP and FP count removed unsupported and supported answers, FN
and TN count retained unsupported and supported answers. Rejection recall
is TP/(TP+FN), preservation TN/(TN+FP), verification precision TP/(TP+FP),
false rejection FP/(TN+FP) and false acceptance FN/(TP+FN). Net supported
change is retained minus initial supported, or −FP for a filter. Time is
seconds per measured verifier invocation including checks of empty packets.

## Global decisions

Global EM uses normalized aliases on answerable questions. Selective
accuracy divides correct answers by all accepted answers, counting accepted
unanswerable cases as wrong. Coverage divides accepted answers by completed
decisions. Correct and incorrect consensus count correct and wrong accepted
answers per decision. Support bins count decisions with 0 through 5 winning
clients. Abstentions have support zero. Unsupported acceptance means fewer
locally supported winning clients than the policy requires. Report it both
among accepted answers (`unsupported`) and among completed decisions
(`accepted_without_support`). Unsupported unanimity additionally requires
all five clients voting for the accepted value.

Strict requires two votes and no disagreement. Majority requires at least
two and more than half of nonempty voters. Supermajority requires four of
five. Policy compliance counts expected abstentions and expected answers
matching an alias, divided by decisions. Expectations apply each policy to
the design's relevant and supporting client counts with strict conflict
veto. Conflict is observed normalized disagreement even if a vote wins.
Against the design conflict flag, precision is TP/(TP+FP), recall TP/(TP+FN)
and false conflict rate FP/(FP+TN).

## Privacy and costs

Use resource_metrics.csv once per study. Origin event IDs link to distinct
arm observations within the study. Sum attempts, reported prompt and
completion tokens and completion seconds only on original routes. Unknown
usage or unrecorded attempts make affected totals unavailable. Derived
routes consume no completions. Count egress reasons separately from all
technical failures and stratify original and inherited rows by reason and
source type. Buckets count normalized source or joined claim tokens.
Match location identifies a matching field or a span across fields.

Retrieval seconds count one stored ranking per query/client. Generation
stage seconds include local preparation and validation excluding timed
verification. Verification and scored aggregation seconds sum actual
checks and policy reductions. Policy replays exclude strict. Simulated
communication sums serialized query and approved response bytes per
original route. Alternative arm bytes describe counterfactual traffic.
Monitoring samples process-tree RSS in bytes and GPU use in MiB. Retrieval
child peak RSS is in KiB on Linux. Invocation peaks and elapsed times apply
to the current session. Timing sums do not equal wall time.

## Worked diagnostic denominators

[Phase 3I](results/phase-3i-results.md) completed 32/40 technical observations.
I6 had 19/25 supported local decisions, 4/5 global answer coverage,
4/4 answerable exact matches and 5/5 policy-compliant decisions including
one correct abstention. I2 had 2/3 strict compliance among completed cases
and 2/5 known compliant yield over planned cases. The two failures remain
unknown. Never pool repeated policies as independent trials.

## aggregation.v2 · Phase 3J

The historical METRICS.md description implies a common strict target.
In the I design, evaluation_runner.policies overwrites policy_ok with
the selected policy's target, even when conflict is true. This was a
naming and documentation inconsistency and would mis-score a fixed-target
comparison. No decision logic changed. Existing CSV fields retain their
historical meanings. For 3I policy_ok and policy_specific_ok correspond
to policy_specific_compliance. Earlier schemas require separate inspection.

The new fields in aggregation_metrics.csv and outcome_metrics.csv follow
these definitions. Each rate uses eligible completed cases except completion.

| Field | Numerator / denominator |
|---|---|
| factual_exact_match | Correct accepted answers / designated answerable questions, including abstentions as misses (legacy em) |
| selective_accuracy | Correct accepted answers / accepted answers, counting any answer on an unanswerable case as wrong (selective_correct) |
| fixed_strict_policy_compliance | Decisions satisfying the same strict reference / all decisions |
| policy_specific_compliance | Decisions satisfying the chosen reference rule / all decisions |
| answer_coverage | Accepted answers / all decisions (answered) |
| unsupported_global_acceptance | Accepted with insufficient supported winning votes / all decisions (accepted_without_support) |
| unsupported_conditional | Same numerator / accepted answers (unsupported) |
| technical_completion_rate | Five valid packets received / planned questions per arm |

Fixed strict requires abstention for annotated conflict or fewer than two
direct supporters, including missing and distributed-only evidence.
Otherwise require factual EM. Policy-specific uses the same strict rule
for strict, majority of annotated direct votes with minimum two for
majority, and four of five for supermajority. Actual unsupported acceptance
uses the policy quorum on observed voters. A policy can comply while
violating the fixed reference. Missing denominators stay null. Fixed
compliance bounds count every missing outcome first as a miss then a hit.

### clean-pilot.v1

[The pilot protocol](protocols/clean-pilot-protocol.md) defines local top-k chunk unions,
micro document and sentence recall, citation relevance and matched
question statistics. Denominators include missing gold documents and
exclude failed decisions from conditional outcomes. Pilot results must
remain separate from synthetic aggregation.v2.

## Phase 3L · hotpot-e2e.v1

Let N be planned questions, C those with five valid routes and a valid
decision, and A the answered subset of C. Report every rate as numerator,
denominator and value. Undefined rates with zero denominator are null.
Technical completion is |C|/N. Missing or rejected routes invalidate the
question for that arm. No-vote packets and filtered packets can be valid
abstentions. Coverage is |A|/|C|, abstention is (|C|−|A|)/|C|. Selective
accuracy is Σ EM / |A|. EM and F1 average over C, assigning zero to
abstentions. Normalization lowercases, removes ASCII punctuation and the
articles a, an and the, and collapses whitespace. Token F1 is twice the
multiset token overlap divided by the sum of lengths. Mismatched yes,
no and noanswer score zero. Score the actual coordinator answer.

For gold document sets Dᵢ and the union Uᵢₖ of each site's first k chunks'
document IDs, micro recall = Σ |Dᵢ ∩ Uᵢₖ| / Σ |Dᵢ| over C. All-gold
coverage counts subset inclusion per question. Recall at 1, 5 and 10 uses
the cached ranking, including depths beyond the arm's prompt. Fact recall
requires an exact whole normalized sentence from the correct document.
Distinguish top ten, the arm's requested depth and the actual budgeted
prefix. Missing facts = annotated facts minus shown hits. No official
supporting or joint scores without explicit evidence predictions.

For successful local routes, count resolved supplied handles over distinct
cited handles and exact fact matches over cited handles. Report invalid
citation routes separately, including inherited failures. Local EM and
F1 use direct answers. A supported direct answer proxy requires EM and
every citation to match an annotated supporting sentence. Preservation
is retained supported answers / supported answers before screening.
Unsupported local claims lack relevant citations or fail direct EM.
For chain links only citation relevance is testable. Verifier rejection
is filtered / pre-screen claims. Global unsupported acceptance counts
answered decisions with wrong EM or incomplete cited gold fact coverage
over C and separately over A. These are conservative annotation proxies.
Alternative evidence may be valid. No entailment judgment is implied.

Report detected conflicts over C. Separate disagreements remaining after
Hotpot normalization from normalization-only conflicts and composition
vetoes. Gold answers do not label genuine semantic contradictions or
false alarms. Those semantic fields remain null. Separate absent votes,
nonconflicting subthreshold votes and incomplete chains. Cross-client
composition requires an accepted bridge/via path with multiple contributing
sites. Score EM on those paths and separately require full cited fact
coverage. Report per-client and pooled local outcomes, and global and
local outcomes stratified by document placement.

For paired differences average right minus left by question. At least
ten common questions enable 2,000 seeded question bootstrap draws and
percentile endpoints. Binary metrics include exploratory exact two-sided
McNemar results. No multiplicity adjustment. Questions may share evidence.
Never count sites or policy replays as independent trials. Serialized
query and response bytes are simulated per arm. Completion times and
reported usage accrue only to fresh calls. Missing token usage is flagged.
Retrieval time is recorded once per encoder and site. Resource peaks
sample process-tree RSS in bytes and device-wide VRAM in MiB by stage.

## Phase 3M · Evidence flow

Use 3L answer normalization and F1. The vote key uses the coordinator's
word normalization, which can disagree with EM (for example, articles).
Count the largest group of distinct sites agreeing on a normalized answer,
and separately the largest agreeing EM group. Exact-site counts alone
cannot establish quorum. A local support proxy requires EM, a citation
and an annotated sentence match for each cited handle. It does not
establish entailment or full coverage. Count the union of annotated
(document, sentence) pairs shown and whether a single prompt contains
all pairs. H4 reuses its source prompt. Missing routes can contribute
known prompt coverage but never count as votes or valid abstentions.

Completion divides valid decisions by planned questions. Coverage, EM
and mean F1 divide by complete decisions, counting valid abstentions
as zero. Selective EM divides by answered decisions. Empty denominators
are undefined. Local summaries use all valid routes and separately those
on questions technically complete across enabled arms. Paired differences
use their own common questions. M1 inherits M0 placement for analysis
only and has no quorum, agreement or conflict fields.

## Phase 3N · Complementary facts

The [protocol](protocols/phase-3n-protocol.md) retains 3M answer scoring and evidence
counts. N0_H4 reuses N0 prompts. N1 uses the same ranked top five and,
where feasible, the same shown prefix. Use `retrieved_facts` for depth
five. `fact_hits` in local rows is the historical top-ten retrieval
diagnostic. The union sums shown hits across exclusive document owners.
Single-prompt sufficiency requires one prompt to show every annotated
fact. Include blocked prompts with known exposure. A valid unsupported
plan shows no facts. Missing plans have no exposure observation.

H4 reason counts describe the first failing condition, ordered by empty
terms or citations, missing identifiers, missing value terms and question
overlap. Missing responses, empty claims and passes have separate counts.
The diagnostic never changes H4. Guard sources count original failures.
Inherited records have zero calls. Route bytes describe simulated question
and approved envelope sizes, including the validated plan sent to N1.
Planner bytes measure the question and plan. Replay byte counts are
hypothetical. Count generation only at its original route. Generation
timing includes template fitting on N0 and measures completion requests
on N1 and the planner. Use attempt times for the shared server cost.

Control proxy claims require local answer EM and annotated matches for
all cited handles. An N1 proxy claim requires an annotated sentence at
its cited handle. The two proxies have different meanings. Each accepted
link receives credit if at least one of its citations matches a support
fact. Also record their union, both-link hits, full coverage and incorrect
accepted paths (non-EM). Distinct sites count contributors across both
links. A citation match cannot establish the relation or its direction.

In `paired.csv` compare completion per planned question. Corrections and
regressions count EM transitions only on common complete questions.
Newly scorable and newly missing record asymmetric technical availability.
Conditional rates in the manifest use each arm's complete questions and
separately the common subset. Selective EM conditions on answered cases.
Its paired delta uses jointly answered questions. Empty rates are null.
Bound EM, F1 and coverage over all ten by assigning every missing value
zero and one. For the lower difference use candidate lower minus control
upper, reversing the endpoints for the upper difference. Bounds describe
missingness alone. Placement-specific paired rows require known placement.
An interrupted or pending question stays in the overall denominator.
