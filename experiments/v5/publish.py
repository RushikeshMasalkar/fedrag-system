"""Rebuild or audit the V5 notebook without running any cells."""

import ast
import base64
import json
import sys
import tempfile
import zlib
from pathlib import Path

import build

RUNTIME = "8222533b0a857936572ac9afa2546dc83850ba76"
BOOK = build.ROOT / "notebooks/FedRAG_Track_A_Arch_B_v5_Kaggle.ipynb"
SWITCHES = {
    "APPROVE_ADDITIONAL_BUDGET",
    "APPROVE_DIAGNOSTICS",
    "ALLOW_SETUP",
    "APPROVE_DEVELOPMENT",
    "APPROVE_PUBLIC_DATA",
    "APPROVE_PINNED_MODELS",
    "RUN_DEVELOPMENT",
}


def encode(data):
    return base64.b64encode(zlib.compress(data, 9)).decode("ascii")


def notebook(plan, patch, probe):
    template = (build.HERE / "cells.py.in").read_text()
    for name, value in dict(
        RUNTIME=RUNTIME,
        REF=build.BASE,
        PLAN=repr(plan),
        PATCH_SHA=build.sha(patch),
        PATCH=encode(patch),
        PROBE_SHA=build.sha(probe),
        PROBE=encode(probe),
    ).items():
        template = template.replace("@" + name + "@", value)
    cells = []
    for n, block in enumerate(template.split("# %%\n"), 1):
        cell: dict = dict(
            id=f"fedrag-v5-{n}",
            cell_type="markdown",
            metadata={},
            source=block.rstrip().splitlines(True),
        )
        if n > 1:
            cell.update(cell_type="code", outputs=[], execution_count=None)
        cells.append(cell)
    metadata = dict(
        kernelspec=dict(display_name="Python 3", language="python", name="python3")
    )
    return (
        json.dumps(
            dict(cells=cells, metadata=metadata, nbformat=4, nbformat_minor=5),
            ensure_ascii=False,
            indent=1,
        )
        + "\n"
    ).encode()


def audit(data):
    book = json.loads(data)
    constants: dict = {}
    if len(book["cells"]) != 8:
        raise ValueError("cell count")
    for cell in book["cells"][1:]:
        if (
            cell["outputs"]
            or cell["execution_count"] is not None
            or cell.get("attachments")
        ):
            raise ValueError("stateful notebook")
        source = "".join(cell["source"])
        compile(source, "V5", "exec")
        for node in ast.parse(source).body:
            if (
                isinstance(node, ast.Assign)
                and isinstance(node.targets[0], ast.Name)
                and isinstance(node.value, ast.Constant)
            ):
                name = node.targets[0].id
                if name in constants:
                    raise ValueError("duplicate control")
                constants[name] = node.value.value
    if (
        {k for k, v in constants.items() if type(v) is bool} != SWITCHES
        or any(constants[k] is not False for k in SWITCHES)
        or constants["REF"] != build.BASE
        or constants["RUNTIME"] != RUNTIME
    ):
        raise ValueError("approval or release drift")

    def unpack(name):
        payload = zlib.decompress(
            base64.b64decode(constants[name + "_B64"], validate=True)
        )
        if build.sha(payload) != constants[name + "_SHA"]:
            raise ValueError("payload mismatch")
        return payload

    return constants["PLAN_BYTES"], unpack("PATCH"), unpack("PROBE")


def main(write):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        plan, patch = build.assemble(root)
        probe = (root / "tests/citation_device.py").read_bytes()
        expected = notebook(plan, patch, probe)
        for name in ("build.py", "integration.patch", "worker.py", "literal.py"):
            pinned = build.call(
                build.ROOT, "git", "show", RUNTIME + ":experiments/v5/" + name
            )
            if pinned != (build.HERE / name).read_bytes():
                raise ValueError("runtime pin")
    if write:
        BOOK.write_bytes(expected)
    data = BOOK.read_bytes()
    actual, bundle, device = audit(data)
    if data != expected or (actual, bundle, device) != (plan, patch, probe):
        raise ValueError("reproduction mismatch")
    # Apply only bytes decoded from the published notebook to a second clean archive.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        build.restore(root)
        build.call(root, "git", "init", "-q")
        build.call(root, "git", "add", "-f", "src", "scripts")
        build.apply(root, bundle, "--index")
        if (
            build.plan(root) != actual
            or (root / "V5-PLAN.json").read_bytes() != actual
            or (root / "src/fedrag/v5_device.py").read_bytes() != device
        ):
            raise ValueError("reconstructed plan or probe")
    print(actual.decode().strip())
    print("Verified all seven disabled switches, embedded patch and reconstructed plan")
    print("Patch", build.sha(bundle))
    print("Notebook", build.sha(data))


if __name__ == "__main__":
    main(sys.argv[1:] == ["--write"])
