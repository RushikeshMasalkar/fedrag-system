"""Static reconstruction of the prospective notebook. Never execute its cells."""

import ast
import json

from behavior.design import ROOT, digest, encode
from citation_setup.record import STOPS, plan


def test_prospective_notebook():
    path = ROOT / "notebooks/FedRAG_Track_A_Citation_First_Infra_v2_Kaggle.ipynb"
    cells = json.loads(path.read_bytes())["cells"]
    assert len(cells) == 9 and len({c["id"] for c in cells}) == 9
    assert all(
        not c.get("outputs")
        and c.get("execution_count") is None
        and "attachments" not in c
        for c in cells
    )
    source = [""] + ["".join(c["source"]) for c in cells]
    assert "PENDING HUMAN APPROVAL" in source[1]
    assignments = {}
    for code in source[2:]:
        tree = ast.parse(code)
        for node in tree.body:
            if not isinstance(node, ast.Assign) or not isinstance(
                node.targets[0], ast.Name
            ):
                continue
            key = node.targets[0].id
            if key.startswith(("ALLOW_", "APPROVE_")) or key in (
                "PLAN",
                "RUNTIME",
                "ELAPSED_GPU_SECONDS",
                "LIMITS",
            ):
                assert key not in assignments
                assignments[key] = ast.literal_eval(node.value)
    assert assignments.pop("RUNTIME") == "554f36439b037dab7d2344174c142255247ce75f"
    assert assignments.pop("PLAN") == digest(encode(plan()))
    assert assignments.pop("LIMITS") == {"preflight": 6, "admission": 2, "study": 80}
    assert assignments.pop("ELAPSED_GPU_SECONDS") is None
    assert set(assignments) == {
        "APPROVE_ALLOCATION",
        "ALLOW_SETUP",
        "ALLOW_ACQUISITION",
        "ALLOW_PREFLIGHT",
        "ALLOW_ADMISSION",
        "ALLOW_STUDY",
    }
    assert all(v is False for v in assignments.values())
    setup = source[4]
    assert "enter(4, ALLOW_SETUP)" in setup and "enter(3, ALLOW_SETUP)" in source[3]
    assert (
        "tests/citation_setup/environment.py" in setup
        and "tests/citation_infra.py" in setup
    )
    assert "os.environ" not in setup and "env=ENV" in setup
    assert (
        setup.index("check_plan()\nprint")
        < setup.index("subprocess.Popen(")
        < setup.index("approve setup")
        < setup.index('await_worker("readiness")')
    )
    assert "approve acquisition" not in setup
    assert " ".join(STOPS) in setup
    assert "".join(source).count("subprocess.Popen(") == 1
    for i, stage in enumerate(("acquisition", "preflight", "admission", "study"), 5):
        assert f'exchange({i}, ALLOW_{stage.upper()}, "{stage}")' in source[i]
    assert "verify-current" in source[9] and "3560" in source[9]
    assert "citation-first-infra-v2.zip" in source[2]
    assert "3480" in source[2] and "3600" in setup
    old = ROOT / "notebooks/FedRAG_Track_A_Citation_First_Kaggle.ipynb"
    assert (
        digest(old.read_bytes())
        == "175942341687c50ec03c86948498837890174c8831f89dad7a17511720f0f073"
    )
