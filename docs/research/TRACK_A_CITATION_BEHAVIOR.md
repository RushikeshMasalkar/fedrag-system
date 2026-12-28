# Track A · Citation-first synthetic comparison

## Single-use authorization

**28 December 2026 · AUTHORIZED · UNUSED · AWAITING MANUAL EXECUTION**

The project owner explicitly authorized one fresh private Kaggle Tesla T4
allocation for the exact synthetic-only comparison below. At publication
of this record, zero allocations and zero live generations have been used.
Offline checks and scripted tests consume no experimental calls.

| Authorized artifact | Identity |
|---|---|
| [Notebook at the authorized publication](https://github.com/RushikeshMasalkar/fedrag-system/blob/e04fc397136dee843d665d094e9fdb5e1c0d6c8d/notebooks/FedRAG_Track_A_Citation_First_Kaggle.ipynb) | `e04fc397136dee843d665d094e9fdb5e1c0d6c8d` |
| Notebook SHA-256 before private edits | `175942341687c50ec03c86948498837890174c8831f89dad7a17511720f0f073` |
| Ten effective grammar fingerprints, prefix-major with control first, each followed by LF | `f691754bf6933c474a988f244d993ad56c82e69bdb101c5a7f642d8f9432e7ab` |

This external record supersedes the historical **PENDING HUMAN APPROVAL**
labels in cell 1, the frozen plan and any receipt embedding that plan,
solely for the notebook, runtime and plan identified here. The same
labels must remain in the verified bytes. The authorization changes no
code, default, experimental condition or scoring rule. All six committed
switches stay false. Enable each switch manually in the private copy
only when its phase is reached.

The authorization covers pinned dependency, backend and model acquisition
and the [phase limits below](#authorized-limits-and-cell-order). Keep
the frozen 40 scenarios, 200 invented passages and all privacy and H4
checks. No real benchmark data, Natural Questions execution, v5 promotion,
baseline freeze, formal evaluation or Track B. The seven consumed
Architecture B authorizations, v4 `DEVELOPMENT_FAIL` and
`OPTION_B_REJECTED` remain closed.

The [model-free server gate](TRACK_A_SERVER_GRAMMAR.md) passed.
Actual sampled order, admission, GPU compatibility, allocation duration
and behavioral effects have yet to be measured. This experiment cannot
change the v4 development failure, qualify a baseline or authorize v5.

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

## Authorized limits and cell order

Use **one fresh private Kaggle Tesla T4 allocation**, at most **3,600
seconds including setup and shutdown** and **88 total generations**.
Starting the allocation spends the single attempt even if setup fails.
No retry, restart, resume, extension, replacement call or reuse of unused
capacity. Do not stop based on interim efficacy. Never use Run All or
automated notebook execution.

| Cell | Manual procedure in the private copy | Generation cap |
|---|---|---:|
| 1 | Read the restrictions before starting. Verify the published notebook hash before editing. Start an independent timer at allocation. Use no attached inputs or secrets. | 0 |
| 2 | Set `APPROVE_ALLOCATION = True` and enter `ELAPSED_GPU_SECONDS` as whole seconds since allocation, rounded up. Include startup. Stop if time is unknown. | 0 |
| 3 | Set `ALLOW_SETUP = True`. Check Linux x86-64, T4, free VRAM, disk and memory. | 0 |
| 4 | Keep setup enabled. Reconstruct the pinned tree and locked environment. Require the exact plan. | 0 |
| 5 | Set `ALLOW_ACQUISITION = True`. Verify Qwen and the official release. Start one private loopback worker and check GPU offload. | 0 |
| 6 | Set `ALLOW_PREFLIGHT = True`. Require the marker smoke and five cited, nonconflicting parcel supporters to pass. | 6 |
| 7 | After preflight passes, set `ALLOW_ADMISSION = True`. Run the fixed beacon probe once per contract, control first. Require two valid nonempty P1 proposals in sampled order. | 2 |
| 8 | Only after both gates pass, manually set `ALLOW_STUDY = True`. Run 40 adjacent pairs, 20 control first and 20 treatment first, then close the server. | 80 |
| 9 | Verify and download `/kaggle/working/citation-first.zip` privately, retain its SHA-256 and shut down immediately. After failure, go directly here if a partial receipt exists and time permits. Otherwise shut down. | 0 |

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
set ZIP to the private file outside Git and verify from the pinned tree.

```bash
sha256sum "$ZIP"
bash run run --offline --frozen --no-sync python tests/citation_behavior.py verify "$ZIP"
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
