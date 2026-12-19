# Phase 3F metric dictionary · schema v1
See [aggregation.v2](research/METRIC_DEFINITIONS.md) for Phase 3J. Phase 3I policy_ok uses policy-specific expectations during replay. The strict description below is historical.

The [Phase 3G protocol](ABLATION_PROTOCOL.md) adds matched comparisons, alternative voting denominators and confusion counts. The definitions below apply to the strict reference.

One instance is a seed, scenario, independent corpus version and question number. A route is one client on one instance. S12 contributes two instances per matched pair. Report only complete decisions when scoring global outcomes. A partial, failed or interrupted invocation can still contain usable route observations. Inspect status, planned, recorded, pending, failed and completed before interpreting any averages.

## Denominators

JSON null and empty CSV cells mean unavailable, undefined or inapplicable. A missing table indicates no observations. A retrieval-only archive has no generation, communication or aggregation table. A run interrupted before the first saved query has zero recorded instances and no inferred performance scores. Resource rows reflect the current invocation even in these cases. The suffix `_n` counts non-null observations for a mean or distribution. A boolean mean is the fraction true. Primary summaries pool eligible observations. Scenario macro summaries give equal weight to each category with a defined score. Different eligibility sets can produce different denominators. The comparison tables retain the same instance identifiers.

## Retrieval

For each local query let G be the set of gold document IDs and L the ranked document IDs after retaining only the first occurrence per document. Ranking depth is bounded by the configured candidate pool. Generation separately uses the first k **chunks**. Generated documents fit a single chunk under the permitted settings. S13 duplicate records have distinct document IDs and one client owner. No relevance lists or rankings leave the client.

| Field | Definition |
|---|---|
| documents, retrieved | Actual local corpus size and number of distinct returned documents |
| available, empty | Fraction of routes with nonempty G, fraction returning no rows, each over all routes |
| recall1, recall3, recall5 | Mean of hits at the specified depth divided by size of G, over routes with gold |
| micro_recall | Sum of hits across routes divided by total gold documents, reported at each depth |
| precision, hit | Hits in the first k divided by k, and any hit in the first k. Missing slots receive no credit |
| mrr | Mean of reciprocal first relevant rank. Zero for a miss on a route with gold |
| ndcg, ndcg5 | Sum of binary relevance at ranks i divided by log2(i+1), normalized by the ideal sum with all relevant documents first. Depth k and depth 5 |
| available_clients, covered_clients | Counts of routes with gold, and with any selected relevant document |
| evidence_coverage | Covered divided by available clients, then averaged across questions with at least one eligible client |

All ranking quality scores exclude routes without local gold. `no_gold` counts them explicitly. Partial facts count as relevant in S15 even though no single client can answer. Retrieval reports include each method separately. Latencies include real searches per method, without shared timing credit for reused embeddings or indexes.

## Answer and disclosure

- Global answer accuracy is `em`. Lowercase, strip punctuation and English articles, then split on whitespace using the project normalizer. Compare with each accepted alias. Token F1 uses multiset overlap, twice the overlap divided by total predicted and reference tokens. Use the highest alias score. On answerable instances an abstention scores zero. Both metrics exclude S06, which has no factual answer. S05, disagreement and multi-hop questions remain factually answerable.
- Answer coverage is `answered` over complete decisions. Selective accuracy is exact correctness over accepted answers, including a false result for any answer on S06. Local accuracy `local_em` uses the local record value over valid routes with sufficient local facts. Local comparison uses the reducer's case-folded word tokens. An alternate record can be locally correct and globally wrong.
- Local abstentions use valid packets as denominator. Global abstentions use complete query decisions. Empty retrieval produces an intentional empty packet without a model call. `correct_abstain` is abstention recall on cases requiring abstention. `incorrect_abstain` is abstention on cases requiring an answer. Abstention precision divides correct abstentions by all abstentions. Local necessity follows the available complete fact, independent of retrieval errors. Global necessity follows ideal policy behavior below.
- A successful call returns a valid disclosed packet, including an intentional abstention. Failure rate divides failed attempted calls by all attempted calls. Technical route failures before an attempt are counted separately. Structured validity uses received responses, before disclosure filtering. A missing citation or rejected key fails schema validation. An unknown handle can be structurally well formed and still fail ownership. No failed route is scored as an abstention.
- `citation_valid` measures local handle validity where a claim reaches citation checking or a missing/unknown source is detected. `citation_coverage` counts valid nonempty claim packets with citations divided by valid nonempty claim packets. Mandatory citations can make coverage tautological. `citation_relevance` averages the fraction of distinct cited document IDs in G within cited routes having local gold. The micro variant divides matching cited documents by all cited documents in those routes.
- A supported claim requires a relevant citation and equality to a complete local fact. Local unsupported rate uses answered valid routes. A globally supported acceptance requires at least the selected threshold of independently supported votes for that accepted answer. Global `unsupported` conditions on acceptance. `accepted_without_support` divides unsupported acceptances by all complete decisions. This deterministic test measures the designed fact mapping, without establishing general textual entailment.
- Changed consistency counts matched S12 pairs where both versions exactly match their respective different labels, divided by pairs with both decisions complete. It tests more than merely changing the output.

