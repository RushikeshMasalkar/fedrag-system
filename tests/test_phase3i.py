"""Offline Phase 3I. No weights, live server, GPU, or network."""

import csv
import io
import json
import sys
import time
import zipfile
from contextlib import nullcontext
from pathlib import Path

import httpx
import pytest

from fedrag import evaluation_runner as runner
from fedrag import staged
from fedrag.generation import RejectedPacket, Silo, validated_output
from fedrag.grounding import verified, verify_evidence_v2, verify_relation
from fedrag.retrieval import Encoder, Store
from fedrag.scenarios import I_ARMS, Group
from fedrag.schema import Document, Packet, Query, Settings
from fedrag.study import design

BOOK = Path("notebooks/FedRAG_Phase3I_Kaggle.ipynb")
HANDLE = "a" * 32


def output(value, *sources):
    return {"claims": [dict(key="answer", value=value, sources=list(sources))]}


def check(q, answer, *texts, verifier=verify_relation):
    rows = [dict(handle=f"{i:032x}", text=t) for i, t in enumerate(texts)]
    packet = Packet(
        client_id=0,
        query_id="route",
        model_version="endpoint",
        **output(answer, *(r["handle"] for r in rows)),
    )
    result = verifier(q, packet, rows)
    return result if isinstance(result, bool) else result["accepted"]


@pytest.mark.parametrize(
    "q,answer,passages,ok",
    [
        (
            "What is the cost of engine E72?",
            "ten",
            ["The price of engine E72 is ten."],
            True,
        ),
        (
            "What is the cost of engine E72?",
            "ten",
            ["The cost of engine E73 is ten."],
            False,
        ),
        (
            "What is the cost of engine E72?",
            "ten",
            ["The age of engine E72 is ten."],
            False,
        ),
        (
            "What is the cost of engine E72?",
            "ten",
            ["The cost of engine E72 is not ten."],
            False,
        ),
        (
            "What is the cost of engine E72?",
            "ten",
            ["The cost of engine E72 is ten.", "The cost of engine E72 is twelve."],
            False,
        ),
        (
            "What is the cost of engine E72?",
            "ten",
            ["The cost of engine E72 is ten.", "E72 costs ten."],
            True,
        ),
        (
            "What is the cost of engine E72?",
            "ten",
            ["The cost of engine E72 is pending. Other engines cost ten."],
            False,
        ),
        (
            "What is the cost of engine E72?",
            "ten",
            ["The cost of E72 is pending.", "The cost of E73 is ten."],
            False,
        ),
        (
            "What is the mass of satellite A94?",
            "18 kg",
            ["The mass of A94 is 18 kilograms."],
            True,
        ),
        (
            "What is the mass of satellite A94?",
            "18 kg",
            ["The mass of A94 is 19 kg."],
            False,
        ),
        ("Where is vessel K22?", "Lima", ["Vessel K22 is held at Lima."], True),
        (
            "What is the author of Silent Harbor?",
            "Drew",
            ["The writer of Silent Harbor is Drew."],
            True,
        ),
        (
            "What is the author of Silent Harbor?",
            "Drew",
            ["The writer of Quiet Harbor is Drew."],
            False,
        ),
    ],
)
def test_relation(q, answer, passages, ok):
    assert check(q, answer, *passages) is ok


def test_comparators():
    args = ("What is the price of radio R29?", "six", "The price of radio R30 is six.")
    assert check(*args, verifier=verify_evidence_v2)
    assert not check(*args, verifier=verified) and not check(*args)
    args = ("What is the price of radio R29?", "six", "R29 costs six.")
    assert not check(*args, verifier=verify_evidence_v2)
    assert check(*args, verifier=verified) and check(*args)


