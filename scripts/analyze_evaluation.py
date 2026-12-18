"""Recompute a Phase 3F ZIP summary offline, without extracting files or loading models."""

import argparse
import csv
import io
import json
import tempfile
import zipfile
from pathlib import Path

from fedrag.reporting import analyze, resource_row
from fedrag.scenarios import Plan, estimate, generate, hashed


def verify_tables(archive: zipfile.ZipFile, tables: dict) -> None:
    expected = {
        "manifest.json",
        "summary.json",
        "checkpoint.json",
        "failures.json",
        "report.md",
        "METRICS.md",
    }
    charts = {
        f"figures/{name}.{ext}"
        for name in (
            "em",
            "answered",
            "conflict_ok",
            "abstention",
            "support",
            "retrieval",
            "hits",
            "latency",
            "stages",
            "bytes",
            "memory",
            "quorum_em",
            "quorum_answered",
        )
        for ext in ("svg", "png")
    }
    for table, rows in tables.items():
        if not rows:
            continue
        name = f"{table}_metrics.csv"
        expected.add(name)
        with archive.open(name) as stream, io.TextIOWrapper(stream, newline="") as text:
            fields = list(dict.fromkeys(k for row in rows for k in row))
            reader = csv.reader(text)
            if next(reader) != fields:
                raise ValueError("Different table columns")
            for observed, row in zip(reader, rows, strict=True):
                if observed != [
                    "" if row.get(k) is None else str(row[k]) for k in fields
                ]:
                    raise ValueError("Different metric values")
    names = archive.namelist()
    if len(names) != len(set(names)) or set(names) - charts != expected:
        raise ValueError("Unexpected archive contents")
    if archive.testzip() is not None:
        raise ValueError("Damaged archive")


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
        summary, tables = analyze(plan, groups, records)
    with zipfile.ZipFile(path) as z:
        tables["resource"] = [resource_row(manifest)]
        verify_tables(z, tables)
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
