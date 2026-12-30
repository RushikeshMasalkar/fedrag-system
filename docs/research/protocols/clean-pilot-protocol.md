# Clean pilot v1 · experimental protocol

The [configuration schema](../../../src/fedrag/pilot.py) identifies this path
as clean-pilot.v1. Every variant needs its own experiment name and fresh
private root. The signature includes experimental settings except root.
The [existing frozen reference](../baseline/i6-freeze-record.md) is unchanged.

```mermaid
flowchart TD
    P[Trusted offline preparation] --> S[Separate site databases]
    S --> T[Local training split]
    T --> F[Flower trainable weights and counts]
    F --> B[Verified local model and index generation]
    S --> B
    B --> R[Site retrieval and optional reranking]
    R --> G[Local generation service]
    G --> E[Guard and lexical support check]
    E --> C[Serialized claims to coordinator]
    C --> A[Decision and optional selection]
    E --> L[Trusted local scoring]
    H[Offline development labels] --> L
    L --> M[Measurements]
    A --> M
```

## Execution and recovery

From the checkout root in the existing Python 3.11 environment run

```bash
export UV_OFFLINE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
bash run lock --check
bash run run --no-sync python scripts/clean_pilot.py plan
bash run run --no-sync python scripts/clean_pilot.py run
bash run run --no-sync python scripts/clean_pilot.py verify --archive results/pilot/RUN_ID.zip
bash run run --no-sync python scripts/clean_pilot.py compare --archive LEFT.zip --right RIGHT.zip --metric em
```

Use the path printed by run. The smoke is a five-site, two-round test on
30 synthetic documents with a learned 128-dimensional projection and mock
generation. One technical completion does not imply a correct answer.

For a reviewed public-data pilot on a provisioned CUDA host, place approved
files as in [the dataset register](../../datasets.md) and pre-stage pinned
model snapshots. No automatic downloads occur. Inspect the plan, check
the resource table and obtain approval before supplying its digest.

```bash
C=configs/pilot/small.yaml
bash run run --no-sync python scripts/clean_pilot.py plan -c "$C"
bash run run --no-sync python scripts/clean_pilot.py prepare -c "$C" --approve "$REVIEWED_SHA"
bash run run --no-sync python scripts/clean_pilot.py run -c "$C" --approve "$REVIEWED_SHA"
```

For endpoint generation set FEDRAG_GGUF to the pinned local file, use an
already authorized, private, sequential loopback service with the selected
alias and 2048 context, and set LM_STUDIO_BASE_URL including /v1. It must
also support /apply-template and /tokenize at the server root. The guarded
[WSL workflow](../../lm-studio-wsl-integration.md) remains separate. A matching
file digest and advertised alias cannot attest which file a server loaded.
The shared service sees each supplied passage and prompt. Disable its logs.

The trusted harness opens one site at a time and caches a frozen encoder
across compatible sites. Trained models load separately once per site during
evaluation. Model creation during local training and distribution is still
per client per phase. The coordinator accepts only addressed serialized
envelopes. Local scoring runs after serialization. Trusted preparation
and scoring have filesystem access. No untrusted process isolation is implied.

Each site keeps the original DB immutable. A fresh folder receives the
model, DB copy, validation file and rebuilt index. Store.load verifies
metadata, vector count and checksums. An atomic active.json replace publishes
one site. Failed builds leave inactive folders. Snapshot opening verifies
digests, client, partition, config, expected global version and index ID.
Preserve the entire private root including server/history.json. Rerun the
same configuration to continue from the last completed round with a fresh
local optimizer. Incomplete rounds may repeat. An incompatible root fails.
Keep old generations until verification. No distributed atomic commit or
power-loss durability guarantee. Never serve sites from a mixed round.
Use a new root to repeat training independently.

