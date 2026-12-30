# FedRAG implementation status

## Track A · 30 December 2026

**V5 authorized · unused.** The [single-use authorization](docs/research/TRACK_A_V5_AUTHORIZATION.md)
covers one private development pilot. Follow the [manual steps](docs/research/FEDRAG_BASELINE_FINAL.md#conditional-notebook-instructions)
in a private copy. V4 remains the fixed comparator. Close architecture
optimization after the measured outcome.

Five logical clients use frozen BGE-small with FAISS and BM25 hybrid
retrieval and share a local Qwen3-8B generator for single-hop Natural Questions.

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
The [test-only generation contract](docs/research/TRACK_A_GENERATION_GROUNDING.md)
verified source binding and interruption accounting. It still admits
wrong relations and can reject repeated correct names.
The [baseline](docs/research/TRACK_A_FREEZE.md)
remains unfrozen and formal evaluation is blocked.

## Historical implementation audit

Audit base on main `a23c370ec71e14d5533290577f3648a321d84148`. The clean
system is **partially implemented**. [Capability audit](docs/research/IMPLEMENTATION_AUDIT.md)
and [historical evidence](docs/research/EXPERIMENT_REGISTRY.md) have different scopes.

## Frozen synthetic I6 track

I6 remains frozen. The [development study](docs/research/FULL_DEVELOPMENT_RESULTS.md)
finished 119/128 observations with 234 calls. I6 completed 16/16, scored
10/15 factual EM and let one unsupported S15 answer through. These synthetic
results say nothing about benchmark accuracy. All five prior ZIPs from
3F through full development returned Already registered on dry run.

[Held-out Phase 3J](docs/research/PHASE3J_RESULTS.md) was partial at
318/320. Frozen I6 (J2) completed 80/80 with 80/80 strict compliance,
50/75 factual EM and 50/80 coverage. Five unsupported S15 local votes
survived. None reached quorum. The original protocol and pins remain frozen.

## Host snapshot · 2026-12-19 UTC

Windows 11 Home, Ultra 5 125H and integrated Arc. Mirrored WSL2 Ubuntu
26.04.1, affinity 0–17, wrapper uses one OpenMP thread, Python 3.11.18
under ~/.venvs/fedrag311 via .venv, uv 0.13.9 lock check passed.
Torch 2.15.0+cu132 reports CUDA unavailable. WSL available 7.1 GiB,
12 GiB swap unused, E drive 171 GiB free. Windows available **1.27 GiB**
of 15.61 GiB. Sampled Windows paging and WSL swap rates zero. Shared GPU
memory adds no headroom. Below both 4 GiB retrieval and 8.5 GiB generation
floors. Optional Chrome and Brave windows accounted for about 1.5 GiB
working set in the largest processes. Budget zero guaranteed recovery,
save work before manually closing unused windows and remeasure.

LM Studio 0.4.31+1 installed, configured alias qwen3-8b, loopback
1234 /v1/models timed out, loaded identity unverified. Local 5,027,783,968
byte GGUF and cached BGE-small safetensors matched both SHA-256 values in
[the freeze](configs/baselines/i6_clean_v1.yaml). No benchmark raw directory.

[Clean Final](docs/research/CLEAN_FINAL.md) · [Private notebook](notebooks/FedRAG_Clean_Final_Kaggle.ipynb). The [investigator reported](docs/research/TRACK_A_RESULTS.md#why-restrict-the-task-to-short-factual-answers) a failed development gate. Receipt verification is pending.

[Phase 3P results](docs/research/PHASE3P_RESULTS.md) include one correct annotated cross-client comparison and nine incomplete decisions.

## Phase 3O · Local evidence verification

[Matched development protocol](docs/research/PHASE3O_PROTOCOL.md) and [private runbook](docs/research/PHASE3O_KAGGLE.md). [Partial 3O receipt](docs/research/PHASE3O_RESULTS.md). No baseline freeze.

## Phase 3N · Composition candidate

[Protocol](docs/research/PHASE3N_PROTOCOL.md) for two complementary local facts
and a fresh strict H4 control. [Private Kaggle runbook](docs/research/PHASE3N_KAGGLE.md). [Development receipts](docs/research/PHASE3N_RESULTS.md) show 3/10 passed necessary literal conditions.

## Phase 3M · Public comparison

[Prospective protocol](docs/research/PHASE3M_PROTOCOL.md) for a fresh
five-site diagnostic and independent public reference. The [private
notebook](docs/research/PHASE3M_KAGGLE.md) pins the tested runtime. [Verified partial 3M results](docs/research/PHASE3M_RESULTS.md) show 0/6 strict EM in both five-site conditions.

## Phase 3L · End-to-end pilot

[Notebook and recovery](docs/research/PHASE3L_KAGGLE.md) and
[protocol](docs/research/PHASE3L_PROTOCOL.md) prepared for a private T4.
Default L0, L1 and L2 permit 106 Qwen calls including checks. L3 and
L4 were omitted. [Verified partial results](docs/research/PHASE3L_RESULTS.md)
show 6/10 scorable per arm and strict EM 0/6 throughout.

## Phase 3K · 2026-12-21

[Private Kaggle instructions](docs/research/PHASE3K_KAGGLE.md) and
[registered protocol](docs/research/PHASE3K_PROTOCOL.md) cover matched
frozen and FedProx retrieval. [Verified results](docs/research/PHASE3K_RESULTS.md) show 100/100 successful routes and identical per-question retrieval metrics after 24 optimizer steps.

## Earlier checkpoint · clean-pilot.v1

[Protocol, commands, resource estimates and limitations](docs/research/CLEAN_PILOT.md).
Offline tested for a bounded clean pilot. New local support, training,
publication, benchmark and privacy checks are separate from J. LM Studio
preferences show numeric loopback, CORS off, sensitive/token logging off
and file logging off. Live listener ownership remains unverified.

The earlier CPU smoke remains available. The new comparison uses
BGE-small on a dedicated Kaggle session. Distributed transport, empirical
memory, multiple seeds and official scoring remain open.
Keep [synthetic sensitivity](docs/research/extensions/SYNTHETIC_RESTORE.md)
disabled outside its test.

## Reproducibility record

Implementation eec19dc6d53e2cad34a2ed0b09f5946010f7d628 was pushed
and verified from a fresh remote checkout. [P01](docs/research/FINDINGS.md)
completed two in-process FedProx rounds, 16 optimizer steps and ten site
refreshes. The single mock QA case completed with an abstention. The
[notebook](notebooks/FedRAG_Clean_Pilot_v1_Kaggle.ipynb) pins this runtime.
See [handoff and remaining gates](docs/research/NEXT_SESSION.md).

The earlier CPU launcher checkpoint passed 239 tests including 46 new
cases, zero failed, zero skipped and three dependency warnings (two
Typer/Click, one Starlette/AnyIO). Whole-tree Ruff passed. No notebook
output, model, DB, private prompt or raw archive is tracked by this change.
Mypy reported no issues in 66 files under the repository defaults.
Untyped function bodies are outside the default check.
