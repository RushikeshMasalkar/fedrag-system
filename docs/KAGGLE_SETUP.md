# Five-client GPU pilot on Kaggle

## Grounded baseline and ablations

For Phase 3G use the [separate V2 notebook](../notebooks/FedRAG_Baseline_V2_Kaggle.ipynb). Follow [the V2 launch and recovery instructions](baseline-v2.md). It uses the same model pins and hardware checks and produces a combined comparison archive. The Phase 3F analysis script expects the older single-configuration archive format.

## Multi-scenario notebook

For Phase 3F use the [23-section notebook](../notebooks/FedRAG_MultiScenario_Kaggle.ipynb) and [workflow](MULTI_SCENARIO_EVALUATION.md). It reuses the verified model pins, bootstrap and offload checks. Section 22 verifies the ZIP with the isolated interpreter. Check the completion status even when the verification passes. An interrupted archive can be internally consistent and useful for recovery. If verification fails, keep the session open and rerun section 14 with resume enabled, followed by sections 15–22.

## Original single-query notebook

The steps below refer to the original single-query notebook.

This is one synthetic parcel query across five logical clients on a **single cloud machine**. Only synthetic inputs and the approved public weights belong here. A shared kernel, filesystem and generator provide no physical institutional isolation, secure aggregation or formal privacy. One real five-client synthetic pilot passed on a Tesla T4; see the [pilot report](research/results/kaggle-five-client-pilot.md). The investigator subsequently reported a successful V1 multi-scenario run. Offline tests also cover model and GPU boundaries.

## First run

