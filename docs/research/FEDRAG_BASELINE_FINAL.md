# FedRAG clean baseline handoff

29 December 2026 · **FINAL_V5_BLOCKED** · [Final development amendment](TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md)

| Question | Evidence |
|---|---|
| Is the five-client system implemented? | Yes. Architecture B V4 completed a measured development schedule and has a reproducible runtime. |
| Did it meet development acceptance? | No. Strict A2 reached 8/20 EM and 16/20 completion. The minima are 9 and 19. |
| Has the final candidate run? | **V5 measured result pending.** The test-only adapter is under review. The pinned native source is missing. No V5 runtime or notebook was released. |
| Is there a validated baseline? | No. No Track A freeze, formal evaluation, experimental authorization or Track B. |

## Research objective and architecture

Can five sites answer short factual questions from local evidence while
sending only guarded claims to a coordinator? The clean reference uses
frozen retrieval and generation. There is no federated training. All
sites, the trusted scorer and one sequential generation service share
a host. Site-specific stores and message boundaries provide logical
separation. They provide no process or physical isolation guarantee.

```mermaid
flowchart TD
    Prep["Trusted preparation · seed 42"] -->|A1 or A2 page allocation| Sites
    Q["Question only"] --> Sites
    subgraph Sites["Five logical clients · repeat locally at each site"]
        DB["Private SQLite documents and chunk handles"] --> Dense["BGE-small and FAISS"]
        DB --> Sparse["BM25"]
        Dense --> Fusion["Reciprocal rank fusion · retain 10"]
        Sparse --> Fusion
        Fusion --> Fit["Fit ranked prefix · at most five whole chunks"]
        Fit --> Gen["Shared local Qwen3 server · one request per fitted route"]
        Gen --> Check["Ordered output and local citation checks"]
        Fit -->|Current display binding| Check
        Check --> Guard["Limits, ownership and disclosure guard"]
        Guard -->|Eligible answer| H4["Historical H4 including title replay when needed"]
        Guard -->|Valid explicit empty| Packet["Serialized client packet"]
        H4 -->|Pass| Packet
        Check -->|Reject| Missing["No packet"]
        Guard -->|Reject| Missing
        H4 -->|Reject| Missing
    end
    Packet --> Coordinator["Collect all five · strict quorum and conflict veto"]
    Missing --> Incomplete["Incomplete question"]
    Coordinator -->|All present| Decision["Answer or abstain"]
    Decision --> Score["Trusted post-decision scoring and sanitized accounting"]
    Incomplete --> Score
    Labels["Held separately · references and page IDs"] --> Score
```

### Data and retrieval

