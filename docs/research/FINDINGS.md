# Research Findings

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