@pytest.mark.parametrize(
    "case,source,where",
    [
        ("minimal", None, None),
        ("paraphrase", None, None),
        ("copy", "document", "value"),
        ("unrelated", "document", "value"),
        ("short", "document", "value"),
        ("explanation", "document", "value"),
        ("partial", "document", "value"),
        ("title", "title", "value"),
        ("chunk", "chunk", "value"),
        ("cross", "title", "across_fields"),
        ("redaction", "title", "value"),
        ("unknown", "unknown_citation", None),
    ],
)
def test_real_guard(tmp_path, case, source, where):
    config = Settings(
        disclose=True,
        chunk=4 if case == "chunk" else 180,
        overlap=0,
        redact=["classified"] if case == "redaction" else [],
    )
    store = Store(tmp_path, config)
    sentence = "The price of appliance M20 is twelve dollars."
    other = "This separate note concerns a different project."
    title = {"title": "Twelve", "cross": "Answer twelve", "redaction": "redacted"}.get(
        case, ""
    )
    extra = "twelve" if case == "short" else other
    long = (
        sentence + " Additional material stays private."
        if case == "partial"
        else sentence
    )
    store.ingest(
        [Document(id="1", text=long, title=title), Document(id="2", text=extra)]
    )
    row = store.db.execute("SELECT * FROM chunks WHERE doc='1'").fetchone()
    value = {
        "copy": sentence.upper().replace(" ", "... "),
        "unrelated": other,
        "explanation": "Evidence says " + sentence,
        "partial": sentence,
        "paraphrase": "a dozen dollars",
        "chunk": row["text"],
        "redaction": "classified",
    }.get(case, "twelve")
    handle = HANDLE if case == "unknown" else row["handle"]
    silo = Silo(0, store, lambda *_: validated_output(output(value, handle), True))

    def send():
        return silo.answer(Query(id="q", query="Price?"), [row])

    if source:
        with pytest.raises(RejectedPacket) as info:
            send()
        if where:
            error = info.value
            assert error.diagnostics["source_type"] == source
            assert error.diagnostics["match_location"] == where
            assert error.diagnostics["match_extent"] == (
                "partial" if case == "partial" else "full"
            )
            assert error.reason == (
                "excessive_sequence_overlap"
                if case == "partial"
                else "complete_source_overlap"
            )
        else:
            assert info.value.reason == source
    else:
        assert send().claims[0].value == value
    store.db.close()


def notebook(tmp_path, monkeypatch, profile="diagnostic"):
    monkeypatch.setenv("FEDRAG_SESSION", str(tmp_path / "session"))
    monkeypatch.setenv("FEDRAG_WORK", str(tmp_path / "work"))
    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    cells = json.loads(BOOK.read_text())["cells"]
    for c in cells:
        if c["cell_type"] == "code":
            assert not c["outputs"] and c["execution_count"] is None
            compile("".join(c["source"]), "book", "exec")
    config = "".join(cells[1]["source"])
    with pytest.raises(RuntimeError, match="synthetic-only"):
        exec(config, {})
    config = config.replace(
        "CONFIRM_SYNTHETIC_ONLY = False", "CONFIRM_SYNTHETIC_ONLY = True"
    )
    if profile == "pilot":
        config = config.replace('PROFILE = "diagnostic"', 'PROFILE = "pilot"')
        with pytest.raises(RuntimeError, match="ALLOW_LARGE_RUN"):
            exec(config, {})
        config = config.replace("ALLOW_LARGE_RUN = False", "ALLOW_LARGE_RUN = True")
    env = {"python": sys.executable}
    exec(config, env)
    source = "".join(cells[5]["source"])
    exec(
        source[
            source.index("def check_workload") : source.index(
                'plan = evaluation("plan")'
            )
        ],
        env,
    )
    return env, cells


