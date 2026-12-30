# Phase 3K · HotpotQA retrieval results

21 December 2026 · [Prespecified protocol](../protocols/phase-3k-protocol.md) · Tesla T4

Both arms completed 10/10 development questions across five logical clients,
50/50 successful routes each, zero LLM calls. The first ten train and ten
distractor dev records contributed 100 documents each, with no shared
titles, missing support or unaligned sentences. The monitor bucket was empty.
Seven questions had gold documents at two sites and three at one site.

| Union of per-site top k chunks | Frozen | FedProx |
|---|---:|---:|
| Document Recall@1 | 14/20 | 14/20 |
| Document Recall@5 | 19/20 | 19/20 |
| Document Recall@10 | 20/20 | 20/20 |
| Whole supporting sentence recall@10 | 25/25 | 25/25 |
| All gold documents at 5 | 9/10 | 9/10 |

All 50 paired differences were zero. Question ordinal 1 was the sole miss
at five. The primary outcome was already at ceiling. This small prefix with
one assignment seed cannot establish equivalence, superiority, identical
rankings, client-local evidence sufficiency or answer quality.

## Update and cost evidence

Both rounds updated all 16 trainable tensors in BERT block 11 (1,774,464
parameters). Each round recorded 1, 1, 2, 4 and 4 steps by site, 24 total.
Only multi-step clients had positive proximal penalties. Round losses were
0.3106 and 0.4347. Neither convergence nor generalization was evaluated.
All five final indexes in each arm matched the corresponding model.
Twenty distinct index IDs were logged across training and evaluation.

| Logged state | SHA-256 |
|---|---|
| Frozen and initial | 89a88535931921f90abd476321dffc7f9db3ef63ab41b8be93746e4dc13b7575 |
| Round 1 end and round 2 start | 07cd64e0929df132626dd5cc4378e04cdfb9d6b349f6586846a9faa254026520 |
| Round 2 end | 54ee84580785e269c8dd5692805f6365bfb514cb33fed65f8aca109f8db21b42 |
| Round 2 checkpoint file | 5aa427b3c920fa913eacb869889000d8d80b3bab48594f9370d404e234336736 |
| Corpus | fffe285ecba2926ec6dde5440ea7d3de3c6a0a276657e7cc11b6f96b526e265e |
| Partition | a7e7e90b4fd05a6040671adda8f148bdc59b9130b8868896c28e00a9c7158274 |
| Held records without answers | 656ea144f7ab0b30ab6e4b9bda846b292901efd2f0aba288a29c505da855a078 |

| Successful attempt | Frozen | FedProx |
|---|---:|---:|
| Elapsed seconds | 37.81 | 118.41 |
| Training and aggregation seconds | 0 | 14.63 |
| Training index seconds | 0 | 19.90 |
| Evaluation index seconds | 14.24 | 14.67 |
| Retrieval seconds | 0.546 | 0.553 |
| Peak RSS GiB | 1.79 | 2.65 |
| Peak allocated CUDA GiB | 0.25 | 2.56 |

Setup and failed attempts are excluded. Neither successful attempt reused
rounds. The investigator reported an earlier offline activation-kernel
failure and a retry with USE_HUB_KERNELS=0 after frozen execution. The
archive cannot attest the environment variable. The launcher now sets
it before both arms. Preserve the original launcher at commit 8e60490.

## Verification

Runtime 06c2c5a22f094ce2895989950864044a8709fe74. Combined SHA-256
`094988e6ed6d4f130c5e75c262174b1e775491b9221d05db5164e2a66807894d`
matched the supplied value. Verified membership, CRCs, 13 internal digests,
clean runtime, plan signatures, question and assignment identity, round
lineage and all paired deltas. Reaggregated routes against scores. The
archive omits tensors, so model identities are checked against logs only.

| Arm | Run | ZIP SHA-256 |
|---|---|---|
| Frozen | 070188e1f70e4dcd909fbce70e5705d2 | 57c961e0782975933f9d8098bc286817136d8ba283bac5044ec6530638ba9790 |
| FedProx | f2f6711a7c974338b9143410f7d5d58e | 4c434a92e0c93b73c4f0f65596ab3dc5e37dfe073878bb94e25602d85d9309ae |
