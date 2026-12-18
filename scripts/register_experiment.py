"""Register a sanitized experiment archive without executing archive content."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path, PurePosixPath

ALLOWED = {
    "manifest.json",
    "summary.json",
    "failures.json",
    "configurations.json",
    "SHA256SUMS",
}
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
        if "manifest.json" not in names or "summary.json" not in names:
            raise ValueError("Missing required sanitized manifest or summary")
        manifest = json.loads(archive.read("manifest.json"))
        summary = json.loads(archive.read("summary.json"))
    return {"manifest": manifest, "summary": summary}


def register(path: Path, research_dir: Path, append: bool) -> str:
    data = read_sanitized_archive(path)
    manifest = data["manifest"]
    summary = data["summary"]
    run_id = str(manifest.get("run_id", "")).strip()
    if not run_id:
        raise ValueError("Archive has no run ID")
    registry = research_dir / "EXPERIMENT_REGISTRY.md"
    registry.parent.mkdir(parents=True, exist_ok=True)
    existing = registry.read_text() if registry.exists() else ""
    if f"| {run_id} |" in existing:
        return f"Already registered: {run_id}"
    status = str(manifest.get("status", "unknown"))
    plan = manifest.get("plan", {})
    counts = summary.get("counts", {})
    successful = sum(v for v in counts.values() if isinstance(v, int)) if counts else 0
    planned = plan.get("per_category", 0) * len(plan.get("scenarios", []))
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    row = (
        f"| {run_id} | {manifest.get('commit', 'unknown')} | "
        f"{manifest.get('dataset', 'unknown')} | "
        f"{manifest.get('models', 'BGE-small / Qwen3-8B')} | "
        f"{manifest.get('environment', 'unknown')} | "
        f"k={plan.get('k', 'unknown')} | {manifest.get('contract', 'see archive')} | "
        f"{manifest.get('aggregation', 'see archive')} | "
        f"{plan.get('clients', 5)} | {plan.get('per_category', 'unknown')} | "
        f"{successful} / {planned or 'unknown'} | "
        f"{summary.get('failed', 'unknown')} | "
        f"{manifest.get('runtime_s', 'unknown')} | see summary | "
        f"{path.name} SHA256 {sha} | {status} |"
    )
    if append:
        if not registry.exists():
            registry.write_text("# Experiment Registry\n\n")
        with registry.open("a") as output:
            output.write(row + "\n")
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