The run writes an atomic ZIP after training, after each evaluated site and
at termination. It contains manifest.json, routes.csv, scores.csv, report.md
and sha256.json. Check the printed external SHA separately. The manifest
records stage, calls, configuration, resource measurements and cumulative
round history. Exclude reused_rounds when counting new training. Partial ZIPs
are evidence only. Inference restarts from the beginning under a new run ID.
Preserve all attempts and never sum replays as independent observations.
The historical archive registrar is specific to the synthetic study schema.

## Retriever and training

BGE uses normalized CLS representations. Qwen embedding remains frozen.
Hard negatives rank other local documents by query term intersection.
Random sampling is seeded. Bounded top selection scans the site once per
sample. In-batch augmentation excludes known overlapping positive documents
and identical positives. Unjudged relevance can still cause false negatives.
Hotpot positives must match a whole annotated sentence. Longer split
sentences are conservatively ineligible. A site without pairs reports zero.

For normalized similarity scores divided by temperature, retrieval loss is
logsumexp over all candidates minus logsumexp over positives. Average by
the actual number of queries in each accumulated group including the last
short group. Add mu/2 times the sum of squared deviations from the detached
received trainable parameters once per optimizer step, then clip gradients.
FedAvg sets the proximal coefficient to zero. Report mean retrieval loss
and accumulated proximal penalties separately. AdamW and SGD start fresh
at every client round. BF16 is explicit and CUDA gated. last_layers selects
the final BERT blocks, zero trains the whole encoder. No generator updates.

