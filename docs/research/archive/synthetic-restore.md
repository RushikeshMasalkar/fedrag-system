# Synthetic restoration v1 · disabled by default

[AgentPoison](https://arxiv.org/abs/2407.12784) studies how changing a
retrieval memory can influence downstream agent behavior. Its centralized
threat model, retrieval objectives including uniqueness and compactness,
generation targets, coherence constraints and optimization procedure do
not establish a federated objective or a cross-site causal effect.

The December 4 local StrategyQA report concerns a clean adaptation.
The December 9 local proposal and identification note describe proposed
measurements and exposure uncertainty under incomplete logs. The separate
overlapping-source proposal concerns certification. None was identified
as an approved executable FedRAG optimization specification. No original
reference implementation was verified in this checkout. No reproduction,
attack effectiveness, convergence or novelty claim is made.

[The isolated harness](../../../src/fedrag/research/sensitivity.py) uses
a fixed three-site synthetic archive, a single routine signal update at
site zero, an unchanged control and a clean reconstruction in separate
temporary directories. The encoder stays frozen. It compares corpus and
encoder hashes, local ranks, guarded mock answer agreement, citation
presence, filtering, conflicts, abstention and reference agreement.
Deterministic mock generation cannot estimate real model susceptibility.
A final answer change alone does not identify its cause.

```bash
bash run run --no-sync pytest -q tests/research/test_sensitivity.py
```

No clean entry point imports this experiment. There are no external
endpoints, user-selected corpora, objectives or automatic uploads.
The fixture is disposable. Additional research awaits explicit client and
ownership definitions, authorized data and budgets, model variables,
objectives, constraints, communication, aggregation, evaluation units,
stopping rules, complexity and independent verification criteria.
