"""Check the historical notebook without executing cells or obtaining any assets."""

import ast
import base64
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks/FedRAG_Track_A_Arch_B_v4_Kaggle.ipynb"
BASE = "f01dfd4304804ea5d6ff848e7aff742c9ab144ab"
BOOK = "351f0f83d5b39327eadefd303bba7de5300562fec6858ad533356274f635f0fe"
PATCH = "8e3319c501fc4a2c67fb1f92085f01fbd6a0f4118be846393da59b661e3559db"
SOURCE = "429cd869df14b8b294439250373e0a9b8a2f91ae4a12a0792f505a904aecb5ba"
SPEC = "295a94007865b68520f2a13a7c574d69e23e435f8eb3564d060100536adf004c"


def patch_bytes(book: bytes) -> bytes:
    if hashlib.sha256(book).hexdigest() != BOOK:
        raise ValueError("unexpected historical notebook")
    constants = {}
    for cell in json.loads(book)["cells"]:
        if (
            cell.get("outputs")
            or cell.get("attachments")
            or cell.get("execution_count")
        ):
            raise ValueError("notebook state")
        if cell["cell_type"] != "code":
            continue
        tree = ast.parse("".join(cell["source"]))
        for node in tree.body:
            if (
                isinstance(node, ast.Assign)
                and isinstance(node.targets[0], ast.Name)
                and isinstance(node.value, ast.Constant)
            ):
                constants[node.targets[0].id] = node.value.value
    switches = [v for v in constants.values() if isinstance(v, bool)]
    if switches != [False] * 7 or constants["REF"] != BASE:
        raise ValueError("execution defaults or base changed")
    encoded = constants["PATCH_B64"]
    if not isinstance(encoded, str):
        raise ValueError("expected encoded patch")
    patch = zlib.decompress(base64.b64decode(encoded, validate=True))
    if hashlib.sha256(patch).hexdigest() != PATCH or constants["PATCH_SHA"] != PATCH:
        raise ValueError("embedded patch mismatch")
    return patch


def reconstruct():
    patch = patch_bytes(NOTEBOOK.read_bytes())
    env = dict(
        os.environ,
        GIT_NO_LAZY_FETCH="1",
        GIT_ALLOW_PROTOCOL="",
        PYTHONPATH="src",
        HF_HUB_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
    )

    def plan(root):
        return subprocess.check_output(
            [sys.executable, "scripts/track_a.py", "plan", "--arch-b"],
            cwd=root,
            env=env,
        )

    with tempfile.TemporaryDirectory() as tmp:
        base = subprocess.check_output(["git", "archive", BASE], cwd=ROOT, env=env)
        with tarfile.open(fileobj=io.BytesIO(base)) as archive:
            archive.extractall(tmp, filter="data")
        for options in (["--check"], []):
            subprocess.run(
                ["git", "apply", *options, "-"],
                cwd=tmp,
                env=env,
                input=patch,
                check=True,
            )
        original = plan(tmp)
    data = json.loads(original)
    if (
        data["source"] != SOURCE
        or data["fingerprint"] != SPEC
        or data["version"] != "track-a.arch-b.v4"
    ):
        raise ValueError("historical identity drift")
    if original != plan(ROOT):
        raise ValueError("current V4 plan differs from notebook")
    print(
        "V4 notebook, disabled switches, patch, source and complete planner bytes verified"
    )


if __name__ == "__main__":
    reconstruct()
