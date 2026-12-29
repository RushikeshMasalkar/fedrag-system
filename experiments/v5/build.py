"""Assemble the isolated V5 runtime without editing the historical planner tree."""

import hashlib
import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = "ebbecc5504b1c592ae7e7ecfc7ee92488eb38117"
ENV = dict(
    os.environ,
    GIT_NO_LAZY_FETCH="1",
    GIT_ALLOW_PROTOCOL="",
    PYTHONPATH="src",
    HF_HUB_OFFLINE="1",
    TRANSFORMERS_OFFLINE="1",
    GIT_CONFIG_GLOBAL=os.devnull,
    GIT_CONFIG_NOSYSTEM="1",
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def call(folder, *args, data=None):
    return subprocess.run(
        args, env=ENV, cwd=folder, input=data, check=True, stdout=subprocess.PIPE
    ).stdout


def restore(folder):
    data = call(ROOT, "git", "archive", BASE)
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        archive.extractall(folder, filter="data")


def apply(folder, patch, *options):
    for check in (["--check"], []):
        call(
            folder,
            "git",
            "apply",
            "--whitespace=error",
            *options,
            *check,
            "-",
            data=patch,
        )


def plan(folder):
    return call(folder, sys.executable, "scripts/track_a.py", "plan", "--arch-b")


def assemble(folder):
    restore(folder)
    call(folder, "git", "init", "-q")
    call(folder, "git", "add", "-f", "src", "scripts")
    package = folder / "src/fedrag"
    # Preserve the files checked by the I6 manifest, including the V4 GPU helper.
    shutil.copyfile(package / "kaggle.py", package / "v5_kaggle.py")
    apply(folder, (HERE / "integration.patch").read_bytes(), "--unidiff-zero")
    shutil.copyfile(folder / "tests/citation_device.py", package / "v5_device.py")
    shutil.copyfile(HERE / "literal.py", package / "track_a/literal.py")
    shutil.copyfile(HERE / "worker.py", folder / "scripts/v5.py")
    result = plan(folder)
    (folder / "V5-PLAN.json").write_bytes(result)
    call(
        folder,
        "git",
        "add",
        "-N",
        "-f",
        "V5-PLAN.json",
        "scripts/v5.py",
        "src/fedrag/v5_device.py",
        "src/fedrag/v5_kaggle.py",
        "src/fedrag/track_a/literal.py",
    )
    call(folder, "git", "diff", "--check")
    patch = call(
        folder,
        "git",
        "diff",
        "--no-color",
        "--no-ext-diff",
        "--no-renames",
        "--full-index",
        "--binary",
    )
    return result, patch


def tests(folder):
    shutil.copyfile(
        ROOT / "tests/test_generation_grounding.py",
        folder / "tests/test_generation_grounding.py",
    )
    shutil.copyfile(HERE / "checks.py", folder / "tests/test_v5.py")
    subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "tests/test_v5.py", "--tb=short"],
        cwd=folder,
        env=ENV,
        check=True,
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        result, patch = assemble(folder)
        print(result.decode().strip())
        print("Embedded patch SHA-256", sha(patch))
        if sys.argv[1:] == ["test"]:
            tests(folder)
        elif sys.argv[1:] not in ([], ["plan"]):
            raise SystemExit("expected plan or test")