## Federation

Participating clients are the five addressed silos. Responding clients returned validated packets. Voters provided a nonempty claim. The agreement rate is the largest normalized answer group divided by voters and is undefined with no voters. Quorum is whether any group reaches threshold before conflict veto. The reducer rejects every conflicting value for a key regardless of majority. Support counts distinct client owners of accepted evidence, zero on abstention. The support ratio divides by five. Contributions count appearances among those owners. Repeated documents and handles never add a client vote.

Conflict rate counts actual incompatible packet values over complete queries. Conflict accuracy compares that flag to the designed inconsistent records, including missed disagreements caused by retrieval or abstention. `policy_ok` requires abstention for conflict, insufficient independent direct support, no evidence or distributed-only evidence. Otherwise it requires the designated factual answer. Expected support counts complete reference records. Expected dissent counts independent alternate records. The policy target assumes perfect local retrieval and answering, so policy conformance measures the entire system. Threshold replay uses the same approved packets within the original invocation. It does not resend prompts.

## Costs and uncertainty

- All durations use seconds. Index rows record ingestion and construction once per client and corpus version. Retrieval total includes dense encoding and FAISS, lexical scoring and rank fusion as applicable. Missing component intervals indicate skipped work. The fusion timer includes rank combination and row selection, even for a single list. Never sum nested intervals.
- Completion latency measures the chat request. Generation stage includes local resolution, endpoint checks, completion when applicable, validation and packet handling. Aggregation time is measured per threshold. `query_s` adds the five primary retrieval intervals to the sequential primary decision interval. It excludes initialization, construction, scoring and replay. Mean and median use complete observations, nearest-rank p95 requires at least 20. `elapsed_s` is invocation wall time from the staged workload through teardown, excluding report rendering. `setup_s` sums timed notebook preparation stages, excluding smoke and regression. Runner setup and model loading are separate. On resume wall time and resource peaks cover only the current invocation. Restored query measurements keep their original values. Rebuilt indexes for partially resumed groups are included in invocation wall time.
- Tokens sum API-reported counts over attempts. A missing required count makes that total unavailable. Simulated communication sums serialized query bytes sent to each client and approved response packet bytes returned, including routing overhead in that JSON. No response means zero return bytes. Local model traffic, TLS, network bandwidth and training traffic are outside this measure. Replay generates no extra packets.
- Peak host used bytes are machine total minus available. Process-tree RSS can double count shared pages. VRAM MiB and utilization are device-wide samples. Peak readings can miss short spikes. These quantities have different scopes and must not be added.
- Charts show counts or rates with denominators and omit undefined observations. For binary fractions with at least 30 observations, lines show nominal 95% Wilson bounds under an independent Bernoulli approximation. Scenarios, repeated seeds, matched versions and clients share structure. Treat these bounds as descriptive only. No population inference or benchmark claim follows from these synthetic samples.
