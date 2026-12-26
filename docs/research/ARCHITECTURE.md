# Research Architecture

```mermaid
flowchart TD
    U[User query] --> C[Coordinator]
    subgraph Local[Five logical silos on one host]
      S[Five separate SQLite stores and indexes] --> R[Per-client CPU FAISS and BM25]
      R --> T[Hybrid RRF top five within budget]
      J[Local structured claim validation] --> P[EgressGuard and citation checks]
      P -->|Approved packet| V[Local H4 decision]
      P -->|Rejected| F[Technical failure]
    end
    C --> R
    T --> G[One shared sequential Qwen3-8B CUDA service]
    G --> J
    V -->|Approved votes or abstentions| A[Deterministic policy replay]
    A --> O[Answer or abstention]
```

- Five logical clients own independent synthetic stores and FAISS/BM25 indexes.
- Retrieval is CPU-only; one shared CUDA endpoint performs sequential generation.
- Evidence is sent to the trusted shared generator; aggregation receives only approved packets.
- Generation, EgressGuard, local verification and aggregation are distinct stages.
- Strict conflict veto, majority and supermajority are replay policies, not changes to local model weights.
- The historical Phase 3H diagnostic profile selects S01/S02/S06/S11/S14 (one instance each). H0/H1/H3 are the three generation configurations; H2/H4/H5 derive existing/improved verifier decisions from those outputs. Each configuration replays all three aggregation policies without new generation calls (maximum 75 study calls).
- This is federated inference, not federated model training.

## Phase 3I

The [I study](PHASE3I_PROTOCOL.md) fits each generation contract using the
same template as the request. A client resolves only handles from its
sealed, ranked prefix. All local text, title and chunk checks run before
screening. Local screens inspect the approved packet and fitted rows once.
Only the packet and diagnostic decisions are used to derive votes.
A rejected route invalidates its question across dependent arms.

Scenario IDs identify files and route records. The model sees only the
question string and handle/text pairs. Search uses question text, the
verifiers use question text, packet and local rows, and aggregation uses
routing equality and votes. Fixture integrity checks bind all files,
including judgments. Only scoring reads labels to determine correctness,
support or expected policy decisions. The label perturbation regression
holds inputs constant and checks generation, screening and contributions.

## Phase 3J execution

J0 and J1 use the historical I0 and I5 paths. J2 and J3 reuse J1 with the
I6 and I7 checks. The coordinator receives opaque routing IDs. Scenario
metadata belongs to study orchestration and reporting. New metrics are
computed from scored decisions after inference. See [freeze](BASELINE_FREEZE.md).

### Clean pilot v1

The [pilot diagram](CLEAN_PILOT.md) shows model distribution, local
generation, packet-only decisions and trusted scoring. The experimental
protocol excludes the frozen J execution path.

## Phase 3L · Private single-machine simulation

```mermaid
flowchart TD
    P[Hash-verified HotpotQA] --> T[Trusted prefix and partition preparation]
    T --> F[Training stores for optional FedProx]
    T --> E[Five separate pooled evaluation stores]
    F --> B[Encoder and index verification]
    E --> B
    B --> R[Local top-ten handle lists]
    R --> S[Retrieval process exits]
    S --> L[Site-local evidence budgeting]
    L --> Q[One authenticated loopback Qwen server]
    Q --> G[Schema and EgressGuard]
    G --> H[Local H4 or chain checks]
    G --> D[Guarded L0 envelope]
    H --> D2[Guarded filtered envelope]
    D --> C[Packet-only policy replay]
    D2 --> C
    C --> A[Trusted scoring]
    T -->|Labels only here after decisions| A
    A --> Z[Sanitized progress and report ZIP]
```

Raw evidence stays outside the reducer. The shared server sees one site's
prompt per request. The trusted harness can access all stores, labels and
weights. There is no physical client isolation or formal privacy guarantee.

## Clean local choice

[Study and execution](CLEAN_FINAL.md). A shared private span plan binds
the left subject and the comparison peer. Each logical site enumerates
up to 16 single-link proposals per ranked row, A first, using exact
capitalized name spans or typed magnitudes and units. B of a bridge
anchors a local intermediate independent of left. Require separate
subject, object and lexical cue within 40 words. Prefer the literal
relation as cue, otherwise use intervening wording. A cue identifies
a location. Only the semantic judge evaluates support in context.

Fit evidence plus menus together to the live template. The output schema
offers only shown identifiers and zero. Without eligible options the site
sends a guarded empty response. With options it can explicitly choose
zero. At most one complete claim leaves each client. Invalid selections
fail atomically. There is no second slot to discard or silently salvage.
Recheck the serialized site, binding and local menu membership.

O0 replays original strict literal approval. O1 asks the same local
model about every selected claim, including literal ones, checking
entity, relation, polarity, direction and units. Require yes. Neither
row text, private menu nor judgment is sent to another client. The
coordinator receives only guarded envelopes. Five responses, exact
case-folded joins, consistent typed values and two distinct sites are
mandatory. Replay two per link separately without any generation.

## Track A Architecture B v2

