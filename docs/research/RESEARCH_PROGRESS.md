# FedRAG research progress

**Track A closed on 30 December 2026.** Implementation is complete.
[Final V5 results](TRACK_A_V5_CLOSEOUT.md) failed development acceptance.
Architecture optimization is closed for this cycle. V4 is the historical
experimental comparator. Track A has no approved scientific freeze and
formal evaluation is outstanding. The earlier [I6 candidate](BASELINE_CONFIGURATION.md)
belongs to a separate study.

| Stage and question | Change and workload | Observation, status and limit |
|---|---|---|
| [Setup](../ENVIRONMENT_SETUP.md) · Can the architecture run locally? | Python 3.11 lock and synthetic clients | Offline integration established, logical isolation only |
| [Local retrieval](../VALIDATION_STATUS.md) · Can BGE run on CPU? | Frozen small encoder and synthetic indexes | Live retrieval passed, ranking quality remains open |
| [Standalone generation](../VALIDATION_STATUS.md) · Can Qwen return structured answers? | One endpoint, three completions | Live checks finished, limited memory |
| [Windows integration](../VALIDATION_STATUS.md) · Can five clients generate sequentially? | Two staged five-client trials | Both retrieved, RAM guard blocked generation |
| [Kaggle migration](../results/KAGGLE_FIVE_CLIENT_PILOT.md) · Can a shared CUDA service finish? | T4, one parcel query | Live 5/5 valid packets and 1/1 correct answer, minimal scope |
| [Full development](FULL_DEVELOPMENT_PROTOCOL.md) · Does I6 tolerate conflicts? | 16-instance pilot | 119 of 128 completed, overlapping data |

## Cross-phase evidence

All live studies below use five clients, BGE-small and Qwen3-8B Q4_K_M.
[Registry rows](EXPERIMENT_REGISTRY.md) identify runs, commits, dataset
hashes and archives. Completion counts arm-question pairs. The results
have different eligibility and cannot be ranked as a single trend.

| Study and question | Synthetic workload and change | Completion and calls | Observation and limitation |
|---|---|---|---|
| [3F](FINDINGS.md) · Is retrieval sufficient? | 16 development, V1 k=1 | 16/16, 78 calls | Unsupported claims despite retrieval, one configuration |
| [3G](../ABLATION_PROTOCOL.md) · Does depth help? | 16 development, V1/V2 k=1/3/5 | 57/64, 312 calls | S14 hits 0/5 to 5/5, incomplete generation |
| [3H](PHASE3H_RESULTS.md) · Which screen preserves claims? | Five diagnostic, V1/V2 and H4/H5 | 19/30, 75 calls | H4 preserved 8/8 on three shared cases |
| [3I](PHASE3I_RESULTS.md) · Can minimal answers reduce disclosure? | Same five, V1–V3 and three screens | 32/40, 75 calls | V3 rejected 0/25. I6 retained 19/19 supported claims. Selected cases lack designed conflicts. |

[Decision history](DECISION_LOG.md) records why I6 supersedes I2 for
development. Real benchmark results remain pending.

[Full 3I](FULL_DEVELOPMENT_RESULTS.md) used 234 calls across eight arms.
I6 retained 54/54 supported claims, with 10/15 factual EM and 16/16 strict
compliance. [Phase 3J](PHASE3J_RESULTS.md) tested fresh synthetic instances on
shared templates. Overall 318/320 completed in 780 original calls.
J2 completed 80/80 with 80/80 strict compliance, 50/75 factual EM,
50/80 coverage and five unsupported S15 local votes below quorum.

### 2026-12-19 · Clean pilot v1

The [implementation audit](IMPLEMENTATION_AUDIT.md) separates generic,
staged and frozen execution. A [new pilot](CLEAN_PILOT.md) connects
trained snapshots to local retrieval, explicit egress and QA scoring.
Validation uses fixtures.

### 2026-12-21 · Phase 3K

