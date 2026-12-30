# FedRAG project status

The final Track A development decision was recorded on 2026-12-30.

| Scope | Decision |
|---|---|
| Implementation | COMPLETE |
| Architecture optimization | CLOSED permanently for this cycle |
| Historical experimental comparator | Architecture B V4 |
| Final experimental candidate | Architecture B V5 |
| Development acceptance | FAILED |
| Scientific baseline freeze | NOT APPROVED |
| Formal evaluation | OUTSTANDING |
| Further experimental authorization | NONE |

V4 led strict A2 exact match and technical completion. V5 lost five
correct answers and gained none. Both missed both thresholds. The
[engineering closeout](docs/research/FEDRAG_BASELINE_FINAL.md) explains
the decision and the [paired comparison](docs/research/results/track-a-v5-closeout.md)
gives the underlying counts.

## Reading the historical record

- The [V5 authorization](docs/research/baseline/track-a-v5-authorization.md) was consumed.
  Earlier approval windows, notebook switches and pending labels confer no
  permission to execute, retry or resume.
- The [I6 freeze](docs/research/baseline/i6-freeze-record.md) applies to an earlier
  synthetic study. It does not apply to [Track A](docs/research/baseline/track-a-freeze-record.md).
- The [2026-12-19 audit](docs/research/archive/implementation-audit.md) assessed a broader
  framework, including unvalidated deployment paths. Engineering completion
  here refers to the five-client Track A simulation.

[Documentation](docs/README.md) · [Offline verification](docs/reproducibility.md) · [Study history](docs/research/README.md)
