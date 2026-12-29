# Track A · Citation-first local generation

28 December 2026 · Option D engineering design only. No execution authority.

## Predeclared contrast

Keep measured v4 fixed at the [published checkpoint](https://github.com/RushikeshMasalkar/fedrag-system/tree/a0782a1c682da679ddf1b911c046ce03c4ef2cff).
The [rejected ordering](TRACK_A_EVIDENCE_SELECTION.md) remains
**OPTION_B_REJECTED**. Do not reorder evidence or combine P1 or P3 with
this test. All seven prior authorizations are consumed.

For fixed question, prefix and response history through the answer key,
let X denote that context, V the value and S the single position label.
Conditional on proposing a claim, the intended factorizations are

```text
v4                  p(V | X) p(S | X,V)
citation-first.v1   p(S | X) p(V | X,S)
```

The hypothesis is that committing to a label first reduces value–citation
disagreement. These are possible decoding paths. A factorization alone
implies no improvement. The same model can still ignore the cited row.

Change only the order of members of
`$defs.DirectAnswerV4Claim.properties` from `key, value, sources` to
`key, sources, value`. Even the `required` array stays in v4 order. Outer
keys remain `evidence_status, support_check, claims` and flags remain
`subject_exact, relation_explicit, single_passage_only`. Keep the exact
v4 prompt, original ranked prefix, positional enum, fitting, model,
backend, decoding, limits, support checks, privacy, H4, voting and call
accounting. No prompt hint, retry, substitution or repair. Strictly
validate each arm's raw order before interpreting a claim.

Plan 40 fixed invented cases, eight families of five, two arms, one
request per arm. Freeze question, ordered texts, passage annotations,
arm schedule and scoring before any future execution. No inference in
this investigation.

## Current disposition

The [subsequent model-free check](TRACK_A_SERVER_GRAMMAR.md) passed.
The [v1 authorization](TRACK_A_CITATION_BEHAVIOR.md#single-use-authorization)
and [V2 authorization](TRACK_A_CITATION_BEHAVIOR.md#infrastructure-v2-authorization)
were consumed at setup with zero generations. The separate
[Infrastructure V3 authorization](TRACK_A_CITATION_BEHAVIOR.md#infrastructure-v3-authorization)
is unused and awaits manual execution. The original design and review
below retain their historical approval language and frozen criteria.

## Engineering finding at design time

**CITATION_FIRST_BACKEND_UNVERIFIED.** The client transmits a different
schema order and can strictly accept the corresponding claim. Whether
the pinned server forces that change during sampling remains open.
The contrast above was recorded before implementation. Its SHA-256
through the line ending “this investigation.” including its final newline is
`55d7c4be7fcfe39a60ed541fa9f524c8c9be0cde4d31ea4cb745a2287d91a95f`.

### What the client actually does

| Layer | Finding |
|---|---|
| Python construction | [Claim](../../src/fedrag/schema.py) declares key, value and sources. [Architecture B](../../src/fedrag/track_a/arch_b.py) narrows the citation list to one. Insertion order is observable, while dictionary equality ignores it. |
| Pydantic schema | Runtime inspection of `arch_b.model_schema(n)` for n = 1…5 confirms the control order. The alias override replaces only the item schema with the fitted P1…Pn string enum. The generic [generation schema](../../src/fedrag/generation.py) is a different path. |
| Fitting and transport | [local.infer](../../src/fedrag/track_a/local.py) fits before schema construction. It passes `response_format.json_schema.schema` via [endpoint.request](../../src/fedrag/endpoint.py) to HTTPX. Captured POST bodies retain the desired property order. Request messages and template/tokenize calls were byte-identical in each scripted pair. |
| Grammar generation | Neither the client nor JSON object validity forces a grammar to follow insertion order. A server could sort keys, traverse `required`, normalize references, render a schema into context, accept several permutations or ignore the constraint. No exact pinned conversion path was available to test. |
| Autoregressive generation | With a forcing grammar, the first field's tokens would precede the second field's tokens. A final JSON string alone cannot establish the allowed alternatives, token history or the model's internal decision sequence. |
| Validation | `completion_content` requires a stopped nonempty text response. V4 decodes with duplicate detection, checks local alias ownership and checks ordered keys in `_validate` before strict Pydantic validation and a literal round trip. This rejects wrong order after generation. Sorted checkpoint objects cannot recover raw response order. |

Serialized examples for the same invented claim follow in control then
treatment order. The outer envelope and empty response are identical.

```json
{"key":"answer","value":"Mira Vale","sources":["P4"]}
```

```json
{"key":"answer","sources":["P4"],"value":"Mira Vale"}
```

**Identity pitfall.** Each compact, unsorted JSON array of the five
model-facing schemas is 5,956 bytes. Its SHA-256 differs by arm.

| Identity | SHA-256 |
|---|---|
| V4 ordered schemas | `9a5976ed017b225d99a18519b42e9fb9a2c67c8cde58f1942a07a4cf393aa015` |
| Citation-first ordered schemas | `f88276464526ed71c753ee83684281ad14255b940b4686b5922d6ccbfa67c79a` |
| Either array with v4 [sorted sealing](../../src/fedrag/track_a/__init__.py) | `4ba6057ae6257d2357a0dd256daab811e2d8946a0f6841f61a71bb86d61f3f31` |

The sorting negative control erases the contrast. This is observed in
fingerprinting only. HTTPX transmits unsorted bytes. A future experiment
must bind arm identity to the ordered bytes and parser revision separately.
Do not identify the treatment as the measured v4 runtime.

### Backend boundary and minimum verification

[Backend configuration](../../src/fedrag/kaggle.py) pins llama.cpp
`b13435` at `0c93da0d76cbbb62489684e048407cfeff73bd31`. It supports a
digest-checked release or a commit-checked source build, and checks the
cached executable and libraries. The server uses CUDA0, one slot, a
2,048-token context, Jinja, reasoning off, thinking disabled and prompt
caching disabled. [Historical comparisons](TRACK_A_RESULTS.md#v4-p2-pilot-closeout)
establish matched runtime identities and accepted v4 responses. They do
not contain a treatment grammar or pre-serialization token stream.

The local search found no matched compiler, server source or generated
grammar. The b13435 cache-test executables are [four-byte stand-ins](../../tests/test_kaggle.py).
Installed desktop builds are different artifacts. No server was started.
There is no evidence here that the pinned backend either preserves or
neutralizes the change.

**Admission gate for any future proposal.** First obtain a reviewable
artifact for the exact build. Trace the HTTP parser through schema
conversion, reference expansion, template construction and active sampler.
For both captured requests inspect the actual compiled constraints,
including equivalent cached paths. In an offline grammar harness require
each arm to accept its own nonempty example, reject the opposite order,
accept the same valid empty, and preserve the label enum for every
prefix length. At the first differing field verify only the intended key
can follow, allowing whitespace. Compare rendered prompt tokens too.
A direct converter that bypasses server preprocessing is insufficient.
If constraints coincide, a claim can take either order, prompts differ
or evidence is unavailable, halt before study calls. No prompt workaround.

Only with separate approval, confirm on the matched server with one
nonempty synthetic response per arm that sampled tokens before any
response reserialization follow the respective forced order. Use one
fixed out-of-study probe with the existing [invented beacon](../../tests/test_track_a_citation_choice.py)
question and the single supporting row at P1. Check structural order
and binding, without choosing a favorable answer or repeating empties.
If inspection cannot distinguish sampled order from rewritten output,
or either probe abstains or fails, stop. Do not export token traces.

## Test-only implementation

[Adapter](../../tests/citation_first.py) constructs a fresh schema from
v4 and changes one property mapping. It accepts original response text
only. Duplicate detection runs at every nesting level. Outer, support
and claim keys must be exact and ordered. Strict types, cardinality,
literal equality, evidence status, flags and the actual fitted enum are
checked before remapping. Only decoded member order changes. For a valid
claim c the internal object is the projection of those same three members
in control order. Its inverse recovers c, including the source array.
JSON escaping or whitespace around structural delimiters need not round
trip byte for byte.

[Tests](../../tests/test_track_a_citation_first.py) inject the schema and
decoder inside scoped mocks only. Original v4 binding resolves the same
position against the current store and fitted prefix. The 1–160 character
wire domain remains distinct from the unchanged 80-character and five
word, whitespace-field and alphanumeric-group limits. A budget exit stays
a budget exit. An ill-formed claim never becomes an abstention. The
adapter may reject malformed fields earlier than v4, so partial diagnostic
metadata for invalid responses need not coincide.

The tests cover literal Unicode and escaping, all fitted labels, all eight
empty flag combinations, duplicate and missing members, wrong orders,
invalid labels, stale and foreign rows, multiple claims, budgets, private
and sensitive titles, identifier, overlap and missing-value failures.
One wrong value drawn from the correct row passes the lexical screen.
Two identical wrong votes from the same page can still agree. One vote
falls short and conflicting votes still conflict. There is no second
request, search for alternative evidence, resampling or post-hoc repair.

### Offline results

Across 36 paired scripted route requests, all 36 retained the same
proposal, bound packet or rejection, existing trace and statistics apart
from elapsed time. The four five-site comparisons preserved their strict
decisions. These are regression checks with fixed outputs, providing no
prediction or latency evidence.

The frozen runner passed 57 new tests and 206 including the existing
Architecture B, alias and citation-choice regressions. A Git checkout
without private materials passed 696 tests with three dependency warnings.
The registered private receipt recount was the only skip. Ruff passed.
Mypy passed on 123 files and separately with untyped bodies checked in
the three new files. The offline v4 plan reproduced the unchanged identities.

| V4 control | SHA-256 |
|---|---|
| Source | `429cd869df14b8b294439250373e0a9b8a2f91ae4a12a0792f505a904aecb5ba` |
| Specification | `295a94007865b68520f2a13a7c574d69e23e435f8eb3564d060100536adf004c` |

Reproduce the focused checks with
`bash run run --offline --frozen --no-sync pytest -q tests/test_track_a_citation_first.py`.

## Frozen prospective design · unapproved

The [case generator and scorer](../../tests/citation_first_cases.py) and
this specification are fixed at the publication commit. Any change
requires a new reviewed design before execution. No experimental runner
or live switch is provided.

| Frozen input | SHA-256 |
|---|---|
| Adapter file | `98b4284c427c22597e965bdcb0c562910aa2333d17367eea37330c89f7f3d1f7` |
| Generator and scoring file | `c7576ed5e3fce0a42e1f784e5fe44c3be860fcf014b3ee50f1768fe617183287` |
| All cases, annotations and schedule via `fixture_digest()` | `98269bc600a5f9c924f3639c87c9e69b22883e5b667593f0e191c31f7aae2cae` |

### Population, pairing and costs

There are 40 unique questions and 200 invented passage slots. Six
five-case families cover nearby subjects, numeric codes, complete dates,
decimal quantities with units, paraphrases and two acceptable official
names. Each answerable question has exactly one independently sufficient
passage. Its position spans P1–P5 once per family, six times per position.
The lookout denotes the observation tower in the invented world. The
last ten require abstention, covering three missing relations, two split
facts, three unresolved conflicts and two ambiguous subjects. Distractors
include echoes, alternate relations, repeated names and answer strings
on irrelevant rows. No historical question content or retrieval replay.

Use generator order, zero-based family f then variant v. Run adjacent
independent requests, control first for even f + v and treatment first
otherwise. This gives 20 pairs in each order and three per order per
supporting position. No RNG, conversation carryover, cross-arm feedback
or outcome-dependent changes. Send only `inputs()` through a separate
local store with five rows in supplied order, unique neutral nonpublic
document titles and v4 settings. Keep annotations and answer lists in
the scorer, inaccessible to request construction. Hold the same store
and raw ranking fixed across each pair. Use the unchanged whole-prefix
fit with 256 completion tokens and 32 safety tokens reserved. Require
all five rows and matching labels, input token IDs and settings.
Use the pinned Qwen3-8B Q4_K_M weights and server flags, temperature
zero, one slot, no new sampler overrides or seed field. Temperature
zero does not establish reproducibility on different hardware.

| Proposed phase | Maximum generation calls | Cost boundary |
|---|---:|---|
| Setup, identity, grammar and template checks | 0 | Verify build, libraries, weights, client, schedule and all ordered schema digests. Count template/tokenizer traffic separately. |
| Existing synthetic preflight | 6 | One [smoke](../../scripts/check_fedrag_kaggle.py) and five [parcel regression](../../scripts/phase3l.py) requests. All must pass. |
| Sampling admission | 2 | One control and one treatment probe outside the 40 pairs. |
| Paired study | 80 | Exactly 40 × 2 single local requests. No five-site multiplier. |
| Total ceiling | **88** | One proposed private T4 allocation, at most 3,600 seconds including setup and shutdown. |

These are proposed caps, with zero currently authorized calls. They
require a separate reviewed synthetic harness and explicit approval
covering all phases. The prior development launcher is unsuitable because
it loads benchmark data. No real dataset, benchmark pilot, extra response
logging or changes to voting are needed. Record phase times separately.

### Scoring before release filtering

Freeze decisions for both arms before joining annotations. Score every
strictly parsed proposal using its original fitted label and unmodified
literal value even if a later budget, guard or H4 check blocks release.
Keep explicit valid empties and unparseable outputs distinct. No vote
aggregation enters this single-client comparison. For each arm report
these three primary counts over all 40 scheduled scenarios.

1. **Correct with supporting citation.** Exact case-sensitive decoded
   value in the accepted set and in the cited row's annotated support
   set. Both literal official names qualify in the aliases family. No
   union across rows or favorable choice of reference after the fact.
2. **Missing-value citation.** The cited row fails the existing
   [value predicate](../../src/fedrag/track_a/candidate_b.py), including
   combined reasons containing `value_missing`. Apply it analytically
   even for blocked proposals. This differs from the production H4
   decision, contiguous span absence and the separate no-content reason.
3. **Unsupported proposal.** Any valid nonempty proposal lacking the
   joint condition in item 1. Include wrong values, right values on
   irrelevant rows, and every claim on a mandatory abstention case.
   A conflict can make an individually plausible quotation unusable.

Invalid responses and empties contribute zero to all three numerators.
Report schema failures and empties alongside those rates. Also report
all three over valid nonempty proposals, with zero denominators undefined.
For the subset proposing in both arms, count unsupported-to-supported
and reverse transitions. Separately tally proposal-to-empty, empty-to-
proposal and invalid transitions. A decline in errors due only to
abstention cannot establish better citation precision.

Secondary measures are exact answer match ignoring citation per 40 and
per 30 answerable, correct explicit abstentions per 10, incorrect
abstentions per 30, proposal and released answer coverage per 40, schema
failures per 40, ordinary H4 passes per checked claim with unchecked
counts, guard rejection per 40 with permission denial and secondary
title verification separated, and cited positions P1–P5 among proposals.
Record completion tokens and generation latency from usage and the
monotonic request interval. Give arm medians, paired median differences
and missing counts. No imputation.

For each binary measure report both positive, control only, treatment
only and both negative. A treatment-only success or a control-only
error is a win. The reverse is a loss. Sum concordant cells for unchanged.
Report paired results by family, support position and first arm. For
resource measures count lower, higher and equal among complete pairs.
Interpret descriptively because five variants share a construction.
No behavioral wins, losses or ties have been observed yet.

### Prespecified stop and decision rules

Reserve each call before dispatch and reconcile counts immediately.
Stop at a cap, setup or admission failure, changed settings, unequal
inputs, opposite-order output, compromised binding, disclosure incident,
uncertain request, transport interruption or failed integrity check.
Ordinary claim rejection or schema failure unrelated to an order breach
is scored without replacement. Record partial counts, unpaired cases
and unused reservations separately. No retry, resume, interim efficacy
stop, extension or positive decision on partial data.

Only a complete, valid comparison with zero privacy violations, no
additional schema or budget failures or guard rejections, and **all**
of the following warrants a later design review.

- At least three net additional correct supported proposals and gains
  in at least two answerable families.
- At least one fewer missing-value event and one fewer unsupported
  proposal, with neither conditional error rate increasing.
- No drop in proposal coverage on answerable cases or correct abstentions
  on unanswerable cases. Require a positive net gain in supported
  citations among pairs proposing under both contracts.

These conservative engineering thresholds are planning choices, without
a power or significance claim. A floor of zero control missing-value
events leaves the mechanism unresolved. Reject a neutralized contract
or a net loss of supported answers. Otherwise classify mixed or insufficient
evidence as inconclusive. No outcome authorizes a benchmark experiment.

## Historical reach and limits

[V4 strict A2](TRACK_A_RESULTS.md#v4-p2-pilot-closeout) remains at 8/20
EM and 16/20 completion, coverage 11/20 and selective EM 8/11. Owner
Recall@5 was 40/40 with zero budget failures, five ordinary H4 rejections
and three guard statuses. The development gates remain ≥9/20 and ≥19/20.
An invented local pairing cannot satisfy them.

| Recurring failure | Necessary condition for help | Remaining obstacle |
|---|---|---|
| Q6 | Both sites choose identifier-complete evidence and generate the supported value from it. | The two public-title replays failed secondary identifier verification. Neither local proposal matched a reference. Field order cannot change permission or identifiers in the text. |
| Q7 | Both choose passages satisfying question overlap and retain the correct value. | Both P3 proposals already matched locally and had the span. Merely copying the same value from P3 leaves overlap failure. |
| Q8 | Site 2 needs overlap and appropriate support. Site 3 would need independently releasable evidence and value. | Neither proposal matched locally. An unresolved protected title remains blocked even if cited first. |
| Q11 | Both select a genuinely supporting row and preserve its complete literal value. | Both cited P3 with local EM but missing cited value. P4 already had a reference match. This neither proves support for that proposal nor forces selection of P4. |

Existing receipts cannot establish viable alternatives or future
generation. A label can be wrong and a later value can still come from
another row. Absent facts remain absent. If guaranteed provenance becomes
necessary, future source-bound extraction or a validated passage and
span representation could enforce literal membership. Neither guarantees
the correct relation or disclosure permission. Neither is implemented.

Logical clients share a process, scorer and generator. Timing and
information access still matter. No process or physical federation,
privacy guarantee or additional real diagnostic export follows.

**Decision at design time.** Keep the behavioral study on hold and require
an exact-build, model-free grammar verification review first.
