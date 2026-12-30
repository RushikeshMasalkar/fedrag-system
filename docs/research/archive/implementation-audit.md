# Implementation audit · 2026-12-19

Baseline inspection at a23c370. Paths below are relative to src/fedrag
unless marked otherwise. Evidence distinguishes executable tests from
measurements. P0 blocks interpretation or safety, P1 blocks benchmark
claims, P2 blocks scale or deployment.

| Component and status | Implementation and entry | Tests and observed evidence | Limitation | Correction and completion criterion | Priority |
|---|---|---|---|---|---|
| Generic ingestion · offline tested | data.prepare → retrieval.Store.ingest | test_data, test_system fixtures | Separate DB per client, streamed writes but in-memory QA map, silent title replacement, word chunks | Bind revisions and sentence spans, test split collisions and measure corpus RSS | P1 |
| Retrieval · real-model validated on small synthetic data | retrieval.Encoder, Store.build/search, generation.reranker | test_bge_small, 3I archived hybrid | Local FAISS and BM25, full row cache. experiment.worker reloads per query. Reranker unmeasured | Cache per version, measure cold/warm costs and candidate depth on same split | P1 |
| Generic runtime · partially implemented | experiment.execute, api.local/ask/query, generation.Silo.ask | test_system, test_boundaries | Trusted scorer holds stores and labels. Value errors can become abstentions. TLS client exists, no deployment evidence | Pass Query only, separate technical failures, verify real mTLS and timeout behavior | P0 |
| Staged generation · real-model validated on synthetic data | staged, evaluation_runner, generation.Silo.answer, grounding.fit/verified | test_staged, test_phase3i, full development ZIP | Shared trusted service sees passages. H4 lexical support can miss S15. Direct answer only | Keep historical route fixed, separately evaluate intermediate claims | P0 |
| Disclosure · offline tested | privacy.EgressGuard, Store.resolve, api.check_reference | test_system, test_boundaries, 11 development original failures | Local handles and overlap screening, no proof of semantic privacy. Whole titles may block legitimate answers | Retain rejections, test serialized allowlist and provenance | P0 |
| Decisions · partially implemented | aggregation.aggregate, study replay | test_phase3j mocked workload | Generic synthesis can introduce a new value. Fixed five-client replay | Restrict synthesis to approved values, test missing voters and larger denominators | P0 |
| Training · offline tested | training.examples/fit, flower.handle/rounds | test_system tiny updates, scripts/test_transformer.py separate smoke | Real gradients, direct ClientApp invocation by default. Grid branch exists. Gold-document chunks overlabel positives | Exact annotated positives, masked negatives, validate weights and real Grid execution | P0 |
| Refresh · partially implemented | flower.save/load, Store.load/search | test_system mismatched weights and stale parameters | In-place DB, checkpoint and FAISS writes can diverge | Stage and verify versions, interrupt and recover between rounds | P0 |
| Evaluation · partially implemented | evaluation.qa, comparison, data.hotpot/nq/feb | test_data, test_system fixtures | Global gold can penalize local recall. Page-level NQ subset, FeB resource ranking separate. No live benchmark | Check against official scorers, isolate labels and report unavailable support metrics | P1 |
| Synthetic registry · mock validated for 3J | heldout, study, reporting, scripts/register_experiment.py | test_phase3j, test_research_registry, five historic archive dry runs | Template dependence and checkpoint loss between snapshots | Run pinned manual J notebook, verify one archive before making claims | P1 |
| Deployment · planned validation | api.coordinator and Flower ServerApp | Local tests only | No evidence of physical isolation, private gradients or production availability | Independent hosts, traffic, authentication and failure tests | P2 |

The three routes share Store, Encoder and much of the packet implementation.
The staged runner owns process scheduling and uses fixture-specific routing,
prompt budgeting and reporting. The frozen J plan additionally binds code,
fixture fingerprints and paired reuse. Generic training never delivers a
trained model to that pinned job. Its stores are accessible to trusted
scoring code even though the voting function receives packets only.
A shared interpreter, filesystem and generation service remain trusted.
Model updates are plain and may leak information. There is no differential
privacy, secure aggregation or confidentiality claim.

## Changes in clean-pilot.v1

All rows below refer to [test_clean_pilot.py](../../../tests/test_clean_pilot.py)
unless specified. [Execution protocol](../protocols/clean-pilot-protocol.md) lists the remaining gates.

| Component and status | Entry point | Evidence | Limit | Acceptance test still required | Priority |
|---|---|---|---|---|---|
| Model adapter · offline tested | pilot.CheckedEncoder | miniature CLS BERT updates and overlength rejection | bypassed weight download check in that fixture | run pinned BGE on dedicated hardware | P0 |
| QA stores · offline tested | data.prepare, partitioning.stream_wiki | restricted two-sentence fixture, duplicate and missing evidence | per-site retrieval still materializes index and rows | measure public shard throughput and official title alignment | P1 |
| Inference · mock validated | local.Service.respond, coordination.decide | mock HTTP template, budget, failure, wire, quorum and provenance tests | lexical screens and exact bridge joins, no general semantic verification | compare direct and composed QA on matched cases | P1 |
| Training · offline tested | optimization.train, flower.rounds | partial FedProx and FedAvg, mock Grid, numerical penalty and 1:3 averaging | sequential simulation or unmeasured Grid | run authenticated Flower federation and compare weights | P1 |
| Publication · offline tested | snapshots.refresh/opened | interrupted build, corruption and stale generation tests | single-writer per client, no cross-host transaction | test crashes across independent hosts | P1 |
| Reporting · offline tested | benchmark.evaluate, pilot_report.run | verified ZIP, matched scoring and missing client fixture | local round resume, evaluation restarts, no automated publication | validate real pilot archive and official scoring parity | P1 |
| Research boundary · pending research specification | research.sensitivity.measure | tests/research/test_sensitivity.py, fixed synthetic restoration | no experimental objective | approved scope and mathematical design | P2 |

## Phase 3L update · 21 December 2026

| Component | Evidence | Outstanding limit |
|---|---|---|
| Phase 3K frozen and trained retrieval | [Live archive](../results/phase-3k-results.md) and route recount | Original tensors absent, no QA evaluation |
| Stage and model identity | [Staging](../../../src/fedrag/phase3l_stage.py), private signed-off plan, hash-bound site handoff | GPU restoration of an original private checkpoint remains untested |
| Local generation and replay | [Worker](../../../src/fedrag/phase3l.py), real request construction with mocked HTTP responses | No live 3L Qwen results |
| Packet-only reduction | Reused decide and chain.v1, policies tested offline | Logical isolation, shared service, lexical checks |
| Reporting and resume | [Report code](../../../src/fedrag/phase3l_report.py), [offline tests](../../../tests/test_phase3l.py) | In-flight calls may be unknown, recovery requires the private workspace |

The dedicated [Kaggle launcher](../PHASE3L_KAGGLE.md) uses the existing
locked GPU, models and evaluation extras. No historical freeze changes.
