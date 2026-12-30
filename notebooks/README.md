# Historical notebooks

[Research index](../docs/research/README.md) · [Offline checks](../docs/reproducibility.md) · [Project status](../PROJECT_STATUS.md)

**All 24 entries are archival.** No run, retry, resume, model download or
Kaggle allocation is authorized. Leave cells, filenames and approval controls
unchanged. A notebook describes its publication checkpoint. Follow the
evidence link for the later disposition. A file can cover multiple attempts.

The study link opens the original notebook. The design and outcome links
open public records. Filenames are shown in full for matching local copies.

## Natural Questions · Track A development

| Study and original filename | Purpose | Design | Outcome |
|---|---|---|---|
| [Original V1](FedRAG_Track_A_Kaggle.ipynb)<br>`FedRAG_Track_A_Kaggle.ipynb` | Bounded short answers | [Protocol](../docs/research/TRACK_A_PREREGISTRATION.md) | [Failed acceptance](../docs/research/TRACK_A_RESULTS.md#verified-initial-development--23-december-2026) |
| [Corrected](FedRAG_Track_A_Corrected_Kaggle.ipynb)<br>`FedRAG_Track_A_Corrected_Kaggle.ipynb` | Screen extractive support | [Protocol](../docs/research/TRACK_A_PREREGISTRATION.md) | [All 50 proposals rejected](../docs/research/TRACK_A_RESULTS.md#how-all-50-proposals-were-lost) |
| [Candidate B](FedRAG_Track_A_Candidate_B_Kaggle.ipynb)<br>`FedRAG_Track_A_Candidate_B_Kaggle.ipynb` | Restore historical H4 | [Protocol](../docs/research/TRACK_A_PREREGISTRATION.md) | [Failed acceptance](../docs/research/TRACK_A_RESULTS.md#research-checkpoint) |
| [Architecture B v2.1](FedRAG_Track_A_Arch_B_Kaggle.ipynb)<br>`FedRAG_Track_A_Arch_B_Kaggle.ipynb` | Trace failed routes | [Protocol](../docs/research/TRACK_A_PREREGISTRATION.md) | [Failed acceptance](../docs/research/TRACK_A_RESULTS.md#diagnostic-pilot-closeout) |
| [Architecture B V3](FedRAG_Track_A_Arch_B_v3_Kaggle.ipynb)<br>`FedRAG_Track_A_Arch_B_v3_Kaggle.ipynb` | Test positional citations | [Protocol](../docs/research/TRACK_A_PREREGISTRATION.md) | [Failed acceptance](../docs/research/TRACK_A_RESULTS.md#v3-p0-pilot-closeout) |
| [Architecture B V4](FedRAG_Track_A_Arch_B_v4_Kaggle.ipynb)<br>`FedRAG_Track_A_Arch_B_v4_Kaggle.ipynb` | Recheck citation choice | [Protocol](../docs/research/TRACK_A_PREREGISTRATION.md#authorized-v4-p2-pilot) | [Comparator, failed gates](../docs/research/TRACK_A_RESULTS.md#v4-p2-pilot-closeout) |
| [Architecture B V5](FedRAG_Track_A_Arch_B_v5_Kaggle.ipynb)<br>`FedRAG_Track_A_Arch_B_v5_Kaggle.ipynb` | Require a unique literal | [Protocol](../docs/research/TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md) | [Final candidate, failed gates](../docs/research/results/track-a-v5-closeout.md) |

The unversioned Architecture B file now contains v2.1. See the
[attempt history](../docs/research/archive/attempt-history.md) for earlier
setup stops, interruption and the first completed v1 run.

## Invented evidence · citation order

| Study and original filename | Purpose | Design | Outcome |
|---|---|---|---|
| [Citation first V1](FedRAG_Track_A_Citation_First_Kaggle.ipynb)<br>`FedRAG_Track_A_Citation_First_Kaggle.ipynb` | Compare property order | [Protocol](../docs/research/diagnostics/track-a-citation-first.md) | [Setup stop, zero calls](../docs/research/TRACK_A_RESULTS.md#citation-first-setup-stop) |
| [Citation first V2](FedRAG_Track_A_Citation_First_Infra_v2_Kaggle.ipynb)<br>`FedRAG_Track_A_Citation_First_Infra_v2_Kaggle.ipynb` | Check isolated startup | [Protocol](../docs/research/diagnostics/track-a-citation-first.md) | [GPU discovery stop, zero calls](../docs/research/TRACK_A_RESULTS.md#citation-first-v2-gpu-discovery) |
| [Citation first V3](FedRAG_Track_A_Citation_First_Infra_v3_Kaggle.ipynb)<br>`FedRAG_Track_A_Citation_First_Infra_v3_Kaggle.ipynb` | Retest with verified discovery | [Protocol](../docs/research/diagnostics/track-a-citation-first.md) | [40 pairs, inconclusive](../docs/research/diagnostics/track-a-citation-closeout.md) |

## Synthetic fixtures · integration and controlled studies

| Study and original filename | Purpose | Design | Outcome |
|---|---|---|---|
| [Parcel pilot](FedRAG_Kaggle.ipynb)<br>`FedRAG_Kaggle.ipynb` | Check five routes with shared CUDA inference | [Protocol](../docs/KAGGLE_SETUP.md) | [Single query passed](../docs/research/results/kaggle-five-client-pilot.md) |
| [3F · Multi-scenario V1](FedRAG_MultiScenario_Kaggle.ipynb)<br>`FedRAG_MultiScenario_Kaggle.ipynb` | Vary evidence distribution | [Protocol](../docs/MULTI_SCENARIO_EVALUATION.md) | [16 instances](../docs/research/results/findings.md) |
| [3G · Grounded V2](FedRAG_Baseline_V2_Kaggle.ipynb)<br>`FedRAG_Baseline_V2_Kaggle.ipynb` | Compare depth and voting | [Protocol](../docs/ABLATION_PROTOCOL.md) | [Partial](../docs/research/results/findings.md) |
| [3H · Diagnostics](FedRAG_Phase3H_Kaggle.ipynb)<br>`FedRAG_Phase3H_Kaggle.ipynb` | Trace egress and verifier losses | [Protocol](../docs/research/archive/architecture-history.md#phase-3h) | [Partial](../docs/research/results/phase-3h-results.md) |
| [3I · Minimal answers](FedRAG_Phase3I_Kaggle.ipynb)<br>`FedRAG_Phase3I_Kaggle.ipynb` | Compare contracts and screens | [Protocol](../docs/research/PHASE3I_PROTOCOL.md) | [Partial, I6 selected](../docs/research/results/phase-3i-results.md) |
| [3J · Held-out I6](FedRAG_Phase3J_Heldout_Kaggle.ipynb)<br>`FedRAG_Phase3J_Heldout_Kaggle.ipynb` | Check fresh synthetic instances | [Protocol](../docs/research/PHASE3J_HELDOUT_PROTOCOL.md) | [J2 complete, overall partial](../docs/research/results/phase-3j-results.md) |
| [Clean pilot V1](FedRAG_Clean_Pilot_v1_Kaggle.ipynb)<br>`FedRAG_Clean_Pilot_v1_Kaggle.ipynb` | CPU smoke test and optional HotpotQA Wikipedia retrieval | [Protocol](../docs/research/protocols/clean-pilot-protocol.md) | [Synthetic smoke verified](../docs/research/EXPERIMENT_REGISTRY.md#engineering-checks--clean-pilotv1) |

## HotpotQA · bounded multi-hop development

| Study and original filename | Purpose | Design | Outcome |
|---|---|---|---|
| [Phase 3K](FedRAG_Phase3K_Hotpot_Kaggle.ipynb)<br>`FedRAG_Phase3K_Hotpot_Kaggle.ipynb` | Pair frozen and FedProx retrieval | [Protocol](../docs/research/protocols/phase-3k-protocol.md) | [Tie](../docs/research/results/phase-3k-results.md) |
| [Phase 3L](FedRAG_Phase3L_Hotpot_EndToEnd_Kaggle.ipynb)<br>`FedRAG_Phase3L_Hotpot_EndToEnd_Kaggle.ipynb` | Check end-to-end answers | [Protocol](../docs/research/protocols/phase-3l-protocol.md) | [Partial, scoring repaired](../docs/research/results/phase-3l-results.md) |
| [Phase 3M](FedRAG_Phase3M_Hotpot_Diagnostic_Kaggle.ipynb)<br>`FedRAG_Phase3M_Hotpot_Diagnostic_Kaggle.ipynb` | Trace evidence through voting | [Protocol](../docs/research/protocols/phase-3m-protocol.md) | [Partial](../docs/research/results/phase-3m-results.md) |
| [Phase 3N](FedRAG_Phase3N_Hotpot_Composition_Kaggle.ipynb)<br>`FedRAG_Phase3N_Hotpot_Composition_Kaggle.ipynb` | Compose two local facts | [Protocol](../docs/research/protocols/phase-3n-protocol.md) | [Four separate receipts](../docs/research/results/phase-3n-results.md) |
| [Phase 3O](FedRAG_Phase3O_Hotpot_Verification_Kaggle.ipynb)<br>`FedRAG_Phase3O_Hotpot_Verification_Kaggle.ipynb` | Verify shared extractions | [Protocol](../docs/research/protocols/phase-3o-protocol.md) | [Extraction failed](../docs/research/results/phase-3o-results.md) |
| [Phase 3P](FedRAG_Phase3P_Hotpot_Selection_Kaggle.ipynb)<br>`FedRAG_Phase3P_Hotpot_Selection_Kaggle.ipynb` | Select evidence rows | [Protocol](../docs/research/protocols/phase-3p-protocol.md) | [Partial](../docs/research/results/phase-3p-results.md) |
| [Clean Final V1](FedRAG_Clean_Final_Kaggle.ipynb)<br>`FedRAG_Clean_Final_Kaggle.ipynb` | Constrain each local choice | [Protocol](../docs/research/protocols/clean-final-protocol.md) | [Reported failure, receipt unavailable](../docs/research/TRACK_A_RESULTS.md#why-restrict-the-task-to-short-factual-answers) |
