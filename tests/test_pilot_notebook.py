"""Exercise both notebook configuration paths without setup or external access."""

import json
import sys
from pathlib import Path

import pytest
import yaml

from fedrag.benchmark import plan
from fedrag.data import prepare
from fedrag.pilot import Pilot


@pytest.mark.parametrize("profile", ["smoke", "wiki"])
def test_pinned_workload(profile, tmp_path, monkeypatch):
    cells = json.loads(
        Path("notebooks/FedRAG_Clean_Pilot_v1_Kaggle.ipynb").read_text()
    )["cells"]

    def code(i):
        cell = cells[i - 1]
        assert cell["execution_count"] is None and not cell["outputs"]
        return "".join(cell["source"])

    env: dict = {}
    exec(
        code(2)
        .replace('PROFILE = "smoke"', f'PROFILE = "{profile}"')
        .replace('WIKI_PARTITION = ""', 'WIKI_PARTITION = "' + "a" * 64 + '"'),
        env,
    )
    assert (
        env["REF"] == "eec19dc6d53e2cad34a2ed0b09f5946010f7d628"
        and not env["ALLOW_RUN"]
    )
    with pytest.raises(RuntimeError, match="opt in"):
        exec(code(3), env)
    c = Pilot.model_validate(
        yaml.safe_load(Path(f"configs/pilot/{profile}.yaml").read_text())
    )
    expected = plan(c)

    def command(args, **kwargs):
        assert args == [
            sys.executable,
            "scripts/clean_pilot.py",
            "plan",
            "-c",
            f"configs/pilot/{profile}.yaml",
        ]
        return json.dumps(expected)

    monkeypatch.setattr(env["subprocess"], "check_output", command)
    env.update(PYTHON=sys.executable, ENV={})
    exec(code(4), env)
    assert env["reviewed"] == expected
    approval = env["command"]("run")
    assert approval[approval.index("--approve") + 1] == expected["config"]
    if profile == "smoke":
        c.root = tmp_path / "smoke"
        assert prepare(c)["partition"] == env["EXPECTED"]
    compile(code(5), "pilot", "exec")
