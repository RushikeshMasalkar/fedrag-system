import json
import runpy

import httpx
import pytest

from fedrag import endpoint

pilot = runpy.run_path("scripts/check_qwen.py")


@pytest.mark.parametrize(
    "model,finish,answer",
    [
        ("other", "stop", "violet"),
        ("qwen3-8b", "length", "violet"),
        ("qwen3-8b", "stop", ""),
    ],
)
def test_reject_response(model, finish, answer):
    with pytest.raises(RuntimeError):
        pilot["content"](
            {
                "model": model,
                "choices": [
                    {
                        "finish_reason": finish,
                        "message": {"content": answer, "reasoning_content": "violet"},
                    }
                ],
            }
        )


def test_log_boundary(tmp_path):
    path = tmp_path / "server.log"
    path.write_bytes(b"marker")
    offsets = pilot["log_offsets"](tmp_path)
    assert pilot["scan_new_logs"](tmp_path, offsets, "marker") == 0
    with path.open("ab") as stream:
        stream.write(b"marker")
    with pytest.raises(RuntimeError):
        pilot["scan_new_logs"](tmp_path, offsets, "marker")


def test_synthetic_flow(monkeypatch):
    def respond(req):
        assert req.url.host == "127.0.0.1"
        if req.url.path == "/api/v1/models":
            return httpx.Response(
                200,
                json={
                    "models": [
                        {
                            "key": "qwen3-8b",
                            "size_bytes": 5027783968,
                            "quantization": {"name": "Q4_K_M"},
                            "loaded_instances": [{"config": {"context_length": 2048}}],
                        }
                    ]
                },
            )
        if req.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "qwen3-8b"}]})
        assert req.url.path == "/v1/chat/completions"
        body = json.loads(req.content)
        answer = "violet"
        if "response_format" in body:
            evidence = json.loads(body["messages"][1]["content"])["evidence"][0]
            answer = json.dumps(
                {
                    "claims": [
                        {
                            "key": "answer",
                            "value": "teal" if "teal" in evidence["text"] else "violet",
                            "sources": [evidence["handle"]],
                        }
                    ]
                }
            )
        return httpx.Response(
            200,
            json={
                "model": "qwen3-8b",
                "choices": [{"finish_reason": "stop", "message": {"content": answer}}],
            },
        )

    monkeypatch.setenv("LM_STUDIO_MODEL", "qwen3-8b")
    report = {"calls": [], "verified": []}
    with httpx.Client(
        base_url=pilot["BASE"], transport=httpx.MockTransport(respond)
    ) as api:
        monkeypatch.setattr(endpoint, "client", lambda synthesis=False: api)
        pilot["exercise"](api, report, "marker")
    assert report["verified"] == [
        "initial_answer",
        "changed_evidence_answer",
        "abstention",
    ]
    assert len(report["calls"]) == 3
    structured_calls = [
        call for call in report["calls"] if "schema_fingerprint" in call
    ]
    assert len(structured_calls) == 2
    assert all(
        call["generation_contract_version"] == "direct-answer.v1"
        and call["answer_key_constraint_enabled"] is True
        and len(call["schema_fingerprint"]) == 64
        and call["structured_schema_validation_stage"] == "validated"
        for call in structured_calls
    )
    assert all(
        diagnostic["answer_key_constraint_enabled"] is True
        and diagnostic["generation_contract_version"] == "direct-answer.v1"
        and diagnostic["structured_schema_validation_stage"]
        in {"validated", "not_requested"}
        for diagnostic in report["diagnostics"]
    )
    assert report["diagnostics"][-1]["structured_schema_validation_stage"] == "not_requested"