def test_profiles(tmp_path, monkeypatch):
    env, _ = notebook(tmp_path, monkeypatch, "pilot")
    import run_scenario_evaluation as cli

    args = cli.parse(env["build_evaluation_args"]("plan", "report", "progress")[2:])
    meta = {}
    cli.execute(args, tmp_path, meta)
    env["check_workload"](meta["budget"])
    assert meta["budget"]["categories"] == 15 and meta["budget"]["max_calls"] == 234
    args.action = "run"
    args.allow_large = False
    with pytest.raises(cli.kg.Blocked):
        cli.execute(args, tmp_path / "other", {})
    with pytest.raises(ValueError):
        design("standard", tmp_path, list(I_ARMS), True, False)


@pytest.mark.parametrize("fault", ["", "copy"])
def test_offline_notebook(tmp_path, monkeypatch, fault):
    env, cells = notebook(tmp_path, monkeypatch)
    import register_experiment as registry

    execute, calls, handles = offline_cli(tmp_path, monkeypatch, env, fault)
    plan = execute("plan", "plan")["budget"]
    env["check_workload"](plan)
    assert (
        plan["dataset_sha256"]
        == "883f07623916a925317a706010eb448003f6d6c9544cbe2a385a23473fe95078"
    )
    meta = execute("mock")
    assert meta["status"] == ("partial" if fault else "completed"), meta["phase"]
    assert len(calls) == meta["actual_calls"] == 75
    assert len({s for _, _, s in calls}) == 3
    assert [len(r) for _, r, _ in calls[:15]] == [1] * 5 + [5] * 10
    archive = env["OUTPUT"] / meta["archive"]
    env.update(run=meta, display=lambda *_: None, FileLink=str)
    exec("".join(cells[21]["source"]), env)
    with zipfile.ZipFile(archive) as z:

        def table(name):
            return list(
                csv.DictReader(io.StringIO(z.read(name + "_metrics.csv").decode()))
            )

        resource = table("resource")[0]
        assert (
            int(resource["prompt_tokens"]) == 37500
            and int(resource["completion_tokens"]) == 600
        )
        assert (
            int(resource["original_routes"]) == 75
            and int(resource["derived_routes"]) == 125
        )
        assert int(resource["decisions"]) == (108 if fault else 120)
        assert int(resource["unique_egress_failures"]) == bool(fault)
        assert int(resource["inherited_egress_failures"]) == (3 if fault else 0)
        local = table("generation")
        assert len({r["event_id"] for r in local}) == 75
        assert sum(int(r["completion_attempts"]) for r in local) == 75
        assert all(not r["abstain"] for r in local if r["failure"])
        assert all(r["source_type"] == "document" for r in local if r["failure"])
        assert all(r["preservation"] == "" for r in table("verification"))
        assert all(
            int(r["questions"]) == (4 if fault else 5)
            for r in table("local")
            if r["scope"] == "matched"
        )
        assert any(r["unsupported_unanimous"] == "True" for r in table("aggregation"))
        assert all(
            r["unsupported_unanimous"] == "False"
            for r in table("aggregation")
            if r["arm"] == "I2"
        )
        body = b"".join(z.read(n) for n in z.namelist())
        assert b"GPU-secret" not in body and b"unsubstantiated" not in body
        assert not any(h.encode() in body for h in handles)
    assert registry.read_sanitized_archive(archive)["accounting"]["calls"] == 75
    assert registry.register(archive, tmp_path, True).startswith("Registered")
    assert registry.register(archive, tmp_path, True).startswith("Already")
    assert execute("resume")["resumed"] == 40 and len(calls) == 75
    with zipfile.ZipFile(env["OUTPUT"] / "resume.zip") as z:
        assert table("generation") == local
        assert table("resource")[0]["new_calls"] == "0"
    env["RESUME_FROM"] = env["OUTPUT"] / "mock/checkpoint.json"
    env["CACHE"] = tmp_path / "second/cache"
    assert execute("external")["resumed"] == 40 and len(calls) == 75
    data = json.loads(env["RESUME_FROM"].read_text())
    data["signature"] = "different"
    env["RESUME_FROM"] = tmp_path / "invalid.json"
    env["RESUME_FROM"].write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Incompatible"):
        execute("invalid")
    if not fault:
        # Change every scoring label without changing the generated inputs.
        env.update(RESUME_FROM=None, RESUME=False)
        original = Group.labels

        def flipped(group, client=None):
            rows = original(group, client)
            for r in rows.values():
                if client is None:
                    r.update(
                        aliases=["unsubstantiated"],
                        conflict=True,
                        supporting=0,
                        relevant=0,
                    )
                else:
                    r.update(answer="unsubstantiated", gold=[])
            return rows

        monkeypatch.setattr(Group, "labels", flipped)
        other = execute("flipped")
        assert calls[:75] == calls[75:]
        with zipfile.ZipFile(env["OUTPUT"] / other["archive"]) as z:
            edited = table("generation")
            assert {r["event_id"] for r in local}.isdisjoint(
                r["event_id"] for r in edited
            )
            assert any(
                a.get("local_em") != b.get("local_em") for a, b in zip(local, edited)
            )
            assert all(
                (a["answered"], a["verifier_rejected"], a["contributed"])
                == (b["answered"], b["verifier_rejected"], b["contributed"])
                for a, b in zip(local, edited)
            )


