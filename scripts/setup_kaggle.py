"""Bootstrap from the notebook interpreter without installing into the kernel."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

UV = "0.13.9"


def setup(root: Path) -> None:
    root.mkdir(parents=True, mode=0o700, exist_ok=True)
    uv = root / "bootstrap/bin/uv"
    if not uv.exists():
        if shutil.disk_usage(root).free < 4 * 2**30:
            raise SystemExit("Blocked: need 4 GiB free for the isolated environment.")
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--no-deps",
                "--no-cache-dir",
                "--ignore-installed",
                "--prefix",
                root / "bootstrap",
                f"uv=={UV}",
            ],
            check=True,
            timeout=300,
        )
    env = dict(
        os.environ,
        UV_PROJECT_ENVIRONMENT=str(root / "venv"),
        UV_CACHE_DIR=str(root / "uv-cache"),
        UV_PYTHON_INSTALL_DIR=str(root / "python"),
        UV_NO_PROGRESS="1",
    )
    for name in ("VIRTUAL_ENV", "PYTHONPATH", "PYTHONHOME", "CONDA_PREFIX"):
        env.pop(name, None)
    installed = subprocess.check_output([uv, "--version"], text=True)
    if installed.split()[:2] != ["uv", UV]:
        raise SystemExit("Unexpected uv version. Start a fresh session.")
    subprocess.run(
        [
            uv,
            "sync",
            "--locked",
            "--python",
            "3.11",
            "--no-dev",
            "--extra",
            "cpu",
            "--extra",
            "models",
        ],
        env=env,
        timeout=1800,
        check=True,
    )
    subprocess.run(
        [uv, "pip", "check", "--python", root / "venv/bin/python"],
        env=env,
        timeout=60,
        check=True,
    )


if __name__ == "__main__":
    try:
        setup(Path(sys.argv[1]).resolve())
    except (OSError, subprocess.SubprocessError):
        raise SystemExit(
            "Blocked: check Internet, storage and locked Python 3.11 wheel availability."
        ) from None
