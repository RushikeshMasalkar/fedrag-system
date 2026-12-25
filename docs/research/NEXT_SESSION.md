# Track A · Architecture B attempt disposition

**25 December 2026 · infrastructure-blocked.** The single previously
authorized Arch B notebook attempt completed cell 4 and stopped in cell 5
during asset acquisition. About 19.5 GiB disk space and 2,985 seconds
remained at diagnostic time; the output directory was empty. The main
experiment did not run, and no development measurements or receipt exist.
This is not a measured development failure and must remain separate from
Candidate B's `DEVELOPMENT_FAIL` (A2 strict 2/20 correct, 4/20 complete).
Original and corrected receipts remain `PENDING`.

The one-time authorization recorded on 24 December is closed and the failed
attempt remains a separate historical record. A distinct, exactly-one
Architecture B retry was explicitly authorized on 25 December; it is
recorded below and in the preregistration. Do not restart the prior attempt
or perform any further retry, evaluation, lock or follow-on.

Offline inspection could not determine the specific failure because the
old notebook wrapper discarded the CLI's sanitized `blocked` category and
no diagnostic category or receipt was preserved. The notebook now surfaces only
allowlisted categories and still suppresses stderr and raw child output.
The locked source/fingerprint and asset pins, false approval defaults,
historical receipts, models, datasets, privacy gates and thresholds are
unchanged. No held-out data was accessed.

### Metadata-only NQ follow-up · 25 December 2026

The Hugging Face API confirms repository
`google-research-datasets/natural_questions`, revision
`e8103d566bef4154c2c12b17c6095ec5275840cc`, is public, ungated and enabled.
Its `default/train-00000-of-00287.parquet` entry has the size and LFS SHA-256
from `configs/track_a.json`. The prior 401 came from a diagnostic URL
missing the `/datasets/` path segment. The corrected pinned dataset URL
returns HTTP 200 after one redirect and advertises the expected
`Content-Length: 192114191` on HEAD. The HEAD transferred no body.
`track_a.py` explicitly supplies `repo_type="dataset"` to
`hf_hub_download`, so its URL construction is correct. This fixes the
diagnostic conclusion, not the original cell-5 failure, whose cause remains
unknown. BGE/Qwen endpoints passed Kaggle HEAD checks.

No read token is indicated for the corrected public endpoint. If a future,
separately authorized acquisition still needs a local fallback, place only
the pinned shard directly at the root of a private Kaggle input dataset as
`train-00000-of-00287.parquet`, verify its 192,114,191-byte size and SHA-256
`54d085c361f96b3f0cf13f1192d99bb332942e747ccc629bf96240a10e4fee76`, then
set cell 2's `INPUT_CACHE` to that mounted directory. The runner rechecks
both before use; this preserves dataset identity.

Keep approval and run defaults false. The URL correction itself authorized
no acquisition or retry; the separate one-time authorization is recorded
below.

### Architecture B retry amendment · Authorized once · 25 December 2026

**STATUS: AUTHORIZED FOR EXACTLY ONE NEW ATTEMPT — NOT YET EXECUTED.**
The prior infrastructure-blocked attempt remains closed. The explicit
human authorization is recorded in
[TRACK_A_PREREGISTRATION.md](TRACK_A_PREREGISTRATION.md). This retry does
not reopen the prior attempt and permits no second try if it fails.

The proposed attempt is limited to the existing 20 development questions
and 200-page corpus, five clients, A1 and A2, seed 42, at most 200 study
calls and six preflight calls, and 3,600 seconds total from GPU allocation
(including setup, acquisition, preflight and study; account for time spent
before cell 2). The five clients, pinned dataset/model/source identities,
architecture, evaluation thresholds and privacy gates remain unchanged.
No held-out data, evaluation, locking, tuning or follow-on work is included.

Retain the existing Architecture B development screen: complete accounting
for both layouts, verified integrity, at least 19/20 complete and at least
9/20 correct on A2 strict, with zero confirmed privacy violations or
leakage. Also report the unchanged diagnostic target of at most 6/60
non-owner nonempty proposals on A2; this does not relax or replace the
primary screen. Passing permits manual review only. Preserve all existing
ownership, redaction, disclosure, H4, output-sanitization and evidence
controls. Stop immediately on acquisition, integrity, privacy or accounting
failure; also stop at any call or time cap. Preserve any verified
checkpoint; do not retry uncertain calls or restart the attempt.