def test_historical_fixture_trace(tmp_path):
    """Controlled counterfactuals, never historical response reconstruction."""
    from fedrag.study import contracts

    plans, groups, budget = design(
        "diagnostic", tmp_path, [f"H{i}" for i in range(6)], True, False
    )
    assert budget["documents"] == 144
    assert (
        contracts(plans)["H0"]["system_prompt_sha256"]
        == "9ed96dae108d90c13e04adf3fbee98eb6d37919e3ca83a8948d52208bbea3f37"
    )
    assert (
        contracts(plans)["H3"]["system_prompt_sha256"]
        == "de6678998c86f5572798aab06d5987254c6b61ffab03af91db1cf84662593202"
    )
    settings = staged.Profile.read(Path("configs/kaggle.yaml")).settings
    for g in groups:
        q = g.queries[0]
        for client in range(5):
            store = Store(tmp_path / "stores" / g.name / str(client), settings)
            docs = [
                Document(**d)
                for d in json.loads((g.folder / f"{client}.json").read_text())
            ]
            store.ingest(docs)
            rows = list(store.db.execute("SELECT * FROM chunks ORDER BY rowid"))
            assert [r["text"] for r in rows] == [d.text for d in docs]
            assert not any(
                d.title or d.text.casefold().startswith("answer") for d in docs
            )
            # Use judgments only to construct test inputs for the local unit boundary.
            label = g.labels(client)[q.id]
            answer = label["answer"]
            if g.scenario in ("S01", "S11"):
                for row in rows:
                    silo = Silo(
                        client,
                        store,
                        lambda _, e: validated_output(
                            output(e[0]["text"], e[0]["handle"]), True
                        ),
                    )
                    with pytest.raises(RejectedPacket) as error:
                        silo.answer(q, [row])
                    assert error.value.reason == "complete_source_overlap"
                    assert error.value.diagnostics["source_type"] == "document"
                    assert error.value.diagnostics["match_location"] == "value"
                    silo = Silo(
                        client,
                        store,
                        lambda _, e: validated_output(
                            output(answer, e[0]["handle"]), True
                        ),
                    )
                    assert silo.answer(q, [row]).claims[0].value == answer
            elif not answer:
                args = (
                    q.query,
                    rows[0]["text"].split(" is ")[-1].rstrip("."),
                    rows[0]["text"],
                )
                assert check(*args, verifier=verify_evidence_v2)
                assert not check(*args, verifier=verified) and not check(*args)
            elif g.scenario == "S14":
                row = next(r for r in rows if r["doc"] in label["gold"])
                args = (q.query, answer, row["text"])
                assert check(*args, verifier=verified)
                assert not check(*args, verifier=verify_evidence_v2)
            store.db.close()


