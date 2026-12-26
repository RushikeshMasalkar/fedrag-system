import ast
import base64
import hashlib
import json
import re
import sys
import time
import zlib
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock
from zipfile import ZipFile

import httpx
import pytest

from fedrag.coordination import Envelope
from fedrag.retrieval import Encoder, Store, checksum
from fedrag.schema import Document, Query, Question, Settings
from fedrag.track_a import (
    POLICIES,
    arch_b,
    data,
    local,
    metrics,
    receipt,
    report,
    study,
)

QUERY = Query(id="q", query="Who wrote the engine notes?")
TEXT = "The engine notes were written by Ada Lovelace in London during the early years."


@pytest.fixture
def site(tmp_path):
    c = Settings(disclose=True)
    store = Store(tmp_path / "site", c)
    store.ingest(
        [
            Document(
                id="local",
                title="Research Notes",
                text=TEXT,
                metadata={"public_title": True},
            )
        ]
    )
    yield store, list(store.db.execute("select * from chunks")), local.context(store)
    store.db.close()


@pytest.fixture
def runner(monkeypatch):
    monkeypatch.syspath_prepend(str(Path("scripts").resolve()))
    import track_a

    return track_a


def proposal(status="sufficient_single_passage", flags=None, claims=None):
    return json.dumps(
        {
            "evidence_status": status,
            "support_check": flags
            or {
                "subject_exact": True,
                "relation_explicit": True,
                "single_passage_only": True,
            },
            "claims": claims
            if claims is not None
            else [
                {
                    "key": "answer",
                    "value": "Ada Lovelace",
                    "sources": ["0" * 32],
                }
            ],
        }
    )


def run(store, rows, policy, raw, *, is_owner=True):
    result = local.Result(stats={}, shown=rows)
    arch_b.judge(store, 0, QUERY, result, raw, policy, is_owner=is_owner)
    return result


def _claim(handle, value="Ada Lovelace"):
    return [{"key": "answer", "value": value, "sources": [handle]}]


def _with_handle(raw, handle):
    data = json.loads(raw)
    if data["claims"]:
        data["claims"][0]["sources"] = [handle]
    return json.dumps(data)


def test_valid_insufficient_is_explicit_empty(site):
    store, rows, policy = site
    raw = proposal(
        status="insufficient",
        flags={
            "subject_exact": False,
            "relation_explicit": False,
            "single_passage_only": False,
        },
        claims=[],
    )
    result = run(store, rows, policy, raw, is_owner=False)
    packet = Envelope.model_validate_json(result.wire, strict=True).packet
    assert packet.claims == []
    assert result.stats["status"] == "empty"
    assert result.stats["outcome"] == "empty_insufficient"
    assert result.stats["failure_code"] == "empty_insufficient"
    assert result.stats["explicit_empty"] == 1


def test_valid_claim_passes_unchanged_guard_citation_and_h4(site):
    store, rows, policy = site
    raw = _with_handle(proposal(), rows[0]["handle"])
    result = run(store, rows, policy, raw)
    packet = Envelope.model_validate_json(result.wire, strict=True).packet
    assert [claim.model_dump() for claim in packet.claims] == _claim(rows[0]["handle"])
    assert result.stats["status"] == "answer"
    assert result.stats["span_shown"] is True
    assert result.stats["support_check"] == {
        "subject_exact": True,
        "relation_explicit": True,
        "single_passage_only": True,
    }


@pytest.mark.parametrize(
    "raw",
    [
        proposal(status="insufficient"),
        *[
            proposal(
                flags={
                    "subject_exact": key != "subject_exact",
                    "relation_explicit": key != "relation_explicit",
                    "single_passage_only": key != "single_passage_only",
                }
            )
            for key in ("subject_exact", "relation_explicit", "single_passage_only")
        ],
        proposal(status="sufficient_single_passage", claims=[]),
        '{"evidence_status":',
        json.dumps(
            {
                "support_check": {
                    "subject_exact": True,
                    "relation_explicit": True,
                    "single_passage_only": True,
                },
                "evidence_status": "sufficient_single_passage",
                "claims": _claim("0" * 32),
            }
        ),
    ],
)
def test_fail_closed_schema_cases(site, raw):
    store, rows, policy = site
    candidate = (
        raw
        if raw == '{"evidence_status":'
        else _with_handle(raw, rows[0]["handle"])
    )
    result = run(store, rows, policy, candidate)
    assert result.wire is None
    assert result.stats["failure_code"] == "schema_invalid"
    assert result.stats["outcome"] == "schema_invalid"


