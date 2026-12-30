# Experiment Registry

| Experiment ID | Verified commit | Dataset fingerprint | Models | Environment | Retrieval / contract | Aggregation | Clients | Queries | Completed / planned | Failures | Runtime | Verified headline evidence | Archive SHA-256 |
|---|---|---|---|---|---|---|---:|---:|---:|---:|---:|---|---|
| 8fa04b9607794e629fcb8a77f2419c73 (3F) | `83c272b542067246c2266d489bd01524fa6a2bf5` | `synthetic-3f-v1` / `b0ad8941d58bc454519c3a3fadc573c6ef584d40563107c419759eb72b84fba3` | BGE-small revision `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`; Qwen3-8B Q4_K_M | Linux / Kaggle Tesla T4 / Python 3.11.18 | Hybrid k=1 / direct-answer.v1 | Strict | 5 | 16 | 16 / 16 | 0 | 284.7 s; Recall@5 100%; local EM 90.74%; unsupported local claims 37.18%; abstention recall 7.69%; global EM 33.33% | `57fb1208aa334807f93a5ee6c5a30482d948e6142e8ff7d93b6394009c2896ef` |
| b57207e616d4484e920176eb0524387a (3G) | `7df9ab0bd5a47403b0efff85f7247140531ab2c2` | `synthetic-3f-v1` / `b0ad8941d58bc454519c3a3fadc573c6ef584d40563107c419759eb72b84fba3` | BGE-small revision `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`; Qwen3-8B Q4_K_M | Linux / Kaggle Tesla T4 / Python 3.11.18 | Hybrid k=1/3/5 with dense/BM25 retrieval comparison / per-arm V1-V2 | Strict, majority and supermajority replay | 5 | 16 | 57 / 64 arm-query combinations | 31 client routes (7 failed combinations) | 1139.4 s | 312 generation attempts; archive summary reports E3 local EM 97.73% and unsupported claims 36.76% on its matched denominator | `e54cd5ee695ab6c5e1046e534b42e4841bf2bd2ef558d1018efb5184fdd74610` |
| e34bf32e90094ed8be44e80dbfc1e881 | 61a3275c5d4d89dbb46a43e174cb5e665fe0d11f | 883f07623916a925317a706010eb448003f6d6c9544cbe2a385a23473fe95078 | BGE-small / Qwen3-8B | Tesla T4 | hybrid H0 H1 H2 H3 H4 H5 | strict / majority / supermajority | 5 | 5 | 19 / 30 | 11 observations | 269.654 s | partial 75 calls, 21 original and 30 inherited route failures | 69738c6ced052ec42c6702cf6edc5914fbc8a11fcd29d6c5e47d9f4d59c56429 |
| d1822c08b3a64fcd8379667d03038f9c (3I) | bd38c3d550afa36a618a3cfae1a53ea34969eed3 | 883f07623916a925317a706010eb448003f6d6c9544cbe2a385a23473fe95078 | BGE-small / Qwen3-8B | Tesla T4 | hybrid I0 I1 I2 I3 I4 I5 I6 I7 | strict / majority / supermajority | 5 | 5 | 32 / 40 | 8 observations | 242.542 s | partial 75 calls, 10 original and 30 inherited route failures | 8a9664cc0445246b8ac359791cca660282b9c2d6dc6492b9d21dc948005906ee |
| 79be9a5ccbeb45e5bac71ac300446b81 (3I full) | bd38c3d550afa36a618a3cfae1a53ea34969eed3 | b0ad8941d58bc454519c3a3fadc573c6ef584d40563107c419759eb72b84fba3 | BGE-small / Qwen3-8B | Tesla T4 | hybrid I0 I1 I2 I3 I4 I5 I6 I7 | strict / majority / supermajority | 5 | 16 | 119 / 128 | 9 observations | 881.521 s | partial 234 calls, 11 original and 30 inherited route failures | 6cd097dfff8212d277bcf52535b19229813d0dfbbdb1487f5a9329a23bbabf54 |
| 74ee8e9d0c0f41468cc01e9f976d003b (3J) | 3991aa4c2e7e3ba68160cdb600f847d22260468e | 9994ca823f673f3de425e28345fdf47e36dcd1e75182b1aef594c89b6e2345f2 | BGE-small / Qwen3-8B | Tesla T4 | hybrid J0 J1 J2 J3 | strict / majority / supermajority | 5 | 80 | 318 / 320 | 2 observations | 2279.735962408 | partial 780 calls, 3 original and 0 inherited route failures | 2b72ac05de02f9a750b9e5bd6fb7b0316fa9bd990edf473598ecfeb8199dcb3b |

[Phase 3J](results/phase-3j-results.md) covers held-out synthetic instances. Three J0 route rejections invalidated two observations. J2 completed all 80 questions.

Archive durations and configuration values above come from their manifests. Phase 3G includes 31 failed client routes; its metrics are incomplete and must not be interpreted as a complete-case success rate. Phase 3F through 3I findings remain limited to synthetic development observations.

