# FedRAG: A Cross-Silo Retrieval-Augmented Generation System

A reproducible experimental framework for cross-silo retrieval-augmented generation using client-local retrieval, shared language model inference, evidence verification, controlled disclosure and deterministic aggregation.

FedRAG studies what happens between finding a relevant page and delivering a correct answer. In the final development comparison, both systems retrieved the reference page on every owner route, yet the stronger system answered only 8 of 20 questions correctly.

[Architecture](#system-architecture) · [Quickstart](#quickstart) · [Experimental setup](#experimental-setup) · [Results](#experimental-results) · [Reproducibility](#reproducibility) · [Limitations](#limitations) · [Documentation](#documentation)

## Overview

When documents are split across silos, one site may hold the only useful evidence. Another may have a copy of the same page. FedRAG asks whether a coordinator can answer a question from short, cited claims without collecting the underlying documents.

The implementation simulates five logical clients on one host. Each searches its own store and uses a shared local inference service. The coordinator receives only approved packets. Track A studies federated retrieval with fixed model weights. The repository's separate federated training experiments have their own protocols.

**Engineering is complete and architecture optimization is closed for this cycle.** Both final candidates failed development acceptance. No further execution is authorized.

## Key Features

- Five client-specific document stores with independent dense and sparse indexes.
- Hybrid retrieval with reciprocal rank fusion and prompt fitting by whole passage.
- Shared language model inference with client-local citation and ownership checks.
- Controlled disclosure and lexical evidence verification before release.
- Deterministic aggregation with explicit abstentions and missing-packet accounting.
- Versioned configurations, reconstructable notebooks and sanitized experimental receipts.

## System Architecture

Each client follows the same path in sequence. The shared inference service sees the question and one client's fitted passages per request. The coordinator never needs those passages.

```mermaid
flowchart TD
    Q[User query] --> C[Coordinator]
    C -->|Route to all five| R
    subgraph S["Logical client × 5 · separate stores on one host"]
        R[Search local document store] --> D[Dense retrieval]
        R --> B[Sparse retrieval]
        D --> F[Reciprocal rank fusion]
        B --> F
        F --> P[Fit ranked passages]
        V[Validate citation and provenance] --> G[Disclosure guard]
        G -->|Eligible claim| H[H4 verification]
        H -->|Pass| A[Approved answer packet]
        G -->|Valid empty| E[Abstention packet]
    end
    P -->|One site at a time| L[Shared Qwen3 inference service]
    L --> V
    A --> K[Coordinator checks five packets]
    E --> K
    K -->|All present| T[Strict aggregation]
    K -->|Any route failed| I[Incomplete]
    T --> Y[Answer]
    T --> N[Abstention]
```

## How It Works

1. The coordinator routes the question to all five clients.
2. Each client combines its dense and sparse rankings and fits up to five passages into the prompt.
3. The shared service proposes a cited answer or explicitly abstains.
4. The client resolves the citation against its own displayed passages and checks disclosure limits.
5. Historical H4 checks lexical support for a proposed claim. A rejected route supplies no packet. A genuine abstention supplies an empty one.
6. With all five packets present, strict aggregation requires two agreeing sites and vetoes any competing value. Missing packets make the question incomplete.
7. The trusted evaluator reads reference labels after decisions and records scores and accounting.

See the [query sequence](docs/system-architecture.md#query-lifecycle) for the packet and scoring boundaries.

## Technology Stack

| Component | Technology or model | Purpose |
|---|---|---|
| Runtime | Python 3.11, uv | Locked environment and offline checks |
| Storage | SQLite | Site-local text and provenance |
| Dense retrieval | BAAI/bge-small-en-v1.5, FAISS | Search normalized 384-dimensional vectors |
| Sparse retrieval | BM25Okapi via `rank_bm25` | Rank lexical matches |
| Generation | Qwen3-8B Q4_K_M, llama.cpp | Serve structured responses sequentially |
| Verification | EgressGuard, H4 | Screen disclosure and cited word overlap |

## Quickstart

Use Linux or WSL2 with Bash, Git, Python 3.11 and uv. Clone the full history for notebook reconstruction.

```bash
git clone https://github.com/RushikeshMasalkar/fedrag-system.git
cd fedrag-system
export UV_PROJECT_ENVIRONMENT="$PWD/.venv"
bash run sync --locked --python 3.11 --extra cpu --extra models --extra evaluation --group dev
bash run run --offline --frozen --no-sync python scripts/track_a.py plan --arch-b
```

Installation may fetch Python packages. The offline planner needs no model weights, dataset, GPU or credentials. It prints JSON with `"version": "track-a.arch-b.v4"`, `"approval_required": true` and a fingerprint beginning `295a9400`. See [setup](docs/setup.md) for environment details. The historical GPU runs used separately provisioned assets.

## Experimental Setup

Track A used 20 development questions and 200 pages from the Natural Questions training split. Allocation seed 42 fixed page ownership across five clients.

| Layout | Ownership | Pages per client |
|---|---|---:|
| A1 | One owner per page | 40 |
| A2, primary | The same owner plus the next client on a ring | 80 |

Both runs used the stack above, reciprocal rank fusion, historical H4 and strict aggregation. V4 emitted an answer and a citation. V5 selected a displayed passage before copying a literal that had to occur uniquely in that passage. The [evaluation guide](docs/evaluation.md) defines the denominators and acceptance gates.

## Experimental Results

**Strict A2 development results** use all 20 questions unless the denominator is shown separately.

| Metric | Architecture B V4 | Architecture B V5 |
|---|---:|---:|
| Exact match (EM) | 8/20 | 3/20 |
| Accuracy | 40% | 15% |
| Technical completion | 16/20 | 13/20 |
| Coverage | 11/20 | 8/20 |
| Selective EM | 8/11 | 3/8 |
| Mean token F1 | 0.4667 | 0.2167 |
| Owner Recall@5 | 40/40 | 40/40 |

Acceptance required at least **9/20 exact matches and 19/20 complete questions**, plus all integrity, privacy and operational checks. Neither candidate met the criteria. **V4 remains the strongest measured historical comparator.** V5 lost four correct answers to incomplete delivery and one to incorrect agreement. It gained no correct answers.

[Paired analysis](docs/research/results/track-a-v5-closeout.md) · [Historical comparisons](docs/research/FEDRAG_BASELINE_FINAL.md#historical-development-evidence)

## Repository Structure

```text
fedrag-system/
├── configs/         Study configurations and model pins
├── docs/            Guides, research records and historical reports
├── experiments/     V5 assembly and independent release checks
├── notebooks/       24 preserved experimental notebooks
├── prompts/         Versioned generation templates
├── scripts/         Planners, evaluation and audit tools
├── src/fedrag/      Retrieval, generation, verification and coordination
├── tests/           Regressions, synthetic fixtures and reconstruction
├── pyproject.toml   Project metadata
├── run              Bash wrapper for uv
└── uv.lock          Locked dependencies
```

## Reproducibility

The [reproducibility guide](docs/reproducibility.md) lists the full source and specification fingerprints for [V4](https://github.com/RushikeshMasalkar/fedrag-system/commit/4cacb553cae7da943c6453c2423a2e17022443ee) and [V5](https://github.com/RushikeshMasalkar/fedrag-system/commit/8222533b0a857936572ac9afa2546dc83850ba76). Offline checks reconstruct embedded patches from pinned Git commits and compare planner output and notebook bytes without running cells. A measured recount also requires private receipts. Raw data, model weights and result archives are excluded from Git.

## Limitations

The small development cohort was reused. Low coverage and incomplete technical delivery limit the interpretation of selective EM. Logical silos share a host and an inference service, so the experiment establishes no formal privacy guarantee. H4 cannot establish semantic entailment, and two votes can repeat an error from one page. These results do not establish benchmark generalization or production readiness.

**Scientific baseline freeze is not approved. Formal evaluation remains outstanding.**

## Documentation

| Topic | Reference |
|---|---|
| Navigation and status | [Documentation index](docs/README.md) · [Project status](PROJECT_STATUS.md) |
| Design and methods | [Architecture](docs/system-architecture.md) · [Evaluation](docs/evaluation.md) |
| Engineering checks | [Setup](docs/setup.md) · [Reproducibility](docs/reproducibility.md) |
| Research evidence | [Final decision](docs/research/FEDRAG_BASELINE_FINAL.md) · [Study history](docs/research/README.md) |

## Citation and License

For a reproducible reference, identify the repository and exact Git commit used. See the [repository license notice](LICENSE). Third-party software, datasets and model weights retain their respective licenses.
