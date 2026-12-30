# Phase 3I · Controlled development protocol

Prepared 2026-12-19. The [subsequent diagnostic](results/phase-3i-results.md) completed partially.
The notebook pins the execution commit. Register each new run using
the archive manifest and SHA-256. Keep the raw ZIP out of version control.

## Design and hypotheses

Use the Phase 3H [fixed models and runtime](results/phase-3h-results.md) with the
existing lock and checksums. Keep all five logical clients, independent
FAISS and BM25 indexes, hybrid RRF and sequential generation. Preserve
historical E and H arms. Only the I design changes reporting and recovery.
The original diagnostic reference was I2 with strict aggregation.

| Arm | Generation | k | Local screen |
|---|---|---:|---|
| I0 | direct-answer.v1 | 1 | none |
| I1 | direct-answer.v2 | 5 | none |
| I2 | reuse I1 | 5 | unchanged H4 |
| I3 | reuse I1 | 5 | historical H5 |
| I4 | reuse I1 | 5 | local-relation.v1 |
| I5 | direct-answer.v3 | 5 | none |
| I6 | reuse I5 | 5 | unchanged H4 |
| I7 | reuse I5 | 5 | local-relation.v1 |

* I1 versus I5 tests whether a minimal factual value instruction reduces
  complete-source failures while preserving supported answers. No extraction,
  trimming of rejected responses or retry is permitted. Preserve units and
  qualifiers. Apply the original disclosure rules before any screen.
* Compare I2/I3/I4 on I1 outputs and I6/I7 on I5 outputs. The experimental
  screen requires a direct single-entity relationship in each citation.
  It recognizes a limited set of equivalent field and unit expressions,
  checks value position, and abstains on ambiguity or contradictory evidence.
  It can miss valid syntax and accept accidental lexical relationships.
* I0 versus I1 changes both prompt and depth. Treat it as a historical
  comparison only. I2 versus I6 controls the verifier. Inspect strict,
  majority and supermajority on identical approved packet sets.
* Read failures and coverage before quality. Compare measured preservation,
  false acceptance, correct abstentions, unsupported unanimity and cost
  on matched records alongside [planned outcomes](METRIC_DEFINITIONS.md).
  Keep H4 unless independent development evidence supports changing it.
  A reduction in answers alone cannot justify a change. Investigate residual
  disclosure failures before expanding. No significance tests or held-out tuning.

## Workload and recovery

The first run uses `PROFILE="diagnostic"`, `MODE="experiment"`, five clients,
synthetic confirmation enabled, GPU required, downloads and resume enabled,
large runs and held-out disabled. The default confirmation is false. Use a
fresh T4 session. Allow 7.5 study minutes (296 s historical observation
rounded up with about 50% margin) plus setup and checks. Cold downloads
and backend availability can dominate. Reserve 20 GiB free.

| Profile | Seed / data | Questions | Generation routes | Completion cap | Derived routes |
|---|---|---:|---:|---:|---:|
| diagnostic | 42 / S01 S02 S06 S11 S14 | 5 | 75 | 75 | 125 |
| pilot, explicit large-run opt-in | 42 / 15 categories including two S12 versions | 16 | 240 | 234 | 400 |

The pilot shares the diagnostic development examples. It is not an
independent test. Dataset fingerprints are listed in the registry under
3H and 3F respectively. Two empty pilot stores skip generation in each
configuration. Each notebook invocation adds one schema smoke request and
five original regression requests, separately reported. Replay adds zero.
Neither profile reads the independent 80-question data.

Run the offline plan from the repository root with the existing environment.

```bash
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 bash run run --offline --frozen --no-sync python scripts/run_scenario_evaluation.py plan --profile diagnostic --arms I0 I1 I2 I3 I4 I5 I6 I7 --replay
```

Each generating arm saves a question and its derived records together.
Reuse only compatible checkpoints from trusted runs. Identity covers commit,
configuration, fixture hashes, models, contracts, dependencies and lock.
Restore the same cache or set RESUME_FROM to an extracted checkpoint.json
from a verified bundle. Failed observations remain failed. Never merge
conflicting histories. Missing pairs, signature changes and unreconciled
attempts after an interrupted in-flight group block recovery. A hard process
kill can prevent accounting for an in-flight request. Preserve that run and
review before starting a fresh identity. Timings and peaks from a resumed
invocation cannot reconstruct all prior setup and monitoring.

After a live run, verify the displayed digest against the downloaded file,
then run `python3 scripts/register_experiment.py --archive FILE --dry-run`.
Review provenance, counts, failures and denominators. Append the verified
record without the dry-run flag and record the findings, alternatives and
next decision. Internal checksums detect corruption, not archive authorship.
