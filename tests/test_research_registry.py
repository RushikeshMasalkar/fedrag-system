import json
import zipfile
from pathlib import Path

import pytest


def test_research_registry_sanitized_archive(tmp_path):
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    import sys

    sys.path.insert(0, str(Path("scripts").resolve()))
    from register_experiment import read_sanitized_archive, register

    archive = tmp_path / "run.zip"
    manifest = {"run_id": "test-run", "status": "completed", "commit": "abc"}
    summary = {"failed": 0, "counts": {}}
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("manifest.json", json.dumps(manifest))
        z.writestr("summary.json", json.dumps(summary))

    assert read_sanitized_archive(archive)["manifest"]["run_id"] == "test-run"
    research = tmp_path / "research"
    research.mkdir()
    registry = research / "EXPERIMENT_REGISTRY.md"
    registry.write_text("| Synthetic |\n\n| Engineering |\n")
    assert "Registered: test-run" in register(archive, research, True)
    assert "Already registered: test-run" in register(archive, research, True)
    assert registry.read_text().splitlines()[1].startswith("| test-run |")


def test_research_registry_rejects_traversal(tmp_path):
    import sys

    sys.path.insert(0, str(Path("scripts").resolve()))
    from register_experiment import read_sanitized_archive

    archive = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("../private.txt", "private")
        z.writestr("manifest.json", "{}")
        z.writestr("summary.json", "{}")
    with pytest.raises(ValueError, match="Unsafe archive path"):
        read_sanitized_archive(archive)
