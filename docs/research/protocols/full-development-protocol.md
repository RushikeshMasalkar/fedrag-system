# Full development pilot · historical protocol

[Completed study record](../results/full-development-results.md) · Partial overall, 119/128 observations.

Use the [Phase 3I notebook](../../../notebooks/FedRAG_Phase3I_Kaggle.ipynb)
on a T4 with Internet. Start a separate session without a diagnostic checkpoint.

```python
PROFILE = "pilot"
ALLOW_LARGE_RUN = True
RUN_HELDOUT = False
MODE = "experiment"
CLIENTS = 5
CONFIRM_SYNTHETIC_ONLY = True
REQUIRE_GPU = True
ALLOW_MODEL_DOWNLOADS = True
RESUME = True
RESUME_FROM = None
```

The offline planner confirmed seed 42, 450 synthetic documents, 15
categories and 16 instances. The dataset fingerprint is
`b0ad8941d58bc454519c3a3fadc573c6ef584d40563107c419759eb72b84fba3`.
Reproduce the plan from the repository root without starting inference.

```bash
bash run run --offline --frozen --no-sync python scripts/run_scenario_evaluation.py plan --profile pilot --arms I0 I1 I2 I3 I4 I5 I6 I7 --replay --allow-large
```

Keep the [eight arms](../PHASE3I_PROTOCOL.md) fixed for 128 observations.
Three configurations each have 80 routes and two empty-store skips,
giving at most 234 study calls. Five verifier arms reuse outputs. Three
policies score at most 384 decisions. Count one smoke and five regression
calls separately. Preserve incomplete cases and the sanitized archive.

## Predefined analysis

1. I2 versus I6 holds H4 and k=5 fixed. Compare V2 and V3 original rejection
   counts per 80 routes, technical completion per 16 and matched policy agreement.
2. I5 versus I6 isolates H4. Measure unsupported rejection recall, supported
   preservation, incorrect abstention and coverage on linked events.
3. I6 versus I7 tests whether relation screening loses supported claims
   or reduces unsupported acceptance on the same generation events.
4. Replay strict, majority and supermajority on identical packet sets.
   Compare answerable EM, coverage, policy compliance, correct abstention,
   conflict precision and recall, and unsupported global acceptance.

Use [defined denominators](../METRIC_DEFINITIONS.md), complete cases, paired
intersections and planned risk bounds. Report unique tokens, calls, latency,
verification and replay time, memory peaks and simulated bytes. Inspect
low support (S04–05), genuine conflicts (S07–09), empty stores (S10),
changed records (both S12 variants), duplicates (S13) and distributed
facts (S15). Repeated documents cannot supply additional client votes.

Report diagnostic overlap separately. The pilot includes the five selection
cases and cannot independently confirm I6. Review failures before deciding
whether to freeze a configuration. Leave the independent 80 questions closed.