@pytest.mark.parametrize(
    "raw,expected_abstention,stage",
    [
        ({"claims": [{"key": "status", "value": "violet", "sources": ["a" * 32]}]}, False, "unexpected_claim_key"),
        ({"claims": [{"key": "answer", "value": "teal", "sources": ["a" * 32]}]}, False, "unexpected_answer_value"),
        (
            {
                "claims": [
                    {"key": "answer", "value": "violet", "sources": ["a" * 32]},
                    {"key": "other", "value": "unrelated", "sources": ["a" * 32]},
                ]
            },
            False,
            "unexpected_claim_count",
        ),
        ({"claims": [{"key": "answer", "value": "violet", "sources": []}]}, False, "missing_citation"),
        (
            {"claims": [{"key": "answer", "value": "violet", "sources": ["b" * 32]}]},
            False,
            "invalid_citation",
        ),
        ({"claims": []}, False, "empty_claims_answerable"),
        ({"claims": [{"key": "answer", "value": "violet", "sources": ["a" * 32]}]}, True, "incorrect_abstention"),
        ({"claims": ["malformed"]}, False, "invalid_structured_output"),
    ],
)
def test_sanitized_claim_diagnostic_stages(raw, expected_abstention, stage):
    diagnostic = pilot["claim_diagnostics"](
        raw,
        "violet",
        {"a" * 32},
        expected_abstention,
        "stop",
    )

    assert diagnostic["validation_stage"] == stage
    assert diagnostic["response_finish_reason"] == "stop"
    assert "value" not in diagnostic


def test_empty_evidence_is_diagnostic_abstention():
    diagnostic = pilot["claim_diagnostics"](
        {"claims": []}, "", set(), True, "not_requested"
    )

    assert diagnostic["validation_stage"] == "validated"
    assert diagnostic["expected_abstention"] is True
    assert diagnostic["actual_abstention"] is True


def test_incomplete_response_diagnostics():
    response = {
        "choices": [{"finish_reason": "length", "message": {"content": "ignored"}}]
    }

    assert pilot["response_finish_reason"](response) == "length"
    assert pilot["response_failure_stage"](response) == "incomplete_model_response"
    assert pilot["response_failure_stage"]({}) == "missing_completion_choices"


def test_diagnostics_do_not_serialize_claim_or_evidence_values():
    marker = "private-evidence-7d25d1f6"
    secret_value = "confidential answer"
    diagnostic = pilot["claim_diagnostics"](
        {
            "claims": [
                {"key": "answer", "value": secret_value, "sources": ["a" * 32]}
            ]
        },
        secret_value,
        {"a" * 32},
        False,
        "stop",
    )
    serialized = json.dumps(diagnostic)

    assert marker not in serialized
    assert secret_value not in serialized
    assert {"claim_count", "value_length", "citation_count"} <= diagnostic.keys()


@pytest.mark.parametrize(
    "failure,key,stage",
    [
        ("egress", "answer", "egress_rejection"),
        ("schema", "status", "answer_key_schema_rejection"),
    ],
)
def test_smoke_records_rejection_without_claim_values(
    monkeypatch, failure, key, stage
):
    marker = "private-marker-0123456789abcdef"

    def respond(req):
        if req.url.path == "/api/v1/models":
            return httpx.Response(
                200,
                json={
                    "models": [
                        {
                            "key": "qwen3-8b",
                            "size_bytes": 5027783968,
                            "quantization": {"name": "Q4_K_M"},
                            "loaded_instances": [{"config": {"context_length": 2048}}],
                        }
                    ]
                },
            )
        if req.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "qwen3-8b"}]})
        body = json.loads(req.content)
        if "response_format" not in body:
            answer = "violet"
        else:
            evidence = json.loads(body["messages"][1]["content"])["evidence"][0]
            answer = json.dumps(
                {
                    "claims": [
                        {
                            "key": key,
                            "value": evidence["text"],
                            "sources": [evidence["handle"]],
                        }
                    ]
                }
            )
        return httpx.Response(
            200,
            json={
                "model": "qwen3-8b",
                "choices": [
                    {"finish_reason": "stop", "message": {"content": answer}}
                ],
            },
        )

    monkeypatch.setenv("LM_STUDIO_MODEL", "qwen3-8b")
    report = {"calls": [], "verified": []}
    with httpx.Client(
        base_url=pilot["BASE"], transport=httpx.MockTransport(respond)
    ) as api:
        monkeypatch.setattr(endpoint, "client", lambda synthesis=False: api)
        with pytest.raises(RuntimeError, match=stage):
            pilot["exercise"](api, report, marker)

    assert report["diagnostics"][0]["validation_stage"] == stage
    assert report["diagnostics"][0]["structured_schema_validation_stage"] == (
        "validated" if failure == "egress" else "answer_key_schema_rejection"
    )
    if failure == "egress":
        assert report["diagnostics"][0]["validation_issue"] == "unexpected_answer_value"
    serialized = json.dumps(report)
    assert marker not in serialized
    assert "violet" not in serialized
