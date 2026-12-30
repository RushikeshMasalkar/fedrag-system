# Historical framework experiments

These profiles document earlier work. See [offline verification](reproducibility.md) for current checks. No live execution is authorized.

## Controlled synthetic evaluation

See the [Phase 3F protocol](MULTI_SCENARIO_EVALUATION.md) and [scoring rules](METRICS.md). Compare retrieval methods on matched client-query pairs and replay support thresholds on identical approved packets. Keep regression, smoke and evaluation costs separate. See the [historical V1 observations](baseline-v2.md) and [Phase 3G paired study](ABLATION_PROTOCOL.md).

For a complete pilot, verify 16 recorded and completed instances, 80 primary retrieval routes and at most 78 attempted completions. The optional paired retrieval sweep produces 240 ranking rows. The three-threshold replay produces 48 decisions when every route succeeds. Inspect any discrepancy before interpreting scores.

## Other repository experiments

In these archived examples, `fedrag` abbreviates `bash run run --no-sync python -m fedrag`. See the [original shell function](https://github.com/RushikeshMasalkar/fedrag-system/blob/7633a5380da49c9347361de6f223335673d43981/README.md#run-in-ubuntu-wsl2). Print configurations without running them with fedrag matrix -c configs/research.yaml > matrix.jsonl. Use one line as a JSON --set argument to fedrag run. Select the appropriate dataset and explicit downloads first. Five seeds are listed. The frozen embedding profile cannot train. FeB4RAG retains official resources and skips QA synthesis. Avoid interpreting repeated equivalent configurations as independent trials.

```bash
fedrag run --set '{"clients":20,"algorithm":"frozen","retrieval":"bm25"}'
fedrag run --set '{"clients":5,"algorithm":"local","retrieval":"dense"}'
fedrag run --set '{"baseline":"independent","algorithm":"frozen"}'
fedrag run --set '{"baseline":"central","algorithm":"frozen","k":20}'
fedrag run -c configs/laptop.yaml --set '{"synthesis":true}'
fedrag run -c configs/research.yaml --set '{"algorithm":"fedavg","rerank":true}'
fedrag run -c configs/research.yaml --set '{"algorithm":"frozen","encoder":"embedding"}'
```

The central setting pools public benchmark documents into one offline non-private utility reference. Never use it on already siloed data. The independent baseline averages separate client answers to the same questions. The distributed baseline retrieves k chunks per client. For five clients at k=4 the total budget is 20. Match that budget with central k=20 and candidates at least 20. Increasing the number of clients at fixed local k also increases the total evidence budget. Report this difference and monitor prompt limits. BM25 mode still builds a dense index for subsequent comparisons but uses only sparse ranks for the query.

IID shuffles documents with the fixed seed then assigns round-robin. Non-IID uses metadata topics if complete, otherwise TF-IDF with up to 8192 terms and seeded mini-batch k-means with up to 20 clusters. Per-topic symmetric Dirichlet concentrations are 5, 1 and 0.1 for mild, moderate and strong. Empty clients are permitted. The demo fixes 30 documents for every client count. Compare matched held digests and seeds. Gold document sets can span clients.

Offline retrieval metrics use distinct document IDs and interleaved local ranks with client-index tie breaking. Local recall uses the global gold set. Training validation uses the local subset. Track recall at 5 and 10, precision at 10, reciprocal rank through 10 and linear-gain nDCG. Supporting documents are the relevance labels for HotpotQA. Citation precision counts cited gold documents. Supporting-fact F1 treats every intact sentence in cited chunks as predicted. Token F1 and normalized EM use English normalization. Completeness uses gold document coverage and faithfulness uses lexical claim-token coverage. These proxies cannot establish entailment or official benchmark scores.

Aggregation A normalizes key/value pairs, counts unique clients, retains opaque citations and withholds conflicting keys. Agreement is uncalibrated. Multiple different correct answers under the same key can cause abstention. Aggregation B sends the query and approved packets to the configured synthesis endpoint. It rejects invented handles, but factual consistency needs review. Compare modes on the same frozen partitions and budgets by toggling synthesis only. Live synthesis was not run.

## Staged synthetic inference

A Kaggle Linux pilot completed one synthetic parcel query across five logical clients using real BGE-small retrieval and real Qwen3-8B Q4_K_M generation. This is documented in [five-client report](research/results/kaggle-five-client-pilot.md). It establishes engineering integration for that fixture only, not benchmark generalization or formal privacy. The reported success used commit `c9ee0e19a04d3d7168c6dc9d7b0fd4a93d7a9f3f` with temporary notebook fixes; the permanent fixes still require a fresh Kaggle reproduction.

Run from the project root using Ubuntu and the existing linked environment. Use only synthetic client files. Keep the verified BGE-small cache, Qwen3-8B Q4_K_M file, and ignored environment file available. The laptop profile expects LM_STUDIO_MODEL=qwen3-8b and LM_STUDIO_BASE_URL=http://127.0.0.1:1234/v1. Set `FEDRAG_GGUF` to the absolute path of the verified local GGUF. Start the Windows LM Studio loopback server with Qwen unloaded. Confirm redaction on and sensitive-content, token, verbose and disk logging, LAN access, CORS and both MCP options off. The confirmation flag attests to the desktop controls. Preflight also checks the saved server preferences and listener.

```bash
bash run run --no-sync --env-file .env python scripts/check_fedrag.py --dry-run
bash run run --no-sync --env-file .env python scripts/check_fedrag.py --confirm-privacy
```

Dry run checks inventory and cache without building indexes, loading models, sending evidence or waiting for generation memory. Its exit status covers retrieval readiness. Read generation_floor_met_at_preflight separately. Live execution rechecks available memory after the retrieval process exits. If generation RAM is temporarily below the 8.5 GiB floor, it waits up to generation_memory_wait_seconds (120 seconds by default), polling every generation_memory_poll_seconds (5 seconds). Generation requires generation_memory_stable_samples (3 by default) consecutive samples at or above the floor with no paging activity. A failed RAM or paging sample resets the consecutive count. The runner reports concise progress about every 15 seconds; timeout blocks generation without repeating retrieval. Before loading Qwen, it revalidates staged state, fixture and model fingerprints, privacy settings, and model identity. The separate 1 GiB remaining-memory protection during generation is unchanged.

1. Allow 4 GiB available on Windows and 2 GiB available in WSL for retrieval. These figures share physical RAM. The prior single-silo BGE pilot peaked at 742.46 MiB process RSS. One child process shares frozen encoder weights across five sequential local builds. Each client uses its own SQLite chunks, FAISS index, BM25 statistics and hybrid RRF search. Ordered opaque handles preserve the original local top-k results.
2. After process exit, validate every local handoff and hash the GGUF. The prior single-client Qwen run reached 383 MiB available Windows memory. The laptop profile adds 1.47 GiB to the previous 7.03 GiB planning floor, targeting 8.5 GiB before loading. This is a conservative allowance, not a guarantee. The runner requests one instance with 2,048 tokens, one prediction and a 600-second idle TTL. It stops dispatch if availability falls below 1 GiB before a client. Allow time for the 5 GB file hash and cold load. Five structured calls at the earlier 9.18 seconds per call suggest about 46 seconds of generation plus checks. Budget several minutes overall. No downloads or training are part of this path.
3. Each service resolves its own handles and applies direct-answer.v1, response checks and EgressGuard. Empty retrieval skips generation. The deterministic reducer withholds conflicting answers and requires two supporting clients by default. The in-memory result preserves citations. The standalone report omits answers and citation values.

### Fixtures and profiles

Use --config with a copy of configs/staged.yaml. The fixture directory contains queries.json (a JSON array of Query objects with unique IDs) and one JSON array of Document objects per client in 0.json through N-1.json. Use [] for an empty silo. Change the local document text in a separate fixture to test agreement, conflicting facts, irrelevant contexts or changes. Query and client positions index the metrics. Choose min_support for the desired quorum. The runner checks integration and contracts. Scoring answer correctness needs a separate labeled evaluation.

For a provisioned research machine use profile research, settings.device cuda or cpu, settings.encoder small, base or embedding from configs/models.yaml, and set settings.clients, settings.batch, threads and workers. Use frozen endpoint generation with disclosure enabled. The following top-level example configures two separate loopback services for two clients. Replace the example revisions with the deployed revisions. One shared service entry is also supported.

```yaml
profile: research
workers: 2
threads: 2
services:
  - {url: 'http://127.0.0.1:1234/v1', model: qwen3-8b, revision: Q4_K_M}
  - {url: 'http://127.0.0.1:1235/v1', model: qwen3-8b, revision: Q4_K_M}
```

Optional key_env names the environment variable holding a service token. Research services are operator-provisioned with their own memory, privacy and concurrency limits. The runner verifies listed IDs. Research revisions are operator declarations. Laptop Windows checks and automatic loading apply only to the laptop profile. Concurrency applies to generation. Retrieval uses one encoder process. This research profile has only offline coverage.

### Interpreting results

Each invocation writes results/<run-id>/report.json. The parent and retrieval process have separate peak RSS measurements in KiB. Windows memory is sampled across the run. Generation-memory waiting duration, check count, minimum/maximum/final available RAM, consecutive safe samples, timeout, eligibility, and retrieval_repeated are reported without client content. Build, search, generation stage, completion and aggregation timings use seconds. Query and response bytes measure simulated JSON payloads, excluding HTTP overhead and local inference traffic. Completion attempts count dispatched POST attempts and completion responses count returned JSON responses. Missing usage yields null token totals. Local abstentions use valid packets as denominator, failures use processed client queries, and global abstentions use complete queries. A failed client makes global abstention unknown for that query. A passed status records successful pipeline checks even if clients legitimately abstain. Preflight-only, interrupted, blocked and failed runs are separate outcomes.

Restart an interrupted run with the same command. A fresh run builds fresh indexes. Run-local state is removed on normal exit, handled interruption or failure. An abrupt process or machine loss may leave a private /tmp/fedrag-* directory. Subsequent runs never reopen it.
