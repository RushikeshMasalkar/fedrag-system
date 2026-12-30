# FedRAG: A Cross-Silo Retrieval-Augmented Generation System

FedRAG simulates five clients that search their own documents, share a local language model and send short, verified claims to a coordinator.

![Python 3.11](https://img.shields.io/badge/Python-3.11-285780)
![Retrieval with FAISS and BM25](https://img.shields.io/badge/Retrieval-FAISS%20%2B%20BM25-16624B)
![Qwen3-8B](https://img.shields.io/badge/Qwen3-8B-644498)

[Architecture](#system-architecture) · [Quickstart](#quickstart) · [Results](#experimental-results) · [Reproducibility](#reproducibility) · [Documentation](docs/README.md)

## Overview

**Can a coordinator answer factual questions without collecting the source documents?** Track A tests where useful evidence is lost between retrieval, generation and the final vote. Both final systems found the reference page on every owner route. The stronger system answered just 8 of 20 development questions correctly.

[Implementation is complete](PROJECT_STATUS.md). Architecture optimization is closed. Both candidates failed development acceptance. No further experiments are authorized.

## Key capabilities

- Search separate SQLite stores using dense and lexical rankings with fixed model weights.
- Fit whole passages and bind each citation to evidence held by the responding client.
- Screen disclosure locally and distinguish an explicit abstention from a failed route.
- Replay voting policies on the same packets and verify historical builds offline.

## System architecture

### From question to proposal

```mermaid
---
config:
  flowchart:
    wrappingWidth: 380
    rankSpacing: 46
    nodeSpacing: 28
    padding: 10
---
flowchart TB
    subgraph Input["Query routing"]
        direction LR
        Q([User or development question]) --> C["Coordinator · five sequential routes"]
    end
    Input --> S
    subgraph S["Five clients · one host"]
        direction LR
        A0[(Client 0)] ~~~ A1[(Client 1)] ~~~ A2[(Client 2)] ~~~ A3[(Client 3)] ~~~ A4[(Client 4)]
    end
    S -->|One client at a time| L["Private SQLite · local IDs and chunks<br/>Independent dense and lexical indexes"]
    L --> D["BAAI/bge-small-en-v1.5<br/>384-D normalized vectors<br/>FAISS inner product"]
    L --> B["BM25Okapi<br/>Lexical matching<br/>on local chunks"]
    D -->|Up to 20 dense hits| R["Reciprocal rank fusion · constant 60<br/>Retain up to 10 chunks · take the top 5"]
    B -->|Up to 20 sparse hits| R
    R --> P["P1–P5 · fit a whole-passage prefix<br/>2,048 context − 256 completion − 32 margin<br/>Maximum prompt · 1,760 tokens"]
    P -->|Question and displayed passages| Shared
    subgraph Shared["Shared local service"]
        direction LR
        G["Qwen3-8B Q4_K_M · llama.cpp<br/>One generation per fitted route<br/>Sequential requests"] --> J["JSON to requesting client<br/>Answer with one citation<br/>or explicit abstention"]
    end
    style Input fill:transparent,stroke:#35659a
    style Shared fill:transparent,stroke:#7751af
    classDef route fill:#e3efff,stroke:#35659a,color:#132e50
    classDef local fill:#e3f5ea,stroke:#36805a,color:#103c2a
    classDef model fill:#f1eaff,stroke:#7751af,color:#39205c
    class Q,C route
    class A0,A1,A2,A3,A4,L,D,B,R,P local
    class G,J model
    style S fill:transparent,stroke:#729787
```

The harness prepares the rankings in advance. Only the executing client's fitted passages enter a generation request. The shared service sees those passages. The coordinator receives no passage text. The 256-token completion reserve and 32-token safety margin leave 1,760 prompt tokens. A route that cannot fit one passage fails before generation.

### From local checks to a scored decision

```mermaid
---
config:
  flowchart:
    wrappingWidth: 380
    rankSpacing: 46
    nodeSpacing: 28
    padding: 10
---
flowchart TB
    subgraph Client["Local release checks"]
        V["Validate JSON · resolve any citation<br/>Verify immutable binding and client ownership"]
        V --> E["EgressGuard · length and disclosure limits<br/>Protect source text and titles<br/>H4 lexical support for claims"]
        E -->|Supported claim| A["Approved answer<br/>packet"]
        E -->|Explicit abstention| B["Empty packet"]
        E -->|Failed checks| X["Rejected route<br/>No packet"]
    end
    A --> C["Coordinator · require all five packets"]
    B --> C
    X -. Missing .-> C
    C -->|Five present| T["Group normalized answers<br/>Require two distinct clients<br/>Veto competing values"]
    C -->|Any missing| I["Incomplete execution"]
    T -->|Quorum, no veto| Y["Final answer<br/>Deterministic spelling"]
    T -->|No quorum or conflict| N["Abstention"]
    Y --> F["Fixed outcome"]
    N --> F
    I --> F
    F --> M["Trusted scoring · EM, F1 and coverage<br/>Technical completion and selective accuracy"]
    R["Reference labels"] -->|After decision| M
    M --> D["Provenance and privacy diagnostics<br/>Resources and call counts"]
    D --> Z([Sanitized receipt])
    classDef check fill:#fff2d5,stroke:#ad7515,color:#543600
    classDef packet fill:#d9f5f1,stroke:#20776c,color:#093e3a
    classDef route fill:#e3efff,stroke:#35659a,color:#132e50
    classDef fail fill:#ffe7e7,stroke:#b54949,color:#641d24
    classDef audit fill:#edf0f4,stroke:#687484,color:#202c3b
    class V,E check
    class A,B,Y,N packet
    class C,T,F route
    class X,I fail
    class R,M,D,Z audit
    style Client fill:transparent,stroke:#ad7515
```

Only approved answers and valid empties cross the packet boundary. The dashed line marks an absence. Any failure, including invalid JSON, leaves the coordinator one packet short. Historical H4 checks lexical support. [V4](src/fedrag/track_a/arch_b.py) resolves a cited value, while [V5](experiments/v5/literal.py) first requires a unique eligible literal in the chosen passage.

## Query workflow

1. Each site searches locally. If the prompt is too long, the client drops the last passage and checks the budget again.
2. The client resolves the model's passage position against that exact prefix. A proposal cannot borrow support from another site.
3. With five packets, strict voting returns the most frequent approved spelling of the winning value. The lowest supporting client ID breaks a spelling tie.
4. The evaluator looks up references only after all policy decisions are fixed.

See the [query sequence](docs/system-architecture.md#query-lifecycle) and [worked voting examples](docs/system-architecture.md#aggregation).

## Experimental layouts

Both layouts use the same 20 Natural Questions training-split questions, 200 pages and five clients. Allocation seed 42 fixes each page's first owner.

| Layout | Page ownership | Pages per client |
|---|---|---:|
| A1 | One client | 40 |
| A2 · primary | First owner and next client on a ring | 80 |

An [example assignment](docs/evaluation.md#ownership-example) shows why two votes can come from a single page.

## Technology stack

| Layer | Implementation |
|---|---|
| Environment | Python 3.11, uv, PyTorch |
| Indexing and ranking | SQLite, BGE-small, FAISS, BM25Okapi, reciprocal rank fusion |
| Generation | Qwen3-8B Q4_K_M served by llama.cpp |
| Release and scoring | Pydantic, EgressGuard, lexical H4 and deterministic voting |

[Flower training](docs/federated-training.md) belongs to a separate research path. Track A keeps model weights fixed.

## Quickstart

On Linux or WSL2, follow the [locked installation steps](docs/setup.md#install-the-locked-environment) for a full Git clone, Python 3.11 and uv. From the repository root, verify the historical V4 plan without downloading models or data.

```bash
bash run run --offline --frozen --no-sync python scripts/track_a.py plan --arch-b
```

Look for `track-a.arch-b.v4`, `"approval_required": true` and a fingerprint beginning `295a9400`. The planner needs no credentials or GPU.

## Experimental results

**Strict A2 development cohort** · 20 questions, 100 client routes, 40 owner routes.

| Measure | Architecture B V4 | Architecture B V5 | Acceptance gate |
|---|---:|---:|---:|
| Exact match | **8/20 (40%)** | **3/20 (15%)** | ≥9/20 (45%) |
| Technical completion | **16/20 (80%)** | **13/20 (65%)** | ≥19/20 (95%) |
| Coverage | 11/20 (55%) | 8/20 (40%) | — |
| Selective exact match | 8/11 (72.73%) | 3/8 (37.50%) | — |
| Mean token F1 | 0.4667 | 0.2167 | — |
| Owner page Recall@5 | 40/40 (100%) | 40/40 (100%) | — |

Neither system met either numerical gate. Acceptance also required [integrity, privacy and operational checks](docs/evaluation.md#decision-and-paired-comparison). V4 remains the historical comparator. V5 was the final candidate.

**Why perfect page recall was insufficient.** Only 36 of 40 owner routes displayed a reference span. Even with the right page, a client could select the wrong value or fail verification. V5 lost four correct decisions to missing packets and one to wrong agreement. It gained none. On question 11, two replicas supported the same incorrect answer.

[Paired analysis](docs/research/results/track-a-v5-closeout.md) · [Earlier candidates](docs/research/FEDRAG_BASELINE_FINAL.md#historical-development-evidence) · [Metric definitions](docs/evaluation.md#scoring)

## Repository structure

```text
fedrag-system/
├── .github/         Lightweight repository checks
├── configs/         Study settings, public fixtures and model pins
├── docs/            Guides and historical research records
├── experiments/     V5 assembly and release checks
├── notebooks/       Index and 24 historical notebooks
├── prompts/         Versioned generation templates
├── scripts/         Planners, evaluation and audit tools
├── src/fedrag/      Client, coordinator and evaluation code
├── tests/           Regressions, fixtures and reconstruction
├── pyproject.toml   Project metadata
├── run              Bash wrapper for uv
└── uv.lock          Locked dependencies
```

## Reproducibility

The [offline checks](docs/reproducibility.md) reconstruct [V4](https://github.com/RushikeshMasalkar/fedrag-system/commit/4cacb553cae7da943c6453c2423a2e17022443ee) and [V5](https://github.com/RushikeshMasalkar/fedrag-system/commit/8222533b0a857936572ac9afa2546dc83850ba76) from pinned Git trees and compare complete planner output and notebook bytes. No cells run. Recounting measured scores requires private receipts. Raw data, model weights and result archives stay outside Git.

## Limitations

One small, reused development sample cannot establish generalization. Selective accuracy omits unanswered questions. The shared host and generator limit isolation, and lexical support cannot prove entailment. The study establishes no formal privacy guarantee.

**Scientific baseline freeze was not approved. Formal evaluation remains outstanding.**

## Documentation

| Goal | Start here |
|---|---|
| Trace the implementation | [Architecture](docs/system-architecture.md) · [Source map](docs/system-architecture.md#implementation-map) |
| Check a result | [Evaluation](docs/evaluation.md) · [Engineering decision](docs/research/FEDRAG_BASELINE_FINAL.md) |
| Audit history | [Research index](docs/research/README.md) · [Notebook archive](notebooks/README.md) |
| Work locally | [Setup](docs/setup.md) · [Reproducibility](docs/reproducibility.md) · [Contributing](CONTRIBUTING.md) |

## Citation and licensing

Cite this repository by title, URL and exact Git revision. Identify the study and layout when quoting a result. The [license notice](LICENSE) grants no redistribution license. Third-party software, datasets and model weights retain their respective licenses.
