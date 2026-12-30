# FedRAG · final baseline engineering closeout

30 December 2026 · [Verified V5 comparison](TRACK_A_V5_CLOSEOUT.md) · [Consumed authorization](TRACK_A_V5_AUTHORIZATION.md) · [Frozen criteria](TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md)

| Track A decision | Final status |
|---|---|
| Implementation | **COMPLETE** |
| Architecture optimization | **CLOSED** permanently for this cycle |
| Experimental comparator | **Architecture B V4** |
| Development acceptance | **FAILED** |
| Scientific baseline freeze | **NOT APPROVED** |
| Formal evaluation | **OUTSTANDING** |

The implemented system ran both layouts to the end. The final candidate
returned enough packets to complete only 13 of 20 strict A2 questions,
and answered three correctly. Architecture B V4 remains the strongest
measured comparator at 8 correct and 16 complete. Neither reached the
unchanged gates of 9 correct and 19 complete. No execution authority
remains. The result closes optimization regardless of the shortfall.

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
        Gen --> Check["Order and local binding · V5 also requires one exact literal witness"]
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
shards of `google-research-datasets/natural_questions` at
`e8103d566bef4154c2c12b17c6095ec5275840cc`. The [machine configuration](../../configs/track_a.json)
fixes 20 development questions from the training split and 200 distinct pages.
Selection seed 42731 is separate from allocation seed 42. [Allocation](../../src/fedrag/track_a/data.py)
sorts pages by a seeded digest and assigns successive positions around
a ring of five sites. A1 assigns one owner and A2 adds the next site.
That gives each site 40 pages in A1 and 80 in A2. Two agreeing owners
can represent a single page. A1 exposes the consequence of sparse evidence under a two-vote rule. This experiment
does not estimate full-Wikipedia or official NQ performance.

[Local indexing](../../src/fedrag/track_a/study.py) uses random per-site
identifiers, 120-word chunks, stride 96, and further splits to fit the
encoder's 512-token limit. Frozen BAAI/bge-small-en-v1.5 at
`5c38ec7c405ec4b44b94cc5a9bb96e735b38267a` yields 384-dimensional
normalized CLS vectors. [Retrieval](../../src/fedrag/retrieval.py)
combines up to 20 FAISS inner-product and 20 BM25 results by reciprocal
rank fusion. Each list contributes 1 / (60 + one-based rank) for a
retrieved chunk. The client retains ten for audit and takes the top five,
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

[Full result ledger](TRACK_A_RESULTS.md) · Strict outcomes over 20
questions per layout. Every row had owner page Recall@5 of 40/40 in A2
and 20/20 in A1. All A1 runs had zero strict answers, EM and F1, so A1
selective EM is undefined. A2 selective EM is conditional on answering.

| Development run | A2 EM | A2 complete | A2 answered | A2 selective EM | A2 mean F1 | A1 complete |
|---|---:|---:|---:|---:|---:|---:|
| Original | 7 | 11 | 8 | 7/8 | 0.3500 | 11 |
| Corrected | 0 | 2 | 0 | Undefined | 0 | 3 |
| Candidate B | 2 | 4 | 2 | 2/2 | 0.1000 | 4 |
| Architecture B v1 | 7 | 14 | 8 | 7/8 | 0.3833 | 13 |
| Architecture B v2.1 | 6 | 13 | 7 | 6/7 | 0.3333 | 15 |
| Architecture B v3 | 7 | 15 | 9 | 7/9 | 0.3833 | 16 |
| **Architecture B V4** | **8** | **16** | **11** | **8/11** | **0.4667** | **17** |
| Architecture B V5 | 3 | 13 | 8 | 3/8 | 0.2167 | 14 |

**Why retain V4?** It led unconditional strict A2 EM and completion,
the two development decision measures, as well as coverage and mean F1.
It was also the fixed comparator before V5 ran. Candidate B's 2/2
selective EM covered only two questions. V4's better coverage came with
three answered misses and four incomplete questions. Retaining it for
historical comparison confers no scientific acceptance.

