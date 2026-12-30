# Phase 3J · Prospective instance-level evaluation

**Planned, no live results.** Test whether the [frozen I6](baseline/i6-freeze-record.md)
preserves supported answers and follows strict abstention rules on new
instances. We expect H4 to remove unsupported votes relative to J1 while
preserving more supported votes than the relation screen. No numerical
acceptance threshold is set. Keep this protocol fixed after observing results.

## Population and controls

Use synthetic-3f-v1 standard construction with seed 20261220. The prior
standard study seed 20261219 passed the query entity check but failed the
broader development overlap audit. The next seed passed before inference.
The planner checks zero exact query, document and alphanumeric identifier
intersections with seed 42 development. Opaque routing prefixes replace
scenario names. Only question and local ranked evidence enter the model.
Annotations remain in fixture validation and scoring. Shared templates,
vocabulary, role patterns and answer palette limit independence to fresh
instances. Dataset fingerprint including routing metadata is
`9994ca823f673f3de425e28345fdf47e36dcd1e75182b1aef594c89b6e2345f2`.

Five instances each cover S01 full support, S02–05 decreasing support,
S06 absent evidence, S07–09 designed contradictions, S10 empty clients,
S11 near matches, S12 updates, S13 duplicates, S14 paraphrases and S15
distributed links. Five additional S12 updates share their original entity.
Total 80 questions, 16 independent corpus versions and 2,250 documents.
Each version uses five separate stores and indexes. Preserve every case.

| Arm | Historical route | Role |
|---|---|---|
| J0 | I0, V1 k=1 | Unverified historical comparison |
| J1 | I5, minimal V3 k=5 | Unverified generation control |
| J2 | I6, H4 on J1 | Primary strict baseline |
| J3 | I7, relation screen on J1 | Alternative verifier |

J0 versus J2 changes several factors. J1 versus J2 isolates H4.
J2 versus J3 contrasts filtering on identical approved events. Replay
strict, majority and supermajority without generating additional claims.

## Analysis

Use [aggregation.v2 and existing local definitions](METRIC_DEFINITIONS.md).
Primary J2 strict measures are fixed strict compliance per complete decision,
supported preservation among supported J1 answers on shared complete
questions, unsupported acceptance per decision and per accepted answer,
and technical completion per 80 planned questions. Secondary measures
include factual EM, selective accuracy, coverage, conflict precision and
recall, false conflict rate, both abstention rates, retrieval recall,
citation coverage and relevance, unique tokens, time, bytes and memory.

Report raw sums and eligible counts, pooled rates, scenario summaries and
equal-scenario means where defined. Empty stores abstain without generation.
Privacy rejection or any failed client invalidates the observation and all
dependent replays. Report complete, matched and planned results separately.
Use worst/best missing-case bounds for fixed compliance and unsupported
acceptance. Unanswerable cases have no factual EM. Never impute safe outcomes.

Use paired_metrics.csv for matched right-minus-left comparisons on strict
J0/J2, J1/J2, J2/J3 and J2 strict versus each alternate policy. The unit
is a question with its clients and shared generation events kept together.
Resample scenario clusters with replacement 2,000 times, seed 42, percentile
95% intervals when at least ten clusters remain. Keep S12 versions together.
For binary outcomes calculate two-sided exact McNemar on discordant original
instances only, excluding second S12 measurements. Report binary_n separately.
F1 uses bootstrap only. P-values are unadjusted exploratory diagnostics across
multiple comparisons. No confirmatory significance claims. Shared templates
and few clusters limit precision. For zero observed unsupported acceptances
show 1 − 0.05^(1/n) as an illustrative one-sided 95% independent-binomial
upper limit over n completed decisions. Dependence can invalidate nominal
coverage. Zero observed events cannot establish zero risk.

## Execution and preservation

Use the [notebook](../../notebooks/FedRAG_Phase3J_Heldout_Kaggle.ipynb)
in order on a T4 with Internet. Cells 1–5 cover consent, diagnostics,
checkout and setup. Cell 6 checks dependencies, freeze and workload before
downloads. Cells 7–13 verify weights, backend, plan, resources, smoke and
regression. Cell 14 runs and verifies the final archive with a download
link even for partial results. Cells 15–23 inspect scores, comparisons,
resources and figures, verify again and clean up.

Two generation arms each have 400 routes and ten empty skips. Maximum
780 study calls, one separate smoke and five regression calls, 320
observations and 960 scored policy decisions. Allow 20 GiB free and
about 64 study minutes from 881.52 seconds per 234 calls plus 30% margin.
Setup, downloads and checks are extra. Estimate only.

Download progress ZIPs from fedrag-results every 40 recorded observations.
They contain sanitized checkpoint data only. /kaggle/working is temporary.
Save the final ZIP and digest immediately. For a restart mount the trusted
latest ZIP and set RESUME_FROM to its path. Signature, record digest,
pairing and cumulative budget checks reject incompatible state. Completed
and failed recorded routes remain fixed. Uncheckpointed work after the
last saved snapshot cannot be recovered. Account for lost attempts separately
and disclose any restart. Never pool duplicate observations.
