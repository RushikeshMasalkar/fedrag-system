"""Scripted engineering validation only. No model, GPU, benchmark data or real calls."""

import copy
import json
from zipfile import ZipFile

import citation_first as cf
import citation_first_cases as frozen
import httpx
import pytest
from behavior import design, predict, receipt, report
from behavior.design import Stop, digest, encode
from behavior.engine import Experiment

from fedrag.track_a import arch_b


def literal(arm, value, label):
    claim = dict(key="answer", sources=[label], value=value)
    return json.dumps(
        dict(
            evidence_status="sufficient_single_passage" if value else "insufficient",
            support_check=dict.fromkeys(arch_b.SUPPORT_FLAGS, bool(value)),
            claims=[{k: claim[k] for k in (cf.CONTROL, cf.TREATMENT)[arm]}]
            if value
            else [],
        )
    )


class Script:
    def __init__(self, fault=""):
        self.fault = fault
        self.calls = self.tokenizer = 0
        self.cases = frozen.cases()

    def __call__(self, req):
        path = req.url.path
        if path == "/v1/models":
            return httpx.Response(200, json=dict(data=[dict(id=design.MODEL)]))
        body = json.loads(req.content)
        if path == "/apply-template":
            return httpx.Response(200, json={"prompt": json.dumps(body["messages"])})
        if path == "/tokenize":
            self.tokenizer += 1
            return httpx.Response(
                200,
                json={
                    "tokens": [
                        1,
                        2,
                        int(self.fault == "tokens" and self.tokenizer == 4),
                    ]
                },
            )
        assert path == "/v1/chat/completions"
        self.calls += 1
        j = self.calls
        if self.fault == "transport" and j == 10:
            raise httpx.ReadTimeout("private error")
        evidence = json.loads(body["messages"][1]["content"])["evidence"]
        if j <= 6:
            value = evidence[0]["text"].split()[-1][:-1] if j == 1 else "violet"
            raw = json.dumps(
                dict(
                    claims=[
                        dict(
                            key="answer",
                            value="fail" if self.fault == "smoke" else value,
                            sources=[evidence[0]["handle"]],
                        )
                    ]
                )
            )
            extra = {}
        else:
            n = len(evidence)
            schema = body["response_format"]["json_schema"]["schema"]
            arm = int(
                tuple(schema["$defs"]["DirectAnswerV4Claim"]["properties"])
                == cf.TREATMENT
            )
            assert encode(schema, ordered=True) == encode(
                design.contract(arm, n), ordered=True
            )
            value, label = "Mira Vale", "P1"
            if j > 8:
                case = self.cases[(j - 9) // 2]
                assert [e["text"] for e in evidence] == list(case.inputs()[1])
                value = case.answers[0] if case.answers else ""
                label = f"P{case.variant + 1}"
                if not arm and (j - 9) // 2 in (0, 2, 5, 9):
                    value = "Absent"
            if self.fault == "admission" and j == 8:
                value = ""
            if self.fault == "binding" and j == 7:
                label = "P2"
            raw = literal(arm, value, label)
            grammar_arm = 0 if self.fault == "neutralized" else arm
            sampled = literal(1 - arm, value, label) if self.fault == "order" else raw
            extra = {
                "__verbose": dict(
                    zip(
                        design.FIELDS,
                        [
                            sampled,
                            "eos",
                            "",
                            False,
                            f"mock-{grammar_arm}-{n}",
                            False,
                            [],
                        ],
                        strict=True,
                    )
                )
            }
        return httpx.Response(
            200,
            json=dict(
                model=design.MODEL,
                usage=dict(completion_tokens=32, prompt_tokens=3),
                choices=[dict(finish_reason="stop", message=dict(content=raw))],
                **extra,
            ),
        )


def trial(tmp_path, fault=""):
    mock = Script(fault)
    ex = Experiment(tmp_path / "trial.zip", "1" * 32, 0, scripted=True, clock=lambda: 1)
    ex.attach(
        httpx.Client(
            base_url="http://127.0.0.1/v1", transport=httpx.MockTransport(mock)
        )
    )
    return ex, mock


@pytest.fixture(scope="module")
def complete(tmp_path_factory):
    ex, mock = trial(tmp_path_factory.mktemp("mock"))
    for phase in design.LIMITS:
        ex.advance(phase, True)
    out = ex.finish()
    assert out["mode"] == "scripted" and out["decision"]["outcome"] == "review_only"
    assert mock.calls == 88 and out["calls"]["template"] == mock.tokenizer == 164
    for name, cap in design.LIMITS.items():
        assert out["calls"]["phases"][name] == dict(
            reserved=cap, completed=cap, checked=cap, unused=0, uncertain=0
        )
    return ex


def test_complete(complete):
    with ZipFile(complete.path) as z:
        results = json.loads(z.read("summary.json"))
        assert results["both_propose_gain"] == 4 and results["n"] == 40
        assert results["binary"]["missing"]["wins"] == 4
        assert not any(
            s in b"".join(z.read(n) for n in z.namelist())
            for s in [
                b"Mira Vale",
                b"Absent",
                b"Venn",
                b"item-",
                b"handle",
                b"lunar beacon",
            ]
        )
    with pytest.raises(Stop):
        complete.generate({}, 0)


@pytest.mark.parametrize(
    "fault,n",
    [
        ("smoke", 1),
        ("admission", 8),
        ("order", 7),
        ("neutralized", 8),
        ("tokens", 6),
        ("binding", 7),
        ("transport", 10),
    ],
)
def test_fail_closed(tmp_path, fault, n):
    ex, mock = trial(tmp_path, fault)
    with pytest.raises(Stop, match=fault):
        for phase in design.LIMITS:
            ex.advance(phase, True)
    assert mock.calls == n
    result = receipt.verify(ex.path)
    assert result["decision"]["outcome"] == (
        "reject_neutralized" if fault == "neutralized" else "partial"
    )
    assert result["calls"]["uncertain"] == int(fault == "transport")
    assert result["calls"]["unpaired_checked"] == int(fault == "transport")
    with pytest.raises(Stop):
        ex.advance("study", True)
    with pytest.raises(FileExistsError):
        trial(tmp_path)


@pytest.mark.parametrize("phase", design.LIMITS)
def test_approval(tmp_path, phase):
    ex, mock = trial(tmp_path)
    for name in design.LIMITS:
        if phase == name:
            break
        ex.advance(name, True)
    before = mock.calls
    with pytest.raises(Stop, match="approval"):
        ex.advance(phase, False)
    assert mock.calls == before


def test_no_bypass(tmp_path):
    ex, mock = trial(tmp_path)
    with pytest.raises(Stop, match="schedule"):
        ex.advance("study", True)
    assert mock.calls == 0


def test_deadline(tmp_path):
    ex, mock = trial(tmp_path)
    ex.clock = lambda: 3480
    with pytest.raises(Stop, match="deadline"):
        ex.advance("preflight", True)
    assert not mock.calls and receipt.verify(ex.path)["calls"]["unused"] == 88


def test_budget(tmp_path):
    ex, mock = trial(tmp_path)
    ex.advance("preflight", True)
    with pytest.raises(Stop, match="budget"):
        ex.generate({}, None)
    assert mock.calls == 6


@pytest.mark.parametrize(
    "tamper",
    [
        "score",
        "row",
        "arm",
        "missing",
        "duplicate",
        "schedule",
        "phase",
        "leak",
        "counters",
    ],
)
def test_rehashed_inconsistency(complete, tmp_path, tamper):
    with ZipFile(complete.path) as z:
        files = {k: z.read(k) for k in z.namelist()[:-1]}
    rows = copy.deepcopy(complete.rows)
    run = complete.run.copy()
    if tamper == "score":
        summary = json.loads(files["summary.json"])
        summary["arms"][1]["counts"]["supported"] += 1
        files["summary.json"] = encode(summary)
    elif tamper == "row":
        rows[0]["supported"] = True
        rows[0]["seal"] = receipt.seal(rows[0], run)
    elif tamper == "arm":
        rows[0] = rows[1]
    elif tamper == "missing":
        rows = rows[:-2]
    elif tamper == "duplicate":
        rows[-2:] = rows[:2]
    elif tamper == "schedule":
        rows[:2] = rows[:2][::-1]
    elif tamper == "phase":
        run["phase"] = "admission"
    elif tamper == "leak":
        rows[0]["value"] = "forbidden"
    else:
        run["completed"] -= 1
    files["paired.json"] = encode(rows)
    files["run.json"] = encode(run)
    files["SHA256SUMS"] = "".join(
        f"{digest(v)}  {k}\n" for k, v in files.items()
    ).encode()
    path = tmp_path / "corrupt.zip"
    with ZipFile(path, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
    with pytest.raises(Stop):
        receipt.verify(path)


def test_frozen_order_and_prompt():
    controls, treatments = (
        [design.contract(a, n) for n in range(1, 6)] for a in (0, 1)
    )
    assert encode(controls) == encode(treatments)
    assert [
        digest(encode(x, ordered=True)) for x in (controls, treatments)
    ] == design.SCHEMAS
    assert design.plan()["schedule"] == [(i // 5 + i % 5) % 2 for i in range(40)]
    assert design.BEACON == (
        "Who designed the lunar beacon?",
        ("The lunar beacon was designed by Mira Vale in a coastal workshop.",),
    )


def test_decision_branches(complete):
    summaries, groups = report.summarize(complete.rows)
    a, b = [s["counts"] for s in summaries["arms"]]
    assert (
        report.decide(summaries, groups, False, True)["outcome"] == "reject_neutralized"
    )
    assert report.decide(summaries, groups, False)["outcome"] == "partial"
    for key in (
        "budget",
        "guard",
        "schema_failure",
        "answerable_proposal",
        "correct_empty",
        "missing",
        "unsupported",
        "net",
        "families",
        "both",
        "missing_conditional",
        "unsupported_conditional",
    ):
        summary = copy.deepcopy(summaries)
        t = summary["arms"][1]["counts"]
        g = copy.deepcopy(groups)
        if key == "net":
            t["supported"] = a["supported"] + 2
        elif key == "families":
            g["family"] = {"neighbor": groups["family"]["neighbor"]}
        elif key == "both":
            summary["both_propose_gain"] = 0
        elif key.endswith("_conditional"):
            t[key.removesuffix("_conditional")] = 3
            t["proposed"] = 15
        elif key in ("missing", "unsupported"):
            t[key] = a[key]
        elif key in ("correct_empty", "answerable_proposal"):
            t[key] -= 1
        else:
            t[key] += 1
        decision = report.decide(summary, g, True)
        assert not decision["checks"][key] and decision["outcome"] == "inconclusive"
    a["missing"] = 0
    assert report.decide(summaries, groups, True)["zero_control_missing"]
    b["supported"] = 0
    assert report.decide(summaries, groups, True)["outcome"] == "reject_net_loss"


@pytest.mark.parametrize(
    "value,label,status",
    [
        ("Tiri Venn", "P1", "answer"),
        ("Tiri Venn", "P2", "h4_rejected"),
        ("Local folio 0", "P1", "guard_rejected"),
        ("a b c d e f", "P1", "budget"),
        ("", "P1", "empty"),
        (None, "P1", "schema_invalid"),
    ],
)
def test_scoring_after_judgment(value, label, status):
    from fedrag.schema import Document, Query
    from fedrag.track_a import study

    case = frozen.cases()[0]
    store = predict.Memory(study.settings(design.ROOT))
    rows = store.ordered(
        [
            Document(id=str(i), title=f"Local folio {i}", text=p.text)
            for i, p in enumerate(case.passages)
        ]
    )
    for arm in (0, 1):
        raw = "{}" if value is None else literal(arm, value, label)
        decoded, obs = predict.judge(
            store, rows, Query(id="q", query=case.question), raw, arm
        )
        assert obs["status"] == status
        score = frozen.score(case, decoded)
        assert score["proposed"] == bool(value)
        assert score["supported"] == (status == "answer")
        assert score["exact"] == (value == "Tiri Venn")
        assert score["unsupported"] == (bool(value) and status != "answer")
    store.db.close()


def test_missing_cost_and_transition(complete):
    pairs = copy.deepcopy(complete.rows)
    pairs[0]["tokens"] = None
    pairs[1]["latency_us"] = 3
    pairs[2]["latency_us"] = 2
    summary, _ = report.summarize(pairs)
    assert summary["resources"]["tokens"]["delta"]["missing"] == 1
    assert summary["resources"]["latency_us"]["higher"] == 2
    assert report.ratio(0, 0) is None


def test_worker_gate(monkeypatch):
    import io

    import citation_behavior as worker

    for phase in ("setup", "acquisition", *design.LIMITS):
        for wrong in ("", "other approve " + phase + "\n", "s approve other\n"):
            monkeypatch.setattr(worker.sys, "stdin", io.StringIO(wrong))
            with pytest.raises(Stop, match="approval"):
                worker.approval("s", phase)


def test_pre_dispatch_reservation_failure(tmp_path, monkeypatch):
    ex, mock = trial(tmp_path)
    original = ex.save

    def fail():
        original()
        if ex.run["reserved"] and ex.run["stop"] == "active":
            raise Stop("interrupted")

    monkeypatch.setattr(ex, "save", fail)
    with pytest.raises(Stop, match="interrupted"):
        ex.advance("preflight", True)
    result = receipt.verify(ex.path)
    assert mock.calls == 0 and result["calls"]["uncertain"] == 1


def test_v4_parity_and_safety():
    for n in range(1, 6):
        assert encode(design.contract(0, n), ordered=True) == encode(
            arch_b.model_schema(n), ordered=True
        )
    with pytest.raises(Stop, match="observation"):
        predict.observe({}, 0, 1, "x", 3, "y")
    with pytest.raises(Stop, match="order"):
        predict.ordered({"sources": [], "key": "answer"}, cf.CONTROL)
    assert design.plan()["flags"] == design.kaggle.flags(0)


def test_replaced_checkpoint(tmp_path):
    ex, mock = trial(tmp_path)
    ex.path.write_bytes(b"tampered")
    with pytest.raises(Stop, match="integrity"):
        ex.advance("preflight", True)
    assert mock.calls == 0