**Kaggle steps for the authorized attempt:** use the existing private
Architecture B notebook with Internet and one Tesla T4, without changing
its pinned source, protocol or fingerprint.
Before starting, set `APPROVE_ADDITIONAL_BUDGET=True` in cell 2 and enter
any elapsed allocation seconds. Run cells 2–4 in order, setting
`ALLOW_SETUP=True` in cell 4 only after the budget approval. At cell 5,
review the frozen assets, then set `APPROVE_PUBLIC_DATA=True` and
`APPROVE_PINNED_MODELS=True` and execute acquisition once. Run cell 6
once; only after successful backend checks set `RUN_DEVELOPMENT=True` in
cell 7 and execute the paired run once. Run cell 8 to verify and preserve
the result/checkpoint. Stop on any failure; do not rerun. This authorization
does not execute the attempt. The repository's approval and run defaults
remain false.

Kaggle's default Python 3.13 is only the bootstrap interpreter. `uv sync
--locked --python 3.11` provisions `runtime/venv` with the locked GPU,
models and evaluation extras (including `datasets`/`pyarrow`), then runs
`pip check`; the child CLI uses that isolated interpreter. No changes to
source fingerprints, pins or dependency lock are indicated. These
instructions do not execute the authorized attempt.

## Separate Clean Final workflow

The [Clean Final handoff](CLEAN_FINAL.md) is a separate study. Its
approvals and stopping rules do not apply to or expand this Track A
authorization.

## Archived handoffs

## Archived handoff

# Phase 3P next session

Follow the [private pilot instructions](PHASE3P_PROTOCOL.md). Return the verified ZIP and printed SHA-256. Compare shared failures with the [historical diagnosis](PHASE3O_RESULTS.md) descriptively. Do not pool the runs.

## Archived handoff

# Phase 3O next session

Review [four separate receipts](PHASE3N_RESULTS.md). Follow the [private runbook](PHASE3O_KAGGLE.md). Check failure attribution, paired denominators and wrong accepted paths before drawing conclusions. No baseline freeze.

## Archived handoff

# Phase 3N next session

[Phase 3M](PHASE3M_RESULTS.md) is registered. Keep the partial 3L and
3M results separate. Run the [Phase 3N notebook](PHASE3N_KAGGLE.md) and return the
verified metrics ZIP with its SHA-256. Compare N1 against strict N0_H4
on common complete questions before considering any expansion.

## Previous Phase 3M handoff

Run the [bounded diagnostic](PHASE3M_PROTOCOL.md) using the [Kaggle runbook](PHASE3M_KAGGLE.md). Return
only the verified metrics ZIP and SHA-256. Review missing routes and
the all-valid and matched denominators before comparing arms.
[Phase 3L](PHASE3L_RESULTS.md) is registered. Keep its partial receipt
and the earlier zero-record attempt separate.

## Previous Phase 3L handoff

Use [the 3L runbook](PHASE3L_KAGGLE.md) for the ten-question baseline.
Retain the sanitized ZIP and external SHA-256. Keep closed attempts
separate. [3K](PHASE3K_RESULTS.md) is already registered.

## Previous Phase 3K handoff

Follow [the Kaggle handoff](PHASE3K_KAGGLE.md). Retain the verified
combined ZIP outside Git. Check its SHA-256 and both arm reports before
recording any [retrieval outcomes](PHASE3K_PROTOCOL.md). The historical
synthetic registrar does not accept this format. [3J](PHASE3J_RESULTS.md)
is already registered.

## Earlier clean-pilot.v1 handoff

Branch main. Implementation and notebook runtime
`eec19dc6d53e2cad34a2ed0b09f5946010f7d628`. Parent a23c370.
Use git rev-parse HEAD for the documentation and launcher revision.
The [audit](IMPLEMENTATION_AUDIT.md), [protocol](CLEAN_PILOT.md),
[resource limits](../../PROJECT_STATUS.md) and [P01](FINDINGS.md)
distinguish engineering checks from research results.

## Next commands

```bash
git status --short --branch
git rev-parse HEAD
git diff --name-status a23c370 HEAD
export UV_OFFLINE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
bash run lock --check
bash run run --no-sync python scripts/clean_pilot.py plan
bash run run --no-sync python scripts/clean_pilot.py run
bash run run --no-sync python scripts/clean_pilot.py plan -c configs/pilot/small.yaml
bash run run --no-sync python scripts/run_scenario_evaluation.py plan --profile heldout --arms J0 J1 J2 J3 --replay
```

Existing smoke workspaces may reuse rounds. Use a fresh checkout for a
new training measurement. The archived engineering run is local only.
Verify it from the original workspace with

```bash
bash run run --no-sync python scripts/clean_pilot.py verify --archive results/pilot/b7b1db38a1ae40cc84e94034ed66a226.zip
```

## Kaggle CPU pilot

[Download launcher](https://raw.githubusercontent.com/RushikeshMasalkar/fedrag-system/main/notebooks/FedRAG_Clean_Pilot_v1_Kaggle.ipynb).
Use CPU with Internet for setup, at least 10 GiB free, 4–8 GiB RAM.
Read cell 1. In cell 2 keep PROFILE = "smoke" and enable ALLOW_SETUP.
Run cells 2–4. After reviewing the plan enable ALLOW_RUN in cell 2 and
rerun cells 2–5. Cell 5 immediately verifies and exposes
/kaggle/working/clean-pilot/RUN_ID.zip. The file is updated after training
and each site. Save it before cleanup in cell 6. Estimate 5–20 minutes
for dependency installation and under two minutes for the run, zero
model downloads or LLM calls. Rerun against the same temporary root for
round recovery. A new runtime starts fresh. Keep partial evidence separate.

Optional PROFILE = "wiki" uses a reviewed mount, expected WIKI_PARTITION
from the preparation CLI, and a preloaded BGE-small Hub cache. It is
retrieval-only over a 1,000-article prefix, ten development questions and
five clients. Budget 5–60 minutes excluding provisioning. This profile
has been planned, with fixture-level integration checks only.

## Outstanding gates in priority order

1. On approved development data, validate real BGE-small tokenization,
   CLS, sentence alignment, local support and guard rejections before
   the base model. Review memory and storage first. No raw dataset was
   downloaded. WSL lacks headroom. Keep J separate and manual.
2. Verify a live single-GPU fit, receipt validation over actual Flower Grid,
   authenticated site identities and cross-host recovery. Benchmark frozen
   versus warm cache time, embedding-only cost and memory. Test the pinned
   4B, embedding and reranking candidates and live template compatibility.
3. Validate title collisions, full-corpus indexing, FeB4RAG joins and
   independent reference scorers. NQ is an answerable page subset.
   Retain null support prediction and joint scores until provenanced sentence
   predictions exist. Evaluate controlled placement independently of IID.
4. Compare matched seeds, fairness, local and global baselines, heterogeneous
   resources, privacy-safe policy replay, benchmark registration, figures,
   resumable evaluation and GPU notebook workflows. The pilot has no
   distributed transaction or portable inference resume. No performance
   comparison has been measured.
5. Await an explicitly approved research formulation. Run only the isolated
   synthetic restoration check. Copilot can assist separately with narrow
   formatting or independent regression cases after this checkpoint.

## Files in this checkpoint

- `PROJECT_STATUS.md`
- `configs/pilot/frozen.yaml`
- `configs/pilot/hotpot.yaml`
- `configs/pilot/nq.yaml`
- `configs/pilot/small.yaml`
- `configs/pilot/smoke.yaml`
- `configs/pilot/wiki.yaml`
- `docs/research/ARCHITECTURE.md`
- `docs/research/CLEAN_PILOT.md`
- `docs/research/DECISION_LOG.md`
- `docs/research/EXPERIMENT_REGISTRY.md`
- `docs/research/FINDINGS.md`
- `docs/research/IMPLEMENTATION_AUDIT.md`
- `docs/research/LIMITATIONS.md`
- `docs/research/METRIC_DEFINITIONS.md`
- `docs/research/NEXT_SESSION.md`
- `docs/research/README.md`
- `docs/research/RESEARCH_LOG.md`
- `docs/research/RESEARCH_PROGRESS.md`
- `docs/research/extensions/SYNTHETIC_RESTORE.md`
- `notebooks/FedRAG_Clean_Pilot_v1_Kaggle.ipynb`
- `notebooks/FedRAG_Phase3H_Kaggle.ipynb`
- `notebooks/FedRAG_Phase3I_Kaggle.ipynb`
- `notebooks/FedRAG_Phase3J_Heldout_Kaggle.ipynb`
- `scripts/clean_pilot.py`
- `src/fedrag/benchmark.py`
- `src/fedrag/coordination.py`
- `src/fedrag/data.py`
- `src/fedrag/flower.py`
- `src/fedrag/local.py`
- `src/fedrag/optimization.py`
- `src/fedrag/partitioning.py`
- `src/fedrag/pilot.py`
- `src/fedrag/pilot_report.py`
- `src/fedrag/research/__init__.py`
- `src/fedrag/research/sensitivity.py`
- `src/fedrag/snapshots.py`
- `tests/research/test_sensitivity.py`
- `tests/test_clean_pilot.py`
- `tests/test_pilot_notebook.py`

## Validation

The initial 193 tests and all 46 additions passed locally, 239 total
with no failures or skips. Three dependency deprecations remain.
Whole-tree Ruff and the lock check passed. The initial remote clone
passed 237 tests before the two launcher contract cases were added.
The notebook command test used local Python and a stub for FileLink.
No Kaggle setup or live benchmark ran.

```bash
bash run run --no-sync pytest -q
bash run run --no-sync ruff check .
bash run run --no-sync mypy src scripts tests
```
