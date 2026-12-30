# Historical workstation audit

For a fresh installation, use the [setup guide](setup.md). The [validation checkpoint](validation-history.md) covers the earlier synthetic framework.

Audited on 2026-12-15. The existing application, pyproject.toml and uv.lock were preserved. No model weights or datasets were downloaded.

## Audit and changes

| Component | Before | Action taken | After |
|---|---|---|---|
| Workspace | Local Windows VS Code 1.150.0, PowerShell, Ubuntu stopped | Opened a separate WSL window for the same folder | VS Code reported WSL Ubuntu and the remote project path |
| Host | WSL2 Ubuntu 26.04.1 LTS, NAT | Checked memory and filesystems | 10 GiB RAM, 9.9 GiB available at startup, 12 GiB swap, 178 GiB free on project drive, 941 GiB reported free on Linux virtual filesystem |
| Toolchain | Git 2.53.0, GCC 15.2.0, uv 0.13.9 | Verified in Ubuntu | Available |
| Ubuntu packages | Five requested packages installed | Installed four missing packages with apt and checked dpkg | Nine requested packages installed, three Python-specific packages unavailable |
| Python | Windows Python 3.13, Ubuntu project Python 3.11.18 outside workspace | Linked .venv to existing Linux environment | Python, headers, venv and CPU operations verified |
| Python dependencies | CPU, models and dev installed, evaluation missing | Locked sync added eight packages | 111 installed packages passed compatibility checks |
| Local extension | Remote WSL 1.104.7 | Checked local extension list | Already installed |
| WSL extensions | Python 2026.14.0 and Pylance 2026.4.1 installed | Installed charliermarsh.ruff 2026.100.0 in Ubuntu | All three installed. Restricted Mode affected runtime verification |
| LM Studio | Windows app stopped, Qwen3-8B cached | Checked endpoint, network mode and local weight hash | API unavailable, live ID unknown |
| Validation | Prior baseline available | Reran tests, static checks, demo and staged training | 26 passed, Ruff and mypy clean, both Flower runs passed |
| Git | No repository metadata | Checked git status in both environments and tested ignore patterns separately | No working-tree comparison possible |

## Ubuntu and VS Code

Open the project root in Ubuntu WSL with `code .`. For a fresh checkout, use the locked environment commands below.

The project .venv is a WSL symbolic link to `~/.venvs/fedrag311`. No second environment was created for the project. The link is local and ignored. To reproduce it after a fresh checkout, run the locked sync below, then run `ln -s ~/.venvs/fedrag311 .venv` only when the link and directory are absent.

