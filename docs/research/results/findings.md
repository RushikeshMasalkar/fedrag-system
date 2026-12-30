# Research Findings

## Track A · reproduced guard behavior

A short supported name can equal the complete normalized title and trigger the historical complete-source check. A controlled fixture reproduced this before the separate adapter was added. Measured prevalence, system accuracy and privacy error rates remain unknown. [Evidence register and historical context](../TRACK_A_RESULTS.md).

Empirical observations from the supplied pilot archives are separated from implementation hypotheses.

## F01 - Evidence retrieval does not guarantee local correctness
- **Observation:** Relevant retrieval was not sufficient to prevent unsupported generation.
- **Evidence:** 3G matched V1 local unsupported claims 40.91%; V2 k=1 42.65%.
- **Confidence:** Moderate in synthetic development observations; low for real-world generalization.

## F02 - Grounded prompting alone did not improve local abstention
- **Observation:** V2 abstention recall remained low in the matched analysis.
- **Evidence:** 7.69% across E1-E3.
- **Confidence:** Moderate pilot finding.

## F03 - Increased retrieval depth improved paraphrase coverage
- **Observation:** S14 relevant evidence hits improved from 0/5 at k=1 to 5/5 at k=5.
- **Confidence:** Moderate for this fixture; not a cross-domain causal claim.

## F04 - Unsupported claims can create false conflicts
- **Observation:** Eight false conflict detections were reported in 3F.
- **Confidence:** Moderate.

## F05 - Strict conflict veto can cause excessive abstention
- **Evidence:** F05 is a hypothesis supported by the strict conflict behavior in Phase 3G.
- **Confidence:** Limited until live replay.

## F06 - Majority voting increased accuracy but accepted unsupported answers
- **Evidence:** Matched global EM reached 61.54% in E3 majority, while four unsupported answers were accepted.
- **Confidence:** Moderate pilot observation.

## F07 - Unanimous unsupported agreement is possible
- **Observation:** S06 E3 all five clients agreed on an unsupported answer with no relevant evidence.
- **Confidence:** High within the synthetic pilot.

## F08 - Privacy enforcement affected completeness
- **Observation:** 31 grounded egress rejection routes affected 7 combinations in 3G.
- **Confidence:** High; exact internal reasons remain unconfirmed by the historical archive.

## Phase 3H implementation hypothesis
A deterministic verifier may reject irrelevant, insufficient or contradictory evidence, but it is not semantic entailment and requires held-out-style calibration with development data only.

## 2026-12-19 · Phase 3H

See the [verified counts and denominators](phase-3h-results.md). These
observations are descriptive and conditional on synthetic development data.

| ID | Observation | Hypothesis | Possible explanation | Unresolved uncertainty |
|---|---|---|---|---|
| F09 | All 21 original and 30 inherited failures were complete-source overlaps. | Minimal values may reduce rejection. | Every S01/S11 document was one sentence and one chunk. Full normalized text occurred in the value. | The matched document and generation motive were withheld. |
| F10 | H4 removed 6/7 unsupported and retained 8/8 supported answers on three matched questions. | Identifier checks may help local abstention. | Exact identifiers exclude all six irrelevant routes. | Only one dissent remained and two questions were missing. |
| F11 | H5 removed 1/7 unsupported and lost 4/8 supported. | Generic overlap and literal attribute checks fail in opposite directions. | Wrong entities share field words and S14 uses equivalent expressions. | Exact historical citations and the failing subcheck on each S14 route are unknown. |
| F12 | H4 abstained on S06 while H3 and H5 accepted an unsupported five-way vote. | Local rejection may interrupt correlated errors. | All stores contained similar distractors and shared a generator. | One no-evidence question cannot identify the effect of sharing. |
| F13 | S14 had 5/5 shown hits and H4 retained a 4–1 split. Strict abstained and both voting policies answered correctly. | A single unsupported dissent can suppress a correct answer. | Strict veto responds to disagreement even when retrieval succeeds. | Voting can also accept a correlated error. |
| F14 | 150 client metric rows represented 75 requests. | Summing replay rows inflates costs and failures. | Derived arms copied generation metrics. | H5 overhead was not timed separately. Future runs require explicit linkage. |

## F15–F20 · 2026-12-19

