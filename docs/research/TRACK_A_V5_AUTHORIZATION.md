# Architecture B V5 · final development authorization

**30 December 2026 · AUTHORIZED · UNUSED · awaiting manual execution**

The project owner explicitly authorized one final development pilot of
`track-a.arch-b.v5` with `source-bound-literal.v1`. This authorization
is separate from the seven consumed Architecture B authorizations and
all synthetic allocations. No previous allocation or calls carry forward.

## Authorized release

| Identity | Exact value |
|---|---|
| Runtime commit | `8222533b0a857936572ac9afa2546dc83850ba76` |
| Notebook publication | `7f4b64924d8bf556f6772ba7636c27bd6b22efd9` |
| Notebook SHA-256 | `b766935f8077dfc134dcbf1990ede9da19107c4c07f9bc9984b3c5b4c3683c88` |
| Specification SHA-256 | `0b3d134ee2b58a7c4661bf4776f6623fb0d1101933335cfeed66f862dabfd969` |
| Runtime source SHA-256 | `ae3de730ca9678d958aaa65e845fd3cde79438fdbbb8771a0219e0589f752828` |
| Frozen amendment SHA-256 | `99353c66a21806e77a1e14e4f44c62c334dc82b312850cdd8ad09e1abfee451f` |

[Download the pinned notebook](https://raw.githubusercontent.com/RushikeshMasalkar/fedrag-system/7f4b64924d8bf556f6772ba7636c27bd6b22efd9/notebooks/FedRAG_Track_A_Arch_B_v5_Kaggle.ipynb)
and verify the file digest before import. Follow the
[cell instructions](FEDRAG_BASELINE_FINAL.md#conditional-notebook-instructions)
once in a private copy. Keep all seven approval switches false in Git.

This external decision supersedes only the historical approval status
in the [preregistration](TRACK_A_PREREGISTRATION.md), [frozen amendment](TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md)
and [release artifacts](FEDRAG_BASELINE_FINAL.md#v5-release). The native
blocker was resolved before approval. Preserve the original labels and
bytes. Cell 2 requires the embedded plan to say `PENDING`.

## Scope and stopping rule

- One fresh private Kaggle T4 allocation. Starting it consumes this
  authorization, even if setup fails before generation. The 3,600-second
  maximum includes setup, manual pauses, verification and shutdown.
- Use only the pinned setup, backend, models and development inputs.
  Keep the existing 20 questions, 200 pages, five clients, A1 and A2,
  seed 42 and diagnostics ON within the existing privacy boundary.
- At most six preflight generations. All six must succeed before the
  study. At most 200 study generations across both layouts combined.
  Preserve the original reservations and every resource, provenance,
  privacy, integrity and acceptance check.
- Stop on completion, interruption, failed prerequisite, fault or limit.
  No retry, replacement, extension, checkpoint reuse or resume. No
  held-out access, formal evaluation, baseline freeze or Track B.

## Closeout

Keep `FedRAG_Track_A_Arch_B_v5_results.zip` private. Record its digest
and final flag if available. Record consumption even if no receipt
survives. A partial or unverifiable result cannot pass.

Independently verify the receipt and follow the frozen paired reporting
plan against [V4](TRACK_A_RESULTS.md#v4-p2-pilot-closeout) without rerunning
the control. Strict A2 requires unconditional EM ≥9/20 and technical
completion ≥19/20 alongside every frozen gate. The nonowner proposal
target ≤6/60 remains diagnostic.

Close architecture optimization after the measured outcome. Report the
observed result and limitations in the baseline record. A pass permits
manual review only. A failure leaves an implemented baseline without
scientific acceptance. No further optimization cycle is authorized.
