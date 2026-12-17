"""Opt-in synthetic Qwen smoke test for the Windows LM Studio host from WSL."""

import argparse
import json
import resource
import subprocess
import tempfile
import threading
import time
import uuid
from pathlib import Path
from unittest.mock import patch

import httpx

from fedrag import endpoint
from fedrag.aggregation import aggregate
from fedrag.generation import (
    DIRECT_ANSWER_CONTRACT_VERSION,
    Silo,
    generation_schema,
    generator,
    schema_fingerprint,
)
from fedrag.privacy import EgressGuard
from fedrag.retrieval import Encoder, Store
from fedrag.schema import Document, Packet, Query, Settings

MODEL = "qwen3-8b"
BASE = "http://127.0.0.1:1234/v1"
QUESTION = Query(id="parcel", query="What is the status of parcel M31?")
MIN_KIB = 7.03 * 1024**2


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise RuntimeError(reason)


def windows(command: str) -> str:
    return subprocess.check_output(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
        text=True,
        timeout=20,
        stderr=subprocess.DEVNULL,
    ).strip()


def available_kib() -> int:
    return int(windows("(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"))


def preflight(home: Path) -> None:
    prefs = json.loads((home / ".internal/http-server-config.json").read_text())
    for key in ("cors", "verbose", "logSensitiveData", "logIncomingTokens"):
        require(prefs.get(key) is False, "Unsafe or missing server preference")
    require(prefs.get("fileLoggingMode") == "off", "File logging must be off")
    binding = windows("""
    $s=@(Get-NetTCPConnection -State Listen -LocalPort 1234 -ErrorAction Stop)
    if ($s.Count -eq 1 -and $s[0].LocalAddress -eq "127.0.0.1" -and
        (Get-Process -Id $s[0].OwningProcess).ProcessName -eq "LM Studio") { "ok" }
    """)
    require(binding == "ok", "Check Windows LM Studio listener")
    require(
        not subprocess.check_output(["ss", "-Hltn", "sport = :1234"]),
        "Unexpected Linux listener",
    )


def instance(api: httpx.Client) -> list:
    data = endpoint.request(
        api, "GET", "http://127.0.0.1:1234/api/v1/models", timeout=5
    )
    matches = [m for m in data["models"] if m["key"] == MODEL]
    require(len(matches) == 1, "Expected one installed Qwen3-8B model")
    model = matches[0]
    require(
        model["quantization"]["name"] == "Q4_K_M" and model["size_bytes"] == 5027783968,
        "Installed model mismatch",
    )
    return model["loaded_instances"]


def content(result: dict) -> str:
    if not isinstance(result, dict):
        raise RuntimeError("Invalid completion response")
    if result.get("model") != MODEL:
        raise RuntimeError("Wrong response model")
    choices = result.get("choices")
    if not isinstance(choices, list) or not choices:
        raise RuntimeError("Missing completion choices")
    choice = choices[0]
    if not isinstance(choice, dict):
        raise RuntimeError("Invalid completion choice")
    if choice.get("finish_reason") != "stop":
        raise RuntimeError("Incomplete model response")
    message = choice.get("message")
    if not isinstance(message, dict):
        raise RuntimeError("Missing completion message")
    answer = message.get("content")
    if not isinstance(answer, str) or not answer.strip():
        raise RuntimeError("Missing final answer")
    return answer.strip()


def response_finish_reason(result: dict) -> str:
    if not isinstance(result, dict):
        return "missing"
    choices = result.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        return "missing"
    reason = choices[0].get("finish_reason")
    return (
        reason
        if isinstance(reason, str) and reason in {"stop", "length", "content_filter"}
        else "other"
    )


def response_failure_stage(result: dict) -> str | None:
    if not isinstance(result, dict):
        return "invalid_completion_response"
    choices = result.get("choices")
    if not isinstance(choices, list) or not choices:
        return "missing_completion_choices"
    choice = choices[0]
    if not isinstance(choice, dict):
        return "invalid_completion_choice"
    if choice.get("finish_reason") != "stop":
        return "incomplete_model_response"
    message = choice.get("message")
    if not isinstance(message, dict) or not isinstance(message.get("content"), str):
        return "missing_message_content"
    if not message["content"].strip():
        return "empty_model_response"
    return None


