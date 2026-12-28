# Track A · Model-free citation-order gate

28 December 2026 · **MODEL_FREE_SERVER_GATE_PASS** for the pinned native
text path. The [separate authorization](TRACK_A_CITATION_BEHAVIOR.md#single-use-authorization)
for the [frozen comparison](TRACK_A_CITATION_FIRST.md) remains unused.
The model-free check establishes sampler constraints. Live emission
still requires the two manually gated admission probes.

## Evidence

- The supplied manifest (SHA-256 `d936bdc2f79aa1d2855749d69eb0eda0d70ad990caa514447f761b1dfb827f87`)
  verified 20 files. All 31 compiler inputs matched the pinned source.
  Both ordered schema arrays matched the project byte for byte. One
  reproduction matched all 910 component expectations, ten GBNF files
  and the result JSON. In each pair only the claim rule changed order.
  This component builds the response subgrammar and aborts on tokenization.
- The independent [CPU harness](../../tests/grammar_path/verify.py) verified
  llama.cpp b13435 at `0c93da0d76cbbb62489684e048407cfeff73bd31` and
  the entire local [Qwen3-8B Q4_K_M file](../../configs/baselines/i6_clean_v1.yaml)
  against `a7676d257b10f3ce23aedba45e64ba61a5aa295f0009d87c5627f6c026a8f35f`.
  Only metadata and vocabulary were initialized, with allocation of
  tensor data and mapping disabled. No weight load or inference context.
- The [native check](../../tests/grammar_path/gate.cpp) used v4-shaped
  HTTPX request bytes and five invented prefix lengths outside the study.
  The embedded default Jinja template matched the loaded source, with
  no tool template, dedicated handler or pure-content override. Differential
  autoparsing was active with reasoning and thinking disabled.
- For each length, control–treatment–control then treatment–control–treatment
  reused one template in one process. All 30 rendered prompts and complete
  token-ID vectors matched within length, including the messages-only
  fitting path. No text or IDs were exported.
- All 30 task handoffs carried the session grammar, eager with no triggers.
  The sampler's application predicate was true. Clones of its initialized,
  prefilled grammar masked fixed token candidates. End-of-generation was
  permitted for complete examples only. **2,730/2,730** expectations passed,
  including both whitespace layouts, every valid label, invalid labels
  among P0–P6, all six claim permutations, common empty and next-key
  prefixes. Only the intended initial among v, s and k survived after
  key. These are repeated constraint checks, without sampled responses.

The ten effective grammars were distinct and stable through switching and
a clean rebuild. SHA-256 of their lowercase SHA-256 hex lines, each with LF,
ordered by length then control first, was
`f691754bf6933c474a988f244d993ad56c82e69bdb101c5a7f642d8f9432e7ab`.
Keep the [two ordered schema identities](TRACK_A_CITATION_FIRST.md#what-the-client-actually-does)
separate from the sorted v4 seal. No change to runtime or protocol.

## Source boundary

At the pinned revision, the check follows `tools/server/server-context.cpp`
6104–6121 and 5423–5454 using the actual `oaicompat_chat_params_parse`,
`tokenize_chat_prompt`, completion schema evaluator and task/session
handoff. It mirrors relevant [launch settings](../../src/fedrag/kaggle.py)
directly and calls `common_sampler_init` as at line 2111. Template
analysis is reused, while the response grammar and sampler are built
per request. RAM and prompt reuse are disabled. The CUDA 12.8 release
workflow and source fallback leave LLGuidance off by default. The
effective grammar also lacked its dispatch prefix. The native filter
is the one used in `common/sampling.cpp` 614–691.

This exercises pinned source on CPU, without a listener, scheduler,
GPU binary or decode loop. Unused network and media entry points abort.
Actual token emission and behavioral benefit remain unobserved. The
historical v4 failure and rejection of evidence reordering stand.

## Reproduction

From the project root on Linux with GNU Make, binutils and GCC/G++ 15.2,
set G to the external package, L to an existing clean pinned source tree,
M to the matching local GGUF and OUT to a new temporary output path.
Keep all four outside Git.

```bash
(cd "$G" && sha256sum -c SHA256SUMS)
(cd "$L" && sha256sum -c "$G/llama-inputs.sha256")
bash run run --offline --frozen --no-sync python "$G/reproduce.py" "$L" "$OUT"
diff -qr "$G/evidence" "$OUT"
bash run run --offline --frozen --no-sync python tests/grammar_path/verify.py "$L" "$M"
bash run run --offline --frozen --no-sync python scripts/track_a.py plan --arch-b
```
