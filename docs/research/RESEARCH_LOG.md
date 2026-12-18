# Research Log

## 2026-12-18

### Initial architecture and local constraints
- **Research question:** Can five independent synthetic retrieval silos answer controlled queries using a shared generator?
- **Motivation:** Establish a private, reproducible baseline before benchmark or security work.
- **Change:** Five local stores, frozen BGE-small retrieval, hybrid RRF, one shared Qwen endpoint, citation and egress checks.
- **Hypothesis:** Local evidence recovery plus cited generation will improve grounded answers.
- **Configuration:** CPU retrieval, synthetic fixtures, five clients.
- **Measured result:** Recorded Windows memory limits and successful Kaggle five-client smoke integration.
- **Interpretation:** Physical isolation and shared-infrastructure limitations remain.
- **Remaining limitations:** No held-out generalization and no formal privacy guarantee.
- **Next decision:** Use smaller synthetic diagnostics before larger pilots.

### Phase 3F and 3G
- **Research question:** How does grounding depth and aggregation affect synthetic factual accuracy and abstention?
- **Motivation:** Diagnose grounded-generation weaknesses observed in Phase 3G.
- **Change:** Added grounded contracts, hybrid k=1/3/5, strict/majority/supermajority replay and an existing E4 lexical verifier.
- **Hypothesis:** Increased evidence depth will improve paraphrase coverage; verifier comparisons will expose false abstentions.
- **Configuration:** 16 development instances, 15 scenarios, 5 clients.
- **Measured result:** See F01-F08 in [FINDINGS.md](FINDINGS.md).
- **Interpretation:** Prompt grounding and retrieval depth did not eliminate unsupported local claims.
- **Remaining limitations:** Pilot observations are not statistically generalizable.
- **Next decision:** Diagnose privacy rejection reasons and add an independently versioned evidence verifier.

### Phase 3H implementation
- **Research question:** Are EgressGuard failures implementation defects or legitimate policy rejections?
- **Motivation:** Historical archives exported only `egress_rejection`, preventing diagnosis.
- **Change:** Added typed, sanitized rejection reasons; preserved original causes internally. Added a deterministic improved evidence verification report and diagnostic pilot profile.
- **Hypothesis:** Separate policy categories and verifier reasons will increase reproducibility without weakening privacy.
- **Configuration:** Offline synthetic fixtures; no live Kaggle execution.
- **Measured result:** Pending live validation.
- **Interpretation:** Implementation success is not evidence of improved live accuracy.
- **Remaining limitations:** No live GPU experiment was run.
- **Next decision:** Run the smallest Kaggle diagnostic, then register its sanitized archive.