@pytest.mark.parametrize(
    "value",
    [
        "x" * 81,
        "one two three four five six",
        "a_b_c_d_e_f",
    ],
)
def test_answer_caps_fail_as_budget(site, value):
    store, rows, policy = site
    raw = _with_handle(proposal(claims=_claim("0" * 32, value)), rows[0]["handle"])
    result = run(store, rows, policy, raw)
    assert result.wire is None
    assert result.stats["failure_code"] == "budget"
    assert result.stats["outcome"] == "budget"


@pytest.mark.parametrize("citation", ["f" * 32, "cross-client"])
def test_wrong_or_cross_client_citation_is_guard_rejection(site, tmp_path, citation):
    store, rows, policy = site
    if citation == "cross-client":
        other = Store(tmp_path / "other", store.c)
        other.ingest([Document(id="foreign", text=TEXT)])
        handle = other.db.execute("select handle from chunks").fetchone()[0]
        other.db.close()
    else:
        handle = citation
    result = run(
        store,
        rows,
        policy,
        _with_handle(proposal(), handle),
    )
    assert result.wire is None
    assert result.stats["failure_code"] == "guard_rejected"


def test_egress_guard_and_h4_rejections_are_distinct(tmp_path):
    c = Settings(disclose=True, sequence=2)
    store = Store(tmp_path / "site", c)
    store.ingest([Document(id="local", title="Research Notes", text=TEXT)])
    rows = list(store.db.execute("select * from chunks"))
    policy = local.context(store)
    blocked = run(
        store,
        rows,
        policy,
        _with_handle(proposal(), rows[0]["handle"]),
    )
    assert blocked.stats["failure_code"] == "guard_rejected"

    c.sequence = 8
    h4 = run(
        store,
        rows,
        local.context(store),
        _with_handle(proposal(claims=_claim("0" * 32, "Bristol")), rows[0]["handle"]),
    )
    assert h4.stats["failure_code"] == "h4_rejected"
    assert h4.stats["outcome"] == "h4_rejected"
    store.db.close()


def test_owner_and_failure_code_counters(site):
    store, rows, policy = site
    raw = _with_handle(proposal(), rows[0]["handle"])
    owner = run(store, rows, policy, raw, is_owner=True)
    non_owner = run(
        store,
        rows,
        policy,
        proposal(
            status="insufficient",
            flags={
                "subject_exact": False,
                "relation_explicit": False,
                "single_passage_only": False,
            },
            claims=[],
        ),
        is_owner=False,
    )
    malformed = run(store, rows, policy, '{"bad":', is_owner=False)
    budget = run(
        store,
        rows,
        policy,
        _with_handle(proposal(claims=_claim("0" * 32, "x" * 81)), rows[0]["handle"]),
        is_owner=False,
    )
    h4 = run(
        store,
        rows,
        policy,
        _with_handle(proposal(claims=_claim("0" * 32, "Bristol")), rows[0]["handle"]),
        is_owner=False,
    )
    store.c.sequence = 2
    guard = run(store, rows, local.context(store), raw, is_owner=False)
    counts = arch_b.diagnostics(
        [owner, non_owner, malformed, budget, h4, guard]
    )
    assert counts["owner_routes"] == 1
    assert counts["non_owner_routes"] == 5
    assert counts["outcomes"]["answer"] == 1
    assert counts["outcomes"]["empty_insufficient"] == 1
    for failure in ("schema_invalid", "budget", "h4_rejected", "guard_rejected"):
        assert counts["outcomes"][failure] == 1