[Matched retrieval protocol](PHASE3K_PROTOCOL.md) registered before execution.
The source preview supports a bounded prefix with no monitor questions.
[Verified Kaggle results](PHASE3K_RESULTS.md) show identical retrieval measures in both arms, with 7/10 distributed questions.

### Phase 3L · 21 December 2026

[End-to-end development protocol](PHASE3L_PROTOCOL.md) and
[Kaggle workflow](PHASE3L_KAGGLE.md) prepared. Offline tests exercise
local generation, verification, policy replay and partial reporting.
Real answer quality, evidence sufficiency and costs are pending.

### Phase 3L receipt · 21 December 2026

[Partial run registered](PHASE3L_RESULTS.md). Six of ten questions per arm
were scorable after guard failures. Strict EM was zero on those six.
The separate failed attempt did not contribute observations.

### Phase 3M · 21 December 2026

[Public comparison](PHASE3M_PROTOCOL.md) specified for the same ten
development questions, 60 original study calls at most. Separate
strict outcomes, descriptive policy replays and public responses.
Live measurements pending.

### Phase 3M receipt · 22 December 2026

[Registered partial measurements](PHASE3M_RESULTS.md). All ten questions
recorded, six jointly scorable, strict EM 0/6 with and without H4. Eight
original title blocks. The public comparison remains descriptive.

### Phase 3N · 22 December 2026

[Registered comparison](PHASE3N_PROTOCOL.md) of a fresh strict H4 reference
and a separate two-link protocol. N1 requires distinct sites, allows one
client per link, and replays two per link without extra calls. The 116-call
ceiling includes checks. Live performance and feasibility are pending.

### Phase 3O · 22 December 2026

Verified and registered [four separate 3N receipts](PHASE3N_RESULTS.md).
[Matched verification protocol](PHASE3O_PROTOCOL.md) and
[private runbook](PHASE3O_KAGGLE.md). [Partial 3O receipt](PHASE3O_RESULTS.md).

### Phase 3P · Evidence-constrained row selection

[Protocol and private runbook](PHASE3P_PROTOCOL.md). [Verified partial result](PHASE3P_RESULTS.md). One correct comparison, nine incomplete.

### Clean final workflow

[Supervisor summary, protocol, execution and offline import](CLEAN_FINAL.md).
One notebook, development first and conditional disjoint confirmation.
Live results pending. No reliability claim.

### 2026-12-25 · Architecture B acquisition attempt

[The separately authorized attempt](NEXT_SESSION.md) stopped during asset
acquisition after setup, before the main experiment. No measurements or
receipt resulted. Record it as infrastructure-blocked, not as a measured
development failure; no retry is authorized.

### 2026-12-25 · NQ diagnostic URL correction

Metadata verifies the frozen repository, revision, training-shard path,
size and LFS checksum; the repository is public and ungated. The initial
401 was from a diagnostic URL missing `/datasets/`; the correct dataset
route returns HTTP 200 and the pinned size on HEAD. The acquisition already
sets `repo_type="dataset"`. The original cell-5 cause remains unknown; the
one-time authorization was closed at the time of this entry.

### 2026-12-25 · One-time retry authorized

Explicit human approval on 25 December authorized exactly one new, bounded
Architecture B development attempt under the amendment in
`TRACK_A_PREREGISTRATION.md`. The earlier acquisition-blocked attempt
remains a separate closed record. The amendment preserved frozen data,
architecture, model identities, thresholds, privacy gates and false
notebook approval defaults.

### 2026-12-26 · Second Architecture B infrastructure block

