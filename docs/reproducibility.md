# Reproducing the engineering checks

[Setup](setup.md) · [Measured results](research/results/track-a-v5-closeout.md) · [Final decision](research/FEDRAG_BASELINE_FINAL.md)

A full Git clone can reconstruct both planners, verify notebook bytes
and replay invented test cases. It cannot reproduce measured accuracy
without private receipts. No active experimental authorization exists.
The historical `PENDING` flags describe the publication state.

## Offline checks

Use a full checkout with the historical base commit and the existing
frozen environment. From the repository root these commands perform
offline checks only.

```bash
bash run run --offline --frozen --no-sync python scripts/track_a.py plan --arch-b
bash run run --offline --frozen --no-sync python tests/reconstruct_arch_b_v4.py
bash run run --offline --frozen --no-sync python experiments/v5/build.py plan
bash run run --offline --frozen --no-sync python experiments/v5/build.py test
bash run run --offline --frozen --no-sync python experiments/v5/publish.py
bash run run --offline --frozen --no-sync pytest -q
```

The clean-checkout suite skips [one private recount](../tests/test_track_a_audit.py)
when the two original development receipts are absent. Historical full-suite
counts below include that check. The public tests exercise receipt logic
with fixtures. They cannot independently confirm the recorded model scores.

### Additional repository checks

