# Architecture B V5 · final development authorization

**30 December 2026 · AUTHORIZATION_CONSUMED · DEVELOPMENT_FAIL**

The [original authorization](https://github.com/RushikeshMasalkar/fedrag-system/blob/b03b7f4741039268bd1076c2ecdc8ccda83db203/docs/research/TRACK_A_V5_AUTHORIZATION.md)
was used once. The [verified closeout](../results/track-a-v5-closeout.md) records
one final session, six preflight generations, 200 study generations and
zero uncertain calls. No allocation or calls remain. No retry or resume.

The project owner explicitly authorized one final development pilot of
`track-a.arch-b.v5` with `source-bound-literal.v1`. This authorization
was separate from the seven previously consumed Architecture B authorizations and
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

The [pinned notebook](https://github.com/RushikeshMasalkar/fedrag-system/blob/7f4b64924d8bf556f6772ba7636c27bd6b22efd9/notebooks/FedRAG_Track_A_Arch_B_v5_Kaggle.ipynb)
and [frozen amendment](../TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md) retain
their original labels and bytes. The [release record](../FEDRAG_BASELINE_FINAL.md#v5-release)
and this external decision preserve the history. The embedded `PENDING`
label confers no authority. All seven repository switches remain false.

## Scope and stopping rule at authorization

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

The final private `FedRAG_Track_A_Arch_B_v5_results.zip` was 41,011 bytes.
Its SHA-256 was `f09ac82231987f969723735787d3c5b79a4b95e8781043ccff161f739e215367`.
The production reader verified the final flag, diagnostics ON and exact
authorized identity. Strict A2 reached 3/20 unconditional EM and 13/20
technical completion, below 9/20 and 19/20. The nonowner diagnostic was
0/60. The observed result closes architecture optimization permanently for
this cycle. V4 remains the historical comparator. No freeze or formal
evaluation is approved.
