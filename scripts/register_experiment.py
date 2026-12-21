"""Register a sanitized experiment archive without executing archive content."""

import argparse
import csv
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path, PurePosixPath


def verify_members(archive: zipfile.ZipFile) -> None:
    names = archive.namelist()
    if (
        len(set(names)) != len(names)
        or len(names) > 512
        or sum(i.file_size for i in archive.infolist()) > 250_000_000
    ):
        raise ValueError("Invalid archive size or duplicate names")
    lines = archive.read("SHA256SUMS").decode().splitlines()
    expected = dict(line.split("  ", 1)[::-1] for line in lines)
    if len(expected) != len(lines) or set(expected) != set(names) - {"SHA256SUMS"}:
        raise ValueError("Incomplete checksum list")
    for name, checksum in expected.items():
        if hashlib.sha256(archive.read(name)).hexdigest() != checksum:
            raise ValueError("Invalid checksum")


def study_counts(archive, manifest, summary):
    budget = manifest["budget"]
    arms = summary["arms"]
    origins = set(budget["generation_arms"])
    if not origins or not origins <= set(arms) or set(arms) != set(budget["arms"]):
        raise ValueError("Invalid study arms")
    rows = (
        list(
            csv.DictReader(io.StringIO(archive.read("generation_metrics.csv").decode()))
        )
        if "generation_metrics.csv" in archive.namelist()
        else []
    )
    keys = {(r["arm"], r["query_id"], int(r["client"])) for r in rows}
    if len(keys) != len(rows) or any(
        a not in arms or i not in range(5) for a, _, i in keys
    ):
        raise ValueError("Invalid generation routes")
    by_key = {(r["arm"], r["query_id"], int(r["client"])): r for r in rows}
    calls = unique = inherited = 0
    for a, stats in arms.items():
        source = stats["inference_source"]
        observed = [r for r in rows if r["arm"] == a]
        if source not in origins or (a in origins) != (a == source):
            raise ValueError("Invalid inference source")
        queries = {r["query_id"] for r in observed}
        failures = {r["query_id"] for r in observed if r["failure"]}
        if (
            len(observed) != 5 * len(queries)
            or stats["planned"] != budget["questions"]
            or stats["completed"] != len(queries) - len(failures)
            or stats["failed"] != len(failures)
            or stats["pending"] != stats["planned"] - len(queries)
            or stats["pending"] < 0
        ):
            raise ValueError("Invalid observation counts")
        for r in observed:
            original = by_key.get((source, r["query_id"], int(r["client"])))
            if (
                original is None
                or r["failure"] != original["failure"]
                or r["egress_reason"] != original["egress_reason"]
                or r["completion_attempts"] not in ("0", "1")
                or (
                    "replay_from" in budget
                    and (
                        r["event_id"] != original["event_id"]
                        or source != budget["replay_from"].get(a, a)
                        or (a != source and r["completion_attempts"] != "0")
                    )
                )
            ):
                raise ValueError("Unlinked replay")
            if a in origins:
                calls += int(r["completion_attempts"])
                unique += bool(r["failure"])
            else:
                inherited += bool(r["failure"])
    if not calls <= manifest["actual_calls"] <= budget["max_calls"] or (
        manifest["status"] in ("completed", "partial")
        and calls != manifest["actual_calls"]
    ):
        raise ValueError("Invalid completion count")
    return dict(
        calls=manifest["actual_calls"],
        unique_failures=unique,
        inherited_failures=inherited,
    )


MAX_MEMBER = 100_000_000