def claim_diagnostics(
    raw: dict,
    expected: str,
    handles: set[str],
    expected_abstention: bool,
    finish_reason: str,
) -> dict:
    claims = raw.get("claims") if isinstance(raw, dict) else None
    valid_shape = isinstance(claims, list) and all(
        isinstance(claim, dict)
        and isinstance(claim.get("key"), str)
        and isinstance(claim.get("value"), str)
        and isinstance(claim.get("sources"), list)
        and all(isinstance(handle, str) for handle in claim["sources"])
        for claim in (claims or [])
    )
    claim_count = len(claims) if isinstance(claims, list) else 0
    if not valid_shape:
        claims = []
    assert isinstance(claims, list)
    citation_count = sum(len(claim["sources"]) for claim in claims)
    key_matches = bool(claims) and all(claim["key"] == "answer" for claim in claims)
    value_matches = (
        not claims
        if expected_abstention
        else len(claims) == 1 and claims[0]["value"].casefold() == expected.casefold()
    )
    citation_valid = all(
        bool(claim["sources"]) and all(handle in handles for handle in claim["sources"])
        for claim in claims
    )
    if not valid_shape:
        stage = "invalid_structured_output"
    elif not expected_abstention and not claims:
        stage = "empty_claims_answerable"
    elif expected_abstention and claims:
        stage = "incorrect_abstention"
    elif len(claims) != int(not expected_abstention):
        stage = "unexpected_claim_count"
    elif claims and not key_matches:
        stage = "unexpected_claim_key"
    elif claims and not value_matches:
        stage = "unexpected_answer_value"
    elif claims and not citation_count:
        stage = "missing_citation"
    elif claims and not citation_valid:
        stage = "invalid_citation"
    else:
        stage = "validated"
    return {
        "claim_count": claim_count,
        "key_matches_expected": key_matches,
        "value_matches_expected": value_matches,
        "value_length": max((len(c["value"]) for c in claims), default=0),
        "citation_count": citation_count,
        "citation_valid": citation_valid,
        "expected_abstention": expected_abstention,
        "actual_abstention": not claims,
        "response_finish_reason": finish_reason,
        "validation_stage": stage,
    }


def check_packet(
    packet: Packet,
    store: Store,
    expected: str,
    marker: str,
    diagnostic: dict,
) -> None:
    frame = packet.model_dump_json()
    require(marker.casefold() not in frame.casefold(), "Marker in packet")
    clean = Packet.model_validate_json(frame)
    require(
        clean.model_version == "endpoint" and clean.client_id == 0,
        "Wrong packet origin",
    )
    diagnostic["actual_abstention"] = clean.abstain
    if diagnostic["validation_stage"] != "validated":
        raise RuntimeError(
            f"Structured claim validation failed: {diagnostic['validation_stage']}"
        )
    for claim in clean.claims:
        for handle in claim.sources:
            row = store.resolve(handle)
            require(
                row is not None and marker in row["text"] and expected in row["text"],
                "Citation did not resolve at the originating silo",
            )
    output = aggregate(QUESTION, [clean])
    require(
        output["answer"] == expected and output["abstain"] == (not expected),
        "Incorrect aggregate",
    )


