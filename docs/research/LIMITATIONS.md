# Limitations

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
prevent general performance claims. The [partial 3I rerun](PHASE3I_RESULTS.md) cannot establish repeatability. The earlier 27/40 console record lacks an archive. Its difference from 32/40 remains unexplained.

The full pilot overlaps selection data. S15 exposes a lexical verifier's
inability to infer a missing link. The held-out design changes instances
within shared templates. Scenario clustering and a single shared generator
limit inferential precision. An interrupted session can lose work since the
last downloaded progress bundle.

### 2026-12-19 · Bounded QA pilot

[Clean pilot v1](CLEAN_PILOT.md) uses restricted corpora, local serial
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
The [gate](CLEAN_FINAL.md) cannot establish broad reliability.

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