The [bounded Natural Questions protocol](TRACK_A_PREREGISTRATION.md#population-and-selection)
selects eligible English single-page short answers from pinned Parquet
shards. Development uses 20 training questions and 200 distinct pages.
Selection seed 42731 is separate from allocation seed 42. The ring gives
each page one owner in A1 and two in A2, respectively 40 and 80 pages per
site. Two agreeing owners can represent a single page. A1 exposes the
consequence of sparse evidence under a two-vote rule. This experiment
does not estimate full-Wikipedia or official NQ performance.

[Local indexing](../../src/fedrag/track_a/study.py) uses random per-site
identifiers, 120-word chunks, stride 96, and further splits to fit the
encoder's 512-token limit. Frozen BAAI/bge-small-en-v1.5 at
`5c38ec7c405ec4b44b94cc5a9bb96e735b38267a` yields 384-dimensional
normalized CLS vectors. [Retrieval](../../src/fedrag/retrieval.py)
combines up to 20 FAISS inner-product and 20 BM25 results by reciprocal
rank fusion. Keep ten for audit. Use the original top five for generation,
removing whole trailing chunks until the rendered prompt fits 1,760 tokens.

### Generation, verification and release

The [V4 client](../../src/fedrag/track_a/local.py) uses Qwen3-8B Q4_K_M
at `07ebe812301319d9947477e3a94ab8aa587bb3af` with pinned llama.cpp,
one slot, temperature zero, thinking disabled, 2,048 context, 256
completion tokens and 32 margin. The shared service sees that site's
question and displayed evidence. No other site's evidence enters the
request. References are reserved for scoring.

[Architecture B](../../src/fedrag/track_a/arch_b.py) requires ordered
status, subject/relation/single-passage checks and zero or one claim.
V4 emits key, value and a singleton sources array. P1–Pn map to the
current local prefix. Validate unique handles and re-resolve document,
text, index and model. Preserve the surface and limits of 80 characters,
five word tokens, five whitespace words and five ASCII groups.

The [guard](../../src/fedrag/privacy.py) checks allowed disclosure,
source overlap, redaction, ownership and budgets. A narrowly eligible
unique public nonsensitive title may receive a second local check only
with a cited normalized span and H4. No general title or body exception.
[H4](../../src/fedrag/grounding.py) requires nonempty answer content and
the cited presence of its words plus all question identifiers. Without
identifiers it checks overlap with up to two question content words.
These are lexical requirements. Word presence cannot establish the
subject, direction, absence of contradiction or entailment.

All five addressed envelopes must be present. A genuine empty is valid.
Any failed route leaves the question incomplete. [Strict aggregation](../../src/fedrag/coordination.py)
requires two distinct agreeing sites and vetoes any competing normalized
value. Pick the modal approved surface, breaking ties by lowest site.
Majority and supermajority replay use identical packets. The trusted
scorer reports unconditional EM and token F1 over planned questions,
technical completion over planned questions, coverage over planned
questions and selective EM over answered questions. Report owner Recall@5,
distinct pages, title, H4 and citation observations separately.

## Historical development evidence

[Full result ledger](TRACK_A_RESULTS.md) · Strict A2 counts out of 20.
The original and corrected historical decisions remain separate from
the Architecture B screen. Interrupted attempts do not supply final rows.

| Development run | EM | Complete | Answered |
|---|---:|---:|---:|
| Original | 7 | 11 | 8 |
| Corrected | 0 | 2 | 0 |
| Candidate B | 2 | 4 | 2 |
| Architecture B v1 | 7 | 14 | 8 |
| Architecture B v2.1 | 6 | 13 | 7 |
| Architecture B v3 | 7 | 15 | 9 |
| Architecture B V4 | 8 | 16 | 11 |
| Proposed V5 | Pending | Pending | Pending |

V4 delivered 8/11 selective EM and 40/40 owner page Recall@5. A1 had
17/20 complete and zero answered. [Q6, Q7, Q8 and Q11](TRACK_A_GENERATION_GROUNDING.md#verified-failure-matrix)
lost both owner packets. Title replay, missing identifiers, overlap,
privacy and missing value words were distinct obstacles. Recovering
three full rows and one net hit is necessary. Eligibility of alternative
citations cannot be determined from sanitized receipts.

- [Question-only reordering](TRACK_A_EVIDENCE_SELECTION.md) was rejected
  after 54/300 invented pairs lost semantic availability.
- [Citation first](TRACK_A_CITATION_CLOSEOUT.md) was inconclusive.
  Synthetic support rose from 18 to 21 of 40 while missing stayed 1 to 1.
  All three synthetic authorizations and seven Architecture B authorizations
  are consumed. Previous infrastructure stops remain separate.
- The [relation](TRACK_A_VERIFIER_RESULTS.md) and [clause](TRACK_A_CLAUSE_RESULTS.md)
  prototypes remain on hold. On C/D, clause rules reduced false accepts
  from 117 to 5 of 200 but increased false rejects from 18 to 29 of 80.
  Five conflicts escaped. A–D are development evidence only.

## Native gate

The [prior native check](TRACK_A_SERVER_GRAMMAR.md) covers V4 and
citation ordering only. The local 5,027,783,968-byte GGUF passed full
SHA-256 verification. All 20 files in the prior grammar kit matched
its manifest. The kit includes harness files, input checksums and earlier
grammars. The exact llama.cpp Git source tree with matching HEAD and
tracked files was unavailable in the local project, private verification,
cache, temporary and delivery locations checked. Installed binaries and
earlier grammars cannot replace this checkout. No downloads were made.

| Input | Identity |
|---|---|
| Required llama.cpp b13435 commit | `0c93da0d76cbbb62489684e048407cfeff73bd31` |
| Local GGUF | `a7676d257b10f3ce23aedba45e64ba61a5aa295f0009d87c5627f6c026a8f35f` |
| Ordered V4 schema array | `9a5976ed017b225d99a18519b42e9fb9a2c67c8cde58f1942a07a4cf393aa015` |
| Ordered prospective schema array | `e964bcaada5642b63d0b229a7e3ba6166b38e9c8dd188a4cba07bdbca79b8c7d` |
| Pending amendment SHA-256 | `99353c66a21806e77a1e14e4f44c62c334dc82b312850cdd8ad09e1abfee451f` |

The [new gate](../../tests/grammar_path/verify_grounding.py) reuses the
pinned CPU harness. Its input tests verified serialized requests for
prefixes 1–5, unchanged V4 controls and messages, both switch directions,
explicit empty, six property permutations, P0–P6, two whitespace layouts
and next-key probes. **30 handoffs and 2,730 mask expectations prepared,
zero executed natively.** The gate stopped before compilation. Effective
grammar, sampler activation, absence of contamination, template selection,
token-ID equality and actual fitting parity remain unknown. A structurally
valid example intentionally names an absent literal. The grammar cannot
be counted on to enforce copying. The client must still check the text.

## Engineering audit

The [test adapter](../../tests/generation_grounding.py) emits key, passage
and literal_span, validates the unchanged local display and requires a
unique eligible occurrence before V4 checks. The serialized client packet
stays unchanged. No offsets, normalization repair, alternative search or
second model request. The adapter still uses scoped test hooks. Conditional
runtime integration, versioned receipt implementation and the V5 notebook
are withheld pending native verification. There are no V5 source,
specification, patch, notebook or effective grammar hashes to publish.

Three new regressions first reproduced sign loss when a signed decimal
omitted the leading zero. The test-only fix rejects dropping an attached
plus, hyphen-minus or Unicode minus before a decimal separator. This
enforces the existing signed-number requirement without changing schema,
prompts or semantic criteria. Unsigned literals and complete signed
measurements still pass. Repeated legitimate names and combining marks
can cost packets. Partial dates, surnames, omitted units, the same name
on a wrong-relation row and contradictory measurements can survive.
Neither literal copying nor replicated agreement proves correctness.

[Scripted tests](../../tests/test_generation_grounding.py) used invented
documents, CPU hashing retrieval, mock HTTP and the V4-format simulation
manifest. Each complete run verified six simulated checks and 200 unique
routes, CRCs, all member hashes, the production reader, strict CSV totals
and zero uncertain calls. An injected threshold case passed at 9 EM and
19 complete. A fault case failed at 11 EM and 14 complete. Both verify
decision logic only. The latter included malformed structure, invalid and
ambiguous literals, invalid P6, H4 and privacy failures. No refusal gained
an empty packet. Interrupting call 13 left ten recorded and five reserved
with a nonfinal PENDING receipt. No V5 receipt or model result is implied.

### Validation at handoff

The frozen offline runner passed 49 prototype and native-input tests,
394 focused tests including historical regressions and 923 full-suite
tests with 15 subtests and three dependency warnings. Counts overlap.
Mypy passed 156 sources and a separate check of untyped bodies in all
six changed Python files. Ruff retained exactly seven findings on the
immutable V1 citation notebook and no others. Changed Python formatting
and Git whitespace checks passed. All 23 notebooks remained byte-identical.
All four final Architecture B receipts verified privately with the
production reader. No benchmark data, inference, model weights, GPU,
Kaggle session or new experimental assets were used.

## Reproduction

Use a full checkout with the historical base commit and the existing
frozen environment. From the repository root these commands perform
offline checks only.

```bash
bash run run --offline --frozen --no-sync python scripts/track_a.py plan --arch-b
bash run run --offline --frozen --no-sync python tests/reconstruct_arch_b_v4.py
bash run run --offline --frozen --no-sync pytest -q tests/test_grounding_native_inputs.py tests/test_generation_grounding.py
```

[Reconstruction](../../tests/reconstruct_arch_b_v4.py) checks the exact
V4 notebook and seven disabled switches. It verifies the embedded patch,
checks and applies it to an isolated archive of
`f01dfd4304804ea5d6ff848e7aff742c9ab144ab`, and compares every planner
byte. No notebook cell runs.

| V4 artifact | SHA-256 |
|---|---|
| Source | `429cd869df14b8b294439250373e0a9b8a2f91ae4a12a0792f505a904aecb5ba` |
| Specification | `295a94007865b68520f2a13a7c574d69e23e435f8eb3564d060100536adf004c` |
| Embedded patch | `8e3319c501fc4a2c67fb1f92085f01fbd6a0f4118be846393da59b661e3559db` |
| Notebook | `351f0f83d5b39327eadefd303bba7de5300562fec6858ad533356274f635f0fe` |

Only with an existing exact Git checkout in L and the verified local
GGUF in M can the remaining CPU check run. It disables lazy Git fetches
and uses vocabulary and metadata only, with no inference context.

```bash
bash run run --offline --frozen --no-sync python tests/grammar_path/verify_grounding.py "$L" "$M"
```

## Conditional notebook design

No V5 notebook is available for execution. These are review requirements
for a future eligible notebook. Leave all defaults false. No historical
notebook may be used as a substitute.

| Proposed cell | Required action only after separate review and authorization |
|---|---|
| 1 | Read scope, stop rules and private-session requirements. |
| 2 | Match published notebook, source, patch, schema and protocol identities to the external decision. Start the allocation clock including setup and shutdown. |
| 3 | Check one T4, driver, memory, disk and session freshness. Stop before setup on uncertainty. |
| 4 | Gate setup, reconstruct the pinned runtime, compare plans and check the restricted child before acquisition. |
| 5 | Require separate development, data, pinned model and diagnostic approvals. Recheck device continuity, resource headroom and asset checksums. |
| 6 | Verify backend, libraries, offload and readiness in the actual worker. Count all preflight generations once. |
| 7 | Gate the one fresh study, start only after six successful checks, reserve five routes per question before transport and save atomically. Stop on fault or deadline. |
| 8 | Shut down within budget, independently verify and recount the final or partial archive, retain privately. Never rerun or resume. |

Carry forward the [V3 discovery lessons](TRACK_A_CITATION_BEHAVIOR.md#gpu-discovery-v3).
Use trusted absolute utilities, driver and NVML paths in the restricted
worker. Preserve device identity. Fallback may resolve a missing utility,
never override a failed resource or identity check. Retain T4 capability
7.5, at least 7 GiB free VRAM, effective host/cgroup RAM and actual-volume
disk gates. Recheck the exact acquisition process and use sanitized failure
codes. V3's synthetic environment and probes cannot establish benchmark
readiness. Benchmark-specific resource and deadline checks remain required.

## Remaining evaluation

A passing development result would permit manual review only. Formal
evaluation still requires a locked candidate, 100 fresh questions, 1,000
pages, both layouts and seeds 42, 137 and 2026, with question-clustered
uncertainty. The original strict A2 requirements include mean EM ≥45%,
each seed ≥40%, each seed completion ≥95%, and all integrity and privacy
gates. No threshold change or further architecture optimization follows
the final decision. Failure leaves an implemented baseline with disclosed
limitations and no scientific acceptance.

**One decision remains.** Whether to supply the exact local llama.cpp
checkout for the pending offline gate. No execution approval is implied.
