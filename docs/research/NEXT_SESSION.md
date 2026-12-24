# Track A · Architecture B pre-experiment handoff

**24 December 2026 · one pilot explicitly authorized.** The Architecture
B prototype is distinct from measured Candidate B. Its pinned source and
specification match the notebook; 504 offline tests passed, and targeted
tests, Ruff and mypy passed. Candidate B remains `DEVELOPMENT_FAIL`
(A2 strict 2/20 correct, 4/20 complete); original and corrected
receipts remain `PENDING`.

The user authorized exactly one Architecture B development pilot: the
existing 20-question cohort, A1/A2, seed 42, at most 200 study calls, six
preflight checks and 3,600 seconds. This is the cohort's fourth exposure
after three earlier receipts, so treat results as feasibility evidence
only, not independent confirmation or generalization. No second run,
retry in a new session, evaluation, lock or subsequent experiment is
authorized. Preserve historical receipts and thresholds.

## Authorized Kaggle run

Use the private
[Architecture B notebook](../../notebooks/FedRAG_Track_A_Arch_B_Kaggle.ipynb)
in a private Kaggle Python session with one visible Tesla T4, GPU 0,
persistence off, Internet for setup and pinned public assets, and no
secrets. Start the 3,600-second timer when allocating the GPU; setup and
all preflight work count against it. Keep repository defaults false;
change these gates only in the private notebook session:

1. Cell 2: set `APPROVE_ADDITIONAL_BUDGET = True`; keep
   `MODE="development"`, `DISTRIBUTION="both"`, `SEEDS=[42]`,
   `MAX_CALLS=200`, `PREFLIGHT_CAP=6`, `LIMIT=3600` and
   `INPUT_CACHE=""`. Set `ALLOCATION_SECONDS_BEFORE_CELL_2` to the actual
   elapsed allocation time.
2. Run cell 3 diagnostics. In cell 4 set `ALLOW_SETUP = True`; verify the
   pinned parent, embedded patch, source and fingerprint without edits.
3. In cell 5 set `APPROVE_PUBLIC_DATA = True` and
   `APPROVE_PINNED_MODELS = True`. Run cell 6 to verify the T4 backend.
4. In cell 7 set `RUN_DEVELOPMENT = True` and execute once. Preserve
   progress checkpoints. Cell 8 verifies
   `FedRAG_Track_A_Arch_B_results.zip` and its SHA-256; retain both
   privately and record a manual disposition.

Stop on any integrity, privacy, accounting, preflight or time failure.
After interruption, use cell 8 first and resume only in the same intact
session within the original timer; do not restart in a new session. A
passing result permits manual review only. Do not automatically register
the receipt, lock, evaluate or run a follow-on experiment.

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
