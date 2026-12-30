# Phase 3G · Controlled ablations

Read [grounded answer study](baseline-v2.md) for the history and notebook procedure and [synthetic metric definitions](METRICS.md) for the inherited metric definitions. The study compares interventions on fixed synthetic records. Freeze configuration choices before opening held-out scores.

## Design

| Arm | Contract | Hybrid k | Contrast |
|---|---|---:|---|
| E0 | V1 | 1 | Original direct answer and strict reduction |
| E1 | Grounded V2 | 1 | Prompt effect against E0 |
| E2 | Grounded V2 | 3 | Depth effect against E1 |
| E3 | Grounded V2 | 5 | Depth effect against E1 |
| E4 | E1 with optional local filter | 1 | Paired postprocessing of E1, no extra generation |
| E5 | Policy replay | inherited | Strict, majority and supermajority within each selected arm |
| IR | None | 1 | Dense, BM25 and hybrid rankings through the candidate pool, no generation |

E5 is a policy dimension in aggregation_metrics.csv and policy_metrics.csv. Primary summaries always select strict. To compare alternative reductions use the policy column. Do not add E4 token counts to E1 or sum repeated index measurements across arms. E4 copies E1 inference costs, including local screening when enabled, and replaces packet sizes and reduction time. Its timings are a reconstruction. Measure verifier_s separately. Model requests run sequentially in arm order. Repeated prompts can have different opaque handles across independent rebuilds. Cache order may affect latency.

The original development fingerprint is `b0ad8941d58bc454519c3a3fadc573c6ef584d40563107c419759eb72b84fba3` at seed 42. All 15 [distributions](MULTI_SCENARIO_EVALUATION.md) are retained, including the separate S12 versions. The held-out profile uses five questions per category and five additional S12 versions at seed 20261219. It rejects any target identifier shared with development. Templates, value vocabulary and scenario designs are shared. This tests new entity and fact assignments, with no claim of independent real-world sampling.

Each arm reads a prefix of the same sealed rankings. The baseline uses the pinned CPU FAISS flat index, NumPy BM25 ordering and reciprocal rank fusion with score sum of 1/(60 + one-based rank). Equal fusion scores preserve first appearance, dense before lexical. Document insertion order is seeded. Equal component scores follow the pinned library order. Document metrics retain the first occurrence of each ID. The synthetic records fit one chunk each. Distinct duplicate record IDs retain provenance and cannot create extra client votes. Requested k and returned window size appear in retrieval rows. Generation effective_k counts whole passages retained after token budgeting. shown_hit measures whether any retained passage is gold, conditional on local gold and a known depth. This separates ranking misses from budget exclusions.

## Independent voting

Let N = 5, m = 2, V the number of nonempty valid direct answers and n(x) the number of distinct clients supplying normalized value x. Every valid packet is either an abstention or one claim. Multiple citations from one client count once. Duplicate senders and invalid packets cannot vote. A technical failure makes the global observation incomplete for every policy. Empty evidence yields a valid abstention. Ties and no votes yield abstention.

* Strict accepts x only when n(x) ≥ m and no other value has votes.
* Majority accepts x when n(x) ≥ max(m, floor(V/2) + 1). Abstainers leave the denominator.
* Supermajority accepts x when n(x) ≥ max(m, ceil(2N/3)), which requires four clients. Abstainers remain in N.

Conflict is observed whenever two distinct values receive votes, even when a policy accepts a winner. A conflict flag alone does not reveal which record is correct. All decisions use only approved packets. The synthetic reference and judgments enter scoring after primary inference. Replay never consumes a label.

## Interpretation and denominators

* The global EM, token F1, coverage, selective accuracy, support and abstention rules follow METRICS.md. policy_ok always evaluates the original strict target. policy_specific_ok evaluates the ideal decision for that policy on the designed votes. In S07–S09 the designated reference has at least as many votes as any alternative. In S15 neither partial fact constitutes a vote. Correct and incorrect abstention fields retain strict eligibility across policies. Unsupported acceptance requires fewer independently supported votes than the accepting rule requires. Strict quorum is measured before veto. For alternatives quorum indicates reaching their winning threshold.
* Local EM uses complete local targets. Local token F1 uses normalized multiset overlap on the same targets, assigning zero to abstentions. claim_supported and unsupported condition on valid nonempty claims. A correct local value must also have a relevant citation to count as supported. Neither handle validity nor agreement alone is factual evidence.
* For local abstention the positive target is no complete local fact. For conflict the positive target is designed disagreement. TP, FP, FN and TN are reported for eligible packets or complete decisions. Precision is TP/(TP+FP), recall TP/(TP+FN), F1 2TP/(2TP+FP+FN), false positive rate FP/(FP+TN). These diagnostics include explicit sums and denominators. Empty denominators give null. Technical failures never become intentional abstentions.
* denominator_metrics.csv gives pooled sums and eligible counts for route, retrieval, decision and query means. Component observations remain in the respective CSVs. Recall micro weights gold documents, macro averages eligible routes. Scenario macro weights each eligible scenario equally. Totals, peaks and quantiles are descriptive measurements. Inspect token totals for missing usage. actual_calls counts attempted completion requests in this invocation, including interrupted routes, excluding smoke, regression and token counting. Timing units are seconds, VRAM uses MiB and host memory uses bytes.
* comparison_metrics.csv reports right minus left on matched eligible IDs, including client ID for local observations. Selective and unsupported comparisons require eligibility in both arms, so they may differ from subtracting the pooled rates. Read coverage alongside accuracy. With at least 40 matched questions and 10 categories, sample entire scenario clusters with replacement 2,000 times at seed 42. Take the 2.5% and 97.5% empirical endpoints of the pooled differences. Both S12 versions and all client routes stay together. These exploratory bounds describe sensitivity to the mix of scenarios. The pilot provides counts and differences only. Do not infer statistical significance.
* The ZIP contains reviewed numeric tables, per-arm configuration and summaries, failure codes, a sanitized checkpoint, markdown and SVG figures. High-resolution PNG accompanies SVG where system Cairo and librsvg are available. SHA256SUMS covers every other archive member. No raw votes are available for later policy changes.

## Offline commands

From the project root use the existing environment.

```bash
export UV_OFFLINE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
bash run run --no-sync python scripts/run_scenario_evaluation.py plan --arms E0 E1 E2 E3 --compare --replay
bash run run --no-sync python scripts/run_scenario_evaluation.py plan --profile standard --arms E1 E4 --replay
bash run run --no-sync python scripts/run_scenario_evaluation.py plan --arms IR
bash run run --no-sync pytest -q
bash run run --no-sync ruff check .
bash run run --no-sync mypy src
```