def test_arch_b_cli_plan_and_approval_gates(monkeypatch, runner):
    monkeypatch.setattr("sys.argv", ["track_a", "plan", "--arch-b"])
    plan = runner.main()
    assert plan["version"] == "track-a.arch-b.v1"
    assert plan["contract"] == "direct-answer.v4"
    assert plan["approval_required"] is True
    assert plan["max_development"] == 200
    assert plan["max_evaluation"] == 0
    assert plan["max_preflight"] == 6
    assert plan["time_limit_s"] == 3600

    monkeypatch.setattr("sys.argv", ["track_a", "run", "--arch-b"])
    with pytest.raises(ValueError, match="execution not approved"):
        runner.main()

    spec = runner.specification(arch_b=True)
    config = dict(
        additional_budget_approved=True,
        development_ok=True,
        fingerprint=arch_b.seal(spec),
        mode="development",
        distribution="both",
        seeds=[42],
        max_calls=200,
        started=time.monotonic(),
    )
    assert 0 < arch_b.remaining(config, spec) <= arch_b.LIMIT
    invalid = [
        dict(config, additional_budget_approved=False),
        dict(config, fingerprint="0" * 64),
        dict(config, mode="evaluation"),
        dict(config, distribution="A2"),
        dict(config, seeds=[137]),
        dict(config, max_calls=199),
        dict(config, max_calls=201),
    ]
    for rejected in invalid:
        with pytest.raises(ValueError, match="execution not approved"):
            arch_b.remaining(rejected, spec)
    with pytest.raises(ValueError, match="budget exceeded"):
        arch_b.remaining(dict(config, started=time.monotonic() - 3601), spec)
    with pytest.raises(ValueError, match="execution not approved"):
        arch_b.remaining(dict(config, development_ok=False), spec)


def test_live_arch_b_study_and_sanitized_diagnostics(site, tmp_path, monkeypatch):
    store, rows, policy = site
    requests = []

    def request(_api, _method, _path, **kwargs):
        payload = kwargs["json"]
        requests.append(payload)
        content = json.loads(payload["messages"][1]["content"])
        if content["evidence"]:
            raw = proposal(
                claims=_claim(content["evidence"][0]["handle"])
            )
        else:
            raw = proposal(
                status="insufficient",
                flags={
                    "subject_exact": False,
                    "relation_explicit": False,
                    "single_passage_only": False,
                },
                claims=[],
            )
        return {
            "model": "qwen3-8b",
            "usage": {"prompt_tokens": 10, "completion_tokens": 12},
            "content": raw,
        }

    monkeypatch.setattr(
        local,
        "fit",
        lambda _api, _prompt, _question, ranked, _limit: (ranked, 1),
    )
    monkeypatch.setattr(local.endpoint, "request", request)
    monkeypatch.setattr(
        local, "completion_content", lambda response: response["content"]
    )
    site_stores = []
    sites = []
    for i in range(5):
        current = Store(tmp_path / f"site-{i}", store.c)
        current.ingest(
            [
                Document(
                    id="local",
                    title="Research Notes",
                    text=TEXT,
                    metadata={"public_title": True},
                )
            ]
        )
        current_rows = list(current.db.execute("select * from chunks"))
        site_stores.append(current)
        sites.append(
            study.Site(
                store=current,
                ranks=[[] if i == 2 else current_rows],
                times=[0.0],
                policy=local.context(current),
                lookup={
                    current_rows[0]["doc"]: "local" if i < 3 else "other"
                },
            )
        )
    truth = Question(
        id="q0", query=QUERY.query, answers=["Ada Lovelace"], gold=["local"]
    )
    result = study.question(
        object(), sites, QUERY, 0, lambda _index: truth, arch_b=True
    )

    assert len(requests) == 5
    assert all("rr_owner" not in str(call) for call in requests)
    allowed = [
        call["response_format"]["json_schema"]["schema"]["$defs"][
            "DirectAnswerV4Claim"
        ]["properties"]["sources"]["items"]["enum"]
        for call in requests
    ]
    assert allowed == [
        [site_stores[i].db.execute("select handle from chunks").fetchone()[0]]
        if i != 2
        else []
        for i in range(5)
    ]
    assert result["arch_b"]["owner_routes"] == 3
    assert result["arch_b"]["non_owner_routes"] == 2
    assert result["arch_b"]["non_owner_nonempty_proposals"] == 2
    assert result["arch_b"]["outcomes"]["answer"] == 4
    assert result["arch_b"]["outcomes"]["empty_insufficient"] == 1
    assert [route["rr_owner"] for route in result["routes"]] == [1, 1, 0, 0, 0]
    arch_b.validate_row(result)

    state = {
        "candidate": {"spec": {"version": arch_b.VERSION}},
        "jobs": {"A2-42": {"rows": [result]}},
    }
    aggregate = arch_b.diagnostics_rows(state)[0]
    assert aggregate["owner_routes"] == 3
    assert aggregate["non_owner_routes"] == 2
    assert aggregate["non_owner_nonempty_proposals"] == 2
    client_csv = report.table(report.client_rows(state)).decode()
    diagnostics_csv = report.table(arch_b.diagnostics_rows(state)).decode()
    assert "rr_owner" in client_csv and "span_shown" in client_csv
    assert "evidence_status" in client_csv and "failure_code" in client_csv
    assert "support_check_subject_exact" in client_csv
    assert "non_owner_nonempty_proposals" in diagnostics_csv
    assert "Ada Lovelace" not in client_csv + diagnostics_csv
    assert TEXT not in client_csv + diagnostics_csv
    for current in site_stores:
        current.db.close()