Original, Corrected and Candidate B remain distinct from Architecture B.
The corrected extractive check rejected every one of the 50 proposals
that reached it across the two layouts. Candidate B restored historical
H4 but still completed only four A2 questions. The [first three Architecture B
attempts](TRACK_A_RESULTS.md#interrupted-architecture-b-pilot) were two
setup blocks and a live interruption. They supply no completed score.
All eight Architecture B allocations, including five final schedules,
are consumed. The historical decisions stand under their original rules.

## What changed in V5

V5 required a passage position followed by a unique literal span.
The same 200 routes retained page rank, displayed reference visibility,
prefix length and prompt token count. All 200 calls returned normally.
A complete decision still required a packet from every site.

- **Four lost completions.** Seven A2 routes that formerly released
  correct votes stopped at the schema stage on Q9, Q10, Q15 and Q17.
  Q15 retained one correct vote. No rejection was converted to an empty.
- **One lost hit with full participation.** Both Q4 voters cited P2 in
  both runs, yet their V5 answers missed EM. Q2, Q14 and Q19 were the
  only retained hits. V5 gained no correct question.
- **One recovered completion.** Q11 changed from two H4 missing-value
  failures to two agreeing EM misses. The two votes came from replicas
  of one page. Q6, Q7 and Q8 remained incomplete. The net change was
  −5 hits and −3 complete questions.
- **The checked population changed.** Missing normalized spans fell
  from 3/30 to 0/23 checked A2 proposals. Seven earlier proposals were
  no longer observable. The receipt cannot distinguish an absent or
  ambiguous witness from other early failures. The span result cannot
  demonstrate an improvement in semantic support.

See the [question and site comparison](TRACK_A_V5_CLOSEOUT.md#matched-question-and-site-outcomes)
for both layouts, all stage denominators, paired uncertainty, privacy,
bytes, timings and call accounting.

### Other interventions and limits

- [Question-only reordering](TRACK_A_EVIDENCE_SELECTION.md) was rejected
  after 54/300 invented pairs lost semantic availability. The
  `OPTION_B_REJECTED` decision stands.
- [Citation first](TRACK_A_CITATION_CLOSEOUT.md) was inconclusive.
  Synthetic support rose from 18 to 21 of 40 while missing stayed 1 to 1.
  All three citation-first authorizations are consumed. The two infrastructure
  stops remain separate from the completed comparison.
- The [relation](TRACK_A_VERIFIER_RESULTS.md) and [clause](TRACK_A_CLAUSE_RESULTS.md)
  prototypes stayed test-only. On C/D, clause rules reduced false accepts
  from 117 to 5 of 200 but increased false rejects from 18 to 29 of 80.
  Five conflicts escaped. A–D are development evidence only.

## Native gate

The [prior check](TRACK_A_SERVER_GRAMMAR.md) covered V4 and citation
ordering. The final gate used the official b13435 Git checkout in
`$HOME/fedrag-dependencies/llama.cpp-b13435`, with clean HEAD and all
31 checked source inputs matching. The existing 5,027,783,968-byte GGUF
matched its full digest. Only the CPU metadata and vocabulary path was
used. No weights or inference context were initialized.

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
and next-key probes. Both CPU runs passed **30/30 native sampler handoffs
and 2,730/2,730 mask checks**. V4 grammars matched the historical control.
Template selection, rendered prompt token IDs and fitting agreed for the
tested prefixes. The eager grammar switched without observed carryover.
The grammar accepts a structurally valid example containing an absent
literal. Local occurrence checking remains necessary.

## V5 release

The [preregistration](TRACK_A_PREREGISTRATION.md), [frozen amendment](TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md)
and notebook retain their historical pending labels. The [external authorization](TRACK_A_V5_AUTHORIZATION.md)
was used once and is now consumed. The [pinned notebook](https://github.com/RushikeshMasalkar/fedrag-system/blob/7f4b64924d8bf556f6772ba7636c27bd6b22efd9/notebooks/FedRAG_Track_A_Arch_B_v5_Kaggle.ipynb)
is preserved for offline audit. Its seven approval switches remain false.

| V5 identity | Git commit or SHA-256 |
|---|---|
| Patch base | `ebbecc5504b1c592ae7e7ecfc7ee92488eb38117` |
| Runtime commit | `8222533b0a857936572ac9afa2546dc83850ba76` |
| Notebook publication | `7f4b64924d8bf556f6772ba7636c27bd6b22efd9` |
| Source manifest | `ae3de730ca9678d958aaa65e845fd3cde79438fdbbb8771a0219e0589f752828` |
| Specification | `0b3d134ee2b58a7c4661bf4776f6623fb0d1101933335cfeed66f862dabfd969` |
| Machine protocol | `aecc593c6b4809434f52554514d893666d93a4f5d923c7491b40a542e801e1f6` |
| Ordered effective grammar array | `fc7f23971585e7a4671d96a9dfcbc2a0aafe62c8937c7a2d125e4c707557a35c` |
| Embedded patch | `6ec36a372881677e005d2ab6257eab0d406140d4c0e919aed0da860422bbd958` |
| Notebook | `b766935f8077dfc134dcbf1990ede9da19107c4c07f9bc9984b3c5b4c3683c88` |

## Engineering audit

The [assembler](../../experiments/v5/build.py) applies a reviewed
[integration patch](../../experiments/v5/integration.patch) to a private
copy of the pinned base. It adds the explicit `track-a.arch-b.v5`
route and a [dedicated worker](../../experiments/v5/worker.py). The
original I6 files, V4 planner and historical notebooks remain intact.
The prototype's monkeypatches play no part in execution.

The sole treatment, [source-bound-literal.v1](../../experiments/v5/literal.py),
keeps the original V4 messages including the direct-answer.v4 wording.
After the unchanged status and support flags, require ordered key,
scalar passage and literal_span. Check one exact eligible occurrence
in that cited row of the originating site's immutable fitted prefix.
Only then map the unchanged value and singleton label to V4 checks.
No search elsewhere, rewriting, extra generation or conversion to empty.
The original explicit empty remains available.

Local validation distinguishes malformed output, invalid binding, absent
or invalid literal and ambiguous literal. These early failures remain
`schema_invalid` on export with citations unchecked. The existing trace
retains budget, H4, guard, explicit empty and answer outcomes. It cannot
recover separate witness counts. No new fields, raw text, handles or
reusable answer hashes are exported. The reader requires the V5 plan,
checks canonical state, exact members and hashes, regenerates reports
including the seven SVGs and recounts policy totals. Optional PNG files
are excluded. Partial receipts remain nonfinal. No session can be merged
or resumed.

Three new regressions first reproduced sign loss when a signed decimal
omitted the leading zero. The integrated check rejects dropping an attached
plus, hyphen-minus or Unicode minus before a decimal separator. This
enforces the existing signed-number requirement without changing schema,
prompts or semantic criteria. Unsigned literals and complete signed
measurements still pass. Repeated legitimate names and combining marks
can cost packets. Partial dates, surnames, omitted units, the same name
on a wrong-relation row and contradictory measurements can survive.
Neither literal copying nor replicated agreement proves correctness.

[Scripted tests](../../tests/test_generation_grounding.py) used invented
documents, CPU hashing retrieval, mock HTTP and a simulation manifest in both
the prototype and [integrated pilot](../../experiments/v5/checks.py).
Each complete run verified six simulated checks and 200 unique
routes, CRCs, all member hashes, the production reader, strict CSV totals
and zero uncertain calls. An injected threshold case passed at 9 EM and
19 complete. A fault case failed at 11 EM and 14 complete. Both verify
decision logic only. The latter included malformed structure, invalid and
ambiguous literals, invalid P6, H4 and privacy failures. No refusal gained
an empty packet. Interrupting call 13 left ten recorded and five reserved
with a nonfinal PENDING receipt. These fixtures supply no measured model result.

### Historical offline validation before the pilot

The frozen runner passed 75 focused tests and the full suite of 925
tests plus 15 subtests, with three dependency warnings. The focused
set includes the seven separate assembled V5 checks via a subprocess.
Mypy passed 162 repository sources and 90 in the assembled check.
An additional untyped-body check passed on eight changed Python files.
Ruff passed on the assembled sources and on the repository excluding
the immutable V1 citation notebook. The unfiltered run still reports
only its seven historical findings. Formatting and Git whitespace
checks passed. All 23 historical notebooks were byte-identical.

The original and assembled readers independently verified the four
final Architecture B receipts privately. V4 reconstructed with its
original planner bytes. The only upstream dependency obtained was the
pinned public llama.cpp source. That engineering check used no experimental assets, benchmark data,
model inference or GPU allocation. The subsequent authorized pilot is
reported separately above.

### Final closeout checks

The full offline suite passed 925 tests and 15 subtests with three
dependency warnings. Mypy passed 162 source files. Ruff reproduced only
the seven historical V1 notebook findings. Both notebook reconstructions,
both final production readers and the independent paired recount passed.
The earlier v1, v2.1 and v3 final receipts were also checked against the
historical reader. The closeout changed documentation only. All 24
notebooks, approval defaults, protocol bytes and runtime pins were preserved.

## Reproduction

Use a full checkout with the historical base commit and the existing
frozen environment. From the repository root these commands perform
offline checks only.

```bash
bash run run --offline --frozen --no-sync python scripts/track_a.py plan --arch-b
bash run run --offline --frozen --no-sync python tests/reconstruct_arch_b_v4.py
bash run run --offline --frozen --no-sync python experiments/v5/build.py plan
bash run run --offline --frozen --no-sync python experiments/v5/build.py test
bash run run --offline --frozen --no-sync python experiments/v5/publish.py
bash run run --offline --frozen --no-sync pytest -q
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

The [V5 checker](../../experiments/v5/publish.py) independently decodes
the notebook, verifies defaults, compares against the reviewed assembly,
then applies the embedded patch to a second clean base. It compares the
complete planner output and GPU probe without executing notebook cells.
For native reproduction, set M to the existing checksum-verified GGUF.

```bash
L="$HOME/fedrag-dependencies/llama.cpp-b13435"
bash run run --offline --frozen --no-sync python tests/grammar_path/verify_grounding.py "$L" "$M"
```

### Recounting private receipts

The [verification record](TRACK_A_V5_CLOSEOUT.md#receipt-verification)
lists both external ZIP digests. The archives are private. Reproduction
of the measured totals requires those original inputs. Reconstruct each
notebook patch in a separate temporary checkout as above. From the
respective root use the frozen runner with `scripts` on the Python import
path. Compute `track_a.specification(arch_b=True)` and verify its seal
against the release before reading any state.

For V4 use `track_a.receipt.read(path, digest)` and
`track_a.check_identity(state, spec)`. For V5 use
`track_a.receipt.read(path, digest, expected=spec)` and the same identity
check, then `v5.verify(path, spec)`. Require final manifests, compare
assignments and the development manifest, and join the two sanitized
tables by layout, seed, question and site. Sum each policy separately.
Never pool or resume checkpoints. No live notebook is required.

## Engineering achievements and scientific limits

The verified system implements all five client paths, local ownership
checks, bounded generation, private release, strict voting and separate
post-decision scoring. The [GPU safeguards](TRACK_A_CITATION_BEHAVIOR.md#gpu-discovery-v3)
recheck device identity and resources in a restricted worker. The run
reached 37-layer offload and completed six checks and 200 study calls
without uncertain reservations. Atomic checkpoints and independently
recountable final receipts preserve accounting even when a route fails.

The shared host and generator limit isolation. Zero recorded disclosure
violations do not prove formal privacy. Literal occurrence and lexical
H4 can miss relations or block reference-matching proposals. Two clients
can agree on an incorrect answer from one replicated page. Twenty reused
development questions and one seed cannot establish performance on fresh
questions, unseen distributions or independent hardware. Sanitized
records preclude reconstructing model text or adjudicating entailment.

## Remaining evaluation

Development acceptance failed. No candidate was locked or scientifically
frozen. Formal evaluation remains outstanding and unauthorized. The
original design specifies 100 fresh questions, 1,000 pages, both layouts,
seeds 42, 137 and 2026, question-clustered uncertainty and strict A2
mean EM ≥45%, each seed ≥40% and each seed completion ≥95%, with all
integrity and privacy gates. No formal result can be inferred from the
development runs. This cycle is closed with no further optimization,
allocation, retry, resume or Track B work.
