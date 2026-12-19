import hashlib
import json
import os
import time
from enum import Enum
from pathlib import Path
from typing import Protocol

import httpx
import torch
from pydantic import ValidationError

from . import endpoint
from .grounding import CONTRACT, MINIMAL_CONTRACT
from .privacy import EgressGuard
from .retrieval import Store
from .schema import DirectAnswerOutput, Output, Packet, Query, Settings, models


class LocalGenerator(Protocol):
    def __call__(self, q: str, evidence: list[dict]) -> dict: ...


DIRECT_ANSWER_CONTRACT_VERSION = "direct-answer.v1"


class StructuredOutputError(ValueError):
    def __init__(self, stage: str):
        self.stage = stage
        super().__init__("Invalid structured model output")


def generation_schema(direct_answer: bool = False) -> dict:
    schema = (
        DirectAnswerOutput.model_json_schema()
        if direct_answer
        else Output.model_json_schema()
    )
    if direct_answer:
        key_schema = schema["$defs"]["DirectAnswerClaim"]["properties"]["key"]
        key_schema.pop("const")
        key_schema["enum"] = ["answer"]
    return schema


def schema_fingerprint(schema: dict) -> str:
    encoded = json.dumps(schema, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def validated_output(data: object, direct_answer: bool = False) -> dict:
    contract = DirectAnswerOutput if direct_answer else Output
    try:
        validated = contract.model_validate(data)
    except ValidationError as exc:
        errors = exc.errors(include_input=False)
        missing_citation = any(
            error["loc"][-1:] == ("sources",)
            and error["type"] in {"missing", "too_short"}
            for error in errors
        )
        answer_key_rejected = direct_answer and any(
            error["loc"][-1:] == ("key",) and error["type"] == "literal_error"
            for error in errors
        )
        if missing_citation:
            stage = "missing_citation"
        elif answer_key_rejected:
            stage = "answer_key_schema_rejection"
        else:
            stage = "invalid_structured_output"
        raise StructuredOutputError(stage) from None
    return Output.model_validate(validated.model_dump()).model_dump()


def completion_content(response: dict) -> str:
    if not isinstance(response, dict):
        raise ValueError("Invalid completion response")
    choices = response.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ValueError("Missing completion choices")
    choice = choices[0]
    if not isinstance(choice, dict):
        raise ValueError("Invalid completion choice")
    if choice.get("finish_reason") != "stop":
        raise ValueError("Incomplete model response")
    message = choice.get("message")
    if not isinstance(message, dict):
        raise ValueError("Missing completion message")
    content = message.get("content")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Missing completion content")
    return content.strip()


def mock(q: str, evidence: list[dict]) -> dict:
    if "beacon" in q.lower():
        for r in evidence:
            if "beacon glows blue" in r["text"].lower():
                return {
                    "claims": [dict(key="answer", value="blue", sources=[r["handle"]])]
                }
    return {"claims": []}


def causal(key: str, device: str):
    from transformers import AutoModelForCausalLM, AutoTokenizer

    name, rev, *_ = models[key]
    opts = dict(revision=rev, local_files_only=True)
    model: torch.nn.Module = AutoModelForCausalLM.from_pretrained(
        name, **opts, dtype="auto"
    )
    return AutoTokenizer.from_pretrained(name, **opts), model.to(device).eval()


def reranker(c: Settings):
    tok, model = causal("reranker", c.device)

    @torch.inference_mode()
    def score(q: str, d: str) -> float:
        s = (
            '<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct provided. Note that the answer can only be "yes" or "no".<|im_end|>\n<|im_start|>user\n<Instruct>: Retrieve relevant passages that answer the query\n<Query>: '
            + q
            + "\n<Document>: "
            + d
            + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
        )
        logits = model(**tok(s, return_tensors="pt").to(c.device)).logits[0, -1]
        return float(logits[tok.convert_tokens_to_ids(["no", "yes"])].softmax(0)[1])

    return score


def system_prompt(
    schema: dict,
    *,
    synthesis: bool,
    direct_answer: bool,
    qwen: bool,
    grounded: bool = False,
    minimal: bool = False,
) -> str:
    template = Path(
        "prompts",
        (
            "synthesis.v1"
            if synthesis
            else "minimal.v3"
            if minimal
            else "grounded.v2"
            if grounded
            else "local.v2"
        ),
    ).read_text()
    system = template
    if direct_answer:
        system += (
            "\nDirect-answer contract "
            + (
                MINIMAL_CONTRACT
                if minimal
                else CONTRACT
                if grounded
                else DIRECT_ANSWER_CONTRACT_VERSION
            )
            + ': return at most one claim with key "answer", or empty claims '
            "when the evidence is insufficient."
        )
    system += "\n" + json.dumps(schema)
    if qwen and not synthesis:
        system += "\n/no_think"
    return system


def generator(
    c: Settings,
    synthesis: bool = False,
    *,
    direct_answer: bool = False,
    grounded: bool = False,
    minimal: bool = False,
    local_api: httpx.Client | None = None,
    local_model: str | None = None,
    metrics: dict | None = None,
) -> LocalGenerator:
    if minimal and not grounded:
        raise ValueError("Minimal generation requires grounding")
    if grounded and (not direct_answer or c.generator != "endpoint"):
        raise ValueError("Grounding requires direct endpoint generation")
    if synthesis and direct_answer:
        raise ValueError("direct-answer contract is not available for synthesis")
    if c.generator == "mock" and not synthesis:
        if not direct_answer:
            return mock

        def generate_mock(q: str, evidence: list[dict]) -> dict:
            return validated_output(mock(q, evidence), direct_answer=True)

        return generate_mock
    schema = generation_schema(direct_answer)
    remote = synthesis or c.generator == "endpoint"
    if remote:
        api = local_api if local_api is not None else endpoint.client(synthesis)
        model_id = (
            local_model if local_model is not None else endpoint.model_id(synthesis)
        )
        if synthesis and not os.getenv("SYNTH_REVISION"):
            raise ValueError("declare synthesis revision")
        if model_id not in endpoint.models_available(api):
            raise ValueError(
                "Configured model unavailable. Use the exact listed model ID."
            )
    else:
        tok, model = causal("generator", c.device)

    system = system_prompt(
        schema,
        synthesis=synthesis,
        direct_answer=direct_answer,
        grounded=grounded,
        minimal=minimal,
        qwen=remote and "qwen3" in model_id.casefold(),
    )

    @torch.inference_mode()
    def generate(q: str, evidence: list[dict]) -> dict:
        messages = [
            dict(role="system", content=system),
            dict(role="user", content=json.dumps(dict(question=q, evidence=evidence))),
        ]
        if remote:
            if metrics is not None:
                start = time.perf_counter()
                metrics["completion_attempts"] += 1
                metrics["prompt_sha256"] = hashlib.sha256(system.encode()).hexdigest()
            res = endpoint.request(
                api,
                "POST",
                "chat/completions",
                json=dict(
                    model=model_id,
                    messages=messages,
                    temperature=0,
                    max_tokens=c.max_tokens,
                    response_format={
                        "type": "json_schema",
                        "json_schema": {
                            "name": (
                                "direct_answer_claims" if direct_answer else "claims"
                            ),
                            "schema": schema,
                        },
                    },
                ),
            )
            if metrics is not None:
                metrics["completion_s"] = time.perf_counter() - start
                metrics["completion_responses"] = 1
                if not isinstance(res, dict):
                    raise ValueError("Invalid response")
                usage = res.get("usage")
                if not isinstance(usage, dict):
                    usage = {}
                for field in ("prompt_tokens", "completion_tokens"):
                    count = usage.get(field)
                    metrics[field] = (
                        count if type(count) is int and count >= 0 else None
                    )
                if res.get("truncated") is True:
                    raise ValueError("Truncated context")
                if res.get("model") != model_id:
                    raise ValueError("Unexpected completion model")
            raw = completion_content(res)
        else:
            s = tok.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=False,
            )
            x = tok(s, return_tensors="pt").to(c.device)
            y = model.generate(**x, do_sample=False, max_new_tokens=c.max_tokens)
            raw = tok.decode(y[0, x.input_ids.shape[1] :], skip_special_tokens=True)
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            raise StructuredOutputError("invalid_structured_output") from None
        return validated_output(data, direct_answer)

    return generate


