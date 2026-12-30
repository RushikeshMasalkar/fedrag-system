# FedRAG documentation

[Project overview](../README.md) · [Project status](../PROJECT_STATUS.md)

## Track A reference

| Reader question | Authoritative record |
|---|---|
| How do the clients, coordinator and scorer interact? | [System architecture and query sequence](system-architecture.md) |
| How do I install the locked environment? | [Setup](setup.md) |
| What counts as a correct or complete answer? | [Evaluation design and metrics](evaluation.md) |
| What passed and what failed? | [Engineering closeout](research/FEDRAG_BASELINE_FINAL.md) |
| What changed for individual questions? | [V4 and V5 paired analysis](research/TRACK_A_V5_CLOSEOUT.md) |
| How can I verify the releases without inference? | [Reproducibility guide](reproducibility.md) |
| Where are the earlier results and protocols? | [Research index](research/README.md) |

The reference implementation uses five logical clients on one host.
The final development decision is closed. Some frozen protocols and
notebooks describe work as pending, blocked or approved at their date
of publication. The [authorization record](research/TRACK_A_V5_AUTHORIZATION.md)
and [freeze decision](research/TRACK_A_FREEZE.md) establish their final status.
No historical command grants execution authority.

## Framework archive

These records describe other execution paths and earlier environments.
The public offline checks require none of the external resources below.

| Topic | Historical documents |
|---|---|
| Design | [Initial decisions](design-history.md) · [Locality and privacy](PRIVACY_AND_LOCALITY.md) · [Federated training](FEDERATED_TRAINING.md) |
| Planning | [Datasets](DATASETS.md) · [Models](MODELS.md) · [Compute](COMPUTE_REQUIREMENTS.md) · [Resource checklist](MANUAL_RESOURCES.md) |
| Integration | [Workstation audit](ENVIRONMENT_SETUP.md) · [LM Studio and WSL](LM_STUDIO_WSL_INTEGRATION.md) · [Validation checkpoint](VALIDATION_STATUS.md) |
| Experiments | [CLI profiles](EXPERIMENTS.md) · [Synthetic metrics](METRICS.md) · [Curated comparison](synthetic-comparison.json) |
| First pilots | [Kaggle setup](KAGGLE_SETUP.md) · [Five-client report](results/KAGGLE_FIVE_CLIENT_PILOT.md) · [Multi-scenario study](MULTI_SCENARIO_EVALUATION.md) |
| Grounded generation | [V2 baseline](BASELINE_V2.md) · [Ablation design](ABLATION_PROTOCOL.md) |

The [pre-consolidation CLI and API examples](https://github.com/RushikeshMasalkar/fedrag-system/blob/7633a5380da49c9347361de6f223335673d43981/README.md#run-in-ubuntu-wsl2)
and [host and pilot snapshots](https://github.com/RushikeshMasalkar/fedrag-system/blob/7633a5380da49c9347361de6f223335673d43981/PROJECT_STATUS.md#historical-implementation-audit)
remain available at the original engineering checkpoint.

## Maintaining the record

Keep runtime paths stable. The [V4 specification](../scripts/track_a.py)
includes source, scripts, prompts, configuration and dependency metadata.
The [V5 assembler](../experiments/v5/build.py) reads a historical Git tree,
patches and the exact bytes of the [development amendment](research/TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md).
The [notebook checker](../experiments/v5/publish.py) verifies that assembly
independently. All 24 notebook files are historical artifacts. Preserve
their filenames, bytes and disabled approvals.

Uppercase research identifiers remain stable for notebook links, tests,
registry tools and citations in frozen protocols. The similarly named
[synthetic configuration](research/BASELINE_CONFIGURATION.md) and
[phase metrics](research/METRIC_DEFINITIONS.md) describe different studies
from the Track A guides. Keep receipts, model files, private paths, raw
text and generated reports outside Git.
