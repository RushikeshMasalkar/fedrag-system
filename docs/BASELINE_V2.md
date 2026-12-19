# Phase 3G · Grounded direct answers

For the current shared-service study see the [I6 architecture](research/ARCHITECTURE.md) and [live experiment history](research/RESEARCH_PROGRESS.md). The following material retains its original scope and chronology.


## Why compare these changes?

The investigator reported a successful Tesla T4 development run `8fa04b9607794e629fcb8a77f2419c73` with 450 synthetic documents, five clients, 16 instances, 80 routes, 78 successful calls and zero technical failures. The corresponding ZIP was unavailable for this implementation review. All figures in this section come from the supplied observations.

| V1 measure | Reported |
|---|---:|
| Recall at 1 / 3 / 5 | 86.90% / 94.64% / 100% |
| Local exact match | 90.74% |
| Citation validity / relevance | 100% / 89.29% |
| Local unsupported claims | 37.18% |
| Local abstention recall | 7.69% |
| Global exact match | 33.33% |
| Selective accuracy | 5/5 |
| Global abstention / strict conformance | 68.75% / 68.75% |
| Conflict detection accuracy | 50% |

All 24 nonempty routes requiring abstention reportedly answered. The investigator observed eight false conflicts and five unnecessary global abstentions. In S14 all five clients missed at rank one despite finding gold within five. Citation ownership cannot establish that a document describes the requested entity. The original guard verifies handles and limits disclosure. It has no semantic entailment check. A wrong value can therefore pass validation and cause a strict veto. This mechanism is consistent with the observations. The contribution of each cause requires paired measurements.

## Implementation

The [Phase 3F architecture](MULTI_SCENARIO_EVALUATION.md) and [model pins](KAGGLE_SETUP.md) remain in place. No training or new weights are involved. The original notebook and `direct-answer.v1` remain available. E0 uses the same template, schema, endpoint settings and deterministic reduction, with added token accounting. Expect variable handles, timing and possibly model outputs across runs.

Each independent synthetic corpus has five private SQLite, BM25 and FAISS stores. The retrieval child uses one frozen CPU BGE encoder. It saves the ranked handles to sealed client state, then exits. A single verified CUDA llama.cpp service processes sequential, independent requests across the selected generating arms. Smoke and regression use separate services. No evidence, prompts, model replies or citation mappings enter the export.

The opt-in `direct-answer.v2` prompt asks for the exact entity and attribute, complete support, no outside facts, precise handles and empty claims on ambiguity, disagreement or missing information. The same direct-answer schema and EgressGuard apply. Neither mode requests reasoning. The [pinned server API](https://github.com/ggml-org/llama.cpp/blob/0c93da0d76cbbb62489684e048407cfeff73bd31/tools/server/README.md) renders and tokenizes the actual messages locally. The client keeps the largest whole ranked prefix with at most 1,760 prompt tokens, reserving 256 completion tokens and 32 safety tokens. An empty store skips inference. A nonempty prefix that cannot fit or a failed counting endpoint causes a technical failure. Check effective depth, estimated budget tokens and actual API prompt tokens separately.

E4 screens the same E1 candidate inside its originating silo. Every cited passage must contain the normalized answer tokens and any numeric identifiers in the question. Without identifiers the screen requires overlap with up to two informative query terms. Token order can vary. Only the pass/fail measurement and timing accompany the already approved E1 packet. For E4, a rejection removes the claim, yielding an empty packet. This deliberately simple lexical heuristic can miss attribute mismatches, contradictory records or incomplete links and can reject valid synonyms. It cannot establish semantic entailment. It never reads labels, scenario IDs or gold mappings. See the [protocol](ABLATION_PROTOCOL.md) for comparisons.

## First Kaggle execution

1. Download [FedRAG_Baseline_V2_Kaggle.ipynb](https://raw.githubusercontent.com/RushikeshMasalkar/fedrag-system/main/notebooks/FedRAG_Baseline_V2_Kaggle.ipynb) and import it into a private Kaggle notebook. Select one Tesla T4 and enable Internet.
2. Set `CONFIRM_SYNTHETIC_ONLY = True` in section 2. Keep `PROFILE = "pilot"`, `MODE = "experiment"`, downloads, baseline, grounded, retrieval ablation, aggregation replay and resume enabled. Leave verifier, held-out and large-run consent disabled. The notebook resolves main once. For exact reruns set REF to the Git SHA recorded in the manifest.
3. Execute sections 1–23 in order. Section 6 displays the plan before weight downloads. Review the budget again in section 10. Never bypass failed hardware, offload, smoke or parcel regression checks. Section 14 runs the study. Expect 64 arm-query observations for four arms, each covering the same 16 questions. Section 22 checks the archive before displaying the download.
4. Inspect status and failures. Download the linked `/kaggle/working/fedrag-results/<run_id>.zip` before ending the session. Share only this bundle. Use `sha256sum -c SHA256SUMS` inside a trusted extracted bundle to verify files.

Allow 20 GiB disk, roughly 5.16 GB model downloads plus the backend and environment, 7 GiB free VRAM and at least 4 GiB effective host RAM. Historical parcel peaks were 4,973 MiB VRAM and 5.51 GiB process-tree RSS. Budget more for larger contexts. At the supplied 2.32 seconds per request, the four-arm pilot estimates 809 seconds before downloads, setup, smoke, regression and export. This extrapolation excludes new token-counting overhead and additional prompt length effects. The held-out equivalent estimates 3,735 seconds. GPU quota can accrue throughout the session.

For retrieval alone set MODE to `retrieval`. For an E1/E4 comparison enable grounded and local verifier, disable baseline and retrieval ablation. For the held-out split set both RUN_HELDOUT and ALLOW_LARGE_RUN after freezing decisions. It replaces the pilot. Resume section 14 after interruption if the session survives. For another session extract the trusted checkpoint.json from the ZIP, attach it privately, set RESUME_FROM to the input path and match the original revision and settings. Temporary storage can disappear. Atomic saves retain finished arm results and keep E1/E4 paired. Technical failures are retried. The signature covers code, settings, split, prompts, schema, model hashes, backend pin, dependencies and lock. Checksums detect changes but cannot authenticate outside data.

Five clients share one host. Neither physical isolation nor differential privacy is established. No Phase 3G real-model performance has been measured here.