This prospective diagnostic version retains the local-generation design
and the v4 answer contract. Paths below are relative to `src/fedrag`
except for the CLI. The [offline amendment](TRACK_A_PREREGISTRATION.md#offline-diagnostic-amendment--26-december-2026)
grants no live execution.

| Stage | Production path and possible losses |
|---|---|
| Admission | `scripts/track_a.py` main (557), run (398), run_job (329) check identity, approval, limits and preflight. Each question reserves five calls before dispatch. |
| Corpus and routing | `track_a/data.py` label (56), prepare (128), allocate (259) validate annotations, select the split and assign pages. `track_a/study.py` sites (94) builds five stores with opaque local IDs. Every question goes to every site without labels. |
| Retrieval | `retrieval.py` chunks (92) uses 120 words, 24 overlap and exact deduplication. `study.py` fit_chunk (50) halves over-512-token pieces for the encoder. Boundaries can separate evidence. index_site (62) retains ten after Store.search (203) combines up to 20 FAISS dense and 20 matching BM25 candidates by fusion (105), summing reciprocal ranks with offset 60. |
| Context | `study.question` (331) calls `track_a/local.py` infer (200). `grounding.fit` (16) tests the five best chunks then shorter whole prefixes via apply-template and tokenize. It reserves 256 + 32 of 2048 tokens. No fit means no model call. The same handle/text pairs in rank order form the JSON user message. |
| Generation | `endpoint.request` (52) sends one temperature-zero chat completion with the v4 prompt, local handle enum and 256-token cap. Transport, truncation, wrong model, excessive usage or malformed envelope withhold a packet. `generation.completion_content` (76) requires a nonempty first message and stop termination. |
| Parsing | `track_a/arch_b.py` judge (296) rejects duplicate JSON keys, wrong ordering or types, altered strings and inconsistent evidence/claim states. A claim requires all three flags and exactly one source. A valid insufficient response with no claims is an explicit empty packet. Invalid JSON never becomes an abstention. |
| Limits | The inherited short string schema caps values at 160. _lengths and _limited (182–193) then require 1–80 characters and at most five each of whitespace fields, case-folded Unicode word tokens and ASCII alphanumeric groups. Hyphens and numeric separators can create several groups. Whitespace trimming that changes a value fails literal round-trip validation. |
| Attribution | `local.judge` (64) revalidates the output via `generation.validated_output` (51). It requires unique handles, display membership and equal stored document, text, index and model via Store.resolve (152). A mismatch withholds the packet. The outer guard status can include invalid citations. |
| Disclosure | `local.context` (44) and `privacy.EgressGuard.approve` (82) check release, handle ownership, redaction, complete source tokens in flattened key/value, protected sequences and compact overlap. Local replay refuses changed claims. The independent short check also requires nonzero word content and can emit disclosure_budget. A title exception requires a unique approved exact public title, cited phrase, nonsensitive value, a second guard pass over remaining sources and H4. |
| Verification | `grounding.verified` (46) receives the original query, guarded packet and shown rows filtered internally by cited handle. It uses `schema.words` (16), case-folded Unicode word runs. Every cited chunk needs all non-stop answer tokens, at least one such token overall and every digit-bearing query token. With no identifier it requires at least min(2, query content count) overlapping words. Sets discard order and punctuation. No contiguous span, alias expansion, date conversion or semantic entailment is required by H4. |
| Voting | Only valid `clean-claims.v1` envelopes enter `study.decide_all` (150). Five packets are required. `coordination.decide` (20) checks addressing, roster and provenance, grouping by case-folded word sequences. `aggregation.required_votes` and aggregate enforce strict two-site support with conflict veto, majority among nonempty voters with minimum two, or four of five for supermajority. The modal exact surface wins with lowest-site tie breaking. |
| Scoring | `study.measure` (173) reads labels only after all policies decide. `benchmark.answer_metrics` (133) compares against accepted alternatives. `track_a/metrics.py` per_job (20) and analyze (221) retain planned denominators. Invalid routes reduce completion. Valid abstentions may reduce coverage. |
| Persistence | CLI save calls `track_a/receipt.py` export (122) and validate (36) before atomic replacement. `report.client_rows` (132) and render (163) write final tables. read (187) validates digests, manifest, identity, route diagnostics, client and policy recounts and recomputed decision. The CLI checks the current specification and cohort. |

### Optional observations

Only an explicitly approved v2 development request may set
`approve_diagnostics=true`. The setting enters candidate identity.
The default is false. `RouteTrace` records only bounded local metadata.
`trace_finish` distinguishes termination from envelope validity.
`trace_decoded_claim` is nullable before schema validation. Parsed
`proposed` and `structured` remain separate. Counts saturate at 81
characters or six tokens, groups or whitespace fields. Citation state,
one-based cited rank, title flags and allowlisted H4 predicate failures
come from the local release path. Zero rank means absent or unchecked.

After voting, `trace_reference_rank` locates the first normalized reference
on an annotated-page chunk in the retained fused ten. Compare with
`min(trace_retrieved, 5)` and `provided` to separate selection and packing.
`trace_vote_support` and `trace_vote_pages` count each released vote's
group and distinct canonical pages. Group keys, handles, raw values and
answer hashes never enter the trace. The coordinator receives no trace.
Receipt validation rejects unexpected fields, bad types, impossible ranks,
missing H4 outcomes and inconsistent trace presence.

`available` means the site holds the annotated page. `rr` is its first
reciprocal rank through ten. `rr_owner` means a positive reciprocal rank.
`shown` means the page reached the selected prefix. `shown_support` adds
a reference match on that page. `ownership` means local validation passed,
including vacuously for an empty list. `span_support` checks a contiguous
normalized proposal in cited text. `span_shown` mirrors that flag and
defaults false if unchecked. `raw_response` marks an envelope reaching
content extraction. `explicit_empty` marks a validated empty response.
