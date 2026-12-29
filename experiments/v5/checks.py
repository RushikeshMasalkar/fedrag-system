"""Only run in the reconstructed V5 checkout."""

from copy import deepcopy
from importlib import import_module
from pathlib import Path
from zipfile import ZipFile

import pytest
from test_generation_grounding import encode, gg, mock_study, output, records
from test_generation_grounding import store as store

from fedrag.retrieval import checksum
from fedrag.track_a import arch_b, receipt, seal

literal = import_module("fedrag.track_a.literal")


@pytest.mark.parametrize("scenario", ["fail", "pass", "interrupted"])
def test_integrated(tmp_path, monkeypatch, scenario):
    mock_study(tmp_path, monkeypatch, scenario, candidate=True)
    archive = tmp_path / "mock" / arch_b.OUT
    import track_a as runner

    spec = runner.specification(arch_b=True)
    state = receipt.read(archive, checksum(archive), expected=spec)
    with pytest.raises(ValueError, match="planner"):
        receipt.read(archive, checksum(archive), expected=spec | {"source": "changed"})
    with pytest.raises(ValueError, match="merge"):
        receipt.merge([{"candidate": {"spec": {"version": arch_b.VERSION}}}, state])
    for field in ("jobs", "sessions"):
        bad = deepcopy(state)
        next(iter(bad[field].values()))["raw"] = "fixture"
        with pytest.raises(ValueError):
            receipt.validate(bad)
    bad = deepcopy(state)
    bad["candidate"]["weights"]["model.safetensors"] = "f" * 64
    bad["identity"] = seal(bad["candidate"])
    with pytest.raises(ValueError):
        receipt.validate(bad)
    for k in literal.PINS:
        bad = deepcopy(state)
        bad["candidate"]["spec"]["amendment"][k] = "changed"
        bad["identity"] = seal(bad["candidate"])
        with pytest.raises(ValueError):
            receipt.validate(bad)
    # A correct outer hash cannot excuse a modified report or a foreign member.
    with ZipFile(archive, "a") as z:
        z.writestr("extra.txt", "fixture")
    with pytest.raises(ValueError):
        receipt.read(archive, checksum(archive))


def test_order_and_witness(store):
    for n in range(1, 6):
        assert encode(literal.schema(n)) == encode(gg.schema(n))
    for text, value, reason in [
        ("−.75 kg", ".75 kg", "invalid_literal"),
        ("2019", "19", "invalid_literal"),
        ("Rell Rell", "Rell", "ambiguous_literal"),
        ("Cafe\u0301", "Cafe", "invalid_literal"),
        ("12.4", "12", "invalid_literal"),
        ("Annette", "Ann", "invalid_literal"),
    ]:
        with pytest.raises(literal.Rejection, match=reason):
            literal.witness(text, value)
    rows = records(store, "A by Yan.", "A by Jo.", "A by Milo.", "A by Jo Rell.")
    sent = literal.snapshot(rows)

    def read(raw):
        return literal.adapt(raw, store, rows, sent)

    good = encode(output("Jo Rell", "P4"))
    assert read(good) == output("Jo Rell", "P4", control=True)
    assert read(encode(output())) == output()
    for raw, reason in [
        (good.replace("P4", "P5"), "invalid_binding"),
        (good.replace("P4", "P3"), "invalid_literal"),
        ("{", "schema"),
        (good.replace('"passage"', '"key":"answer","passage"'), "schema"),
        (
            good.replace(
                '"passage":"P4","literal_span":"Jo Rell"',
                '"literal_span":"Jo Rell","passage":"P4"',
            ),
            "schema",
        ),
    ]:
        with pytest.raises(literal.Rejection, match=reason):
            read(raw)
    rows.reverse()
    with pytest.raises(literal.Rejection, match="invalid_binding"):
        read(good)
    rows.reverse()
    for key in ("handle", "doc", "idx", "model", "text"):
        changed = rows[:-1] + [rows[-1] | {key: "stale"}]
        with pytest.raises(literal.Rejection):
            literal.adapt(good, store, changed, literal.snapshot(changed))
    duplicate = rows[:1] * 2
    with pytest.raises(literal.Rejection):
        literal.adapt(good, store, duplicate, literal.snapshot(duplicate))


