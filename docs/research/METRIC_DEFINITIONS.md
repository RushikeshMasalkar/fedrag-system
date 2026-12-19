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

[Phase 3I](PHASE3I_RESULTS.md) completed 32/40 technical observations.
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

[The pilot protocol](CLEAN_PILOT.md) defines local top-k chunk unions,
micro document and sentence recall, citation relevance and matched
question statistics. Denominators include missing gold documents and
exclude failed decisions from conditional outcomes. Pilot results must
remain separate from synthetic aggregation.v2.
