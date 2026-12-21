# Phase 3J | Frozen I6 on held-out synthetic questions

21 December 2026 · Run `74ee8e9d0c0f41468cc01e9f976d003b` · Overall partial · Primary arm complete

## Main finding

Across 80 held-out synthetic questions, applying the H4 verifier to the same generated claims doubled the number of correct answers from 25 to 50. The verifier removed false conflicts that had forced the strict coordinator to abstain. Both conditions recorded zero unsupported global answers. The measured gain was in answer coverage. This study cannot establish a reduction in global error risk.

The five logical clients used BGE-small, hybrid FAISS and BM25 retrieval fused by reciprocal rank, and a shared sequential Qwen3-8B Q4_K_M generator. The primary J2 condition used top five retrieval, direct-answer.v3, EgressGuard, H4 and strict aggregation with a minimum of two agreeing clients. J2 and J3 replayed J1 outputs without new model calls. Neither arm evaluated federated retriever training.

## Strict aggregation results

| Arm | Completed | Fixed strict compliance | Factual exact match | Answer coverage | Correct among answered | False conflicts |
|---|---:|---:|---:|---:|---:|---:|
| J0 historical V1, top 1 | 78/80 | 55/78 | 25/73 | 25/78 | 25/25 | 38/63 |
| J1 V3, top 5 | 80/80 | 55/80 | 25/75 | 25/80 | 25/25 | 40/65 |
| J2 frozen I6, H4 | 80/80 | 80/80 | 50/75 | 50/80 | 50/50 | 0/65 |
| J3 relation verifier | 80/80 | 75/80 | 45/75 | 45/80 | 45/45 | 0/65 |

Factual exact match excludes the five questions without a gold factual answer. Strict compliance credits required abstention. J2 answered 50 questions and abstained correctly on 30. These comprised five with insufficient support (S05), five with absent evidence (S06), 15 designed conflicts (S07–S09) and five with distributed evidence (S15). J2 detected 15/15 genuine conflicts and the report records consistency on all five evidence-update pairs.

## What changed and where it failed

- H4 retained 261/261 supported J1 answers and rejected 124/129 unsupported ones (96.1%). Five unsupported local answers survived, one per S15 question. Each had just one voter, below quorum. This exposes a local verification limitation even though strict aggregation abstained in every case.
- J3 rejected all 129 unsupported answers and also removed 13 supported answers. Its five strict compliance misses were all in the duplicate-record scenario S13.
- J2 recovered five answers each in S02, S03, S04, S13 and S14 compared with J1. False conflicts dropped by 40, while 25 additional questions were answered. Removing a conflict alone does not guarantee sufficient support.
- Three J0 client packets were rejected for complete source overlap, two in S01 and one in S02. Two arm-question observations were invalidated. J0 strict compliance over all planned questions is bounded by 55/80 and 57/80. Unsupported acceptance is bounded by 0/80 and 2/80. Keep these failures separate from abstentions. J0 changes both retrieval and generation.

## Paired evidence and uncertainty

The archive reports a J2 minus J1 gain of 31.25 percentage points in strict compliance and coverage (95% scenario-cluster bootstrap interval +11.76 to +56.25 points, 15 clusters, 2,000 draws). Factual exact match rose by 33.33 points (interval +12.50 to +60.00, 14 eligible clusters). The exploratory strict-compliance McNemar comparison excluded the second S12 measurements, leaving 75 original instances, 25 wins and zero losses (unadjusted two-sided p ≈ 5.96 × 10⁻⁸). J3 minus J2 strict compliance was −6.25 points (interval −20 to 0). These intervals and tests come from the paired results file.

J2 unsupported global acceptance was 0/80 decisions and 0/50 answers. With independent trials the illustrative one-sided 95% upper bounds would be 3.68% and 5.82%, respectively. Shared templates and paired evidence updates limit this interpretation. The study covers fresh instances of 15 synthetic categories, with 16 corpus versions and 2,250 documents. It cannot establish real-domain accuracy, independent physical isolation or zero risk.

## Policy sensitivity on identical J2 packets

| Policy | Factual exact match | Coverage | Fixed strict compliance | Own-policy compliance |
|---|---:|---:|---:|---:|
| Strict, primary | 50/75 | 50/80 | 80/80 | 80/80 |
| Majority | 60/75 | 60/80 | 70/80 | 80/80 |
| Supermajority | 32/75 | 32/80 | 52/80 | 77/80 |

Majority answered ten additional cases in conflict scenarios S07 and S09. Keep the prespecified strict policy as primary. Any revised verifier or aggregation rule requires separate development data and a fresh evaluation.

## Execution and audit trail

- Archive SHA-256 — `2b72ac05de02f9a750b9e5bd6fb7b0316fa9bd990edf473598ecfeb8199dcb3b`
- Execution commit — `3991aa4c2e7e3ba68160cdb600f847d22260468e`
- Frozen baseline — `37b2e81361fae392a45977ee53f9d409ce3906b8c1dfbf3ebf77fcc9022e8909`
- Dataset — `9994ca823f673f3de425e28345fdf47e36dcd1e75182b1aef594c89b6e2345f2`, seed 20261220. Metrics use aggregation.v2.
- ZIP CRC and all 53 listed SHA-256 checks passed. Commit and fingerprints match the planned identifiers. The archive hash was computed on receipt.
- All 320 observations recorded, 318 completed, two failed, none pending. 954/960 policy decisions scored. No prior calls or resumed observations.
- 800 original client routes, 20 empty-store skips, 780 study calls and 800 verifier replay rows. Original generation used 447,266 prompt and 45,712 completion tokens. Smoke and regression are separate.
- Tesla T4, 37 layers offloaded, 4,981 MiB peak VRAM, 2,279.74 seconds runner time (38.0 minutes). Simulated original communication totaled 208,894 bytes.
- Headline rates were recounted from aggregation_metrics.csv. Local preservation was checked by matching generation_metrics.csv on query and client against J1. These figures use the archive’s scoring labels. No new inference or independent semantic annotation was performed.

## Next study

The registry contains one entry. Preserve the frozen specification. For the separate clean-pilot study, compare frozen BGE-small against FedProx on the same HotpotQA development questions and client partitions. Separate training positives from evaluation labels. Measure evidence retrieval before adding generation, then assess answer coverage, factual performance and cases requiring evidence across clients. Keep the Phase 3J results as a historical reference.
