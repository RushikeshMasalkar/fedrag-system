# Historical resource checklist

These options belong to the earlier framework. The [offline setup](setup.md) requires none of them. This checklist grants no execution or acquisition authority.

The offline tests and mock demo use local fixtures. The real-model synthetic checks require the corresponding weights. Review [model revisions](models.md), [dataset terms and layouts](datasets.md) and [compute estimates](compute-requirements.md) before selecting any item. Obtain approval for large downloads and long runs. Run only the chosen commands in Ubuntu from the project root.

- [ ] Verify local Windows Qwen3-8B using the [LM Studio checks](workstation-audit.md). Reuse the existing GGUF if suitable.
- [ ] For BGE-small, run `bash run run --no-sync python -m fedrag fetch-model --model small`.
- [ ] For BGE-base, use the same command with `--model base`.
- [ ] For frozen Qwen3 embeddings, select `--model embedding`.
- [ ] For optional local Qwen3 reranking, select `--model reranker`.
- [ ] For native Transformers generation only, select `--model generator`. This is a separate download from the GGUF.
- [ ] Prepare HotpotQA training and development files. Validate a small subset before separately obtaining the processed Wikipedia archive.
- [ ] Prepare FeB4RAG metadata and licensed BEIR resources, retaining each original engine identity.
- [ ] Prepare Natural Questions simplified training and original development shards via the official authenticated source if required.
- [ ] Record exact hashes, licenses, disk use and source versions. Verify small held-out runs before scheduling larger experiments. Keep all weights and raw collections outside version control.
