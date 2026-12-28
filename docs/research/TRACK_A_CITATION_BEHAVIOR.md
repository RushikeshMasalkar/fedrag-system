# Track A · Citation-first synthetic comparison

**Current status** — [Infrastructure V2 is authorized once](#infrastructure-v2-authorization)
and awaits manual execution. The earlier v1 attempt remains closed.

## Single-use authorization

**V1 · 28 December 2026 · AUTHORIZATION_CONSUMED · INFRASTRUCTURE_BLOCKED · ZERO_GENERATION · PARTIAL_RECEIPT**

The [original v1 authorization](https://github.com/RushikeshMasalkar/fedrag-system/commit/637013c2014f6c2ff5d619c896ff2393ae634157)
is closed. The [verified setup receipt](TRACK_A_RESULTS.md#citation-first-setup-stop)
records zero generation requests. All 88 unused v1 calls expired.
No v1 retry, resumption or replacement is authorized.

| Authorized artifact | Identity |
|---|---|
| [Notebook at the authorized publication](https://github.com/RushikeshMasalkar/fedrag-system/blob/e04fc397136dee843d665d094e9fdb5e1c0d6c8d/notebooks/FedRAG_Track_A_Citation_First_Kaggle.ipynb) | `e04fc397136dee843d665d094e9fdb5e1c0d6c8d` |
| Notebook SHA-256 before private edits | `175942341687c50ec03c86948498837890174c8831f89dad7a17511720f0f073` |
| Ten effective grammar fingerprints, prefix-major with control first, each followed by LF | `f691754bf6933c474a988f244d993ad56c82e69bdb101c5a7f642d8f9432e7ab` |

Preserve the original notebook, pending labels, six false switches and
v1 runtime. The [historical instructions](https://github.com/RushikeshMasalkar/fedrag-system/blob/637013c2014f6c2ff5d619c896ff2393ae634157/docs/research/TRACK_A_CITATION_BEHAVIOR.md#authorized-limits-and-cell-order)
are closed. The v4 `DEVELOPMENT_FAIL`, seven consumed Architecture B
authorizations and `OPTION_B_REJECTED` remain separate.

## Investigation

The operator saw `STOP resource` in cell 5. In the
[original worker](../../tests/citation_behavior.py) the experiment constructor
sets that default stage and writes an initial snapshot. The guarded block
then checks elapsed time, installs alarm and termination handlers, arms the
timer, invokes [resources](../../src/fedrag/kaggle.py) on the private root,
checks T4 and compute capability 7.5 and reads the selected device ID.
Only then does it set the weights stage. A dedicated deadline stop keeps
its own code. An explicit device mismatch or any other exception in that
interval, including an unexpected lookup or signal setup error, can yield
the same resource label. Earlier identity, approval or construction
failures are outside that handler. Later weight and backend failures
have distinct stages. Monitoring starts at server startup, so null peaks
are expected here. The snapshot cannot identify the historical exception.

| Boundary | Historical v4 | Citation-first v1 and offline evidence |
|---|---|---|
| Environment | The notebook copied the parent environment and removed selected variables. It could retain library search paths. | The restricted dictionary omitted `LD_LIBRARY_PATH`. In fresh CPU subprocesses an inert shared library was discoverable only when its directory was supplied at launch. The real Kaggle loader environment was never recorded. |
| GPU | The parent queried device zero. The child selected index zero, then used the selected UUID internally. | The parent checked name, VRAM and compute. The worker parsed nine fields across devices. Missing command, bad output, filtered devices, wrong type, capability and low VRAM were reproduced with fixtures. Parent success does not verify child visibility. |
| Memory and CPU | The v4 backend path attempted file-cache recovery before checking effective memory. | Host memory can pass with less than 4 GiB left under a cgroup. Tests exercised both memory formats, malformed values, affinity exceptions and invalid CPU quota or period. |
| Storage | v4 checked 30 GiB in `/tmp` initially and 5 GiB at backend preparation. | v1 checked 16 GiB at the private root before synchronization and 9 GiB after. Fixtures showed a post-install shortage despite sufficient space on another path. Neither free space nor mount topology was observed historically. |
| CUDA | The shared helper loads `libcuda.so.1` and calls `cuDriverGetVersion`. v4 could also build a backend from source. | A working mock management query coexisted with a missing driver. The old helper combined loader and API failures. The synthetic design keeps the authenticated release only. |

The offline v1 worker reproduced the same partial stop for timer setup,
device mismatch, CPU affinity, driver loading and storage faults. These
are alternative explanations. No observation singles out CUDA or a
capacity shortage.

## Infrastructure V2 authorization

**28 December 2026 · AUTHORIZED · UNUSED · AWAITING MANUAL EXECUTION**

The project owner authorized **one fresh private Kaggle T4 session** for
the exact synthetic-only V2 artifacts below. At this documentation
checkpoint, zero V2 allocations and zero live generations have been used.
No V1 allowance carries forward. No historical result or approval changes.

[Download the authorized notebook](https://raw.githubusercontent.com/RushikeshMasalkar/fedrag-system/0517414b1bd8aa9d540f30f25168c5f985cbac1c/notebooks/FedRAG_Track_A_Citation_First_Infra_v2_Kaggle.ipynb)
and verify its SHA-256 before importing or editing. This external decision
supersedes the historical `PENDING HUMAN APPROVAL` and zero-call statements
in cell 1 and the frozen plan only for this one V2 session. Leave those
labels intact. All six repository switches remain false. The [manual
gates](#v2-manual-execution) still apply separately.

| Identity | Value |
|---|---|
| [Notebook publication](https://github.com/RushikeshMasalkar/fedrag-system/blob/0517414b1bd8aa9d540f30f25168c5f985cbac1c/notebooks/FedRAG_Track_A_Citation_First_Infra_v2_Kaggle.ipynb) | `0517414b1bd8aa9d540f30f25168c5f985cbac1c` |
| Infrastructure | `track-a.citation-first-infrastructure.v2` |
| Runtime | [554f36439b037dab7d2344174c142255247ce75f](https://github.com/RushikeshMasalkar/fedrag-system/tree/554f36439b037dab7d2344174c142255247ce75f) |
| Source SHA-256 | `0054ce2409d902777d89b735cfa67d3b6cd5aad832a8997856268db3cb7c3238` |
| Plan SHA-256 | `d38ef7791f5d527e0fa11f911bd9283c3db3273122b1b47e501842039d4cf3ce` |
| Notebook SHA-256 | `7b375c230511c070a5336d4fc4182f1a6feb3cfecf57dffdc1ae901045f303c9` |

The [launcher](../../tests/citation_infra.py) binds the infrastructure
to the [original behavior plan](#frozen-inputs-and-reconstruction).
Keep the 40 scenarios, 200 invented passages, paired order, scoring,
decision thresholds, privacy and H4 checks unchanged. Benchmark access,
Natural Questions, formal evaluation, V5 promotion, baseline freeze and
Track B remain outside scope.

The [environment builder](../../tests/citation_setup/environment.py)
reconstructs a minimal worker environment. Only fixed, canonical,
root-owned NVIDIA library directories with no group or world writable
ancestors may augment system loader defaults. No inherited search list,
preload, secrets or interactive kernel environment is forwarded.

Cell 3 retains the T4, 7 GiB free VRAM, 5 GiB host memory and 16 GiB
initial disk screens. After frozen setup, cell 4 starts the exact pinned
child and [checks readiness](../../tests/citation_setup/resources.py)
before acquisition. The same process waits for separate approval in cell
5 and repeats the checks, including device continuity, before download.
Both child checks require T4 capability 7.5, 7 GiB free VRAM, 4 GiB
effective RAM, 9 GiB free on the actual private volume, CPU affinity,
valid quota data when present and a successful positive CUDA driver API
version. No model, retrieval, experimental dataset or generation is
needed for readiness. The original server checks and full offload gate
remain in place.

The [v2 reader](../../tests/citation_setup/record.py) validates the
manifest's bounded `readiness` stage, step and failure against the v1
accounting. The compatible setup category in `run.json` remains
`resource`. The pipe and verified summary report the specific cause.
Codes distinguish visibility, discovery, type, compute, VRAM, memory
query, memory cgroup, effective RAM, disk query, disk space, affinity,
CPU cgroup, loader and API failures. Unexpected faults use
`resource_internal` with the affected step or `setup_internal`.
No error text, output, device IDs, path or environment values are
exported. Failure before receipt construction can still leave no ZIP.

Offline reconstruction commands follow. The general reader accepts
the original v1 receipt. V2 cell 9 uses `verify-current`
and accepts only the v2 archive `citation-first-infra-v2.zip`.

```bash
bash run run --offline --frozen --no-sync python tests/citation_infra.py plan
bash run run --offline --frozen --no-sync python tests/citation_infra.py verify "$ZIP"
```

## Frozen inputs and reconstruction

| Identity | Value |
|---|---|
| Experiment | `track-a.citation-first-behavior.v1` |
| Runtime Git commit | [2683178e2c6240207f4585e23d1742809b404a31](https://github.com/RushikeshMasalkar/fedrag-system/tree/2683178e2c6240207f4585e23d1742809b404a31) |
| Source SHA-256 | `8d32fcf15d15a76f90bed7aca7645df1f0f7abd5a196709d67ef4be4760bc0b8` |
| Plan SHA-256 | `98a37c139f215a4c7ca5a75632de068a54775c551987e7b2e5a8ec9223f6e9dd` |
| Cases, annotations and schedule | `98269bc600a5f9c924f3639c87c9e69b22883e5b667593f0e191c31f7aae2cae` |
| Control ordered schema array | `9a5976ed017b225d99a18519b42e9fb9a2c67c8cde58f1942a07a4cf393aa015` |
| Treatment ordered schema array | `f88276464526ed71c753ee83684281ad14255b940b4686b5922d6ccbfa67c79a` |
| Historical v4 source | `429cd869df14b8b294439250373e0a9b8a2f91ae4a12a0792f505a904aecb5ba` |
| Historical v4 specification | `295a94007865b68520f2a13a7c574d69e23e435f8eb3564d060100536adf004c` |

Use the pinned Git tree directly. There is no embedded patch or server
rebuild. The [plan](../../tests/behavior/design.py) hashes the harness,
frozen adapter and generator, FedRAG Python modules, parcel inputs,
configuration, runner and lock files. It verifies the frozen file hashes,
ordered arrays and ten effective grammar identities. Sorted serialization
alone gives the same digest for both contracts. The notebook checks the
whole plan including per-prefix hashes and launch flags with port zero
as the ephemeral-port placeholder.

From a clean checkout with the project's existing environment, these
commands are offline. They never launch the worker.

```bash
bash run run --offline --frozen --no-sync python tests/citation_behavior.py plan
bash run run --offline --frozen --no-sync python scripts/track_a.py plan --arch-b
bash run run --offline --frozen --no-sync pytest -q tests/test_track_a_behavior.py tests/test_citation_notebook.py
```

The notebook test belongs to the publication commit. For independent
reconstruction, extract the runtime commit with `git archive` into an
empty directory and run both planners there. Compare with the table.

## What the two requests change

Keep the [predeclared design and decision rules](TRACK_A_CITATION_FIRST.md)
and the [frozen scorer](../../tests/citation_first_cases.py). The only
contract change is claim property order, from key, value, sources to
key, sources, value. The required array stays fixed. Use Qwen3-8B
Q4_K_M at `07ebe812301319d9947477e3a94ab8aa587bb3af` and the two
authenticated b13435 CUDA 12.8 release archives. Require the weight
digest, build fingerprint, binary and library checks, one T4, full
offload, one slot, Jinja, thinking and reasoning off, temperature zero,
2,048 context, 256 completion and 32 safety tokens. No source fallback.

Each pair uses one in-memory store with neutral nonpublic titles,
the original order, local ownership checks and a fresh conversation per
arm. Fit both arms and compare every prompt token ID between the
messages-only fit and each full request through the actual template and
tokenizer routes. Check prompt usage and the serialized schema before
accepting a response. No seed, extra generation, feedback, alternative
citation, correction, retrieval model or benchmark asset. The predictor
receives only the projected question and evidence. Annotations join
after both local judgments. This is logical separation within one
process, without a process isolation guarantee.

## Sampling admission

The exact [server loop](https://github.com/ggml-org/llama.cpp/blob/0c93da0d76cbbb62489684e048407cfeff73bd31/tools/server/server-context.cpp#L4935-L4964)
samples and accepts a token, converts it to a piece and passes it to
[`process_token`](https://github.com/ggml-org/llama.cpp/blob/0c93da0d76cbbb62489684e048407cfeff73bd31/tools/server/server-context.cpp#L2190-L2224).
That function appends the piece to `slot.generated` before chat parsing.
Stop strings and indentation limits can shorten that buffer. Require
nonstreaming EOS, empty stopping word and no truncation. No speculative
decoding, extra stops or indentation limit are requested.

The [final response](https://github.com/ggml-org/llama.cpp/blob/0c93da0d76cbbb62489684e048407cfeff73bd31/tools/server/server-context.cpp#L2473-L2520)
moves the accumulated input to `content`. The chat update reads a const
input and writes a separate message. The [formatter](https://github.com/ggml-org/llama.cpp/blob/0c93da0d76cbbb62489684e048407cfeff73bd31/tools/server/server-task.cpp#L343-L459)
exposes `content.text` as an opaque string in `__verbose.content`.
Both arms use the same response-only verbose and seven-field filter.
Neither changes the sampler. The other six fields check termination and
the effective grammar digest, eager application and empty trigger list.
Check the accumulated string for ordered members, duplicates and label
binding before comparing it with the chat content and applying either
adapter. Any ambiguity stops admission. A parsed message alone cannot
pass. No raw text, token IDs, prompt, response or trace enters a receipt.

A [CPU formatter probe](../../tests/grammar_path/observation.cpp) passed
with distinct artificial accumulated and parsed strings. It exercises
the unmodified serializer without a listener, model, sampling or GPU.
To reproduce on the existing pinned source tree, set L as in the
[server report](TRACK_A_SERVER_GRAMMAR.md#reproduction) and run from
the project root. The build is temporary and uses no GGUF.

```bash
bash run run --offline --frozen --no-sync python - "$L" <<'PY'
import shutil, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, "tests/grammar_path")
import verify
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    verify.prepare(Path(sys.argv[1]), work)
    shutil.copyfile(verify.HERE / "observation.cpp", work / "gate.cpp")
    with (work / "build.mk").open("a") as f:
        f.write("\ngate: common/speculative.cpp.o tools/server/server-chat.cpp.o\n")
    subprocess.run(["make", "-s", "-j5", "-f", "build.mk", "gate"], cwd=work, check=True)
    subprocess.run([work / "gate"], check=True)
PY
```

## V2 manual execution

Use the [pinned V2 notebook](#infrastructure-v2-authorization) in a private
interactive copy. Enable Internet for pinned setup and acquisition.
Attach no datasets, secrets or earlier receipts. Never use Run All,
automatic execution or a session restart. Starting the allocation consumes
the single attempt even if setup fails. No retry, resume, extension or
replacement calls. The hard limits are **3,600 seconds including setup
and shutdown** and **88 total generations**.

| Cell | Manual action in the private copy | Generation cap |
|---|---|---:|
| 1 | Read the restrictions and this decision. Start an independent timer when allocating the T4. | 0 |
| 2 | Set `APPROVE_ALLOCATION = True`. Enter `ELAPSED_GPU_SECONDS` as whole seconds since allocation, rounded up, including startup. Stop if unknown. | 0 |
| 3 | Set `ALLOW_SETUP = True`. Require the early hardware, memory and disk checks to pass. | 0 |
| 4 | Keep setup enabled. Reconstruct the pinned environment and plan. Wait for `Child readiness passed. No acquisition or generation.` before continuing. | 0 |
| 5 | Only after child readiness passes, set `ALLOW_ACQUISITION = True`. The same worker rechecks resources and device identity before pinned acquisition and server preparation. | 0 |
| 6 | After acquisition passes, set `ALLOW_PREFLIGHT = True`. Require the smoke check and all five parcel checks to pass. | 6 |
| 7 | After preflight passes, set `ALLOW_ADMISSION = True`. Both fixed beacon probes must yield valid, nonempty P1 proposals in the required sampled order. | 2 |
| 8 | Only after both gates pass, separately set `ALLOW_STUDY = True`. Run the 40 frozen pairs once and allow server shutdown. | 80 |
| 9 | Verify and privately download `/kaggle/working/citation-first-infra-v2.zip`, retain its SHA-256 and stop the allocation immediately. | 0 |

On any failure, skip remaining experimental cells. Go directly to cell 9
if a receipt exists and time permits. Otherwise shut down immediately.
Never repeat a failed cell. Keep partial receipts private and never resume.

The worker cuts off new work at 3,480 seconds, reserves time for server
shutdown and requires completion before 3,540. Notebook verification
uses a 3,560-second cutoff. The operator must stop the hosted allocation
before 3,600 seconds even if export fails. A notebook cannot guarantee
provider teardown or independently observe time before session entry.

## Stop rules and receipts

Stop on any identity, preflight, order, binding, token, privacy, transport,
timing, approval or integrity breach. A neutralized contract is rejected.
Ordinary scored schema failures, H4 failures and guard or answer-budget
rejections receive no replacement. Reserve before sending. An unresolved
reservation remains uncertain. Never spend it again. A full run has
164 template and 164 tokenizer requests, counted independently of the
88 generations. Health and model-list checks consume no generations.

The [private receipt](../../tests/behavior/receipt.py) is replaced atomically
on reservations and reconciliation. Record completed, checked, uncertain,
unused and unpaired counts separately. An active snapshot after a hard
stop is partial. Never resume it. Failures before worker creation have
no generation receipt. Never publish receipts, credentials, private
paths, text, handles, traces, token IDs or answer hashes. After download
set ZIP to the private file outside Git and verify from the pinned V2 runtime.

```bash
sha256sum "$ZIP"
bash run run --offline --frozen --no-sync python tests/citation_infra.py verify-current "$ZIP"
```

Require a matching independently retained ZIP digest. Verification
checks CRC, the exact nine members, checksums, identity, call bounds,
schedule, arm seals, score consistency and a recount of all tables
and the decision. Quarantine any mismatch. Checksums do not authenticate
a producer. The verifier can reconstruct exact-match citation outcomes
from frozen annotations but cannot independently recover withheld values
or prove the original emission from numeric evidence.

## Interpretation

The 40 local scenarios have 200 invented rows, 30 answerable and ten
mandatory abstentions. Count every strictly valid proposal before release
filtering. Separate supported answers, missing cited values and unsupported
proposals from explicit empties and invalids. Report conditional rates,
coverage, EM, checked H4, permission and secondary title outcomes, ranks,
paired transitions and cost medians with missing counts. Undefined rates
stay null. Groups cover family, supporting position and first arm.

Only a complete safe run can warrant later review. Require at least three
net supported gains, gains in two answerable families, strictly fewer
missing and unsupported events, neither conditional rate worse, no loss
in answerable proposals or correct abstentions, and positive supported
gain among dual proposals. No additional schema, budget or guard failures.
Reject a net supported loss. Mixed evidence and a zero control missing
floor cannot establish benefit. Scripted passes demonstrate engineering
behavior only. Local synthetic results cannot estimate benchmark accuracy,
historical counterfactuals, federation privacy or significance.
