# Offline development setup

Use Linux or Ubuntu under WSL2 with Bash, Git, CPython 3.11 and uv.
The [project metadata](../pyproject.toml) restricts Python to 3.11.
The commands below were checked with CPython 3.11.18 and uv 0.13.9.
Use a full clone on a case-sensitive filesystem. Reconstruction reads
historical commits that a shallow clone or source ZIP may lack.

## Install the locked environment

```bash
git clone https://github.com/RushikeshMasalkar/fedrag-system.git
cd fedrag-system
export UV_PROJECT_ENVIRONMENT="$PWD/.venv"
bash run sync --locked --python 3.11 --extra cpu --extra models --extra evaluation --group dev
```

The initial sync can fetch Python dependencies if they are absent from
the uv cache. The extras install libraries. They do not provision weights,
datasets or a server. With a populated cache, `UV_OFFLINE=1` keeps sync
offline. The [wrapper](../run) sets `PYTHONPATH=src`, disables telemetry
for Flower and Hugging Face and selects one OpenMP thread. Its default
environment is `$HOME/.venvs/fedrag311`. Repeat the export in new shells
from the repository root to keep using the isolated environment.

## Check the installation

```bash
bash run run --offline --frozen --no-sync python scripts/track_a.py plan --arch-b
```

The second `run` invokes uv. A successful command prints JSON with
`"version": "track-a.arch-b.v4"`, `"approval_required": true` and
`"max_evaluation": 0`. Compare the entire fingerprint with the
[release table](reproducibility.md#notebook-reconstruction). If a dependency is
missing, check the active environment and locked sync before testing.
Keep [uv.lock](../uv.lock) unchanged.

## Scope

The [offline checks](reproducibility.md) need no GPU, credentials, model
files, benchmark data or notebook execution. Use a clean clone without
private receipts. Historical inference used a shared CUDA service and
pinned model assets. The [host audit](ENVIRONMENT_SETUP.md) describes
an earlier workstation. Its memory observations and LM Studio setup are
specific to that environment. No live execution is authorized.
