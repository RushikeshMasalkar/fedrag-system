"""Verify an offline receipt and save one local paper note per run."""

import argparse
import csv
import io
import re
from pathlib import Path
from zipfile import ZipFile

from fedrag import clean_final, clean_report
from fedrag.retrieval import checksum


def ingest(path, expected, folder):
    digest = checksum(path)
    if digest != expected:
        raise ValueError("download digest mismatch")
    meta = clean_report.verify(path)
    run = meta["run_id"]
    if not re.fullmatch("[0-9a-f]{32}", run) or meta["plan"] != clean_final.plan(
        meta["plan"]["confirm"]
    ):
        raise ValueError("unrecognized plan")
    with ZipFile(path) as z:
        routes = list(csv.DictReader(io.StringIO(z.read("routes.csv").decode())))
        scores = list(csv.DictReader(io.StringIO(z.read("scores.csv").decode())))
    if sum(int(r["calls"]) for r in routes) != meta["study_calls"]:
        raise ValueError("call mismatch")
    for split, stats in meta["summary"].items():
        for arm in ("O0", "O1"):
            rows = [
                s
                for s in scores
                if s["arm"] == arm and s["split"] == split and s["policy"] == "compose"
            ]
            m = stats[arm]["compose"]
            if (
                len(rows) != stats["planned"]
                or sum(s["complete"] == "True" for s in rows)
                != m["completion"]["numerator"]
                or sum(int(s["em"] or 0) for s in rows)
                != m["correct_delivery"]["numerator"]
            ):
                raise ValueError("score mismatch")
    folder.mkdir(parents=True, exist_ok=True)
    if any(digest in f.read_text() for f in folder.glob("*.md")):
        raise ValueError("duplicate receipt")
    dest = folder / (run + ".md")
    with dest.open("x") as f:
        f.write(clean_report.report(meta)[0] + f"\nRun {run} · SHA-256 {digest}\n")
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("sha256")
    args = parser.parse_args()
    print(ingest(args.archive, args.sha256, Path("local_data/clean_notes")))
