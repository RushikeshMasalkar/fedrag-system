"""Construct the private worker environment before exec. No ambient credentials."""

from pathlib import Path

# Container runtime mounts, never notebook storage, toolkit stubs or arbitrary
# inherited loader entries. The dynamic loader retains its system defaults.
DRIVER_DIRS = ("/usr/local/nvidia/lib64", "/usr/local/nvidia/lib")
BIN_DIRS = ("/usr/local/nvidia/bin", "/usr/local/bin", "/usr/bin", "/bin")


def trusted(path: str) -> bool:
    p = Path(path)
    try:
        if not p.is_absolute() or not p.is_dir() or p.resolve(strict=True) != p:
            return False
        for item in (p, *p.parents):
            info = item.stat()
            if info.st_uid or info.st_mode & 0o022:
                return False
        return True
    except (OSError, RuntimeError):
        return False


def worker_env(root: Path) -> dict[str, str]:
    env = dict(
        PATH=":".join(d for d in BIN_DIRS if trusted(d)),
        HOME=str(root),
        TMPDIR=str(root),
        PYTHONPATH=str(root / "repo/src"),
        CUDA_VISIBLE_DEVICES="0",
        OMP_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
        GIT_TERMINAL_PROMPT="0",
        FLWR_TELEMETRY_ENABLED="0",
        HF_HUB_DISABLE_TELEMETRY="1",
        HF_HUB_OFFLINE="1",
        HF_HUB_DISABLE_IMPLICIT_TOKEN="1",
        PYTHONNOUSERSITE="1",
        UV_NO_PROGRESS="1",
    )
    if not env["PATH"]:
        raise RuntimeError("No trusted system executable directory")
    libraries = [d for d in DRIVER_DIRS if trusted(d)]
    if libraries:
        env["LD_LIBRARY_PATH"] = ":".join(libraries)
    return env
