# Windows LM Studio from Ubuntu

FedRAG uses the Windows LM Studio loopback listener at http://127.0.0.1:1234/v1. Windows and this Ubuntu distribution share a trust boundary for the synthetic demo. Microsoft documents IPv4 localhost access in mirrored mode and the global restart needed after editing the Windows profile configuration. See [WSL networking](https://learn.microsoft.com/en-us/windows/wsl/networking) and [WSL configuration](https://learn.microsoft.com/en-us/windows/wsl/wsl-config).

The [validation checkpoint](validation-history.md) records model identity and measured outcomes. LM Studio exposes its port, LAN access, CORS, authentication and MCP switches under Server Settings. See [LM Studio local server](https://lmstudio.ai/docs/developer/core/server) and [server settings](https://lmstudio.ai/docs/developer/core/server/settings).

Use the existing ignored .env through uv from the project root. LM_STUDIO_BASE_URL selects the numeric loopback API root. LM_STUDIO_MODEL must match a listed ID. This installation lists qwen3-8b. LM_STUDIO_API_KEY is optional and applies only to the local generation client. The project records the checksum label in LM_REVISION. Existing LM_URL and LM_MODEL environments are also supported. Leave synthesis disabled for deterministic aggregation.

```bash
wslinfo --networking-mode
curl -i --noproxy '*' --max-time 5 http://127.0.0.1:1234/v1/models
bash run run --no-sync --env-file .env python scripts/check_lm.py
bash run run --no-sync --env-file .env python scripts/check_lm.py --chat
bash run run --no-sync --env-file .env python -m fedrag run -c configs/demo.yaml --set '{"generator":"endpoint"}'
```

The chat check uses a synthetic marker, temperature zero and a 48-token cap. Model listing can succeed while all models are unloaded. With JIT enabled, check available Windows memory before running either generation command. For connection failures verify mirrored mode, running server, Windows listener and IPv4 curl in order. Inspect active firewall profiles and the WSL Hyper-V policy, then resolve the listener PID with Get-Process. Keep localhost binding throughout.

## Structured generation follow-up

The general endpoint contract uses `prompts/local.v2` plus the unrestricted strict `Output` schema, preserving legitimate multi-claim questions and central synthesis. Callers handling single-answer QA can select `direct_answer=True` on the production generator. That `direct-answer.v1` contract sends a dedicated JSON Schema whose claim key is exactly `{"type":"string","enum":["answer"]}` and limits output to one claim; empty claims remain valid abstention. Returned content is validated against that same specialized Pydantic schema before conversion to `Output` and the silo `Packet`. Every claim needs a supplied opaque citation handle, and `EgressGuard` still runs before packet creation. The endpoint path accepts only a non-empty structured response with `finish_reason="stop"`. Qwen3 endpoint generation alone adds `/no_think`; the Transformers path already disables thinking and unrelated endpoint models receive no Qwen instruction.

An earlier live trial returned the expected answer under a different claim key. The subsequent standalone Qwen3-8B trial with the canonical answer constraint passed the initial answer, changed evidence, abstention and citation checks.

After checking available memory and the local privacy controls, run the opt-in live test separately:

```bash
bash run run --no-sync --env-file .env python scripts/check_qwen.py --confirm-privacy
```
