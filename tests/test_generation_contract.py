import json
from pathlib import Path

import httpx
import pytest

from fedrag.aggregation import aggregate
from fedrag.generation import (
    Silo,
    StructuredOutputError,
    generator,
)
from fedrag.retrieval import Store
from fedrag.schema import Packet, Query, Settings

HANDLE = "a" * 32


class StaticStore(Store):
    def __init__(self, evidence: str, disclose: bool = True):
        self.c = Settings(generator="endpoint", disclose=disclose, clients=1, k=1)
        self.evidence = evidence
        self.row = {"handle": HANDLE, "text": evidence}

    def search(self, q: str, rerank=None, *, timing: dict | None = None) -> list[dict]:
        return [self.row] if self.evidence else []

    def sources(self):
        return iter([self.evidence])


@pytest.fixture
def endpoint_factory(monkeypatch):
    clients = []

    def build(
        completion: dict,
        model_id: str = "fixture",
        expected_request_model: str | None = None,
        response_body: object | None = None,
        direct_answer: bool = False,
    ):
        requests = []

        def respond(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(
                    200, json={"data": [{"id": expected_request_model or model_id}]}
                )
            body = json.loads(request.content)
            requests.append(body)
            return httpx.Response(
                200,
                json=(
                    response_body
                    if response_body is not None
                    else {
                        "model": model_id,
                        "choices": [completion],
                    }
                ),
            )

        api = httpx.Client(
            base_url="http://127.0.0.1/v1",
            transport=httpx.MockTransport(respond),
        )
        clients.append(api)
        monkeypatch.setattr("fedrag.endpoint.client", lambda synthesis=False: api)
        monkeypatch.setenv("LM_STUDIO_MODEL", expected_request_model or model_id)
        config = Settings(generator="endpoint", disclose=True, clients=1, k=1)
        return generator(config, direct_answer=direct_answer), requests

    yield build
    for api in clients:
        api.close()


def completion(content: str, finish_reason: str = "stop") -> dict:
    return {"finish_reason": finish_reason, "message": {"content": content}}


def claims(*items: dict) -> str:
    return json.dumps({"claims": list(items)})


def claim(key: str = "answer", value: str = "violet", sources=None) -> dict:
    return {"key": key, "value": value, "sources": [HANDLE] if sources is None else sources}


def resolve_schema_ref(schema: dict, value: dict) -> dict:
    ref = value.get("$ref")
    if ref is None:
        return value
    assert isinstance(ref, str) and ref.startswith("#/")
    target = schema
    for part in ref[2:].split("/"):
        target = target[part]
    return target


def ask(generate, evidence: str, query: str = "What color is the beacon?") -> Packet:
    store = StaticStore(evidence)
    return Silo(0, store, generate).ask(Query(id="q", query=query))


def test_valid_answer_includes_versioned_prompt_and_qwen_no_think(endpoint_factory):
    generate, requests = endpoint_factory(
        completion(claims(claim())), model_id="qwen3-8b"
    )
    evidence = "The beacon is violet."
    packet = ask(generate, evidence)

    system = requests[0]["messages"][0]["content"]
    assert Path("prompts/local.v2").read_text() in system
    assert "/no_think" in system
    assert packet.claims[0].key == "answer"
    assert packet.claims[0].value == "violet"
    assert packet.claims[0].sources == [HANDLE]


def test_direct_answer_schema_and_valid_citation(endpoint_factory):
    generate, requests = endpoint_factory(
        completion(claims(claim())), direct_answer=True
    )
    evidence = "The beacon is violet."
    packet = ask(generate, evidence)

    schema = requests[0]["response_format"]["json_schema"]["schema"]
    claims_schema = resolve_schema_ref(schema, schema["properties"]["claims"]["items"])
    key_schema = resolve_schema_ref(
        schema, claims_schema["properties"]["key"]
    )
    assert key_schema["enum"] == ["answer"]
    assert "const" not in key_schema
    assert key_schema["type"] == "string"
    assert schema["properties"]["claims"]["maxItems"] == 1
    system = requests[0]["messages"][0]["content"]
    assert "direct-answer.v1" in system
    assert "key \"answer\"" in system
    assert packet.claims[0].key == "answer"
    assert packet.claims[0].sources == [HANDLE]


@pytest.mark.parametrize("key", ["status", "result", "response"])
def test_direct_answer_rejects_noncanonical_key(endpoint_factory, key):
    generate, _ = endpoint_factory(
        completion(claims(claim(key=key))), direct_answer=True
    )

    with pytest.raises(StructuredOutputError) as error:
        generate(
            "What color is the beacon?",
            [{"handle": HANDLE, "text": "The beacon is violet."}],
        )

    assert error.value.stage == "answer_key_schema_rejection"
    assert "violet" not in str(error.value)


def test_direct_answer_empty_claims_abstain(endpoint_factory):
    generate, _ = endpoint_factory(completion(claims()), direct_answer=True)

    assert ask(generate, "The beacon is unclear.").abstain


@pytest.mark.parametrize(
    "sources,stage",
    [([], "missing_citation"), (["b" * 32], None)],
)
def test_direct_answer_citations_remain_required(endpoint_factory, sources, stage):
    generate, _ = endpoint_factory(
        completion(claims(claim(sources=sources))), direct_answer=True
    )

    if stage is not None:
        with pytest.raises(StructuredOutputError) as error:
            generate(
                "What color is the beacon?",
                [{"handle": HANDLE, "text": "The beacon is violet."}],
            )
        assert error.value.stage == stage
    else:
        assert ask(generate, "The beacon is violet.").abstain


def test_direct_answer_contract_validates_mock_generator():
    generate = generator(Settings(generator="mock"), direct_answer=True)

    answer = generate(
        "What color is the beacon?", [{"handle": HANDLE, "text": "The beacon glows blue."}]
    )
    abstention = generate("What color is the beacon?", [])

    assert answer["claims"] == [claim(value="blue")]
    assert abstention["claims"] == []


def test_direct_answer_contract_rejects_invalid_mock_output(monkeypatch):
    monkeypatch.setattr(
        "fedrag.generation.mock",
        lambda q, evidence: {"claims": [claim(key="status")]},
    )
    generate = generator(Settings(generator="mock"), direct_answer=True)

    with pytest.raises(StructuredOutputError) as error:
        generate("What color is the beacon?", [{"handle": HANDLE, "text": "beacon"}])

    assert error.value.stage == "answer_key_schema_rejection"


def test_wrong_claim_key_is_not_aggregated(endpoint_factory):
    generate, _ = endpoint_factory(completion(claims(claim(key="status"))))
    query = Query(id="q", query="What color is the beacon?")
    packet = ask(generate, "The beacon is violet.")

    assert packet.claims[0].key == "status"
    assert aggregate(query, [packet])["abstain"]


def test_incorrect_answer_is_not_rewritten(endpoint_factory):
    generate, _ = endpoint_factory(completion(claims(claim(value="teal"))))
    packet = ask(generate, "The beacon is violet.")

    assert packet.claims[0].value == "teal"


def test_unrelated_additional_claim_remains_structured(endpoint_factory):
    generate, requests = endpoint_factory(
        completion(
            claims(
                claim(value="blue"),
                claim(key="garden color", value="green"),
            )
        )
    )
    packet = ask(generate, "The beacon is blue. The garden is green.")

    assert [item.key for item in packet.claims] == ["answer", "garden color"]
    schema = requests[0]["response_format"]["json_schema"]["schema"]
    claim_schema = resolve_schema_ref(schema, schema["properties"]["claims"]["items"])
    key_schema = resolve_schema_ref(schema, claim_schema["properties"]["key"])
    assert "enum" not in key_schema


def test_answer_changes_with_evidence(endpoint_factory):
    generate, _ = endpoint_factory(completion(claims(claim(value="teal"))))
    packet = ask(generate, "The beacon is teal.")

    assert packet.claims[0].value == "teal"


def test_empty_evidence_abstains_without_completion(endpoint_factory):
    generate, requests = endpoint_factory(completion(claims()))
    packet = ask(generate, "")

    assert packet.abstain
    assert requests == []


def test_fabricated_handle_is_rejected(endpoint_factory):
    generate, _ = endpoint_factory(
        completion(claims(claim(sources=["b" * 32])))
    )
    packet = ask(generate, "The beacon is violet.")

    assert packet.abstain


def test_missing_citation_is_rejected(endpoint_factory):
    generate, _ = endpoint_factory(completion(claims(claim(sources=[]))))
    packet = ask(generate, "The beacon is violet.")

    assert packet.abstain


def test_missing_citation_has_safe_validation_stage(endpoint_factory):
    generate, _ = endpoint_factory(completion(claims(claim(sources=[]))))

    with pytest.raises(StructuredOutputError) as error:
        generate("What color is the beacon?", [{"handle": HANDLE, "text": "The beacon is violet."}])

    assert error.value.stage == "missing_citation"


def test_truncated_response_is_rejected(endpoint_factory):
    generate, _ = endpoint_factory(
        completion(claims(claim()), finish_reason="length")
    )
    packet = ask(generate, "The beacon is violet.")

    assert packet.abstain


def test_malformed_structured_json_is_rejected(endpoint_factory):
    generate, _ = endpoint_factory(completion('{"claims":'))
    packet = ask(generate, "The beacon is violet.")

    assert packet.abstain


def test_privacy_marker_is_rejected(endpoint_factory):
    marker = "private-marker-0123456789abcdef"
    generate, _ = endpoint_factory(completion(claims(claim(value=marker))))
    packet = ask(generate, marker)

    assert packet.abstain
    assert marker not in packet.model_dump_json()


@pytest.mark.parametrize(
    "response_body",
    [
        [],
        {"model": "fixture"},
        {"model": "fixture", "choices": []},
        {"model": "fixture", "choices": [{"finish_reason": "stop"}]},
        {
            "model": "fixture",
            "choices": [{"finish_reason": "stop", "message": {"content": ""}}],
        },
    ],
)
def test_incomplete_endpoint_response_is_rejected(endpoint_factory, response_body):
    generate, _ = endpoint_factory({}, response_body=response_body)
    packet = ask(generate, "The beacon is violet.")

    assert packet.abstain


def test_general_factual_question_is_not_parcel_specific(endpoint_factory):
    generate, _ = endpoint_factory(completion(claims(claim(value="Paris"))))
    packet = ask(
        generate,
        "Paris is the capital of France.",
        query="What is the capital of France?",
    )

    assert packet.claims[0].value == "Paris"
