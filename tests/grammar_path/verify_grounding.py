"""CPU-only V4 versus source-bound literal gate. No downloads or generation."""

import argparse
import hashlib
import json
import re
import resource
import subprocess
import sys
import tempfile
from itertools import permutations
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import generation_grounding as grounding  # noqa: E402
from behavior.design import GRAMMARS  # noqa: E402

from grammar_path import verify  # noqa: E402

ORDERED = "e964bcaada5642b63d0b229a7e3ba6166b38e9c8dd188a4cba07bdbca79b8c7d"
EFFECTIVE = "fc7f23971585e7a4671d96a9dfcbc2a0aafe62c8937c7a2d125e4c707557a35c"
FIELDS = ("key", "passage", "literal_span")


def compact(data) -> bytes:
    return json.dumps(data, separators=(",", ":")).encode()


def cases(n: int):
    """Class 0 is masked, 1 viable prefix, 2 accepted with EOS."""
    yield next(verify.cases(n, 0))  # identical genuine empty
    response = dict(
        evidence_status="sufficient_single_passage",
        support_check=dict.fromkeys(verify.arch_b.SUPPORT_FLAGS, True),
        claims=[dict(key="answer")],
    )
    prefix = compact(response).decode().removesuffix("}]}")
    for i in range(7):
        # Deliberately absent from all rows. Copying is a separate client check.
        fields = dict(key="answer", passage=f"P{i}", literal_span="Jo Rell")
        for order in permutations(FIELDS):
            response["claims"] = [{k: fields[k] for k in order}]
            for sep in ((",", ":"), (", ", ": ")):
                yield (
                    json.dumps(response, separators=sep),
                    (2 if order == FIELDS and 1 <= i <= n else 0),
                )
    for space in ("", " "):
        for key in FIELDS:
            yield prefix + "," + space + '"' + key[0], int(key == "passage")


def inputs() -> bytes:
    """Use the historical HTTP fixtures and preserve the switch schedule."""
    for schema, pin in (
        (verify.control_schema, verify.ORDERED[0]),
        (grounding.schema, ORDERED),
    ):
        raw = compact([schema(n) for n in range(1, 6)])
        if hashlib.sha256(raw).hexdigest() != pin:
            raise ValueError("ordered schema mismatch")
    stream = iter(verify.bodies())
    lines: list[bytes] = []
    for n in range(1, 6):
        for arm in (0, 1, 0, 1, 0, 1):
            request, checks = next(stream), next(stream)
            body = json.loads(request)
            contract = body["response_format"]["json_schema"]
            expected = (grounding.schema if arm else verify.control_schema)(n)
            if arm:
                contract["schema"] = expected
                request = httpx.Request(
                    "POST", "http://127.0.0.1/v1/chat/completions", json=body
                ).content
                checks = compact(list(cases(n)))
            if compact(expected) not in request or len(json.loads(checks)) != 91:
                raise ValueError("request or mask matrix mismatch")
            lines.extend((request, checks))
    if next(stream, None) is not None:
        raise ValueError("unexpected request")
    return b"\n".join(lines) + b"\n"


def verify_digests(stdout: bytes) -> str:
    digests = stdout.decode("ascii").splitlines()
    previous = GRAMMARS.splitlines()
    if (
        len(digests) != 10
        or len(set(digests)) != 10
        or any(not re.fullmatch("[0-9a-f]{64}", v) for v in digests)
        or digests[::2] != previous[::2]
        or set(digests[1::2]).intersection(previous)
    ):
        raise ValueError("control drift or unexpected grammar reuse")
    digest = hashlib.sha256(stdout).hexdigest()
    if digest != EFFECTIVE:
        raise ValueError("effective source-bound grammar drift")
    return digest


def run(source: Path, gguf: Path) -> str:
    payload = inputs()
    if not (source / "tools/server/server-context.cpp").is_file():
        raise ValueError("missing local llama.cpp checkout at " + verify.REV)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        verify.prepare(source, work)
        verify.check_model(gguf)
        subprocess.run(["make", "-s", "-j6", "-f", "build.mk"], cwd=work, check=True)
        result = subprocess.run(
            [work / "gate", gguf.resolve()],
            cwd=work,
            input=payload,
            capture_output=True,
            timeout=300,
        )
        if result.returncode:
            raise RuntimeError("native grammar or prompt parity failure")
        return verify_digests(result.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("gguf", type=Path)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    try:
        digest = run(args.source, args.gguf)
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as e:
        raise SystemExit(
            str(e) if isinstance(e, ValueError) else "native gate incomplete"
        ) from None
    print("Native parity passed for 30 handoffs and 2730 mask checks")
    print("Ordered effective grammar digest", digest)


if __name__ == "__main__":
    main()