def test_phase_gates(tmp_path, monkeypatch):
    import time

    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    worker = import_module("v5")
    spec = worker.runner.specification(arch_b=True)
    config = dict(
        mode="development",
        distribution="both",
        seeds=[42],
        max_calls=200,
        source=spec["source"],
        fingerprint=seal(spec),
        started=time.monotonic(),
        additional_budget_approved=True,
        approve_diagnostics=True,
        setup_ok=True,
    )
    denied: list[dict] = [
        {"started": time.monotonic() - 3601},
        {"mode": "evaluation"},
        {"max_calls": 201},
        {"seeds": [42.0]},
        {"approve_diagnostics": False},
        {"additional_budget_approved": False},
        {"cache": "foreign"},
    ]
    for delta in denied:
        with pytest.raises(ValueError):
            worker.authorize_phase(tmp_path, "ready", config | delta, spec, "device")
    for phase in worker.PHASES:
        if phase == "acquire":
            config.update(development_ok=True, data_ok=True, models_ok=True)
        if phase == "study":
            with pytest.raises(KeyError):
                worker.authorize_phase(tmp_path, phase, config, spec, "device")
            config.update(run_ok=True)
        if phase != "ready":
            with pytest.raises(ValueError):
                worker.authorize_phase(tmp_path, phase, config, spec, "foreign")
        ticket = worker.authorize_phase(tmp_path, phase, config, spec, "device")
        with pytest.raises(FileExistsError):
            worker.authorize_phase(tmp_path, phase, config, spec, "device")
        (tmp_path / phase).write_text(ticket)


def test_sticky_identity_loss(monkeypatch):
    import threading

    kg = import_module("fedrag.v5_kaggle")
    probe = import_module("fedrag.v5_device")
    uid = "GPU-01234567-1234-1234-1234-123456789abc"
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "0")
    monkeypatch.setattr(kg, "_telemetry", None)
    monkeypatch.setattr(kg, "_telemetry_failed", threading.Event())
    kg.bind_device(uid)

    def missing(*args):
        raise probe.DiscoveryError("missing")

    monkeypatch.setattr(probe, "smi", missing)
    monkeypatch.setattr(
        probe, "nvml", lambda: probe.card(uid, "Tesla T4", "7.5", 7168, 0, 15000, 0)
    )
    assert kg.gpu()["uuid"] == uid
    with pytest.raises(kg.Blocked):
        kg.gpu(uid[:-1] + "d")
    with pytest.raises(kg.Blocked):
        kg.gpu(uid)


def test_child_before_acquisition(tmp_path, monkeypatch, capsys):
    import io
    import sys
    import time

    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    worker = import_module("v5")
    spec = worker.runner.specification(arch_b=True)
    config = dict(
        mode="development",
        distribution="both",
        seeds=[42],
        max_calls=200,
        source=spec["source"],
        fingerprint=seal(spec),
        started=time.monotonic(),
        additional_budget_approved=True,
        approve_diagnostics=True,
        setup_ok=True,
    )
    actions = []
    monkeypatch.setattr(worker, "WORK", tmp_path)
    monkeypatch.setattr(worker.signal, "signal", lambda *_: None)
    monkeypatch.setattr(worker.signal, "setitimer", lambda *_: None)
    monkeypatch.setattr(worker.kg, "bind_device", lambda *_: None)
    monkeypatch.setattr(worker.kg, "resources", lambda _, disk: actions.append(disk))
    monkeypatch.setattr(worker.runner, "acquire", lambda *_: actions.append("acquired"))
    monkeypatch.setattr(worker.runner, "specification", lambda **_: spec)
    monkeypatch.setenv("V5_GPU_UUID", "fixture")
    monkeypatch.setenv("HF_HUB_OFFLINE", "0")
    monkeypatch.setenv("TRANSFORMERS_OFFLINE", "0")
    import tempfile

    for answer in ("", "ACQUIRE\n"):
        actions.clear()
        with tempfile.TemporaryDirectory(
            prefix="fedrag-track-a-v5-", dir="/tmp"
        ) as folder:
            root = Path(folder)
            (root / "repo").mkdir()
            ticket = worker.authorize_phase(root, "ready", config, spec, "fixture")
            (root / "ready").write_text(ticket)
            request = config | dict(development_ok=True, data_ok=True, models_ok=True)
            (root / "request.json").write_bytes(worker.runner.encode(request))
            monkeypatch.setattr(sys, "stdin", io.StringIO(answer))
            with monkeypatch.context() as context:
                context.chdir(root / "repo")
                if answer:
                    worker.main("acquire", root)
                    assert actions == [actions[0], actions[0], "acquired"]
                else:
                    with pytest.raises(ValueError):
                        worker.main("acquire", root)
                    assert len(actions) == 1
            assert actions[0] >= 10 and capsys.readouterr().out == "V5_READY\n"
