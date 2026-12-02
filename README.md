# ExergyNet Python SDK (`exergynet`)

Official Python integration client for **ExergyNet** — external infrastructure for persistent state, bounded evidence retrieval, governed context delivery, and Vanguard OpenAI-compatible inference.

Licensed under Apache-2.0. Maintained by EDT INC (`ai@exergynet.org`).

## Installation

```bash
pip install exergynet
```

## Capabilities (Aligned to Portal OpenAPI v2.1.0)

- **Authentication & Account**: `auth_register`, `auth_login`, `auth_me`, `auth_rotate_key`, `developer_me`, `developer_stats`
- **xLMP Persistent State & Proofs**: `xlmp_ingest`, `xlmp_query`, `xlmp_zk_query`, `xlmp_governed_query`, `xlmp_prove`, `xlmp_proof_status`, `vault_list`, `vault_content`
- **Vanguard Inference**: `chat_completions` (OpenAI-compatible `vanguard-standard`, `vanguard-pro`, `vanguard-ultra`), `extract`
- **Omega Agent Control & Discovery**: `omega_overview`, `omega_models`, `omega_agents`, `omega_create_agent`, `omega_budget_intents`, `omega_create_budget_intent`
- **Public Read-Only Telemetry & Discovery**: `health`, `services_catalog`, `l0_stats`, `l0_transactions`, `explorer_state`, `nodes_map`
- **AERIS Witness**: `aeris_witness`

## Quickstart

```python
import os
from exergynet import ExergyNetClient

client = ExergyNetClient(
    api_key=os.environ["EXERGYNET_API_KEY"],
    base_url=os.environ.get("EXERGYNET_BASE_URL", "https://portal.exergynet.org"),
)

# 1. Check account & USDC balance
profile = client.developer_me()
print(profile.id, profile.usdc_balance_usd)

# 2. Ingest persistent memory and query with bounded context
ingested = client.xlmp_ingest(b"Project telemetry...", filename="notes.txt")
reply = client.xlmp_zk_query(
    xlmp_root=ingested.hollow_object.xlmp_root,
    query="Summarize key telemetry findings",
)
print(reply.journal.result, reply.seal.sha256_integrity)

# 3. Call Vanguard inference
completion = client.chat_completions(
    model="vanguard-standard",
    messages=[{"role": "user", "content": "Hello from ExergyNet"}],
)
print(completion.choices[0].message.content)
print(completion.usage)
```

Async usage is available via `AsyncExergyNetClient`.

## Security & Reliability

- Credentials are read from explicit arguments or `EXERGYNET_API_KEY` and are never logged or included in `repr()`.
- TLS verification is enabled by default.
- Explicit connect/read timeouts are enforced on every request.
- Safe, idempotent `GET` requests use bounded retries on transient `429`/`503`/transport errors; non-idempotent `POST` mutations (inference, ingest, proof triggers, billing/budget intents) are **never** automatically retried unless an explicit idempotency key is provided and supported by the endpoint.

## Verified Benchmarks

- **EDT-BENCH-005-PIQ & EPIES-001-v1.1-RC1 (2026-12-02):** Competitive memory architecture evaluation on LongMemEval-S (`n=500`) and open candidate evaluation standard (`pip install exergynet-gbench==0.2.1`, `exergynet-epies`) — [DOI: 10.5281/zenodo.24763046](https://doi.org/10.5281/zenodo.24763046) · [Report & 5-Axis Leaderboards](https://exergynet.org/research-edt-bench-005-piq.html) · [Developer Onboarding](https://exergynet.org/epies-001-onboarding.html) · [GitHub Standard & Validator](https://github.com/ezumba/exergynet-research/tree/main/standards/EPIES-001) · [Hugging Face Dataset](https://huggingface.co/datasets/exergynet/ExergyNet-EPIES-001-EDT-BENCH-005-PIQ) · [Evidence Explorer](https://huggingface.co/spaces/exergynet/ExergyNet-Evidence-Explorer)
- **EDT-BENCH-003-GBENCH (2026-11-29):** Controlled matched-model evaluation on LongMemEval-S (`n=500`, `vanguard-pro`) executed via `gbench==0.5.0.post1` using `exergynet==0.1.0` and `exergynet-gbench==0.1.0`. The governed experimental arm uses ExergyNet's published persistent-context integration to prepare question-specific context, followed by inference through the same Vanguard Pro serving interface used by the conventional comparison arm — [DOI: 10.5281/zenodo.24685204](https://doi.org/10.5281/zenodo.24685204) · [Report](https://exergynet.org/research-edt-bench-003.html) · [GitHub](https://github.com/ezumba/exergynet-research/tree/main/benchmarks/EDT-BENCH-003) · [Hugging Face](https://huggingface.co/datasets/exergynet/ExergyNet-LongMemEval-S-EDT-BENCH-003-gBench) · [Evidence Explorer](https://huggingface.co/spaces/exergynet/ExergyNet-Evidence-Explorer)

## External Engagement

Maintained by **EDT INC** (`ai@exergynet.org`).