def test_arch_b_notebook_has_pinned_inert_eight_cell_workflow(runner):
    notebook = json.loads(
        Path("notebooks/FedRAG_Track_A_Arch_B_Kaggle.ipynb").read_text()
    )
    assert len(notebook["cells"]) == 8 and notebook["nbformat"] == 4
    cells = [""] + ["".join(cell["source"]) for cell in notebook["cells"]]
    for index in range(2, 9):
        compile(cells[index], str(index), "exec")
        assert not notebook["cells"][index - 1]["outputs"]

    plan = runner.specification(arch_b=True)
    assert f'SOURCE = "{plan["source"]}"' in cells[2]
    assert f'FINGERPRINT = "{arch_b.seal(plan)}"' in cells[2]
    assert "APPROVE_ADDITIONAL_BUDGET = False" in cells[2]
    assert "ARCH_B, GPU_REQUIRED, MAX_CALLS, PREFLIGHT_CAP = True, True, 200, 6" in cells[2]
    assert "ALLOW_SETUP = False" in cells[4]
    assert "RUN_DEVELOPMENT = False" in cells[7]
    assert "APPROVE_DEVELOPMENT = False" in cells[5]
    assert "APPROVE_PUBLIC_DATA = False" in cells[5]
    assert "APPROVE_PINNED_MODELS = False" in cells[5]
    assert "--arch-b" in cells[4]
    assert "git\", \"apply\", bundle" in cells[4]
    assert "--index" not in cells[4]
    assert "3600" in cells[2] and "checkpoint" in cells[4].lower()
    assert "SHA-256" in cells[4] and "save_result()" in cells[8]

    tree = ast.parse(cells[4])
    assignment = next(
        node
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == "PATCH_B64"
            for target in node.targets
        )
    )
    patch = zlib.decompress(
        base64.b64decode("".join(ast.literal_eval(assignment.value)))
    )
    patch_sha = re.search(r'PATCH_SHA = "([0-9a-f]{64})"', cells[2]).group(1)
    assert hashlib.sha256(patch).hexdigest() == patch_sha


@pytest.fixture
def notebook_session(monkeypatch):
    notebook = json.loads(
        Path("notebooks/FedRAG_Track_A_Arch_B_Kaggle.ipynb").read_text()
    )
    cells = [""] + ["".join(cell["source"]) for cell in notebook["cells"]]
    monkeypatch.setitem(sys.modules, "IPython.display", Mock())
    monkeypatch.setenv("USE_HUB_KERNELS", "0")
    env = {}
    exec(
        cells[2].replace(
            "APPROVE_ADDITIONAL_BUDGET = False", "APPROVE_ADDITIONAL_BUDGET = True"
        ),
        env,
    )
    # Exercise the real request writer without cloning, installing or starting a child.
    invoke = next(
        node
        for node in ast.parse(cells[4]).body
        if isinstance(node, ast.FunctionDef) and node.name == "invoke"
    )
    exec(compile(ast.Module([invoke], []), "invoke", "exec"), env)
    child = MagicMock()
    process = child.Popen.return_value.__enter__.return_value
    process.stdout = ['{"mock": true}']
    process.wait.return_value = 0
    with TemporaryDirectory(prefix="fedrag-track-a-arch-b-", dir="/tmp") as folder:
        root = Path(folder)
        env.update(
            SESSION_KEY=env["CHOICE"],
            ROOT=root,
            OUT=root / "out",
            REPO=Path.cwd(),
            PYTHON=sys.executable,
            ENV={},
            subprocess=child,
            source_plan=Mock(),
            ZIP=root / arch_b.OUT,
        )
        yield cells, env