The [recovered diagnostic](phase-3i-results.md), ID
`d1822c08b3a64fcd8379667d03038f9c`, supplies all archived evidence below.
Five clients shared one T4 generator across five synthetic questions.
G denotes generation_metrics.csv, A aggregation_metrics.csv and Q query_metrics.csv.

| Finding | Evidence | Interpretation and limitation | Further test |
|---|---|---|---|
| F15 | G, V3 0/25 versus V2 10/25 original rejections at k=5 | Minimal instructions may reduce copying. One prompt pair on selected fixtures cannot isolate cause. | Repeat across fields and runs. |
| F16 | G, I6 removed 6/6 unsupported and retained 19/19 supported I5 claims | H4 separated these outputs under synthetic judgments. Semantic support elsewhere is unknown. | Check misleading and incomplete evidence. |
| F17 | Q+A, I2 2/3 versus I6 3/3 strict agreement at k=5 with H4 | S14 accounts for the difference. Two failed questions are excluded. | Repeat paired analysis alongside planned completion. |
| F18 | G, I7 removed 6/6 unsupported but lost 1/19 supported on S14 | Stricter relation checks may reduce coverage. One paraphrase cannot characterize recall. | Vary syntax and inspect preservation. |
| F19 | A, I6 5/5 correct decisions per policy | Replays share votes. No designed contradiction distinguishes the policies. | Compare S07–S09. |
| F20 | Investigator console only, prior ID unavailable, 27/40 versus recovered Q 32/40 | Lost runtime storage prevents attribution. Repeatability remains unresolved. | Retain separate signed-off archives and compare matched routes. |

## F21–F25 · Full development, 19 December 2026

[Run 79be9a5ccbeb45e5bac71ac300446b81](full-development-results.md)
provides the client-event and aggregation evidence. Each interpretation
requires validation on new instances.

| ID | Observation | Interpretation, alternative and follow-up |
|---|---|---|
| F21 | Matched I2 to I6 strict compliance 13/14 to 14/14, EM 7/13 to 8/13 | S14 alone changed. Prompt sensitivity or sampling variation could explain it. Test frozen V3 without further tuning. |
| F22 | H4 preserved 54/54 supported and rejected 23/24 unsupported | Identifier consistency may help, but templated fields simplify checking. Compare J1/J2. |
| F23 | One unsupported S15 claim survived among 55 I6 answers. Strict accepted unsupported answers on 0/16 questions. | One relevant link cannot establish a chain. Quorum protected this instance. Check distributed examples. |
| F24 | I7 rejected 24/24 unsupported and 3/54 supported claims | Stricter binding reduced coverage. S13 repetition and S14 wording may matter. Compare J2/J3. |
| F25 | I6 detected 3/3 conflicts and falsely flagged 0/13 | Explicit contradictory votes may be easy to identify. Test new split votes. |

Majority recovered two additional designated answers but violated two fixed
strict targets. Four-of-five matched 11/16 fixed targets. Policy-specific
compliance alone cannot resolve this trade-off.

### P01 · Engineering verification only · 2026-12-19

Can a retriever update survive distribution and feed guarded inference?
[Run b7b1db38a1ae40cc84e94034ed66a226](../EXPERIMENT_REGISTRY.md) used
[demo-fedprox-v1](../../../configs/pilot/smoke.yaml), seed 42, tiny learned
projection and mock generator on WSL CPU. The two rounds each included
4/5 trainers and 5/5 refreshes. Sixteen optimizer steps, zero completion
requests. The final parameter digest was
`08e774bdde9e1df6d3dc5eaf5331f797f57dcbbbb5a36d76520b81d31bfe4a43`.
The fresh clone reproduced it. The harness measured 7.582 seconds
excluding process startup, 886,856 KiB peak process RSS, 1.758 seconds
summed site refresh, 531,828 uploaded and 1,188,072 downloaded Flower
record bytes. These are in-process payload counts.

One question completed. The top-ten union contained 30/30 gold documents.
Each site held six documents and every document was labeled relevant,
so the ceiling is trivial. H4 filtered 5/5 mock replies. The question
asks for a color but the passages share only the term beacon with its
content words. Strict aggregation abstained, yielding coverage and EM
of 0/1. This is a lexical false rejection on a fixture. The fixture's
wording and mock generator also limit interpretation. It provides no
estimate of real generation accuracy, learning benefit or safety.
Reproduce with the [CPU commands](../protocols/clean-pilot-protocol.md) on a fresh root.

