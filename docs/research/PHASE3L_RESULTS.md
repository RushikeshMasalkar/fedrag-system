# Phase 3L | HotpotQA development pilot

21 December 2026 · Archive audit · Finished with partial results

**Primary result.** L1 produced six scorable strict decisions in ten questions. It answered once, with token F1 of 0.75 and no exact match. It abstained five times. Four questions had missing responses after disclosure checks. This small, incomplete sample cannot establish a usable multi-hop QA baseline.

## Design and denominators

The [registered protocol](https://github.com/RushikeshMasalkar/fedrag-system/blob/5f80ad49ae4d2fc301632d474d5b3594b438637e/docs/research/PHASE3L_PROTOCOL.md) uses ten development questions and a pooled 200-document corpus from [HotpotQA](https://hotpotqa.github.io/) (Yang et al., 2018, CC BY-SA 4.0). Five logical clients share a sequential Qwen3-8B Q4_K_M server. Each retrieves locally using frozen BGE-small, FAISS, BM25 and reciprocal rank fusion. Seven questions span sites and three have both gold documents at one site. No FedProx or chain arm ran.

L0 uses local top-5 and direct-answer.v3. L1 replays the same approved outputs through H4. L2 uses a budgeted local top-10 with H4. Strict aggregation requires all five envelopes, agreement from at least two sites and no conflicting vote. A missing envelope prevents scoring. A valid abstention remains in the EM and mean F1 denominator.

| Strict arm | Scorable | Answered / scorable | EM / scorable | Selective EM | Mean token F1 | Conflict abstentions | No votes | Below quorum |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| L0 | 6/10 | 2/6 | 0/6 | 0/2 | 0.125 | 4 | 0 | 0 |
| L1 primary | 6/10 | 1/6 | 0/6 | 0/1 | 0.125 | 1 | 3 | 1 |
| L2 | 6/10 | 1/6 | 0/6 | 0/1 | 0.125 | 2 | 2 | 1 |

All arms scored the same zero-based questions 0, 3, 4, 5, 7 and 9. Paired L1 minus L0 coverage was −1/6, with unchanged EM and mean F1. L2 minus L1 was zero on those three metrics. The four excluded questions create potential selection bias. No equivalence claim follows.

## Where performance was lost

1. **Disclosure checks.** Both generating arms recorded complete_source_overlap at the same four zero-based (question, site) pairs (1,1), (2,4), (6,3), (8,3). Eight original blocked routes and four inherited L1 failures account for 12 failed rows. The guard inspects document, title and chunk sources. This archive cannot identify which matched or establish copying of a full document. A rejection does not establish disclosure outside a site.
2. **Evidence availability.** L0/L1 showed 19/20 annotated documents and 22/25 facts across the sites. L2 showed 20/20 and 25/25. The three extra facts all belonged to questions 1 and 2, both unscored. On the six scored questions, all arms collectively showed 12/12 facts. Four of those six required information distributed over multiple sites. The union across sites need not occur in any single prompt.
3. **Local filtering.** On 46 successful L0 routes, 37 claims entered H4. L1 retained 15, including 2/4 proxy-supported and 13/33 proxy-unsupported claims. The proxy requires local answer EM, at least one citation and a match to an annotated fact for every cited handle. It cannot establish entailment. H4 removed 20 proxy-unsupported and two proxy-supported claims. L2 retained 17/35, including two proxy-supported claims.
4. **Voting.** Among the 30 local routes on the six scorable questions, L0 had seven exact local answers, three proxy-supported. L1 and L2 each had only one exact local answer, on question 5. Neither could assemble two exact-match votes on a scored question. At question 9, L0 had four local exact matches, only one proxy-supported. Strict L0 vetoed the conflict and L1 had no votes left. This is an observed failure pattern, not evidence that lowering quorum is safe.
5. **Policy replay.** L0 majority answered 4/6 and matched 2/6, with three of four answers failing the global support proxy. L0 supermajority answered 3/6 and matched 1/6. L1 and L2 had 0/6 EM under all three policies. A global answer fails the proxy if it misses exact match or does not cite all annotated facts. Majority cannot be selected solely on the two matches.

## Reproducibility and provenance

| Field | Measurement |
|---|---|
| Archive | FedRAG_Phase3L_results.zip |
| SHA-256 computed on receipt | 87d94841a6422ab271b4c5179885db25e32a89ec2f9d6242e2a72f4be59060c2 |
| Run | 47ca62d4a5f440dcaadf7c693ad95ee7 |
| Pinned original runtime | 0223ca0914e22b6edd718fbbb7fb31d8a4c19bed |
| Kaggle-local runtime reported by archive | 71510ee717c65d04e6e438c680b51e0959351bc4 |
| Plan signature | ccd70d420fc0cd4ef6afa544283bffe14f91493232a82d52bb1be79d23d2a529 |
| Partition | a7e7e90b4fd05a6040671adda8f148bdc59b9130b8868896c28e00a9c7158274 |
| Archive checks | CRC passed, six unique members, all five listed hashes matched |
| Technical outcomes | 138/150 valid client rows, 18/30 complete arm-question observations, 54/90 scored policy decisions |
| Calls on this run | 50 L0, zero L1, 50 L2, one smoke and five regression |
| Study token use | 99,620 prompt and 4,964 completion |
| GPU | Tesla T4, 37 layers offloaded, 4,981 MiB peak VRAM |
| Attempt duration | 274.13 s, excludes notebook setup |

The six unique members passed CRC and all five internal hashes. Independent
CSV totals reproduced the policy metrics and paired differences. The manifest
signature recomputed from plan, revision, retrieval, backend, generator and
BGE hashes. The plan and lock matched the pinned tree. Corpus, held data,
assignment, fit partition and frozen model agree with the registered design.
The supplied and downloaded ZIPs matched. The receipt digest was calculated
locally. Without raw answers we cannot regrade or authenticate the remote
environment independently.

The earlier zero-question KeyError attempt (reported digest prefix
`f249ae64`) is separate and excluded from all estimates and costs.
The downloaded repair patch and reconstruction were byte-identical
(SHA-256 `bb40cc4f2337680f854d62e91d1be20fd13a1f9366a32f497ddff72a3e0e7d27`).
Both affected preimages match the runtime pinned by the notebook at
`5f80ad49ae4d2fc301632d474d5b3594b438637e`. This verifies patch applicability
against that parent. The archive reports a Kaggle-local commit whose ancestry
cannot be independently established from the ZIP.

Short-circuit evaluation of support could leave a later shown distractor
unregistered when scoring the aggregate. The permanent repair initializes
an empty fact set for every shown handle and checks citation ownership.
The CLI keeps sanitized errors and omits traceback details.

## Decision

Keep this negative result. Diagnose how often evidence can reach a single generator, what the guard blocks and which eligible votes survive H4. Use the same ten development questions before larger runs. Keep the clean reference fixed, reserve unseen data, and avoid effectiveness claims about security interventions until clean task performance is interpretable.