def exercise(api: httpx.Client, report: dict, marker: str) -> None:
    calls = report["calls"]
    original = endpoint.request

    def measured(client: httpx.Client, method: str, path: str, **kwargs) -> dict:
        if method == "GET":
            return original(client, method, path, **kwargs)
        require(
            str(client.base_url).rstrip("/") == BASE and path == "chat/completions",
            "Unexpected destination",
        )
        body = kwargs.get("json")
        response_format = (
            body.get("response_format") if isinstance(body, dict) else None
        )
        json_schema = (
            response_format.get("json_schema")
            if isinstance(response_format, dict)
            else None
        )
        schema = json_schema.get("schema") if isinstance(json_schema, dict) else None
        if response_format is not None:
            require(
                isinstance(schema, dict) and schema == generation_schema(True),
                "Direct-answer schema mismatch",
            )
        require(len(instance(api)) == 1, "Model no longer resident")
        item: dict = {"completed": False}
        if isinstance(schema, dict):
            item.update(
                generation_contract_version=DIRECT_ANSWER_CONTRACT_VERSION,
                answer_key_constraint_enabled=True,
                schema_fingerprint=schema_fingerprint(schema),
                structured_schema_validation_stage="pending",
            )
        calls.append(item)
        start = time.monotonic()
        result = original(client, method, path, **kwargs)
        item["seconds"] = round(time.monotonic() - start, 3)
        item["response_finish_reason"] = response_finish_reason(result)
        if stage := response_failure_stage(result):
            item["validation_stage"] = stage
        usage = result.get("usage") if isinstance(result, dict) else {}
        if not isinstance(usage, dict):
            usage = {}
        item.update(
            completed=True,
            model=MODEL,
            finish_reason=item["response_finish_reason"],
            tokens={
                k: usage.get(k)
                for k in ("prompt_tokens", "completion_tokens", "total_tokens")
            },
        )
        return result

    passage = "Parcel L17 has status amber. Parcel M31 has status {}."
    result = measured(
        api,
        "POST",
        "chat/completions",
        json={
            "model": MODEL,
            "temperature": 0,
            "max_tokens": 64,
            "stream": False,
            "messages": [
                {"role": "system", "content": "Reply with one status word. /no_think"},
                {
                    "role": "user",
                    "content": passage.format("violet") + " " + QUESTION.query,
                },
            ],
        },
    )
    require(content(result).casefold() == "violet", "Incorrect direct answer")
    report["direct"] = "verified"
    report["direct_answer_matches_expected"] = True
    config = Settings(
        generator="endpoint", disclose=True, clients=1, k=1, max_tokens=256
    )
    with (
        tempfile.TemporaryDirectory() as tmp,
        patch.object(endpoint, "request", measured),
    ):
        generate = generator(config, direct_answer=True)
        encoder = Encoder(config)
        for expected in ("violet", "teal", ""):
            store = Store(Path(tmp) / ("evidence" if expected else "empty"), config)
            try:
                if expected:
                    store.ingest(
                        [
                            Document(
                                id="parcel",
                                text=passage.format(expected) + " " + marker,
                            )
                        ]
                    )
                store.build(encoder)
                before = len(calls)
                expected_abstention = not expected
                diagnostic: dict = {}

                def observed_generate(q: str, evidence: list[dict]) -> dict:
                    try:
                        raw = generate(q, evidence)
                    except (ValueError, TypeError, KeyError, IndexError) as exc:
                        if not diagnostic:
                            latest = calls[-1] if len(calls) > before else {}
                            stage = getattr(exc, "stage", None)
                            if stage not in {
                                "missing_citation",
                                "invalid_structured_output",
                                "answer_key_schema_rejection",
                            }:
                                stage = latest.get(
                                    "validation_stage", "invalid_structured_output"
                                )
                            if len(calls) > before:
                                latest["structured_schema_validation_stage"] = stage
                            diagnostic.update(
                                claim_count=None,
                                key_matches_expected=None,
                                value_matches_expected=None,
                                value_length=None,
                                citation_count=None,
                                citation_valid=None,
                                expected_abstention=expected_abstention,
                                actual_abstention=True,
                                response_finish_reason=latest.get(
                                    "response_finish_reason", "missing"
                                ),
                                validation_stage=stage,
                                structured_schema_validation_stage=stage,
                                generation_contract_version=latest.get(
                                    "generation_contract_version",
                                    DIRECT_ANSWER_CONTRACT_VERSION,
                                ),
                                answer_key_constraint_enabled=latest.get(
                                    "answer_key_constraint_enabled", True
                                ),
                                schema_fingerprint=latest.get("schema_fingerprint"),
                            )
                        raise
                    if len(calls) > before:
                        calls[-1]["structured_schema_validation_stage"] = "validated"
                    diagnostic.update(
                        claim_diagnostics(
                            raw,
                            expected,
                            {row["handle"] for row in evidence},
                            expected_abstention,
                            calls[-1].get("response_finish_reason", "missing"),
                        )
                    )
                    diagnostic.update(
                        structured_schema_validation_stage="validated",
                        generation_contract_version=DIRECT_ANSWER_CONTRACT_VERSION,
                        answer_key_constraint_enabled=True,
                        schema_fingerprint=(
                            calls[-1].get("schema_fingerprint")
                            if len(calls) > before
                            else None
                        ),
                    )
                    return raw

                approve = EgressGuard.approve

                def observed_approve(
                    guard: EgressGuard,
                    raw: dict,
                    handles: set[str],
                    sources,
                    client: int,
                    qid: str,
                ) -> Packet:
                    try:
                        return approve(guard, raw, handles, sources, client, qid)
                    except (ValueError, TypeError, KeyError, IndexError):
                        diagnostic["validation_issue"] = diagnostic.get(
                            "validation_stage"
                        )
                        diagnostic["validation_stage"] = "egress_rejection"
                        raise

                with patch.object(EgressGuard, "approve", observed_approve):
                    packet = Silo(0, store, observed_generate).ask(QUESTION)
                require(
                    len(calls) - before == int(bool(expected)),
                    "Unexpected completion count",
                )
                if not diagnostic:
                    diagnostic.update(
                        claim_diagnostics(
                            {"claims": packet.model_dump()["claims"]},
                            expected,
                            set(),
                            expected_abstention,
                            "not_requested",
                        )
                    )
                    diagnostic.update(
                        structured_schema_validation_stage="not_requested",
                        generation_contract_version=DIRECT_ANSWER_CONTRACT_VERSION,
                        answer_key_constraint_enabled=True,
                        schema_fingerprint=schema_fingerprint(generation_schema(True)),
                    )
                diagnostic["actual_abstention"] = packet.abstain
                report.setdefault("diagnostics", []).append(diagnostic.copy())
                check_packet(packet, store, expected, marker, diagnostic)
                report["verified"].append(
                    "abstention"
                    if expected_abstention
                    else "initial_answer"
                    if expected == "violet"
                    else "changed_evidence_answer"
                )
            finally:
                store.db.close()


