# Phase 3I | Diagnostic results and development decision

19 December 2026 UTC • Synthetic development study • Partial run

**Decision.** Advance I6 as the provisional clean reference for the 16-question development pilot. Retain I7 for comparison. Keep the held-out evaluation closed. The five selected cases contain no designed genuine contradiction, so they cannot settle the voting policy.

## Provenance

Run `d1822c08b3a64fcd8379667d03038f9c` used [execution commit bd38c3d](https://github.com/RushikeshMasalkar/fedrag-system/tree/bd38c3d550afa36a618a3cfae1a53ea34969eed3). ZIP SHA-256 `8a9664cc0445246b8ac359791cca660282b9c2d6dc6492b9d21dc948005906ee`. All 51 listed file hashes matched. Dataset SHA-256 `883f07623916a925317a706010eb448003f6d6c9544cbe2a385a23473fe95078`. Five logical clients used hybrid retrieval on 144 synthetic documents and shared Qwen3-8B Q4_K_M. The results below use only the recovered rerun. The earlier run lost its archive and logged 27/40 completed observations, compared with 32/40 here. The variation remains unexplained.

## F15 — Source overlap and completion

75 distinct generation events produced 200 client rows including 125 derived observations. The 10 original rejections were all I1 (V2, k=5), five each in S01 and S11. Each matched an entire normalized document in the claim value. I2–I4 inherited 30 rejection records. This left eight incomplete arm–question observations and 96 scored policy decisions across 32 completed observations. Rejected packets are excluded from correctness scoring and counted separately. V3 (I5, k=5) had 0/25 rejections versus V2's 10/25. I0 (V1, k=1) also had 0/25. No general privacy guarantee follows.

## F16 — Verifier comparison on identical V3 outputs

| Arm | Supported | Unsupported | Local abstentions | Strict exact match | Strict policy correct |
|---|---:|---:|---:|---:|---:|
| I5 minimal V3 | 19 | 6 | 0 | 3/4 | 4/5 |
| I6 V3 + H4 | 19 | 0 | 6 | 4/4 | 5/5 |
| I7 V3 + local-relation.v1 | 18 | 0 | 7 | 4/4 | 5/5 |

Both verifiers removed all six unsupported answers. H4 preserved 19/19 supported answers. The relation verifier preserved 18/19, rejecting one supported S14 paraphrase. I6 and I7 each gave four correct answers and one correct abstention under all three voting policies. The policy replays share the same packets. Each local row is one client decision, and support uses the synthetic reference labels.

## F17 — Matched generation comparison

I2 and I6 share H4 and k=5. For the three jointly complete questions S02, S06 and S14, I2 retained eight supported claims, one unsupported claim and six abstentions. I6 retained nine supported claims, no unsupported claims and six abstentions. Strict policy agreement was 2/3 versus 3/3. In S14, I2 had four supported votes and one unsupported dissent. I6 had five supported votes. S01 and S11 provide completion evidence only for this pair.

In S06, all five unverified V3 claims were unsupported. They disagreed, and strict aggregation abstained. I6 instead abstained on all five clients. In S02, I6 filtered the sole unsupported dissent, allowing the four supported votes to produce a correct answer.

## Resources and next test

The study used 46,085 prompt and 5,413 completion tokens, with 4,981 MiB peak VRAM and 242.54 seconds of runner time. The notebook reported 270 seconds. Smoke and regression calls are separate. The evidence comes from manifest.json, failures.json and the generation, aggregation and resource CSVs.

Freeze I6 with strict aggregation as the development reference. Report I7, unverified I5, and alternate policy replays separately. Check true contradictions, insufficient independent support, duplicates and changed facts. Report failures against planned observations and paired comparisons on jointly complete cases. The larger development set includes diagnostic scenarios and is not independent confirmation.

## Audit of the recovered archive

The registration audit checked ZIP integrity, all 51 listed member hashes,
the eight configurations and event links. The diagnostic manifest records
2026-12-19 09:35 UTC, synthetic-3f-v1 seed 42 and the [fixed model revisions](../baseline/baseline-configuration.md).
The [notebook checkpoint](https://github.com/RushikeshMasalkar/fedrag-system/tree/9012cc2ece49f70f020fb0d53e3c55a72c268cc0)
pins the earlier execution commit. The notebook timing and lost attempt
come from the investigator. Only the recovered runner timing is archived.

Counts below use generation_metrics.csv grouped by arm on completed
query_metrics.csv rows and strict aggregation_metrics.csv decisions.
The three local columns partition five client decisions per completed question.

| Arm | Complete | Supported | Unsupported | Abstained | Strict EM | Strict compliance |
|---|---:|---:|---:|---:|---:|---:|
| I0 | 5/5 | 14 | 11 | 0 | 2/4 | 3/5 |
| I1 | 3/5 | 8 | 7 | 0 | 0/2 | 0/3 |
| I2 | 3/5 | 8 | 1 | 6 | 1/2 | 2/3 |
| I3 | 3/5 | 4 | 6 | 5 | 0/2 | 0/3 |
| I4 | 3/5 | 7 | 0 | 8 | 2/2 | 3/3 |
| I5 | 5/5 | 19 | 6 | 0 | 3/4 | 4/5 |
| I6 | 5/5 | 19 | 0 | 6 | 4/4 | 5/5 |
| I7 | 5/5 | 18 | 0 | 7 | 4/4 | 5/5 |

Of 75 original packets, 65 passed. The ten complete_source_overlap
failures describe normalized matches only. Private response wording is
unavailable. Completion time summed over origins was 202.330 s.
Resource metrics report 5,912,743,936 bytes peak process-tree RSS,
16,602 simulated original communication bytes, 7.30 ms verification and
4.72 ms scored aggregation. Of 96 decisions, 64 replay alternate policies.
See [metric definitions](../METRIC_DEFINITIONS.md) and [design](../PHASE3I_PROTOCOL.md).