The remote logs showed Pylance indexing the project and Ruff 0.17.7 running inside Ubuntu in Restricted Mode. The Python extension was installed, but its activation, Pylance interpreter selection and an interactive integrated terminal could not be confirmed. The workspace settings request the linked Python and Ruff executables, Bash and the project directory. [VS Code applies the default Python path on first selection](https://code.visualstudio.com/docs/python/settings-reference).

1. In the WSL Ubuntu window, review Workspace Trust and trust just this folder if appropriate. Open a Python file.
2. Run **Python: Select Interpreter** and choose `.venv/bin/python` if another interpreter is already selected. The resolved Linux environment is equivalent.
3. Open a new integrated terminal. Verify `pwd`, `echo "$WSL_DISTRO_NAME"`, `python -c 'import sys; print(sys.executable,sys.version)'` and `ruff --version`. Expect the WSL project path, Ubuntu, Python 3.11.18 and Ruff 0.17.7.

Ubuntu already had git, curl, build-essential, libgomp1 and ca-certificates. The authenticated apt install added pkg-config 2.5.1-4, python3-pip 25.1.1+dfsg-1ubuntu2, libopenblas-dev 0.3.32+ds-5 and unzip 6.0-29ubuntu1 plus required dependencies. All nine reported installed and dpkg audit was clean. The configured Ubuntu sources offered no python3.11, python3.11-dev or python3.11-venv packages. The uv-managed Python 3.11.18 passed a GCC syntax check including Python.h and created a temporary working venv. No alternate repository was added. System pip was never used.

## Locked environment

Run in Ubuntu from the project root. The wrapper selects the existing Linux environment, sets PYTHONPATH to src and disables Flower and Hugging Face telemetry. The first run in `bash run run` is the filename. The second is the uv action. Bare uv commands in other shells may miss the source path or extras.

```bash
bash run sync --locked --extra cpu --extra models --extra evaluation --group dev
bash run lock --check
bash run pip check --python "$HOME/.venvs/fedrag311/bin/python"
bash run sync --locked --extra cpu --extra models --extra evaluation --group dev --check
```

The final sync check required no changes. The additions were datasets 5.2.0, pandas 3.1.2, pyarrow 26.0.1, dill 0.4.1, multiprocess 0.70.19, python-dateutil 4.0.0, tzdata 2026.6 and xxhash 4.1.0. No existing package was replaced.

| Verified package | Version | Verified package | Version |
|---|---|---|---|
| torch | 2.15.0+cpu | transformers | 5.27.1 |
| sentence-transformers | 6.3.0 | faiss-cpu | 1.16.1 |
| Flower (flwr) | 1.46.0 | fastapi | 0.138.2 |
| pydantic | 2.14.4 | pytest | 9.2.0 |
| Ruff | 0.17.7 | mypy | 2.4.1 |
| NumPy | 2.4.6 | SciPy | 1.17.1 |

PyTorch CPU dot product and backward pass returned the expected gradient [2, 4]. Both CUDA and XPU availability checks returned false. No GPU packages, drivers, firewall, WSL networking or memory settings were changed.

## Verified commands and results

```bash
bash run run --no-sync python -m fedrag --help
bash run run --no-sync pytest -q
bash run run --no-sync ruff check src tests scripts
bash run run --no-sync mypy src
bash run run --no-sync python -m fedrag run
bash scripts/verify.sh
```

The full suite passed 26 tests with three upstream deprecation warnings from Typer and Starlette. It included integration, passage-egress, disclosure, mock HTTP, dataset fixture and federated checks. Ruff passed. Mypy passed for all 13 source files and separately for the LM check script. The five-client demo returned **blue** with five handles. The staged script ran prepare, build, query, train and evaluate in a separate temporary results directory. Both runs used two rounds, all five clients participated and both rounds changed the weights.

The demo and staged checks write reports under the ignored results directory.

## Windows LM Studio

The validation host used mirrored WSL networking to access Windows loopback. Use the integration guide for current environment variables, optional bearer authentication, loopback checks and the synthetic endpoint run. See [validation checkpoint](validation-history.md) and [LM Studio integration](lm-studio-wsl-integration.md).

## File integrity

Neither Windows nor WSL found a Git repository in this workspace. No repository was initialized here. A temporary isolated Git check confirmed that .env, .venv, datasets, results and checkpoints are ignored. There was no .env file to overwrite. No secrets were added. Git history and tracked changes cannot be audited without repository metadata.

SHA-256 values matched before and after setup.

* uv.lock — `fc5363f0a55a02795e5ca2db38ae10da2cb98d833ae532b76989251b00810605`
* pyproject.toml — `43d372e4859f0523f8e214b0f7e2c670bacbe477d4836bc553b4c699acdf4ad6`

See the [separate manual resource checklist](MANUAL_RESOURCES.md) before downloading any weights or data.

## Phase 1 verification after restart

The Windows continuation ran at 18:44 UTC on 2026-12-15 and exited 2 at the memory check. The VM booted at 18:44:07 UTC after the 18:39:50 UTC .wslconfig edit. A separate live check confirmed mirrored networking, VS Code connected to Ubuntu, and the workspace-selected interpreter in the Python extension's persisted state. Both .venv and the wrapper resolved to the existing fedrag311 environment with Python 3.11.18 and uv 0.13.9.

Ubuntu's direct IPv4 model-list request returned HTTP 200 and contained qwen3-8b. Windows LM Studio owned the only Windows listener on port 1234, at 127.0.0.1. Ubuntu showed no Linux TCP listener on that port. The installed GGUF matched the SHA-256 in the networking audit. The CLI listed zero loaded models. Its estimate for a 2,048-token context and one parallel prediction was 5.03 GiB. The planning floor with 2 GiB reserve is 7.03 GiB available on Windows. The context has only been estimated. No context or offload setting has been verified on a loaded instance.

Offline validation used UV_OFFLINE=1, HF_HUB_OFFLINE=1, TRANSFORMERS_OFFLINE=1 and the existing wrapper with run --no-sync. The initial suite passed 26 tests including the five-client mock and two-client, two-round Flower FedAvg and FedProx. After a regression test for truncated chat responses, the suite passed 27 tests. Ruff and mypy passed. The later standalone Qwen run covered the parcel query, evidence change and packet checks.

## Local validation on 2026-12-16

The Windows CLI started the local model service. LM Studio then owned the sole Windows TCP listener on 127.0.0.1:1234 and the Ubuntu model list contained qwen3-8b. No model was resident. The one-prediction, 2,048-token estimate was 5.03 GiB for GPU and total memory. Windows available physical memory fell from 3.554 to 2.343 GiB during preflight, below the 7.03 GiB cold-load floor. Active offload and logging controls remain unverified. No chat calls ran.

The Ubuntu cache lacked BGE-small. The [pinned repository metadata](https://huggingface.co/api/models/BAAI/bge-small-en-v1.5/revision/5c38ec7c405ec4b44b94cc5a9bb96e735b38267a?blobs=true) matched the MIT license and expected Safetensors SHA-256. The ten selected files total 134,411,157 bytes. Windows availability reached 1.031 GiB during checks and 1.332 GiB afterward. This preflight deferred the CPU pilot. The later completed run is summarized in [validation status](validation-history.md).

Run these sequentially from the project root. Four focused tests and the full suite of 31 tests passed. The full suite took 8.07 seconds with 545,608 KiB peak RSS. Ruff and mypy passed.

```bash
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
(
  export UV_OFFLINE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
  bash run run --no-sync pytest -q tests/test_bge_small.py
  bash run run --no-sync pytest -q
  bash run run --no-sync ruff check .
  bash run run --no-sync mypy src scripts/check_bge_small.py tests/test_bge_small.py
)
```

Once Windows has stable room for 0.8–2 GiB of process RAM plus system headroom and Qwen is idle, use the first command to populate missing pinned files and run once. The second command is for a subsequent cache-only run. Each run starts fresh with one CPU silo, batch size one, six synthetic passages and three fixed queries.

```bash
OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false bash run run --no-sync python scripts/check_bge_small.py --fetch
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false bash run run --no-sync python scripts/check_bge_small.py
```

The query instruction is `Represent this sentence for searching relevant passages: ` including the final space. Passages use collapsed whitespace without a prefix. BGE-small index metadata now records these conventions, CLS pooling, L2 normalization, encoder and revision. Earlier BGE-small indexes lacking that metadata require a local rebuild before use. The pilot uses a temporary index.

## Phase 1B standalone Qwen check, 2026-12-16 UTC

LM Studio listed the local qwen3-8b Q4_K_M file (5,027,783,968 bytes) with zero active instances. The saved model preference was 4,096 tokens. The check requests 2,048 tokens and one prediction for this load only. The selected llama.cpp Vulkan runtime 2.87.0 estimated 5.03 GiB at 2,048 tokens, 4.93 GiB at 1,024 and 4.88 GiB at 512. CPU-only at 2,048 also estimated 5.03 GiB. Windows availability ranged from 3.277 to 3.383 GiB in the initial four samples. The first preflight stopped below 7.03 GiB. A subsequent standalone run passed. See [validation status](validation-history.md).

Keep Windows LM Studio serving on 127.0.0.1:1234. Confirm redaction is on and sensitive content, token, verbose and disk logging, LAN access, CORS and both MCP options are off before using the confirmation flag. From a separate Ubuntu terminal after saving work and closing VS Code and browsers, run

```bash
bash run run --no-sync --env-file .env python scripts/check_qwen.py --confirm-privacy
```

Omitting the flag runs only preflight. The command checks available Windows memory and requires an unloaded model. A successful cold load uses a 600-second idle TTL. Allow 1–5 minutes for the first synthetic completion. Two structured requests use the tiny CPU retriever with refreshed synthetic evidence. The empty store must abstain without another completion. Each attempt writes results/<run-id>/report.json. Memory metrics cover Python peak RSS and sampled whole-host Windows usage. The marker scan covers bytes newly written under LM Studio server-logs. Zero new bytes means no disk log content was available for inspection.
