# Research history and evidence

[Documentation](../README.md) · [Study comparison](RESEARCH_PROGRESS.md) · [Research log](RESEARCH_LOG.md) · [Decision log](DECISION_LOG.md) · [Findings](FINDINGS.md) · [Experiment registry](EXPERIMENT_REGISTRY.md)

## Final development decision

The [engineering closeout](FEDRAG_BASELINE_FINAL.md) records the completed
implementation and failed development acceptance. Architecture B V4 is
the historical comparator. V5 was the final candidate. Optimization is
closed, the scientific freeze was not approved and formal evaluation is
outstanding. No experimental authority remains.

| Question | Evidence |
|---|---|
| What was fixed before measurement? | [Track A preregistration](TRACK_A_PREREGISTRATION.md) · [Final amendment](TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md) |
| What was actually run? | [Attempt archive](NEXT_SESSION.md) · [Development ledger](TRACK_A_RESULTS.md) · [V5 authorization consumed](TRACK_A_V5_AUTHORIZATION.md) |
| How did the final candidate compare? | [Paired results](TRACK_A_V5_CLOSEOUT.md) · [Freeze record](TRACK_A_FREEZE.md) |
| What can be reproduced? | [Release identities](../reproducibility.md) · [Study limitations](LIMITATIONS.md) |

The pending and blocked states inside the amendment, earlier protocols
and notebook plans are historical. The [native check](../reproducibility.md#native-gate)
later passed. The separate V5 authorization was used once. Original
attempts and partial receipts remain separate from completed measurements.

## Diagnostic studies

These investigations have distinct populations and decision rules.
They do not add Natural Questions observations to the final comparison.

| Investigation | Design and evidence | Outcome |
|---|---|---|
| Post-decision diagnostics | [Privacy review](TRACK_A_DIAGNOSTIC_REVIEW.md) | Limits on what sanitized records reveal |
| Evidence ordering | [Protocol](TRACK_A_EVIDENCE_SELECTION_PROTOCOL.md) · [Results](TRACK_A_EVIDENCE_SELECTION.md) · [Before and after fitting](TRACK_A_SELECTION_TABLES.md) | `OPTION_B_REJECTED` |
| Citation order | [Design](TRACK_A_CITATION_FIRST.md) · [Server grammar](TRACK_A_SERVER_GRAMMAR.md) · [Behavior and infrastructure](TRACK_A_CITATION_BEHAVIOR.md) · [Paired closeout](TRACK_A_CITATION_CLOSEOUT.md) | Two setup stops, then an inconclusive comparison |
| Relation verification | [Protocol](TRACK_A_VERIFIER_PROTOCOL.md) · [Results](TRACK_A_VERIFIER_RESULTS.md) | Held after false rejections |
| Clause verification | [Protocol](TRACK_A_CLAUSE_PROTOCOL.md) · [Results](TRACK_A_CLAUSE_RESULTS.md) | Held on both external panels |
| Literal grounding | [Protocol](TRACK_A_GENERATION_GROUNDING_PROTOCOL.md) · [Offline prototype](TRACK_A_GENERATION_GROUNDING.md) | Engineering feasibility preceded the measured V5 failure |

## Earlier studies

Read each result against its own protocol. The [architecture variants](ARCHITECTURE.md),
[implementation audit](IMPLEMENTATION_AUDIT.md) and [metric definitions](METRIC_DEFINITIONS.md)
describe the systems in use at the time. The [I6 configuration](BASELINE_CONFIGURATION.md)
and [I6 freeze](BASELINE_FREEZE.md) apply to synthetic evaluation only.

| Study | Design or archived runbook | Evidence |
|---|---|---|
| 3F–3G | [Multi-scenario](../MULTI_SCENARIO_EVALUATION.md) · [Ablations](../ABLATION_PROTOCOL.md) | [Findings](FINDINGS.md) |
| 3H | [Diagnostic arms](ARCHITECTURE.md#phase-3h) | [Results](PHASE3H_RESULTS.md) |
| 3I | [Protocol](PHASE3I_PROTOCOL.md) · [Full development](FULL_DEVELOPMENT_PROTOCOL.md) | [Diagnostic](PHASE3I_RESULTS.md) · [Development](FULL_DEVELOPMENT_RESULTS.md) |
| 3J | [Synthetic held-out protocol](PHASE3J_HELDOUT_PROTOCOL.md) | [J2 complete, overall partial](PHASE3J_RESULTS.md) |
| Clean pilot | [Protocol](CLEAN_PILOT.md) · [Test fixture](extensions/SYNTHETIC_RESTORE.md) | [Engineering audit](IMPLEMENTATION_AUDIT.md) |
| 3K | [Retrieval](PHASE3K_PROTOCOL.md) · [Runbook](PHASE3K_KAGGLE.md) | [Retrieval tie](PHASE3K_RESULTS.md) |
| 3L | [End-to-end](PHASE3L_PROTOCOL.md) · [Runbook](PHASE3L_KAGGLE.md) | [Partial results and scoring repair](PHASE3L_RESULTS.md) |
| 3M | [Evidence flow](PHASE3M_PROTOCOL.md) · [Runbook](PHASE3M_KAGGLE.md) | [Partial diagnostic](PHASE3M_RESULTS.md) |
| 3N | [Composition](PHASE3N_PROTOCOL.md) · [Runbook](PHASE3N_KAGGLE.md) | [Four separate receipts](PHASE3N_RESULTS.md) |
| 3O | [Verification](PHASE3O_PROTOCOL.md) · [Runbook](PHASE3O_KAGGLE.md) | [Shared extraction failure](PHASE3O_RESULTS.md) |
| 3P | [Row selection and runbook](PHASE3P_PROTOCOL.md) | [Partial result](PHASE3P_RESULTS.md) |
| Clean Final | [Protocol and import](CLEAN_FINAL.md) | [Investigator-reported shortfall](TRACK_A_RESULTS.md#why-restrict-the-task-to-short-factual-answers), original receipt unavailable at review |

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
