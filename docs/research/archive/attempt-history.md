# Archive of Architecture B attempts

This path is cited by the [preregistration](../TRACK_A_PREREGISTRATION.md).
It preserves the setup failures and interruption that preceded the first
completed Architecture B pilot. All eight Architecture B authorizations
were consumed. The [closeout](../FEDRAG_BASELINE_FINAL.md) governs current status.

## 2026-12-25 · First attempt

The first authorized attempt completed Cell 4 and stopped in Cell 5
during the acquisition step. About 19.5 GiB disk space and 2,985 seconds
remained at diagnostic time. The output directory was empty. The main
experiment did not run, and no development measurements or receipt exist.
Keep this infrastructure block separate from Candidate B's measured
`DEVELOPMENT_FAIL` (A2 strict 2/20 correct, 4/20 complete).
The original and corrected receipts retained their historical `PENDING` labels.

The first failure remains unresolved because the
old notebook wrapper discarded the CLI's sanitized `blocked` category and
no diagnostic category or receipt was preserved. The repaired notebook surfaced only
allowlisted categories and still suppressed stderr and raw child output.
The locked source/fingerprint and asset pins, false approval defaults,
historical receipts, models, datasets, privacy gates and thresholds are
unchanged. No held-out data was accessed.

### Metadata-only NQ follow-up

The metadata check found the Hugging Face repository
`google-research-datasets/natural_questions`, revision
`e8103d566bef4154c2c12b17c6095ec5275840cc`, public, ungated and enabled.
Its `default/train-00000-of-00287.parquet` entry has the size and LFS SHA-256
from `configs/track_a.json`. The prior 401 came from a diagnostic URL
missing the `/datasets/` path segment. The corrected pinned dataset URL
returned HTTP 200 after one redirect and advertised the expected
`Content-Length: 192114191` on HEAD. The HEAD transferred no body.
`track_a.py` explicitly supplies `repo_type="dataset"` to
`hf_hub_download`, so its URL construction is correct. The check corrected the
diagnostic conclusion. The original Cell 5 failure remains unexplained. BGE/Qwen endpoints passed Kaggle HEAD checks.

## 2026-12-26 · Second attempt

Cell 4 verified the pinned plan. Both download approvals passed in Cell 5.
The child returned `acquire blocked: execution not approved` before
acquisition, preflight or study.
The notebook left `development_ok` false until Cell 7, but the child
requires it for acquisition and backend preparation too. The
[offline diagnosis](../research-log.md#2026-12-26--architecture-b-retry-blocked-before-acquisition)
reproduced the rejection with mocked acquisition.

The [25 December amendment](../TRACK_A_PREREGISTRATION.md) is consumed.
The fix added `APPROVE_DEVELOPMENT` in Cell 5 and retained the separate
`RUN_DEVELOPMENT` confirmation in Cell 7.

## 2026-12-26 · Third attempt

Cells 2–6 succeeded after fix `839131f`. Cell 7 reported `run blocked: KeyError`
and automatic verification reported `verify blocked: ValueError`. Preserve
the original private ZIP and its external digest. The [reported accounting](../TRACK_A_RESULTS.md#interrupted-architecture-b-pilot)
shows 6 checks, 10 recorded study calls, up to 5 uncertain and 185 unused.
Do not spend the unused balance or retry uncertain calls. There is no paired
development decision.

The [offline repair](../research-log.md#architecture-b-cell-7-interruption)
changes the runtime identity. Keep the live receipt associated with its
original specification. Never relabel it or resume it under the new pins.

## 2026-12-26 · Fourth attempt

The [fresh pilot](../TRACK_A_PREREGISTRATION.md#fresh-repaired-architecture-b-pilot)
used commit `bd149bf2b402b2a31bf6a35cf45929a78956302c`
and specification `c010e6d173197552f1f69a02fb3ceb7a2a9229fac8f743cb7cbb674bcb2ca337`.
Both layouts finished at seed 42 with 200 study calls, 6 preflight checks,
zero uncertain calls and no reported violations or leaks. Preserve the
private final receipt separately from all prior attempts. Never resume a
prior checkpoint or carry over unused calls.

The repaired v1 notebook at `bd149bf`
preserves guard diagnostics and validates stored support flags after JSON
key sorting. The [runtime pins and reconstruction record](../research-log.md#architecture-b-cell-7-interruption)
identify the repaired source, specification and embedded patch. All six
approval flags default to `False`.

The full offline suite passed 513 tests with three dependency warnings.
The mocked 200-call paired pilot verified both layouts and the final ZIP.
These checks provide no live performance result.

The [first completed comparison](../TRACK_A_RESULTS.md#final-architecture-b-closeout)
failed both acceptance gates. For the remaining pilots see the
[results ledger](../TRACK_A_RESULTS.md) and [V5 comparison](../results/track-a-v5-closeout.md).

## Earlier handoffs

The [archived instructions](https://github.com/RushikeshMasalkar/fedrag-system/blob/7633a5380da49c9347361de6f223335673d43981/docs/research/NEXT_SESSION.md)
retain the original host requirements, metadata checks, private cache
procedure and historical notebook cell order. Their execution windows
are closed. The [study index](../README.md#earlier-studies) links the separate
Phase 3 and Clean Final protocols and runbooks. The [clean pilot](../protocols/clean-pilot-protocol.md)
used runtime `eec19dc6d53e2cad34a2ed0b09f5946010f7d628`. Its CPU smoke test
and planned retrieval-only profile are distinct from Track A.
