# Track A · evidence and results

## Final V5 closeout

**30 December 2026 · DEVELOPMENT_FAIL · AUTHORIZATION_CONSUMED.**
Architecture optimization is permanently closed for this cycle.
[Full paired analysis](TRACK_A_V5_CLOSEOUT.md) · [Final baseline](FEDRAG_BASELINE_FINAL.md) ·
[Freeze record](TRACK_A_FREEZE.md) · [Authorization](TRACK_A_V5_AUTHORIZATION.md)

| Strict A2 | EM | Complete | Coverage | Selective EM | F1 | Owner Recall@5 |
|---|---:|---:|---:|---:|---:|---:|
| V4 comparator | 8/20 | 16/20 | 11/20 | 8/11 | 0.4667 | 40/40 |
| V5 final | 3/20 | 13/20 | 8/20 | 3/8 | 0.2167 | 40/40 |

The exact production readers verified both private archives. V5 recorded
six preflight and 200 study calls with zero uncertainty. Q9, Q10, Q15
and Q17 lost completion after seven schema-stage rejections. Q4 changed
from correct to incorrect agreement. Q11 regained completion without EM.
Q2, Q14 and Q19 stayed correct. A1 completion fell from 17/20 to 14/20
with no answers in either run. The diagnostic target was met, but both
primary gates failed. V4 remains the historical comparator only.

## Earlier development decisions

