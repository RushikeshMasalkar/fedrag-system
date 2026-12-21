"""Bootstrap from the notebook interpreter without installing into the kernel."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

UV = "0.13.9"


def uv_version(executable: Path) -> str | None:
    try:
        if (
            not executable.is_file()
            or not os.access(executable, os.X_OK)
        ):
            return None
        output = subprocess.check_output(
            [executable, "--version"],
            text=True,
            timeout=20,
            stderr=subprocess.DEVNULL,
        )
        parts = output.strip().split()
        if len(parts) >= 2 and parts[0] == "uv":
            return parts[1]
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def resolve_uv(root: Path) -> Path | None:
    bootstrap = (root / "bootstrap").resolve()
    if not bootstrap.is_dir():
        return None
    expected = bootstrap / "bin/uv"
    candidates = [expected]
    candidates.extend(
        sorted(
            (
                candidate
                for candidate in bootstrap.rglob("uv")
                if candidate != expected
            ),
            key=lambda candidate: str(candidate),
        )
    )
    for candidate in candidates:
        try:
            resolved = candidate.resolve(strict=True)
        except OSError:
            continue
        if not resolved.is_relative_to(bootstrap):
            continue
        if not resolved.is_file() or not os.access(resolved, os.X_OK):
            continue
        if uv_version(resolved) != UV:
            continue
        if resolved != expected.resolve(strict=False):
            expected.parent.mkdir(parents=True, exist_ok=True)
            try:
                expected.unlink(missing_ok=True)
                expected.symlink_to(resolved)
            except OSError:
                continue
        return expected if expected.is_file() else resolved
    return None


def run_stage(stage: str, command: list, env: dict | None = None) -> None:
    try:
        subprocess.run(
            command,
            env=env,
            check=True,
            timeout=300 if stage == "install" else 1800,
        )
    except (OSError, subprocess.SubprocessError):
        raise SystemExit(f"Blocked: {stage} failed during isolated Kaggle setup.") from None


def setup(root: Path, pilot_device: str | None = None) -> None:
    if pilot_device not in (None, "cuda", "cpu"):
        raise ValueError("unsupported device")
    root.mkdir(parents=True, mode=0o700, exist_ok=True)
    uv = resolve_uv(root)
    if uv is None:
        if shutil.disk_usage(root).free < 4 * 2**30:
            raise SystemExit("Blocked: need 4 GiB free for the isolated environment.")
        run_stage(
            "uv install",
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
        )
        uv = resolve_uv(root)
        if uv is None:
            raise SystemExit(
                "Blocked: uv install did not provide the pinned executable."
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
    installed = uv_version(uv)
    if installed != UV:
        raise SystemExit("Unexpected uv version. Start a fresh session.")
    run_stage(
        "uv sync",
        [
            uv,
            "sync",
            "--locked",
            "--python",
            "3.11",
            "--no-dev",
            "--extra",
            "gpu" if pilot_device == "cuda" else "cpu",
            "--extra",
            "models",
            *(["--extra", "evaluation"] if pilot_device else []),
        ],
        env=env,
    )
    run_stage(
        "dependency check",
        [uv, "pip", "check", "--python", root / "venv/bin/python"],
        env=env,
    )


if __name__ == "__main__":
    try:
        setup(Path(sys.argv[1]).resolve(), *sys.argv[2:])
    except (OSError, subprocess.SubprocessError):
        raise SystemExit(
            "Blocked: check Internet, storage and locked Python 3.11 wheel availability."
        ) from None
