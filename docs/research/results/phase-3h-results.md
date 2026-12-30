# Phase 3H · Egress and verifier diagnostic

## Provenance and question

On 2026-12-19, run `e34bf32e90094ed8be44e80dbfc1e881` used commit
`61a3275c5d4d89dbb46a43e174cb5e665fe0d11f`. Could typed failures explain
missing observations, and could a more permissive evidence screen improve
preservation? The initial hypothesis favored accepting equivalent wording
while rejecting irrelevant support.

* Archive SHA-256 `69738c6ced052ec42c6702cf6edc5914fbc8a11fcd29d6c5e47d9f4d59c56429`.
  All 44 listed member hashes verified. The original sanitized ZIP stays outside Git.
* Recreated the `synthetic-3f-v1` seed 42 diagnostic at five sites. All five
  group hashes, arm prompt hashes, budget and combined fingerprint
  `883f07623916a925317a706010eb448003f6d6c9544cbe2a385a23473fe95078`
  matched. Five questions, 144 documents, no empty stores.
* Linux, Python 3.11.18, Kaggle Tesla T4, 15,360 MiB. Frozen CPU
  BAAI/bge-small-en-v1.5 revision `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`.
  Hybrid RRF, 20 candidates, word windows 180/30. One shared sequential
  lmstudio-community/Qwen3-8B-GGUF Q4_K_M revision
  `07ebe812301319d9947477e3a94ab8aa587bb3af`, SHA-256
  `a7676d257b10f3ce23aedba45e64ba61a5aa295f0009d87c5627f6c026a8f35f`.
  llama.cpp `0c93da0d76cbbb62489684e048407cfeff73bd31`, CUDA, context 2048,
  maximum 256 generated tokens, temperature 0. Minimum support 2.
* Manifest elapsed time 269.654 s, separate runner setup 20.218 s and
  reported setup field 131.922 s. The supplied 296 s notebook timing has
  a different scope and cannot be derived as their sum. Peak GPU use
  4,979 MiB and peak summed process RSS 5,918,560,256 bytes.

## Independent reconstruction

Group query_metrics.csv by arm and intersect the completed query IDs.
Join generation_metrics.csv on arm, query and client. Only H0/H1/H3
originate attempts. Summing those rows gives 75 requests, 75 responses,
40,840 prompt tokens, 5,764 completion tokens and 230.626 s completion time.
All 150 client observations include 75 copies. Of 30 arm-question pairs,
19 completed, 11 failed. There were 57 scored decisions across three policies.
S01 completed only under H0. S11 failed under every arm. The remaining
S02, S06 and S14 form the common set. All 51 failed routes recorded
`complete_source_overlap`, including 21 original routes (H0 one, H1 ten,
H3 ten) and 30 inherited routes. None were scored as abstentions.

| Arm | Contract / depth / screen | Complete of 5 | Supported | Unsupported | Correct abstentions | Incorrect abstentions | Answered of 15 |
|---|---|---:|---:|---:|---:|---:|---:|
| H0 | V1 / 1 / none | 4 | 4 | 11 | 0 | 0 | 15 |
| H1 | V2 / 1 / none | 3 | 4 | 11 | 0 | 0 | 15 |
| H2 | H1 + existing | 3 | 4 | 0 | 6 | 5 | 4 |
| H3 | V2 / 5 / none | 3 | 8 | 7 | 0 | 0 | 15 |
| H4 | H3 + existing | 3 | 8 | 1 | 6 | 0 | 9 |
| H5 | H3 + experimental | 3 | 4 | 6 | 0 | 5 | 10 |

Only the completion column uses all five questions. H4 rejection recall
was 6/7 (85.7%), preservation 8/8, false rejection 0/8, false acceptance
1/7, rejection precision 6/6 and coverage 9/15. The existing verifier
took 0.676 ms total across the 15 H3 packets (about 45 µs each). Count
that timer once. H5 timing was unavailable. H5 removed 1/7 unsupported
answers and rejected 4/8 supported ones. Its five abstentions were all on
answerable routes. These small counts cannot establish general superiority.

S02 had one irrelevant client. S06 had five. All six H5 reason codes
indicated support. H3 and H5 accepted the same unsupported five-vote
consensus under every policy on S06. H4 abstained. On S14 all five clients
were shown relevant evidence. H4 still retained one unsupported dissent.
Strict vetoed the split. Majority and supermajority accepted the four
correct votes. H5 reported insufficient support on all five.

## What the failures establish

Ingestion stores document text and titles before iterating chunk text.
Only ranked, budget-fitting chunks and opaque handles appear in the user
message. V1 asks for the shortest complete answer and V2 adds entity and
evidence checks. Neither requires returning a sentence. Both use the same
one-claim schema. Conversion validates the literal key, strips surrounding
whitespace and preserves the value. The guard checks retrieved handle
membership, applies configured redactions, bounds each field, then tests
the joined key and value against **every** local source, including uncited
documents. Case folding and word tokenization remove punctuation boundaries.

The exact S01 and S11 corpora have empty titles, one whole chunk per
document, no redaction patterns and 7–9 normalized tokens per document.
No document starts with the canonical answer key. Thus each complete match
necessarily included a whole normalized document in the value, and the
document branch fired before its identical chunk. A minimal one-token
answer cannot produce these failures. No fixture or indexing defect was
found. The first confirmed classification is A, prohibited disclosure.
The original wording, whether it included commentary, the identity of
the matched source and why the model produced it remain E, unavailable.
A particular copied sentence or prompt effect cannot be inferred.

Controlled tests pass minimal values and paraphrases, reject complete
sentences with altered punctuation or explanation, and reject unrelated
whole documents and eight-token partial copies (A). Complete private short
documents, titles and small chunks remain restricted (A), even if that
precludes answering. A match spanning the fixed key and value, or introduced
by redaction, can over-detect the intended disclosure (B). Preserve both
checks. Unknown or foreign handles fail membership (C). A wrong but
locally retrieved citation may pass membership and fail relevance scoring.
No evidence supports changing normalization or thresholds (D unobserved).

H5 pools cited words. Two generic query tokens can satisfy relevance even
with the wrong identifier, and one answer token can satisfy support.
On S02 and S06 the target identifier is absent from every irrelevant
client document, so identity could not explain their acceptance. On S14
a correct answer citing only its supporting paraphrase fails the literal
attribute test in controlled replay. Other citation combinations or a
missing value can produce the same reason code. Historical handles were
withheld. Keep H4 as provisional reference, retain H5 as a negative
comparator and test minimal generation separately from relation checking.
