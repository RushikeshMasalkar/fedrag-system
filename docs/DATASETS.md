# Dataset register and preparation

Run commands from the repository root. Downloads are manual and can be large. scripts/download.py streams a selected file, writes a SHA-256 sidecar, supports --url for an authorized alternative and --sha256 for expected integrity. Verify legacy HTTP downloads independently. A prepare or run computes raw file hashes, assignment checksums, held-out digest, document counts and training counts in the private manifest. Keep raw and client data on trusted local storage. Version labels describe expected releases. Check the hashes against your own archive.

## HotpotQA

[Yang et al., HotpotQA](https://hotpotqa.github.io/), CC BY-SA 4.0 for the dataset and processed Wikipedia. Use train v1.1 and development fullwiki v1 JSON arrays. Keep the blind test split separate. Run these only when ready for the downloads.

```bash
bash run run --no-sync python scripts/download.py hotpot/train.json
bash run run --no-sync python scripts/download.py hotpot/dev.json
fedrag run -c configs/laptop.yaml
```

Alternatively place the files at data/raw/hotpot/train.json and dev.json. For small fixtures retain the same JSON schema. Context-only trials may lack supporting documents. For the full corpus unpack the [processed Wikipedia](https://github.com/hotpotqa/hotpot) introductory-text JSONL bz2 shards under data/raw/hotpot/wiki and set fullwiki=true and limit=null. Titles link questions to documents and sentence indices. The allocator can split supporting documents. Full preprocessing keeps the document map in memory and needs a large host.

## FeB4RAG

[FeB4RAG authors](https://github.com/ielab/FeB4RAG/tree/b0fe9e19eddac3586fd54d30aebbb5d3d0d72118/dataset), repository Apache-2.0. The upstream [BEIR resources](https://github.com/beir-cellar/beir) have separate terms, including restricted collections. Obtain each under its own permissions. No blanket corpus redistribution license is assumed.

```bash
bash run run --no-sync python scripts/download.py feb
fedrag run -c configs/feb.yaml
```

The script fetches engine CSV, request TSV, request mapping and selection/merging qrels. Place the original BEIR corpus.jsonl files in data/raw/feb/corpora/<engine name>/. Use the 16 names from engines.csv. Workers represent resources, with no institutional assumption or repartitioning. Set limit=null for all records. The smoke limit truncates both requests and each corpus. Native request and document IDs are preserved in offline TREC runs. The baseline ranks engines by maximum BM25 score and interleaves local ranks for merging. This differs from replaying released best-engine outputs. RS metrics follow [FW-eval-RS.py](https://github.com/ielab/FeB4RAG/blob/main/dataset/eval_script/FW-eval-RS.py). Cross-check with that script using RS.run, BEIR-QRELS-RS.txt and the trec_eval directory as positional arguments. Evaluate RM.run against BEIR-QRELS-RM.txt with trec_eval.

## Natural Questions

[Kwiatkowski et al., Google Natural Questions](https://ai.google.com/research/NaturalQuestions/download), CC BY-SA 3.0. The v1.0 simplified training file goes in data/raw/nq/train.jsonl.gz. Place original-format development shards in dev-00.jsonl.gz through dev-04.jsonl.gz in the same folder. The download script accepts nq/train.jsonl.gz or individual nq/dev-00.jsonl.gz keys. Anonymous storage access returned 403 during development. Use the official authenticated download route if necessary.

The adapter indexes pages and extracts yes/no or short answers from token offsets before stripping markup. It retains answerable examples, accepts alternative annotations and joins multiple spans. This is an open QA subset, separate from official long-answer scoring. Run fedrag run -c configs/nq.yaml. No test labels are used.

For both QA adapters, limit applies per file. Training excludes held IDs and normalized evaluation question text. A stable hash reserves approximately 10% of remaining questions for local validation. Shared corpus documents may occur across splits. The development questions never enter the training loss.