[Flower FedAvg](https://flower.ai/docs/framework/ref-api/flwr.serverapp.strategy.FedAvg.html)
weights by unique eligible local queries, independent of epochs. The server
sends a full state and averages compatible trainable parameters only. It
preserves frozen parameters and buffers. Reject stale receipts, nonfinite
tensors, malformed shapes, missing replies and empty participation.
Every-round refresh includes all sites. Final-only refresh defers all
validation and redistribution to the final round. No intermediate model
may be served as current in that mode. Local-only starts from the shared
initialization. Personalization applies a fresh local fit to the final
global model. Frozen heterogeneous families never exchange parameters.
Model families, document allocation, participation and hardware are
independent factors. Coordinator decisions never compare raw retrieval scores.

In-process mode invokes ClientApp locally. The separate ServerApp path
uses Grid with a 300 second delivery timeout. For a provisioned federation
use [deployment instructions](../../federated-training.md), FED_CONFIG pointing
to the same protocol and a local absolute root on each host. Provision
partition.sha256 on the server and only the assigned numbered site folder
on each client. The server writes checkpoints under checkpoints/RUN_ID.
Matching configuration excludes the root path. Grid transport was mocked.
Cross-host identity binding, private provisioning and live recovery remain open.

## Benchmark definitions

- [HotpotQA](https://hotpotqa.github.io/) train v1.1 and labeled fullwiki
  dev v1, CC BY-SA 4.0. The context pilot uses a union of supplied contexts
  across sampled records, distinct from per-question distractor evaluation.
  The wiki profile instead streams a prefix of the processed introductory
  Wikipedia shards, strips markup per sentence, hashes titles to sites and
  ignores all supplied contexts. Neither run establishes full-corpus coverage.
  Missing support stays in the denominator. SQLite spooling limits ingestion
  memory. FAISS flat search, BM25 and the overlap guard still limit scale.
- [Natural Questions](https://github.com/google-research-datasets/natural-questions)
  uses simplified train v1.0 and original dev shards. The pilot retains
  answerable pages and multiple yes/no or token-span aliases, joins multiple
  short spans, and omits long-only and unanswerable examples. Page retrieval
  only in the supplied configuration. No official NQ long-answer or NQ-Open claim.
- [FeB4RAG](https://github.com/ielab/FeB4RAG/tree/b0fe9e19eddac3586fd54d30aebbb5d3d0d72118/dataset)
  remains a separate retrieval track. Run partitioning.native_feb on
  data/raw/feb to check 16 unique resources, request and judgment coverage,
  resource names and corpus checksums before using configs/feb.yaml.
  Corpus authorization, document-ID joins across resources and official
  RS/RM scorer agreement still require validation. No QA accuracy.

Training excludes held IDs and normalized questions, strips answers and
limits annotations to owned documents. Validation buckets depend on query
text, independent of the partition seed. Original and development corpora
can share documents. Standard IID shuffles sorted IDs. Mild, moderate and
strong Dirichlet topic skew use concentration 5, 1 and 0.1. Quantity
weights are proportional to inverse site rank raised to skew. Mixed
reassigns half the documents in expectation using those weights. Topic
and entity hash explicit labels and titles. Together and dispersed override
placement using offline labels and reject inconsistent constraints.
These are controlled interventions. No label enters model inference.

## Decisions and analysis

Retrieve up to candidates, report document coverage for the union of
each site's top 1, 5 and 10 **chunks**, and supply at most five admissible
whole passages for generation. Candidate ordering uses the existing
FAISS/BM25 reciprocal rank fusion. Handle equality is local. EgressGuard
can reject even short complete titles. H4 is a lexical check. In chain.v1
a bridge value must match a via key, whose link and value terms must occur
in cited evidence. Retain both sets of sources. This cannot verify semantic
entailment. Local contradictions withhold that site's claims. A missing or
failed selected client invalidates the decision.

Strict vetoes disagreement per key. Majority needs more than half of
nonabstaining voters for the key. Supermajority needs ceiling of two thirds
of selected sites, hence 4/5, 7/10 or 14/20. All require min_support.
Chain mode vetoes unresolved conflicts. Optional central selection receives
the question and the approved candidate only. The model may accept or
abstain. Postvalidation rejects extra fields or invented content and
preserves original provenance. This is constrained selection, with no
free-form central answer writing.

Primary pilot outcomes are technical completion and micro document recall
at ten. Secondary metrics include local evidence availability, exact
sentence retrieval, citation relevance, coverage and answer EM/F1 with
[Hotpot special-answer handling](https://github.com/hotpotqa/hotpot/blob/master/hotpot_evaluate_v1.py).
No sentence-level prediction file is emitted, so joint and supporting
answer scores remain null. Rates retain numerator and denominator.
Incomplete cases stay out of conditional metrics. EM bounds assign all
missing cases zero or one. Compare matches by held digest and question
ordinal on the same corpus. Effects are right minus left. Use 2,000 seeded
question resamples for at least ten questions and exploratory exact McNemar
for binary metrics. Repeated questions sharing articles may be dependent.
Use article clusters and multiple independent partition seeds before
research claims. Never pool clients, rounds or policies as independent trials.

Prioritize frozen references, then dense/BM25/hybrid and hybrid reranking,
then local/FedAvg/FedProx, personalization, heterogeneous families, 5/10/20
sites and finally decision modes. Change one factor per matched pair.
Hold out independent evaluation until choices are locked. No full matrix,
centralized public reference or official benchmark score has been measured.

## Resource review before execution

Planning ranges below assume one site at a time, one OpenMP thread, cached
dependencies and a dedicated 16 GiB CUDA device for GPU profiles. Runtime
estimates are rough allowances, excluding setup and data transfer. No GPU
throughput measurement exists for these new profiles. Replan after the first
approved subset. Budgeting disk includes working copies and checkpoint
retention. Decimal model download sizes exclude tokenizer and config files.

| Profile under configs/pilot | Calls and updates at most | Working RAM / VRAM | Disk and transfer | Time allowance |
|---|---|---|---|---|
| smoke.yaml | 0 LLM, 128 optimizer steps, 10 builds | 2–4 GiB / 0 | 0.1 GiB after setup, no weights | under 2 min |
| small.yaml | 0 LLM, 40 steps, 10 builds | 8–16 / 4–8 GiB | 10 GiB, 133 MB BGE + QA | 5–30 min |
| hotpot.yaml | 0 LLM, 10 steps, 5 builds | 12–24 / 6–12 GiB | 20 GiB, 438 MB BGE + QA | 15–90 min |
| frozen.yaml | 50 local, 0 central, 0 steps | 8–16 / 8–12 GiB | 15 GiB, 5.16 GB + QA | 5–30 min |
| wiki.yaml | 0 calls or steps, 5 builds | 4–8 / 0 GiB | 10 GiB plus staged shards, 133 MB BGE | 5–60 min CPU |
| nq.yaml | 0 calls or steps, 5 builds | 4–8 / 0 GiB | 10 GiB plus staged shards, 133 MB BGE | 5–60 min CPU |

[HotpotQA downloads](https://hotpotqa.github.io/) include approximately
600 MB train and 45 MB development. A file limit bounds records processed,
not source file size. Prefer independently approved slices and record their
hashes. For whole Wikipedia plan tens of GB of transfer and at least
hundreds of GB working space pending shard measurements. Full NQ and BEIR
resource downloads require individual sizing and access review. None is
part of the offline verification.

Flat FP32 storage is approximately 4 × dimension × chunk count bytes before
metadata. Ten million 768-wide chunks alone require 30.72 GB. SQLite,
spooling, sparse postings and old generations add to this. Small FedProx
plans about 1.60 GB checkpoint tensors and at most 4.00 GB model tensors
exchanged across two rounds. Base FedAvg plans 2.63 GB and 6.57 GB respectively.
Actual reports count Flower record payloads in each direction, excluding
network framing. QA byte counts cover serialized Query and response payloads.
Peak host RSS is process lifetime high-water on Linux. CUDA peak covers
this process's PyTorch allocator only. A separate model service needs its own
measurement. Index timing includes embedding, writing and loading.

Model provenance follows [the existing registry](../../models.md) and
[pilot pins](../../../src/fedrag/pilot.py). Checked Hub metadata and model cards
on 2026-12-19. Weight sizes are downloads. Memory estimates include overhead.

| Model | Frozen or trainable and formatting | Precision, device and planning memory |
|---|---|---|
| [BGE small](https://huggingface.co/BAAI/bge-small-en-v1.5) and [base](https://huggingface.co/BAAI/bge-base-en-v1.5) | MIT BERT WordPiece, 384/768, 512 positions, CLS/L2, BGE query instruction and plain passages | 133/438 MB, FP32 CPU or CUDA, allow 1–3 GiB inference, training above |
| [Qwen embedding](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | Apache 2.0 frozen decoder, BPE, 1024, last token/L2, task instruction for queries, plain passages, 32768 positions | 1.192 GB, FP32 default encoder, allow 3–6 GiB for short inputs |
| [Qwen reranker](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B) | Apache 2.0 frozen causal decoder, BPE, formatted instruction/query/document, yes/no next token, conservative 32K limit | 1.192 GB, saved dtype on explicit CPU/CUDA, allow 2–5 GiB for short pairs |
| [8B GGUF](https://huggingface.co/lmstudio-community/Qwen3-8B-GGUF) and [4B GGUF](https://huggingface.co/lmstudio-community/Qwen3-4B-GGUF) | Apache 2.0 Qwen3 causal decoder, embedded BPE/chat template, no thinking, 2048 operational cap, frozen | Q4_K_M 5.028/2.497 GB, CPU or GPU service, allow 6–9/4–6 GiB, no relaxation of staged WSL floors |

The alternative 4B GGUF is pinned to aaffcf9c16d545f8a889846b98676ddf359aa9e9.
Its [upstream model](https://huggingface.co/Qwen/Qwen3-4B) supports a 32K
native context. The pilot does not use long-context scaling. The registry
checks cached tensor SHA values before loading real adapters. Tokenizers
come from the same revisions. Model-specific device support, timings,
reranking gains and long-input limits need live tests.
