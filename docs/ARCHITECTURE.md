# Architecture

For the current shared-service study see the [I6 architecture](research/ARCHITECTURE.md) and [live experiment history](research/RESEARCH_PROGRESS.md). The following material retains its original scope and chronology.

Query → coordinator → selected client endpoints → local FAISS and BM25 → reciprocal rank fusion → optional reranker → local generator → disclosure check → answer reconciliation or synthesis.
Each client owns storage, citation resolution, training examples and model cache. Flower sends versioned encoder weights to clients and combines example-weighted updates. The offline benchmark preparer and evaluator are trusted research tools outside the coordinator.

```text
                              query
                                |
                         coordinator
                        /      |      \
                    silo 0   silo 1   ... silo N
                       |       |             |
                  each uses private SQLite + FAISS + BM25
                  then fusion, reranking and generation
                       |       |             |
                  disclosure guard in each silo
                        \      |      /
                       approved claims
                              |
                deterministic votes or synthesis
                              |
                       cited response

Flower Grid -> common weights -> local contrastive optimization
     ^                                     |
     +------ arrays and scalar metrics ----+
     |
weighted average -> checkpoint -> local rebuild and validation
```

The client and coordinator FastAPI apps share a source package. Production separation depends on process, filesystem and network boundaries. The sequential harness imports both for testing.
