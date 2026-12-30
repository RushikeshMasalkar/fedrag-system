# Track A · final engineering handoff

**30 December 2026 · Implementation complete. Architecture optimization
permanently closed for this cycle.** [Final baseline](FEDRAG_BASELINE_FINAL.md) ·
[Paired closeout](TRACK_A_V5_CLOSEOUT.md) · [Consumed authorization](TRACK_A_V5_AUTHORIZATION.md)

V5 finished with `DEVELOPMENT_FAIL` at 3/20 strict A2 EM and 13/20
complete. V4 remains the strongest historical experimental comparator
at 8/20 and 16/20. Both fell below 9/20 and 19/20. No scientific freeze
was approved. Formal evaluation remains outstanding and unauthorized.

All eight Architecture B authorizations are consumed. Keep the receipts
private and historical defaults disabled. No live action, retry, resume,
further architecture optimization or Track B work is authorized. The
handoffs and commands below are historical records only.

## Historical decisions

**28 December 2026 · Stop after the [verified v4 P2 failure](TRACK_A_RESULTS.md#v4-p2-pilot-closeout).**
All seven pre-V5 Architecture B authorizations are consumed. Keep the four
measured receipts and earlier interrupted attempts private and separate.
The [historical execution instructions](https://github.com/RushikeshMasalkar/fedrag-system/blob/72075a29951dd99555fbf4e9b4c04074f8be6f49/docs/research/NEXT_SESSION.md#authorized-notebook-and-order)
are closed. Leave historical notebooks and repository switches off.

**29 December 2026 · V3 complete and consumed.**
The [synthetic closeout](TRACK_A_CITATION_CLOSEOUT.md) is inconclusive.
All 88 calls were checked. H4 rejected every annotated paraphrase in
offline probes while admitting wrong relations. Keep the historical
decision and verifier unchanged. That scope permits no retry, new allocation or V5 run.

**Hold the [test-only prototype](TRACK_A_VERIFIER_RESULTS.md).** It
blocked the tested negatives but rejected 37.5% of positives in panel B
against a 20% ceiling.

**Hold the [clause-level candidate](TRACK_A_CLAUSE_RESULTS.md).**
Both external panels failed. Of 40 valid proposals per panel, 12 were
missed on C and 17 on D. Five conflicting attributions passed on D.
Treat A–D as development evidence only. Keep production H4 and the
earlier relation prototype unchanged. No allocation or deployment is authorized.

The [V2 setup stop](TRACK_A_RESULTS.md#citation-first-v2-gpu-discovery)
consumed its allocation in cell 4. All 88 slots expired.

The [V1 setup stop](TRACK_A_RESULTS.md#citation-first-setup-stop) consumed
its separate authorization. Keep that partial receipt private. No calls
carry forward. Neither setup stop measured behavior.

The [privacy and feasibility review](TRACK_A_DIAGNOSTIC_REVIEW.md)
found a safe place to test the logic on invented inputs after voting
and before scoring. V4 lacks an enforced boundary between client memory
and the trusted scorer. Do not collect or export new diagnostic fields.
The review recommends against another 200-call diagnostic replication.

**Close Option B and retain v4.** The [synthetic comparison](TRACK_A_EVIDENCE_SELECTION.md)
found systematic displacement across all seeds in five families. Both
owners had eligible, sufficient fitted evidence in 49 control and 162
reordered cases out of 300. Yet 54 pairs lost semantic support, including
45 that gained lexical coverage. Do not advance this ordering to a pilot.
The `OPTION_B_REJECTED` decision stands. The citation-first authorization
does not reopen Option B or the failed v4 development pilot.

### Historical closeout

**27 December 2026 · V3 P0 closed.** The authorization at `83c5056`
is spent. The [v3 notebook](../../notebooks/FedRAG_Track_A_Arch_B_v3_Kaggle.ipynb)
remains pinned to runtime `986fec5`. Q11 alone cannot clear either
screen. Its historical citation choices remain unexplained.

**26 December 2026 · Architectures A and B closed.** The verified
[fourth attempt](TRACK_A_RESULTS.md#final-architecture-b-closeout) returned
`DEVELOPMENT_FAIL`. A2 strict reached 7/20 EM and 14/20 technical completion
against minima of 9/20 and 19/20. The Track A baseline remains unfrozen.
All four authorizations are consumed. No retry, tuning, Architecture C,
lock, held-out evaluation or further experiment is authorized.

### Fourth attempt · Repaired runtime

The [fresh pilot](TRACK_A_PREREGISTRATION.md#fresh-repaired-architecture-b-pilot)
used commit `bd149bf2b402b2a31bf6a35cf45929a78956302c`
and specification `c010e6d173197552f1f69a02fb3ceb7a2a9229fac8f743cb7cbb674bcb2ca337`.
Both layouts finished at seed 42 with 200 study calls, 6 preflight checks,
zero uncertain calls and no reported violations or leaks. Preserve the
private final receipt separately from all prior attempts. Never resume a
prior checkpoint or carry over unused calls.

The repaired v1 notebook at `bd149bf`
preserves guard diagnostics and validates stored support flags after JSON
key sorting. The [runtime pins and reconstruction record](RESEARCH_LOG.md#architecture-b-cell-7-interruption)
identify the repaired source, specification and embedded patch. All six
approval flags default to `False`.

The full offline suite passed 513 tests with three dependency warnings.
The mocked 200-call paired pilot verified both layouts and the final ZIP.
These checks provide no live performance result.

### Third attempt · Live interruption

Cells 2–6 succeeded after fix `839131f`. Cell 7 reported `run blocked: KeyError`
and automatic verification reported `verify blocked: ValueError`. Preserve
the original private ZIP and its external digest. The [reported accounting](TRACK_A_RESULTS.md#interrupted-architecture-b-pilot)
shows 6 checks, 10 recorded study calls, up to 5 uncertain and 185 unused.
Do not spend the unused balance or retry uncertain calls. There is no paired
development decision.

The [offline repair](RESEARCH_LOG.md#architecture-b-cell-7-interruption)
changes the runtime identity. Keep the live receipt associated with its
original specification. Never relabel it or resume it under the new pins.

### First attempt · 25 December 2026

The first authorized attempt completed Cell 4 and stopped in Cell 5
during the acquisition step. About 19.5 GiB disk space and 2,985 seconds
remained at diagnostic time; the output directory was empty. The main
experiment did not run, and no development measurements or receipt exist.
Keep this infrastructure block separate from Candidate B's measured
`DEVELOPMENT_FAIL` (A2 strict 2/20 correct, 4/20 complete).
Original and corrected receipts remain `PENDING`.

The first failure remains unresolved because the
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

### Second attempt · Closed 26 December 2026

Cell 4 verified the pinned plan. Both download approvals passed in Cell 5.
The child returned `acquire blocked: execution not approved` before
acquisition, preflight or study.
The notebook left `development_ok` false until Cell 7, but the child
requires it for acquisition and backend preparation too. The
[offline diagnosis](RESEARCH_LOG.md#2026-12-26--architecture-b-retry-blocked-before-acquisition)
reproduced the rejection with mocked acquisition.

The [25 December amendment](TRACK_A_PREREGISTRATION.md) is consumed.
The fix added `APPROVE_DEVELOPMENT` in Cell 5 and retained the separate
`RUN_DEVELOPMENT` confirmation in Cell 7.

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
