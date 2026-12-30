# System architecture

[System overview](../README.md#system-architecture) · [Evaluation](evaluation.md) · [Implementation](../src/fedrag/track_a/)

FedRAG studies **federated retrieval**. Each logical client searches a retrieval
silo with its own document store and indexes. A coordinator combines claims
without merging the indexes. The measured Track A implementation uses fixed
weights throughout. Five client roles, the coordinator, the trusted evaluator
and one shared inference service run on one host.

## Query lifecycle

[Preparation](../src/fedrag/track_a/study.py) builds per-site rankings in
advance. The sequence shows how the harness uses them for one question.
The coordinator and client roles are function calls in this simulation.
The backend is a shared local service.

```mermaid
---
config:
  sequence:
    width: 126
    actorMargin: 28
    mirrorActors: false
---
sequenceDiagram
    actor U as Query source
    participant C as Coordinator
    participant S as Logical client
    participant G as Shared Qwen
    participant E as Trusted evaluator
    U->>C: Question
    loop Clients 0 through 4 in order
        C->>S: Question and query ID
        S->>S: Fit local prefix
        opt Prefix fits
            S->>G: Question and prefix
            G-->>S: JSON claim or empty
            S->>S: Validate JSON and any citation
            S->>S: Screen disclosure
            opt Claim
                S->>S: Apply lexical H4
            end
        end
        alt Approved answer
            S-->>C: Claim and handle
        else Explicit abstention
            S-->>C: Empty packet
        else Route failed
            Note over C,S: No packet for this route
        end
    end
    alt All five
        C->>C: Check quorum and veto
        Note over C: Answer or abstain
    else Missing packet
        Note over C: Incomplete
    end
    C->>E: Fixed outcomes
    E->>E: Read labels and score
    Note over E: Sanitized receipt
```

The query source represents the development question list. The study records outcomes offline.
In [`question`](../src/fedrag/track_a/study.py), `decide_all` runs before
`label(j)`. This order separates scoring from prediction inside trusted
code. It does not isolate memory from an untrusted host.

## Evidence and retrieval

The [evaluation guide](evaluation.md#population-and-allocation) defines
the two layouts. The pinned Natural Questions revision is
`e8103d566bef4154c2c12b17c6095ec5275840cc` from
`google-research-datasets/natural_questions`.

[Local indexing](../src/fedrag/track_a/study.py) uses random per-site
identifiers, 120-word chunks, stride 96, and further splits to fit the
encoder's 512-token limit. Frozen BAAI/bge-small-en-v1.5 at
`5c38ec7c405ec4b44b94cc5a9bb96e735b38267a` yields 384-dimensional
normalized CLS vectors. [Retrieval](../src/fedrag/retrieval.py)
combines up to 20 FAISS inner-product and 20 BM25 results by reciprocal
rank fusion. Each list contributes 1 / (60 + one-based rank) for a
retrieved chunk. The client retains up to ten for audit and takes the top five,
removing whole trailing chunks until the rendered prompt fits 1,760 tokens.

## Generation, verification and release

The [V4 client](../src/fedrag/track_a/local.py) uses Qwen3-8B Q4_K_M
at `07ebe812301319d9947477e3a94ab8aa587bb3af` with pinned llama.cpp,
one slot, temperature zero, thinking disabled, 2,048 context, 256
completion tokens and 32 margin. The shared service sees that site's
question and displayed evidence. No other site's evidence enters the
request. References are reserved for scoring.

[Architecture B](../src/fedrag/track_a/arch_b.py) requires ordered
status, subject/relation/single-passage checks and zero or one claim.
V4 emits key, value and a singleton sources array. P1–Pn map to the
current local prefix. The client checks handle uniqueness and resolves each citation against
the local document, text, index and model. The limits are 80 characters,
five word tokens, five whitespace words and five ASCII groups.

The [guard](../src/fedrag/privacy.py) checks allowed disclosure,
source overlap, redaction, ownership and budgets. A narrowly eligible
unique public nonsensitive title may receive a second local check only
with a cited normalized span and H4. Other protected titles and bodies remain blocked.
[H4](../src/fedrag/grounding.py) requires nonempty answer content and
the cited presence of its words plus all question identifiers. Without
identifiers it checks overlap with up to two question content words.
These are lexical requirements. Word presence cannot establish the
subject, direction, absence of contradiction or entailment.

Evidence is the local text available for a claim. A citation is a pointer
into that evidence. The client converts a displayed position to a local
handle before release. The [final V5 contract](../experiments/v5/literal.py)
also required a unique eligible literal in the selected passage. A failed
match could neither borrow another passage nor produce an empty packet.

## Aggregation

All five addressed envelopes must be present. A genuine empty is valid.
Any failed route leaves the question incomplete. [Strict aggregation](../src/fedrag/coordination.py)
requires two distinct agreeing sites and vetoes any competing normalized
value. The coordinator selects the most frequent approved spelling, breaking ties by lowest site ID.
Majority and supermajority are secondary replays of the same packets.

The following invented responses use one column per client. An empty
packet is an explicit abstention. A missing packet prevents every policy
from deciding, even when two sites already agree.

| Client 0 | Client 1 | Client 2 | Client 3 | Client 4 | Strict outcome |
|---|---|---|---|---|---|
| Oslo | Oslo | Empty | Empty | Empty | Answer **Oslo** |
| Oslo | Empty | Empty | Empty | Empty | Abstain · insufficient support |
| Oslo | Oslo | Lima | Empty | Empty | Abstain · conflict veto |
| Empty | Empty | Empty | Empty | Empty | Abstain · no votes |
| Oslo | Oslo | Empty | Empty | Missing | Incomplete · no decision |

For a spelling tie between `Oslo` at site 0 and `OSLO` at site 1,
[the study harness](../src/fedrag/track_a/study.py) returns `Oslo`.
Both support the same normalized answer.

## Other execution paths

The [earlier framework](design-history.md) also implements separate FastAPI
client and coordinator applications, optional reranking and synthesis,
and [Flower training](federated-training.md). In that design ingestion and
citation resolution are local administrative operations. A client owns its
SQLite store, caches, training examples and references. The coordinator
sees typed packets with opaque references. Synthesis accepts those packets
only. The training path distributes encoder checkpoints, combines
example-weighted updates and rebuilds each local index. Offline evaluation
can inspect labels and local rankings. A deployment would require independent
process, network and filesystem boundaries, including keeping client
directories inaccessible to the coordinator. Track A used neither training
nor synthesis. [Historical variants](research/archive/architecture-history.md) have separate
contracts and evidence requirements.

## Implementation map

| Follow a question | Source |
|---|---|
| Allocate pages and build each local index | [Assignment](../src/fedrag/track_a/data.py) · [Study harness](../src/fedrag/track_a/study.py) · [Store](../src/fedrag/retrieval.py) |
| Fit passages and decode a response | [Client](../src/fedrag/track_a/local.py) · [V4 contract](../src/fedrag/track_a/arch_b.py) · [V5 adapter](../experiments/v5/literal.py) |
| Check disclosure and word support | [EgressGuard](../src/fedrag/privacy.py) · [Fitting and H4](../src/fedrag/grounding.py) |
| Inspect the decision and its record | [Coordinator](../src/fedrag/coordination.py) · [Metrics](../src/fedrag/track_a/metrics.py) · [Receipt verification](../src/fedrag/track_a/receipt.py) |