The [contributor checks](../CONTRIBUTING.md#work-locally) compare protected
files with the [pre-refactor checkpoint](https://github.com/RushikeshMasalkar/fedrag-system/commit/864a8f1a5b89f3805c07c4b1efeccffaabb60642).
They also check local paths, heading fragments and linked Git revisions.
For the full static checks, include the V5 sources under `experiments`.

```bash
bash run run --offline --frozen --no-sync pytest -q tests/test_track_a*.py tests/test_generation_grounding.py tests/test_grounding_native_inputs.py tests/test_v5_release.py
bash run run --offline --frozen --no-sync mypy src scripts tests experiments
bash run run --offline --frozen --no-sync ruff check . --output-format concise
```

The unfiltered Ruff command exits with seven historical findings in the
[original citation-first notebook](../notebooks/FedRAG_Track_A_Citation_First_Kaggle.ipynb).
Preserve its bytes. To check the remainder separately, use the same runner
with `ruff check . --extend-exclude FedRAG_Track_A_Citation_First_Kaggle.ipynb`.

### Notebook reconstruction

[Reconstruction](../tests/reconstruct_arch_b_v4.py) checks the exact
V4 notebook and seven disabled switches. It verifies the embedded patch,
checks and applies it to an isolated archive of
`f01dfd4304804ea5d6ff848e7aff742c9ab144ab`, and compares every planner
byte. No notebook cell runs.

| V4 artifact | SHA-256 |
|---|---|
| Source | `429cd869df14b8b294439250373e0a9b8a2f91ae4a12a0792f505a904aecb5ba` |
| Specification | `295a94007865b68520f2a13a7c574d69e23e435f8eb3564d060100536adf004c` |
| Embedded patch | `8e3319c501fc4a2c67fb1f92085f01fbd6a0f4118be846393da59b661e3559db` |
| Notebook | `351f0f83d5b39327eadefd303bba7de5300562fec6858ad533356274f635f0fe` |

The [V5 checker](../experiments/v5/publish.py) independently decodes
the notebook, verifies defaults, compares against the reviewed assembly,
then applies the embedded patch to a second clean base. It compares the
complete planner output and GPU probe without executing notebook cells.

### Historical native check

The optional CPU grammar harness depends on the external files listed in
[Native gate](#native-gate). It is outside the clean-checkout suite.
The recorded command used `L` for a clean Git checkout and `M` for an
existing checksum-verified GGUF. Neither is included in Git.

```bash
bash run run --offline --frozen --no-sync python tests/grammar_path/verify_grounding.py "$L" "$M"
```

### Recounting private receipts

The [verification record](research/results/track-a-v5-closeout.md#receipt-verification)
lists both external ZIP digests. The archives are private. Reproduction
of the measured totals requires those original inputs. Reconstruct each
notebook patch in a separate temporary checkout as above. From the
respective root use the frozen runner with `scripts` on the Python import
path. Compute `track_a.specification(arch_b=True)` and verify its seal
against the release before reading any state.

For V4 use `track_a.receipt.read(path, digest)` and
`track_a.check_identity(state, spec)`. For V5 use
`track_a.receipt.read(path, digest, expected=spec)` and the same identity
check, then `v5.verify(path, spec)`. Require final manifests, compare
assignments and the development manifest, and join the two sanitized
tables by layout, seed, question and site. Sum each policy separately.
Never pool or resume checkpoints. No live notebook is required.

## Release identities

The V4 runtime was `4cacb553cae7da943c6453c2423a2e17022443ee`.
The [planner](../scripts/track_a.py) binds the Python implementation,
scripts, prompts, configuration and locked metadata to a source digest.
The specification also binds the machine protocol and candidate contract.
Compare the emitted `source` and `fingerprint` fields with the V4 table
above or the V5 table below. The amendment is a separate V5 input.
Never recompute a pin to make a different release pass.

## Native gate

The [prior check](research/diagnostics/track-a-server-grammar.md) covered V4 and citation
ordering. The final gate used the official b13435 Git checkout with clean HEAD and all
31 checked source inputs matching. The existing 5,027,783,968-byte GGUF
matched its full digest. Only the CPU metadata and vocabulary path was
used. No weights or inference context were initialized.

| Input | Identity |
|---|---|
| Required llama.cpp b13435 commit | `0c93da0d76cbbb62489684e048407cfeff73bd31` |
| Local GGUF | `a7676d257b10f3ce23aedba45e64ba61a5aa295f0009d87c5627f6c026a8f35f` |
| Ordered V4 schema array | `9a5976ed017b225d99a18519b42e9fb9a2c67c8cde58f1942a07a4cf393aa015` |
| Ordered V5 schema array | `e964bcaada5642b63d0b229a7e3ba6166b38e9c8dd188a4cba07bdbca79b8c7d` |
| Frozen amendment SHA-256 | `99353c66a21806e77a1e14e4f44c62c334dc82b312850cdd8ad09e1abfee451f` |

The [native gate](../tests/grammar_path/verify_grounding.py) reuses the
pinned CPU harness. Its input tests verified serialized requests for
prefixes 1–5, unchanged V4 controls and messages, both switch directions,
explicit empty, six property permutations, P0–P6, two whitespace layouts
and next-key probes. Both CPU runs passed **30/30 native sampler handoffs
and 2,730/2,730 mask checks**. V4 grammars matched the historical control.
Template selection, rendered prompt token IDs and fitting agreed for the
tested prefixes. The eager grammar switched without observed carryover.
The grammar accepts a structurally valid example containing an absent
literal. Local occurrence checking remains necessary.

## V5 release

The [preregistration](research/TRACK_A_PREREGISTRATION.md), [frozen amendment](research/TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md)
and notebook retain their historical pending labels. The [external authorization](research/baseline/track-a-v5-authorization.md)
was used once and is now consumed. The [pinned notebook](https://github.com/RushikeshMasalkar/fedrag-system/blob/7f4b64924d8bf556f6772ba7636c27bd6b22efd9/notebooks/FedRAG_Track_A_Arch_B_v5_Kaggle.ipynb)
is preserved for offline audit. Its seven approval switches remain false.

| V5 identity | Git commit or SHA-256 |
|---|---|
| Patch base | `ebbecc5504b1c592ae7e7ecfc7ee92488eb38117` |
| Runtime commit | `8222533b0a857936572ac9afa2546dc83850ba76` |
| Notebook publication | `7f4b64924d8bf556f6772ba7636c27bd6b22efd9` |
| Source manifest | `ae3de730ca9678d958aaa65e845fd3cde79438fdbbb8771a0219e0589f752828` |
| Specification | `0b3d134ee2b58a7c4661bf4776f6623fb0d1101933335cfeed66f862dabfd969` |
| Machine protocol | `aecc593c6b4809434f52554514d893666d93a4f5d923c7491b40a542e801e1f6` |
| Ordered effective grammar array | `fc7f23971585e7a4671d96a9dfcbc2a0aafe62c8937c7a2d125e4c707557a35c` |
| Embedded patch | `6ec36a372881677e005d2ab6257eab0d406140d4c0e919aed0da860422bbd958` |
| Notebook | `b766935f8077dfc134dcbf1990ede9da19107c4c07f9bc9984b3c5b4c3683c88` |

## Historical validation

### Before the V5 pilot

The frozen runner passed 75 focused tests and the full suite of 925
tests plus 15 subtests, with three dependency warnings. The focused
set includes the seven separate assembled V5 checks via a subprocess.
Mypy passed 162 repository sources and 90 in the assembled check.
An additional untyped-body check passed on eight changed Python files.
Ruff passed on the assembled sources and on the repository excluding
the immutable V1 citation notebook. The unfiltered run still reports
only its seven historical findings. Formatting and Git whitespace
checks passed. All 23 historical notebooks were byte-identical.

The original and assembled readers independently verified the four
final Architecture B receipts privately. V4 reconstructed with its
original planner bytes. The only upstream dependency obtained was the
pinned public llama.cpp source. That engineering check used no experimental assets, benchmark data,
model inference or GPU allocation. The subsequent authorized pilot is
reported in the [paired closeout](research/results/track-a-v5-closeout.md).

### Final closeout checks

The full offline suite passed 925 tests and 15 subtests with three
dependency warnings. Mypy passed 162 source files. Ruff reproduced only
the seven historical V1 notebook findings. Both notebook reconstructions,
both final production readers and the independent paired recount passed.
The earlier v1, v2.1 and v3 final receipts were also checked against the
historical reader. The closeout changed documentation only. All 24
notebooks, approval defaults, protocol bytes and runtime pins were preserved.

## Earlier framework

The CPU tests use one OpenMP thread. The runner seeds Python, NumPy and
PyTorch. Allocation and participation have independent seeded generators.
CUDA kernels and inference servers can be nondeterministic. Citation
handles, index identifiers, run paths, timings and hardware metadata vary.

An earlier framework run recorded settings, a model register, endpoint
identifiers, prompt and lockfile hashes, software and host details,
assignments, raw file hashes, metrics, events and checkpoint histories.
Keep each private run directory with its source revision. Comparisons
require a matching held digest. The generic CLI accepted report settings
as JSON via `--set` and selected a fresh output root. Private metadata
and absolute paths stay outside Git.

The [curated synthetic comparison](synthetic_comparison.json) records
metrics and digests. Its single trivial held question cannot estimate
model performance. The [original checklist](https://github.com/RushikeshMasalkar/fedrag-system/blob/7633a5380da49c9347361de6f223335673d43981/docs/REPRODUCIBILITY.md)
documents the earlier framework commands separately.
