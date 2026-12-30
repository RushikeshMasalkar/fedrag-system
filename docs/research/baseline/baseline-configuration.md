# Frozen synthetic reference · I6 clean v1

See the [freeze record](i6-freeze-record.md) and [development evidence](../results/full-development-results.md).

I6 uses five logical cross-silo clients on one Kaggle Tesla T4 host.
Each store has independent CPU FAISS and BM25 indexes. Frozen
BAAI/bge-small-en-v1.5 (384 dimensions, revision
`5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`) feeds hybrid reciprocal
rank fusion with top five evidence chunks subject to context fitting.
One shared CUDA llama.cpp service at
`0c93da0d76cbbb62489684e048407cfeff73bd31` handles sequential requests
using lmstudio-community/Qwen3-8B-GGUF Q4_K_M revision
`07ebe812301319d9947477e3a94ab8aa587bb3af`, context 2048, maximum
256 completion tokens and temperature zero.

[Minimal V3](../../../prompts/minimal.v3) uses direct-answer.v3 and opaque
handles. EgressGuard precedes unchanged H4 lexical screening. Strict
aggregation requires two distinct clients and vetoes disagreement.
Replay majority and supermajority separately. See [ordering](../archive/architecture-history.md).

This documentation decision changes no defaults. Shared infrastructure
limits isolation and H4 cannot prove semantic entailment. This is frozen
federated inference without federated training. Full development completed for I6. The [3J synthetic held-out study](../results/phase-3j-results.md) later completed J2. This freeze applies only to synthetic I6. The [Track A decision](track-a-freeze-record.md) is separate. Production
readiness has not been established.

## Phase 3L · Separate real-data reference

[hotpot-e2e.v1](../../../configs/pilot/phase3l.yaml) uses L1 as the primary
reference, with the same direct-answer.v3 prompt, H4, guard and strict
minimum two as frozen I6. The corpus, GPU retriever and question scoring
differ. The five-site top-five prompt uses a whole-chunk budget. [3K](../results/phase-3k-results.md)
pins the shared document assignment. See the [3L protocol](../protocols/phase-3l-protocol.md)
for L0, L2 and the optional trained and chain arms.
