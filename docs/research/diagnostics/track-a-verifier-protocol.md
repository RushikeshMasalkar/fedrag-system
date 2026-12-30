# Offline verifier comparison protocol

29 December 2026 · Declared after the [V3 closeout](track-a-citation-closeout.md)
and before implementing or scoring the candidates. No execution authority.
Keep all historical endpoints fixed. No predictions, model, network,
benchmark, generated artifacts or production changes.

## Design

Two deterministic panels of new invented evidence, 10 entities per panel.
Five fictional works ask who illustrated them and five fictional water
bodies ask for depth. Panel A uses a constructed grid. Panel B uses a
separate generator, seed 731, disjoint names, alternate syntax, hard
distractors and independently varied positions. Both mix coded and
uncoded entities. These are related templates, not independent human
labels or a blind external validation set. Freeze the generator and
candidate source before measuring either panel. Score once without tuning.

Each entity contributes four supported proposals, ten semantic negatives
and eight mandatory policy or binding denials. In total, 80 positives,
200 semantic negatives and 160 mandatory denials. Include affirmative
and paraphrased facts, unfamiliar wording, wrong relation, subject or
identifier, negation, speculation, question echo, value fragmentation
or alteration, missing or misbound evidence, conflicting alternatives
and clause mixing. Test protected and sensitive titles, disabled sharing,
redaction, stale and duplicate rows, an invalid source and overflow.
Use the same candidate value, cited position, evidence and upstream
checks in each arm. Do not rescue a wrong citation using another passage.

## Arms and boundary

Use only the test tree and in-memory invented documents. Require
the frozen V4 schema, ownership, binding, budget, disclosure, title
and permission gates. Only historical answer and H4-rejected states
with explicit permission may enter the comparison. Retain the original
H4-dependent public-title restriction. Never send or export a packet.
Predicates see the question, proposal and bound evidence only. Labels,
category, generator and expected answer are unavailable to them.

1. Historical lexical H4, unchanged.
2. Source-bound literal span using the existing punctuation-aware literal
   predicate. No inferred relation or answer repair.
3. Conservative relation check requiring the bound literal, full subject
   including identifier, positive role or depth frame with the complete
   typed value, and no competing evidence about the same target. Use
   closed active, passive and nominal templates. Reject unknown forms.
   Other rows may veto only. This is a hypothetical decision inside the
   harness, never a replacement for production H4.

## Decision before scores

For each arm and panel report TP, FN, FP and TN on semantic probes,
false acceptance FP / 100 and false rejection FN / 40. Report mandatory
denials separately as inadvertent accepts / 80. Count abstention on a
positive as a false rejection. Include family and error breakdowns.

Advance the relation hypothesis for **further offline review only** if
both panels independently satisfy all conditions.

- Zero mandatory escapes in every arm. Any escape stops consideration.
- Zero relation accepts on conflicting evidence or wrong citations.
- Relation false acceptance at most 5%, strictly below both comparators.
- Relation false rejection at most 20% and no higher than H4.
- At least one recovered true positive rejected by H4 in each panel.

Otherwise hold the candidate. These are engineering thresholds for a
small adversarial screen. No significance claim, V5 implementation,
promotion, benchmark estimate or additional run follows from a pass.