1. Sign in at [Kaggle Code](https://www.kaggle.com/code). Download the [raw notebook](https://raw.githubusercontent.com/RushikeshMasalkar/fedrag-system/main/notebooks/FedRAG_Kaggle.ipynb) as `FedRAG_Kaggle.ipynb`. Use Save As if the browser shows JSON.
2. Create a new notebook. Use **File → Import Notebook** or the import/upload option in your editor, then select the saved file. Keep it private.
3. In notebook settings choose an available **GPU** accelerator and enable **Internet**. Accept any session restart before running cells. T4 and P100 are candidates only if offered and supported by the assigned driver. Even with two GPUs only one is used. Availability, menu names, account requirements and quotas can change. See [Kaggle Notebooks](https://www.kaggle.com/docs/notebooks) and the [official runtime images](https://github.com/Kaggle/docker-python).
4. Read cell 1. In cell 2 change `CONFIRM_SYNTHETIC_ONLY` to `True` only if you agree to this scope. Leave `MODE = "experiment"`, five clients, automatic port and downloads enabled for the first full pilot. For exact replay, replace `REF = "main"` with the **full Git commit** recorded in the first report.
5. Run cells **2–14 in order**. Cell 3 inspects the runtime. Cell 4 pins a detached checkout under `/kaggle/working/fedrag-system`. Existing clean checkouts are reused at their original revision. A changed directory or different ref stops execution. For a newer revision choose a fresh project directory in cell 2.
6. Cells 5–6 install and verify the isolated interpreter. Cell 7 verifies both weights. Cell 8 prepares CUDA. Cell 9 checks resources and cache integrity. Use mode `preflight` to stop before model inference or `smoke` to run only the standalone generation check.
7. Cell 10 checks constrained generation, a fresh synthetic item code and its exact citation. Confirm a positive offloaded layer count and at least 4,096 MiB of VRAM growth. Cell 11 runs retrieval and five sequential client responses. **A completed run can still give a wrong answer.** Read cell 12 for packet validation, latency, support, abstention and correct queries out of one.
8. In cell 13 click the ZIP link or download the file from `/kaggle/working/fedrag-results/` in the notebook file browser. Export only this ZIP. Cell 14 finishes cleanup. Download before ending the session. Never export the entire working directory or temporary cache.

## Reproduction and resources

The kernel launches the project in a subprocess. Cell 5 bootstraps uv 0.13.9 in the session directory, uses [locked sync](https://docs.astral.sh/uv/concepts/projects/sync/) with Python 3.11, CPU and models extras, then runs `uv pip check`. The project uses CPU PyTorch, independent of the kernel's CUDA packages. No kernel package upgrade or LM Studio is required. The setup and runner scripts are designed for the notebook, from the repository root. No local Windows settings change.

| Component | Pin and verification |
|---|---|
| [BGE-small](https://huggingface.co/BAAI/bge-small-en-v1.5/tree/5c38ec7c405ec4b44b94cc5a9bb96e735b38267a) | MIT, revision `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`. Ten files in [the existing manifest](../scripts/check_bge_small.py), 134.41 MB. Weight SHA-256 `3c9f31665447c8911517620762200d2245a2518d6e7208acc78cd9db317e21ad`. |
| [Qwen3-8B GGUF](https://huggingface.co/lmstudio-community/Qwen3-8B-GGUF/blob/07ebe812301319d9947477e3a94ab8aa587bb3af/Qwen3-8B-Q4_K_M.gguf) | Apache-2.0, revision `07ebe812301319d9947477e3a94ab8aa587bb3af`. Only `Qwen3-8B-Q4_K_M.gguf`, 5,027,783,968 bytes. SHA-256 `a7676d257b10f3ce23aedba45e64ba61a5aa295f0009d87c5627f6c026a8f35f`. |
| [llama.cpp b13435](https://github.com/ggml-org/llama.cpp/releases/tag/b13435) | Commit `0c93da0d76cbbb62489684e048407cfeff73bd31`. Official Ubuntu x64 CUDA 12.8 server and runtime archives, about 838 MB combined, SHA-256 pins in [kaggle.py](../src/fedrag/kaggle.py). |
| [Server contract](https://github.com/ggml-org/llama.cpp/blob/b13435/tools/server/README.md) | One GPU, all layers, context 2,048, one slot, reasoning disabled, alias `qwen3-8b`. The existing OpenAI JSON Schema wrapper, direct-answer.v1 validation, temperature 0, 256-token limit and stop check apply. |

The runner probes CUDA driver capability, architecture and device enumeration. If the release cannot run, a pinned [source build](https://github.com/ggml-org/llama.cpp/blob/b13435/docs/build.md) requires Git, CMake, a working C++ toolchain and a compatible nvcc with the selected architecture. A toolkit missing Pascal support can block a P100. A visible GPU alone never passes the offload check. The server must also report full layer transfer and pass the memory test. The runtime API version is null when dynamic linkage cannot be inspected.

**Planning estimates, not measured Kaggle results**

- Allow about 5.16 GB for weights, approximately 7–9 GB total transfer with the prebuilt backend and cold environment, and 15–20 GiB free temporary space. Source builds can need more. Allow roughly 10–30 minutes on a fast connection or 30–90+ minutes with compilation. Rates, caching and GPU warmup vary.
- The pilot requires at least 7 GiB **free** VRAM for about 4.68 GiB of GGUF data plus context, compute buffers and margin. It also checks 4 GiB available system RAM after cgroup limits for Python, CPU retrieval and host allocations. Prefer 8 GiB or more available, especially for compilation. These are admission thresholds, not guarantees. Windows still uses its separate 8.5 GiB generation threshold.
- Session downloads, build products and the environment stay under `/tmp/fedrag-pilot` by default. Use only a fresh, trusted session directory. Each stage verifies the needed files again. The standalone smoke server exits before retrieval so no idle model service spans notebook cells. The experiment loads one fresh instance **after** the CPU worker exits, sharing it across all five sequential calls.

## Locality and metrics

The [profile](../configs/kaggle.yaml) uses CLS pooling, L2 normalization, 384 dimensions, batch 1, per-client SQLite, FAISS and BM25, 180-word chunks, 30-word overlap, hybrid RRF, 20 candidates, k = 1 and minimum support 2. The handoff verifies local file seals, index versions and query bindings. Only EgressGuard-approved packets reach aggregation. The evaluation label in `configs/synthetic/parcel/labels.json` is read after aggregation and never sent to the generator. Correctness compares normalized word lists with the reviewed synthetic label. This single trivial fixture is not a benchmark.

The loopback service uses a random temporary key. Logs are drained privately for the offload count. No prompts, passages, response bodies, keys or citation maps are exported. Per-run temporary stores and keys are removed on normal exit and controlled exceptions. A hard kernel kill can bypass cleanup. End that session before sharing anything.

- The full ZIP includes `setup.json` (wall time for environment through preflight), `smoke.json` and `experiment.json`. Other modes export setup and only their selected report. Smoke calls never enter experiment totals.
- Client rows report seconds and tokens. A successful call must produce a validated packet. A failed request or rejected packet prevents completion. Count calls over attempts, validated packets over planned client queries, valid citations over packets with claims, local abstentions over valid packets and global abstentions over complete queries. Missing measurements are null or absent for stages that never ran.
- Communication sums serialized queries and packets in bytes, excluding network overhead. Elapsed experiment seconds cover retrieval through server shutdown. Model load includes startup and health polling. Runner setup includes preflight checks within that invocation. Peak RSS sums sampled process-tree resident memory and can count shared pages more than once. Peak VRAM is sampled device-wide usage, including other processes. Samples can miss short peaks.

## Recovery

| Symptom | Action |
|---|---|
| No accelerator, low memory or disk | Stop and choose another eligible session. There is no CPU generation fallback. |
| Setup fails | Check Internet, package index access, free space and Python 3.11 wheel availability. Retry cell 5 and continue in order. Keep the lockfile unchanged. |
| Download interrupted | Retry cell 7. [Hub downloads](https://huggingface.co/docs/huggingface_hub/guides/download) reuse cached files and resume where supported. A fingerprint failure requires a fresh cache or verified attachment. |
| Reuse public weights | Attach permitted files as Kaggle inputs. In cell 2 set `BGE_INPUT` to the snapshot directory including `1_Pooling/config.json`, and/or `QWEN_INPUT` to the folder containing the exact GGUF under `/kaggle/input/`. Set `ALLOW_MODEL_DOWNLOADS = False` when both models are attached or cached. Code, dependency and backend setup can still require Internet. |
| Backend build, startup or offload blocked | Check driver/toolkit support, release access and free VRAM. Use automatic port 0. Retry cell 8 or switch GPU. Startup polling is bounded at about five minutes. |
| Smoke fails, truncated response, bad citation or stale index | Inspect the reported phase. Fix setup before continuing. Never relax the schema or guard. On an experiment failure run cells 12–13 manually for available diagnostics. Retry cell 11 for fresh indexes after successful preflight and smoke. |
| Interrupted cell | Foreground subprocesses own their services. After a normal interrupt rerun the interrupted stage and subsequent cells. After session loss start at cell 2. Use a fresh session if cleanup is uncertain. |
