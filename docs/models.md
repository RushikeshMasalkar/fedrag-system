# Model register

[configs/models.yaml](../configs/models.yaml) pins each Hub repository, immutable SHA, model-card license, hidden dimension and config max_position_embeddings checked via the Hub API and revision-specific config.json. The tokenizer comes from that same snapshot. Generator and reranker hidden dimensions are internal widths. They are never indexed. Processor limits and usable contexts can be lower. All Hub downloads are opt-in. No runtime remote fallback.

| Profile | Tokenizer and inference | Use |
|---|---|---|
| [base](https://huggingface.co/BAAI/bge-base-en-v1.5) and [small](https://huggingface.co/BAAI/bge-small-en-v1.5) | BERT WordPiece, 512 tokens, normalized embeddings | Trainable. Query prefix “Represent this sentence for searching relevant passages” followed by colon and space. Documents have no prefix. |
| [embedding](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | Qwen byte-level BPE, 32768 positions | Frozen. Instruct and Query prefix for queries, plain document encoding |
| [reranker](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B) | Qwen BPE, 40960 config positions | Local yes/no next-token scoring, one pair at a time |
| [generator](https://huggingface.co/Qwen/Qwen3-8B) | Qwen BPE, 40960 config positions | Frozen greedy chat, thinking disabled, JSON claims |

Use fedrag fetch-model --model KEY for each selected component. Cache native weights without quantization. Transformers causal loading uses the saved dtype. Sentence Transformers uses its default PyTorch precision. Local endpoint precision and revision must be recorded by the operator. The ID check cannot attest the loaded file. The test encoder uses 128 normalized hashing features and a learned square projection initialized to identity. It has no external weights. Hardware estimates are in [compute requirements](compute-requirements.md).
