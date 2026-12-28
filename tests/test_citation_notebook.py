"""Inspect the inert proposal as data. Do not run notebook cells."""

import ast
import json

from behavior.design import ROOT, digest, encode, plan
from behavior.receipt import STOPS


def test_isolated_proposal():
    path = ROOT / "notebooks/FedRAG_Track_A_Citation_First_Kaggle.ipynb"
    book = json.loads(path.read_bytes())
    cells = book["cells"]
    assert len(cells) == 9 and len({c["id"] for c in cells}) == 9
    assert cells[0]["cell_type"] == "markdown" and "PENDING HUMAN APPROVAL" in "".join(
        cells[0]["source"]
    )
    assert all("attachments" not in c for c in cells)
    assignments = {}
    exchanges = []
    for number, cell in enumerate(cells[1:], 2):
        assert (
            cell["cell_type"] == "code"
            and cell["execution_count"] is None
            and cell["outputs"] == []
        )
        code = "".join(cell["source"])
        assert not any(
            s in code for s in ("track_a.py", "/input/", "base64", "exec(", "eval(")
        )
        for node in ast.parse(code).body:
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                key = node.targets[0].id
                if key.startswith(("ALLOW_", "APPROVE_")) or key in (
                    "RUNTIME",
                    "PLAN",
                    "LIMITS",
                    "ELAPSED_GPU_SECONDS",
                ):
                    assert key not in assignments
                    assignments[key] = ast.literal_eval(node.value)
            if (
                isinstance(node, ast.Expr)
                and isinstance(node.value, ast.Call)
                and ast.unparse(node.value.func) == "exchange"
            ):
                num, flag, phase = node.value.args
                assert ast.literal_eval(num) == number
                exchanges.append((number, ast.unparse(flag), ast.literal_eval(phase)))
    assert exchanges == [
        (i, "ALLOW_" + name.upper(), name)
        for i, name in enumerate(("acquisition", "preflight", "admission", "study"), 5)
    ]
    assert assignments.pop("RUNTIME") == "2683178e2c6240207f4585e23d1742809b404a31"
    assert assignments.pop("PLAN") == digest(encode(plan()))
    assert assignments.pop("LIMITS") == {"preflight": 6, "admission": 2, "study": 80}
    assert assignments.pop("ELAPSED_GPU_SECONDS") is None
    assert set(assignments) == {
        "APPROVE_ALLOCATION",
        "ALLOW_SETUP",
        *(flag for _, flag, _ in exchanges),
    }
    assert all(v is False for v in assignments.values())
    assert " ".join(STOPS) in "".join(cells[4]["source"])
