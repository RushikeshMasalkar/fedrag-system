# Research log

This chronology preserves what was known at each checkpoint. Earlier proposals,
approval windows and next steps are historical. The [final decision](FEDRAG_BASELINE_FINAL.md)
closes this cycle. See the [study comparison](research-progress.md) for a shorter overview.

[Synthetic studies](#2026-12-18) · [Held-out registration](#2026-12-21--phase-3j-registration) · [Multi-hop studies](#2026-12-21--phase-3k-offline-validation) · [Clean Final](#23-december-2026--clean-final-workflow) · [V4 validation](#v4-citation-choice-validation) · [V5 closure](#2026-12-30--final-v5-result-and-optimization-closure)

## 2026-12-18

### Initial architecture and local constraints
- **Research question:** Can five independent synthetic retrieval silos answer controlled queries using a shared generator?
- **Motivation:** Establish a private, reproducible baseline before benchmark or security work.
- **Change:** Five local stores, frozen BGE-small retrieval, hybrid RRF, one shared Qwen endpoint, citation and egress checks.
- **Hypothesis:** Local evidence recovery plus cited generation will improve grounded answers.
- **Configuration:** CPU retrieval, synthetic fixtures, five clients.
- **Measured result:** Recorded Windows memory limits and successful Kaggle five-client smoke integration.
- **Interpretation:** Physical isolation and shared-infrastructure limitations remain.
- **Remaining limitations:** No held-out generalization and no formal privacy guarantee.
- **Next decision:** Use smaller synthetic diagnostics before larger pilots.

### Phase 3F and 3G
- **Research question:** How does grounding depth and aggregation affect synthetic factual accuracy and abstention?
- **Motivation:** Diagnose grounded-generation weaknesses observed in Phase 3G.
- **Change:** Added grounded contracts, hybrid k=1/3/5, strict/majority/supermajority replay and an existing E4 lexical verifier.
- **Hypothesis:** Increased evidence depth will improve paraphrase coverage; verifier comparisons will expose false abstentions.
- **Configuration:** 16 development instances, 15 scenarios, 5 clients.
- **Measured result:** See F01-F08 in [findings](results/findings.md).
- **Interpretation:** Prompt grounding and retrieval depth did not eliminate unsupported local claims.
- **Remaining limitations:** Pilot observations are not statistically generalizable.
- **Next decision:** Diagnose privacy rejection reasons and add an independently versioned evidence verifier.

### Phase 3H implementation
- **Research question:** Are EgressGuard failures implementation defects or legitimate policy rejections?
- **Motivation:** Historical archives exported only `egress_rejection`, preventing diagnosis.
- **Change:** Added typed, sanitized rejection reasons; preserved original causes internally. Added a deterministic improved evidence verification report and diagnostic pilot profile.
- **Hypothesis:** Separate policy categories and verifier reasons will increase reproducibility without weakening privacy.
- **Configuration:** Offline synthetic fixtures; no live Kaggle execution.
- **Measured result:** Pending live validation.
- **Interpretation:** Implementation success is not evidence of improved live accuracy.
- **Remaining limitations:** No live GPU experiment was run.
- **Next decision:** Run the smallest Kaggle diagnostic, then register its sanitized archive.

### Phase 3H corrective implementation
- **Research question:** Can the advertised diagnostic profile execute from the notebook through the existing study/export pipeline?
- **Motivation:** Independent audit reproduced a notebook profile guard failure and confirmed H0-H5 were constants only, not a runnable design.
- **Change:** Added a five-scenario diagnostic dataset profile, H0-H5 study plans, verifier-derived H2/H4/H5 outputs from three base generations, CLI parser support, compatible checkpoint recovery and exportable typed egress reasons.
- **Hypothesis:** Reusing in-memory outputs will keep the study maximum at 75 generation calls while retaining all three aggregation replays without extra calls.
- **Configuration:** Offline mocked model endpoint and retrieval execution; real Study orchestration, client routing, verifiers, aggregation, reporting and ZIP export.
- **Measured result:** Mocked execution completed 75 generation attempts across three generation configurations; verifier and aggregation replay added zero attempts. A synthetic copied-source response exported as `complete_source_overlap`. Checkpoint recovery restored 30 arm-query records without repeat generation; the exhausted 75-call budget blocked further attempts.
- **Interpretation:** The runtime integration is executable under offline mocks; no claim is made about live Qwen behavior or answer quality.
- **Remaining limitations:** Failed diagnostic runs that consume the call cap require review and a new explicitly authorized run; automatic retries cannot exceed the 75-call identity budget. Synthetic fixture scope, heuristic verification, shared generator and no live Kaggle validation remain.
- **Next decision:** Run a confirmed Kaggle diagnostic only after reviewing the verified plan and environment preflight.

## 2026-12-19

### Phase 3H archive verification

[Recomputed results](results/phase-3h-results.md) confirm 19/30 completed
observations and 75 requests. Typed rejection reasons isolated complete
normalized document disclosure. Controlled fixture replay ruled out title,
short chunk and key collisions in the affected cases. H5 failed to
preserve supported paraphrases. Keep the negative result and H4 comparator.
See F09–F14 for alternative explanations and uncertainty.

### Phase 3I implementation and offline validation

The [protocol](PHASE3I_PROTOCOL.md) separates the minimal generation
hypothesis from the relation verifier hypothesis. No guard exception was
introduced. The diagnostic CLI and notebook configuration ran offline
with synthetic encoder and HTTP boundaries. Real stores, indexes, fitting,
validation, local replay, scoring, recovery and archive registration were
exercised. The success mock completed 40/40 observations with 120 decisions.
One injected whole-source disclosure in I1 left 36/40 and 108 decisions.
Each study used 75 mocked completions. Both checkpoint reloads added zero.
These are software checks. No new live experiment has been registered.
Next, collect the first confirmed diagnostic and compare I2 with I6 before
deciding whether to authorize the full development pilot.

The reviewed execution commit is `bd38c3d550afa36a618a3cfae1a53ea34969eed3`. The subsequent notebook pin changes no runtime code. Offline validation passed 188 tests (156 existing and 32 new), Ruff and mypy.

## 2026-12-19 · Live Phase 3I checkpoint

An initial attempt reported 27/40 complete before storage loss. No archive
survives. The separately [registered rerun](EXPERIMENT_REGISTRY.md) was
partial at 32/40. [Recomputed results](results/phase-3i-results.md) support the
[provisional I6 decision](decision-log.md). The next pilot was planned only.

## 2026-12-19 · Development registration and Phase 3J preparation

The [full archive](results/full-development-results.md) verified against all 51
member hashes. Recomputed 119/128 observations and 234 calls. The
[metric audit](METRIC_DEFINITIONS.md) separates fixed and policy-specific
targets. Freeze I6 for the [planned study](PHASE3J_HELDOUT_PROTOCOL.md).
Only metadata and simulated endpoints were exercised for J arms.

### 2026-12-19 · Audit and bounded clean integration

Rechecked the pinned J workload and five historical registrations.
Implemented [clean-pilot.v1](protocols/clean-pilot-protocol.md). Local Windows memory was
below both planning floors. No live model or dataset evaluation occurred.
The pre-existing notebook Markdown metadata failed whole-tree Ruff.
Removed code-only fields on Markdown cells and scoped imports in J's
export cell without changing study settings or runtime pin.

### 2026-12-19 · Clean checkout verification

Verified remote eec19dc6d53e2cad34a2ed0b09f5946010f7d628 on main.
A fresh GitHub clone passed 237 tests with three dependency warnings,
Ruff, mypy on 65 files and the CLI held-out plan. The [pilot notebook](../../notebooks/FedRAG_Clean_Pilot_v1_Kaggle.ipynb)
ran its real smoke CLI preparation, evaluation, archive verification and
both profile planners against that checkout. Setup was gated off.
Local Python and a stub for the IPython display replaced Kaggle hosting.
[P01](results/findings.md) records the abstention and measurement limits.

### 2026-12-21 · Phase 3J registration

[Run 74ee8e9d0c0f41468cc01e9f976d003b](results/phase-3j-results.md) verified
against the supplied SHA-256, CRC and all 53 internal hashes. Recounted
planned, aggregation and generation CSVs for [F26–F27](results/findings.md).
One synthetic registry entry. No further tuning or inference on J.

### 2026-12-21 · Phase 3K offline validation

Runtime `06c2c5a22f094ce2895989950864044a8709fe74`.
[Protocol](protocols/phase-3k-protocol.md) and [launcher](PHASE3K_KAGGLE.md).
The CLI plan reproduced both original 3J fingerprints. The offline suite
passed 245 tests with three dependency deprecations. Synthetic prefixes
exercised exclusion, missing evidence, stale indexes, zero changes, a
route outage, two-round recovery and ZIP tamper detection. The launcher
test ran both CLI arms and paired export with a tiny CPU projection,
fixture sources and simulated setup, device, Git and display. Both
device plans matched their pins. No large download, real model inference,
real training or live Kaggle execution. Real retrieval outcomes pending.

### 2026-12-21 · Live 3K registration and Phase 3L preparation

Verified [3K](results/phase-3k-results.md) once against the supplied combined hash,
both nested ZIPs, source and plan fingerprints and recomputed route
totals. The primary metric was at ceiling. [F28–F29](results/findings.md)
motivate measuring actual evidence supply and quorum effects.

Registered [hotpot-e2e.v1](protocols/phase-3l-protocol.md) at runtime
`0223ca0914e22b6edd718fbbb7fb31d8a4c19bed`. The maintained launchers
disable optional Hub kernels before model imports. The full offline
suite passed 256 tests including the prior 245, with three dependency
deprecations. Ruff and lock checks passed. Default mypy passed on 75
files, excluding untyped bodies. The mocked notebook exercised all 11
cells and 106 simulated requests including checks. Recovery and corrupt
state rejection were tested separately. Source records, model responses,
GPU runtime and host setup were substituted with offline fixtures.
No live 3L measurements. Follow the [runbook](PHASE3L_KAGGLE.md).

### 2026-12-21 · Phase 3L receipt and repair

Verified ZIP integrity, plan, pin, partition, CSV recount and downloaded
patch equality. Recorded [F30–F32](results/findings.md) and [costs and exclusions](results/phase-3l-results.md).
Regression cases cover multiple shown distractors, later evidence, unknown
handles and another site's handles. Historical plans and launchers stay pinned.

### 2026-12-21 · Phase 3M runtime and launcher

Runtime `92f3beb195936b43264c4339365c417f3e24012b` passed 265 offline
tests with three dependency warnings. Verified the I6 fingerprint
and all 18 protected files. Ruff, lock and default mypy checks passed
after annotating the repaired citation map. The [launcher](archive/phase-3m-kaggle.md)
mock exercised the approval gates, public reconstruction, 66 requests,
zero-call replays and verified export. Separate tests simulated loss of
a public receipt, an interrupted question, and a blocked route. These
checks provide no live QA measurements. Await the verified Kaggle ZIP.

### 2026-12-22 · Phase 3M receipt

Verified CRC, member hashes, manifest and source attribution against
the pinned runtime. Reproduced the 16 paired results from archived
rows. Registered [3M](results/phase-3m-results.md) separately from 3L. No
external digest, raw responses or new model calls were involved.

### 2026-12-22 · Phase 3N implementation

Runtime `c7fa3e82f4397ec06f19ceed4093f216c7355c80` adds
[complementary-facts.v1](protocols/phase-3n-protocol.md). Validated 281 offline
tests, the I6 fingerprint and 18 protected files. Three existing dependency
deprecations remain. Ruff, lock and repository-default mypy passed after
adding an explicit type to the citation ownership map. Default mypy
does not inspect every untyped function body.

The [launcher](archive/phase-3n-kaggle.md) exercised all eight cells including
approval gates and both download steps using mocked resources and
responses. A full synthetic session used 116 requests. Separate tests
covered title rejection, unsupported and malformed plans, interrupted
recovery and correct and incorrect compositions. No Kaggle execution or
live QA measurement. Keep the candidate unfrozen.

Offline checks use `UV_OFFLINE=1`, `HF_HUB_OFFLINE=1` and
`TRANSFORMERS_OFFLINE=1`.

```bash
bash run lock --check
bash run run --no-sync pytest -q tests/test_phase3n.py tests/test_phase3m.py tests/test_phase3l.py tests/test_phase3j.py::test_freeze
bash run run --no-sync pytest -q
bash run run --no-sync ruff check .
bash run run --no-sync mypy src scripts tests
```

### Phase 3O · 22 December 2026

Verified and registered [four separate 3N receipts](results/phase-3n-results.md).
[Matched verification protocol](protocols/phase-3o-protocol.md) and
[private runbook](archive/phase-3o-kaggle.md). Live results pending.

Offline lock check and Ruff passed. Full pytest passed 301 tests with
three deprecation warnings. Default mypy passed 88 files, with untyped
bodies outside its default checks. Verified all 18 I6 hashes, compiled
the clean notebook and reproduced the plan from the local runtime
bundle on a fresh parent checkout. Synthetic routes only.

### Phase 3P · Offline handoff

Registered the [3O partial receipt](results/phase-3o-results.md) once. Reproduced
the historical tree from the archived notebook and five synthetic
subject failure cases. Added [row selection](protocols/phase-3p-protocol.md)
without changing aggregation, model pins or dependency lock.

Locked offline validation used `bash run lock --check` and
`bash run run --no-sync` with Ruff check, pytest and mypy src scripts
tests. Full suite 331 passed, three dependency warnings. Ruff passed.
Default mypy passed 92 files, excluding untyped bodies by default.
All 18 I6 hashes matched. Final notebook SHA-256
`bebbf64dafc681e147a77dbd50b3806d2f33e8bcc43b1a9480c8f43f4762c51e`.
Normalized new patch file permissions to 100644 for Linux. Rechecked
the pinned tree, plan and 30 focused tests in a fresh temporary copy,
including mocked controls, receipt integrity and recovery. No hosted
execution, model measurement or baseline freeze.

### 23 December 2026 · Clean final workflow

Verified [the previous receipt](results/phase-3p-results.md) and its reported
runtime tree. Locked [the integrated protocol](protocols/clean-final-protocol.md) before
any new live inference. The two-client synthetic bridge, comparison,
negative controls, offline fresh retrieval, score recount, recovery
and mocked eight-cell notebook passed. The confirmation path test
uses a synthetic passing gate. Real confirmation overlap and feasibility
will be checked at setup if authorized.

Fresh temporary checkout with embedded dependencies and private test
fixtures, existing locked Python wrapper offline. Focused suite 19
passed. Full suite 350 passed with three dependency deprecations.
Lock and Ruff passed. Default mypy passed 98 source files with its
usual untyped-body exclusions. All 18 I6 files and the freeze fingerprint
matched. Notebook SHA-256
3a938625c945a37298dad2bb922c3c1d60050aa4b50f5152104793ee370ab05c.
Final live measurements pending. No model downloads, publication or
baseline freeze.

### 2026-12-25 · Architecture B acquisition blocked

The single previously authorized Arch B notebook attempt reached cell 5
and failed during `acquire`; cell 4 setup and source identity checks had
completed. At diagnostic time about 19.5 GiB remained free and 2,985
seconds remained. The output directory was empty. The main experiment was
not executed, so this is an infrastructure-blocked attempt, not a measured
development failure; no development observations or receipt were produced.

Offline inspection cannot identify the actual cause: the notebook discarded
the child's sanitized `blocked` JSON diagnostic, no diagnostic category or
receipt was preserved, and the observed disk/time values do not prove a disk or
budget failure. Code paths include Hub access/revision/download, asset
integrity, storage, parquet validation/dependencies and approval/config
checks; none is confirmed. The wrapper now surfaces only allowlisted
diagnostic categories; raw stderr, paths, credentials and evidence remain
hidden.
Source, protocol, asset revision, checksum and approval pins are unchanged.
No held-out data was accessed. The one-time attempt is closed; no retry or
new acquisition is authorized by this record.

### 2026-12-25 · Natural Questions diagnostic URL correction

Metadata-only checks ([repository API](https://huggingface.co/api/datasets/google-research-datasets/natural_questions),
[pinned tree API](https://huggingface.co/api/datasets/google-research-datasets/natural_questions/tree/e8103d566bef4154c2c12b17c6095ec5275840cc/default?recursive=true&expand=true))
confirmed that `google-research-datasets/natural_questions` is public,
ungated and enabled at revision
`e8103d566bef4154c2c12b17c6095ec5275840cc`. Its tree contains
`default/train-00000-of-00287.parquet` at that commit with size
192,114,191 bytes and LFS SHA-256
`54d085c361f96b3f0cf13f1192d99bb332942e747ccc629bf96240a10e4fee76`,
matching the frozen configuration exactly.

**URL correction:** the earlier anonymous HEAD omitted `/datasets/` from
the Hugging Face dataset route and returned 401. The corrected pinned URL,
`https://huggingface.co/datasets/google-research-datasets/natural_questions/resolve/e8103d566bef4154c2c12b17c6095ec5275840cc/default/train-00000-of-00287.parquet`,
returned HTTP 200 after one redirect and `Content-Length: 192114191`;
the request was HEAD-only and transferred no body. Source inspection
confirms `track_a.py` calls `hf_hub_download(..., repo_type="dataset")`,
which is the correct repository type. There is no acquisition URL
construction bug and no evidence that a token is needed for the corrected
route. The earlier cell-5 acquisition failure remains unexplained; its
generic wrapper error did not establish that it was an NQ 401.

The CLI explicitly uses `token=False`; notebook setup also removes Hub
token variables. That is appropriate for the verified public route, and a
Kaggle secret is not a fix indicated by this test. The existing
`INPUT_CACHE` route remains a fallback for a separate future acquisition
problem: it checks the root-level basename against the frozen size and SHA
before use. The locked child runtime separately provisions Python 3.11 and
the GPU, model and evaluation extras; Kaggle's default Python 3.13 and its
missing packages are not used by the acquisition subprocess.

No assets, credentials, held-out data or inference were used in this
follow-up. The URL correction itself did not reopen the closed one-time
attempt or authorize a retry; the separate human authorization is recorded
below.

### 2026-12-25 · One-time Architecture B retry authorization

The explicit human authorization for exactly one new paired development
attempt is recorded in
[Track A preregistration](TRACK_A_PREREGISTRATION.md), with Kaggle
instructions in [attempt history](archive/attempt-history.md). It retains the existing
20 questions, 200 pages, five clients, A1/A2, seed 42, 200-study-call and
six-preflight caps, 3,600-second limit, development screen and privacy
gates. The original infrastructure-blocked attempt remains closed and
separate. No source, notebook, asset or evaluation pins changed; notebook
approval and run defaults remain false. At authorization, the retry had
not started. No assets were downloaded or inference run at that point.

### 2026-12-26 · Architecture B retry blocked before acquisition

The one retry authorized on 25 December completed Cell 4. Cell 5 passed
both download approvals, then reported `acquire blocked: execution not approved`.
The child stopped before asset access, preflight or study. This is a second
infrastructure block with zero measurements. The first attempt's cause
remains unknown. Candidate B's measured `DEVELOPMENT_FAIL` and the two
`PENDING` receipts stand. Both Architecture B authorizations are consumed.

#### Approval trace

The following values come from offline replay of the repository notebook
with the reported approvals. The original Kaggle request was unavailable.
Cell 2 built `CFG`. Cell 4 checked setup approval, session identity and
the plan. The CLI returns `plan` before reading any config
(`scripts/track_a.py:574–593`). Cell 5 updated only the two download
flags. Cell 4's `invoke` wrote the entire resulting `CFG` to
`ROOT/request.json` and launched `scripts/track_a.py acquire --arch-b`.

| Check | Required | Replayed request before the fix |
|---|---|---|
| Budget and setup | Explicit budget and setup approvals | Both true. Only `additional_budget_approved=true` goes to the CLI |
| Identity | Exact source and `fingerprint=seal(spec)` strings | Both matched the pinned plan below |
| Scope | `mode="development"`, `distribution="both"`, `seeds=[42]`, integer `max_calls=200` | All matched |
| Device and downloads | Truthy `gpu`, `data_ok`, `models_ok` | All three boolean true. Optional `cache` defaults to an empty string |
| Development | `development_ok` must be boolean true | **Boolean false** from Cell 2. Only Cell 7 changed it |
| Clock | Numeric non-boolean `started`, elapsed in [0, 3600) seconds | Monotonic float adjusted for time before Cell 2. The child rejected development approval before checking elapsed time |

The notebook uses `ROOT=/tmp/fedrag-track-a-arch-b-…`, the locked
`ROOT/runtime/venv/bin/python`, working directory `ROOT/repo`, and output
`/kaggle/working/<session>`. Only acquisition enables Hub and Transformers
network access. The CLI checks source and GPU request at line 617, then
calls `arch_b.remaining` at 628. The Kaggle path check at 631–636 and
`acquire` at 639–640 were never reached. The latter checks downloads at
234–235 with its own `acquisition not approved` reason. T4 admission
at 641–646 follows acquisition in the backend and run actions.

All five origins of `execution not approved` in the pinned runtime are
accounted for.

- `main` at 593 and `remaining` call `arch_b.approved` at
  `src/fedrag/track_a/arch_b.py:100–110` for budget, fingerprint and scope.
- `main` at 628 and `run` at 402 call `arch_b.remaining`. Line 116
  rejects missing or non-true development approval. **This was the
  retry blocker.** Line 119 rejects a missing or invalid start type.
  Expiry or a future start instead yields `budget exceeded`.
- The separate Candidate B path at 626 or 400 calls
  `src/fedrag/track_a/candidate_b.py:57–66` for its own budget,
  fingerprint, mode, distribution, seed and cap checks.
- Only `main → run` at 653 reaches `scripts/track_a.py:403–405` for
  invalid mode or false mode approval. The CLI and notebook allowlists
  forward the sanitized category. Other literal matches are test assertions.

#### Offline repair and identity

Cell 5 now takes independent, default-off development approval and copies
all three explicit booleans into the request. Backend admission and the
separate Cell 7 run confirmation remain mandatory. With acquisition
mocked, replay against the patched base reproduced the exact failure
with zero dispatches before the fix and one mock dispatch after approval.
No assets or models were used. The repair grants no new authorization.

The embedded patch applied cleanly to
`f01dfd4304804ea5d6ff848e7aff742c9ab144ab`. Both offline plans returned
`track-a.arch-b.v1`, `direct-answer.v4`, mandatory approval, 200 study
calls, six preflight calls, 3,600 seconds and zero evaluation calls.
No repinning was needed.

| Identity | SHA-256 |
|---|---|
| Embedded patch | `0e1a15e163cc21fa3ab54e264842baaa92cc23651fa15c16975d33d20692e545` |
| Protocol | `aecc593c6b4809434f52554514d893666d93a4f5d923c7491b40a542e801e1f6` |
| Source | `4435554af4d967632be0b4dc072094179b97b455b82efc238a9da0c5f554978e` |
| Specification | `82194d9c4f9b2b28223b13b9a956cf1f18fab16a68a364f7f701360d55e2729f` |

Using `bash run run --no-sync` offline, pytest passed 507 tests with
three dependency deprecation warnings. The 23 Architecture B tests
covered valid, missing, malformed and expired approval, plus separate
download and run gates. Ruff passed and default mypy reported no issues
in 112 source files. Live asset access and inference remain untested.

### 2026-12-26 · One corrected Architecture B pilot authorized

After fix `839131f`, the user explicitly authorized
[one corrected development attempt](TRACK_A_PREREGISTRATION.md#corrected-architecture-b-pilot).
The existing 20 questions, 200 pages, five clients, A1/A2 and seed 42
remain fixed. The combined limits are 200 study calls, 6 preflight calls
and 3,600 seconds including setup. All acceptance criteria and privacy
gates remain in force. Both earlier infrastructure blocks remain closed.

Static inspection confirmed unchanged base, source, protocol, specification
and embedded patch pins. All six repository approval flags, including
`APPROVE_DEVELOPMENT`, remain false. The pilot had not started at authorization.

### Architecture B Cell 7 interruption

**26 December 2026 · Live attempt closed, incomplete.** The
[reported ZIP and checks](TRACK_A_RESULTS.md#interrupted-architecture-b-pilot)
belong to the corrected attempt authorized in `6f53851` after the
approval fix in `839131f`. There was one job and one session. The operator
reported `final=False`, `checks=6`, `uncertain_checks_max=0`, `planned=200`,
`study=10`, `unknown_max=5`, `unused=185`. Neither a completed screen nor
permission to use the balance follows. The two earlier acquisition blocks
remain separate. No new execution is authorized.

#### Failure analysis

The following line numbers refer to the interrupted runtime. The original
ZIP and traceback were unavailable. The sanitized error class alone cannot
identify the live key. Deterministic offline replay established two defects
and reproduced the reported nonfinal state.

1. `scripts/track_a.py` passed the gates in `main`, initialized a single
   session in `run`, persisted the checks, then entered `run_job` at 531.
   It appends and saves a five-call reservation **before** calling
   `study.question` (349–351). The completed row replaces that reservation
   in memory. The next save persists the answer.
2. `study.py:305–338` calls `local.infer` for each of five clients.
   Context fitting and transport failures have separate statuses.
   A missing endpoint `model` key at `local.py:274` could independently
   raise a response-stage `KeyError`. A malformed envelope now fails closed
   as `schema_invalid`, with the call charged and no wire. Missing or malformed
   claim fields are rejected by the ordered model schema. The local guard
   still checks displayed handles against the store, disclosure and H4.
3. `local.judge` records original and revised guard decisions at
   `local.py:96–168`. `arch_b.judge` copied ownership, permission and span
   statistics at `arch_b.py:271–279` but discarded both guard decisions.
   `study.decide_all` uses only authorized wires. After coordination,
   `study.measure` looks up local document IDs and cited handles, attaches
   gold-based diagnostics and sets `permitted_proxy` (185–236).
   `arch_b.summarize_routes` initializes all owner and outcome buckets.
4. `receipt.export` validates and analyzes before replacing the archive
   (115–148). When `permitted_proxy` first became 1, `metrics.per_job`
   indexed the missing `original` at `metrics.py:73,96`. The revised
   calculation at 97 needs `revised` as well. Both the next reservation
   save and the cleanup save raised `KeyError` before report rendering.
   The previous atomic checkpoint survived. In replay, 15 mocked requests
   were issued but only 10 persisted, with 5 uncertain. Actual live calls
   within that reservation remain unknown.
5. `report.render` runs only on final export. It uses the per-job guard
   proxies, policy results, flattened client rows and Arch B diagnostic
   table. The interrupted four-member payload plus checksum file never
   reached this step. Synthetic final verification exercised the report,
   CSV recount, diagnostic regeneration and summary comparison.
6. `verify` calls `receipt.read` at `scripts/track_a.py:614`. After digest
   checks, `receipt.py:197,91` validates the decoded rows, including
   completed rows in partial receipts. `encode` sorts object keys
   (`track_a/__init__.py:18`). `arch_b.validate_row` at 420–424 incorrectly
   required the original order of the three support flags. This produced
   `ValueError` even for intact archives. A nonfinal manifest is valid.
   An independent simulated interruption also exposed the ordering error
   on a final-format archive with incomplete rows.

#### Offline repair and pins

The adapter now preserves the actual bounded guard decisions and source
categories. No missing guard outcome is fabricated. Stored support checks
require the exact key set and boolean or null values. The model response
still requires the specified field order. Interrupted Arch B runs save
nonfinal checkpoints. The CLI and notebook expose only allowlisted stage
labels alongside sanitized errors, without raw keys, paths, traceback,
claims, questions or evidence.

The synthetic paired fixture uses 200 pages, 20 questions, all five
clients and A1/A2 at seed 42. It exercises retrieval, HTTP mocks,
answers, abstentions, invalid schema, guard, H4 and budget rejections.
A separate interruption during request 13 verifies the same conservative
accounting. Injecting the historical field omission leaves the previous
checkpoint readable and reports the metrics stage. The repaired reader
also accepted the unmodified pre-fix synthetic partial receipt. The new
execution identity correctly rejected that old specification.

The embedded patch changes only `scripts/track_a.py`,
`src/fedrag/track_a/arch_b.py` and `src/fedrag/track_a/local.py`.
The base commit and protocol above remain fixed. The patch applied to a
clean export of that base and produced the same offline plan as the
working tree. All six repository approvals remain false.

| Updated runtime pin | SHA-256 |
|---|---|
| Source | `f2a7887e502eadf60f5fb12f48cc7fc11b2416a2d97a1e49465a02c5c218bd1a` |
| Specification | `c010e6d173197552f1f69a02fb3ceb7a2a9229fac8f743cb7cbb674bcb2ca337` |
| Embedded patch | `1171656dd368edcf0d5c4bdcf127099813a8c336fde1097bf0869ce4052ab9a4` |

Keep the live receipt under the previous identity. The offline repair
does not permit relabeling, resuming, rerunning or combining it.

Offline checks used `bash run run --no-sync`. Full pytest passed 513
tests with three dependency deprecation warnings. Ruff passed and default
mypy reported no issues in 112 files. The 200-call synthetic run verified
both layouts, the partial snapshots and the final ZIP through the CLI.
These results describe engineering checks only.

### 2026-12-26 · Fresh repaired Architecture B pilot authorized

The user [authorized one fresh development experiment](TRACK_A_PREREGISTRATION.md#fresh-repaired-architecture-b-pilot)
on `bd149bf2b402b2a31bf6a35cf45929a78956302c` with specification
`c010e6d173197552f1f69a02fb3ceb7a2a9229fac8f743cb7cbb674bcb2ca337`.
The existing 20 questions, 200 pages, five clients, A1/A2 and seed 42
remain fixed. Maximum totals are 200 study calls, 6 preflight calls and
3,600 seconds including setup. Acceptance thresholds and privacy gates
remain unchanged.

Static inspection confirmed the repaired notebook pins and all six false
approval defaults before execution. Both Cell 5 blocks
and the [Cell 7 interruption](TRACK_A_RESULTS.md#interrupted-architecture-b-pilot)
remain closed. No old checkpoint or unused budget carries forward.

### 2026-12-26 · Architecture B final receipt verified

The private development ZIP matched the supplied SHA-256
`71926b029c163dad485ecd21e2d20a27b7a160e534df949faf3018d4d47a4b1e`.
Offline verification with
`bash run run --no-sync python scripts/track_a.py verify --arch-b`
used the authorized specification, both layouts, seed 42, the external
digest and `development_ok=false`. The verifier exited successfully and
reported `DEVELOPMENT_FAIL`.

An independent read-only recount checked the ZIP CRC, all 20 member
digests, configuration, specification and execution identity. It matched
200 client rows and 120 policy rows to the checkpoint, reconciled all
40 diagnostic rows and recomputed the rates from the individual records.
Both jobs finished with 200 study calls in total, 6 checks, zero uncertain
calls and no reported violations or leaks. No previous calls were pooled.

Only strict A2 EM (7/20) and completion (14/20) failed. The
[proposal audit](TRACK_A_RESULTS.md#from-local-proposals-to-strict-a2-delivery)
traces seven delivered pairs, one pair blocked by disclosure and three
affected by H4. The first paired result closes Architectures A and B.
The Track A baseline remains unfrozen.

### Architecture B v2 offline checkpoint

26 December 2026. Starting tree `9ee6d194826ceced051ae0af73e5521574ce5679`
was clean. The historical v1 notebook and reader remain available at
`bd149bf2b402b2a31bf6a35cf45929a78956302c`. Before edits the supported
CLI verified the [private final receipt](TRACK_A_RESULTS.md#final-architecture-b-closeout)
against its external digest and current v1 specification. The independent
recount matched the 200 client, 120 policy and 40 diagnostic rows.
The v2 receipt reader also verified that exact v1 ZIP with its original
decision. CLI execution identity checks still require the matching build.

| Confirmed problem | Reproduction and v2 correction | Regression and risk |
|---|---|---|
| Guard reporting | v1 counted `guard` while the wrapper emits `guard_rejected`. A2 reported zero uncertain title blocks and counted question 6 as technical. Using the recorded status yields two uncertain title blocks. `metrics.per_job`, `analyze` and `report.measurements` now distinguish actual guard decisions, missing citations and title H4 rejection in the failure analysis. | Versioned tests and historical read protect v1 recounts. The primary score is unaffected. |
| Raw correctness | A locally correct early budget rejection could enter the numerator without citation validation. One cited hit plus one uncited budget hit produced 2/1 synthetically. Restricting the numerator to validated routes yields 1/1. All four measured A2 budget proposals had local EM zero. | `test_diagnostic_counts_are_versioned` checks both formulas. Keep the denominator of attributable proposals. |
| Ambiguous span reporting and missing reasons | Explicit abstention sets span_shown false even with a displayed reference. The v1 wrapper discarded the H4 reason and per-limit counts. `report.arch_b_tables` clarifies the two proxies. Opt-in trace fields distinguish ranked, displayed and cited spans, limit overflow and verification decisions. | Boundary, packing and mixed-pilot tests check missing data, additional fields and raw text exclusions. No label is consulted before voting. |
| Receipt validation | v1 could accept absent H4 results and did not reconcile clients.csv with the checkpoint. v2 validates route fields, mandatory H4 outcomes, trace schema and exact client table reconstruction. | The diagnostic pilot rejects a rehashed altered client table, missing H4 and invalid or sensitive trace fields. Future format changes require version review. |

No reproduced live loss warrants altering prediction, passage selection,
budget, disclosure or voting. The [question audit](TRACK_A_RESULTS.md#offline-failure-analysis--26-december-2026)
and [trace definitions](archive/architecture-history.md#track-a-architecture-b-v2) describe
the remaining limits. The experiment remains closed.

| Prospective offline identity | Value |
|---|---|
| Version | `track-a.arch-b.v2` |
| Base | `f01dfd4304804ea5d6ff848e7aff742c9ab144ab` |
| Source SHA-256 | `623afa04d07ee384280cc13dc6a6dc0285d4f73e091ec790531d105f4110c1be` |
| Specification | `3116b7db2946a4fd67dcf7aa1bc6a7ba17e55b9fc22d48b38ea6ab8902d8595a` |
| Embedded patch SHA-256 | `290ae7c57ae909d40ad470b5aec9e41bd116d830c32eb21c5051c59c14c54eb9` |

The cumulative unified diff used the same 28 runtime paths and base as
v1. Regeneration first reproduced the old patch bytes. Applied to a clean
base export, the new patch reproduced all staged fingerprint inputs
byte-for-byte and both planned digests. All seven switches default false.
The notebook has no outputs or attachments. No Kaggle execution occurred.

Each command below exited zero.

```bash
bash run run --offline --frozen --no-sync pytest -q
bash run run --offline --frozen --no-sync ruff check .
bash run run --offline --frozen --no-sync mypy src scripts tests
bash run run --offline --frozen --no-sync python scripts/track_a.py plan --arch-b
git diff --check
git diff --cached --check
```

534 tests passed, including 21 added cases. Three dependency warnings
concern Typer/Click streams and Starlette/AnyIO. Ruff passed and mypy
reported no issues in 112 files. An isolated staged export passed all
50 Architecture B tests. The diagnostic mock used production study,
guards, H4, coordinator, checkpoints and receipt verification with
synthetic stores, a tiny test encoder and mocked HTTP and preflight.
Twenty synthetic questions and 200 synthetic pages across five clients,
A1/A2 and seed 42 produced 200 distinct accounted routes, six simulated
checks and no uncertainty. Deliberate invalid envelopes, guard, H4 and
budget failures left 17/20 complete in A2. The verified negative fixture
and separate positive fixture exercise both decisions. An interrupted
fixture preserved 10 recorded, five uncertain and 185 unused with six
checks and a nonfinal PENDING receipt. These are engineering tests only.

The final mixed fixture also exercises a protected title after valid
citation resolution and rejects a rehashed changed client CSV. An extra
full-suite check in a plain source export failed six older reporting tests
because they require Git metadata. The staged code and tests in a temporary
local Git clone passed 533 tests. The sole skip was the private registered
development recount, which passed separately in the original workspace.
No private receipt entered the clone.

### Architecture B diagnostic integrity contract · 26 December 2026

The audit of `e68e1af` exposed inconsistent route data accepted after
rehashing, a verifier that ignored requested diagnostic mode, and
indistinguishable equal-sized vote groups. The following invariants define
the prospective repair. All integers exclude booleans. Unobserved optional
fields remain absent or null according to the producing stage.

| Fields and production authority | Required and forbidden combinations | Independently checkable |
|---|---|---|
| Mode and schema · CLI request and sealed candidate | Explicit boolean, development only. Every completed route has a trace exactly when enabled. Reservations carry none. | Compare request, candidate, manifest, configuration and derived exports. |
| Ranks · study.measure | Retain 0–10 chunks, display a prefix of at most five. Positive reference rank requires an owner-page rank no later. Visibility requires rank within prefix. Zero means unseen in retained set. | Rank arithmetic and visibility, excluding contents. |
| Status and parsing · local.infer and arch_b.judge | Structured outputs require a stopped response. Only a validated insufficient response can be empty. Proposals require all three flags. Early failures may lack usage, parsed fields or citations. | Stage order, reported termination and field presence. |
| Length · arch_b._lengths | Counts saturate at 81 and 6. An early budget failure needs overflow. Later disclosure budget is distinct. No counts for unparsed claims. | Thresholds and combinations, excluding original string. |
| Release · local.judge | A valid citation has rank 1 through provided. Invalid or unchecked proposals cannot vote. Title predicates apply after the short check. Release requires permission, successful guard and H4. | Status, source category, replay eligibility and reason consistency. Private predicates cannot be rerun. |
| H4 · grounding.verified and candidate_b.rejection | Only failed H4 or title verification has a rejection reason. Only answer and ordinary H4 rejection have the numeric H4 result. | Allowed categories and combinations, excluding entailment. |
| Voting · study.measure after decide_all | Group zero for non-voters. Contiguous ordinals 1–5 in first-voter order. Count members and local hits per group. Bound pages by replication and support. | Recount membership, quorum, conflict, policy results and reported page-count consistency. No independent page identity or text verification. |

### Architecture B v2.1 readiness checkpoint

26 December 2026. The starting worktree was clean at
`e68e1af11259309de8d35441eb2977accc521f57`. This preserves the engineering
v2 checkpoint in history. The measured v1 notebook remains at `bd149bf`.
The reader verified the original final v1 archive against its recorded
external digest and preserved its decision. Historical formats retain
their earlier recounts. Neither is eligible for v2.1 execution or resume.

| Prospective identity | Value |
|---|---|
| Runtime | `track-a.arch-b.v2.1` |
| Diagnostic schema | `track-a.arch-b.trace.v2` |
| Base | `f01dfd4304804ea5d6ff848e7aff742c9ab144ab` |
| Source SHA-256 | `61463aad2f5a27e2d0b5a4b9731740675e46f690353ab578cd3ce4793509eb6d` |
| Specification SHA-256 | `b4b8523dd5b2293530a2627cb1d5c6ba58906fd5642fda119f4ff7872121abdc` |
| Embedded patch SHA-256 | `5bd7032c731c9924f32b17927400702d7ec3b69eb29842bb297f28367f01d75d` |

* `arch_b.validate_diagnostics` and `diagnostics.py` now check the stage,
  route and question relationships above. A single decoded claim can
  report a missing or malformed source field before schema acceptance.
  A well-formed but unresolved handle fails later. A truncated response
  takes precedence over finish reason. Absent usage remains unknown.
  The reader rejected rehashed contradictions including inflated support,
  in-limit early budget failure, invalid citation or completion exhaustion
  on release and missing protected-title observations.
* The CLI requires an explicit boolean request matching the sealed
  candidate. The schema enters the specification. Configuration, manifest,
  trace presence, client and policy tables and report are reconciled.
  Both matched modes verified and both opposite requests failed. Missing,
  mixed and malformed modes and cross-mode merges failed. Recount checks
  internal consistency. It cannot authenticate the private source facts.
* After coordination, `study.measure` groups released votes with the
  coordinator's normalization. First voting site determines the ordinal,
  which restarts for each question and layout. Zero means no released
  vote. No answer, digest of an answer or source identifier is exported.
  Two conflicting pairs with local hits split 2+0 and 1+1 were separable.
  The [question matrix](TRACK_A_RESULTS.md#diagnostic-evidence-matrix--26-december-2026)
  documents what remains unknown.

Two deterministic production-path simulations used the same 20 synthetic
questions, 200 synthetic pages, five sites, seed 42 and A1/A2. The tiny
test encoder, mock template service, HTTP responses and preflight kept
the checks offline. Each verified final ZIP accounted for 200 distinct
study routes and six checks with zero uncertainty. OFF and ON matched
on ranking, packing, rendered requests, proposals, guard and H4 results,
packets, policies, scores, coverage and completion. An independent replay
compared the group rows to released mock packets and checked all 19 trace
columns when enabled, zero when disabled. CRCs, member digests and all
serialized members including figures were checked for integrity or test
sentinels as applicable. Both interrupted mocks preserved 10 recorded
calls, at most five uncertain, 185 unused and six checks in a verified
nonfinal receipt. These simulations establish no live performance.

Regeneration reproduced the previous 28-path patch before adding
`diagnostics.py`. The new patch applied to a clean base export. All
fingerprint inputs matched byte-for-byte and the reconstructed plan
matched the notebook. The JSON parsed, seven executable cells compiled,
all seven defaults remained false and no outputs or attachments were saved.
The model, encoder, dataset, protocol, v4 prompt, release and voting rules,
technical completion definition, thresholds and budgets are unchanged.

The project runner `bash run run --offline --frozen --no-sync` returned
zero for each check below. The 24 additional cases cover interruption
in the second mode, rehashed mutations, matched pilots, tied conflicts,
eight answer boundaries, six schema exits, two historical formats and
four overlap paths.

| Command after runner | Result |
|---|---|
| `pytest -q` | 558 passed, three dependency deprecation warnings |
| `pytest -q tests/test_track_a_arch_b.py` | 74 passed, two dependency warnings |
| `ruff check .` | Passed |
| `mypy src scripts tests` | 113 source files, no issues |
| `python scripts/track_a.py plan --arch-b` | Pins above, development only |

At this checkpoint the [diagnostic amendment](TRACK_A_PREREGISTRATION.md#full-diagnostic-pilot-amendment)
awaited human approval. All previous executions remained closed.

### 2026-12-27 · Diagnostic pilot authorized once

The user approved one fresh development pilot at
`a9e25c9d7d852c62c981843a9702776426eea893` with the v2.1 pins above and
diagnostics ON. The [amendment](TRACK_A_PREREGISTRATION.md#full-diagnostic-pilot-amendment)
retains the cohort, limits, safeguards and thresholds. The approval preceded the separate measured closeout below.

### Request reproducibility

27 December 2026. The [diagnostic closeout](TRACK_A_RESULTS.md#diagnostic-pilot-closeout)
consumed the fifth Architecture B authorization. Recounted v2.1 strict A2 EM
was 6/20 and completion 13/20. The earlier v1 result remains 7/20 and 14/20.
Both failed. The investigation started from `ffdcee316e67f9d4fe28c99b9cf7710a52f6c456`.
No model completions, downloads or notebook runs were involved.

**Mechanism.** `study.sites` assigns random local document IDs. In
`retrieval.Store`, ingestion assigns UUID4 chunk handles and indexing
assigns a random index ID. Encoder-length splits in `study.index_site`
also receive fresh handles. FAISS and BM25 use row order and content.
The only one of those random identifiers rendered by `grounding.fit`
and `local.infer` was the chunk handle. It entered the user JSON and the
response schema enum. The system message remained constant. Equal-width
hex strings can tokenize differently. The enum changes constrained decoding
options separately from the text sent for template counting. Budget-sensitive
prefix selection could amplify differences even with deterministic ranking.

**Controlled comparison.** Two independently constructed A2 stores per
site used the tiny test encoder, FAISS/BM25, seed 42 assignments, identical
question order, five clients and the same request configuration. For the
100-route tokenizer probe, use decimal page keys 0–199 in insertion order,
titles `Notes {i}`, text `Ada Lovelace wrote volume{i} of the engine notes in England.`
and questions `Who wrote volume{i}?` for i = 0–19. The two test UUID4
streams used `random.Random(42)` and `random.Random(43)` with 128 random bits
and version 4. Real storage continues to use random UUIDs. No references
were supplied. Mock HTTP captured requests before any generation.

The offline count used the checksum-matched Qwen3-8B GGUF's qwen2
vocabulary, merges, special tokens and chat template with the installed
Transformers Qwen2 tokenizer, generation prompt enabled and no extra
special tokens. This is a tokenizer reconstruction, without a live
llama.cpp parity claim. The synthetic counts below are separate from
the historical observations even where their numerators coincide.

| Across 100 A2 pairs | Historical rendering | v3 rendering |
|---|---|---|
| Differing ranked texts or packed prefixes | 0 | 0 |
| Differing system messages | 0 | 0 |
| Differing user JSON, citation enums and completion requests | 100 each | 0 each |
| Differing prompt lengths | 96 | 0 |
| Prompt token range | 504–522 | 380–385 |

Replacing just the handle strings in historical evidence and enums made
the entire completion bodies equal. The committed reconstruction test
also forces a 1,761-token rejection and a 1,760-token fit. It compares
both template and tokenizer requests and verifies that the final schema
omits the discarded fifth position. Identical requests do not guarantee
identical GPU outputs or better accuracy.

**P0 implementation.** v3 snapshots up to five rows, checks uniqueness
and local store agreement, then uses P1 through P5 as needed in each
request. Fit, accounting and generation use the same displayed prefix.
The model schema replaces the internal hexadecimal pattern with a string
enum restricted to that prefix. A transient position map derived from
the shown rows resolves the exact label before v4 validation. Invalid
aliases including raw UUIDs fail the model contract. The local judge
still checks the actual handle, document, text, model and index before
release. The same label at another site has only that site's meaning.
No binding table enters a packet, trace or checkpoint. Existing packet
handles, H4, guards, voting, protocol and thresholds are unchanged.

**Deferred hypotheses.** The v4 prompt specifies whitespace and alphanumeric
limits but omits the precise Unicode word count. Its inherited `Short`
schema permits 1–160 characters and no field-count constraints. A value
can therefore parse and still fail `_limited`, which checks length,
case-folded Unicode word runs, whitespace fields and ASCII alphanumeric
runs independently. No compatible pinned llama.cpp grammar compiler was
available offline to verify `maxLength`, escaping, regex behavior or
whether constrained termination might shorten a complete value. A simple
80-character cap would miss Q4 and Q12. No new grammar, truncation,
repair call or conversion to abstention was introduced. Boundary tests
include Unicode entities, dates, separators and 80/81 characters.

The source enum can constrain a position but cannot establish literal
occurrence or the requested relation. H4 checks token sets. The independent
normalized span flag is a proxy. The v4 prompt asks for checks before
claims and allows an insufficient result for budget overflow even with
all three flags true. It does not explicitly distinguish finding one
sufficient passage among many from needing exactly one possible passage.
An early negative flag precludes a claim. The receipts cannot establish
whether flag order, distractors, passage order or a split caused abstention.
Chunks use 120 whitespace fields with 24 overlap, with further recursive
splits above 512 encoder tokens. Neither preserves every relation. Scripted
tests exercise rank reversal, wrong and unsupported citations, separated
facts and conflicting passages. They do not evaluate language comprehension.
See [separate P1–P3 designs](TRACK_A_PREREGISTRATION.md#isolated-citation-proposal)
and [review limits](limitations.md#what-the-v21-predicates-establish).

| Prospective identity | Value |
|---|---|
| Runtime and alias adapter | `track-a.arch-b.v3` · `passage-position.v1` |
| Contract and diagnostic schema | `direct-answer.v4` · `track-a.arch-b.trace.v2` |
| Protocol | `aecc593c6b4809434f52554514d893666d93a4f5d923c7491b40a542e801e1f6` |
| Base | `f01dfd4304804ea5d6ff848e7aff742c9ab144ab` |
| Source SHA-256 | `fceb08bb4f04eabaf0f33228bd5a5641ce573554722fd417cc50cf1297a8b919` |
| Specification SHA-256 | `90f065820ce0943d8be5ae3a8d4eeb7334d41eacb2397808c500209f910b5a5c` |
| Embedded patch SHA-256 | `5d29fbc3871b9e5d1d149decdea542347ec9a0ef7499f06999dd277efa63a0f6` |

The generator reproduced the previous 29-path patch byte-for-byte using
unified diffs against the pinned base. The [new notebook](../../notebooks/FedRAG_Track_A_Arch_B_v3_Kaggle.ipynb)
preserves the earlier notebook separately. Independently decoded and
hashed the patch, checked and applied it to a clean base export, compared
all 125 fingerprint inputs byte-for-byte and reproduced the offline plan.
Seven code cells compiled, outputs and attachments were absent and all
seven switches were false. Execution and formal evaluation remain blocked.

**Offline regressions.** Each full mock used 20 synthetic questions, 200
pages, five clients, A1/A2 at seed 42, six simulated checks and 200 distinct
study routes with zero uncertain calls. The production reader verified
final ZIPs, including manifest, hashes, recounts and decision. The standard
fixture exercised the pass branch with A2 strict EM 18/20 and 19/20
completion. Matched mixed-failure fixtures with diagnostics OFF and ON
both exercised the fail branch with 14/20 EM, 17/20 completion and 15/20
coverage. These scores describe scripted responses on synthetic fixtures. Fixed internal UUID streams allowed exact comparisons across
modes of requests, ranking, packing, local checks, packets, voting and
scores. Independent UUID streams were tested separately above. Both
interruption tests stopped at attempted call 13 with six checks, ten
recorded study calls, at most five uncertain, 185 unused and a verified
nonfinal `PENDING` ZIP. No retry occurred.

`bash run run --offline --frozen --no-sync` ran the full suite (579 passed,
three dependency deprecation warnings), `ruff check .` (passed),
`mypy src scripts tests` (114 files, no issues under the project defaults)
and `python scripts/track_a.py plan --arch-b` (pins above, zero evaluation
calls). `git diff --check` passed. Both historical final ZIPs passed the
updated production reader. All past approvals are consumed. The Track A
baseline remains unfrozen.

### 2026-12-27 · Isolated v3 authorization

The user explicitly authorized [one P0-only pilot](TRACK_A_PREREGISTRATION.md#isolated-citation-proposal)
at `986fec5ab45d9b86365c25df5355cafac7ae75f9` with the v3 pins above.
No execution occurred at this documentation checkpoint. The v2.1
`DEVELOPMENT_FAIL` remains the latest measured result. The [comparison
plan](TRACK_A_PREREGISTRATION.md#prespecified-v3-comparison-with-v21)
preserves its original denominators and separates decisions from local
rejections, evidence visibility, agreement and resource use.

The offline `plan --arch-b` matched the authorized runtime, adapter,
source and specification. The decoded notebook patch matched its digest
and applied to the pinned base with all 125 fingerprint inputs identical.
Six targeted CLI, notebook and request tests passed. The model, encoder,
dataset and llama.cpp pins are unchanged. For all five prefix lengths the
schema change is confined to the citation string item. Live T4 admission
remains pending. All seven repository switches remain false. No runtime,
notebook, thresholds or data changed.

### P2 citation choice feasibility

27 December 2026. Closed the [measured P0 pilot](TRACK_A_RESULTS.md#v3-p0-pilot-closeout)
against the preregistered v2.1 comparator. Both verified final receipts
failed the primary criteria. The authorization at `83c5056` is consumed.
No live work or additional authorization accompanied this investigation.

**Control first.** Exercised the v3 adapter before introducing the
[test-only instruction](../../tests/test_track_a_citation_choice.py).
All 29 initial checks passed, including the existing alias suite.
For five synthetic orderings, tested each of five emitted positions.
Each rendered template used the ranked prefix and the completion used
that same prefix with a matching string enum. The resolved local row
and reported rank followed the emitted label across all 25 choices,
including exact text duplicates with different handles. A misleading P3
failed H4 for missing value while the same proposal citing P4 passed.
Moving the supporting passage moved its label. Prefixes of length one
through four excluded the next label. Duplicate, stale and foreign
bindings failed closed. No indexing or binding defect was reproduced.

**P2 in isolation.** A scoped test patch replaces the one preregistered
citation sentence for a single mock request, then restores the v3 prompt.
The [pending proposal](https://github.com/RushikeshMasalkar/fedrag-system/blob/4cacb553cae7da943c6453c2423a2e17022443ee/docs/research/TRACK_A_PREREGISTRATION.md#pending-p2-only-proposal)
records the exact intervention. With equal packing the only request
difference was the system instruction (+77 UTF-8 bytes). All other
fields including the user message, schema, sampling and output budget
matched. Identical scripted responses gave identical local decisions,
traces and packets. Five-client checks covered correct and wrong
same-page agreement, conflict, one correct vote below quorum and two
locally matching wrong citations that both failed H4. Invalid labels,
unsupported values, title blocks and overlength responses remained
failures. Explicit abstention remained valid. No second call, substitution
or policy change occurred.

**Packing probe.** Used only the existing Qwen GGUF tokenizer metadata
and chat template with the offline Qwen2 tokenizer as in the [earlier
probe](#request-reproducibility). The five synthetic passages consumed
371 → 385 tokens. To exercise the 1,760-token fitted limit, appended
55 space-separated copies of a synthetic marker per passage and one
extra copy on the fifth. The five-passage request then took 1,751 →
1,765 tokens. P2 fit four at 1,459 tokens and excluded P5 from its enum.
The regression replays these measured synthetic counts without requiring
model files. The maximum measured v3 prompt was 1,593 tokens in both
layouts. The synthetic edge case demonstrates possible packing change,
without predicting a historical change. No private prompts were rebuilt.

**Validation.** The project runner with `--offline --frozen --no-sync`
passed 43 focused tests, then 602 full-suite tests with three dependency
deprecation warnings. Ruff passed. Mypy reported no issues across 115
files under project defaults. The offline `plan --arch-b` retained the
v3 source and specification fingerprints above. The v3 notebook matched
the measured commit byte-for-byte, including its patch and seven disabled
switches. The production reader reverified the final v2.1 and v3 archives
and separately read the Original, Corrected, Candidate B and Architecture
B v1 receipts under their existing identities. No interrupted receipt
was resumed. `git diff --check` passed. The P2 proposal is pending review.

### V4 citation choice validation

27 December 2026 · [PENDING amendment](https://github.com/RushikeshMasalkar/fedrag-system/blob/4cacb553cae7da943c6453c2423a2e17022443ee/docs/research/TRACK_A_PREREGISTRATION.md#pending-p2-only-proposal)
and [prospective notebook](../../notebooks/FedRAG_Track_A_Arch_B_v4_Kaggle.ipynb).
The measured v3 runtime, notebook and six closed authorizations remain
historical. No execution or new budget was granted.

| Identity | Pin |
|---|---|
| Comparator | `track-a.arch-b.v3` at `986fec5ab45d9b86365c25df5355cafac7ae75f9` |
| V3 source | `fceb08bb4f04eabaf0f33228bd5a5641ce573554722fd417cc50cf1297a8b919` |
| V3 specification | `90f065820ce0943d8be5ae3a8d4eeb7334d41eacb2397808c500209f910b5a5c` |
| Candidate | `track-a.arch-b.v4` with `citation-choice.v1` |
| V4 source | `429cd869df14b8b294439250373e0a9b8a2f91ae4a12a0792f505a904aecb5ba` |
| V4 specification | `295a94007865b68520f2a13a7c574d69e23e435f8eb3564d060100536adf004c` |
| Unchanged protocol | `aecc593c6b4809434f52554514d893666d93a4f5d923c7491b40a542e801e1f6` |
| Notebook base | `f01dfd4304804ea5d6ff848e7aff742c9ab144ab` |
| Decoded v4 patch | `8e3319c501fc4a2c67fb1f92085f01fbd6a0f4118be846393da59b661e3559db` |

**Isolation.** The offline plans differ in version, source digest, prompt
digest and amendment. The amendment adds only treatment and comparator.
The diagnostic schema, all five positional enums, data, models, retrieval,
fitting, decoding, validation and decision rules remain fixed. The v4
notebook requires explicit diagnostics approval before setup. All seven
switches default off. The runner still supports OFF for equivalence tests.

**Headroom.** The v3 ZIP passed CRC, exact member and hash checks and
production verification with diagnostics ON. Its pinned context of 2,048
less 256 reserved for completion and 32 safety tokens gives 1,760. Maximum
estimated and recorded prompt sizes were 1,593, leaving 167 tokens.
Of 200 routes, 199 provided five passages. A1 Q2 site 2 provided four.
The final prefix count cannot recover the discarded request's length.

**Token probe.** Verified local Qwen3-8B Q4_K_M SHA-256
`a7676d257b10f3ce23aedba45e64ba61a5aa295f0009d87c5627f6c026a8f35f`.
Used its vocabulary, merges, special tokens and chat template with the
offline Qwen2 tokenizer and generation prompt. Rendered the JSON evidence
from the [synthetic fixtures](../../tests/test_track_a_citation_choice.py)
for prefix lengths one through five. V4 is six UTF-8 bytes shorter.
All 12 sets matched v3 at every length. Five sets put the sole supporting
passage at each position among repeated misleading passages.

| Fixture | Tokens with five passages, both versions | Fitted count | Fitted tokens |
|---|---:|---:|---:|
| Ordinary | 371 | 5 | 371 |
| Unicode and punctuation | 666 | 5 | 666 |
| Repeated | 380 | 5 | 380 |
| Sole support at P1 through P5 | 376 | 5 | 376 |
| Earlier prototype boundary | 1,751 | 5 | 1,751 |
| At limit | 1,760 | 5 | 1,760 |
| One over | 1,761 | 4 | 1,445 |
| Long | 2,871 | 2 | 1,294 |

The longer prototype still drops P5 at its boundary. Historical requests
are unavailable. Backend tokenization and evidence parity on real inputs
remain unverified. Compare any packing changes separately.

**Mocked pilots.** Ran the deterministic mixed pilot fixture from separate
v3 and v4 source snapshots with diagnostics OFF and ON for each. Each used
20 synthetic questions, 200 pages, five clients, both layouts, seed 42,
six simulated checks and 200 unique routes. With the one system sentence
normalized, all 200 template, tokenization and completion requests matched
per comparison, including schema and sampling. Ranked and packed evidence,
bindings, proposals, local checks, 68 H4 evaluations, packets, all 40
question decisions, scores and corresponding diagnostics agreed. Excluded
wall time and version-specific identities. All four final receipts verified
with zero uncertain calls. Interruption tests retained ten recorded calls,
five reserved and uncertain, 185 unused and six checks. Scripted outcomes
cannot estimate a model effect.

**Reconstruction.** Reproduced the historical patch, then generated the
v4 unified diff against the same base. Applied the decoded 29-file patch
to a fresh base export, compared all 125 fingerprint inputs byte for byte
and reran the offline plan. Source, protocol and specification matched.
All seven code cells compiled. The notebook contains no saved outputs or
attachments. Approval order, sanitized errors and private partial and
final receipt handling were checked offline. No notebook session ran.

**Regression record.** The offline frozen runner passed 129 focused tests,
613 full-suite tests with three dependency deprecations, Ruff, mypy across
115 files and all three plan variants. Six report tests initially failed
in a bare file export because they require Git HEAD. A separate Git checkout
of the staged files passed 612 tests and skipped only the private receipt
recount, which passed in the main worktree. The production reader verified
Original, Corrected, Candidate B and Architecture B v1, v2.1 and v3
separately. Corrected remains at 0/20 EM and 2/20 complete. Both whitespace
checks passed.

### V4 P2 development authorization

27 December 2026 · The project owner explicitly approved the
[existing P2-only amendment](TRACK_A_PREREGISTRATION.md#authorized-v4-p2-pilot)
for one fresh private Kaggle T4 allocation. At approval the seventh authorization
was unused. All six earlier Architecture B authorizations remain closed.
No live calls, asset acquisition or notebook execution occurred during
this documentation update.

* Runtime commit `4cacb553cae7da943c6453c2423a2e17022443ee`
* Specification `295a94007865b68520f2a13a7c574d69e23e435f8eb3564d060100536adf004c`
* [Notebook](https://github.com/RushikeshMasalkar/fedrag-system/blob/4cacb553cae7da943c6453c2423a2e17022443ee/notebooks/FedRAG_Track_A_Arch_B_v4_Kaggle.ipynb) SHA-256
  `351f0f83d5b39327eadefd303bba7de5300562fec6858ad533356274f635f0fe`

The frozen offline planner reproduced the [published pins](#v4-citation-choice-validation).
The decoded patch applied cleanly to the pinned base. All 125 fingerprint
inputs matched, as did source, protocol and specification. All seven code
cells compiled with no saved outputs or attachments. All seven switches
remain false in Git. The earlier pending notice records the preapproval
state of the immutable notebook.

Use the same 20 development questions, 200 pages, five clients and A1/A2
at seed 42 with diagnostics ON. Allow at most 200 study calls, six preflight
calls and 3,600 seconds including setup. Preserve all privacy, integrity
and accounting gates. Strict A2 EM ≥9/20 and completion ≥19/20 remain
necessary for manual review. No retry, resume, evaluation or baseline freeze.

### Recurring failure diagnostic

28 December 2026 · The [v4 P2 closeout](TRACK_A_RESULTS.md#v4-p2-pilot-closeout)
consumed the seventh authorization. The locally verified result is
`DEVELOPMENT_FAIL`. Both v3 and v4 recorded the same two Q11
missing-value failures. No further execution is authorized.

**Production path.** The position adapter in [arch_b](../../src/fedrag/track_a/arch_b.py)
validates the shown prefix and resolves the emitted label against local
ownership. It sends the single claim to [local.judge](../../src/fedrag/track_a/local.py)
with the Candidate B verification path. The original disclosure guard
runs before ordinary H4. A unique public, nonsensitive title with a
cited span may qualify for replay. An eligible replay that fails H4 returns
a guard rejection with `title_unsupported`. No failed proposal becomes an
empty vote. [Study coordination](../../src/fedrag/track_a/study.py) needs
five valid packets for completion, including explicit abstentions.

[grounding.verified](../../src/fedrag/grounding.py) checks the cited row.
Every digit-bearing query term must occur when identifiers are present.
Otherwise the passage needs at least two remaining content terms, or
all of them if fewer than two remain. The proposed value must have
nonempty content and every content term must occur in that same row.
This differs from normalized contiguous span presence. [candidate_b.rejection](../../src/fedrag/track_a/candidate_b.py)
explains failures and cannot grant release. Architecture B retains the
predicate on either rejection path. [Diagnostics](../../src/fedrag/track_a/diagnostics.py)
validate permitted field combinations. [Metrics](../../src/fedrag/track_a/metrics.py)
count ordinary H4 checks using the H4 field. For primary failures they
assign one category per missed A2 question, prioritizing actual guard
blocks over verification and treating title verification as verification.

**Synthetic matrix.** The [test-only probe](../../tests/test_track_a_citation_choice.py)
runs after coordination on invented fixtures. It inspects one client's
shown prefix, question and unchanged resolved proposal without references.
It counts whether any individual row meets question conditions, any row
meets both question and value conditions, and the selected row meets both.
It discards intermediate comparisons. Only category counts are used.
Empty, malformed and unchecked proposals remain unassessed. The tests
compare outputs and decisions before and after the probe and observe the
real verification calls. They never replace a citation or authorize egress.

| Invented case | Any question match / any joint match / selected joint match | Observed outcome |
|---|---|---|
| Answer supported elsewhere | Yes / yes / no | Selected citation fails value presence |
| No passage has enough query overlap | No / no / no | Question overlap fails |
| Question and value split across passages | Yes / no / no | Value fails on the cited passage |
| Same subject, different relation | Yes / yes / yes | H4 passes despite the relation mismatch |
| Eligible title without requested identifier | No / no / no | Guard status, identifier failure, verification attribution |
| Protected title with lexical support | Yes / yes / yes | Guard blocks before H4, privacy attribution |
| Direct support | Yes / yes / yes | Released |
| Two votes repeating one wrong page | Yes / yes / yes | Strict answer, one page, zero EM |

The observed H4 outcomes and recorded predicates agreed wherever H4 ran.
There was no reproducible predicate or attribution discrepancy. The
different-relation example shows why lexical acceptance cannot certify
meaning. Conversely, the same selected `value_missing` reason appeared
with and without a joint match elsewhere. The retained historical traces
do not contain those alternative-row checks. The truncated-prefix test
excluded omitted evidence and left invalid and over-budget claims unassessed.

**One recommended decision.** Review the feasibility and privacy of
measuring lexical support after decisions before considering any new
treatment. No collection or execution is approved. With all existing
successes retained, at least three of four incomplete questions must regain
both missing owner packets and at least one additional question must
become correct. Q7 and Q11 have two local hits each, making them priorities
for assessing alternative support. For example, one new correct pair plus
two other newly complete decisions would reach 9/20 and 19/20. Q6 or Q8
would have to contribute at least one of the three completions. This is
the minimum recovery needed if all other outcomes hold. A valid explicit abstention
can contribute to completion but cannot supply a correct pair. P3 targets
abstention among distractors. All eight affected owners already proposed
claims, so P3 alone gives no direct mechanism for their guard or lexical
failures. Recovering an empty answer elsewhere cannot close the completion gap.

The minimum prospective measurement is the four mutually exclusive
lexical categories above plus an unassessed count, stratified by existing
failure class. To assess joint feasibility, count questions where both
affected clients have a joint match, using an approved aggregation method
only. Preserve the ordinary versus title-verification distinction.
Treat an alternative lexical match as a selection hypothesis. Correct
subject, relation and answer completeness require separate semantic
judgment. Any such review would require explicit authorization for a
client-local review process. Before any collection, review purpose,
access, retention, small-cell disclosure, linkage across repeated runs
and suppression of rare combinations. Prohibit raw text, token sets,
identifiers, bindings, reusable hashes and per-passage exports. Require
tests for no feedback into decisions, no permission change and no leakage.
No production diagnostic, new notebook or live review channel was added.

**Validation.** The frozen offline runner passed 138 focused tests and
622 full-suite tests with three dependency deprecation warnings. Ruff
passed and mypy found no issues across 115 files under project defaults.
The current plan matched v4. Applying the two historical notebook patches
to clean base exports reproduced both specification fingerprints. All
seven switches in each notebook remained false. No new model or GPU
work occurred.

### Post-decision privacy review

28 December 2026 · The [review and conditional recovery analysis](diagnostics/track-a-diagnostic-review.md)
recommend no new diagnostic export and no diagnostic-only replication
on the reused cohort. The next proposed direction is an isolated
question-only evidence selection comparison using invented inputs.
No treatment, production hook, notebook, authorization or budget was added.

The test-only observer runs after all policy decisions and before the
reference callback. It distinguishes an independently matching alternative
from split or absent lexical support. Neither support nor semantic
correctness can be reconstructed for historical alternatives. The two
scripted 200-route arms matched on prediction behavior, existing traces
and call accounting with the new probe off and on. This does not establish
timing independence, process isolation or a prediction gain.

The frozen offline runner passed 149 focused tests and 633 full-suite
tests with three dependency deprecations. Ruff passed and mypy found
no issues in 116 files under project defaults. The production reader
reverified the four measured Architecture B numeric receipts, including
their original failed decisions. V3 and v4 notebook reconstruction and
the v4 planner reproduced the [recorded fingerprints](#v4-citation-choice-validation).
All seven switches remain false. The historical results, preregistration
and freeze status are unchanged.

### 2026-12-28 · Question-only evidence ordering

Locked [one rule](TRACK_A_EVIDENCE_SELECTION_PROTOCOL.md) at `ca679e8`
before generating the comparison. Froze generator and selector digests
before scoring 20 families across three seeds and five variants.
The [paired study](diagnostics/track-a-evidence-selection.md) found 49 retained,
zero lost, 113 gained and 138 absent joint successes after fitting.
Semantic support alone was lost in 54 pairs. In five families this
occurred under every seed. Reject the ordering. No tuning or live work.

The frozen runner passed 156 focused tests. The full suite in a Git
checkout without private materials passed 639 tests with three dependency
warnings. The private two-receipt recount skipped by design. Synthetic
receipt compatibility tests passed. Historical private archives were
not reopened. Ruff and mypy passed, including a separate check of
untyped function bodies in the four new test files. The v4 plan and
both v3 and v4 notebook reconstructions matched the recorded identities.
No change to the seven consumed approvals, controls or acceptance gates.

### 2026-12-28 · Citation-first contract

The [offline prototype](diagnostics/track-a-citation-first.md) moved sources ahead
of the value only in the model-facing claim properties. The 36 scripted
route pairs agreed after strict order validation and lossless conversion.
The order-sensitive schema digests differ. The sorted v4 seal is identical
and cannot authenticate this contrast. No matched backend grammar was
available to verify decoding order.

The frozen suite passed 57 new tests, 206 focused checks in total and
696 full-suite tests. One private receipt recount was skipped. Ruff,
mypy and the unchanged v4 plan passed. The fixed 40-pair behavioral
design remains unexecuted and unapproved. No change to the rejection
of Option B, the v4 failure or the seven consumed authorizations.

### 2026-12-28 · Citation-first setup incident and prospective repair

The [model-free server check](diagnostics/track-a-server-grammar.md) subsequently
passed. One separately authorized Kaggle attempt stopped at setup.
The [verified partial receipt](TRACK_A_RESULTS.md#citation-first-setup-stop)
records `INFRASTRUCTURE_BLOCKED`, `ZERO_GENERATION`, `PARTIAL_RECEIPT`
and `AUTHORIZATION_CONSUMED`. No paired outcomes exist. The operator
reported shutdown after export. A read-only ZIP and a byte-verified
read-only filesystem snapshot were preserved privately outside Git.

The [investigation](diagnostics/track-a-citation-behavior.md#investigation)
reproduced indistinguishable v1 stops under several injected faults.
The historical cause remains unresolved. The v2 proposal restricts
library paths and checks the same child before and immediately after
the separate acquisition approval. It retains bounded diagnostics,
all guard and sampling rules and the original v1 reader.

Offline validation passed 42 infrastructure tests and a static notebook
reconstruction check. The clean full suite passed 776 tests with one
skip requiring two private benchmark receipts. The scripted complete
case used 88 mock requests. The interruption case left one uncertain
and 78 unused. The v4 notebook patch reconstructed the historical plan.
Mypy passed on 140 files. Ruff passed for all changed code and the new
notebook. The full scan reproduced exactly the seven existing import
findings in the byte-preserved v1 notebook. No live checks, experimental
downloads or new execution authority.

### 2026-12-28 · Citation-first Infrastructure V2 authorization

The owner granted [one fresh private synthetic-only T4 allocation](diagnostics/track-a-citation-behavior.md#infrastructure-v2-authorization).
Status at publication is **unused and awaiting manual execution**. The
pinned GitHub download matched the authorized notebook SHA-256 and the
runtime and publication checkouts reproduced the authorized plan.
The external record supersedes historical pending labels for this one
allocation. All six repository switches remain false. No live readiness,
acquisition or generation took place at this documentation checkpoint.
The V1 setup failure and seven consumed Architecture B attempts remain
separate. The baseline is unfrozen and benchmark access remains blocked.

### 2026-12-29 · Infrastructure V2 closed before acquisition

The [V2 receipt](TRACK_A_RESULTS.md#citation-first-v2-gpu-discovery) records
zero generations. No budget remains. The [V3 repair](diagnostics/track-a-citation-behavior.md#gpu-discovery-v3)
passed 801 locked tests, including the scripted 40-pair run and interrupted
accounting. The reconstructed worker passed synthetic resource checks
with the command unavailable and a compiled NVML stand-in. Historical
readers and V4 reconstruction passed. The only repository Ruff findings
were seven pre-existing issues in the frozen V1 notebook. Hosted T4
behavior remains unverified. That review granted no execution authority.

### 2026-12-29 · Separate Infrastructure V3 authorization

The [V3 decision](diagnostics/track-a-citation-behavior.md#infrastructure-v3-authorization)
was unused at publication. The verified publication
`427957093b3ba3c0655fc110b36fa31f57667d49` covers one fresh private
synthetic-only Kaggle T4 allocation. The 3,600 seconds include setup
and shutdown. Require readiness before acquisition and separate gates
for 6 preflight, 2 admission and 80 study generations. No retry, resume
or replacement. V1 and V2 remain consumed with zero generations. All
seven Architecture B attempts remain closed. V4 `DEVELOPMENT_FAIL`,
`OPTION_B_REJECTED` and the freeze block stand.

### 2026-12-29 · Citation-first Infrastructure V3 consumed

The [production-verified closeout](diagnostics/track-a-citation-closeout.md)
recounts all 40 pairs. Three supported gains occurred in control-first
pairs. The unchanged missing event in both arms at ID 33 leaves the
official decision inconclusive. Frozen H4 rejected five of 35 annotated
spans, all paraphrases. No benchmark claim or execution authority follows.

### 2026-12-29 · Verifier feasibility held

The [protocol](diagnostics/track-a-verifier-protocol.md) preceded implementation and
the [comparison](diagnostics/track-a-verifier-results.md) used 440 new challenges.
H4, literal span and relation checks accepted 129, 160 and zero of 200
semantic negatives. They rejected 33, zero and 15 of 80 positives.
All 160 mandatory denials held in every arm. The relation prototype
failed the panel B false rejection limit. Production checks stay fixed.

### 2026-12-29 · Clause-level verification held

The [protocol](diagnostics/track-a-clause-protocol.md) at `cc11ef0` preceded the
test-only implementation at `cc7400f`. The candidate and adapter were
committed before archive access. All 440 external predictions were
recorded and hashed before separate scoring. The [external comparison](diagnostics/track-a-clause-results.md)
found 12 and 17 false rejects on C and D respectively, above the
eight-miss ceiling. D also admitted five conflicting illustration
claims. No wrong citation or mandatory denial escaped the new verifier.
Both prototypes remain on hold. No new execution authority follows.

### 2026-12-29 · Passage and literal feasibility

[Preregistration](TRACK_A_GENERATION_GROUNDING_PROTOCOL.md) at `9ca496c`
fixed the interface and engineering gates before implementation. Rechecked
the historical receipts and enumerated all 256 owner recovery patterns.
The [engineering report](diagnostics/track-a-generation-grounding.md) separates
structural denials from unchanged semantic errors and records both mock
receipts. Advance to review only. No benchmark or production change.

### 2026-12-29 · Final source-bound engineering gate

[Native harness](../../tests/grammar_path/verify_grounding.py) at
`5e2652b` prepared 30 ordered request handoffs. The verified local GGUF
was available, the pinned source checkout was missing and no native mask
checks ran. Test-only correction `fd78088` followed three failing sign
regressions. [V4 reconstruction](../../tests/reconstruct_arch_b_v4.py)
at `f706788` reproduced the original plan without running cells.
The [final protocol](TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md) remains pending.

### 2026-12-29 · Final offline release

Recovered the exact b13435 Git checkout. The CPU gate passed twice.
Commit `c23ba19` pins the ordered effective grammar digest. The isolated
integration at `fea91f1` and initial packager at `7e9ce9e` passed scripted
decision and interruption tests. A separate assembled-tree lint check
prompted an import correction. The final reader also compares direct
encoder SHA-256 pins when verifying a receipt. Use runtime `8222533`
and notebook publication `7f4b649` only. See the
[release identities and limits](FEDRAG_BASELINE_FINAL.md#v5-release).
The V4 failure stands. No V5 measurement, approval or freeze.

### 2026-12-30 · Final Architecture B V5 authorization

[One development pilot](baseline/track-a-v5-authorization.md) is authorized and
unused. The GitHub download matched the notebook digest. Offline
reconstruction verified the runtime, plan and seven disabled switches. V4 remains the comparator.
Close architecture optimization after the measured outcome. No freeze
or formal evaluation is authorized.

### 2026-12-30 · Final V5 result and optimization closure

Reconstructed the authorized V5 reader and the historical V4 reader
from separate pinned notebooks. Both verified the original private
receipts. The [independent paired recount](results/track-a-v5-closeout.md)
confirmed V5 `DEVELOPMENT_FAIL`, six preflight and 200 study generations,
zero uncertainty and the consumed eighth Architecture B authorization.
No live work accompanied this analysis.

V5 lost five strict A2 hits, gained none, lost four complete questions
and regained one. Seven schema-stage rejections removed previously
correct votes. Their precise causes are unobservable. The surviving
checked citations all had normalized spans, yet two additional questions
ended in incorrect agreement. No evidence changed the frozen criteria.

Implementation is complete. Optimization is permanently closed for
this cycle. [V4 remains the historical comparator](FEDRAG_BASELINE_FINAL.md#historical-development-evidence).
Development acceptance failed, scientific freeze was not approved and
formal evaluation is outstanding. No allocation remains.
