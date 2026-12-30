# FedRAG Phase 3I | Full development evaluation

19 December 2026 UTC · Synthetic development data · Partial overall run

**Decision.** Keep I6 under strict voting as the provisional reference. Freeze it before independent testing. Retain I7 and majority voting as comparators. The five diagnostic scenarios overlap this development set. These results do not establish performance on unseen questions.

## Provenance and completeness

Run `79be9a5ccbeb45e5bac71ac300446b81` used [execution commit bd38c3d](https://github.com/RushikeshMasalkar/fedrag-system/tree/bd38c3d550afa36a618a3cfae1a53ea34969eed3). All 51 listed SHA-256 digests and ZIP integrity passed.

- ZIP SHA-256 `6cd097dfff8212d277bcf52535b19229813d0dfbbdb1487f5a9329a23bbabf54`
- Dataset SHA-256 `b0ad8941d58bc454519c3a3fadc573c6ef584d40563107c419759eb72b84fba3`
- 450 documents, five logical clients, 15 scenario categories and 16 questions including two S12 variants. BGE-small hybrid retrieval and one shared Qwen3-8B Q4_K_M generator.
- 119/128 arm–question observations completed. The 357 scored voting decisions are three replays per completed observation. They are correlated.
- 240 original client routes, six empty-store skips, 234 actual calls and 400 derived rows. 144,309 prompt tokens and 16,906 generated tokens. Runner time 881.52 seconds, setup 140.98 seconds, peak VRAM 4,981 MiB.
- I0 lost S06 to one unknown citation. I1 lost S01 and S11 to ten complete-source matches. I2–I4 inherited those ten rejections each. These are 11 original failures and 30 inherited records. V3 had zero rejections across 78 calls.

## Strict voting results

EM uses completed questions with a designated factual answer. Abstentions on those questions score zero even where the voting policy requires abstention. Policy agreement includes S06, which has no answer. An incomplete question receives no decision.

| Arm | Complete / planned | Factual EM | Correct / answered | Policy agreement |
|---|---:|---:|---:|---:|
| I0 V1 top 1 | 15/16 | 5/15 | 5/5 | 10/15 |
| I1 V2 top 5 | 14/16 | 3/13 | 3/4 | 8/14 |
| I2 V2 + H4 | 14/16 | 7/13 | 7/7 | 13/14 |
| I3 V2 + H5 | 14/16 | 3/13 | 3/4 | 8/14 |
| I4 V2 + relation | 14/16 | 7/13 | 7/7 | 13/14 |
| I5 V3 top 5 | 16/16 | 6/15 | 6/6 | 12/16 |
| I6 V3 + H4 | 16/16 | 10/15 | 10/10 | 16/16 |
| I7 V3 + relation | 16/16 | 9/15 | 9/9 | 15/16 |

## Verified findings F21–F25

**F21.** On the 14 shared completed questions, I6 improved strict agreement from I2's 13/14 to 14/14 and EM from 7/13 to 8/13. The difference was S14. S01 and S11 contribute completion evidence only for this pair.

**F22.** Matching by generation event, I5 emitted 54 supported and 24 unsupported answers, plus two empty-store abstentions. I6 retained all 54 supported answers and removed 23/24 unsupported answers. It made 25 local abstentions total. Filtering corrected unnecessary strict abstentions in S02, S03, S04 and S13.

**F23.** In S15, client 1 retained one unsupported claim with a relevant citation. Relevance alone did not establish the complete distributed fact. The other four clients abstained. The coordinator required two supporters and abstained. Across all 16 questions I6 accepted zero unsupported global answers.

**F24.** I7 removed 24/24 unsupported answers, retaining 51/54 supported ones. It removed two supported claims in S13 and one in S14. The loss of both S13 supporters induced a global abstention. This is a trade-off between local filtering and global coverage.

**F25.** I6 identified all three designed conflicts (S07–S09) with zero false positives among 13 other questions. Strict voting answered S01–S04, S10, S11, both S12 variants, S13 and S14. It abstained on S05 (one supporter), S06 (irrelevant evidence), S07–S09 (conflicts) and S15 (distributed facts).

| I6 policy | Answers correct / emitted | EM | Coverage | Decisions matching fixed strict targets |
|---|---:|---:|---:|---:|
| Strict | 10/10 | 10/15 | 10/16 | 16/16 |
| Majority | 12/12 | 12/15 | 12/16 | 14/16 |
| Four of five | 7/7 | 7/15 | 7/16 | 11/16 |

Majority additionally answered S07 and S09. Four-of-five answered S09 but abstained on S03, S04, S10 and S13 where strict returned correct answers. The last column applies the same strict reference to all policies. It is a separate calculation from exported policy_ok.

## Scoring issue and next step

METRICS.md describes policy_ok as requiring abstention on conflicts, but S07 majority and S09 majority and supermajority have conflict=True, answered=True and policy_ok=True. The CSV effectively allows policy-dependent targets here. All three I6 policies score 16/16 against their own rules. The [versioned scoring audit](../METRIC_DEFINITIONS.md) separates these targets without altering historical rows.

Recomputed from manifest.json, generation_metrics.csv, aggregation_metrics.csv, resource_metrics.csv and failure records. No fresh inference or model changes were made.

## Interpretation and S15 audit

Independent recomputation from the archived client and decision rows confirmed
the table counts, including policy-specific agreement of 16/16 for each
I6 policy. Strict I6 yielded 100% rule compliance (16/16), 100% selective
accuracy (10/10), 66.67% factual EM (10/15), and 62.50% coverage (10/16).
These answer different questions. The fixed target requires abstention
on some questions with designated answers.

S15 client 1 had a shown hit and citation relevance 1.0. The design
splits the origin-to-relay and relay-to-destination links across two
stores. Neither can independently demonstrate the end-to-end relationship.
H4 tests identifier and answer-word presence and can accept a term from
a partial link. A controlled transfer example reproduces this lexical
limitation. The historical wording and exact reasoning are unavailable.
One vote was insufficient under the two-client minimum. Future work could
evaluate explicit link composition separately. Frozen I6 remains unchanged.
