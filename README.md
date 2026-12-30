# Cross-silo FedRAG

[Clean baseline handoff and architecture diagram](docs/research/FEDRAG_BASELINE_FINAL.md)
· [One final V5 development pilot](docs/research/TRACK_A_V5_AUTHORIZATION.md)
is authorized and unused. Manual execution and measurement are pending.

[Track A](docs/research/TRACK_A_PREREGISTRATION.md) studies single-hop Natural Questions
on a bounded corpus. Five logical clients on one host combine dense FAISS
and BM25 retrieval by reciprocal rank fusion. They share a local Qwen3-8B
generator. Each client checks evidence and disclosure before sending a
vote or abstention to the coordinator. Raw passages stay local.

**Latest development result** · The [Architecture B v4 P2 pilot](docs/research/TRACK_A_RESULTS.md#v4-p2-pilot-closeout)
returned `DEVELOPMENT_FAIL`. Strict A2 reached 8/20 EM and 16/20
technical completion against minima of 9/20 and 19/20. Coverage was
11/20 and selective EM was 8/11. The v3 control remains at 7/20 EM
and 15/20 completion. All seven earlier Architecture B authorizations are consumed.

The same [four questions](docs/research/TRACK_A_RESULTS.md#recurring-a2-incompleteness)
remained incomplete across all four measured runs. The
[privacy review](docs/research/TRACK_A_DIAGNOSTIC_REVIEW.md) recommends
no new diagnostic export. The [synthetic selection study](docs/research/TRACK_A_EVIDENCE_SELECTION.md)
rejected question-only reordering. Paired semantic support was lost in
54 of 300 invented pairs despite increasing joint availability.
The [model-free grammar check](docs/research/TRACK_A_SERVER_GRAMMAR.md)
passed. The [v1 setup failure](docs/research/TRACK_A_RESULTS.md#citation-first-setup-stop)
consumed its allocation with zero generations. The [V2 setup stop](docs/research/TRACK_A_RESULTS.md#citation-first-v2-gpu-discovery)
also consumed its allocation before generation.

The [Infrastructure V3 comparison](docs/research/TRACK_A_CITATION_CLOSEOUT.md)
consumed its allocation with 40 completed synthetic pairs. The outcome
was **INCONCLUSIVE**. Supported proposals increased from 18 to 21,
but missing values stayed at one per arm. No synthetic allocation remains.
The [offline verifier comparison](docs/research/TRACK_A_VERIFIER_RESULTS.md)
found that the relation prototype rejected 15 of 40 valid proposals
on varied wording. It failed its preregistered limit. Keep H4 unchanged.
The [clause-level follow-up](docs/research/TRACK_A_CLAUSE_RESULTS.md)
also remains on hold. It rejected 12/40 valid proposals on C and 17/40
on D and accepted five conflicts on D.
The [passage and literal prototype](docs/research/TRACK_A_GENERATION_GROUNDING.md)
passed offline engineering checks. Model behavior remains unknown.
The [baseline](docs/research/TRACK_A_FREEZE.md)
remains unfrozen and formal evaluation is blocked.

## Earlier studies

The full synthetic development study completed 119/128 observations. I6 completed 16/16, with 10/15 factual EM and 16/16 strict compliance. [Held-out Phase 3J](docs/research/PHASE3J_RESULTS.md) completed 318/320 observations with 80/80 strict compliance for J2.

[Phase 3K](docs/research/PHASE3K_RESULTS.md) completed 100/100 HotpotQA retrieval routes. Frozen and FedProx retrieval tied on all measured questions. Seven gold document pairs spanned clients.
The [Phase 3L notebook](notebooks/FedRAG_Phase3L_Hotpot_EndToEnd_Kaggle.ipynb) adds client-local generation and guarded policy replay. See [Kaggle instructions](docs/research/PHASE3L_KAGGLE.md) and [registered protocol](docs/research/PHASE3L_PROTOCOL.md). [Verified partial results](docs/research/PHASE3L_RESULTS.md) cover six of ten questions per arm.

[Phase 3M](docs/research/PHASE3M_PROTOCOL.md) compares a fresh five-site run with an independent single-store public reference. [Private Kaggle runbook](docs/research/PHASE3M_KAGGLE.md) · [Notebook](notebooks/FedRAG_Phase3M_Hotpot_Diagnostic_Kaggle.ipynb). [Verified partial 3M results](docs/research/PHASE3M_RESULTS.md) show 0/6 strict EM in both five-site conditions.

[Clean Final](docs/research/CLEAN_FINAL.md) · [Private notebook](notebooks/FedRAG_Clean_Final_Kaggle.ipynb). The [investigator reported](docs/research/TRACK_A_RESULTS.md#why-restrict-the-task-to-short-factual-answers) a failed development gate. Receipt verification is pending.

[Phase 3P results](docs/research/PHASE3P_RESULTS.md) include one correct annotated cross-client comparison and nine incomplete decisions.

[Phase 3O](docs/research/PHASE3O_PROTOCOL.md) compares literal approval with local evidence verification. [Private runbook](docs/research/PHASE3O_KAGGLE.md). [Partial 3O receipt](docs/research/PHASE3O_RESULTS.md).

[Phase 3N](docs/research/PHASE3N_PROTOCOL.md) tests whether two clients can contribute complementary cited facts. [Private Kaggle notebook](notebooks/FedRAG_Phase3N_Hotpot_Composition_Kaggle.ipynb) · [Runbook](docs/research/PHASE3N_KAGGLE.md). [Phase 3N diagnostics](docs/research/PHASE3N_RESULTS.md) document the literal matching bottleneck.

FedRAG studies when independent retrieval clients can support a cited
answer or abstain without sending raw passages to the coordinator.
The [Phase 3I diagnostic](docs/research/PHASE3I_RESULTS.md) was partial
(32/40 arm-question observations). The [provisional I6 reference](docs/research/BASELINE_CONFIGURATION.md)
uses frozen BAAI/bge-small-en-v1.5, hybrid top-five retrieval, Qwen3-8B
Q4_K_M with direct-answer.v3, unchanged H4 and strict two-client support.
The shared generator limits isolation. Lexical verification cannot guarantee
entailment. No independent benchmark conclusion follows.

```mermaid
flowchart TD
    U[User query] --> C[Coordinator]
    subgraph Local[Five logical silos on one host]
      S[Five separate SQLite stores and indexes] --> R[Per-client CPU FAISS and BM25]
      R --> T[Hybrid RRF top five within budget]
      J[Local structured claim validation] --> P[EgressGuard and citation checks]
      P -->|Approved packet| V[Local H4 decision]
      P -->|Rejected| F[Technical failure]
    end
    C --> R
    T --> G[One shared sequential Qwen3-8B CUDA service]
    G --> J
    V -->|Approved votes or abstentions| A[Deterministic policy replay]
    A --> O[Answer or abstention]
```

The code also supports dense-only or BM25 retrieval and mock, endpoint
or Transformers generation. The research profile freezes the retriever.
The training demo below is separate.

[Research index](docs/research/README.md) · [Progress](docs/research/RESEARCH_PROGRESS.md) · [Installation](docs/ENVIRONMENT_SETUP.md) · [3H notebook](notebooks/FedRAG_Phase3H_Kaggle.ipynb) · [3I notebook](notebooks/FedRAG_Phase3I_Kaggle.ipynb) · [Full development results](docs/research/FULL_DEVELOPMENT_RESULTS.md) · [3J held-out protocol](docs/research/PHASE3J_HELDOUT_PROTOCOL.md) · [3J notebook](notebooks/FedRAG_Phase3J_Heldout_Kaggle.ipynb)

## Research documentation workflow

Validated research changes and experiments must update [docs/research/](docs/research/).
Register a sanitized archive explicitly:

```bash
python3 scripts/register_experiment.py --archive /path/to/sanitized.zip --research-dir docs/research
```

Use `--dry-run` to preview a row. The script rejects unsafe archive paths, never executes archive
content and avoids duplicate run IDs. Keep private evidence and raw model outputs outside Git.

## Phase 3G · Controlled baseline comparison

[Download the V2 Kaggle notebook](https://raw.githubusercontent.com/RushikeshMasalkar/fedrag-system/main/notebooks/FedRAG_Baseline_V2_Kaggle.ipynb) · [First execution](docs/BASELINE_V2.md) · [Ablation protocol](docs/ABLATION_PROTOCOL.md)

The development pilot pairs V1 and grounded V2 on identical queries, varies hybrid depth and replays three decision rules. Optional local verification reuses V2 outputs. The separate 80-instance split requires explicit consent. The [registry](docs/research/EXPERIMENT_REGISTRY.md) records incomplete live V2 results.

## Phase 3F · Multi-scenario evaluation

[Run the Kaggle notebook](notebooks/FedRAG_MultiScenario_Kaggle.ipynb) · [First-run instructions](docs/MULTI_SCENARIO_EVALUATION.md) · [Metric definitions](docs/METRICS.md)

The default pilot covers 15 synthetic categories with 16 query instances, including a matched evidence update. It checks the original parcel regression first and verifies the exported ZIP before offering it for download. Offline tests exercise the evaluation framework. The investigator reported a completed V1 pilot. See [historical observations](docs/BASELINE_V2.md).

The query service combines approved, cited claims. Each client runs retrieval, generation and disclosure checks on site. Flower trains a shared retriever. The default experiment uses a tiny trainable encoder, a synthetic knowledge base and a deterministic local generator. Its answer is **blue**.

The standalone BGE-small and Qwen3-8B checks passed on synthetic inputs. A real five-client synthetic inference pilot passed on Kaggle, while Windows end-to-end generation remains constrained by memory. See the [validation checkpoint](docs/VALIDATION_STATUS.md) and [Kaggle pilot report](docs/results/KAGGLE_FIVE_CLIENT_PILOT.md).

## Run the synthetic pilot

- **Windows / WSL2** — use the [staged LM Studio instructions](#staged-five-client-inference). The Windows memory gate still applies.
- **Kaggle / Linux** — follow the [setup guide](docs/KAGGLE_SETUP.md) and import the [GPU notebook](notebooks/FedRAG_Kaggle.ipynb). The locked CPU retriever hands off to a loopback CUDA llama.cpp server. See the recorded parcel pilot and the investigator-reported multi-scenario findings above.

## Run in Ubuntu WSL2

From the project root, use Python 3.11 and uv. See the [environment audit and VS Code setup](docs/ENVIRONMENT_SETUP.md). The file named `run` is a Bash wrapper that selects `~/.venvs/fedrag311`, adds `src` to PYTHONPATH and forwards arguments to uv. In `bash run run`, the second `run` is the uv subcommand. Use the complete development profile below to preserve the CPU wheel and locked model and evaluation libraries. No weights or datasets are fetched.

```bash
bash run sync --locked --extra cpu --extra models --extra evaluation --group dev
bash run run --no-sync python -m fedrag --help
bash run run --no-sync pytest -q
bash run run --no-sync ruff check src tests scripts
bash run run --no-sync mypy src
bash run run --no-sync python -m fedrag run
bash scripts/verify.sh
```

The demo creates a fresh results directory with five separate SQLite stores, FAISS indexes, two rounds of FedAvg, checkpoints, answer.json and report.json. It prints the path. Treat that directory as private. The verification script separately runs all stages with FedProx in a fresh synthetic workspace.

For separate stages on a persistent fixture, start with an unused local_data directory. Repeat prepare only with a fresh root.

```bash
fedrag() { bash run run --no-sync python -m fedrag "$@"; }
fedrag prepare
fedrag build
fedrag query --query "What color is the beacon?"
fedrag train
fedrag evaluate
fedrag run --set '{"algorithm":"fedprox","clients":10,"partition":"moderate"}'
bash run run --no-sync python scripts/compare.py
```

The comparison writes results/comparison.json. [Recorded smoke runs](docs/synthetic-comparison.json) cover three seeds, IID and two non-IID settings. They test execution only. The toy question has the same answer in every document.

## Staged five-client inference

Run the synthetic parcel fixture from the project root in Ubuntu. The dry run checks local cache fingerprints, the Windows listener, model inventory, saved logging settings and current memory. It sends no completion request. Before live use, follow the [resource and privacy preparation](docs/EXPERIMENTS.md#staged-synthetic-inference).

```bash
bash run run --no-sync --env-file .env python scripts/check_fedrag.py --dry-run
bash run run --no-sync --env-file .env python scripts/check_fedrag.py --confirm-privacy
```

The runner prints a sanitized report path. The [staged profile](configs/staged.yaml) uses a frozen retriever and direct answers. The existing mock demo and separate training commands serve different experiments.

## Local models

After the development sync, test the transformer adapter without downloading weights.

```bash
bash run run --no-sync python scripts/test_transformer.py
```

For the installed Windows Qwen3-8B model, set LM_STUDIO_BASE_URL, LM_STUDIO_MODEL and optional LM_STUDIO_API_KEY in the ignored .env. Run the connection check before a synthetic query. See the [WSL integration guide](docs/LM_STUDIO_WSL_INTEGRATION.md).

```bash
bash run run --no-sync --env-file .env python scripts/check_lm.py
bash run run --no-sync --env-file .env python -m fedrag query --set '{"generator":"endpoint"}'
```

That query uses previously built demo indexes. The client checks /models before sending any evidence. Configure SYNTH_URL, SYNTH_MODEL and SYNTH_REVISION separately for synthesis. Transformers inference is cache-only. Explicit fetch commands download real weights and can be large.

```bash
fedrag fetch-model --model small
fedrag run -c configs/laptop.yaml
fedrag run -c configs/feb.yaml
fedrag run -c configs/nq.yaml
```

These benchmark commands require [local data preparation](docs/DATASETS.md). See [models](docs/MODELS.md), [experiment options](docs/EXPERIMENTS.md), [Flower deployment](docs/FEDERATED_TRAINING.md), [compute](docs/COMPUTE_REQUIREMENTS.md) and [reproduction](docs/REPRODUCIBILITY.md).

## APIs

For trusted local use after the persistent steps, run one process with the desired FastAPI app. Bind the simulation and admin interfaces to loopback only. Use /docs for schemas.

```bash
bash run run --no-sync uvicorn fedrag.api:simulation --no-access-log
```

* simulation supports POST /query, POST /jobs/{prepare,build,train,evaluate,run} using a single action name, and GET /status for dataset, participants, checkpoint flags, job and latest metrics. A run creates a separate experiment. The other actions use the configured root.
* admin supports POST /ingest with a list of documents, POST /build and GET /sources/{handle} to confirm a reference on site. Set FED_CLIENT to a zero-based index. Ingest invalidates indexes. Stop concurrent queries during maintenance.
* silo exposes POST /query for one client. coordinator exposes GET /clients and POST /query with a Query body and optional selected client list in the query string. See the deployment guide for TLS. All apps have GET /health.

Read [privacy limits](docs/PRIVACY_AND_LOCALITY.md) before using sensitive data. Multi-machine execution, GPUs, real training checkpoints and official full benchmark runs remain unverified. Secure aggregation is unavailable.
