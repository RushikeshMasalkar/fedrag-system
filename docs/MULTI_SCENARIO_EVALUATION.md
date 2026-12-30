# Phase 3F · Controlled knowledge distributions

How do evidence distribution, disagreement and missing information affect a five-client retrieval and generation system? This study varies clean fictional records. It measures where a local retrieval miss, insufficient support, conflict veto or an execution error changes the global outcome. A previous [single-query pilot](research/results/kaggle-five-client-pilot.md) ran with temporary environment fixes. The new notebook checks those fixes and the original outcome before inference. The investigator subsequently reported a [completed V1 pilot](baseline-v2.md).

## First execution

1. [Download the multi-scenario notebook](https://raw.githubusercontent.com/RushikeshMasalkar/fedrag-system/main/notebooks/FedRAG_MultiScenario_Kaggle.ipynb). Save the raw JSON as `FedRAG_MultiScenario_Kaggle.ipynb`. In [Kaggle Code](https://www.kaggle.com/code), create a private notebook and import the file. Select one available NVIDIA GPU and enable Internet before starting. See the [runtime guide](KAGGLE_SETUP.md) for the pinned artifacts, attached model inputs and troubleshooting.
2. In section 2 set `CONFIRM_SYNTHETIC_ONLY = True` after reviewing the scope. Keep the defaults for the first run. For exact reproduction set REF to the full commit recorded in a prior manifest. On first checkout the notebook resolves main to a detached commit. A prior checkout without this implementation requires a fresh session or a different empty project directory.
3. Run in order. Sections 3–8 check hardware, checkout, synchronize the existing Python 3.11 CPU lock in isolation, verify native imports and weights, and prepare llama.cpp. Sections 9–11 generate and fingerprint the design, estimate costs and run preflight. Sections 12–13 run an isolated structured-output check and the original five-client regression. A failed check stops the experiment. Never bypass a failed guard.
4. Section 14 runs the workload. Progress counts processed questions, successful and failed decisions separately. ETA uses observed throughput including initialization. Sections 15–21 display only summaries and generated plots. Section 22 links the ZIP under `/kaggle/working/fedrag-results/`. Download it before ending the session. Section 23 completes cleanup. Keep only approved outputs.
5. Review status and denominators first. Check for 16 completed instances on the default profile. Execution success requires valid processing, independently of correctness. An abstention can be required by policy even when a designated answer exists.

## Profiles and costs

Profiles live in [configs/evaluation](../configs/evaluation). Each seed generates 15 categories plus the second S12 version. Standard and extended require `ALLOW_LARGE = True` in addition to changing PROFILE. Override SEEDS with a unique list of nonnegative 32-bit integers. Pilot and standard take one seed each.

| Profile | Questions per category × seeds | Instances | Routes | Empty skips | Maximum calls | Prompt / generated token estimate | Workload estimate |
|---|---:|---:|---:|---:|---:|---:|---:|
| pilot | 1 × 1 | 16 | 80 | 2 | 78 | 36,598 / 5,008 | 4.0 min |
| standard | 5 × 1 | 80 | 400 | 10 | 390 | 182,988 / 25,038 | 14.8 min |
| extended | 10 × 2 | 320 | 1,600 | 40 | 1,560 | 731,952 / 100,152 | 56.4 min |

Default seeds are 42 and, in extended, 73. Counts come from generated fixtures. The timings extrapolate a single T4 parcel observation using 2.042 s per call, 32.41 ms per route per method, 0.835 s per client index, 2.53 s to load Qwen and an 8 s startup allowance. Token estimates use 2,346 prompt and 321 generated tokens per five calls. Larger corpora, longer prompts, repeated validation and compilation can increase these costs considerably. The table excludes notebook setup, the one smoke request and the five regression requests. Section 13 updates the estimate with the measured regression. Empty search results can reduce calls further.

Budget about 5.16 GB for the models, 838 MB for the preferred CUDA release with runtime and 20 GiB free disk including the isolated environment, build, cache and temporary indexes. FP32 vectors alone take about 0.66, 3.30 and 13.18 MiB respectively before FAISS metadata, SQLite and other files. The historical T4 peaks were 4,973 MiB device use and about 5.51 GiB summed process RSS. Aim for 8 GiB or more available host RAM. Preflight requires 7 GiB free VRAM and 4 GiB effective available host memory. One CPU inference thread and one CUDA device are used. GPU quota can be consumed while preparing data or compiling. Do not assume that the historical peaks or timing will reproduce.

## Design and expected behavior

Each corpus has a distinct scenario, seed and version. Questions vary fictional entities, topics and assigned values. Randomness is local to the generator. Within each category a seeded permutation assigns the pattern to five clients and each nonempty client receives five distractors per question. Unique entity numbers and value sampling without replacement inside each corpus prevent accidental target reuse. S12 holds the query and distractors fixed while changing the assigned value. Questions share templates and are correlated. The data do not constitute an independent benchmark sample.

| ID | Distribution | Expected reduction at threshold 2 with ideal local predictions |
|---|---|---|
| S01 | Parcel status, five informed | Accept five votes |
| S02 | Seminar classroom, four informed | Accept four, one abstains |
| S03 | Library shelf, three informed | Accept three, two abstain |
| S04 | Product warehouse, two informed | Accept at the boundary |
| S05 | Shuttle bay, one informed | Answerable, withhold for insufficient support |
| S06 | Conference venue, five nonempty but irrelevant collections | Unanswerable, abstain |
| S07 | Project team, 3 versus 2 | Conflict, withhold |
| S08 | Assigned lab, 2 versus 2 plus one uninformed | Conflict, withhold |
| S09 | Review office, 4 versus 1 | Minority disagreement still vetoes |
| S10 | Shipment dock, three informed and two empty | Accept three, skip two calls |
| S11 | Building entrance, near-identical entity names | Accept if the correct entity is retrieved |
| S12 | Festival desk, two versions | Match both distinct values |
| S13 | Equipment room, three equivalent records in each of two silos | Two independent votes, fail at threshold three |
| S14 | Workshop venue, five differently worded reports | Accept if paraphrases resolve |
| S15 | Dispatch to relay and relay to destination in different silos | Globally answerable, no complete local fact. Direct-answer baseline should abstain |

For conflicting records, the generator assigns an external reference value before constructing either side. Its identity is independent of voting. A local value can disagree with the reference. S06 explicitly has no reference. S15 tests the limits of a direct-answer system without adding cross-client synthesis. The reducer normalizes values, requires independent client support and rejects every conflict on the answer key. Majority size cannot override that veto.

The dataset generator writes ephemeral document collections, local relevance judgments and separate scoring labels. Labels are read for scoring after primary prediction. Stage A uses one spawned CPU encoder for all pending groups. Within each version it constructs independent SQLite, FAISS and BM25 stores once per silo and handles all queries before releasing the child. Deeper rankings are sealed locally. Stage B checks resources again and loads one verified GPU-backed Qwen service for all pending requests. Generation is sequential, using the same endpoint, structured response, local citation resolution and EgressGuard as the original pilot. Stage C reduces only approved packets. Only numeric local statistics and approved status codes enter the evaluation records.

Five logical stores share a single cloud machine and generator. This simulation offers no physical isolation, differential privacy or secure aggregation. No private material, training, external datasets or additional model families are involved.

## Comparisons and commands

The primary model pins are BAAI/bge-small-en-v1.5 at `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a` and Qwen3-8B-Q4_K_M.gguf at `07ebe812301319d9947477e3a94ab8aa587bb3af`. The backend is llama.cpp b13435. See [checksums and server settings](KAGGLE_SETUP.md#reproduction-and-resources). Defaults use hybrid RRF, k = 1, 20 candidates, 180-word chunks with 30 overlap, 384 normalized CLS dimensions and batch one. Qwen uses 2,048 context tokens, temperature zero, 256 completion tokens, one prediction and direct-answer.v1.

- Set RUN_RETRIEVAL_COMPARISON to True for paired BM25, dense and hybrid document metrics. Only RETRIEVAL supplies generation evidence. For end-to-end comparisons rerun with each primary method while fixing all other parameters. Compare dataset hashes and instance IDs across ZIPs. The comparison performs actual separate searches on the same indexes in fixed order, so cache effects can affect latency.
- Set MODE to `retrieval` to skip the GGUF, server, smoke, regression and generation. This profile still uses the notebook's GPU runtime admission checks. Set MODE to `preflight` or `smoke` to stop before the multi-scenario run.
- Set RUN_AGGREGATION_ABLATION to True for thresholds 1, 2 and 3, plus the configured primary threshold if different. Packets are reused in memory. No extra calls or packet exports occur. An incomplete query contributes no global decision.

For offline planning and verification from the project root, run

```bash
export UV_OFFLINE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
bash run run --no-sync python scripts/run_scenario_evaluation.py plan --profile pilot
bash run run --no-sync python scripts/run_scenario_evaluation.py plan --profile extended --seeds 42 73 --compare
bash run run --no-sync pytest -q tests/test_scenarios.py tests/test_scenario_evaluation.py
bash run run --no-sync python scripts/analyze_evaluation.py results/YOUR_RUN.zip
```

Section 22 runs the same analysis command before displaying the download link. It checks ZIP integrity and permitted filenames, compares the generated dataset fingerprint, recomputes the summary and compares the CSV tables with checkpoint records and resource metadata. This checks internal consistency. It cannot establish the authenticity of an archive or validate real model behavior. It never executes model inference. The notebook handles live orchestration. In its prepared Kaggle environment the equivalent workload command after regression is

```bash
cd /kaggle/working/fedrag-system
PYTHONPATH=src HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=1 /tmp/fedrag-pilot/venv/bin/python scripts/run_scenario_evaluation.py run --profile pilot --confirm-synthetic --resume
```

## Recovery and artifacts

Each instance is saved atomically under the session's evaluation-checkpoints directory. The signature includes Git commit, configuration, dataset, model hashes, dependency versions, backend pin, template, schema and the complete system prompt digest for generation. If both local and imported checkpoints contain a completed instance, the session copy takes precedence. An imported checkpoint fills gaps. Incomplete or failed instances are retried. Successful predictions are reused once. Partially finished groups can rebuild their private indexes. A changed signature starts a separate default cache. An explicitly supplied incompatible checkpoint is rejected. Set RESUME to False and clear RESUME_FROM for an independent new run.

After a normal interruption, rerun section 14 if prerequisites are intact. Otherwise rerun from section 2. Local temporary storage may disappear when the session ends. For cross-session resume download the ZIP, extract only your trusted `checkpoint.json`, attach it as a private Kaggle input, pin REF to the same commit, set RESUME_FROM to its path and repeat the same settings. Digests detect inconsistency and do not authenticate an untrusted archive. Without a saved checkpoint, restart. Private evidence, model outputs and source mappings cannot be recovered from this artifact.

Each run produces a fresh directory and sibling ZIP. The allowlist contains manifest, summary, checkpoint and failures JSON, report and metric Markdown files, observed scenario, client, index, query, retrieval, generation, aggregation, communication and resource CSV tables, and applicable SVG figures. High-resolution PNGs are included when system Cairo and librsvg are available. Review [metric definitions](METRICS.md) for units and eligibility. Failed stages can have fewer tables. A complete resumed record set can skip model loading entirely. Resource measurements apply to the current invocation. Never combine invocation times with nested stage times or interpret simulated payloads as network throughput.
