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