def test_notebook_development_approval_is_separate_from_downloads_and_run(
    notebook_session,
):
    cells, env = notebook_session
    approved = cells[5].replace("= False", "= True")
    for flag in ("APPROVE_DEVELOPMENT", "APPROVE_PUBLIC_DATA", "APPROVE_PINNED_MODELS"):
        for value in ("False", "1", "'True'"):
            with pytest.raises(RuntimeError, match="approv"):
                exec(approved.replace(f"{flag} = True", f"{flag} = {value}"), env)
    env["subprocess"].Popen.assert_not_called()
    exec(approved, env)
    with pytest.raises(RuntimeError, match="RUN_DEVELOPMENT"):
        env["invoke"]("run")
    exec(cells[6], env)
    with pytest.raises(RuntimeError, match="RUN_DEVELOPMENT"):
        exec(cells[7], env)
    with pytest.raises(RuntimeError, match="RUN_DEVELOPMENT"):
        env["invoke"]("run")
    exec(cells[7].replace("RUN_DEVELOPMENT = False", "RUN_DEVELOPMENT = True"), env)
    actions = [call.args[0][2] for call in env["subprocess"].Popen.call_args_list]
    assert actions == ["acquire", "backend", "run"]


def test_notebook_acquire_request_reaches_guarded_cli(
    notebook_session, runner, monkeypatch
):
    cells, env = notebook_session
    exec(cells[5].replace("= False", "= True"), env)
    args = env["subprocess"].Popen.call_args.args[0]
    assert args[1:5] == ["scripts/track_a.py", "acquire", "--arch-b", "--config"]
    monkeypatch.setattr(sys, "argv", list(map(str, args[1:])))
    request = env["ROOT"] / "request.json"
    config = json.loads(request.read_bytes())
    assert config["data_ok"] is config["models_ok"] is config["development_ok"] is True
    assert config["started"] == env["STARTED"]
    acquire = Mock()
    monkeypatch.setattr(runner, "acquire", acquire)
    monkeypatch.setattr(runner, "signal", Mock())
    is_dir = Path.is_dir
    monkeypatch.setattr(
        Path, "is_dir", lambda p: p == Path("/kaggle/working") or is_dir(p)
    )

    for field in (
        "additional_budget_approved",
        "development_ok",
        "fingerprint",
        "started",
    ):
        missing = config.copy()
        del missing[field]
        request.write_text(json.dumps(missing))
        with pytest.raises(ValueError, match="execution not approved"):
            runner.main()
    for changes in (
        {"development_ok": False},  # Original cell 5 request
        {"development_ok": 1},
        {"additional_budget_approved": "true"},
        {"fingerprint": "0" * 64},
        {"started": True},
    ):
        request.write_text(json.dumps(config | changes))
        with pytest.raises(ValueError, match="execution not approved"):
            runner.main()
    request.write_text(
        json.dumps(dict(config, started=config["started"] - arch_b.LIMIT))
    )
    with pytest.raises(ValueError, match="budget exceeded"):
        runner.main()
    acquire.assert_not_called()
    request.write_text(json.dumps(config))
    runner.main()
    acquire.assert_called_once_with(env["ROOT"], config)


def test_arch_b_notebook_surfaces_only_sanitized_child_failures():
    notebook = json.loads(
        Path("notebooks/FedRAG_Track_A_Arch_B_Kaggle.ipynb").read_text()
    )
    cells = [""] + ["".join(cell["source"]) for cell in notebook["cells"]]
    tree = ast.parse(cells[4])
    helper = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "acquisition_failure"
    )
    namespace = {}
    exec(compile(ast.Module(body=[helper], type_ignores=[]), "acquisition_failure", "exec"), namespace)
    message = namespace["acquisition_failure"]

    assert "acquisition_failure(action, latest)" in cells[4]
    assert "KeyError during metrics" in message(
        "run", {"blocked": "KeyError", "stage": "metrics"}
    )
    assert "ValueError during route validation" in message(
        "verify", {"blocked": "ValueError", "stage": "route validation"}
    )
    assert "dataset checksum" in message("acquire", {"blocked": "dataset checksum"})
    assert "pinned Hub files unavailable" in message(
        "acquire",
        {
            "blocked": (
                "pinned Hub files unavailable, verify Internet or supply the input cache"
            )
        },
    )
    assert "check connectivity" in message("acquire", {"blocked": "pinned file"})
    assert "check free space" in message("acquire", {"blocked": "OSError"})
    assert "data schema" in message("acquire", {"blocked": "ValueError"})
    for private in (
        {"blocked": "KeyError", "stage": "/tmp/private/token"},
        {"blocked": "ValueError", "stage": {"raw private evidence passage": True}},
        {"blocked": "raw private evidence passage"},
        {"blocked": "/tmp/private/token"},
        {"blocked": {"unexpected": "value"}},
    ):
        result = message("acquire", private)
        assert "raw private evidence passage" not in result
        assert "/tmp/private/token" not in result
        assert "preserve any verified checkpoint and stop" in result


