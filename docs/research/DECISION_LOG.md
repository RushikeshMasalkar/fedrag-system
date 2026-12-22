# Research decisions

| Stage and motivation | Hypothesis and comparison | Observation and interpretation | Alternatives, limits and decision |
|---|---|---|---|
| [Integration](../VALIDATION_STATUS.md) stalled before generation | Separate CPU retrieval from sequential GPU inference and check five routes on T4 | Two Windows trials stopped before generation. Kaggle completed one five-client question. | Host resources differ. Keep staged execution and avoid throughput claims. |
| [3F–G](FINDINGS.md) showed unsupported answers | Ground V2 and compare retrieval depth | S14 hits rose from 0/5 to 5/5 but abstention remained poor | Wording and incomplete cases complicate attribution. Diagnose rejection and local checks. |
| [3H](PHASE3H_RESULTS.md) showed false consensus | Compare H4 and H5 on H3 packets | H4 retained 8/8 supported claims versus H5 4/8 | Generic overlap and paraphrases may explain this small sample. Use I2 as initial control. |
| [3I](PHASE3I_RESULTS.md) investigated copied documents | Compare V2/V3 at k=5 and replay H4 versus relation screening | V3 had 0/25 rejections. H4 preserved 19/19 versus 18/19. | Shared errors, run variation and selected examples remain plausible. Advance I6 provisionally and retain I7. |
| Policy choice after 3I | Compare strict veto and both vote thresholds | All three reached 5/5 on I6 | No designed conflicts. Keep strict as reference pending [development](FULL_DEVELOPMENT_PROTOCOL.md). |

## Phase 3J

The [full study](FULL_DEVELOPMENT_RESULTS.md) showed that I7 removed one
more unsupported claim but lost three supported claims. Retain I6 to test
preservation, recognizing the small overlapping sample. All three voting
rules achieved 16/16 against different targets. Freeze strict as the primary
reference and evaluate all policies against that same target as well as
their own. Preserve historical fields and compare paired events prospectively.

### 2026-12-19 · Separate trainable pilot

Freeze J intact. Use an opt-in profile, trainable-only returns, exact
annotated sentences, local single-writer generations and strict missing
client accounting. Use constrained approval for central selection.
Defer general composition, distributed recovery claims and any experimental
optimization until their respective evidence or specifications exist.

### 2026-12-21 · Separate retrieval effect

Measure frozen versus FedProx on identical HotpotQA prefixes. Pooled dev
contexts in the earlier pilot could enter negative mining. Use separate
train-only stores and pay five additional evaluation builds. Retain the
empty monitor bucket. Pin the HTTPS conversion because the original host
was unreachable. See the [3K protocol](PHASE3K_PROTOCOL.md).

### Phase 3L · Clean generation

Keep frozen BGE as the primary retriever after the 3K ceiling result.
Measure H4 on replayed guarded packets. Preserve strict quorum and use
chain.v1 only in an optional arm. Disable optional Hub kernels before
Transformers imports for both arms after the reported offline activation
failure. Preserve the CUDA, cache and file integrity checks.

### Phase 3L review · 21 December 2026

Keep [the partial result](PHASE3L_RESULTS.md) and quarantine the earlier
zero-record attempt. Preserve quorum, vetoes and guard. Diagnose evidence
per prompt and vote survival before expanding the sample. Treat guard
failures as missing. Do not select a policy by observed development EM.

### Phase 3M design · 21 December 2026

Rebuild a single public reference from the same checked prefixes. The
[comparison](PHASE3M_PROTOCOL.md) changes ranking, context, guard scope
and voting together. Retain all valid local routes alongside the common
complete subset to reveal attrition. Disable public inference on failed
isolation checks. Freeze the comparison before observing new scores.

### 2026-12-22 · Complementary evidence

Keep [3M](PHASE3M_RESULTS.md) as a finished partial diagnostic. Retain H4,
guard and strict voting as the reference. Test separate, locally cited
facts from distinct sites in a new protocol. The historical chain rule
requires two votes on each link and cannot accept two singleton links.
Do not select a policy by development EM or freeze the candidate.

### Phase 3N · Contract choices

Use literal question anchors, fixed slot types and one locally owned
citation per atomic fact. All three spans must occur separately within
40 words in one cited sentence. Require explicit bridge names, identical
comparison attributes and compatible units. Conservative lexical validation
may exclude paraphrases. Invalid claims fail the envelope. Empty outputs
remain valid abstentions. Keep the stricter same-packet replay separate
from strict voting on complete answers.
