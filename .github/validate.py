"""Check tracked paths, Markdown and frozen inputs using Git and the standard library."""

import ast
import json
import posixpath
import re
import subprocess
from functools import cache
from pathlib import Path
from urllib.parse import unquote, urlsplit

CHECKPOINT = "864a8f1a5b89f3805c07c4b1efeccffaabb60642"
REPO = "RushikeshMasalkar/fedrag-system/"
LINK = re.compile(r"\]\(([^)\s]+)\)")


def git(*args):
    return subprocess.check_output(["git", *args]).decode()


def headings(text):
    ids = set()
    for line in text.splitlines():
        match = re.match(r"^#{1,6} (.+)", line)
        if match:
            title = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", match[1])
            base = re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
            name = base
            n = 0
            while name in ids:
                n += 1
                name = f"{base}-{n}"
            ids.add(name)
    return ids


@cache
def anchors(path, revision):
    text = git("show", f"{revision}:{path}") if revision else Path(path).read_text()
    return headings(text)


def check_link(page, link, paths):
    url = urlsplit(link)
    path = unquote(url.path)
    revision = ""
    if url.netloc in {"github.com", "raw.githubusercontent.com"} and path.startswith(
        "/" + REPO
    ):
        path = path.removeprefix("/" + REPO)
        path = re.sub(r"^(blob|tree|commit)/", "", path)
        revision, _, path = path.partition("/")
        if revision == "main":
            revision = ""
        else:
            if not re.fullmatch("[0-9a-f]{40}", revision):
                raise ValueError(f"Invalid Git revision in {link}")
            git(
                "cat-file",
                "-e",
                f"{revision}:{path}" if path else revision + "^{commit}",
            )
    elif url.scheme or url.netloc:
        return
    else:
        path = (
            posixpath.normpath(posixpath.join(posixpath.dirname(page), path))
            if path
            else page
        )
    if not revision and path.rstrip("/") not in paths:
        raise ValueError(f"{page} points to an unknown path in {link}")
    if url.fragment and path.endswith(".md"):
        if unquote(url.fragment) not in anchors(path, revision):
            raise ValueError(f"{page} points to an unknown heading in {link}")


def main():
    files = git("ls-files").splitlines()
    paths = set(files) | {str(parent) for f in files for parent in Path(f).parents}
    if len(paths) != len({p.casefold() for p in paths}):
        raise ValueError("Case-insensitive path collision")
    pages = links = 0
    for name in files:
        path = Path(name)
        if path.suffix == ".py":
            ast.parse(path.read_text(), filename=name, feature_version=(3, 11))
        elif path.suffix in {".json", ".ipynb"}:
            data = json.loads(path.read_bytes())
            if path.suffix == ".ipynb":
                for cell in data["cells"]:
                    if cell["cell_type"] == "markdown":
                        for link in LINK.findall("".join(cell["source"])):
                            check_link(name, link, paths)
                            links += 1
        elif path.suffix == ".md":
            pages += 1
            text = path.read_text()
            if len(re.findall(r"^```", text, re.M)) % 2:
                raise ValueError(f"Unclosed fence in {name}")
            prose = re.sub(r"^```.*?^```", "", text, flags=re.M | re.S)
            if len(re.findall(r"^# ", prose, re.M)) != 1:
                raise ValueError(f"Expected one title in {name}")
            for link in LINK.findall(prose):
                check_link(name, link, paths)
                links += 1
    print(
        f"Checked {len(files)} files, {pages} Markdown pages and {links} link targets"
    )
    # These paths participate in release manifests and offline reconstruction.
    git(
        "diff",
        "--exit-code",
        "--name-only",
        CHECKPOINT,
        "--",
        "src/fedrag",
        "scripts/*.py",
        "run",
        "prompts",
        "configs",
        "pyproject.toml",
        "uv.lock",
        "experiments/v5",
        "tests/behavior",
        "tests/citation*",
        "tests/grammar_path",
        "tests/eligibility_order.py",
        "tests/selection_fixtures.py",
        "tests/reconstruct_arch_b_v4.py",
        "notebooks/*.ipynb",
        "docs/research/TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md",
        "docs/research/TRACK_A_EVIDENCE_SELECTION_PROTOCOL.md",
    )


if __name__ == "__main__":
    main()