def test_arch_b_receipt_validation_checks_sanitized_route_outcomes(
    monkeypatch, runner, capsys
):
    dataset = {"questions": 20, "mode": "development", "separated": True}
    monkeypatch.setattr(receipt, "MANIFEST", arch_b.seal(dataset))
    monkeypatch.setattr(receipt, "ASSIGNMENTS", {"A1-42": "assignment"})
    routes = [
        {
            "site": site,
            "status": "empty",
            "calls": 1,
            "failure_code": "empty_insufficient",
            "outcome": "empty_insufficient",
            "rr": 0,
            "rr_owner": 0,
            "available": 0,
            "span_shown": False,
            "evidence_status": "insufficient",
            "support_check": {name: False for name in arch_b.SUPPORT_FLAGS},
            "proposed": 0,
        }
        for site in range(5)
    ]
    row = {
        "question": 0,
        "routes": routes,
        "arch_b": arch_b.summarize_routes(routes),
        "policies": {
            policy: {
                "complete": 1,
                "answered": 0,
                "em": 0,
                "f1": 0,
                "support": 0,
                "unique_sources": 0,
                "conflict": 0,
                "reason": "empty",
            }
            for policy in POLICIES
        },
    }
    candidate = {"spec": {"version": arch_b.VERSION}}
    state = {
        "kind": "kaggle",
        "mode": "development",
        "candidate": candidate,
        "identity": arch_b.seal(candidate),
        "dataset": dataset,
        "jobs": {
            "A1-42": {
                "audit": {"assignment": "assignment"},
                "rows": [row],
                "finished": False,
            }
        },
        "sessions": {},
        "integrity": True,
        "leaks": False,
        "violations": False,
    }
    receipt.validate(state)
    checks = routes[0]["support_check"]
    for invalid in (
        {k: v for k, v in checks.items() if k != "subject_exact"},
        dict(checks, extra=False),
        dict(checks, subject_exact=1),
    ):
        routes[0]["support_check"] = invalid
        with pytest.raises(ValueError, match="Arch B support diagnostics"):
            receipt.validate(state)
    monkeypatch.setattr(runner, "main", lambda: receipt.validate(state))
    with pytest.raises(SystemExit):
        runner.cli()
    assert json.loads(capsys.readouterr().out) == {
        "blocked": "ValueError",
        "stage": "route validation",
    }
    routes[0]["support_check"] = checks
    routes[0]["failure_code"] = None
    row["arch_b"] = arch_b.summarize_routes(routes)
    with pytest.raises(ValueError, match="Arch B failure code"):
        receipt.validate(state)