Register future experiments with `python3 scripts/register_experiment.py --archive <sanitized.zip> --research-dir docs/research`.

For 3H the completed and failed counts use arm-question observations.
[The detailed record](results/phase-3h-results.md) includes date, fixed revisions,
hardware, hypothesis, runtime scopes, matched results and verification
status. All 21 original failures were egress rejections. The 30 inherited
records are excluded from the unique failure count. The [3I rerun](results/phase-3i-results.md)
is partial. Its eight failures count arm-question observations. Offline tests do not constitute a live registry entry.

## Engineering checks · clean-pilot.v1

These offline runs are excluded from the synthetic study table and
research performance comparisons. No external completions were made.

| Run | Purpose | Evidence |
|---|---|---|
| 4b26bb68c55f427bb68bd5486295e6d5 | Precommit integration check with a dirty worktree | Mock abstention, superseded for reproducibility by the clean checkout below |
| b7b1db38a1ae40cc84e94034ed66a226 | [P01](results/findings.md), implementation eec19dc6d53e2cad34a2ed0b09f5946010f7d628 | 1/1 technically complete, 0/1 answered. Local results/pilot ZIP SHA-256 `81cd0634ce2c054b6793864798964c8e4266aef34d5ef06bb00a3c2bb9f75a0f` |
| 78c1cd7f45634d6f912f87c6bb2c58b5 | Fresh clone notebook command replay, same implementation, local display stub | Identical partition and final parameter digest, 1/1 technically complete and 0/1 answered. Ephemeral ZIP SHA-256 `d0d6fb631761084225dc5c03e7608a7de679cb774529ed038be59d5a1ef91bb1` |

## Real-data development pilots

| Study | Runtime | Evidence | Combined ZIP SHA-256 |
|---|---|---|---|
| [3K](results/phase-3k-results.md) | 06c2c5a22f094ce2895989950864044a8709fe74 | HotpotQA frozen 070188e1f70e4dcd909fbce70e5705d2 and FedProx f2f6711a7c974338b9143410f7d5d58e, 100/100 routes, both 20/20 document hits at 10 | 094988e6ed6d4f130c5e75c262174b1e775491b9221d05db5164e2a66807894d |
| [3L](results/phase-3l-results.md) | 71510ee717c65d04e6e438c680b51e0959351bc4 (Kaggle-local repair) | 47ca62d4a5f440dcaadf7c693ad95ee7, partial, 10 recorded, 6/10 scorable per arm, strict EM 0/6 in each | 87d94841a6422ab271b4c5179885db25e32a89ec2f9d6242e2a72f4be59060c2 |
| [3M](results/phase-3m-results.md) | 92f3beb195936b43264c4339365c417f3e24012b | 3489f628343e4138a541698004bf16c1, partial, same 6/10 scorable, strict EM 0/6 before and after H4, public EM 4/6 and 1/6 | 665aac0d4910e1d78706990033cdb84b2f5775cc0283d6a93e30d347f8f0a6cf (computed on receipt) |
| [3N](results/phase-3n-results.md) | c7fa3e82f4397ec06f19ceed4093f216c7355c80 | 3N-local-feasibility-v1 | b8e3a9938e18f674dd6999963a017717a5f104638dac7e8cf94778ec1ef915a9 (receipt) |
| [3N](results/phase-3n-results.md) | c7fa3e82f4397ec06f19ceed4093f216c7355c80 | 3N-plan-v1 | 7d03163cc54ec3326c40c3be8cb4700470983af9fd7f3e7faa95f54fb9f80f97 (receipt) |
| [3N](results/phase-3n-results.md) | c7fa3e82f4397ec06f19ceed4093f216c7355c80 | 3N-span-check-v1 | d209a553cea2ed69295b9a2c85b576ad241973c14f0188e9e4661ab278ef4c76 (receipt) |
| [3N](results/phase-3n-results.md) | c7fa3e82f4397ec06f19ceed4093f216c7355c80 | f0a6bfd3518a40bcaf0103ae126e5473 | 91addb70336e8c6f7f29002f6e0f9a3288740b34ec5e918a126885550ee8b380 (receipt) |
| [3O](results/phase-3o-results.md) | f01dfd4304804ea5d6ff848e7aff742c9ab144ab + tree 6a8b69870064073f101cd4e2a0e15fbecf698ad1 | aae97efe739c4ad78fecfd7f0605d89f, partial, 10 recorded, no scorable pairs | 703201de49d4b5a346b0602e3b1461e08ab26dfdbe42d883bc6705699c1721e2 (computed on receipt) |
| [3P](results/phase-3p-results.md) | f01dfd4304804ea5d6ff848e7aff742c9ab144ab + tree 32d0217ad980a3928044de6c02427cad806f9df1 | ceba16e7d70d494b88b6a4154dd83502, partial, 1/10 delivered, zero matched | c35967e50241d8d0f5fa4463b6d001248376a31df661ce1f74e57cf31d4fef03 (receipt) |
