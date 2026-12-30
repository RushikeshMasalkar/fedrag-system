# Clean five-client study · local-choice.v1

## Supervisor summary

[The previous pilot](../results/phase-3p-results.md) delivered one correct equality
comparison across two clients in ten attempts. Nine decisions were
incomplete and no first bridge link passed. This supports feasibility on
one real example only. The new candidate constrains each silo to a single
locally anchored fact or no evidence. It has composed synthetic examples
offline. Live development and independent confirmation remain pending.
A failed engineering gate closes the evaluation with a negative result.

## Predeclared evaluation

Use the same ten development items and prior ordered split, pinned
HotpotQA distractor validation shard (Yang et al., EMNLP 2018,
CC BY-SA 4.0), pooled train and dev contexts and five logical clients.
Retain BGE-small, hybrid FAISS/BM25/RRF, five rows before whole-row
budget fitting, one local Qwen3-8B Q4_K_M, CUDA llama.cpp, 37 layers,
temperature zero, 2,048 context, 256 completion and 32 margin. See the
[architecture](../archive/architecture-history.md) and [limitations](../limitations.md).

One smoke and five regression completions precede ten plans, at most
50 single-choice calls and 50 judgments. No retries or extra control
run. Preauthorization allows at most 20 fresh plans, 100 selections
and 100 judgments. Combined maximum 336. The generator, planner, guard,
ranking and thresholds stay fixed. The confirmation is a disjoint sample
from the same development distribution. It does not touch held-out I6.

Before development inference, lock the optional split using seed
20261223. Exclude the first 25 questions of both train and development,
covering the documented ten-question training prefix and development
profiles up to 25. Sort remaining rows of the first 512 development
records by SHA-256 of the JSON seed and ID pair. Take the first 20 with
no shared IDs, normalized questions, source titles or whole document
bodies against the exclusions or already chosen rows. No use of topic,
answers, type, annotations or retrieval to select. Check file hashes,
development order and selection fingerprints again before scoring fresh
items. Use only the fresh context union in a separate five-store index
with the same partition and retrieval configuration. No replacement
based on outcomes. If verification or scoring preparation fails, record
the reason and skip. External data use outside project records and
semantic near-duplicates cannot be ruled out by these checks.

O1 compose must deliver a correct bridge and comparison with distinct
supporting sites, an annotated hit on each link and full annotation
coverage. Check question type independently in the scoring callback
after both decisions. Unknown types cannot satisfy the gate. Require
the checked query projection and local release invariants, no observed
breach or label leak and no interrupted development item. A privacy
rejection that prevents release is an observed limitation. If a check
detects an invariant violation the run stops. Authorization, readiness
and a verified split are all necessary. This is an engineering gate.
The study cannot certify general reliability or statistical superiority.

## Receipt and interpretation

Keep development and confirmation separate. A complete roster can
deliberately abstain. A rejected or failed packet makes the decision
incomplete. Never use an empty answer to score a technical failure.
Conditional EM, token F1 and coverage use complete decisions. Correct
delivery and annotation-grounded delivery use the full planned count.
Bridge slot rates use routes of structurally planned bridges. A joined
answer rate uses all planned bridge operations. Joint differences use
matched decisions only. See [metric definitions](../METRIC_DEFINITIONS.md).
Unobserved costs after interruption remain flagged. Generation tokens
and time, logical packet bytes and peak monitor measurements cover
different resources. Logical bytes exclude local prompt and index
traffic. Rows marked inherited reuse the shared failure. Results are
development diagnostics, without official joint or entailment scores.

## Private execution

Import [the notebook](../../../notebooks/FedRAG_Clean_Final_Kaggle.ipynb)
in private Python with T4 ×2 (GPU 0), persistence off, Internet for setup
only, no inputs or secrets. Allow 25 GiB temporary disk, 8–16 GiB RAM
and 7–10 GiB VRAM. Estimate 20–60 minutes including acquisition, another
10–35 minutes if confirmation runs, plus 10–30 minutes if CUDA builds
from source. Hardware and network timing are unverified.

1. Read scope and maximum cost.
2. Set CONFIRM_FRESH once. False approves development only. True opts
   into conditional confirmation. Run the cell.
3. Run resource diagnostics.
4. Set ALLOW_SETUP to True. Verify the pinned checkout and review the plan.
5. Set APPROVE_PLAN to True and fetch verified public inputs.
6. Verify backend, dataset, rankings and optional split status. Model
   and dataset clients use offline mode after acquisition.
7. Set RUN_STUDY to True and run once. Save the immediate verified ZIP
   and printed digest even if interrupted. Do not restart for accuracy.
8. Reverify and display the report and chart without generation.

After interruption, use 8 before 7 in the same intact session. A pending
question is skipped. Interrupted checks cannot resume. Finished work is
re-exported without inference. Keep the last verified download if a
session is lost. The metrics ZIP cannot restore private state. After
local verification stop and discard the private session and outputs.
Keep the archive, logs and any Kaggle notebook copies private.

## Reproduce and import

Parent f01dfd4304804ea5d6ff848e7aff742c9ab144ab. Local runtime tree
14d082a68e8905740a181a1cff62cf36ba3a2d29. Embedded patch SHA-256
e8d88989aa4a60d53db9e185982b085bfddc2c052250a7b47e0030607bff1db9.
Development plan 1a0d042bd2ca2c68cc34daff1f3976ba5cafbc3f6a8b0ae943562f23332050e9.
Opt-in plan 78aa7cd62ea62f23f1331466b0da15bf586ad1ed4196075ac2a33545a57f6ca4.
No GitHub modification required. The private delivery folder contains a
review patch against the parent. It includes the unpublished dependencies.
Do not reapply it over the working tree.

From the repository root, place the verified download outside Git in
the delivery directory. Substitute the digest printed by the notebook.

```bash
export UV_OFFLINE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
bash run run --no-sync python scripts/import_clean.py ../FedRAG_Clean_Final_Delivery/FedRAG_Clean_Final_results.zip PRINTED_SHA256
```

This checks digest, members, hashes, plan, calls and primary counts and
writes one local note per run under ignored local_data/clean_notes.
Import the latest receipt once. A duplicate digest or run ID is rejected.
For review and possible later publication see the private delivery
instructions. No publication is part of this study.
