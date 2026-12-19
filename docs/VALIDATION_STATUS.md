# FedRAG validation checkpoint

For the current shared-service study see the [I6 architecture](research/ARCHITECTURE.md) and [live experiment history](research/RESEARCH_PROGRESS.md). The following material retains its original scope and chronology.


## Phase 3G · Offline validation

The full suite passed 148 tests with three dependency warnings, including all 139 prior tests. Ruff and mypy passed. The mocked matched study exercised four generating arms on 16 development questions, one optional verifier replay and three decision policies. It made 312 simulated requests. The CLI recovery test used deliberately incorrect simulated answers to exercise filtering and resumed with zero new requests. These tests check plumbing and scoring. Real Qwen behavior, the live server token-counting endpoints and the held-out results require a [Kaggle run](BASELINE_V2.md).

## Phase 3F · Offline checkpoint

The full offline suite passed 139 tests with three dependency warnings. The earlier single-query suite covered 126 tests and the initial Phase 3F revision passed 137. Ruff and mypy passed. The [multi-scenario framework](MULTI_SCENARIO_EVALUATION.md) exercised all 15 categories, including both versions of the changed-evidence query. Tests used a tiny encoder, controlled ranking and simulated endpoint responses to check reduction, failed routes, recovery, CSV and ZIP integrity and scoring arithmetic. These checks provide no estimate of live model accuracy.

The test-only policy oracle produced ten exact matches on 15 answerable instances, six abstentions across 16 decisions and three conflicts. It followed the expected policy on all 16 instances. The paired threshold sweep used 78 simulated requests in total. Two empty clients skipped generation. A repeated run restored all 16 records without inference. Additional checks exercised retrieval-only export, interruption before the first query, altered CSV values, unapproved ZIP members and nested metadata rejection.

The original Kaggle result used two temporary fixes. The investigator subsequently reported successful multi-scenario execution. The corresponding ZIP was unavailable for independent verification.

## Prior checkpoint

**17 December 2026** · Synthetic data, logical silos, Windows 11 and Ubuntu WSL2 with mirrored networking, Python 3.11.18 and uv 0.13.9.

Five-client retrieval completed in live Windows trials; both stopped at the Windows memory check before generation. A real five-client synthetic inference pilot subsequently passed on Kaggle. Windows integrated generation remains constrained, and generalization evaluation remains pending.

| Scope | Observed result |
|---|---|
| Offline regression suite | 126 passed with three dependency deprecation warnings. Ruff and mypy passed. |
| Mocked integration | Five separate local stores and indexes, staged handoff, citation isolation, egress checks, conflicts, abstentions, stale state rejection and bounded memory recovery were exercised with substituted model boundaries. |
| Kaggle five-client pilot | One synthetic parcel query passed across five logical clients with real BGE-small retrieval and real Qwen3-8B CUDA generation. It recorded 5/5 successful calls, 5/5 valid packets and 1/1 correct global answer. The result is not a benchmark-quality evaluation. |
| Real CPU retrieval | Six synthetic passages and three queries. Dense FAISS and hybrid RRF each returned 3/3 at Recall@1 and Recall@3. BM25 returned 2/3 at both cutoffs. FAISS agreed with NumPy and the incompatible index was rejected. Peak process RSS was 742.46 MiB. |
| Real standalone generation | One Qwen3-8B instance with 2,048 tokens and one prediction slot. All three completions finished with stop. Direct answer, initial and changed evidence, opaque citations and zero-call empty-evidence abstention passed. The two structured requests averaged 9.18 seconds. Minimum sampled Windows availability was 383 MiB. |
| Real staged retrieval | Both trials recorded five retrieval clients and zero generation attempts. The second trial sampled 23 times over 120.5 seconds. Available Windows RAM peaked at 7.35 GiB during that wait, below the 8.5 GiB floor. |
| Federated learning | Tiny synthetic FedAvg and FedProx checks cover training, checkpoint handling and index refresh. Research-scale BGE training remains pending. |

The synthetic checks establish integration behavior. Benchmark evaluation, physical multi-host isolation and formal privacy guarantees remain outside the evidence collected here. See [disclosure limits](PRIVACY_AND_LOCALITY.md).

## Model provenance

- BAAI/bge-small-en-v1.5 revision `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`, 384 dimensions, CLS pooling and L2 normalization. Safetensors SHA-256 `3c9f31665447c8911517620762200d2245a2518d6e7208acc78cd9db317e21ad`.
- LM Studio model ID `qwen3-8b`, Q4_K_M GGUF, SHA-256 `a7676d257b10f3ce23aedba45e64ba61a5aa295f0009d87c5627f6c026a8f35f`. The structured contract was `direct-answer.v1` with schema SHA-256 `d2ad15b682eb3dc81ba430cfd495cb533799742384e0d6f4c1ab7181fa6c4ad6`.

## Reproduction

Use the [locked development environment](ENVIRONMENT_SETUP.md) from the project root. For offline validation run

```bash
export UV_OFFLINE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
bash run run --no-sync pytest -q
bash run run --no-sync ruff check .
bash run run --no-sync mypy src scripts/check_fedrag.py
```

For separate real-model checks, first provision the [local weights](MANUAL_RESOURCES.md) and [loopback service](LM_STUDIO_WSL_INTEGRATION.md). Run each command independently. Confirm desktop privacy settings before using the confirmation flag. Allow the generator to unload before a new cold start. Review the [staged memory and timing requirements](EXPERIMENTS.md#staged-synthetic-inference) before the last command.

```bash
bash run run --no-sync python scripts/check_bge_small.py
bash run run --no-sync --env-file .env python scripts/check_qwen.py --confirm-privacy
bash run run --no-sync --env-file .env python scripts/check_fedrag.py --dry-run
bash run run --no-sync --env-file .env python scripts/check_fedrag.py --confirm-privacy
```

The scripts create local reports under the ignored results directory. This checkpoint publishes aggregate measurements only.
