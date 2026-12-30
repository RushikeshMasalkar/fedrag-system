# Contributing to FedRAG

Start with the [project status](PROJECT_STATUS.md) and [source map](docs/system-architecture.md#implementation-map).
The implementation is complete. Architecture optimization is closed.
No experiments, retries, downloads of research assets or model calls are
authorized by these instructions.

## Work locally

Follow [setup](docs/setup.md) in a full Git clone on Linux or WSL2. Use
Python 3.11 and the locked uv environment. Keep the same
`UV_PROJECT_ENVIRONMENT` when opening a new shell.

Run the lightweight checks from the repository root after staging changes.
They use the tracked file list and require full history.

```bash
bash -n run
bash -n scripts/verify.sh
python3 .github/validate.py
git diff --cached --check
```

The [workflow](.github/workflows/validate.yml) checks shell and Python
syntax, JSON, notebook structure at the file level, historical input
identity, case collisions, Markdown titles, fences and inline links.
Preview Mermaid changes at normal page width in light and dark themes.

Run the [complete offline checks](docs/reproducibility.md#offline-checks)
before submitting. Include both planner outputs, notebook verification
results, test counts, skips, type checks and the unfiltered Ruff result
in the review summary. A public clone lacks two private receipts for one
test. The original citation-first notebook has seven recorded Ruff findings.

## Naming and documentation

- Use lowercase snake case for Python packages, modules, YAML and JSON.
  Name discovered tests `test_<feature>.py`. Keep fixtures and helpers
  outside the discovery pattern.
- Use lowercase kebab case for guides and descriptive lowercase directories.
  Retain standard filenames, version identifiers and [historical paths](docs/README.md#historical-filenames).
  Use an intermediate name with `git mv` for case-only changes.
- Update the [documentation index](docs/README.md) or [research index](docs/research/README.md).
  Link to the canonical guide for a procedure. Use relative links inside
  the checkout and full commit IDs for historical snapshots.
- Keep the date, population, denominator, limitations and verification
  status with each result. Preserve failures, partial runs and
  inconclusive outcomes. Distinguish preregistration from measured evidence.

## Preserve the evidence

The [planner](scripts/track_a.py) fingerprints both names and contents.
Protect the runtime, prompts, scripts, configuration, lockfile, V5 assembly,
pinned test inputs and [all historical notebooks](notebooks/README.md).
Never edit approval switches, replace an expected digest, narrow a manifest
or change a scientific decision to pass validation. Reconstruct releases
offline without executing cells.

Keep private receipts, datasets, weights, credentials, host paths, logs,
generated archives and raw questions or evidence outside Git. Use invented
fixtures. Review staged paths and the full diff, including ignored-file
exceptions, before committing. Never post private artifacts in an issue.

## Submit a change

Use focused commits with an imperative subject such as
`docs: clarify the selective EM denominator`. Keep moves and their consumers
together. Explain the affected path or finding, list validation results and
flag any remaining limitations. Changes to documentation confer no research
authorization.
