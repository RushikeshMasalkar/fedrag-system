# Research index and evidence map

**Current study** · [Track A protocol](TRACK_A_PREREGISTRATION.md) · [Historical evidence and pending measurements](TRACK_A_RESULTS.md) · [Reproduction and freeze](TRACK_A_FREEZE.md). The Clean Final negative result is investigator-reported pending the original receipt.

Start with [progress](RESEARCH_PROGRESS.md), [chronology](RESEARCH_LOG.md),
[decisions](DECISION_LOG.md) and the [experiment registry](EXPERIMENT_REGISTRY.md).

| Potential paper section | Evidence and status |
|---|---|
| Problem and architecture | [Logical silos](ARCHITECTURE.md) implemented and offline tested |
| Experimental setup | [Model revisions and I6](BASELINE_CONFIGURATION.md), [arm definitions](PHASE3I_PROTOCOL.md), [metrics](METRIC_DEFINITIONS.md) |
| Baseline and retrieval | [F01–F08](FINDINGS.md), live 3F and partial 3G |
| Generation, verification and disclosure | [3H](PHASE3H_RESULTS.md) and [3I](PHASE3I_RESULTS.md), partial live diagnostics, F09–F18 |
| Aggregation and efficiency | [3I counts, policy replays and resources](PHASE3I_RESULTS.md), F19 |
| Reproducibility | [Limitations](LIMITATIONS.md), F20 earlier attempt unverified |
| Roadmap | [Full development](FULL_DEVELOPMENT_RESULTS.md) partially observed, [frozen baseline](BASELINE_FREEZE.md) and [3J results](PHASE3J_RESULTS.md) partial overall, J2 complete |

## Registering a run

Keep the ZIP outside Git. Compare its SHA-256 with the notebook output.
From the root run the following preview. Check member hashes, identity,
original versus replay counts and denominators. Repeat without the last
flag once reviewed. The utility detects existing run IDs.

```bash
python3 scripts/register_experiment.py --archive FILE.zip --research-dir docs/research --dry-run
```

Use this entry template in the research log and link supporting findings.

- Date, run ID, execution and notebook commits, archive hash and verification status
- Question, prior observation, hypothesis, proposed change and fixed controls
- Dataset version, hash, sample, arms, model revisions, hardware and resource budget
- Planned, complete, failed and pending counts, original calls and inherited records
- Eligible numerators, denominators, timings, evidence files and negative results
- Interpretation, alternatives, uncertainty, limitations and next decision

## Clean pilot v1

See [current status](../../PROJECT_STATUS.md), [audit](IMPLEMENTATION_AUDIT.md),
[pilot protocol and resource review](CLEAN_PILOT.md) and
[isolated synthetic fixture](extensions/SYNTHETIC_RESTORE.md).

[Continuation notes](NEXT_SESSION.md) include the pinned CPU notebook
and the unresolved benchmark requirements.

[Phase 3K](PHASE3K_PROTOCOL.md) registers the separate real-data retrieval
comparison. See [Kaggle instructions](PHASE3K_KAGGLE.md). [Verified results](PHASE3K_RESULTS.md) show a retrieval tie.

[Phase 3L protocol](PHASE3L_PROTOCOL.md) · [Private Kaggle instructions](PHASE3L_KAGGLE.md).
Live end-to-end pilot outcomes remain pending.

[Phase 3L results and scoring repair](PHASE3L_RESULTS.md) · [F30–F32](FINDINGS.md)

[Phase 3M prospective diagnostic](PHASE3M_PROTOCOL.md) · [Kaggle runbook](PHASE3M_KAGGLE.md) · [Evidence-flow definitions](METRIC_DEFINITIONS.md#phase-3m--evidence-flow)

[Phase 3M results](PHASE3M_RESULTS.md) · [F33–F35](FINDINGS.md)

[Phase 3N prospective comparison](PHASE3N_PROTOCOL.md) · [Kaggle runbook](PHASE3N_KAGGLE.md) · [Metrics and bounds](METRIC_DEFINITIONS.md#phase-3n--complementary-facts)

### Phase 3O · 22 December 2026

Verified and registered [four separate 3N receipts](PHASE3N_RESULTS.md).
[Matched verification protocol](PHASE3O_PROTOCOL.md) and
[private runbook](PHASE3O_KAGGLE.md). [Partial 3O receipt](PHASE3O_RESULTS.md).

### Phase 3P · Evidence-constrained row selection

[Protocol and private runbook](PHASE3P_PROTOCOL.md). [Verified partial result](PHASE3P_RESULTS.md). One correct comparison, nine incomplete.

### Clean final workflow

[Supervisor summary, protocol, execution and offline import](CLEAN_FINAL.md).
One notebook, development first and conditional disjoint confirmation.
Live results pending. No reliability claim.
