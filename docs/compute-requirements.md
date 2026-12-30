# Resource estimates

* Laptop demo uses one active training client and a small CPU model. Reserve 3–5 GiB RAM for the environment and tests. WSL sees about 10 GiB here. Leave headroom for Windows. Intel Arc is outside the CUDA profile.
* BGE-small CPU trials can require 4–8 GiB with limited data. Keep batches at one or two. A Q4 8B endpoint may require another 6–10 GiB including context. Avoid memory pressure by separating training and inference.
* BGE-base training with AdamW can use 8–16 GiB VRAM depending on sequence length, positives and batch size. Each 0.6B comparison model at 16-bit needs roughly 1.2 GB for weights alone. Allow 3–6 GiB each. Qwen3-8B native 16-bit needs about 16 GB for weights. Allow 24–48 GiB VRAM when sharing a GPU.
* Dense float32 indexes cost 4 times dimension times chunk count in bytes. Full Wikipedia preprocessing, in-memory BM25, FAISS, clustering, multiple serialized updates and exhaustive overlap checks can require hundreds of GiB RAM and considerable disk and time. Start with subsets and measure. The current evaluator reloads local indexes per query to bound concurrent models. Large-scale throughput is unverified.

For a separate NVIDIA Linux host with a compatible driver use a fresh environment, run bash run sync --locked --extra gpu --extra models --extra evaluation --extra simulation and check CUDA availability before using configs/research.yaml.

```bash
bash run run --no-sync python -c 'import torch; print(torch.__version__,torch.version.cuda); assert torch.cuda.is_available()'
```

Use the [PyTorch installation selector](https://pytorch.org/get-started/locally/) if the locked distribution does not support that host. Record any new environment as a separate replication. No silent CPU fallback occurs.

On this Windows host, lms load qwen3-8b -c 2048 --parallel 1 --estimate-only estimated 5.03 GiB. Check current Windows available physical memory before inference. An installed model can appear in the API inventory while unloaded. The WSL 11 GB memory limit and 12 GB swap are separate from Windows inference capacity. See the [validation checkpoint](validation-history.md).

## Historical resource checklist

These options belong to the earlier framework. The [offline setup](setup.md) requires none of them. This checklist grants no execution or acquisition authority.

The offline tests and mock demo use local fixtures. The real-model synthetic checks require the corresponding weights. Review [model revisions](models.md) and [dataset terms and layouts](datasets.md) before selecting any item. Obtain approval for large downloads and long runs. Run only the chosen commands in Ubuntu from the project root.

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
