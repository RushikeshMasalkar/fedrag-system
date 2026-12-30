# Study comparison

This overview compares research questions and denominators. The
[research log](RESEARCH_LOG.md) preserves the dated decisions, controls,
authorizations and diagnostic findings. See the [registry](EXPERIMENT_REGISTRY.md)
for individual run identities.

## Integration and synthetic studies

| Stage and question | Change and workload | Observation, status and limit |
|---|---|---|
| [Setup](../ENVIRONMENT_SETUP.md) · Can the architecture run locally? | Python 3.11 lock and synthetic clients | Offline integration established, logical isolation only |
| [Local retrieval](../VALIDATION_STATUS.md) · Can BGE run on CPU? | Frozen small encoder and synthetic indexes | Live retrieval passed, ranking quality remains open |
| [Standalone generation](../VALIDATION_STATUS.md) · Can Qwen return structured answers? | One endpoint, three completions | Live checks finished, limited memory |
| [Windows integration](../VALIDATION_STATUS.md) · Can five clients generate sequentially? | Two staged five-client trials | Both retrieved, RAM guard blocked generation |
| [Kaggle migration](../results/KAGGLE_FIVE_CLIENT_PILOT.md) · Can a shared CUDA service finish? | T4, one parcel query | Live 5/5 valid packets and 1/1 correct answer, minimal scope |
| [Full development](FULL_DEVELOPMENT_PROTOCOL.md) · Does I6 tolerate conflicts? | 16-instance pilot | 119 of 128 completed, overlapping data |

### Cross-phase evidence

All live studies below use five clients, BGE-small and Qwen3-8B Q4_K_M.
[Registry rows](EXPERIMENT_REGISTRY.md) identify runs, commits, dataset
hashes and archives. Completion counts arm-question pairs. The results
have different eligibility and cannot be ranked as a single trend.

| Study and question | Synthetic workload and change | Completion and calls | Observation and limitation |
|---|---|---|---|
| [3F](FINDINGS.md) · Is retrieval sufficient? | 16 development, V1 k=1 | 16/16, 78 calls | Unsupported claims despite retrieval, one configuration |
| [3G](../ABLATION_PROTOCOL.md) · Does depth help? | 16 development, V1/V2 k=1/3/5 | 57/64, 312 calls | S14 hits 0/5 to 5/5, incomplete generation |
| [3H](PHASE3H_RESULTS.md) · Which screen preserves claims? | Five diagnostic, V1/V2 and H4/H5 | 19/30, 75 calls | H4 preserved 8/8 on three shared cases |
| [3I](PHASE3I_RESULTS.md) · Can minimal answers reduce disclosure? | Same five, V1–V3 and three screens | 32/40, 75 calls | V3 rejected 0/25. I6 retained 19/19 supported claims. Selected cases lack designed conflicts. |

[Decision history](DECISION_LOG.md) records why I6 supersedes I2 for
development. The later benchmark studies below have different scoring populations.

[Full 3I](FULL_DEVELOPMENT_RESULTS.md) used 234 calls across eight arms.
I6 retained 54/54 supported claims, with 10/15 factual EM and 16/16 strict
compliance. [Phase 3J](PHASE3J_RESULTS.md) tested fresh synthetic instances on
shared templates. Overall 318/320 completed in 780 original calls.
J2 completed 80/80 with 80/80 strict compliance, 50/75 factual EM,
50/80 coverage and five unsupported S15 local votes below quorum.

## Bounded multi-hop studies

The [clean pilot](CLEAN_PILOT.md) tested the training and scoring path
with fixtures. The [implementation audit](IMPLEMENTATION_AUDIT.md)
distinguishes that path from earlier staged inference.

| Study | Main observation |
|---|---|
| [3K](PHASE3K_RESULTS.md) | Both retrieval arms recovered 19/20 gold pages at five. Seven of ten questions had distributed evidence. |
| [3L](PHASE3L_RESULTS.md) | Six of ten questions per arm were scorable. Strict EM was 0/6. The separate failed attempt contributed no observations. |
| [3M](PHASE3M_RESULTS.md) | Six jointly scorable questions, strict EM 0/6 with and without H4, eight original title blocks. |
| [3N](PHASE3N_RESULTS.md) | Four separate receipts. Only 3/10 met the distinct-site literal conditions and 0/10 met two per link. |
| [3O](PHASE3O_RESULTS.md) | A shared extraction failure left zero verifier calls despite 22/25 annotated facts being shown. |
| [3P](PHASE3P_RESULTS.md) | One correct comparison and nine incomplete decisions. |
| [Clean Final](TRACK_A_RESULTS.md#why-restrict-the-task-to-short-factual-answers) | Investigator-reported development failure. The original receipt was unavailable at review. |

## Single-hop development

The [development ledger](TRACK_A_RESULTS.md) records the transition to
Natural Questions. The [attempt archive](NEXT_SESSION.md) separates setup
failures and interruption from completed schedules. The [diagnostic studies](README.md#diagnostic-studies)
used distinct controls and cannot be pooled with benchmark generations.

The [historical comparison](FEDRAG_BASELINE_FINAL.md#historical-development-evidence)
covers all eight measured variants. The [last paired study](TRACK_A_V5_CLOSEOUT.md)
closed architecture optimization. V4 remains the historical comparator.
The [original milestone notes](https://github.com/RushikeshMasalkar/fedrag-system/blob/7633a5380da49c9347361de6f223335673d43981/docs/research/RESEARCH_PROGRESS.md)
preserve the dates and conditions of the earlier engineering reviews.
