import csv
import io
import json
import sys
import zipfile
from pathlib import Path

import pytest
from test_phase3i import offline_cli

from fedrag import heldout as j
from fedrag.study import Study, contracts, design


def test_scores():
    r = dict(
        answered=True,
        answerable=True,
        em=True,
        expected_conflict=True,
        expected_support=3,
        expected_dissent=2,
        threshold=2,
        policy="majority",
        supported_votes=3,
        voters=5,
    )
    assert j.score(r) == dict(
        factual_exact_match=True,
        selective_accuracy=True,
        fixed_strict_policy_compliance=False,
        policy_specific_compliance=True,
        answer_coverage=True,
        unsupported_global_acceptance=False,
        unsupported_conditional=False,
    )
    s = j.score(dict(r, answerable=False, supported_votes=0))
    assert (
        s["factual_exact_match"] is None
        and not s["selective_accuracy"]
        and s["unsupported_conditional"]
    )
    s = j.score(dict(r, answered=False))
    assert (
        s["unsupported_conditional"] is s["selective_accuracy"] is None
        and s["fixed_strict_policy_compliance"]
    )
    a = {i: dict(scenario=str(i), variant=0, m=False) for i in range(12)}
    b = {i: dict(a[i], m=True) for i in range(10)}
    p = j.paired_stats(a, b, "m")
    assert p["low95"] == p["high95"] == 1 and p["n"] == 10 and p["exact_p"] == 2 / 1024
    assert j.paired_stats({}, b, "m")["difference"] is None


def test_freeze(tmp_path):
    plans, groups, b = design("heldout", tmp_path, list(j.J_SOURCE), True, False)
    assert (
        len(groups) == 16
        and sum(len(g.queries) for g in groups if g.scenario == "S12") == 10
    )
    old, _, _ = design(
        "pilot", tmp_path / "old", [f"I{i}" for i in range(8)], True, False
    )
    assert contracts(plans)["J2"] == contracts(old)["I6"]
    assert plans["J2"].model_dump(exclude={"seeds", "profile", "per_category"}) == old[
        "I6"
    ].model_dump(exclude={"seeds", "profile", "per_category"})
    with pytest.raises(ValueError):
        j.audit(groups, groups)
    path = tmp_path / "bad"
    path.write_text(
        Path("configs/baselines/i6_clean_v1.yaml")
        .read_text()
        .replace(j.FREEZE, "wrong")
    )
    with pytest.raises(ValueError):
        j.freeze(plans, path)
    with pytest.raises(ValueError):
        Study(plans, groups, tmp_path / "ck", "good")
        Study(plans, groups, tmp_path / "ck", "bad")


@pytest.mark.parametrize("fault", ["", "copy"])
def test_heldout(tmp_path, monkeypatch, fault):
    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import register_experiment as registry
    import run_scenario_evaluation as cli

    monkeypatch.setenv("FEDRAG_WORK", str(tmp_path / "work"))
    monkeypatch.setenv("FEDRAG_SESSION", str(tmp_path / "session"))
    cells = json.loads(
        Path("notebooks/FedRAG_Phase3J_Heldout_Kaggle.ipynb").read_text()
    )["cells"]

    def source(i):
        return "".join(cells[i]["source"])

    for i, c in enumerate(cells):
        if c["cell_type"] == "code":
            compile(source(i), "book", "exec")
            assert not c["outputs"] and c["execution_count"] is None
    s = source(1)
    for key in (
        "CONFIRM_SYNTHETIC_ONLY",
        "CONFIRM_FROZEN_BASELINE",
        "ALLOW_HELDOUT_RUN",
    ):
        with pytest.raises(RuntimeError):
            exec(s, {})
        s = s.replace(key + " = False", key + " = True")
    env = dict(python=sys.executable)
    exec(s, env)
    args = cli.parse(env["build_evaluation_args"]("run", "report", "progress")[2:])
    args.allow_heldout = False
    with pytest.raises(cli.kg.Blocked):
        cli.execute(args, tmp_path, {})
    execute, calls, _ = offline_cli(tmp_path, monkeypatch, env, fault)
    plan = execute("plan", "plan")["budget"]
    exec(
        source(5)[
            source(5).index("def check_workload") : source(5).index(
                'plan = evaluation("plan")'
            )
        ],
        env,
    )
    env["check_workload"](plan)
    if fault:
        save = j.snapshot

        def interrupt(*args):
            save(*args)
            raise KeyboardInterrupt

        monkeypatch.setattr(j, "snapshot", interrupt)
        assert execute("paused")["status"] == "interrupted"
        assert len(calls) == 100
        monkeypatch.setattr(j, "snapshot", save)
        env.update(
            CACHE=tmp_path / "restart/cache",
            RESUME_FROM=env["OUTPUT"] / "paused-progress-40.zip",
        )
    meta = execute("mock")
    assert meta["status"] == ("partial" if fault else "completed"), meta["phase"]
    assert len(calls) == 780
    env.update(run=meta, display=lambda *_: None, FileLink=str)
    exec(source(13).split("# 22")[1].split("\n", 1)[1], env)
    archive = env["archive"]
    assert registry.read_sanitized_archive(archive)["accounting"]["calls"] == 780
    assert registry.register(archive, tmp_path, True).startswith("Registered")
    with zipfile.ZipFile(archive) as z:

        def table(k):
            return list(
                csv.DictReader(io.StringIO(z.read(k + "_metrics.csv").decode()))
            )

        r = table("resource")[0]
        assert int(r["decisions"]) == (951 if fault else 960)
        assert int(r["original_routes"]) == int(r["derived_routes"]) == 800
        assert int(r["unique_failures"]) == bool(fault) and int(
            r["inherited_failures"]
        ) == 2 * bool(fault)
        assert len(table("outcome")) == 12 and table("paired")
    env.update(
        CACHE=tmp_path / "new/cache",
        RESUME_FROM=env["OUTPUT"] / "mock-progress-320.zip",
    )
    assert execute("again")["resumed"] == 320 and len(calls) == 780


def test_partial_link_lexical_limit():
    from fedrag.grounding import verified
    from fedrag.schema import Packet

    h = "a" * 32
    pkt = Packet(
        client_id=1,
        query_id="route",
        model_version="endpoint",
        claims=[dict(key="answer", value="hub", sources=[h])],
    )
    assert verified(
        "What destination does transfer T73 reach?",
        pkt,
        [dict(handle=h, text="Transfer T73 connects through a hub.")],
    )
    assert not j.score(
        dict(
            answered=False,
            answerable=True,
            em=False,
            expected_conflict=False,
            expected_support=0,
            expected_dissent=0,
            threshold=2,
            policy="strict",
            supported_votes=0,
            voters=1,
        )
    )["unsupported_global_acceptance"]