@pytest.fixture
def paired_pilot(tmp_path, runner, monkeypatch):
    """Synthetic stores and HTTP responses, production study, saves and verification."""
    docs = {
        str(i): Document(
            id=str(i),
            title="Ada Lovelace" if i == 2 else f"Notes {i}",
            text=(
                f"Ada Lovelace wrote volume{i} of the engine notes in England."
                if i < 20
                else f"Other unrelated material from collection {i}."
            ),
        )
        for i in range(200)
    }
    labels = [
        Question(
            id=f"q{i}",
            query=f"Who wrote volume{i}?",
            gold=[str(i)],
            answers=["Ada Lovelace"],
        )
        for i in range(20)
    ]
    manifest = dict(questions=20, mode="development", separated=True)
    split = data.Split(docs, labels, manifest)
    monkeypatch.setattr(data, "load", lambda *_: split)
    monkeypatch.setattr(receipt, "MANIFEST", runner.seal(manifest))
    monkeypatch.setattr(
        receipt,
        "ASSIGNMENTS",
        {d + "-42": runner.seal(data.allocate(docs, d, 42)) for d in ("A1", "A2")},
    )
    settings = study.settings(tmp_path).model_copy(
        update=dict(device="cpu", encoder="tiny")
    )
    monkeypatch.setattr(study, "settings", lambda _: settings)
    monkeypatch.setattr(runner, "CheckedEncoder", Encoder)
    monkeypatch.setattr(runner.phase3k, "check", lambda _: {})
    monkeypatch.setattr(
        runner.kg,
        "backend",
        lambda *_: (None, dict(binary_sha256="0" * 64, library_sha256={})),
    )
    monkeypatch.setattr(runner, "qwen", lambda *_: None)
    monkeypatch.setattr(runner.bge, "prepare_files", lambda _: {})
    monkeypatch.setattr(runner.kg, "monitor", lambda *_: nullcontext())

    def serve(*args):
        args[-1]["layers_offloaded"] = 37
        return nullcontext()

    monkeypatch.setattr(runner.kg, "serving", serve)
    monkeypatch.setattr(
        runner.pilot, "smoke", lambda _, r: r.update(smoke={"completion_attempts": 1})
    )
    monkeypatch.setattr(
        runner.phase3l, "regression", lambda *_: {"successful_calls": 5}
    )
    for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"):
        monkeypatch.setenv(key, "1")

    spec = runner.specification(arch_b=True)
    config = dict(
        mode="development",
        development_ok=True,
        seeds=[42],
        distribution="both",
        max_calls=200,
        additional_budget_approved=True,
        fingerprint=runner.seal(spec),
        started=time.monotonic(),
        source=spec["source"],
        gpu=True,
    )
    out = tmp_path / "out"
    archive = out / arch_b.OUT
    request = tmp_path / "request.json"
    request.write_text(json.dumps(config))
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "track_a.py",
            "verify",
            "--arch-b",
            "--config",
            str(request),
            "--output",
            str(out),
        ],
    )
    calls = []

    def execute(interrupt=False):
        def respond(req):
            if req.url.path.endswith("/apply-template"):
                return httpx.Response(200, json={"prompt": "synthetic"})
            if req.url.path.endswith("/tokenize"):
                return httpx.Response(200, json={"tokens": [1] * 80})
            assert req.url.path.endswith("/chat/completions")
            body = json.loads(req.content)
            assert body["messages"][0]["content"] == arch_b.PROMPT
            user = json.loads(body["messages"][1]["content"])
            assert set(user) == {"question", "evidence"}
            site = len(calls) % 5
            calls.append(user["question"])
            if interrupt and len(calls) == 13:
                raise KeyboardInterrupt
            evidence = user["evidence"]
            marker = user["question"].split()[-1].rstrip("?")
            raw = proposal(
                "insufficient", dict.fromkeys(arch_b.SUPPORT_FLAGS, False), []
            )
            if marker == "volume1":
                handle = evidence[0]["handle"]
                raw = [
                    "{}",
                    proposal(claims=_claim("f" * 32)),
                    proposal(claims=_claim(handle, "Bristol")),
                    proposal(claims=_claim(handle, "one two three four five six")),
                    raw,
                ][site]
            elif marker != "volume0":
                for passage in evidence:
                    if marker in passage["text"].split():
                        raw = proposal(claims=_claim(passage["handle"]))
                        break
            return httpx.Response(
                200,
                json=dict(
                    model="qwen3-8b",
                    choices=[dict(finish_reason="stop", message=dict(content=raw))],
                ),
            )

        service = SimpleNamespace(
            connect=lambda: httpx.Client(
                transport=httpx.MockTransport(respond), base_url="http://127.0.0.1/v1"
            )
        )
        monkeypatch.setattr(
            runner.pilot, "profile", lambda _: SimpleNamespace(services=[service])
        )
        runner.run(
            tmp_path,
            out,
            config,
            spec,
            [],
            {"gpu": {"uuid": "fixture", "name": "mock"}},
        )

    return execute, calls, archive


