# FedRAG documentation

[Project overview](../README.md) · [Project status](../PROJECT_STATUS.md) · [Notebook archive](../notebooks/README.md) · [Contributing](../CONTRIBUTING.md)

## Track A reference

| Reader question | Authoritative record |
|---|---|
| How do the clients, coordinator and scorer interact? | [System architecture and query sequence](system-architecture.md) |
| How do I install the locked environment? | [Setup](setup.md) |
| What counts as a correct or complete answer? | [Evaluation design and metrics](evaluation.md) |
| What passed and what failed? | [Engineering closeout](research/FEDRAG_BASELINE_FINAL.md) |
| What changed for individual questions? | [V4 and V5 paired analysis](research/results/track-a-v5-closeout.md) |
| How can I verify the releases without inference? | [Reproducibility guide](reproducibility.md) |
| Where does a query become a decision? | [Implementation map](system-architecture.md#implementation-map) · [Regression tests](../tests/test_track_a_arch_b.py) |
| Where are the earlier results and protocols? | [Research index](research/README.md) |

The reference implementation uses five logical clients on one host.
The final development decision is closed. Some frozen protocols and
notebooks describe work as pending, blocked or approved at their date
of publication. The [authorization record](research/baseline/track-a-v5-authorization.md)
and [freeze decision](research/baseline/track-a-freeze-record.md) establish their final status.
No historical command grants execution authority.

## Framework archive

These records describe other execution paths and earlier environments.
The public offline checks require none of the external resources below.

| Topic | Historical documents |
|---|---|
| Design | [Initial decisions](design-history.md) · [Locality and privacy](privacy-and-locality.md) · [Federated training](federated-training.md) |
| Planning | [Datasets](datasets.md) · [Models](models.md) · [Compute](compute-requirements.md) · [Resource checklist](compute-requirements.md#historical-resource-checklist) |
| Integration | [Workstation audit](workstation-audit.md) · [LM Studio and WSL](lm-studio-wsl-integration.md) · [Validation checkpoint](validation-history.md) |
| Experiments | [CLI profiles](experiments.md) · [Synthetic metrics](METRICS.md) · [Curated comparison](synthetic_comparison.json) |
| First pilots | [Kaggle setup](KAGGLE_SETUP.md) · [Five-client report](research/results/kaggle-five-client-pilot.md) · [Multi-scenario study](MULTI_SCENARIO_EVALUATION.md) |
| Grounded generation | [V2 baseline](baseline-v2.md) · [Ablation design](ABLATION_PROTOCOL.md) |

The [pre-consolidation CLI and API examples](https://github.com/RushikeshMasalkar/fedrag-system/blob/7633a5380da49c9347361de6f223335673d43981/README.md#run-in-ubuntu-wsl2)
and [host and pilot snapshots](https://github.com/RushikeshMasalkar/fedrag-system/blob/7633a5380da49c9347361de6f223335673d43981/PROJECT_STATUS.md#historical-implementation-audit)
remain available at the original engineering checkpoint.

## Historical filenames

Some filenames are part of published interfaces. The [Track A planner](../scripts/track_a.py)
hashes paths and bytes. The [V5 assembler](../experiments/v5/build.py) uses the
[frozen amendment](research/TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md) whose four
relative links must continue to resolve. The [ordering protocol](research/TRACK_A_EVIDENCE_SELECTION_PROTOCOL.md)
has its own [digest check](../tests/test_track_a_selection.py).

The [report exporter](../src/fedrag/comparison.py) reads the synthetic metrics,
ablation design, phase metrics and 3I and 3J protocols by filename. The
[registrar](../scripts/register_experiment.py) addresses the registry directly.
Original notebooks link to the Kaggle setup, multi-scenario study, ablation
design and 3K and 3L runbooks. Use the titles in these indexes when citing
them. The [release checks](reproducibility.md) describe which evidence a
public checkout can verify.
