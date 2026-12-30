# Research history and evidence

[Documentation](../README.md) · [Notebooks](../../notebooks/README.md) · [Study comparison](research-progress.md) · [Research log](research-log.md) · [Decision log](decision-log.md) · [Findings](results/findings.md) · [Experiment registry](EXPERIMENT_REGISTRY.md)

## Final development decision

The [engineering closeout](FEDRAG_BASELINE_FINAL.md) records the completed
implementation and failed development acceptance. Architecture B V4 is
the historical comparator. V5 was the final candidate. Optimization is
closed, the scientific freeze was not approved and formal evaluation is
outstanding. No experimental authority remains.

| Question | Evidence |
|---|---|
| What was fixed before measurement? | [Track A preregistration](TRACK_A_PREREGISTRATION.md) · [Final amendment](TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md) |
| What was actually run? | [Attempt archive](archive/attempt-history.md) · [Development ledger](TRACK_A_RESULTS.md) · [V5 authorization consumed](baseline/track-a-v5-authorization.md) |
| How did the final candidate compare? | [Paired results](results/track-a-v5-closeout.md) · [Freeze record](baseline/track-a-freeze-record.md) |
| What can be reproduced? | [Release identities](../reproducibility.md) · [Study limitations](limitations.md) |

The pending and blocked states inside the amendment, earlier protocols
and notebook plans are historical. The [native check](../reproducibility.md#native-gate)
later passed. The separate V5 authorization was used once. Original
attempts and partial receipts remain separate from completed measurements.

## Browse by record type

| Location | Contents |
|---|---|
| [Baseline](baseline/) | I6 configuration, freeze decisions and consumed V5 authorization |
| [Protocols](protocols/) | Earlier development designs, including the HotpotQA series |
| [Results](results/) | Pilot reports, partial outcomes and the final paired comparison |
| [Diagnostics](diagnostics/) | Selection, verification, citation and literal grounding studies |
| [Archive](archive/) | Implementation history, superseded runbooks and interrupted attempts |

Some [historical paths](../README.md#historical-filenames) remain at this level.
The tables below pair these records with the relevant study.

## Diagnostic studies

These investigations have distinct populations and decision rules.
They do not add Natural Questions observations to the final comparison.

| Investigation | Design and evidence | Outcome |
|---|---|---|
| Post-decision diagnostics | [Privacy review](diagnostics/track-a-diagnostic-review.md) | Limits on what sanitized records reveal |
| Evidence ordering | [Protocol](TRACK_A_EVIDENCE_SELECTION_PROTOCOL.md) · [Results](diagnostics/track-a-evidence-selection.md) · [Before and after fitting](diagnostics/track-a-selection-tables.md) | `OPTION_B_REJECTED` |
| Citation order | [Design](diagnostics/track-a-citation-first.md) · [Server grammar](diagnostics/track-a-server-grammar.md) · [Behavior and infrastructure](diagnostics/track-a-citation-behavior.md) · [Paired closeout](diagnostics/track-a-citation-closeout.md) | Two setup stops, then an inconclusive comparison |
| Relation verification | [Protocol](diagnostics/track-a-verifier-protocol.md) · [Results](diagnostics/track-a-verifier-results.md) | Held after false rejections |
| Clause verification | [Protocol](diagnostics/track-a-clause-protocol.md) · [Results](diagnostics/track-a-clause-results.md) | Held on both external panels |
| Literal grounding | [Protocol](TRACK_A_GENERATION_GROUNDING_PROTOCOL.md) · [Offline prototype](diagnostics/track-a-generation-grounding.md) | Engineering feasibility preceded the measured V5 failure |

## Earlier studies

Read each result against its own protocol. The [architecture variants](archive/architecture-history.md),
[implementation audit](archive/implementation-audit.md) and [metric definitions](METRIC_DEFINITIONS.md)
describe the systems in use at the time. The [I6 configuration](baseline/baseline-configuration.md)
and [I6 freeze](baseline/i6-freeze-record.md) apply to synthetic evaluation only.

| Study | Design or archived runbook | Evidence |
|---|---|---|
| 3F–3G | [Multi-scenario](../MULTI_SCENARIO_EVALUATION.md) · [Ablations](../ABLATION_PROTOCOL.md) | [Findings](results/findings.md) |
| 3H | [Diagnostic arms](archive/architecture-history.md#phase-3h) | [Results](results/phase-3h-results.md) |
| 3I | [Protocol](PHASE3I_PROTOCOL.md) · [Full development](protocols/full-development-protocol.md) | [Diagnostic](results/phase-3i-results.md) · [Development](results/full-development-results.md) |
| 3J | [Synthetic held-out protocol](PHASE3J_HELDOUT_PROTOCOL.md) | [J2 complete, overall partial](results/phase-3j-results.md) |
| Clean pilot | [Protocol](protocols/clean-pilot-protocol.md) · [Test fixture](archive/synthetic-restore.md) | [Engineering audit](archive/implementation-audit.md) |
| 3K | [Retrieval](protocols/phase-3k-protocol.md) · [Runbook](PHASE3K_KAGGLE.md) | [Retrieval tie](results/phase-3k-results.md) |
| 3L | [End-to-end](protocols/phase-3l-protocol.md) · [Runbook](PHASE3L_KAGGLE.md) | [Partial results and scoring repair](results/phase-3l-results.md) |
| 3M | [Evidence flow](protocols/phase-3m-protocol.md) · [Runbook](archive/phase-3m-kaggle.md) | [Partial diagnostic](results/phase-3m-results.md) |
| 3N | [Composition](protocols/phase-3n-protocol.md) · [Runbook](archive/phase-3n-kaggle.md) | [Four separate receipts](results/phase-3n-results.md) |
| 3O | [Verification](protocols/phase-3o-protocol.md) · [Runbook](archive/phase-3o-kaggle.md) | [Shared extraction failure](results/phase-3o-results.md) |
| 3P | [Row selection and runbook](protocols/phase-3p-protocol.md) | [Partial result](results/phase-3p-results.md) |
| Clean Final | [Protocol and import](protocols/clean-final-protocol.md) | [Investigator-reported shortfall](TRACK_A_RESULTS.md#why-restrict-the-task-to-short-factual-answers), original receipt unavailable at review |

The original 3M runbook and Clean Final protocol describe measurements
as pending. The table above distinguishes the registered 3M partial result
from the unverified Clean Final report. The latter indicated that
confirmation was skipped. Similarly, the model-free and prototype records
describe the evidence available before the subsequent citation-order
comparison and V5 pilot.

## Registry conventions

The [historical registrar](../../scripts/register_experiment.py) supports
specific archive formats. Its `--dry-run` mode previews a row and detects
duplicate run IDs. Check external and member hashes, identity, original
versus replay calls and denominators before recording a compatible result.
Keep the ZIP private. See the [original registration instructions](https://github.com/RushikeshMasalkar/fedrag-system/blob/7633a5380da49c9347361de6f223335673d43981/docs/research/README.md#registering-a-run).

A research entry records the date, run ID, commits and verification
status, hypothesis and controls, dataset and model revisions, hardware
and budget, planned and observed counts, inherited records, denominators,
timings, evidence and negative findings. Preserve uncertainty, alternative
explanations and the decision made at the time.
