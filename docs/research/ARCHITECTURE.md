# Research Architecture

```mermaid
flowchart LR
    Q[Question] --> R1[Five independent retrieval clients]
    R1 --> E[Independent evidence stores]
    E --> G[Shared Qwen generator]
    G --> V[Structured output]
    V --> P[EgressGuard]
    P --> L[Local evidence verifier]
    L --> A[Aggregator replay]
    A --> O[Answer or abstention]
```

- Five logical clients own independent synthetic stores and FAISS/BM25 indexes.
- Retrieval is CPU-only; one shared CUDA endpoint performs sequential generation.
- Evidence stays within the originating client; aggregation receives only approved packets.
- Generation, EgressGuard, local verification and aggregation are distinct stages.
- Strict conflict veto, majority and supermajority are replay policies, not changes to local model weights.
- This is federated inference, not federated model training.