def log_offsets(folder: Path) -> dict[Path, int]:
    require(folder.is_dir(), "Server log directory unavailable")
    return {p: p.stat().st_size for p in folder.rglob("*") if p.is_file()}


def scan_new_logs(folder: Path, offsets: dict[Path, int], marker: str) -> int:
    current = log_offsets(folder)
    require(
        all(current.get(p, -1) >= n for p, n in offsets.items()),
        "Log rotation prevented verification",
    )
    total = 0
    for path, size in current.items():
        start = offsets.get(path, 0)
        if size > start:
            with path.open("rb") as stream:
                stream.seek(start)
                new = stream.read(size - start)
            require(marker.encode() not in new.lower(), "Marker in new server logs")
            total += len(new)
    return total


def monitor(stop: threading.Event, readings: list[int]) -> None:
    while not stop.wait(1):
        try:
            readings.append(available_kib())
        except (OSError, ValueError, subprocess.SubprocessError):
            return


def run(report: dict, confirmed: bool) -> None:
    home = (
        Path(
            subprocess.check_output(
                ["wslpath", "-u", windows("$env:USERPROFILE")], text=True
            ).strip()
        )
        / ".lmstudio"
    )
    preflight(home)
    require(endpoint.model_id() == MODEL, "Check LM_STUDIO_MODEL")
    with endpoint.client() as api:
        require(str(api.base_url).rstrip("/") == BASE, "Check LM_STUDIO_BASE_URL")
        require(not instance(api), "An instance already exists; skipping cold load")
        require(MODEL in endpoint.models_available(api), "Model unavailable")
        total = int(
            windows("(Get-CimInstance Win32_OperatingSystem).TotalVisibleMemorySize")
        )
        samples = report["available_kib"]
        for _ in range(3):
            samples.append(available_kib())
            if samples[-1] < MIN_KIB:
                raise RuntimeError("Insufficient Windows RAM")
            time.sleep(1)
        require(confirmed, "Confirm active desktop privacy controls before inference")
        require(available_kib() >= MIN_KIB, "Insufficient Windows RAM")
        require(not instance(api), "A model instance appeared during preflight")
        report["status"] = "failed"
        stop = threading.Event()
        readings: list[int] = []
        watcher = threading.Thread(target=monitor, args=(stop, readings), daemon=True)
        watcher.start()
        try:
            validate(home, api, report)
        finally:
            stop.set()
            watcher.join()
            report["minimum_available_kib"] = min(readings, default=None)
            report["memory_samples"] = len(readings)
            if readings:
                report["sampled_peak_windows_used_kib"] = total - min(readings)


def load_instance(home: Path, api: httpx.Client) -> None:
    subprocess.run(
        [
            str(home / "bin/lms.exe"),
            "load",
            MODEL,
            "--context-length",
            "2048",
            "--parallel",
            "1",
            "--ttl",
            "600",
        ],
        check=True,
        timeout=240,
        stdin=subprocess.DEVNULL,
        capture_output=True,
    )
    preflight(home)
    loaded = instance(api)
    require(
        len(loaded) == 1 and loaded[0]["config"]["context_length"] == 2048,
        "Unexpected loaded context",
    )


def validate(home: Path, api: httpx.Client, report: dict) -> None:
    load_instance(home, api)
    report["active_context"] = 2048
    marker = uuid.uuid4().hex
    folder = home / "server-logs"
    offsets = log_offsets(folder)
    try:
        exercise(api, report, marker)
    finally:
        time.sleep(1)
        report["new_log_bytes_checked"] = scan_new_logs(folder, offsets, marker)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--confirm-privacy",
        action="store_true",
        help="Confirm redaction on, content/token/verbose/disk logging, LAN, CORS and both MCP options off",
    )
    args = parser.parse_args()
    report: dict = dict(
        privacy_confirmed=args.confirm_privacy,
        model=MODEL,
        quantization="Q4_K_M",
        requested_context=2048,
        parallel=1,
        calls=[],
        verified=[],
        available_kib=[],
        status="blocked",
    )
    dest = Path("results") / uuid.uuid4().hex
    dest.mkdir(parents=True)
    start = time.monotonic()
    try:
        run(report, args.confirm_privacy)
        report["status"] = "passed"
    except Exception as exc:
        report["reason"] = str(exc) if type(exc) is RuntimeError else type(exc).__name__
    finally:
        report.update(
            elapsed_seconds=round(time.monotonic() - start, 3),
            peak_python_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        )
        (dest / "report.json").write_text(json.dumps(report, indent=2))
        print(
            dest,
            report["status"],
            report.get("reason", ""),
            len(report["calls"]),
            "completion attempts",
        )
    if report["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