The one authorized retry stopped before acquisition. Cell 5 passed both
download checks but sent `development_ok=false`. The notebook fix passed
[offline replay](RESEARCH_LOG.md#2026-12-26--architecture-b-retry-blocked-before-acquisition).
Neither attempt produced measurements. Candidate B's measured
`DEVELOPMENT_FAIL` stands separately. Both prior authorizations are consumed.

### 2026-12-26 · Corrected Architecture B pilot authorized

The [new amendment](TRACK_A_PREREGISTRATION.md#corrected-architecture-b-pilot)
authorized one development attempt after the approval-order fix in
`839131f`. The acceptance criteria and privacy
gates remain unchanged. Neither earlier attempt is reopened.

### 2026-12-26 · Corrected Architecture B pilot interrupted

The [third attempt](TRACK_A_RESULTS.md#interrupted-architecture-b-pilot)
passed Cells 2–6 and stopped in Cell 7. The nonfinal receipt records 6
checks, 10 study calls and at most 5 uncertain, with 185 unused. The
paired screen remains incomplete. The [offline repair](RESEARCH_LOG.md#architecture-b-cell-7-interruption)
covers checkpoint metrics and verification. All three prior authorizations are consumed.

### 2026-12-26 · Fresh repaired Architecture B pilot authorized

The [prospective amendment](TRACK_A_PREREGISTRATION.md#fresh-repaired-architecture-b-pilot)
authorized one fresh development experiment on `bd149bf`. The three
earlier records and their call accounting remain separate.

### 2026-12-26 · Architectures A and B closed

The [verified Architecture B pilot](TRACK_A_RESULTS.md#final-architecture-b-closeout)
returned `DEVELOPMENT_FAIL`. A2 strict delivered 7/20 correct with 14/20
complete, below the required 9/20 and 19/20. Owner Recall@5 was 40/40
and non-owner proposals met the diagnostic target at 1/60. Seven of 11
locally correct pairs survived disclosure and H4. The first paired result
ends development under the amendment. The Track A baseline remains unfrozen.

### 2026-12-26 · Offline diagnostics ready for review

[Architecture B v2](RESEARCH_LOG.md#architecture-b-v2-offline-checkpoint)
corrects reporting, adds optional bounded traces and preserves the v1
decision. All 534 offline tests passed. The [failure analysis](TRACK_A_RESULTS.md#offline-failure-analysis--26-december-2026)
separates displayed reference matches from proposal support. No new
live measurement, execution approval or Track A freeze followed.

### 2026-12-26 · Architecture B diagnostic integrity repair

[Version 2.1](RESEARCH_LOG.md#architecture-b-v21-readiness-checkpoint)
rejects inconsistent diagnostics and mismatched verification modes.
Anonymous ordinals now distinguish equally sized vote groups within a
question. Matched OFF and ON synthetic pilots produced identical decisions.
All 558 offline tests passed, including 74 focused tests. The
[proposed diagnostic pilot](TRACK_A_PREREGISTRATION.md#full-diagnostic-pilot-amendment)
awaited approval at that checkpoint. All prior authorizations remain consumed.
The measured failure stands and the Track A baseline remains unfrozen.

### 2026-12-27 · Diagnostic pilot authorized

One fresh Architecture B v2.1 pilot was authorized with diagnostics ON.
The approval excluded retry, resume, tuning, formal evaluation and freeze.

### 2026-12-27 · Diagnostic failure and isolated reproducibility change

The [v2.1 closeout](TRACK_A_RESULTS.md#diagnostic-pilot-closeout) consumed
the fifth authorization. Strict A2 EM was 6/20 and completion 13/20.
The first result remains 7/20 and 14/20. The [v3 experiment](RESEARCH_LOG.md#request-reproducibility)
removed random request variation on matched synthetic stores. Its effect
on live outputs is unknown. At that checkpoint the baseline remained
unfrozen and no further experiment had been authorized.

### 2026-12-27 · One isolated v3 pilot authorized

The [new authorization](TRACK_A_PREREGISTRATION.md#isolated-citation-proposal)
covered one fresh development run of `passage-position.v1` with diagnostics
ON. The hypothesis concerned request reproducibility, citation choice
and generation consistency. The v2.1 failure stands. The reused cohort
cannot establish generalization.

### 2026-12-27 · V3 closeout and P2 feasibility

The [verified P0 pilot](TRACK_A_RESULTS.md#v3-p0-pilot-closeout) consumed
the authorization. Strict A2 retained six hits and gained Q4. Q0 became
a wrong answer. EM was 7/20 and completion 15/20, both below threshold.
The [P2 test prototype](RESEARCH_LOG.md#p2-citation-choice-feasibility)
preserves the measured control. It tests wiring and packing only.
No new execution is authorized and the baseline remains unfrozen.

### 2026-12-27 · P2 candidate pending review

The [v4 amendment](TRACK_A_PREREGISTRATION.md#pending-p2-only-proposal)
changes one citation sentence against measured v3. The [offline checks](RESEARCH_LOG.md#v4-citation-choice-validation)
matched all 60 synthetic prefix counts and found identical decisions
with fixed responses. At that checkpoint v4 had no result or authorization.
The baseline remained unfrozen.

### 2026-12-27 · One v4 P2 pilot authorized

The [seventh authorization](TRACK_A_PREREGISTRATION.md#authorized-v4-p2-pilot)
covers only `track-a.arch-b.v4` at `4cacb55` with diagnostics ON. The
measured v3 control and development thresholds remained fixed. At
authorization no v4 calls had been made. The baseline remained unfrozen.

### 2026-12-28 · V4 P2 consumed

The [verified v4 result](TRACK_A_RESULTS.md#v4-p2-pilot-closeout) failed
both criteria at 8/20 strict A2 EM and 16/20 completion. Q15 supplied
the extra correct answer. Q12 added one complete wrong agreement. Both
Q11 missing-value events persisted. All seven authorizations are closed.
The [synthetic study](RESEARCH_LOG.md#recurring-failure-diagnostic) found
no predicate mismatch. Historical alternative support remains unknown.

### 2026-12-28 · Diagnostic privacy review

The [offline comparison](TRACK_A_DIAGNOSTIC_REVIEW.md) separated
alternative lexical matches from distributed or absent support in
invented examples. Scripted decisions and receipt accounting agreed.
No historical alternatives were reconstructed. The review recommended a synthetic
evidence selection study with both owners assessed together.

### 2026-12-28 · Question-only ordering rejected

The [locked comparison](TRACK_A_EVIDENCE_SELECTION.md) improved the
fitted joint endpoint from 49 to 162 of 300 invented pairs. Five
families lost semantic support under every seed. In 45 of 54 lost
pairs lexical eligibility increased. Keep v4 unchanged. These are
availability counts with a mock tokenizer. No new release, runtime,
budget or authorization.

### 2026-12-28 · Citation-first engineering review

The [Option D design](TRACK_A_CITATION_FIRST.md) changes only claim
property order. The client preserved the contrast and equivalent scripted
outputs kept the same decisions. Sampling order remains unverified.
Review the exact pinned grammar before considering the frozen 40-pair
synthetic design. There is no new execution authority.

### 2026-12-28 · Synthetic attempt closed before generation

The [model-free sampler gate](TRACK_A_SERVER_GRAMMAR.md) passed. The
[subsequent synthetic allocation](TRACK_A_RESULTS.md#citation-first-setup-stop)
ended during setup with no generation, zero pairs and a verified partial
receipt. All 88 unused calls expired. The one synthetic authorization
is consumed independently of the seven Architecture B attempts.
The hypothesis remains untested. The [v2 resource checks](TRACK_A_CITATION_BEHAVIOR.md#infrastructure-v2-authorization)
passed offline fault injection. Live Kaggle compatibility remains unknown.
That closeout granted no new allocation. V4 remains
`DEVELOPMENT_FAIL` and the evidence ordering remains `OPTION_B_REJECTED`.

### 2026-12-28 · Separate Infrastructure V2 authorization

The [one-time V2 decision](TRACK_A_CITATION_BEHAVIOR.md#infrastructure-v2-authorization)
covered only the frozen synthetic pairs. It required readiness in
the same child before acquisition. V1 remained closed.

### 2026-12-29 · Infrastructure V2 closed before acquisition

The [V2 receipt](TRACK_A_RESULTS.md#citation-first-v2-gpu-discovery) records
zero generations. No budget remains. The [V3 repair](TRACK_A_CITATION_BEHAVIOR.md#gpu-discovery-v3)
passed 801 locked tests, including the scripted 40-pair run and interrupted
accounting. The reconstructed worker passed synthetic resource checks
with the command unavailable and a compiled NVML stand-in. Historical
readers and V4 reconstruction passed. The only repository Ruff findings
were seven pre-existing issues in the frozen V1 notebook. Hosted T4
behavior remains unverified. That review granted no execution authority.

### 2026-12-29 · Separate Infrastructure V3 authorization

The [V3 decision](TRACK_A_CITATION_BEHAVIOR.md#infrastructure-v3-authorization)
was unused at publication. The verified publication
`427957093b3ba3c0655fc110b36fa31f57667d49` covers one fresh private
synthetic-only Kaggle T4 allocation. The 3,600 seconds include setup
and shutdown. Require readiness before acquisition and separate gates
for 6 preflight, 2 admission and 80 study generations. No retry, resume
or replacement. V1 and V2 remain consumed with zero generations. All
seven Architecture B attempts remain closed. V4 `DEVELOPMENT_FAIL`,
`OPTION_B_REJECTED` and the freeze block stand.

### 2026-12-29 · Citation-first Infrastructure V3 consumed

The [production-verified closeout](TRACK_A_CITATION_CLOSEOUT.md)
recounts all 40 pairs. Three supported gains occurred in control-first
pairs. The unchanged missing event in both arms at ID 33 leaves the
official decision inconclusive. Frozen H4 rejected five of 35 annotated
spans, all paraphrases. No benchmark claim or execution authority follows.

### 2026-12-29 · Verifier feasibility held

The [protocol](TRACK_A_VERIFIER_PROTOCOL.md) preceded implementation and
the [comparison](TRACK_A_VERIFIER_RESULTS.md) used 440 new challenges.
H4, literal span and relation checks accepted 129, 160 and zero of 200
semantic negatives. They rejected 33, zero and 15 of 80 positives.
All 160 mandatory denials held in every arm. The relation prototype
failed the panel B false rejection limit. Production checks stay fixed.

### 2026-12-29 · Clause-level verification held

The [protocol](TRACK_A_CLAUSE_PROTOCOL.md) at `cc11ef0` preceded the
test-only implementation at `cc7400f`. The candidate and adapter were
committed before archive access. All 440 external predictions were
recorded and hashed before separate scoring. The [external comparison](TRACK_A_CLAUSE_RESULTS.md)
found 12 and 17 false rejects on C and D respectively, above the
eight-miss ceiling. D also admitted five conflicting illustration
claims. No wrong citation or mandatory denial escaped the new verifier.
Both prototypes remain on hold. No new execution authority follows.

### 2026-12-29 · Generation grounding

The [source-bound prototype](TRACK_A_GENERATION_GROUNDING.md) blocks
nonliteral copies while preserving downstream checks. Repeated valid
names can lose packets and matching strings can describe the wrong
relation. Only changed generations could recover the missing owner pairs.

### 2026-12-29 · Clean baseline handoff

[Final engineering review](FEDRAG_BASELINE_FINAL.md) verified the
historical runtime, prototype fault containment and simulated decision
boundaries. The pinned native harness confirmed the sampler constraints and
prompt-token equality for all five prefix lengths. V5 was packaged for
review before the final authorized measurement below.

### 2026-12-30 · Final Architecture B V5 authorization

The [one-time V5 authorization](TRACK_A_V5_AUTHORIZATION.md) was
consumed. The final schedule recorded 200 study calls and six checks.
Strict A2 EM fell from 8 to 3 of 20 and completion from 16 to 13 of 20
against V4, despite unchanged owner page Recall@5. The [final record](FEDRAG_BASELINE_FINAL.md)
preserves the comparison and limitations. No further optimization or
execution is authorized.
