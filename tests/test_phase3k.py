import copy
import csv
import io
import json
from zipfile import ZipFile

import pytest
import torch

from fedrag import hotpot_pilot as hp
from fedrag.benchmark import prepared
from fedrag.flower import changed_parameters, parameter_hashes
from fedrag.local import Service
from fedrag.optimization import pairs
from fedrag.paired_retrieval import combine, comparison, verify
from fedrag.pilot import Pilot
from fedrag.pilot_report import read, run
from fedrag.retrieval import Store, checksum


def records(split):
    return [
        dict(
            _id=f"{split}-{j}",
            question=f"Which {split} signal beacon at station {j}?",
            answer="SECRET",
            context=[
                [
                    f"{split}{j}-{i}",
                    [
                        f"{split} signal beacon station {j} item {i} sentinel",
                        f"{split} extra context {i} number {j}",
                    ],
                ]
                for i in range(6)
            ],
            supporting_facts=[[f"{split}{j}-0", 0], [f"{split}{j}-1", 1]],
        )
        for j in range(10)
    ]


@pytest.fixture
def pilot(tmp_path, monkeypatch):
    pins = {}
    (tmp_path / "hotpot").mkdir()
    for split in ("train", "dev"):
        rows = records(split)
        if split == "dev":
            rows[1]["supporting_facts"].append(["absent", 0])
        else:
            rows[0]["question"] = records("dev")[0]["question"]
        f = tmp_path / "hotpot" / (split + ".json")
        f.write_text(json.dumps(rows))
        pins[split] = (f.name, f.stat().st_size, checksum(f))
    monkeypatch.setattr(hp, "ORIGINAL", pins)

    def config(arm):
        c = Pilot.load("configs/pilot/phase3k-" + arm + ".yaml")
        c.root = tmp_path / arm
        c.encoder = "tiny"
        c.last_layers = 0
        c.device = "cpu"
        return c

    return config


def test_isolation(pilot, tmp_path):
    a, b = pilot("frozen"), pilot("fedprox")
    x, y = [prepared(c, tmp_path) for c in (a, b)]
    assert x["audit"] == y["audit"] and x["partition"] == y["partition"]
    details = x["audit"]
    assert details["missing_gold"] == details["excluded"] == 1
    assert details["train_count"] + details["monitor_count"] == 9
    assert details["dev_only"] == 60
    for i in range(5):
        s = Store(b.root / "fit" / str(i), b)
        try:
            assert not s.db.execute(
                "SELECT id FROM docs WHERE raw LIKE '%dev%'"
            ).fetchall()
            for p in pairs(s, b, 42):
                assert all("train" in text for text in p.positives + p.negatives)
                assert len(p.negatives) == 2
            for name in ("valid", "train"):
                t = (s.path / (name + ".json")).read_text()
                assert "SECRET" not in t and "dev" not in t
        finally:
            s.db.close()
    (tmp_path / "hotpot/train.json").write_text("[]")
    with pytest.raises(ValueError, match="checksum"):
        prepared(b, tmp_path)


def test_schema_and_spans(pilot):
    c = pilot("fedprox")
    rows = records("train")
    rows[0]["context"][0][1][0] = "huge " * 300
    rows[2]["context"].append(rows[0]["context"][0])
    _, _, info = hp.parse(rows, c)
    assert info["unaligned_support"] == info["duplicate_titles"] == 1
    rows[1]["supporting_facts"][0][1] = 8
    with pytest.raises(ValueError, match="supporting fact"):
        hp.parse(rows, c)
    rows[1]["supporting_facts"][0][1] = 0
    rows[2]["_id"] = rows[0]["_id"]
    with pytest.raises(ValueError, match="duplicate question"):
        hp.parse(rows, c)


def test_parquet(tmp_path):
    import pyarrow as pa
    import pyarrow.parquet as pq

    rows = records("train")
    raw = [
        dict(
            id=r["_id"],
            question=r["question"],
            answer=r["answer"],
            context=dict(
                title=[x[0] for x in r["context"]],
                sentences=[x[1] for x in r["context"]],
            ),
            supporting_facts=dict(
                title=[x[0] for x in r["supporting_facts"]],
                sent_id=[x[1] for x in r["supporting_facts"]],
            ),
        )
        for r in rows
    ]
    file = tmp_path / "test.parquet"
    pq.write_table(pa.Table.from_pylist(raw + raw), file)
    assert json.loads(json.dumps(hp.prefix(file))) == rows


def test_no_update():
    e = torch.nn.Linear(3, 3)
    before = parameter_hashes(e)
    with pytest.raises(ValueError, match="zero update"):
        changed_parameters(e, before)
    e.requires_grad_(False)
    e.weight.add_(1)
    with pytest.raises(ValueError, match="frozen"):
        changed_parameters(e, before)


