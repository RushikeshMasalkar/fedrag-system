# Run Phase 3K on Kaggle

[Download the notebook](https://raw.githubusercontent.com/RushikeshMasalkar/fedrag-system/main/notebooks/FedRAG_Phase3K_Hotpot_Kaggle.ipynb)
and import it into a **private** Kaggle Python notebook. Internet on,
persistence off, fresh session, T4 GPU. If offered T4 ×2, only GPU 0 is
visible to the experiment. No secrets, attached inputs or manual pip
commands are needed for the default route.

Allow 5–20 minutes for setup and 5–25 minutes for both arms on a T4.
Plan 8–16 GiB RAM, 4–8 GiB VRAM and at least 18 GiB free temporary
storage. These are estimates. The locked Python 3.11 GPU, models and
evaluation extras include the Parquet reader. Expect several GB of
dependencies, about 327 MB of public data and BGE files and about 2.94 GB
of saved tensor payloads across both arms. Kaggle network, driver
compatibility with the locked CUDA build and actual throughput are untested.

| Cell | Action |
|---|---|
| 1 | Read the scope. Do not use Run All before reviewing the plans. |
| 2 | Leave `DEVICE = "cuda"` and `INPUT = ""`. Run to see both pins and budgets. |
| 3 | Set `ALLOW_SETUP = True` here. Run to prepare the isolated environment, test CUDA matrix multiplication and print the CLI plans. |
| 4 | After review set `APPROVE_BOTH_AND_DATA = True` here. Run to fetch, verify, test local BGE, prepare both arms and print actual eligibility. |
| 5 | Run frozen and download its verified report immediately. |
| 6 | Run FedProx and download its verified report immediately. |
| 7 | Download **FedRAG_Phase3K_combined.zip**. Share that file and its printed SHA-256. |

The [registered protocol](protocols/phase-3k-protocol.md) defines the counts and
limitations. Expect 10 dev questions × 5 sites × 2 arms, up to 40
optimizer steps (at most 24 suggested by the source preview), 20 builds
and zero LLM calls. Runtime `06c2c5a22f094ce2895989950864044a8709fe74`.
Check these configuration SHA-256 values before approving.

| Device | Frozen | FedProx |
|---|---|---|
| CUDA | 1d3ee578d92f606957a1d39ebf438213f7be71ed1abcd957cd465bbb7ab4f3a4 | aa7345aff7194a5f2e1869a575b2a68882d85c2a21fa6134e4c2a0222d3af849 |
| CPU | dac727606d3804e0c65cd7a3c245389ec731ab5fbadc89c3649f6533b32be664 | ef89addc1500fe149ef317ca507f35981f54955a98f1d7cebd4a559e761084a0 |

## Recovery

- If the link is blocked, download the verified file by the printed path
  in Kaggle Output under `/kaggle/working/phase3k-*/`. Save before ending
  the session. Each arm ZIP contains only status and sanitized measurements.
  The combined ZIP also contains both reports, paired.csv, study.json,
  results.md and SHA256SUMS. Share individual verified reports and stage
  diagnostics if pairing fails. Keep earlier attempts separate.
- In the **same running kernel**, rerun the failed cell then continue.
  Repeating cells 2–7 with identical choices reuses the private workspace.
  Successful arm reports are reused. A partial run restarts evaluation and
  uses the last verified completed training round. An interrupted round
  can repeat. Repeated builds need extra disk space. If private state is
  incompatible, save reports and start fresh. Never share the temporary
  directory. Losing it loses recovery. Report ZIPs contain no checkpoints.
- For CUDA failure start a fresh private CPU session with Internet on,
  change cell 2 to `DEVICE = "cpu"`, and review both new plans from
  scratch. Reserve 10 GiB disk and 8–16 GiB RAM. Allow 30–120 minutes
  after setup. Never combine CUDA and CPU arms.

## Kaggle Input fallback for data

If the dataset download fails, attach a private Kaggle Input with
[train-00000-of-00002.parquet](https://huggingface.co/datasets/hotpotqa/hotpot_qa/resolve/1908d6afbbead072334abe2965f91bd2709910ab/distractor/train-00000-of-00002.parquet)
and [validation-00000-of-00001.parquet](https://huggingface.co/datasets/hotpotqa/hotpot_qa/resolve/1908d6afbbead072334abe2965f91bd2709910ab/distractor/validation-00000-of-00001.parquet)
unchanged in one folder. Alternatively use the two original JSON files
`hotpot_train_v1.1.json` and `hotpot_dev_distractor_v1.json` from a
trusted copy. Use exactly one pair. Copy the mounted directory path into
`INPUT` in cell 2, for example `"/kaggle/input/hotpot-3k"`, and run from
cell 2 in a fresh session. Both formats require the registered sizes,
hashes and ordered ID digests. Internet remains necessary for GitHub,
dependencies and BGE. Stop on any integrity failure.

The maintained launcher sets USE_HUB_KERNELS=0 in the kernel and child
environment before Transformers loads. This prevents attempts to retrieve
kernels-community/activation v2 during offline training. The historical
[results](results/phase-3k-results.md) document the original session sequence.
