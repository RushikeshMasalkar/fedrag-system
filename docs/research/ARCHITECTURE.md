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
