"""Offline, CPU-only verification. Requires existing pinned source and GGUF."""

import argparse
import hashlib
import json
import os
import resource
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from itertools import permutations
from pathlib import Path

import httpx

from fedrag.track_a import arch_b

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from citation_first import CONTROL, TREATMENT, control_schema, schema  # noqa: E402

REV = "0c93da0d76cbbb62489684e048407cfeff73bd31"
MODEL = "a7676d257b10f3ce23aedba45e64ba61a5aa295f0009d87c5627f6c026a8f35f"
ORDERED = (
    "9a5976ed017b225d99a18519b42e9fb9a2c67c8cde58f1942a07a4cf393aa015",
    "f88276464526ed71c753ee83684281ad14255b940b4686b5922d6ccbfa67c79a",
)


def check_model(path: Path) -> None:
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != MODEL:
            raise ValueError("GGUF identity mismatch")


def prepare(source: Path, work: Path) -> None:
    """Use tracked, byte-verified files only. No submodules or lazy fetches."""

    def git(*args):
        return subprocess.check_output(
            ["git", "-C", source, *args],
            env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL=""),
        )

    if git("rev-parse", "HEAD").decode().strip() != REV:
        raise ValueError("source revision mismatch")
    tree = git(
        "ls-tree",
        "-r",
        REV,
        "common",
        "src",
        "ggml",
        "include",
        "vendor",
        "tools/server",
        "tools/mtmd",
    )
    for entry in tree.decode().splitlines():
        meta, name = entry.split("\t", 1)
        if not name.endswith((".cpp", ".h", ".hpp", ".c", ".inc", ".cpp.in", ".h.in")):
            continue
        data = (source / name).read_bytes()
        blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if blob != meta.split()[-1]:
            raise ValueError(f"modified upstream file {name}")
        dest = work / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(data)
    # Substitute only build/version metadata normally supplied by CMake.
    constants = dict(
        GGML_VERSION="1.3.0",
        GGML_VERSION_MAJOR="1",
        GGML_VERSION_MINOR="3",
        GGML_VERSION_PATCH="0",
        GGML_BUILD_COMMIT=REV[:7],
        LLAMA_VERSION="1.2.0",
        LLAMA_BUILD_NUMBER="13435",
        LLAMA_BUILD_COMMIT=REV[:7],
        BUILD_COMPILER="g++",
        BUILD_TARGET="cpu",
    )
    for name in (
        "ggml/src/ggml-version.h.in",
        "src/llama-version.h.in",
        "common/build-info.cpp.in",
    ):
        text = (work / name).read_text()
        for key, value in constants.items():
            text = text.replace("@" + key + "@", value)
        (work / Path(name).stem).write_text(text)
    for name in ("gate.cpp", "metadata.cpp", "build.mk"):
        shutil.copyfile(HERE / name, work / name)


def cases(n, arm):
    order = (CONTROL, TREATMENT)[arm]

    def response(claim=None):
        return dict(
            evidence_status="insufficient"
            if claim is None
            else "sufficient_single_passage",
            support_check=dict.fromkeys(arch_b.SUPPORT_FLAGS, claim is not None),
            claims=[] if claim is None else [claim],
        )

    yield json.dumps(response(), separators=(",", ":")), 2
    for i in range(7):
        fields = dict(key="answer", value="Mira Vale", sources=[f"P{i}"])
        for keys in permutations(CONTROL):
            obj = response({k: fields[k] for k in keys})
            for sep in ((",", ":"), (", ", ": ")):
                yield (
                    json.dumps(obj, separators=sep),
                    2 if keys == order and 1 <= i <= n else 0,
                )
    prefix = json.dumps(
        response(dict(key="answer")), separators=(",", ":")
    ).removesuffix("}]}")
    for space in ("", " "):
        for key in CONTROL:
            yield prefix + "," + space + '"' + key[0], int(key == order[1])


def bodies():
    # Fixed synthetic strings, outside the behavioral comparison.
    texts = (
        "Mira Vale designed the Irid arch.",
        "The Irid arch was painted by Nial.",
        "The quay opened in 2042.",
        "Site notes mention Île Ára.",
        "Arches line the east bank.",
    )
    for n in range(1, 6):
        evidence = [
            dict(handle=f"P{i}", text=text) for i, text in enumerate(texts[:n], 1)
        ]
        user = json.dumps(
            dict(question="Who designed the Irid arch?", evidence=evidence)
        )
        messages = [
            dict(role="system", content=arch_b.PROMPT),
            dict(role="user", content=user),
        ]
        for arm in (0, 1, 0, 1, 0, 1):
            contract = (control_schema, schema)[arm](n)
            body = dict(
                model="qwen3-8b",
                temperature=0,
                max_tokens=256,
                messages=messages,
                response_format=dict(
                    type="json_schema",
                    json_schema=dict(name="direct_answer_claims", schema=contract),
                ),
            )
            yield httpx.Request(
                "POST", "http://127.0.0.1/v1/chat/completions", json=body
            ).content
            yield json.dumps(list(cases(n, arm))).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("gguf", type=Path)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    for make, expected in zip((control_schema, schema), ORDERED, strict=True):
        raw = json.dumps([make(n) for n in range(1, 6)], separators=(",", ":")).encode()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError("ordered schema changed")
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(1) as pool:
        work = Path(tmp)
        verified = pool.submit(check_model, args.gguf)
        prepare(args.source, work)
        subprocess.run(["make", "-s", "-j6", "-f", "build.mk"], cwd=work, check=True)
        verified.result()
        # Do not forward template, parser or tokenizer diagnostics.
        result = subprocess.run(
            [work / "gate", args.gguf.resolve()],
            cwd=work,
            input=b"\n".join(bodies()) + b"\n",
            capture_output=True,
        )
        if result.returncode:
            raise RuntimeError("native gate failed, no parity claim")
        digests = result.stdout.splitlines()
        if len(set(digests)) != 10 or len(digests) != 10:
            raise ValueError("effective constraints not distinct")
        print(
            "Effective grammar SHA-256 (prefix-major, control first):",
            hashlib.sha256(result.stdout).hexdigest(),
        )
        print(
            "30 handoffs, 2730 token-mask checks, 5 matched prompt and token groups passed"
        )


if __name__ == "__main__":
    main()