class RejectedPacket(ValueError):
    """A local output failed disclosure policy."""

    def __init__(self, reason: str = "other_egress_rejection"):
        super().__init__("Local disclosure check failed")
        self.reason = reason
        self.diagnostics: dict[str, str] = {}


class Silo:
    def __init__(self, i: int, store: Store, generate: LocalGenerator, rank=None):
        self.i, self.store, self.generate, self.rank = i, store, generate, rank

    def ask(self, q: Query) -> Packet:
        rows = self.store.search(q.query, self.rank)[: self.store.c.k]
        try:
            return self.answer(q, rows)
        except (ValueError, TypeError, KeyError, IndexError):
            return Packet(
                client_id=self.i,
                query_id=q.id,
                claims=[],
                model_version=self.store.c.generator,
            )

    def answer(self, q: Query, rows: list) -> Packet:
        """Apply the same local contract and guard to live or staged rows."""
        evidence = [dict(handle=r["handle"], text=r["text"]) for r in rows]
        raw = self.generate(q.query, evidence) if evidence else {"claims": []}
        try:
            return EgressGuard(self.store.c).approve(
                raw, {r["handle"] for r in rows}, self.store.sources(), self.i, q.id
            )
        except ValueError as exc:
            reason = getattr(exc, "reason", None)
            safe_reason = (
                str(reason.value)
                if isinstance(reason, Enum)
                else "other_egress_rejection"
            )
            error = RejectedPacket(safe_reason)
            error.diagnostics = getattr(exc, "diagnostics", {})
            raise error from exc