def test_paired_end_to_end(pilot, tmp_path, monkeypatch):
    a, b = pilot("frozen"), pilot("fedprox")
    frozen = run(a, tmp_path, tmp_path)
    left = read(frozen)
    assert left["status"] == "complete", left.get("error_type")
    original = Service.respond

    def outage(self, i, s, q, *args):
        if i == 2 and q.id == "q0":
            raise RuntimeError("PRIVATE")
        return original(self, i, s, q, *args)

    monkeypatch.setattr(Service, "respond", outage)
    partial = run(b, tmp_path, tmp_path)
    right = read(partial)
    assert right["status"] == "partial", right.get("error_type")
    assert right["summary"]["completion"]["numerator"] == 9
    data = comparison(left, right)
    study = json.loads(data["study.json"])
    assert study["common"] == 9 and study["paired"][0]["recall5"]["denominator"] == 19
    rows = list(csv.DictReader(io.StringIO(data["paired.csv"].decode())))
    assert rows[0]["delta_recall10"] == "" and len(rows) == 10
    for key in ("held", "partition"):
        with pytest.raises(ValueError, match="unmatched"):
            comparison(left, dict(right, **{key: "changed"}))
    stale = copy.deepcopy(right)
    stale["indexes"][0]["model"] = "old"
    with pytest.raises(ValueError, match="stale"):
        comparison(left, stale)
    monkeypatch.setattr(Service, "respond", original)
    final = run(b, tmp_path, tmp_path)
    result = read(final)
    assert result["reused_rounds"] == 2 and result["status"] == "complete"
    assert result["summary"]["fact_recall"]["denominator"] == 21
    dest = tmp_path / "combined.zip"
    assert combine(frozen, final, dest)["common"] == 10
    with ZipFile(final) as z:
        for name in z.namelist():
            assert not any(
                k in z.read(name)
                for k in (b"sentinel", b"SECRET", b"PRIVATE", b"station")
            )
    with ZipFile(dest) as z:
        members = {n: z.read(n) for n in z.namelist()}
    with ZipFile(dest, "w") as z:
        for n, v in members.items():
            z.writestr(n, v + b"!" if n == "paired.csv" else v)
    with pytest.raises(ValueError, match="checksum"):
        verify(dest)
    with ZipFile(dest, "a") as z:
        z.writestr("extra", "")
    with pytest.raises(ValueError, match="membership"):
        verify(dest)


def test_launcher(pilot, tmp_path, monkeypatch):
    """Execute the approval gates, CLI, tiny arms, reuse and verified links offline."""
    import subprocess
    import sys
    from contextlib import redirect_stdout
    from pathlib import Path
    from types import SimpleNamespace

    from fedrag.benchmark import plan

    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import clean_pilot
    import phase3k

    links = []
    monkeypatch.setitem(
        sys.modules, "IPython.display", SimpleNamespace(HTML=str, display=links.append)
    )
    cells = json.loads(
        Path("notebooks/FedRAG_Phase3K_Hotpot_Kaggle.ipynb").read_text()
    )["cells"]
    code = {}
    for i, cell in enumerate(cells[1:], 2):
        assert cell["execution_count"] is None and not cell["outputs"]
        code[i] = "".join(cell["source"])
        compile(code[i], str(i), "exec")
    env: dict = {}
    for device in ("cuda", "cpu"):
        exec(code[2].replace('DEVICE = "cuda"', f'DEVICE = "{device}"'), env)
        for arm, pin in env["PINS"].items():
            c = Pilot.load("configs/pilot/phase3k-" + arm + ".yaml")
            c.device = device
            assert plan(c)["config"] == pin
    with pytest.raises(RuntimeError, match="ALLOW_SETUP"):
        exec(code[3], env)
    with pytest.raises(RuntimeError, match="APPROVE_BOTH"):
        exec(code[4], env)

    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "configs").symlink_to(Path("configs").resolve())
    (repo / "uv.lock").symlink_to(Path("uv.lock").resolve())
    (repo / "data").mkdir()
    (repo / "data/raw").symlink_to(tmp_path)
    env.update(SESSION_KEY=(env["REF"], "cpu", ""), ROOT=tmp_path)
    original = subprocess.run

    def simulate(args, **kwargs):
        if args[0] == "git":
            return SimpleNamespace(
                stdout=env["REF"] if args[1] == "rev-parse" else "", returncode=0
            )
        if len(args) < 2 or args[1] not in (
            "scripts/setup_kaggle.py",
            "scripts/phase3k.py",
            "scripts/clean_pilot.py",
        ):
            return original(args, **kwargs)
        if args[1] == "scripts/setup_kaggle.py":
            assert args[-1] == "cpu"
            return SimpleNamespace(stdout="", returncode=0)
        if args[1] == "scripts/phase3k.py" and args[2] != "combine":
            return SimpleNamespace(
                stdout=json.dumps(dict(device="cpu", model_hashes={})), returncode=0
            )
        buf = io.StringIO()
        with redirect_stdout(buf), monkeypatch.context() as m:
            m.setattr(sys, "argv", list(map(str, args[1:])))
            m.setattr(clean_pilot.platform, "release", lambda: "fixture")
            (clean_pilot if args[1] == "scripts/clean_pilot.py" else phase3k).main()
        return SimpleNamespace(stdout=buf.getvalue(), returncode=0)

    monkeypatch.chdir(repo)
    monkeypatch.setattr(subprocess, "run", simulate)
    exec(code[3].replace("ALLOW_SETUP = False", "ALLOW_SETUP = True"), env)
    env["OUT"] = tmp_path / "out"
    for arm, file in env["CONFIG"].items():
        c = pilot(arm)
        file.write_text(c.model_dump_json())
        env["PINS"][arm] = c.signature()
    env["REVIEW"] = env["plans"]()
    details = prepared(pilot("frozen"), tmp_path)["audit"]
    env["EXPECTED"] = (
        details["train"]["ids"],
        details["dev"]["ids"],
        details["assignment"],
    )
    exec(
        code[4].replace(
            "APPROVE_BOTH_AND_DATA = False", "APPROVE_BOTH_AND_DATA = True"
        ),
        env,
    )
    for i in (5, 6, 7, 6):
        exec(code[i], env)
    assert len(links) == 4 and links[1] == links[3]
    assert verify(env["COMBINED"])["common"] == 10
    assert len(list(env["OUT"].glob("fedprox/*.zip"))) == 1