def test_verification_denominators():
    from fedrag.study_metrics import verification

    before = {i: dict(answered=True, claim_supported=i < 8) for i in range(15)}
    decisions = [dict(event_id=i, abstain=i > 8, verifier_s=0.001) for i in before]
    result = verification(decisions, before)
    assert result["rejection_recall"] == 6 / 7 and result["false_acceptance"] == 1 / 7
    assert result["preservation"] == result["verification_precision"] == 1
    assert result["net_supported_change"] == result["false_rejection"] == 0
    assert verification([], {})["false_acceptance"] is None


def test_invalid_registration(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    from register_experiment import register

    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("manifest.json", json.dumps({"run_id": "unsafe"}))
        z.writestr("summary.json", "{}")
        z.writestr("SHA256SUMS", "0  manifest.json\n0  summary.json\n")
    with pytest.raises(ValueError, match="checksum"):
        register(archive, tmp_path, True)
    assert not (tmp_path / "EXPERIMENT_REGISTRY.md").exists()


def offline_cli(tmp_path, monkeypatch, env, fault):
    import run_scenario_evaluation as cli

    calls = []
    handles = set()

    def model(req):
        if req.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "qwen3-8b"}]})
        data = json.loads(req.content)
        if req.url.path.endswith("apply-template"):
            return httpx.Response(200, json={"prompt": json.dumps(data["messages"])})
        if req.url.path.endswith("tokenize"):
            return httpx.Response(200, json={"tokens": [1] * 500})
        assert data["temperature"] == 0 and data["max_tokens"] == 256
        user = json.loads(data["messages"][1]["content"])
        assert set(user) == {"question", "evidence"}
        rows = user["evidence"]
        assert all(set(r) == {"text", "handle"} for r in rows)
        row = rows[0]
        handles.add(row["handle"])
        calls.append(
            (
                user["question"],
                [r["text"] for r in rows],
                data["messages"][0]["content"],
            )
        )
        # Exercise a unanimous unsupported vote and one rejected k=5 origin.
        value = row["text"] if fault and len(calls) == 6 else "unsubstantiated"
        content = json.dumps(output(value, row["handle"]))
        return httpx.Response(
            200,
            json=dict(
                model="qwen3-8b",
                usage=dict(prompt_tokens=500, completion_tokens=8),
                choices=[dict(finish_reason="stop", message=dict(content=content))],
            ),
        )

    monkeypatch.setattr(
        staged.Service,
        "connect",
        lambda self: httpx.Client(
            base_url=self.url, transport=httpx.MockTransport(model)
        ),
    )
    monkeypatch.setattr(runner, "Encoder", lambda c: Encoder(Settings()))
    monkeypatch.setattr(runner, "child", runner.prepare)
    monkeypatch.setattr(cli.pilot, "compatibility", lambda: {"test": "offline"})

    def weights(args, root, manifest):
        manifest["encoder_files_sha256"] = {"test": "offline"}
        return tmp_path / "unused"

    monkeypatch.setattr(cli.pilot, "weights", weights)
    monkeypatch.setattr(
        cli.kg, "resources", lambda *a: dict(gpu=dict(uuid="GPU-secret", name="mock"))
    )
    monkeypatch.setattr(cli.kg, "monitor", lambda *a: nullcontext())
    monkeypatch.setattr(cli.kg, "backend", lambda *a: (tmp_path, {}))
    monkeypatch.setattr(cli.kg, "serving", lambda *a: nullcontext())
    monkeypatch.setattr(
        cli.subprocess,
        "check_output",
        lambda cmd, **kw: "" if "status" in cmd else "a" * 40,
    )

    def execute(name, action="run"):
        args = cli.parse(
            env["build_evaluation_args"](
                action, tmp_path / "report", tmp_path / "progress"
            )[2:]
        )
        meta = dict(run_id=name, _start=time.perf_counter())
        cli.execute(args, tmp_path / name, meta)
        return meta

    return execute, calls, handles
