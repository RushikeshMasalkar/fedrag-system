# Kaggle Five-Client Pilot

**Date:** 18 December 2026  
**Run ID:** `d981fd2b46d8427b96961a86fff8bda8`

## Summary

The engineering pilot passed on a Kaggle Linux notebook with one NVIDIA Tesla T4, real BGE-small retrieval and CUDA llama.cpp generation. It processed five logical simulated clients over the synthetic parcel fixture. The result is one synthetic evaluation question, not a real benchmark or quality claim.

- Execution: Kaggle Linux notebook
- GPU: NVIDIA Tesla T4
- CUDA runtime API: 12080
- llama.cpp: b13435, commit `0c93da0d76cbbb62489684e048407cfeff73bd31`
- GPU layers: 37/37
- VRAM growth: 4965 MiB
- Peak GPU VRAM: 4973 MiB
- Peak GPU utilization: 100%
- Peak process RSS: 5910949888 bytes
- Clients: 5 logical clients
- Queries: 1
- Minimum support: 2
- Retrieval: FAISS + BM25 + RRF
- Generation: Qwen3-8B Q4_K_M

## Outcome

| Metric | Result |
|---|---:|
| Successful completion calls | 5/5 |
| Valid packets | 5/5 |
| Citation validity | 5/5 |
| Egress validation | 5/5 |
| Supporting clients | 5 |
| Generation failures | 0 |
| Local abstentions | 0 |
| Global abstentions | 0 |
| Conflicts | 0 |
| Correct global answers | 1/1 |
| Prompt tokens | 2346 |
| Completion tokens | 321 |
| Total tokens | 2667 |
| Simulated query communication | 295 bytes |
| Simulated response communication | 770 bytes |
| Total simulated communication | 1065 bytes |
| Experiment execution time | 24.70780977 s |
| Model loading time | 2.53382096 s |
| Runner execution time | 44.90419032 s |
| Runner setup time | 20.19498196 s |

## Per-Client Measurements

| Client | Index build s | Retrieval s | Generation s | Prompt tokens | Completion tokens | Query bytes | Response bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.819669734 | 0.034847910 | 2.194757822 | 470 | 65 | 59 | 154 |
| 1 | 0.849251602 | 0.031672969 | 2.027582286 | 470 | 65 | 59 | 154 |
| 2 | 0.870638537 | 0.031956971 | 2.002622374 | 469 | 64 | 59 | 154 |
| 3 | 0.820149757 | 0.032354868 | 1.948374996 | 467 | 62 | 59 | 154 |
| 4 | 0.813597709 | 0.031227537 | 2.036170620 | 470 | 65 | 59 | 154 |
| Mean | 0.834661468 | 0.032412051 | 2.041901620 | 469.2 | 64.2 | 59 | 154 |

The aggregation latency was 0.00005852499998582062 s.

## Provenance and Verification

- BGE: `BAAI/bge-small-en-v1.5`, revision `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`; model fingerprint `3c9f31665447c8911517620762200d2245a2518d6e7208acc78cd9db317e21ad`.
- Qwen: `lmstudio-community/Qwen3-8B-GGUF`, revision `07ebe812301319d9947477e3a94ab8aa587bb3af`; `Qwen3-8B-Q4_K_M.gguf`; size 5027783968 bytes; SHA-256 `a7676d257b10f3ce23aedba45e64ba61a5aa295f0009d87c5627f6c026a8f35f`.
- Project commit used by the successful run: `c9ee0e19a04d3d7168c6dc9d7b0fd4a93d7a9f3f`.
- Fixture fingerprint: `8dfe0b93520a2317ef3de6b9aab14dbd8cba11994cac84fdfac8465f738ce52d`.
- Configuration fingerprint: `fac2b0a8f881c10a2158c7dcf2362204dfa6c8eac0b6cc3242fe80f9c4b2ed03`.
- Kaggle config fingerprint: `d9b82287930a2b3b7f851c8ea39d578d2678b654243d640f9652e13a1daffc59`.
- Lockfile fingerprint: `fc5363f0a55a02795e5ca2db38ae10da2cb98d833ae532b76989251b00810605`.
- Label fingerprint: `0bb9e3ed0f7af41fbd28cbc43883cdf2f19e91bfa60bc2100d03800eca3192b6`.
- Direct-answer schema fingerprint: `d2ad15b682eb3dc81ba430cfd495cb533799742384e0d6f4c1ab7181fa6c4ad6`.
- Prompt template fingerprint: `7603045da018454087ecd696d1e5ab9751fbccb2ebd1710767353d697335541e`.

The successful engineering run used commit `c9ee0e19a04d3d7168c6dc9d7b0fd4a93d7a9f3f` with two temporary Kaggle notebook runtime fixes. The unmodified commit did not reproducibly implement the fixes. Subsequent permanent fixes require a fresh Kaggle reproduction.

## Scope and Limits

- Five logical simulated clients on one shared Kaggle machine.
- No physical institutional isolation, secure aggregation or formal privacy guarantee.
- Synthetic data and one synthetic evaluation question only.
- No real BGE federated training was performed.
- General benchmark performance and generalization remain pending.
- Communication values are serialized in-process payload sizes, not measured real network traffic.
