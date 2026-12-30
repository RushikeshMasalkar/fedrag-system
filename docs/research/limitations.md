# Study-specific limitations

See the [final engineering closeout](FEDRAG_BASELINE_FINAL.md#engineering-achievements-and-scientific-limits)
for Track A. The observations below retain their original study boundaries.
Earlier recovery policies and diagnostic proposals grant no authority for reuse.

## Synthetic studies

- Synthetic evaluation is small and uses fixed scenario categories.
- Logical clients share physical host infrastructure and a shared generator.
- Correlated generation errors are expected and can resemble cross-client agreement.
- Stores are independent for the experiment, but the host is not a physical multi-silo deployment.
- Gold labels and local answerability labels assume the synthetic truth model.
- Lexical and deterministic evidence verification does not establish general semantic entailment.
- Historical incomplete runs introduce selection bias; matched and complete denominators must remain separate.
- Privacy enforcement provides no formal differential-privacy or leakage guarantee.
- Live Kaggle results have not established real-benchmark validity.
- The diagnostic run persists its completion-call budget across compatible resumes; once 75 calls are consumed, incomplete queries are retained for diagnosis but are not automatically regenerated.

## Phase 3I threat assumptions

Clients, scoring code, checkpoint origin, host and local server are trusted
and honest for this clean synthetic study. The shared process sees passages
from successive clients. Logical storage separation and sequential requests
do not prove physical, memory or operator isolation. Opaque handles change
across builds and can change tokenization even at temperature zero. The
guard bounds exact and normalized copying but cannot prevent all semantic
leakage. A short private source may make a question unanswerable under policy.

The relation screen assumes unambiguous identifiers and simple declarative
fields. Multiple identifiers, qualifiers, unfamiliar units, complex
negation and multi-hop reasoning remain difficult. Lexical aliases can
merge distinct meanings. Correlated errors, incomplete observations,
selection on completed cases and the overlap between diagnostic and pilot
prevent general performance claims. The [partial 3I rerun](results/phase-3i-results.md) cannot establish repeatability. The earlier 27/40 console record lacks an archive. Its difference from 32/40 remains unexplained.

The full pilot overlaps selection data. S15 exposes a lexical verifier's
inability to infer a missing link. The held-out design changes instances
within shared templates. Scenario clustering and a single shared generator
limit inferential precision. An interrupted session can lose work since the
last downloaded progress bundle.

### 2026-12-19 · Bounded QA pilot

[Clean pilot v1](protocols/clean-pilot-protocol.md) uses restricted corpora, local serial
execution and mock validation. No official Fullwiki, FeB4RAG or NQ result,
live Flower transport, throughput gain or confidentiality guarantee
follows. A success flag concerns technical completion only.

## Clean local choice

The capitalized-name pattern can miss common nouns, multilingual names
and aliases or include adjacent capitals. First-occurrence spans,
intervening wording, the 16-option cap and prompt fitting can omit
evidence. One claim per site can miss a second useful link. A menu
empty means no permitted local candidate, not absence of evidence in
the corpus. Exact joins, title redaction and full-roster validation can
block true answers. Same-model judgments can share extraction errors.
The literal control cannot rule out negation and reversal. Annotation
hits do not imply entailment. Logical silos share a trusted host and
generator. Fresh contexts change the corpus and retrieval difficulty.
The [gate](protocols/clean-final-protocol.md) cannot establish broad reliability.

## Track A diagnostic limits

The [v1 failure audit](TRACK_A_RESULTS.md#offline-failure-analysis--26-december-2026)
uses only sanitized development records. Neither retrieval nor local EM
establishes the requested relation, disclosure eligibility or an H4 error.
A shared generator and replicated page can yield correlated wrong votes.
The same repeatedly exposed cohort cannot support a generalization claim.

The optional v2 trace records fused ranks through ten. The frozen search
interface does not expose the dense and lexical lists separately. Zero
reference rank cannot distinguish lower ranks, absent text, boundaries
or alternate forms. Template counts describe the accepted prefix only.
The trace cannot retrospectively establish the original claim or evidence.

Semantic adjudication would require separate authorization for a blinded
review at the originating site. Show only the local query, cited chunk and
proposal transiently to an approved reviewer, with no reference during
judgment and no logging, notebook display or text export. Retain only
reviewed categorical decisions. The current shared notebook provides no
such isolated review surface. No raw inspection mode is enabled or supplied.

### What the v2.1 predicates establish

The [measured routes](TRACK_A_RESULTS.md#diagnostic-pilot-closeout) separate
four questions that can have different answers.

* Scoring compares a proposal to the references after coordination.
  `shown_support` searches normalized text on the annotated page in the
  displayed prefix. `span_support` instead checks the proposed value as
  contiguous case-folded Unicode word tokens in the cited passage.
  Punctuation and original spacing are lost. Neither proves entailment.
* `grounding.verified` requires nonempty non-stopword answer content, all
  those value tokens and all digit-bearing question tokens in each citation.
  Without digit-bearing tokens it requires at least the smaller of two and
  the count of distinct non-stopword question terms in common.
  `candidate_b.rejection` explains failed predicates. On Q7/Q8 the question
  threshold failed despite value presence. Q11 lacked a required value
  token at the selected rank. H4 can accept unordered tokens or a different
  relation, as distinct from the prompt's literal-copy requirement.
* `EgressGuard` scans the flattened key and value against local sources.
  A whole title token sequence can occur inside the value, key or across
  both without equaling the value. Compact and sequence checks are separate.
  The narrow replay needs a unique approved exact normalized title, cited
  presence and a value that passes the sensitivity screen. On Q6 the flags
  concern the proposed value and its exact title lookup. They cannot tell
  us whether the actual triggering title was public, sensitive or a proper
  substring. The independent permission screen also blocked both claims.
* The status and predicate fields reveal no provable H4 or guard defect.
  A reference match grants neither local support nor disclosure authority.
  A privacy rejection is a control outcome, separate from a reported leak.

### Minimal local adjudication proposal

No raw historical question, proposed string, triggering title, token sets,
ordered passages, boundary offsets or model rationale can be recovered from
these receipts. A reconstruction cannot certify the original model choice.
For a separately authorized future review, freeze the decision first. At the
originating site only, provide an approved reviewer with a transient,
read-only, reference-blind view of the query, selected rank, proposal and
cited text. For an abstention inspect each displayed chunk separately in
order. Reveal an adjacent boundary only to classify split support, never
to pool evidence for a vote. For a lexical rejection check missing tokens
locally. For a title block start with match location and eligibility bits,
allowing the minimum protected comparison only to a cleared local reviewer.
Record at most approved aggregate counts of single-chunk support, ambiguity,
boundary dependence, wrong citation, missing value, insufficient overlap,
title eligibility or indeterminate cases. Suppress small identifying cells.
Discard the view and bindings immediately. No raw logs, screenshots,
notebook output, answer hashes, source IDs, prediction edits or new calls.
The current runtime has no such review channel.

### V3 citation-choice limits

The [Q11 traces](TRACK_A_RESULTS.md#q11-evidence-boundary) identify the
resolved positions and failed lexical predicate. They cannot show what
the model understood, whether rank 4 supported the relation or why two
clients selected rank 3. The clients share a generator and replicated
evidence. Their choices are not independent replications. Synthetic
permutations exercise the binding logic only. The longer feasibility
instruction displaced a passage at a synthetic boundary. The shorter
[v4 sentence](research-log.md#v4-citation-choice-validation) matched v3
on all tested prefix lengths. The retained numeric receipts cannot
reconstruct historical requests. Offline tokenizer counts do not establish
deployed backend parity. Treat any change in fitted evidence as a potential
confound. Scripted completions cannot test instruction
following, accuracy or a change in the rate of citation errors.

### Limits of the four-run comparison

The [recurring owner failures](TRACK_A_RESULTS.md#recurring-a2-incompleteness)
identify packet losses on the reused development cohort. Repeated sites,
pages and generator choices are correlated. V1 lacks the later rank,
title and predicate traces. None of these receipts reports whether a
different displayed row met both lexical conditions for the exact
proposal. An H4 pass can still match the wrong relation. No semantic
false-positive or false-rejection rate follows from these data.
Even aggregate diagnostic categories can expose information in small
groups. The [test-only exercise](research-log.md#recurring-failure-diagnostic)
provides no authorization to inspect or export real evidence.

### Limits of post-decision observation

The [synthetic probe](diagnostics/track-a-diagnostic-review.md#what-can-be-measured)
matched scripted outcomes with observation off and on. It cannot prove
client isolation or timing independence. The same process holds multiple
clients' evidence and the scorer. A local eligibility flag can reveal
facts about a passage after linkage with historical failures, even
without any literal text. A pooled total generally cannot identify the recovered pairs.
The review recommends no new export and no real diagnostic replication.

### Evidence ordering

The [question-only partition](diagnostics/track-a-evidence-selection.md) structurally
preserves already eligible facts under the mock counter, while semantically
sufficient paraphrases can be pushed out. Shared templates and constructed
rankings preclude population estimates. More protected rows can reach
the shared generator even when release guards are intact. V4 receipt
visibility checks assume an original ranked prefix, so reordered positions
cannot be treated as original retrieval ranks.

### Citation order

The [citation-first check](diagnostics/track-a-citation-first.md) distinguishes
ordered HTTP bytes, server constraints, emitted tokens and validation.
The sorted schema fingerprint loses property order. A valid final object
cannot prove the pinned grammar forced that sequence. Even a forced
label does not bind later text to a source span or establish the relation.

The [model-free check](diagnostics/track-a-server-grammar.md) established distinct
sampler constraints. The [synthetic harness](diagnostics/track-a-citation-behavior.md)
can compare the server's accumulated pieces against its parsed message.
This cannot recover hidden decisions, rejudge arbitrary values from a
sanitized receipt, or predict multi-site benchmark effects. The later
[synthetic comparison](diagnostics/track-a-citation-closeout.md) measured 40 pairs.
Its inconclusive outcome leaves the benchmark effect unknown.