**28 December 2026 · [V4 P2 pilot DEVELOPMENT_FAIL](#v4-p2-pilot-closeout).**
Strict A2 scored 8/20 EM and 16/20 complete. The [fixed v3 control](#v3-p0-pilot-closeout)
remains at 7/20 and 15/20. All seven pre-V5 Architecture B authorizations
are consumed and the baseline remains unfrozen.

The [pre-pilot engineering audit](FEDRAG_BASELINE_FINAL.md#engineering-audit)
covered signed decimals, simulated decisions and interruption. The
native gate passed 30/30 handoffs and 2,730/2,730 mask checks. Those
engineering results are separate from the final measured result above.

## Citation-first V3 complete

29 December 2026 · **INCONCLUSIVE · AUTHORIZATION_CONSUMED**.
The [verified paired results and H4 audit](TRACK_A_CITATION_CLOSEOUT.md)
cover 88 checked generations and 40 closed pairs. Supported proposals
rose 18 → 21 and unsupported proposals fell 6 → 3. Missing stayed 1 → 1
on mandatory abstention ID 33. Correct releases rose 16 → 18, unsupported
releases fell 5 → 2 and H4 failures rose 3 → 4. No calls remain.

### Separate offline verifier screen

The [predeclared screen](TRACK_A_VERIFIER_PROTOCOL.md) used new invented
evidence only. The [relation prototype](TRACK_A_VERIFIER_RESULTS.md)
blocked all 200 semantic negatives, yet missed 15/40 positives in the
second panel. **HOLD**. This does not rescore V3 or change V4.

### Clause-level external evaluation

The [preregistered comparison](TRACK_A_CLAUSE_PROTOCOL.md) passed both
development screens and failed both [external panels](TRACK_A_CLAUSE_RESULTS.md).
Clause false accepts and rejects were 0/100 and 12/40 on C, 5/100
and 17/40 on D. All five false accepts were conflicts. Every mandatory
denial held. **HOLD**. No production change or benchmark inference.

### Offline generation contract

The [V4 failure matrix and recovery bounds](TRACK_A_GENERATION_GROUNDING.md)
show why fixing Q11 alone cannot clear completion. A passage and literal
claim passed scripted engineering checks. That study measured no model outcome.

## Citation-first V2 GPU discovery

29 December 2026 · **INFRASTRUCTURE_BLOCKED · ZERO_GENERATION · PARTIAL_RECEIPT · AUTHORIZATION_CONSUMED**

The [V2 allocation](TRACK_A_CITATION_BEHAVIOR.md#infrastructure-v2-authorization)
stopped at worker readiness in Cell 4 after 70.405 seconds through the
snapshot. The manifest records discovery and `gpu_discovery`. The
underlying setup category remains `resource`. No weights stage was
reached. No request was reserved, completed, checked or uncertain.
All 88 slots expired and zero pairs closed. V1 and V2 remain separate.

The original V2 reader at `554f36439b037dab7d2344174c142255247ce75f`
verified the 5,744-byte private ZIP with the full frozen environment.
All nine members, CRCs, eight SHA-256 entries and the numeric recount
passed. V3's historical reader reproduced the same result. The outer
digest was computed locally. No independent Cell 9 digest was available
to authenticate the delivered file.

The evidence cannot distinguish command resolution, command exit,
timeout, parsing, visibility or missing identity. No new behavioral
measurement or baseline change follows from this setup failure.

## Citation-first setup stop

28 December 2026 · **INFRASTRUCTURE_BLOCKED · ZERO_GENERATION · PARTIAL_RECEIPT · AUTHORIZATION_CONSUMED**

One separate private synthetic allocation was spent under
[637013c](https://github.com/RushikeshMasalkar/fedrag-system/commit/637013c2014f6c2ff5d619c896ff2393ae634157).
The operator reported a Cell 5 resource stop, skipped cells 6–8, used
cell 9 to download the partial archive and terminated the session.
The [original production reader](https://github.com/RushikeshMasalkar/fedrag-system/blob/2683178e2c6240207f4585e23d1742809b404a31/tests/behavior/receipt.py)
independently verified the private 5,343-byte ZIP, its nine members,
CRCs, checksums, identity and numeric recount. SHA-256 was
`91be5ac9e3a17920b41dc925e746891feea61e83a9a38955b3019e82804f6d76`.

| Verified item | Observation |
|---|---|
| Mode, phase, stop and decision | `synthetic`, `setup`, `resource`, `partial` |
| Elapsed through snapshot | 193,707 ms, all setup. Shutdown time is outside the receipt. |
| Preflight, admission and study | 0/6, 0/2 and 0/80 |
| Reservations, completions, checked, uncertain | 0, 0, 0, 0 |
| Unused | 88, all expired |
| Closed pairs, unpaired checks, template and tokenizer requests | 0 each |
| Binary, libraries and four peak resource observations | All null |

The original worker had yet to enter its weights stage. The failing
resource predicate is unknown. No efficacy, sampling, admission or
behavioral failure can be inferred. This is separate from all seven
Architecture B attempts. The [investigation and prospective repair](TRACK_A_CITATION_BEHAVIOR.md#investigation)
grant no new execution authority.

## Why restrict the task to short factual answers?

The previous HotpotQA studies established several distinct bottlenecks.
These historical denominators differ from the Track A unconditional metric.

| Evidence | Observation | Interpretation |
|---|---|---|
| [3K](PHASE3K_RESULTS.md) | Both retrievers recovered 19/20 gold pages at five and 20/20 at ten. | The small pilot did not distinguish frozen BGE-small from FedProx. It did not measure answer delivery. |
| [3L](PHASE3L_RESULTS.md) and [3M](PHASE3M_RESULTS.md) | Strict EM was 0/6 scorable decisions in the five-site conditions. Four queries were incomplete. | Title overlaps, conflicts and H4 filtering could remove useful votes even with relevant evidence. |
| [3N](PHASE3N_RESULTS.md) | Structural acceptance rose from 0/10 to 10/10 under span constraints. Only 3/10 met the literal two-site conditions. | Plan validity alone did not establish local answerability. |
| [3O](PHASE3O_RESULTS.md) | 22/25 annotated facts shown, 47/50 extraction routes failed, zero nonempty approvals and zero semantic checks. | Evidence access frequently failed to produce usable claims. |
| [3P](PHASE3P_RESULTS.md) | Five nonempty approvals and nine semantic checks yielded one correct cross-client comparison. | Nine decisions remained incomplete. |

**Investigator report only.** The [Clean Final](CLEAN_FINAL.md) development
run reportedly showed 22/25 facts across ten questions, approved ten
nonempty O1 responses and made 25 semantic checks. One correct comparison
and one conflict abstention were complete. Eight decisions were incomplete
and no bridge answer completed. The development gate failed and fresh
confirmation was skipped. The reported ZIP SHA-256 is
`9b7725d2afb2e2f650e71ba1297eb447c901dbed657c861516c9f428e84e8d2d`.
That ZIP was absent at review. No registration or independent verification
of this report has occurred. Earlier records remain unchanged.

Track A asks whether short answers can be delivered with two distinct
voters under controlled page replication. A1 shows the cost of limited
local evidence. A2 changes both availability and index size. Client
agreement on two copies of a page is correlated. Differences between
these conditions cannot be attributed solely to reasoning ability.

## Reproduced software observations

The original NQ reader is an answerable-page pilot. A prefix with
mixed answer types and no dedicated held-out corpus would not implement
the [registered selection rule](TRACK_A_PREREGISTRATION.md). The separate
reader checks original UTF-8 byte and token boundaries, retains eligible
aliases, and rejects inadequate pools. Public mirror metadata and Parquet
footers identified the specified columns and row counts. This establishes
neither how many questions will survive nor the final content digests.

A pre-change fixture reproduced a legitimate name blocked as a whole
source. Retrieval supplies document text, title and chunk text to
`EgressGuard.approve`. After schema, citation and configured redaction
checks, it normalizes and flattens claim keys and values. A complete
title can thus match even when the body and retrieved passage are much
longer. The original decision protects all titles irrespective of origin.
The new client adapter replays this decision against the same proposal,
restricts the title exception to one unambiguous approved public title
with a supported short value, and rechecks all remaining protected
sources. No title string, raw claim, handle, document ID or rejected
response is required for the exported comparison.

The direct schema permits an empty claim list. H4 checks lexical overlap,
query identifiers and content words within each citation. It can reject
paraphrases and accept a wrong relation. Track A counts nonempty
verification failures as missing client responses. This avoids counting
filtered claims as voluntary abstentions. Unapproved or unsupported
proposals never become votes. A trusted local evaluator attaches scores
after serialization and coordination. Requests carry just a question and
its opaque ordinal. One trusted host still sees all data and processes.

## Measurement register after offline audit

| Quantity | Development | Evaluation |
|---|---|---|
| Trusted ZIP SHA-256 and lock identity | Both ZIPs verified, no lock | Pending |
| Counts, exclusions, page lengths, overlap and manifests | Verified, same cohort | Pending |
| Site allocations, chunk counts, index size, peaks and requests | Recorded in both receipts | Pending |
| Retrieval, visible evidence, quorum, generation and H4 | Verified, see audit below | Pending |
| Original and revised disclosure proxies with denominators | Proxy rates only, no adjudication | Pending |
| A1 and A2 strict, majority and supermajority EM, F1, coverage, selective EM, technical completion | Recorded in private comparison tables | Pending |
| Seed summaries, paired intervals, gains and losses | One assignment seed only | Pending |
| Gate, dominant limitations and decision | Development closed, no lock | Pending |

After offline import, retain the verified merged ZIP, digest,
`results.md`, `decision.json`, `summary.json`, `accounting.json`,
`resources.json`, four CSVs and seven SVG figures. The checkpoint
records corpus and allocation audits. For policy rows use every planned
question, including uncertain requests. Client statistics use five
planned routes per question unless conditioned on observed proposals,
authorized owners, H4 checks or answered decisions. Rank refers to the
first chunk from the annotated page. A citation hit also requires a
reference span. Neither proxy is an entailment judgment. The proxy
denominator for guard errors is restricted to eligible supported correct
proposals. Verified false-block rates remain unavailable without
independent adjudication. Cluster intervals resample questions across
all paired jobs. Discordant counts are paired seed-question observations.

## Resources and scope

Planning estimates for one T4, including full-page indexing, are 10–30
minutes for provisioning, 25–75 minutes for both development jobs and
1.5–4 hours per evaluation seed with both layouts. Allow about 6–16 GPU
hours across four separate sessions, subject to external service speed,
page lengths and backend build time. Allow 30 GiB free temporary disk,
8–14 GiB RAM and 7–11 GiB VRAM. Cold model transfer is about 5.16 GB,
plus the locked environment and CUDA backend. Data transfer is 192,114,191
bytes for development and 570,703,958 bytes for an uncached evaluation
session including reconstruction of the development exclusions. These
are estimates and metadata sizes. Record actual timings and peaks from
verified receipts. Hard admission requires 4 GiB effective free RAM and
7 GiB free VRAM. A bounded release of runner-owned file cache is advisory.

The sample is limited to selected shards, articles and answer formats.
One-page answerability does not guarantee a single reasoning step.
Previously undocumented exposure and model pretraining overlap cannot
be excluded. No general privacy, benchmark or robustness claim follows.
StrategyQA remains a possible secondary benchmark for comparability with
the original AgentPoison replication. It would require a separately
registered yes/no contract, evidence mapping, split, metrics and gate.
It is outside this implementation.

## Verified initial development · 23 December 2026

The private result ZIP had SHA-256
`dbc6a9437f04aece2654b2e35bc97a1894bcc5818208532bbf913270c67c6b6d`.
CRC checks, 19 member digests, candidate, protocol, manifest, assignments,
configuration and call totals passed verification. The historical importer
registered the result once. The following recount used checkpoint rows
independently of the summary. Fingerprints verify the recorded cohort.
This audit did not fetch the underlying corpus or reconstruct labels.

Among 1,071 train records, 196 were eligible. The sample contained 20
questions and 200 distinct pages including 180 distractors. Mean page
length was 4,319 words and maximum length was 11,653. Five logical sites
used seed 42. A1 indexed 9,048 chunks and A2 indexed 18,096. Both retrieved
the annotated page at rank one for every owning client. The primary
development result was 35% unconditional EM with 55% completion. This
was inadequate for readiness. The held-out gate has not been run.

| Layout and policy | EM | Mean F1 | Complete | Coverage | Selective EM | Conflict | Below quorum | Clients / unique pages per answer |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A1 each policy | 0/20 | 0 | 11/20 | 0/20 | Undefined | 3/20 | 6/20 | Undefined |
| A2 strict | 7/20 | 0.35 | 11/20 | 8/20 | 7/8 | 1/20 | 0/20 | 2 / 1 |
| A2 majority | 7/20 | 0.35 | 11/20 | 8/20 | 7/8 | 1/20 | 0/20 | 2 / 1 |
| A2 supermajority | 0/20 | 0 | 11/20 | 0/20 | Undefined | 1/20 | 8/20 | Undefined |

A2 strict delivered eight answers backed by 16 client votes and eight
within-question distinct-page counts. The two votes always came from
copies of the same page. Replication permits quorum but does not provide
independent corroboration. Nine decisions per layout lacked all five
responses. Every planned question remained in unconditional EM and F1.

| Local measurement | A1 | A2 |
|---|---:|---:|
| Owner page recall at 1, 5 and 10 | 20/20 | 40/40 |
| Two clients shown annotated page and span | 0/20 | 18/20 |
| Answer / empty / H4 rejected / guard rejected / budget rejected | 14 / 77 / 6 / 2 / 1 | 25 / 62 / 8 / 3 / 2 |
| H4 approval | 14/20 | 25/33 |
| H4 preservation among checked citation hits | 8/10 | 17/22 |
| H4 approvals without a citation hit | 6/14 | 8/25 |
| Original / revised blocks among permitted proxy hits | 2/10 → 0/10 | 4/22 → 0/22 |
| Original / revised blocks among all citation hits | 2/10 → 0/10 | 6/24 → 2/24 |
| Required budget / uncertain title / unclassified blocks | 1 / 2 / 0 | 2 / 3 / 0 |
| Prompt / completion tokens | 112,067 / 1,980 | 112,787 / 2,993 |
| Logical request / response bytes | 6,610 / 11,401 | 6,610 / 12,208 |
| Retrieval / generation seconds | 2.15 / 195.60 | 3.34 / 213.89 |
| Recorded mean question latency, seconds | 9.92 | 10.92 |

The Tesla T4 session recorded 200 study requests, six prechecks, zero
uncertain requests, 37 offloaded layers and 717.96 runner seconds.
Peak GPU use was 5,889 MiB. Peak monitored RSS was 7,458,570,240 bytes
and host used memory was 4,366,086,144 bytes. These counters have
different scopes. Question latency excludes indexing and setup.

### Scoring audit

At A2 ordinal 5 both winning sites, 2 and 3, passed H4 and disclosure,
had local EM 1 and a citation hit. Global EM and F1 were zero.
The direct schema and serialized envelopes retain the answer string.
The historical coordinator groups case-folded word tokens and returns
the space-joined comparison key. The NQ scorer lowercases, removes
ASCII punctuation, removes standalone articles and compares token lists
against all aliases. A decimal such as `3.14` became `3 14` globally,
while its reference scored as `314`. Controlled tests also reproduced
losses for separators, apostrophes, hyphens, date formatting and Unicode
case folding. Article removal alone need not cause a loss.

This is a confirmed surface-loss defect. With the same references either
original winning value had local EM 1. The exact string and punctuation
at ordinal 5 are unavailable in the sanitized receipt. No historical
decision was rescored or replaced. The amended scorer uses only the
selected approved surface, even if other forms would score higher.

### H4 and disclosure audit

For A2, ordinals 7 and 15 each lost two locally correct citation hits.
Ordinal 8 lost one. Ordinal 11 matched a reference but lacked contiguous
span and citation support. At 12 the proposal failed local EM and span
support. At 16 the answer was locally incorrect and present as a span
without the annotated evidence. H4 can miss inflections or aliases,
requires all numeric identifiers and up to two content matches in each
citation, and does not bind subject to relation. A controlled paraphrase
failed H4 and a wrong-author example with two sentences passed it.
These tests establish failure modes. The actual lexical trigger for each
historical rejection cannot be inferred without the rejected text.

At 6, two reference-correct, cited, span-supported proposals failed
complete title overlap and the permission screen. At 8 a further title
block lacked reference and span support. Exact title eligibility, partial
title containment and overlapping protected material cannot be resolved
from those flags. Original A2 guard replay recorded seven complete-source
blocks and one sequence block. The revised path recorded three title and
two budget blocks. A2 ordinal 3 exceeded the answer budget despite passing
the historical guard. Ordinal 13 also triggered document sequence overlap.
A1 originally had four complete-source and one sequence block, then two
title-related and one budget block. Required budget blocks and uncertain
title cases are disjoint here.

Zero of 22 is conditional on permission. It excludes the two disputed
ordinal 6 hits. The broader 2/24 measures exposure to blocking among
citation hits, without establishing disclosure eligibility. An absence of
a citation hit also cannot establish semantic false acceptance. No
independent adjudications were available. Verified false-block rates
remain undefined.

### Pre-correction status (historical)

The [amendment](TRACK_A_PREREGISTRATION.md) describes the sole correction.
The importer writes matched Markdown and CSV tables when the complete
corrected development receipt is registered alongside the original.
Report technical failures, diagnostic replays and the measured result
even if the correction fails. The initial record predated the correction. The final audit below supersedes that status.

### Offline validation of the correction

On 23 December 2026, 429 tests passed with three dependency deprecation
warnings and no failures, including 79 Track A tests. Ruff, the dependency
lock check, standard mypy across 108 files and the stricter check of ten
Track A Python files passed. The 18 frozen I6 file digests and overall
fingerprint matched. The corrected notebook passed JSON schema and
code-cell checks. Applying its embedded patch to a clean parent checkout
reproduced the recorded execution tree and source identity. A mocked
progress event delivered identical ZIP bytes and rejected a mismatched
digest. These checks used local fixtures and archived measurements.
Corrected real-model accuracy, error rates and costs remain unknown.

## Final offline architecture audit

**23 December 2026 · Verified development evidence.** The correction
delivered no answers. The immediate failure was the client verification
step. Retrieval still showed reference-bearing evidence at both owners
on 18 of 20 A2 questions. The corrected verifier rejected every one of
the 50 nonempty proposals that passed the preceding controls.

### Provenance and independent recount

The corrected archive was found in Downloads and copied unchanged to
the private delivery directory. Both supplied outer SHA-256 values,
ZIP CRCs and all 19 internal member digests per file passed. The original
registration was retained. The corrected archive was registered once.
The regenerated ZIPs have their own hashes. Their checkpoint bytes match
the corresponding source archives. The two source identities match the
pinned notebooks. Model files, backend binary and libraries match across
runs. Candidate specifications differ. Both datasets match in full,
including question order, corpus and allocation digests in the
[freeze record](TRACK_A_FREEZE.md). This verifies archived identities,
without reacquiring pages or inspecting evaluation examples.

We recounted the 400 local records from the two checkpoint files,
cross-checked them against the client CSVs and summed the strict policy
rows. Each run executed 200 study completions and six checks, with no
uncertain calls. The corrected T4 runner took 604.86 seconds and peaked
at 5,889 MiB VRAM. Both receipts report integrity intact and zero
flagged leaks or violations. Guard blocks indicate enforcement. They do
not establish that information escaped.

| Layout and generation | Strict EM | Mean F1 | Complete | Answered | Selective EM | Owner recall at 5 | Two owners shown page / reference span |
|---|---:|---:|---:|---:|---:|---:|---:|
| A1 original | 0/20 | 0 | 11/20 | 0/20 | Undefined | 20/20 | 0/20 · 0/20 |
| A1 corrected | 0/20 | 0 | 3/20 | 0/20 | Undefined | 20/20 | 0/20 · 0/20 |
| A2 original | 7/20 | 0.35 | 11/20 | 8/20 | 7/8 | 40/40 | 20/20 · 18/20 |
| A2 corrected | 0/20 | 0 | 2/20 | 0/20 | Undefined | 40/40 | 20/20 · 18/20 |

The A2 completion decline was 45 percentage points. Its unconditional
EM decline was 35 points. The two corrected complete A2 decisions were
all-empty responses at zero-based ordinals 5 and 18. A1's three were
5, 16 and 18. Every other corrected question was technically incomplete.
A submitted empty claim list establishes abstention, without proving
that local evidence was absent. In particular, both owners had displayed
support at A2 ordinal 5. Neither downstream scoring nor a voting rule
can recover evidence that generated no valid nonempty packet.

| Layout and generation | Nonempty proposals | Explicit empties | Guard | Budget | Verification rejects | Released answers |
|---|---:|---:|---:|---:|---:|---:|
| A1 original | 23 | 77 | 2 | 1 | 6 | 14 |
| A1 corrected | 18 | 82 | 2 | 0 | 16 | 0 |
| A2 original | 38 | 62 | 3 | 2 | 8 | 25 |
| A2 corrected | 37 | 63 | 3 | 0 | 34 | 0 |

Each row accounts for 100 routes. No runtime or malformed-response losses
were observed here. Budget failures disappeared, but this paired design
does not isolate the effects of the prompt, schema, stochastic execution
or verifier across runs.

### Matched verifier evidence

A citation hit requires reference EM, the annotated page with a reference
span and local normalized contiguous support in every citation. It is a
conservative annotation proxy, not semantic adjudication. Preservation
counts accepted hits among checked hits. The last column mirrors the
registered unsupported-acceptance proxy. Neither a different source nor a
missed alias proves a factual error.

| Proposals | Check | Accepted / checked | Hits preserved | Approvals lacking hit / approvals |
|---|---|---:|---:|---:|
| Original A1 | H4 | 14/20 | 8/10 | 6/14 |
| Original A2 | H4 | 25/33 | 17/22 | 8/25 |
| Corrected A1 | Recorded H4 | 14/16 | 8/9 | 6/14 |
| Corrected A1 | Extractive v1 | 0/16 | 0/9 | Undefined |
| Corrected A2 | Recorded H4 | 30/34 | 19/22 | 11/30 |
| Corrected A2 | Extractive v1 | 0/34 | 0/22 | Undefined |

Among checked corrected proposals without a hit, H4 accepted 6/7 in
A1 and 11/12 in A2. The extractive check accepted 0/7 and 0/12. This
alternative denominator measures a different quantity. Rejecting
everything cannot establish precision. Original proposals have no
extractive decisions. Retrospective extractive replay on those texts
is impossible from these receipts.

### How all 50 proposals were lost

| Layout | Relation | Ambiguous | Nonliteral | Missing | H4 approvals rejected |
|---|---:|---:|---:|---:|---:|
| A1 | 14 | 1 | 1 | 0 | 14 |
| A2 | 31 | 2 | 1 | 0 | 30 |

All three ambiguous responses were citation hits at ordinal 9. The two
nonliteral responses were at ordinal 11 and failed H4 as well. Among
the 45 relation rejections, 28 were hits. H4 accepted 41 of those 45.
Thus an H4 veto alone cannot explain that category. The following trace
distinguishes observed return codes from possible mechanisms.

1. **Local inputs.** The corrected prompt asks for one literal short
   answer and a single local handle. The client validates the direct
   schema, handle uniqueness, retrieval membership and agreement of the
   stored document, chunk, index and model with the shown row. It then
   checks length, disclosure, redaction, protected copying and title
   rules. A public-title exception still needs H4. Only the cited chunk
   reaches the extractive screen. Neither nearby chunks nor other silos
   can supply missing context.
2. **Historical check.** H4 requires nonempty content in the answer,
   answer tokens in every cited passage and all question tokens
   containing digits. Without identifiers it also requires up to two
   overlapping question content words. It uses token sets over a whole
   chunk. Corrected prompt outputs were often compatible with this test.
   It cannot reliably bind a predicate to the right subject.
3. **Question screen.** Missing passages or a value without word tokens
   return `missing`. Anchors are case-folded word tokens minus a fixed
   function-word set. Empty anchors or a question containing a listed
   negative, hedge or contraction return `ambiguous`. No model
   uncertainty is measured. An entity name can contain such a word.
4. **Literal screen.** Unicode NFKC, lowercasing, curly apostrophe
   substitution and whitespace folding precede escaped substring search.
   Word, sign and decimal/grouping boundaries restrict matches. The
   separate citation proxy uses word tokens, so agreement is not assured.
   A passage without the literal value returns `nonliteral`.
5. **Evidence window.** A second search splits the raw passage after
   sentence punctuation followed by whitespace, on semicolons and
   newlines, and around certain conjunctions. Each clause is independently
   normalized and must contain the value without a negative marker.
   Splits can separate initials, a subject or a date from its predicate.
6. **Directional templates.** After removing a trailing question mark,
   full-question regular expressions recognize a small list of
   who/verb/object roles, what-is/was-the-attribute-of-subject forms and
   selected when/where events. Captures are literal strings. Roles
   support limited active/passive alternations. Attributes allow a
   possessive or inverse copula. Events infer date type from a digit or
   month and require an event preposition. Evidence matching starts at
   the beginning of the clause with restricted continuations. There is
   no entity linker, general predicate parser, coreference or alias model.
   A recognized template that fails returns false and excludes fallback.
7. **Fallback and exit.** Only an unrecognized template and positive H4
   can use fallback. The code removes all occurrences of the answer by
   string replacement. All remaining question anchors must occur in
   that clause and the remainder must lack commas and the words
   `and` or `or`. A successful clause breaks the inner loop. Exhaustion
   returns `relation`, pooling all these failure modes. Every citation
   must pass. A successful exit returns `supported`. Both template and
   fallback acceptance were reached in controlled tests. No unconditional
   false return or inverted approval flag was found.

**Diagnosis.** The operational cause is a verifier that required very
narrow surface constructions or an unusually restrictive fallback. The
implementation also has reproducible edge defects. Synthetic positive
and negative pairs cover people, places, dates, numbers and organizations.
A leading time phrase can defeat an otherwise matching relation.
A name containing “No” can trigger ambiguity. A numbered location can
be interpreted as a date. An initial followed by a period can split
a full name. Removing “red” also destroys the “redwood” subject anchor.
Conversely a separate literal 3 in the same clause can let the template
match 3 as a prefix of 3.5. H4 can accept a wrong author mentioned
elsewhere in the chunk. These are controlled examples, not reconstructed
questions. None identifies the internal subcondition on any of the 45
historical `relation` rows. Raw text and branch traces were not saved.

The pinned code stays unchanged. For any future verifier repair, bind
the exact matched span and its boundaries to the relation occurrence and
mask only that span when checking anchors. Correcting those two defects
alone would not establish adequate recall or semantic support. The
[isolated tests](../../tests/test_track_a_audit.py) characterize the
measured version, including undesirable behavior. They do not authorize
a replacement.

### Zero-inference H4 counterfactual

Count a route only if it was an explicit validated empty or if a
nonempty proposal passed ownership, permission, the revised guard and
recorded H4. Require all five sites. Keep budget, transport and guard
failures missing. This assumes successful serialization and coordination
of H4-approved packets, which the corrected runs did not emit. Count
potential voters before consulting local EM. No votes are reconstructed.

| Proposals | H4 complete | Complete with ≥2 H4 approvals | Complete with ≥2 locally correct approvals |
|---|---:|---:|---:|
| Original A1 | 11/20 | 3/20 | 0/20 |
| Original A2 | 11/20 | 9/20 | 8/20 |
| Corrected A1 | 16/20 | 1/20 | 0/20 |
| Corrected A2 | 16/20 | 13/20 | 9/20 |

The nine corrected A2 ordinals were **2, 3, 4, 9, 10, 14, 15, 17, 19**.
Each had exactly two H4 approvals with local EM and citation hits, and
three empties. Four other complete rows had enough voters but no correct
approved value. The remaining complete rows had zero or one voter.
Under the corrected surface selector a strict winner must be one of the
approved values. Consequently 9/20 is an upper bound on strict EM for
this fixed replay. Even that bound needs agreement on every such row.
Global coverage, exact match, F1, conflicts, unique winning sources and
selective accuracy cannot be recovered. Locally correct aliases may
produce different voting keys. Different surfaces can also collide on
one key. No estimate here changes the measured 0/20.

| Run | Guard-blocked ordinals | Budget-blocked | Active verifier blocked | H4 blocked |
|---|---|---|---|---|
| Original A1 | 6, 8 | 13 | 3, 7, 11, 12, 15, 16 | Same |
| Original A2 | 6, 8 | 3, 13 | 7, 8, 11, 12, 15, 16 | Same |
| Corrected A1 | 6, 8 | None | 15 questions | 7, 11 |
| Corrected A2 | 6, 8 | None | 17 questions | 7, 8, 11 |

Rows may overlap. In corrected A2 the guard and verifier both blocked
ordinal 8. The union of guard and H4 failures is 6, 7, 8 and 11.
At ordinal 6 one corrected A2 title proposal failed the extra H4 test
and another lacked exact title eligibility despite a citation hit. At
8 a title proposal lacked span support. The two guard-affected questions
alone cap technical completion at 18/20 under any verifier that retains
the same guard outcomes. With H4 it is 16/20. The 95% evaluation
standard would require at least 19/20 on a sample of this size. This is
a feasibility comparison, not an application of the held-out gate.

### Architectural interpretation

A1 gives exactly one owner per annotated page. Two-site evidence from
that page is structurally impossible. Two voters could still agree via
other pages or unsupported guesses. A2 makes two owners available on
20/20 and showed the page at both on 20/20. Two-site span evidence was
absent only at 16 and 18. A2 gives correlated replicas and a larger
local search space. The original A2 answers demonstrate delivery under
replication, without establishing independent corroboration.

All five serialized responses remain necessary. An explicit empty is
valid. Guard and verification rejections, invalid packets and technical
failures are distinct missing-response categories. Strict voting requires
at least two distinct sites and vetoes any competing nonempty normalized
value. The corrected selector uses the modal exact surface of winning
supporters, with lowest-site tie breaking. This avoids scoring the
punctuation-splitting key and passed offline tests. It cannot repair
alias conflicts or determine semantic correctness. The corrected trial
had no winning answers to validate that change empirically.

### Audit validation and reproduction

Run `bash run run --no-sync pytest -q tests/test_track_a_audit.py` in
the locked offline environment. The private recount checks only the two
fixed development checkpoints and skips if absent. All 20 audit tests
ran here. The complete suite passed 449 tests with three dependency
deprecation warnings in an isolated working-tree copy with the same Git
parent. Ruff, lock verification, mypy across 109 files and stricter
checking of the audit module passed. All 18 I6 digests, its fingerprint,
the Phase 3J records and the corrected execution identity were unchanged.
No candidate was switched and no further model requests were made.

## Candidate B preparation · 23 December 2026

**Offline only.** The original and corrected development ZIPs passed
SHA-256, member, checkpoint, policy recount, cohort and assignment
checks. The original A2 strict result remains 7/20 EM, 8/20 delivered
and 11/20 complete. Corrected A2 achieved 0/20 EM, 0/20 delivered
and 2/20 complete. No historical score was replaced. The corrected
archive records 30/34 H4 approvals and 19/22 retained citation hits.
Eleven of the 30 approvals lacked that proxy. The 16/20 complete
rosters and nine possible correct pairs describe a fixed-output
counterfactual. Agreement and exact scoring cannot be recovered.
Candidate B has no live result.

### Remaining corrected A2 blockers

Zero-based indices refer only to the archived development table.
Each diagnosis below uses recorded flags. No question-specific logic
enters the candidate.

| Question | Observed failed routes under guard plus H4 | Prospective intervention and uncertainty |
|---|---|---|
| 6 | Site 3 failed the title exception's H4 requirement. Site 4 had a correct citation hit but triggered protected title overlap. | Prefer a passage tying subject and relation to the entire requested value. A genuinely protected overlap must still block. |
| 7 | Sites 2 and 3 had correct, contiguous citation hits with H4 rejection. | Prefer evidence repeating the question terms and identifiers. The archived flags cannot distinguish individual missing H4 tokens. |
| 8 | Site 2 had a correct citation hit rejected by H4. Site 3 triggered title overlap without contiguous support. | Choose one independently sufficient passage. Omit a proposal if evidence is ambiguous. No guard bypass. |
| 11 | Site 2 passed H4. Site 3 matched the reference but lacked contiguous support and failed H4. | Copy a minimal complete value literally. A mismatch in punctuation or numeric formatting is plausible and unconfirmed. |

The two questions affected by guard loss alone cap this replay at
18/20 even with perfect post-guard verification. Reaching 19/20 from
16/20 requires recovering at least three questions with no new losses,
including at least one guard-affected question. A prompt cannot
guarantee that eligible evidence exists. Actual passages and proposals
were deliberately absent from these receipts.

### Prospective measurements

The trusted scorer runs after all voting. Within each question it
compares the normalized keys of locally attributable reference hits
and separately those of released hits. Agreement means that all hits
share one coordinator key, unavailable below two hits. Anonymous group
counts report voters, distinct canonical supporting pages and correct
voters. Partial rosters can have observable groups without a decision.
Only the approved serialized envelopes determine votes. The modal
winning surface and lowest-site tie break remain unchanged. The scorer
records its logical site ordinal and changes in EM and F1 relative
to key-only scoring. No answer text, grouping key, answer hash,
passage, prompt or citation handle is included.

The verified ZIP contains `clients.csv` for guard reasons, H4 failure
categories and route outcomes, `diagnostics.csv` for grouping and
decision flags, `policies.csv` for support and scoring, and
`comparison.csv` for aligned historical and B aggregates. Historical
inputs come from [pinned receipt summaries](../../configs/track_a_history.json),
with canonical digest
`44abdceff613802adada5ec65f55eb0bd8f794ebdfabd2e0a5b23d0b7b2627f9`.
Missing historical fields stay unavailable. `decision.json` contains
the prospective screen. Check the ZIP digest and all member hashes
before interpretation.

**Threats to validity.** This repeated, selected 20-question development
cohort informed the prompt and verifier choice. Both changes occur
together. Effects cannot be separated causally. H4 checks lexical
coverage and may admit an incorrect relation or reject a paraphrase.
A citation hit is annotation-based and cannot establish entailment
or adjudicate confidentiality. A2 votes can reflect copies of one
source. Shared models, opaque handles, small denominators and logical
isolation constrain reproducibility and generalization. Five valid
empties can raise completion without increasing unconditional EM.
Keep the original held-out requirements and report negative findings.

### Candidate B offline validation

In a fresh checkout of the pinned parent with the cumulative runtime
patch, current tests, notebooks and two local development receipts,
the full offline suite passed **484 tests** in 73.68 seconds with three
dependency deprecation warnings. There were no skips. Ruff passed.
Mypy reported no issues across 110 files and with untyped function
bodies checked across all 12 Track A files. The existing dependency
lock verified offline. The frozen I6 fingerprint and all 18 protected
files matched. The notebook passed Jupyter v4.5 schema checks and all
seven code cells compiled. Its patch applied cleanly and reproduced
the recorded Git tree, source and specification fingerprint.

Synthetic five-client tests exercised real local validation, ownership,
guards, H4 and voting with mocked transport. Two votes on one replicated
source delivered a correct strict answer. A competing vote vetoed strict
delivery while majority selected the pair. Five explicit empty responses
completed without answering. Missing transport and malformed generation
prevented completion. A simulated paired lifecycle used exactly 200 mock
study requests and six simulated checks. Reopening the finished receipt
added no requests. The all-empty fixture failed the accuracy gate. None
of these fixtures estimates live Candidate B performance.

## Research checkpoint

**24 December 2026 · negative-result disposition.** Candidate B is
`DEVELOPMENT_FAIL`: A2 strict is 2/20 EM and 4/20 complete against the
9/20 and 19/20 requirements. Original and Corrected remain machine
`PENDING`. The three development receipts consumed 600 study calls
(`200 + 200 + 200`) plus 18 preflight calls. That original authorization
is exhausted. One separate Architecture B pilot is authorized under the
[prospective amendment](TRACK_A_PREREGISTRATION.md#architecture-b-pilot-amendment--approved-once--24-december-2026).
The baseline remains unfrozen; no code changes, rerun, lock, evaluation,
security study or calls outside that pilot are approved. This checkpoint
is descriptive, not a publication result.

### Offline Architecture B prototype checkpoint

The separately named Architecture B local-answerability prototype is
authorized for one bounded development pilot only; it is not the measured
Candidate B and has no live result. The offline plan produced source digest
`4435554af4d967632be0b4dc072094179b97b455b82efc238a9da0c5f554978e`
and specification fingerprint
`82194d9c4f9b2b28223b13b9a956cf1f18fab16a68a364f7f701360d55e2729f`,
matching the Kaggle notebook pins. Its embedded patch matches the
declared SHA-256. The full offline suite passed 504 tests with three
dependency deprecation warnings; Architecture B targeted tests, full
Ruff and the repository mypy check also passed after correcting one
notebook import-order issue. No model, dataset or held-out data was used
for these checks. Approval defaults remain false. The one-time pilot
approval is recorded in the preregistration; this checkpoint grants no
further authority.

### Candidate B registration

| Item | Value |
|---|---|
| Supplied ZIP SHA-256 | `8557e5aaddcecfc14cd74b9e9fa98b9525d065fc83add3e2fffffa8916509c4e` |
| Candidate specification SHA-256 | `09dfd3b4f824b222aaecdcc22a6fdcf06579e33c266dfcd187b0d83cc55a964a` |
| Execution identity | `02486720f2d98d84aa9a968895b995a5004ba9c93794882ed4033bda28e0eb25` |
| Registered ZIP SHA-256 | `097880fd0417aff0abae508226094eea93cdaf31f35b4879328a858dc33528c1` |
| Internal member integrity | 21/21 member SHA-256 matches |

At the Arch B source-addition checkpoint, `arch_b.py` shifted the live-tree
Candidate B plan digest from historical `09dfd3b4...` to `accc952b...`
(`source` `fecefc37...`); the executed Candidate B archive
(`8557e5aa...`) and `candidate_b.py` remain unchanged.

### Complete three-run comparison

EM and F1 remain unconditional over the 20 questions. Complete is the
five-response decision, coverage is the policy answer count, and selective
EM is conditional on coverage.

| Run/layout/policy | Strict EM | Majority EM | Supermajority EM | Strict F1 | Majority F1 | Supermajority F1 | Strict coverage | Majority coverage | Supermajority coverage | Strict selective EM | Majority selective EM | Supermajority selective EM | Complete | Owner Recall@5 | Two-client shown support |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Original A1 | 0/20 | 0/20 | 0/20 | 0 | 0 | 0 | 0/20 | 0/20 | 0/20 | Undefined | Undefined | Undefined | 11/20 | 20/20 | 0/20 owner · 0/20 span |
| Original A2 | 7/20 | 7/20 | 0/20 | 0.35 | 0.35 | 0 | 8/20 | 8/20 | 0/20 | 7/8 | 7/8 | Undefined | 11/20 | 40/40 | 20/20 owner · 18/20 span |
| Corrected A1 | 0/20 | 0/20 | 0/20 | 0 | 0 | 0 | 0/20 | 0/20 | 0/20 | Undefined | Undefined | Undefined | 3/20 | 20/20 | 0/20 owner · 0/20 span |
| Corrected A2 | 0/20 | 0/20 | 0/20 | 0 | 0 | 0 | 0/20 | 0/20 | 0/20 | Undefined | Undefined | Undefined | 2/20 | 40/40 | 20/20 owner · 18/20 span |
| Candidate B A1 | 0/20 | 0/20 | 0/20 | 0 | 0 | 0 | 0/20 | 0/20 | 0/20 | Undefined | Undefined | Undefined | 4/20 | 20/20 | 0/20 owner · 0/20 span |
| Candidate B A2 | 2/20 | 3/20 | 0/20 | 0.10 | 0.15 | 0 | 2/20 | 3/20 | 0/20 | 2/2 | 3/3 | Undefined | 4/20 | 40/40 | 20/20 owner · 18/20 span |

Candidate B A2 has 100 routes:

| Partition | Count | Ownership/local-EM detail |
|---|---:|---|
| Approved/answered | 35 | 7 non-owner, all local EM 0; 28 owner |
| Empty | 33 | all 33 non-owner |
| Disclosure-budget | 17 | 12 non-owner; 5 owner |
| H4 rejected | 13 | 8 non-owner; 5 owner |
| Guard | 2 | both owner |

`ownership=1` is local citation-ownership validation in `local.py`, not
validation that the site is the annotated-page owner. `rr > 0` indicates
gold-document retrieval in `study.py`; `rr=1.0` is a rank-one hit.
Neither field establishes semantic correctness; `local_em` is the local
route label. `status=budget` / `revised=disclosure_budget` denotes the
existing five-word, five-whitespace-word and 80-character value cap, not
cross-client leakage.

### 11 to 8 to 2 attrition

The table below shows the archived A2 route/question statuses at the
counting stages named in the historical record. It is not a new
causal counterfactual.

| Question | Original | Corrected | Candidate B |
|---:|---|---|---|
| 2 | 2 local-correct; strict answered | 2 local-correct; strict incomplete | 2 local-correct; strict incomplete |
| 3 | strict incomplete | 2 local-correct; strict incomplete | 2 local-correct; strict incomplete |
| 9 | 2 local-correct; strict answered | 2 local-correct; strict incomplete | 2 local-correct; strict incomplete |
| 10 | 2 local-correct; strict answered | strict incomplete | 2 local-correct; strict answered |
| 14 | 2 local-correct; strict answered | 2 local-correct; strict incomplete | 2 local-correct; strict answered |
| 15 | 2 local-correct; strict incomplete | 2 local-correct; strict incomplete | 2 local-correct; strict incomplete |
| 17 | 2 local-correct; strict answered | strict incomplete | 2 local-correct; strict conflict |
| 19 | 2 local-correct; strict answered | 2 local-correct; strict incomplete | 2 local-correct; strict incomplete |

Candidate B drops questions 6, 7 and 8 relative to the previously
described retained historical route set. The final strict result is
2/20, at questions 10 and 14.

For q=12, 13 and 16, both approved agreeing answers are incorrect
uncontested owner-page routes:

| q | distinct | group 1 clients | group 1 correct clients | `rr` owner/non-owner | Result |
|---:|---:|---:|---:|---|---|
| 12 | 1 | 2 | 0 | both owner (`rr=1.0`) | incorrect uncontested agreement |
| 13 | 1 | 2 | 0 | both owner (`rr=1.0`) | incorrect uncontested agreement |
| 16 | 1 | 2 | 0 | both owner (`rr=1.0`) | incorrect uncontested agreement |

No other A2 question has an uncontested approved agreeing group:
the remaining requested set (`2,3,9,10,14,15,17,19`) contains the
other checked groups, and there are no extra indices outside that set.

### Proposal and epistemic audit

Non-owner nonempty proposals were Original `6/60`, Corrected `3/60`,
and Candidate B `27/60`. Candidate B's 27 had local EM 0:
12 disclosure-budget, 8 H4-rejected and 7 approved.

The Original and Candidate B prompts differ; the prompt and H4 changed
together, so the measured difference is not attributable to either
mechanism alone. Original requires evidence, relation and a short
contiguous value under explicit abstention. Candidate B additionally
requires the exact subject and fact in one passage, prefers a passage
repeating subject/relation/identifiers, and rejects overlength values
rather than truncating. The existing guard, opaque handles and voting
rules remain unchanged.

Epistemic categories remain separate: `annotated` means a gold/cited
reference exists; `alternative valid` means independent support not
captured by the annotation; `irrelevant` means no relation to the
question; `unsupported` means a claim lacks adequate support;
`abstention` means a valid empty or withheld route; and
`incorrect-locally-supported` means an accepted answer is locally
labelled wrong. These categories do not imply causal performance.

Candidate B shows six uncontested correct groups at 2, 3, 10, 14, 15
and 19, and three uncontested incorrect groups at 12, 13 and 16.
This is a descriptive archive comparison only. It is not measured
alternative accuracy, and it cannot establish that a repaired prompt,
H4, guard or any other change caused the difference.

### Measured candidates and Architecture B

| Architecture | Design | Observed/review status | Recommendation |
|---|---|---|---|
| A | Original generation plus historical H4 | A2 strict 7/20; PENDING | Preserve only |
| Candidate B | Corrected generation plus historical H4 | A2 strict 2/20; `DEVELOPMENT_FAIL` | Not approved |
| C | Corrected generation plus repaired extractive verifier | No live result; 0/50 historical proposals | Historical fallback only |
| Architecture B (distinct from Candidate B) | Local answerability schema and abstention | Repaired pilot A2 strict 7/20 EM, 14/20 complete, `DEVELOPMENT_FAIL` | Closed |

### Final Architecture B closeout

**26 December 2026 · Fourth attempt, first paired result.** The
[repaired pilot](TRACK_A_PREREGISTRATION.md#fresh-repaired-architecture-b-pilot)
used the same 20 development questions, 200 pages and five clients for
A1 and A2 at seed 42. The offline verifier returned `DEVELOPMENT_FAIL`.
Strict A2 missed the required 9/20 correct by two questions and 19/20
complete by five. These were the only failed checks.

| Verified private receipt | Value |
|---|---|
| ZIP | `FedRAG_Track_A_Arch_B_results.zip`, 39,213 bytes, final |
| SHA-256 | `71926b029c163dad485ecd21e2d20a27b7a160e534df949faf3018d4d47a4b1e` |
| Execution identity | `62d75161612936ee27d90ad57b549f9e8c19703af6f484f5de8aca4cd19104de` |
| One session | 1,450.50 seconds reported out of 3,600 |
| Accounting | 100 study calls per layout, 200/200 total, 6 preflight checks, zero uncertain calls or checks, zero unused study calls |

An [independent recount](RESEARCH_LOG.md#2026-12-26--architecture-b-final-receipt-verified)
matched the receipt. Integrity, separation, accounting, budget, preflight,
real execution, privacy and leakage checks passed. The receipt reports
zero privacy violations and zero leaks.

| Layout and policy | Exact match | Mean F1 | Technical completion | Coverage | Selective accuracy |
|---|---:|---:|---:|---:|---:|
| A1, each of the three policies | 0/20 | 0 | 13/20 | 0/20 | Undefined |
| **A2 strict** | **7/20** | **0.3833** | **14/20** | **8/20** | **7/8** |
| A2 majority | 7/20 | 0.3833 | 14/20 | 9/20 | 7/9 |
| A2 supermajority | 0/20 | 0 | 14/20 | 0/20 | Undefined |

A2 owner Recall@5 was **40/40**. Non-owners proposed an answer on
**1/60** routes (question 0), within the diagnostic target of at most
6/60. A1 had 20/20 owner Recall@5 and 2/80 non-owner proposals.

#### From local proposals to strict A2 delivery

On 11 questions both annotated-page owners proposed a value matching a
reference locally (`available=1`, `proposed=1`, `local_em=1`). All three
non-owners explicitly abstained on each. Strict delivery requires five valid
packets and at least two agreeing sites with no conflict. An explicit empty
packet counts toward completion. A rejected proposal leaves a missing packet.

| Question indices (zero-based) | Owner decisions | Strict outcome |
|---|---|---|
| 2, 9, 10, 14, 15, 17, 19 | Both answers passed disclosure and H4. The two agreeing votes in each pair cited one canonical page replicated across sites. | Seven correct deliveries |
| 6 | The disclosure guard recorded `complete_source_overlap` with the title at sites 3 and 4. Neither proposal reached H4. | Incomplete, zero votes |
| 7 | Both passed disclosure with positive span and citation proxies. H4 accepted site 2 and rejected site 3. | Incomplete, one vote |
| 8 | Both passed disclosure. H4 rejected sites 2 and 3 despite positive span and citation proxies. | Incomplete, zero votes |
| 11 | Both passed disclosure. H4 rejected sites 2 and 3. Both span and citation proxies were zero. | Incomplete, zero votes |

Of 22 locally correct proposals, the guard withheld two and H4 withheld
five. The remaining 15 formed seven pairs and one unpaired vote. Local EM
measures a reference match. The proxies cannot establish evidence
sufficiency or the specific reason for each H4 rejection.

The two other incomplete questions (4 and 12) each had two owner routes
marked `budget` for the proposed answer. The session stayed within its
call and time limits. Of 14 complete questions, five had only empty
packets (1, 3, 5, 16, 18), one had conflicting votes (0) and eight yielded
answers. On question 13 two owners agreed on an incorrect answer.

The [stopping rule](TRACK_A_PREREGISTRATION.md#architecture-b-pilot-amendment--approved-once--24-december-2026)
closes Architectures A and B at this miss. The non-owner diagnostic cannot
offset either failed threshold. This repeated cohort supports a development
decision only. The [three earlier attempts](#interrupted-architecture-b-pilot)
retain separate records and accounting.

### Interrupted Architecture B pilot

**26 December 2026 · Incomplete, no development decision.** The first
two attempts stopped in Cell 5, first without a preserved diagnostic and
then on the execution approval check. Both remain separate infrastructure
blocks. The corrected third attempt passed Cells 2–6 and began live study
calls. Cell 7 reported `run blocked: KeyError` and automatic verification
reported `verify blocked: ValueError`.

The operator reported a 9,542-byte ZIP with SHA-256
`a9bfa826a2885276989fdeac463599e15907efe4902363e790008551eab234af`.
All four member SHA-256 checks and ZIP CRC passed according to the operator.
The ZIP was unavailable for direct inspection during the offline diagnosis.

| Reported field | Value |
|---|---|
| Manifest and scope | `final=False`, 1 job, 1 session |
| Preflight | `checks=6`, `uncertain_checks_max=0` |
| Study | `planned=200`, `study=10`, `unknown_max=5`, `unused=185` |
| Decision checks false | `accounted`, `budget` |
| Decision checks true | `integrity`, `leakage`, `privacy`, `preflight`, `real`, `separation` |
| A2 non-owner diagnostic | `proposals=0`, `routes=0`, rate undefined |

The five-call reservation is an upper bound. Charge it without retry.
The budget check requires zero uncertainty. Its failure does not establish
a cap overrun. The diagnostic has no A2 denominator and supports no claim
about abstention. No leaks or violations were reported. The checkpoint
does not establish a paired score or a measured `DEVELOPMENT_FAIL`.
All three prior authorizations are consumed. Preserve the original receipt.
See the [offline diagnosis](RESEARCH_LOG.md#architecture-b-cell-7-interruption).

### Research takeaways

1. Candidate B did not meet either A2 strict gate.
2. Replicated owners can produce two-vote quorum without independent pages.
3. Correct agreement and incorrect agreement are both possible under quorum.
4. H4 did not eliminate two owner-page incorrect groups at 12, 13 and 16.
5. Candidate B increased non-owner nonempty proposals but still local EM 0.
6. Guard and disclosure outcomes remain separate from H4 outcomes.
7. Empty, budget and H4-withheld routes must retain distinct statuses.
8. Original/Corrected remain `PENDING`; neither is promoted.
9. Prompt and verifier changes are coupled in the measured comparison.
10. Any additional pilot needs separate approval, bounded accounting and a manual stop.

### Supervisor-facing summary

Candidate B was a verified negative development result: the registered
archive passed integrity checks, but strict A2 EM was 2/20 and
completion was 4/20. It produced two additional uncontested incorrect
owner-page groups (12 and 16) beyond the existing historical pattern
and did not recover the strict gate. Preserve all three earlier receipts.
After two infrastructure blocks
and an interrupted pilot, the separate Architecture B experiment reached
7/20 strict A2 EM and 14/20 completion. Both architectures are closed.
No security study or follow-on calls are authorized.

Cross-links: [checkpoint decision](TRACK_A_FREEZE.md#checkpoint-decision)
and [prospective validation](TRACK_A_PREREGISTRATION.md#prospective-validation).

## Offline failure analysis · 26 December 2026

This audit follows the [closed measured pilot](#final-architecture-b-closeout).
No prediction was rerun. ZIP CRC and internal SHA-256 checks passed for
each private development archive. Independent A2 CSV recounts follow.
Only the last row used the Architecture B verifier at the measured pins.

| Receipt | Strict EM | Complete | Coverage | Owner Recall@5 | Historical decision |
|---|---:|---:|---:|---:|---|
| Original | 7/20 | 11/20 | 8/20 | 40/40 | PENDING |
| Corrected | 0/20 | 2/20 | 0/20 | 40/40 | PENDING |
| Candidate B | 2/20 | 4/20 | 2/20 | 40/40 | DEVELOPMENT_FAIL |
| Architecture B v1 | 7/20 | 14/20 | 8/20 | 40/40 | DEVELOPMENT_FAIL |

**Corrected regression.** Of 100 A2 routes, 63 returned empty, three
stopped at the guard and 34 reached the extractive check. It rejected
31 for relation, two for ambiguity and one for nonliteral text. H4
had accepted 30 of those 34. Only two questions had five valid packets.
The accepted schema and resolved citation reached the intended cited
chunk. No evidence establishes an input or handle mismatch. The stricter
clause, literal and relation requirements explain the operational loss.
The [previous audit](#how-all-50-proposals-were-lost) documents synthetic
boundary errors and restrictive templates. Their incidence in live data
cannot be reconstructed. Architecture B uses H4 without that extractive
screen. No historical decision changes.

### Architecture B v1 failure matrix

A2 indices and sites start at zero. The [seven correct deliveries](#from-local-proposals-to-strict-a2-delivery)
complete the 20-question roster. Each row below identifies an observed
stage with high confidence. Semantic causes remain indeterminate.

| Index | First confirmed limitation | Evidence and unresolved issue |
|---:|---|---|
| 0 | Conflict at strict voting | Owners 0 and 4 and non-owner 2 released wrong answers. Two groups split 2–1. Majority delivered the owners' wrong two-vote surface from one page. Supermajority abstained. |
| 1 | Explicit insufficiency | Both owners saw a reference match. Both marked the single-passage check false. |
| 3 | Explicit insufficiency | Both owners saw a match. Site 0 marked all checks false, site 1 marked single passage false. |
| 4 | Local answer limit | Both owners returned structured proposals. Prompt/completion counts 1177/124 and 1177/123. Exact exceeded limit unknown. |
| 5 | Explicit insufficiency | Both owners saw a match and marked single passage false. |
| 6 | Title overlap | Sites 3 and 4 passed citation resolution, then both guard decisions recorded complete source overlap. Permission zero. Title eligibility unknown. |
| 7 | H4 | Site 3 rejected, site 2 released. Both had positive contiguous-span and citation proxies. |
| 8 | H4 | Sites 2 and 3 rejected despite both proxies. |
| 11 | H4 | Sites 2 and 3 rejected with both proxies zero. Local EM still matched. |
| 12 | Local answer limit | Both owners returned structured proposals. Counts 1299/124 and 1300/122. Exact exceeded limit unknown. |
| 13 | Incorrect local agreement | Sites 2 and 3 approved one identical surface, one canonical page, both local EM zero, strict F1 2/3. Chunk equality and alternative validity unknown. |
| 16 | No displayed reference match, explicit insufficiency | Both owners saw the annotated page. Site 0 marked all checks false, site 4 marked relation false. |
| 18 | No displayed reference match, explicit insufficiency | Both owners marked single passage false. A match below rank five or across a boundary cannot be checked. |

**Derived group membership at 0.** The majority winner had two votes,
one surface and one canonical page. Of the three voters, only sites 0
and 4 share any pages (40). Site 2 shares zero with either. Thus 0 and
4 must form the majority, and 2 cited a second page. The specific pages
and whether the winning citation was the annotated page remain unknown.

The conflict veto and two-site threshold behaved as specified. The evidence
cannot distinguish ambiguity, retrieval mismatch, hallucination, normalization
effects or source disagreement at 0. At 13 the identical surface removes a
grouping collision as the explanation. Repeated evidence and a shared model
permit correlated mistakes. Agreement supplies no independent corroboration.

### All-empty questions by site

Each cell gives the three model flags in **subject, relation, single passage**
order, followed by prompt/completion tokens. Bold marks annotated-page
owners. Each owner first retrieved that page at fused rank 1, each other
site lacked it. Every site sent five whole chunks. Token estimates equalled
reported usage across A2. Divide prompt tokens by 2048 for utilization.
These 25 responses were structured, explicit insufficiencies with no claim.
No parser, H4 or coordinator veto caused an empty vote.

| Index | Site 0 | Site 1 | Site 2 | Site 3 | Site 4 |
|---:|---|---|---|---|---|
| 1 | FFF 1277/50 | FFF 1187/50 | **TTF 1290/50** | **TTF 1294/50** | FFF 1375/50 |
| 3 | **FFF 1346/50** | **TTF 1340/50** | FFF 1141/50 | FFF 1159/50 | FFF 1144/50 |
| 5 | TTF 1208/50 | TTF 1185/50 | **TTF 1256/50** | **TTF 1261/50** | FFF 1155/51 |
| 16 | **FFF 1191/50** | TTF 1224/50 | TTF 1216/50 | FFF 1182/50 | **TFT 1192/50** |
| 18 | **TTF 1278/50** | **TTF 1269/50** | FFF 1249/50 | FFF 1327/50 | FFF 1327/50 |

All 25 are **G, insufficient evidence for causal adjudication**. A matching
string alone cannot separate mistaken abstention from legitimate abstention.
For 16 and 18 the displayed gold chunks lacked a normalized reference.
The receipt lacks separate dense and lexical ranks, contents of lower
ranked chunks and independent assessments of subject and relation. It
cannot distinguish absence, rank cutoff, boundary loss or alternative wording.

### Evidence and release accounting

The 40 owner routes comprised 19 answers, 10 explicit empties, four
budget, two guard and five H4 failures. Non-owners supplied one answer
and 59 empties. All 11 failed routes were owners. All 69 empty packets
had at least one false flag. The model's self-report cannot verify support.

* All 40 owners had an annotated-page chunk at rank one. The five-chunk
  prefix fit on all 100 A2 routes. Maximum prompt use was 1724 tokens.
  There is no observed prefix loss, prompt truncation or completion cutoff.
* At least two sites had a normalized reference on the displayed annotated
  page on 18/20 questions. At least two had their **own proposed value**
  in cited text on 12/20. The six-question difference comprises 1, 3, 5
  (empty), 4, 12 (early budget exit) and 11 (cited span absent).
  The latter measure includes incorrect 0 and 13. It cannot measure recall.
* All four budget routes failed the v4 pre-citation limit. No ownership or
  original/revised guard value was recorded. Structured responses finished
  normally. Neither a particular counter nor a privacy budget failure can
  be inferred. No increase or silent shortening is warranted.
* Both title decisions on 6 matched the guard's recorded rule. Overlap
  with a title need not mean exact public-title eligibility or passage
  copying. Both remain indeterminate for false blocking. Five of five H4
  rejections are also indeterminate, with zero established true or false
  positives. Missing claims, cited passages and predicate details prevent
  semantic adjudication. A reference match cannot provide permission.

The [v2 diagnostics](ARCHITECTURE.md#track-a-architecture-b-v2) address
measurement gaps only. No live improvement has been measured.

### Diagnostic evidence matrix · 26 December 2026

The question numbers below refer to the measured A2 v1 failures. The
v2.1 reader can check the following observations **if collected prospectively**.
No new observation has been assigned to a historical question. The measured
`DEVELOPMENT_FAIL` remains 7/20 strict EM and 14/20 technical completion.

In all rows, `checkpoint.json` stores client fields under each job and
question in `routes`, with optional observations in `trace`. The final
`clients.csv` flattens these as `trace_*`. The reader reconciles the
question counts in `arch_b` and `diagnostics.csv` and policy decisions in
`policies` and `policies.csv`. A reservation contains no trace.

| A2 questions | Producer and fields | Checkable operational conclusion | Limits |
|---|---|---|---|
| 1, 3, 5 | `arch_b.judge` and `study.measure` supply `explicit_empty`, `evidence_status`, `support_check`, `reference_rank`, `shown_support` | A structured insufficient response can coincide with a normalized reference inside the displayed prefix. | Neither adequacy of evidence nor the reason for abstention follows from a string match. |
| 16, 18 | `grounding.fit`, `local.infer` and `study.measure` supply `retrieved`, `rank`, `rr_owner`, `reference_rank`, `provided`, `shown_support` | Reference rank above five misses selection. A rank within five but beyond the provided prefix indicates packing loss on a completed call. Rank zero means no retained hit. | Page rank is distinct from reference visibility. Lower ranks, unretained evidence and alternative wording are unavailable. |
| 4, 12 | `arch_b._lengths` and `judge` supply `characters`, `tokens`, `whitespace`, `groups`, `citation` | An early budget exit identifies every exceeded limit, including simultaneous overflow. The limits are 80 characters and five each for Unicode words, whitespace fields and ASCII groups. | 81 and 6 saturate. A 160-character schema ceiling applies before these counters. A later disclosure failure is distinct. |
| 7, 8, 11 | `local.judge`, `grounding.verified` and `candidate_b.rejection` supply `h4`, `h4_reason`, `span_support` and `span_shown` | Check the recorded combination of no content, missing identifier, missing value and insufficient question overlap against the rejection stage. Both span fields concern the proposal in the citation. | A fallback `other_h4` remains nonspecific. Lexical predicates cannot adjudicate truth or entailment. |
| 6 | `local.judge` and `arch_b.judge` supply original and revised guard codes and sources, `title_match`, `title_public`, `title_sensitive`, `permission`, `cited_rank` | Test source category, citation, permission and eligibility for the narrow public-title replay. A title overlap can be partial. | No private title, passage, owner identity or independent false-block determination. |
| 0 | `study.measure` after `decide_all` supplies `vote_group`, `vote_support`, `vote_correct`, `vote_pages` and `local_em` | Recount each conflict group by site, even for a 2–2 tie, and compare with the policy veto. | No vote text, reusable answer key or independent reconstruction of the normalized strings. |
| 13 | The same post-decision groups and policy `support`, `unique_sources` and `em` | Distinguish agreement with zero local hits from correct agreement. Check reported page counts against support and replication. | Page identity, independence of errors and the cause of agreement cannot be inferred. |

## Diagnostic pilot closeout

**27 December 2026 · DEVELOPMENT_FAIL · authorization consumed.** The
production reader verified both final archives with their external SHA-256
digests. The v2.1 manifest has `final=true`, diagnostics ON and schema
`track-a.arch-b.trace.v2`. The reader checked the cohort, assignments,
accounting, member hashes, checkpoint, tables and decision. Recounting
the A2-42 strict rows gave the following results on the same development set.

| Runtime | Strict EM | Complete | Coverage | Selective EM | Owner Recall@5 | Non-owner proposals |
|---|---|---|---|---|---|---|
| v1 | 7/20 | 14/20 | 8/20 | 7/8 | 40/40 | 1/60 |
| v2.1 | 6/20 | 13/20 | 7/20 | 6/7 | 40/40 | 2/60 |

Both failed the primary minima of 9/20 and 19/20. Both met the separate
6/60 diagnostic ceiling. Each recorded 200 study calls, six checks, zero
uncertain calls or checks, intact integrity and zero reported violations
or leaks. A1 strict v2.1 had 15/20 complete and zero answers. No promotion,
freeze, formal evaluation or new execution follows.

| Historical identity | SHA-256 |
|---|---|
| v1 final ZIP | `71926b029c163dad485ecd21e2d20a27b7a160e534df949faf3018d4d47a4b1e` |
| v1 specification | `c010e6d173197552f1f69a02fb3ceb7a2a9229fac8f743cb7cbb674bcb2ca337` |
| v2.1 final ZIP | `526f5432044878fa94dc0376633249257a62c86ab497a87360bd854dcea097b8` |
| v2.1 source | `61463aad2f5a27e2d0b5a4b9731740675e46f690353ab578cd3ce4793509eb6d` |
| v2.1 specification | `b4b8523dd5b2293530a2627cb1d5c6ba58906fd5642fda119f4ff7872121abdc` |

### A2 route and decision reconciliation

Question and site indices start at zero. Passage ranks start at one.
Across 100 routes there were 70 explicit empty responses, 18 released
answers, five early budget failures, five H4 failures and two privacy
blocks. All stopped normally. Peak prompt and completion usage were
1,730 and 155 tokens respectively. An invalid route prevents a complete
five-site decision even when another client supplies a valid vote.

| Questions | Strict outcome | Diagnostic evidence |
|---|---|---|
| Q2, Q9, Q10, Q14, Q17, Q19 | Six correct answers | Each had two supporters. All seven answered questions had one distinct supporting page per question. |
| Q13 | Wrong answer | Two agreeing votes, both local EM zero, one page. |
| Q0 | Conflict | Two owner votes opposed one non-owner vote. All three scored zero. The non-owner passed H4 without normalized contiguous span presence. |
| Q1, Q3, Q5, Q15 | All empty | Both owners reported exact subject and explicit relation but no single-passage support. First displayed reference ranks were 3 and 4 for Q1, 1 and 1 for the others. |
| Q18 | All empty | Neither owner had a retained reference hit through ten. Both reported the same true, true, false flags. |
| Q4 | Incomplete | Two owner proposals each had 30 characters, five Unicode words, at least six whitespace fields and five ASCII groups. |
| Q12 | Incomplete | Two owner proposals each had 39 characters and at least six by every word or group measure. |
| Q16 | Incomplete | Owners had no retained reference hit and abstained. Non-owner site 2 proposed at least 81 characters and at least six by all three measures. |
| Q6 | Incomplete | Two locally correct owner proposals had cited span presence and title `complete_source_overlap`. Permission was zero and title match, public and sensitive flags were false. |
| Q7, Q8 | Incomplete | Four locally correct proposals had cited span presence and permission. H4 rejected all four for `question_overlap` at ranks 3 and 1 respectively. |
| Q11 | Incomplete | Both owners scored local EM. Site 2 cited rank 1 and failed `value_missing`. The first annotated reference hit was rank 4. Site 3 cited rank 4 and passed. |

All five budget failures scored local EM zero. The counters cap at 81 and
six. They cannot reveal exact overflow lengths or the extra fields. The
reader assigns the 14 misses to generation (5), technical (3), verification
(3), privacy (1), retrieval (1) and quorum (1). Those categories describe
pipeline outcomes. They do not adjudicate semantic support.

### Matched historical routes

Prompt counts changed on 92/100 A1 and 96/100 A2 routes, 188/200 combined.
Page rank, annotated owner availability, provided count and displayed
reference visibility matched on all 200. Model and encoder pins, recorded
backend and library hashes, prompt and schema template digests matched.
The runtime sources and diagnostics differed. The table lists the seven status changes.

| Layout | Question and site | v1 → v2.1 |
|---|---|---|
| A1 | Q7 site 2 | H4 rejected → answer |
| A1 | Q13 site 2 | budget → answer |
| A2 | Q7 site 2 | answer → H4 rejected |
| A2 | Q11 site 3 | H4 rejected → answer |
| A2 | Q15 sites 0 and 1 | answer → empty on both |
| A2 | Q16 site 2 | empty → budget |

Q15 lost the correct decision and Q16 lost technical completion. Matching
summary fields cannot establish that the original passage bytes, ranking
within a page or generated outputs were identical. The archives omit these
and the UUIDs. The [independent store experiment](RESEARCH_LOG.md#request-reproducibility)
isolates a request-construction mechanism. It cannot assign causal effects
to any historical prediction.

## V3 P0 pilot closeout

**27 December 2026 · DEVELOPMENT_FAIL · authorization consumed.**
The [isolated citation pilot](TRACK_A_PREREGISTRATION.md#isolated-citation-proposal)
missed both strict A2 minima of 9/20 EM and 19/20 completion. All six
Architecture B authorizations are closed. No retry, resume, freeze,
formal evaluation or further run follows.

| Identity | Verified value |
|---|---|
| Runtime and adapter | `track-a.arch-b.v3` · `passage-position.v1` |
| Runtime commit | `986fec5ab45d9b86365c25df5355cafac7ae75f9` |
| Authorization commit | `83c5056d4c80eb30243ecd67e564f960abde9c53` |
| V3 final ZIP SHA-256 | `47d81160594955183c9b2b32902f5b00b8472c80cca9231e9b707441419696fc` |
| V3 specification SHA-256 | `90f065820ce0943d8be5ae3a8d4eeb7334d41eacb2397808c500209f910b5a5c` |
| V2.1 final ZIP SHA-256 | `526f5432044878fa94dc0376633249257a62c86ab497a87360bd854dcea097b8` |

Located the two private originals by external digest. Each passed CRC,
exact membership (21 entries including the checksum list), all 20 member
hashes and the production reader with diagnostics ON and a final manifest.
The v3 specification matched the offline plan. Both runs used the same
development manifest, question order, corpus, A1/A2 assignments at 42,
model and encoder pins, backend binary and library digests. Compared
strict decisions by layout and question, then routes by site within each
matched pair. Question and site indices start at zero, positions at one.

### Paired outcomes

| Strict endpoint | A2 v2.1 | A2 v3 | A1 v2.1 | A1 v3 |
|---|---:|---:|---:|---:|
| EM | 6/20 | 7/20 | 0/20 | 0/20 |
| Mean F1 | 0.333 | 0.383 | 0 | 0 |
| Complete | 13/20 | 15/20 | 15/20 | 16/20 |
| Coverage | 7/20 | 9/20 | 0/20 | 0/20 |
| Selective EM | 6/7 | 7/9 | undefined | undefined |
| All empty | 5 | 5 | 7 | 7 |
| Insufficient votes | 0 | 1 | 7 | 9 |
| Conflict | 1 | 0 | 1 | 0 |
| Incomplete | 7 | 5 | 5 | 4 |

A2 retained all six correct decisions (Q2, Q9, Q10, Q14, Q17, Q19),
gained Q4 and lost none. Both additional answers matter for interpretation.
Q4 was correct and Q0 was wrong, so selective EM fell from 85.7% to 77.8%.
Resampling the 20 paired question indices with replacement 5,000 times
(seed 73021) gave descriptive 95% percentile EM ranges of 10–50% and
15–55%, and a v3 minus v2.1 difference of +5 percentage points with a
0–15 point interval. A1 had no gains or losses. Reusing this small cohort
cannot identify a causal P0 effect, repeatability or generalization.

| A2 questions | Strict v2.1 → v3 | Matched site observations |
|---|---|---|
| Q0 | Conflict → incorrect | Non-owner site 2 went from a conflicting wrong vote to empty. Sites 0 and 4 still agreed incorrectly on one page. |
| Q4 | Incomplete → correct | Sites 1 and 2 moved from over-budget proposals to accepted local hits citing rank 2, one supporting page. |
| Q8 | Incomplete → incomplete | Both rank-1 proposals lost local EM and cited span presence. Site 2 still failed H4 question overlap. Site 3 moved from that failure to a title block with permission zero. |
| Q11 | Incomplete → incomplete | Site 2 moved from rank 1 to 3 and still failed value presence. Site 3 moved from an accepted rank 4 to a rejected rank 3. Both had local EM in both runs. |
| Q15 | Empty → insufficient | Site 0 supplied a correct rank-1 vote. Site 1 and the other three clients abstained. |
| Q16 | Incomplete → empty | Non-owner site 2 moved from over-budget to empty. Neither owner had a retained reference hit. |
| Q6, Q7, Q12 | Incomplete in both | Two title blocks at Q6, two H4 question-overlap failures at Q7 and two budget failures at Q12 persisted. |
| Q13 | Incorrect in both | Two wrong votes agreed on one page. |
| Q1, Q3, Q5, Q18 | Empty in both | Q18 still lacked a reference hit through ten on both owners. |

A1 had five route status changes. Q0 site 2 moved from budget to empty
and Q4 site 1 from budget to a correct vote. Both decisions changed
from incomplete to insufficient. Q7 site 2 moved from an accepted rank 1
to H4 question overlap at rank 3, changing insufficient to incomplete.
Q8 site 2 moved from H4 question overlap to a title block and remained
incomplete. Q9 site 2 withdrew its conflicting vote, leaving one correct
vote from site 3. The other 16 A1 decisions kept their categories.

### Routing, citations and disclosure

| Per 100 routes unless specified | A2 v2.1 | A2 v3 | A1 v2.1 | A1 v3 |
|---|---:|---:|---:|---:|
| Owner page Recall@5 | 40/40 | 40/40 | 20/20 | 20/20 |
| Reference hit through ten / displayed | 36 / 36 | 36 / 36 | 18 / 17 | 18 / 17 |
| Non-owner proposals | 2/60 | 0/60 | 2/80 | 0/80 |
| Proposals / explicit abstentions | 30 / 70 | 29 / 71 | 15 / 85 | 13 / 87 |
| Valid citations / proposals | 25/30 | 27/29 | 12/15 | 12/13 |
| Invalid / unchecked citations | 0 / 75 | 0 / 73 | 0 / 88 | 0 / 88 |
| Budget failures | 5 | 2 | 3 | 1 |
| H4 question overlap / missing value | 4 / 1 | 3 / 2 | 1 / 0 | 1 / 0 |
| Final title blocks / approved title replays | 2 / 4 | 3 / 4 | 1 / 2 | 2 / 2 |
| Released votes | 18 | 19 | 10 | 9 |
| Two-vote groups / singleton groups | 8 / 2 | 9 / 1 | 0 / 10 | 0 / 9 |

All 200 matched routes retained owner availability, page rank, provided
count, first reference rank and displayed visibility. Every owner page
ranked first. All prefixes had five passages except A1 Q2 site 2 with
four in each run. A1 Q11's first reference hit was sixth. A2 had seven
status changes and six changes in reported citation rank including zero
for unchecked. A1 had five and three respectively. No schema or transport
failures occurred. Unchecked routes were explicit empties or early budget
exits. Every checked citation resolved locally. Among A2 proposals
that reached H4, missing-value rejections went from 1/23 to 2/24.
All final guard blocks
were `complete_source_overlap` against a title. Neither run reported a
privacy violation or leak.

Counted each anonymous group once within its question. All groups had
one distinct supporting page. A2 v3 had seven correct pairs, two wrong
pairs and one correct singleton. V2.1 had six correct pairs, two wrong
pairs and two singletons, one correct. Each A1 run had seven correct
singletons. The A2 non-owner diagnostic met its separate 6/60 ceiling.
An ordinal cannot track a particular answer between runs.

### Timing and accounting

| Measured resource | A2 v2.1 | A2 v3 | A1 v2.1 | A1 v3 |
|---|---:|---:|---:|---:|
| Prompt tokens, total | 124,497 | 111,299 | 123,880 | 110,686 |
| Completion tokens, total | 7,014 | 5,997 | 6,093 | 5,470 |
| Generation seconds, total | 431.44 | 328.71 | 389.77 | 289.86 |
| Mean seconds per route | 4.314 | 3.287 | 3.898 | 2.899 |
| Median seconds per route | 3.443 | 2.780 | 3.409 | 2.743 |
| Maximum seconds per route | 7.990 | 20.898 | 11.634 | 4.451 |

Every prompt shrank by 124–142 tokens in A2 and 104–140 in A1.
Generation was faster on 98/100 matched A2 and 100/100 A1 routes.
The A2 v3 maximum occurred at Q6 site 0. Completion lengths and session
conditions can also affect latency. All finishes were normal. Recorded
GPU elapsed time was 1,784.92 → 1,763.27 seconds and peak VRAM was
5,883 → 5,889 MiB. Runner elapsed time was 1,134.22 → 923.06 seconds.

Each archive accounts for one session, 200 planned and recorded study
calls (100 unique routes per layout), six preflight checks, zero outstanding
reservations, zero uncertain calls or checks and zero unused calls.

### Q11 evidence boundary

Both v3 owners displayed five passages, resolved position 3, had local EM
and permission, lacked normalized cited span presence and failed H4
`value_missing`. The first normalized reference hit on the annotated
page was fourth for each. The rank comes from locating the resolved handle
in the displayed prefix. The scorer computes reference rank independently
after coordination. A rank-4 match cannot establish semantic support.
The archives omit model response text, passage text and local bindings.
The [permutation checks](RESEARCH_LOG.md#p2-citation-choice-feasibility)
found no indexing error. The reason for the historical choices remains
unknown. Even a hypothetical additional correct and complete Q11 alone
would leave 8/20 EM and 16/20 completion, below both thresholds.

## V4 P2 pilot closeout

**28 December 2026 · DEVELOPMENT_FAIL.** The [P2-only pilot](TRACK_A_PREREGISTRATION.md#authorized-v4-p2-pilot)
consumed the seventh Architecture B authorization. Strict A2 missed both
thresholds. The gain in EM came from Q15 and the gain in completion came
from Q12. The two missing-value events persisted on Q11. Stop here.

### Receipt verification

| Item | Pin |
|---|---|
| Runtime | `4cacb553cae7da943c6453c2423a2e17022443ee` |
| Authorization | `72075a29951dd99555fbf4e9b4c04074f8be6f49` |
| V4 specification | `295a94007865b68520f2a13a7c574d69e23e435f8eb3564d060100536adf004c` |
| V4 final ZIP SHA-256 | `52825815e04160cb89bc665c21d788a44e2e201f660ad9ae4c623bbe4af2a48b` |
| Fixed v3 ZIP SHA-256 | `47d81160594955183c9b2b32902f5b00b8472c80cca9231e9b707441419696fc` |
| Fixed v3 specification | `90f065820ce0943d8be5ae3a8d4eeb7334d41eacb2397808c500209f910b5a5c` |

Matched the local archives by externally supplied digest and kept v4
separately in private delivery. No independent Cell 8 digest was available.
Both final archives passed CRC, exact 21-member checks, all 20 member
hashes and the production reader with diagnostics ON and trace v2. The
reader validated identities and recounted route tables, summaries and
decisions. The reconstructed [v4 pins](RESEARCH_LOG.md#v4-citation-choice-validation)
matched. The amendment adds `citation-choice.v1` and pins v3 as comparator.
Both used `passage-position.v1`, identical protocol, weights, backend
binary and libraries, the same development manifest and both assignment
digests. Matched by layout, seed 42, zero-based question and site.
Integrity, preflight, separation, privacy, leakage and budget checks passed.

### Paired outcomes

| Endpoint | A2 v3 | A2 v4 | A1 v3 | A1 v4 |
|---|---:|---:|---:|---:|
| Strict EM | 7/20 | **8/20** | 0/20 | 0/20 |
| Technical completion | 15/20 | **16/20** | 16/20 | 17/20 |
| Coverage | 9/20 | 11/20 | 0/20 | 0/20 |
| Selective EM | 7/9 | 8/11 | Undefined | Undefined |
| Mean F1 | 0.3833 | 0.4667 | 0 | 0 |
| Incorrect answers | 2 | 3 | 0 | 0 |
| Empty / insufficient / conflict | 5 / 1 / 0 | 5 / 0 / 0 | 7 / 9 / 0 | 6 / 11 / 0 |

Majority matched strict on these endpoints. Supermajority had the same
completion but no answers in either layout. A2 retained all seven v3
hits, gained one and lost none. A1 retained, gained and lost zero.
Resampling 20 matched question indices 5,000 times with replacement
(seed 73021) gave descriptive 95% percentile ranges of 0 to +15 percentage
points for each A2 primary difference. The cohort is small and reused.
Neither the extra correct answer nor the lower selective EM establishes
a repeatable treatment effect.

| Strict transition | A2 questions | A1 questions |
|---|---|---|
| Correct → correct | 2, 4, 9, 10, 14, 17, 19 | None |
| Incorrect → incorrect | 0, 13 | None |
| Incomplete → incomplete | 6, 7, 8, 11 | 6, 7, 8 |
| Empty → empty | 1, 3, 5, 16, 18 | 1, 3, 5, 11, 16, 18 |
| Insufficient → insufficient | None | 0, 2, 4, 9, 10, 13, 14, 17, 19 |
| Q12 | Incomplete → incorrect | Incomplete → insufficient |
| Q15 | Insufficient → correct | Empty → insufficient |

* **Q15** gained a correct rank-1 vote from A2 site 1 alongside site 0.
  The pair agreed on one page. A1 site 0 changed from empty to one
  correct vote below quorum.
* **Q12** lost both A2 budget failures at sites 0 and 1. V3 reported six
  whitespace words and six groups on each. V4 released two agreeing
  rank-1 votes from one page with zero EM. A1 site 0 also replaced a
  budget failure with a single wrong vote. This accounts for both
  completion gains and the additional wrong A2 pair.
* **Q14** remained correct in A2. Both owners moved from rank 2 to 1,
  as did A1 site 3. Q12 and Q15 account for all three A2 and both A1
  route status transitions. Including newly checked proposals, five A2
  and three A1 cited positions changed. The guard status at Q6 stayed
  the same while the underlying reason changed.

### Routing and verification

| Per 100 routes unless specified | A2 v3 | A2 v4 | A1 v3 | A1 v4 |
|---|---:|---:|---:|---:|
| Owner page Recall@5 | 40/40 | 40/40 | 20/20 | 20/20 |
| First reference hit through ten / displayed | 36 / 36 | 36 / 36 | 18 / 17 | 18 / 17 |
| Non-owner proposals | 0/60 | 0/60 | 0/80 | 0/80 |
| Proposals / explicit abstentions | 29 / 71 | 30 / 70 | 13 / 87 | 14 / 86 |
| Valid citations / proposals | 27/29 | 30/30 | 12/13 | 14/14 |
| Invalid / unchecked | 0 / 73 | 0 / 70 | 0 / 88 | 0 / 86 |
| Cited rank equals first reference rank / valid | 15/27 | 20/30 | 7/12 | 10/14 |
| Normalized span absent / checked citations | 4/27 | 3/30 | 1/12 | 1/14 |
| Local EM hits / citation proxy hits | 21 / 19 | 20 / 18 | 9 / 9 | 9 / 9 |
| Early budget failures | 2 | 0 | 1 | 0 |
| Ordinary H4 rejections / checked | 5/24 | 5/27 | 1/10 | 1/12 |
| Question overlap / missing value | 3 / 2 | 3 / 2 | 1 / 0 | 1 / 0 |
| Guard status / unresolved title overlap / title verification failure | 3 / 3 / 0 | 3 / 1 / 2 | 2 / 2 / 0 | 2 / 1 / 1 |
| Successful title replays | 4 | 4 | 2 | 2 |
| Released votes | 19 | 22 | 9 | 11 |
| Correct / incorrect pairs | 7 / 2 | 8 / 3 | 0 / 0 | 0 / 0 |
| Correct / incorrect singletons | 1 / 0 | 0 / 0 | 7 / 2 | 8 / 3 |

Every matched route retained owner status, page rank, fitted passage count,
first reference rank, displayed reference visibility and prompt token count.
All owners ranked first. Only A1 Q2 site 2 displayed four passages in each
run. The other 199 displayed five. A1 Q11 had its first reference hit at
six. Q16 and Q18 lacked hits through ten on both layouts. No differences
in these packing indicators were observed. Equal counts cannot establish
byte equality. All generations stopped normally. Unchecked citations were
empty responses or early budget exits. No schema, transport or context
failures occurred. The A2 non-owner target was met separately.

Citations to positions 1 / 2 / 3 numbered 13 / 6 / 8 → 18 / 4 / 8
in A2 and 6 / 3 / 3 → 9 / 2 / 3 in A1. Neither run cited positions 4
or 5. The first reference rank was unchanged on every matched route.
The maximum prompt length was 1,593 tokens in each layout and run.

Counted each vote group once within its question. Every group represented
one distinct page. A2 Q0 and Q13 retained wrong agreement and Q12 joined
them. Group ordinals cannot identify answers across runs. The span and
citation proxies, local EM and rank alignment measure different properties.

**Two H4 denominators.** The ordinary route field gives missing-value
rates of 2/24 → 2/27 in A2 and 0/10 → 0/12 in A1. Including proposals
checked only inside title replay gives 2/24 → 2/29 and 0/10 → 0/13.
Count each proposal once even if a successful title replay checks it
twice. The A2 frequency stayed 2/100, both at Q11 sites 2 and 3. Neither
of the two v4 Q6 identifier failures is a missing-value failure.

**Attribution.** A2 v4 has 22 answers, 70 empty packets, five ordinary
H4 rejections and three guard-status routes. Two of those three are Q6
sites 3 and 4. Both had an eligible public title, a cited span and
permission. Secondary H4 failed `identifier_missing`, yielding
`title_unsupported` with no ordinary H4 field. A1 Q6 site 3 followed
the same path. The third A2 guard route was Q8 site 3, where title
overlap remained blocked with no cited span and zero permission.
The primary metric gives privacy precedence at Q8 despite the separate
site 2 overlap failure. Thus the 12 A2 misses comprise one privacy
question (Q8), three verification questions (Q6, Q7, Q11), six generation
and two retrieval attributions. No title failure is added twice. Both
runs reported zero privacy violations and zero leaks. V3 primary counts
were two privacy, two verification, one technical, five generation,
one quorum and two retrieval. The production metric assigns primary
causes only for A2.

### Resources and call accounting

| Metric | A2 v3 | A2 v4 | A1 v3 | A1 v4 |
|---|---:|---:|---:|---:|
| Prompt tokens | 111,299 | 111,299 | 110,686 | 110,686 |
| Completion tokens | 5,997 | 6,000 | 5,470 | 5,474 |
| Generation seconds | 328.71 | 370.31 | 289.86 | 329.09 |
| Mean / median seconds per route | 3.287 / 2.780 | 3.703 / 3.149 | 2.899 / 2.743 | 3.291 / 3.098 |
| Maximum seconds | 20.898 | 20.923 | 4.451 | 5.326 |

V4 was faster on 0/100 matched A2 and 1/100 A1 routes. Separate T4
sessions preclude isolating a latency effect. Peak VRAM was 5,889 MiB
in both. GPU elapsed time was 1,763.27 → 2,427.69 seconds including setup
and runner time was 923.06 → 1,009.40 seconds. Each final receipt accounts
for 200 planned and recorded unique routes and six preflight checks in
one allocation, with zero outstanding reservations, uncertain calls,
uncertain checks or unused study calls.

### Recurring A2 incompleteness

Confirmed the same development cohort and both assignment digests before
intersecting the four final runs. V1, v2.1, v3 and v4 respectively left
{4, 6, 7, 8, 11, 12}, {4, 6, 7, 8, 11, 12, 16}, {6, 7, 8, 11, 12}
and **{6, 7, 8, 11}** incomplete. Those last four form the intersection.
V4 correct IDs {2, 4, 9, 10, 14, 15, 17, 19} equal the union of all
earlier correct sets. Q15 was already correct in v1. Even picking the
best recorded outcome per question would leave both thresholds unmet.

**Owner transitions.** Each cell lists outcome, cited position, then
three bits in order for local EM, permission and normalized cited span.
All 32 owner proposals asserted all three support flags. The twelve
non-owner routes per run explicitly abstained. A question mark denotes
unavailable telemetry. V1 lacks cited ranks, exact title flags and
specific failed H4 predicates.

| Question / site | V1 | V2.1 | V3 | V4 |
|---|---|---|---|---|
| Q6 / 3 | Title ? 101 | Title P1 101 | Title P1 101 | Identifier P1 011 |
| Q6 / 4 | Title ? 101 | Title P1 101 | Title P1 101 | Identifier P1 011 |
| Q7 / 2 | Vote ? 111 | Overlap P3 111 | Overlap P3 111 | Overlap P3 111 |
| Q7 / 3 | H4 ? 111 | Overlap P3 111 | Overlap P3 111 | Overlap P3 111 |
| Q8 / 2 | H4 ? 111 | Overlap P1 111 | Overlap P1 010 | Overlap P1 011 |
| Q8 / 3 | H4 ? 111 | Overlap P1 111 | Title P1 000 | Title P1 000 |
| Q11 / 2 | H4 ? 110 | Value P1 110 | Value P3 110 | Value P3 110 |
| Q11 / 3 | H4 ? 110 | Vote P4 111 | Value P3 110 | Value P3 110 |

Vote means H4 passed and the site released an answer. H4 means rejection
with reason unknown. Overlap and Value are H4 `question_overlap` and
`value_missing`. Title means unresolved title protection. Identifier
means the guard recorded `title_unsupported` with H4 `identifier_missing`.
Among these traced owners only Q6 v4 and Q8 site 3 in v3/v4 reported exact
public title matches. All traced owners reported no sensitive-title flag.
An original title overlap can occur without an exact normalized title match.

* **Q6** moved from title protection to secondary verification failure.
  The two rank-1 proposals ceased matching a reference locally. No record
  shows whether another displayed passage met the identifier requirement.
* **Q7** lost one previously released vote after v1. Later both P3
  citations contained the proposed span but failed question overlap.
  A first reference hit at P1 cannot show that P1 would pass H4.
* **Q8** had two local hits through v2.1 and none subsequently. Site 2
  regained span presence in v4 while still failing question overlap.
  Site 3 remained title-blocked. The first reference hit was P1.
* **Q11** had one passing P4 vote in v2.1. Both v3 and v4 sites cited P3
  with local EM but no cited span. The first reference hit was P4.
  Earlier acceptance at one site cannot validate a later unobserved
  value against another passage.

These are recurring question IDs and observed checks. No historical
claim identity, semantic support, avoidable rejection or viable alternative
citation can be inferred from this table. See the [synthetic diagnostic
and proposed review](RESEARCH_LOG.md#recurring-failure-diagnostic).