### F26–F27 · Held-out synthetic instances · 2026-12-21

[3J](phase-3j-results.md) finished 318/320 observations. Two J0 failures
remain unscored. F26 — On identical J1 packets, J2 completed 80/80,
reached 80/80 strict compliance, and increased coverage from 25/80 to
50/80 and factual EM from 25/75 to 50/75. Neither arm recorded an
unsupported global answer, so the comparison cannot establish lower risk.
F27 — Five unsupported S15 local votes survived H4, one per question.
Strict quorum blocked each. Template reuse limits generalization.

### F28–F29 · Phase 3K

[F28](phase-3k-results.md) — Training changed the retriever in both rounds
but all measured paired retrieval effects were zero. The frozen arm already
achieved 20/20 document and 25/25 supporting sentence hits at ten.
F29 — Seven of ten gold document pairs spanned sites. The evaluation union
cannot establish what any local generator saw. Coverage under strict quorum
is an open question for Phase 3L.

### F30–F32 · [Phase 3L](phase-3l-results.md)

F30 — Eight guard blocks and four inherited failures left the same six
questions scorable in all arms. Strict EM was 0/6 throughout. Primary L1
answered 1/6 with selective EM 0/1 and mean F1 0.125.

F31 — The union covered all 12 annotated facts on scorable questions.
L2's three additional shown facts were confined to excluded questions.
Individual prompt sufficiency remains unknown.

F32 — On 30 matched local routes H4 reduced exact answers from seven to
one. Strict conflict blocked L0 on question 9 despite four exact local
answers. L0 majority reached 2/6 EM but three of four answers failed
the global support proxy. These observations cannot justify weakening vetoes.

### F33–F35 · [Phase 3M](phase-3m-results.md)

F33 — The same six questions were scorable across conditions. Eight title
overlaps blocked original routes and eight replay records inherited them.
Strict M0 and M0_H4 scored 0/6 EM. M1 and M1_H4 scored 4/6 and 1/6.
The public store changed several factors at once.

F34 — On those six questions the five-client union contained all annotated
facts six times, a single client prompt twice, and a public prompt four
times. M1 found one exact answer with incomplete annotated evidence.

F35 — Before H4 two questions had two or more agreeing exact votes and a
conflicting vote. After H4 none had two agreeing exact votes. Changing
the threshold alone cannot recover two-client exact agreement.

### F36–F38 · [Phase 3N and separate diagnostics](phase-3n-results.md)

F36 — N1 failed planning on ten questions. Both strict controls scored 0/5.
F37 — Guided planning passed 4/10, then span selection passed 10/10 in a
separate run. No nonempty local fact packet passed.
F38 — A fresh necessary-condition check permitted only 3/10 questions
across distinct sites. Literal predicate absence accounted for six of ten
missing links. Case folding added no eligible questions.

### F39–F41 · [Phase 3O](phase-3o-results.md)

F39 — All 16 routes showing an annotation failed. Eight hit the subject
check. Of 34 routes without annotations, 26 hit that check and three
returned valid empties. The label covers multiple distinct failures.

F40 — Despite 22/25 annotated facts shown, neither arm received a valid
nonempty proposal. Zero verifier calls and no scorable pairs preclude
a comparison of verifier accuracy.

F41 — Offline only. [3P](../protocols/phase-3p-protocol.md) composed synthetic bridge
and comparison answers through real validators with mocked transport.
Real extraction quality remains unknown.

### F42–F44 · [Local row selection](phase-3p-results.md)

F42 — O1 delivered one correct two-site annotated equality comparison
per ten planned items. Nine incomplete, zero matched primary pairs.
F43 — Eight of 30 bridge routes had a fixed A subject in a shown row.
None approved A. Three of the eight first failed on B. A synthetic
counterexample demonstrates possible loss of A, without assigning a
cause to those historical failures.
F44 — Offline [single local choice](../protocols/clean-final-protocol.md) passed synthetic
bridge, comparison and recovery checks. No real final result yet.