def read_sanitized_archive(path: Path) -> dict:
    if not path.is_file():
        raise ValueError("Archive not found")
    with zipfile.ZipFile(path) as archive:
        for member in archive.infolist():
            name = PurePosixPath(member.filename)
            if name.is_absolute() or ".." in name.parts or "\\" in member.filename:
                raise ValueError("Unsafe archive path")
            if member.file_size > MAX_MEMBER:
                raise ValueError("Oversized archive member")
        names = set(archive.namelist())
        if len(names) != len(archive.namelist()):
            raise ValueError("Duplicate archive member")
        if "manifest.json" not in names or "summary.json" not in names:
            raise ValueError("Missing required sanitized manifest or summary")
        manifest = json.loads(archive.read("manifest.json"))
        summary = json.loads(archive.read("summary.json"))
        if not isinstance(manifest, dict) or not isinstance(summary, dict):
            raise ValueError("Invalid JSON records")
        counts = {}
        if "SHA256SUMS" in names:
            verify_members(archive)
        if "generation_arms" in manifest.get("budget", {}):
            if "SHA256SUMS" not in names:
                raise ValueError("Missing archive checksums")
            try:
                counts = study_counts(archive, manifest, summary)
            except (KeyError, TypeError, AttributeError) as exc:
                raise ValueError("Invalid study") from exc
    return {"manifest": manifest, "summary": summary, "accounting": counts}


def safe(value):
    text = str(value)
    if not re.fullmatch(r"[a-zA-Z0-9_.,/ +:-]{1,100}", text):
        raise ValueError("Invalid registry field")
    return text


def register(path: Path, research_dir: Path, append: bool) -> str:
    data = read_sanitized_archive(path)
    manifest, summary = data["manifest"], data["summary"]
    run_id = safe(manifest.get("run_id", ""))
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", run_id):
        raise ValueError("Invalid run ID")
    registry = research_dir / "EXPERIMENT_REGISTRY.md"
    existing = registry.read_text() if registry.exists() else ""
    if re.search(r"^\| " + re.escape(run_id) + r"(?: \([^)]*\))? \|", existing, re.M):
        return f"Already registered: {run_id}"
    plan = manifest.get("plan", {})
    budget = manifest.get("budget", {})
    arms = summary.get("arms", {})
    observations = list(arms.values()) or [summary]
    completed, planned, failed = (
        sum(r.get(k, 0) for r in observations)
        for k in ("completed", "planned", "failed")
    )
    with path.open("rb") as stream:
        sha = hashlib.file_digest(stream, "sha256").hexdigest()
    info = data["accounting"]
    costs = (
        f"{info['calls']} calls, {info['unique_failures']} original and {info['inherited_failures']} inherited route failures"
        if info
        else "See archive"
    )
    gpu = manifest.get("resources", {}).get("gpu", {}).get("name", "unknown")
    row = (
        "| "
        + " | ".join(
            map(
                safe,
                [
                    run_id,
                    manifest.get("git_commit", manifest.get("commit", "unknown")),
                    budget.get("dataset_sha256", "unknown"),
                    "BGE-small / Qwen3-8B"
                    if manifest.get("generator")
                    else "See manifest",
                    gpu,
                    "hybrid " + " ".join(arms) if arms else "See configuration",
                    "strict / majority / supermajority"
                    if plan.get("replay")
                    else "strict",
                    plan.get("clients", "unknown"),
                    budget.get("questions", "unknown"),
                    f"{completed} / {planned}",
                    f"{failed} observations",
                    manifest.get("elapsed_s", "unknown"),
                    f"{manifest.get('status', 'unknown')} {costs}",
                    sha,
                ],
            )
        )
        + " |"
    )
    if append:
        registry.parent.mkdir(parents=True, exist_ok=True)
        lines = existing.splitlines()
        # Append to the first (synthetic) table, before engineering checks.
        at = next(
            (i for i, line in enumerate(lines) if line.startswith("|")), len(lines)
        )
        while at < len(lines) and lines[at].startswith("|"):
            at += 1
        lines.insert(at, row)
        registry.write_text("\n".join(lines) + "\n")
    else:
        print(row)
    return f"Registered: {run_id}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--research-dir", type=Path, default=Path("docs/research"))
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the proposed registry row without modifying records",
    )
    args = parser.parse_args()
    print(register(args.archive, args.research_dir, not args.dry_run))


if __name__ == "__main__":
    main()
