# Early framework design decisions

The original WSL2 prototype used Python 3.11, the Flower Message API and sequential delivery for low-memory tests. The [workstation audit](ENVIRONMENT_SETUP.md) records its environment. A tiny trainable projection over hashed features isolates optimizer and aggregation tests from downloads. Scientific runs select pinned encoders explicitly.

## Boundaries and tradeoffs

* SQLite stores local provenance alongside chunk references. Random citation handles avoid exposing source titles or global identifiers. FAISS IndexFlatIP gives exact cosine ranking on normalized embeddings. RRF avoids direct comparison of BM25 and cosine scores.
* A single approved claim format serves both aggregation modes. It reduces the number of unstructured fields available for disclosure. The common key "answer" exposes a concise response. Key-based conflict detection is deliberately conservative.
* Synthetic runs use Flower's weighted strategy with an in-process transport to avoid a Ray cluster on the laptop. The production entry point delegates delivery to Grid. The secure aggregation incompatibility is recorded in the [training notes](FEDERATED_TRAINING.md).
* Use YAML plus validated overrides to avoid repeating nearly identical client-count files. A shared CLI handles staged and one-shot runs. The separate FastAPI applications keep administrative actions outside the coordinator.
* The matrix is generated only. Full datasets, real model downloads, GPU runs and long jobs require a separate operator decision. No source-code redistribution terms have been chosen.
