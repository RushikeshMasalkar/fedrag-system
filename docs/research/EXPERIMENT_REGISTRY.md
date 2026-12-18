# Experiment Registry

| Experiment ID | Commit | Dataset | Model | Environment | Retrieval | Contract | Aggregation | Clients | Queries | Succeeded / Planned | Failed | Runtime | Key metrics | Archive | Status |
|---|---|---|---|---|---|---|---|---:|---:|---:|---:|---|---|---|---|
| 8fa04b9607794e629fcb8a77f2419c73 | 7df9ab0 | synthetic-3f-v1 | BGE-small / Qwen3-8B Q4_K_M | Kaggle T4 | Hybrid k=1 | V1/V2 investigation | strict | 5 | 16 | 16 / 16 | 0 |  | Recall@5 100% (investigator report) | External supplied ZIP | Recompute required |
| b57207e616d4484e920176eb0524387a | 7df9ab0 | synthetic-3f-v1 | BGE-small / Qwen3-8B Q4_K_M | Kaggle T4 | Hybrid k=1/3/5 | V1/V2 plus E4 | strict/majority/supermajority replay | 5 | 16 | 57 / 64 combinations | 31 failed routes | 1166.2 s | 31 egress rejections; E3 local EM 97.73% matched | External supplied ZIP | Partial archive |

Register future experiments with `python3 scripts/register_experiment.py --archive <sanitized.zip> --research-dir docs/research`.
