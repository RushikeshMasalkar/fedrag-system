# Frozen synthetic protocol · question-eligibility-order.v1

28 December 2026. Offline only. Control at `a4fe97ce5dfef33e36faec4b186696d84616a226`.
No model, real data, production integration, tuning or execution authority.

Use each client's same original list of at most ten texts. Control keeps
that order. The sole treatment uses production `words()` on question and
passage. Use unique tokens. Let I be query tokens containing a digit
(Python `re.search(r"\d", token)`). Let C exclude I and the exact H4 stop
words `what which who when where how is are the a an of at by to in from for on and does do has`.
A row is eligible iff all of I occur when I is nonempty, else at least
min(2, |C|) terms of C occur. Stable-partition eligible rows first, then
the rest, preserving order within each group, including uniform groups.
No other terms or tie-breakers. Return positions only. Never overwrite
retrieval ranks. Both arms take at most five, apply v4 positional aliases
and use production whole-prefix fitting with 2,048 context, 256 completion
and 32 safety tokens. Mock the template with newline-separated role and
content strings and count Unicode word runs or individual non-whitespace
punctuation. No completion endpoint.

Use seeds 17, 43 and 89, five variants per seed per family in the 20-family
order specified in the request (300 distinct invented paired questions).
Use deterministic fact templates, separate subject, relation, object and
page annotations, two local orders and independently marked distractors.
Include deep and already sufficient evidence, absent and one-sided cases,
paraphrases, split facts, duplicate pages, lexical traps, protected cases,
Unicode, identifiers and near-limit lengths. Freeze generator source by
SHA-256 before any comparison. No case removal or post-score changes.

Primary outcome is the fraction of all pairs with at least one individually
sufficient and eligible fitted row on each side. Score semantics from
explicit fact annotations after ordering. Count availability, transitions,
entry, displacement, fitting loss, support rank, decoys, identifiers,
page diversity, lengths and cost before and after fitting. Report by
family and seed. Count useful rows by original position within each owner.
Flag movement toward the front separately from new inclusion.

Protect already sufficient and privacy controls (families 5 and 18).
Require primary gains in multiple families, no protected displacement,
no gains solely from decoys, and intact invariants for a promising result.
Reject for no meaningful gain, decoy-only benefit, systematic displacement
or failed safeguards. Repeated loss across all seeds in multiple families
is systematic. Classify mixed or unresolved effects otherwise as
inconclusive. Report all regressions. These are constructed stress cases,
not independent samples, model results or evidence for a live pilot.