def test_arch_b_paired_receipt(paired_pilot, runner):
    execute, calls, archive = paired_pilot
    execute()
    assert len(calls) == 200
    assert runner.main() == dict(sha256=checksum(archive), status="DEVELOPMENT_PASS")
    state = receipt.read(archive, checksum(archive))
    summary = metrics.analyze(state)
    assert summary["accounting"] == dict(
        planned=200,
        checks=6,
        study=200,
        uncertain_checks_max=0,
        unknown_max=0,
        unused=0,
    )
    assert summary["decision"]["diagnostic_target"]["routes"] == 60
    for key in ("A1-42", "A2-42"):
        rows = state["jobs"][key]["rows"]
        assert len(rows) == 20
        assert all([r["site"] for r in row["routes"]] == list(range(5)) for row in rows)
        assert rows[0]["arch_b"]["outcomes"]["empty_insufficient"] == 5
        assert [r["status"] for r in rows[1]["routes"]] == [
            "schema_invalid",
            "guard_rejected",
            "h4_rejected",
            "budget",
            "empty",
        ]
        assert rows[2]["policies"]["strict"]["em"] == int(key == "A2-42")
        for r in rows[2]["routes"]:
            if r["available"]:
                assert r["permitted_proxy"] == 1
                assert r["original_source"] == "title"
                assert r["revised"] == "approved"
        stats = summary["stats"][key]
        assert stats["counts"]["structured"] == 99
        assert stats["original_false_block_proxy"]["n"] > 0
        assert stats["revised_false_block_proxy"]["n"] == 0
        partial = archive.with_name(f"progress-{key}-5.zip")
        assert receipt.merge([receipt.read(partial, checksum(partial)), state]) == state
    with ZipFile(archive) as z:
        assert json.loads(z.read("manifest.json"))["final"] is True
        assert len(z.read("clients.csv").splitlines()) == 201
        assert len(z.read("diagnostics.csv").splitlines()) == 41
        assert all(b"Ada Lovelace" not in z.read(k) for k in z.namelist())


def test_arch_b_interrupted_receipt(paired_pilot, runner):
    execute, calls, archive = paired_pilot
    with pytest.raises(KeyboardInterrupt):
        execute(interrupt=True)
    assert len(calls) == 13
    assert runner.main() == dict(sha256=checksum(archive), status="PENDING")
    with ZipFile(archive) as z:
        assert z.testzip() is None
        assert json.loads(z.read("manifest.json"))["final"] is False
        summary = json.loads(z.read("summary.json"))
        assert len(z.namelist()) == 5
    assert summary["accounting"] == dict(
        planned=200,
        checks=6,
        study=10,
        uncertain_checks_max=0,
        unknown_max=5,
        unused=185,
    )
    checks = summary["decision"]["checks"]
    assert {k for k, v in checks.items() if not v} == {"accounted", "budget"}
    target = summary["decision"]["diagnostic_target"]
    assert target["routes"] == target["proposals"] == 0
    state = receipt.read(archive, checksum(archive))
    assert len(state["sessions"]) == 1
    assert list(state["jobs"]) == ["A1-42"]
    assert state["jobs"]["A1-42"]["rows"][-1] == runner.reserve(2)


def test_arch_b_missing_guard_result_preserves_previous_save(
    paired_pilot, runner, monkeypatch, capsys
):
    execute, calls, archive = paired_pilot
    judge = arch_b.judge

    def omit_guard_result(store, site, q, result, *args, **kwargs):
        judge(store, site, q, result, *args, **kwargs)
        if result.stats["status"] == "answer":
            del result.stats["original"]

    # Reproduce the historical adapter omission. Metrics must never invent a result.
    with monkeypatch.context() as patch:
        patch.setattr(arch_b, "judge", omit_guard_result)
        patch.setattr(runner, "main", execute)
        with pytest.raises(SystemExit) as stopped:
            runner.cli()
        assert stopped.value.code == 1
    assert len(calls) == 15
    assert json.loads(capsys.readouterr().out.splitlines()[-1]) == {
        "blocked": "KeyError",
        "stage": "metrics",
    }
    assert runner.main() == dict(sha256=checksum(archive), status="PENDING")
    with ZipFile(archive) as z:
        assert json.loads(z.read("manifest.json"))["final"] is False
        counts = json.loads(z.read("summary.json"))["accounting"]
        assert counts["study"] == 10 and counts["unknown_max"] == 5


@pytest.mark.parametrize("response", [None, {}, {"model": "qwen3-8b", "usage": None}])
def test_arch_b_invalid_response_envelope(site, monkeypatch, response):
    store, rows, policy = site
    monkeypatch.setattr(local, "fit", lambda *_: (rows, 1))
    monkeypatch.setattr(local.endpoint, "request", lambda *a, **kw: response)
    result = local.infer(None, QUERY, store, 0, rows, policy, arch_b=True)
    assert result.stats["status"] == result.stats["failure_code"] == "schema_invalid"
    assert result.stats["calls"] == 1
    assert result.wire is None
