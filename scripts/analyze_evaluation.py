"""Recompute a Phase 3F ZIP summary offline, without extracting files or loading models."""

import argparse
import json
import tempfile
import zipfile
from pathlib import Path

from fedrag.reporting import analyze
from fedrag.scenarios import Plan, estimate, generate, hashed


def verify(path: Path) -> dict:
    with zipfile.ZipFile(path) as z:

        def read(name: str) -> dict:
            if z.getinfo(name).file_size > 100_000_000:
                raise ValueError("Oversized report")
            return json.loads(z.read(name))

        manifest = read("manifest.json")
        expected = read("summary.json")
        checkpoint = read("checkpoint.json")
    plan = Plan.model_validate(manifest["plan"])
    records = checkpoint["records"]
    if checkpoint["signature"] != manifest["signature"] or checkpoint[
        "digest"
    ] != hashed(records):
        raise ValueError("Checkpoint mismatch")
    with tempfile.TemporaryDirectory() as root:
        groups = generate(plan, Path(root))
        if (
            estimate(plan, groups)["dataset_sha256"]
            != manifest["budget"]["dataset_sha256"]
        ):
            raise ValueError("Different dataset")
        summary, _ = analyze(plan, groups, records)
    if (
        summary != {k: v for k, v in expected.items() if k != "status"}
        or expected["status"] != manifest["status"]
    ):
        raise ValueError("Different aggregates")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    try:
        print(
            json.dumps(verify(parser.parse_args().archive), indent=2, allow_nan=False)
        )
    except Exception:
        raise SystemExit(
            "Unable to verify this archive. Check schema, revision and completeness."
        ) from None
