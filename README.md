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
- **Settlement-as-a-Service (SaaS)**: `settlement_health`, `settlement_tariffs`, `settlement_quote`, `settlement_ingest`, `settlement_list`, `settlement_status`, `settlement_receipt`, `settlement_export` (`FEE_ONLY_AGGREGATION` live; third-party principal custody gated)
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

# 3. Call Vanguard inference (GEN0 default, or opt in to global GEN1 executable cognition)
completion = client.chat_completions(
    model="vanguard-standard",
    messages=[{"role": "user", "content": "Hello from ExergyNet"}],
    architecture="gen1",  # Optional: "gen0" (default) or "gen1"
)
print(completion.choices[0].message.content)
print(completion.usage)
```

Async usage is available via `AsyncExergyNetClient`.

## Settlement-as-a-Service Quickstart

```python
import os
from exergynet import ExergyNetClient

with ExergyNetClient(api_key=os.environ["EXERGYNET_API_KEY"]) as client:
    quote = client.settlement_quote(obligation_count=10_000, tariff_id="saas_per_ob_v1")
    print(quote.quote["service_fee_usd"])

    batch = client.settlement_ingest(
        idempotency_key="epoch-2026-12-08-001",
        tariff_id="saas_per_ob_v1",
        mode="sandbox",  # Use "production" with purchased cash balance for live fee capture
        obligations=[
            {
                "external_obligation_id": "x402-call-001",
                "source_platform": "x402",
                "subject_ref": "agent-alpha",
                "counterparty_ref": "api-gateway",
                "gross_value_micro": 50_000,
            }
        ],
    )
    receipt = client.settlement_receipt(batch.obligations[0]["id"])
    assert receipt.receipt["merkle_verified"] is True
```

See `examples/settlement_saas.py` for the full lifecycle including CSV reconciliation export.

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


<!-- EXERGYNET_BUILD_AND_EVALUATE -->
## Build & Evaluate with ExergyNet

1. **Verified Developer Account (`$2.00` Automatic Introductory Credit):** [portal.exergynet.org/?mode=register](https://portal.exergynet.org/?mode=register&src=github&repo=exergynet-python) (`SIGNUP_PROMO_2026_11`, no manual approval; Stripe Checkout `$5.00` min replenishment).
2. **Install ExergyCode CLI/TUI (`1.0.0-exergycode.4-007e.1`, SHA-256 verified):**
   - Linux / WSL2: `curl -fsSL https://portal.exergynet.org/downloads/exergycode/install.sh | bash`
   - Windows PowerShell: `irm https://portal.exergynet.org/downloads/exergycode/install.ps1 | iex`
3. **Commercial Inference (`/v1`) & Persistent Memory (`/api/xlmp/ingest`):**
   - Python SDK: `pip install exergynet==0.1.1` (`https://portal.exergynet.org/v1`)
   - Local MCP memory (`2.1.1` on npm): `npx -y @lnes/vanguard-memory-node`
4. **Independent EPIES-001 Evaluation (`0` external E4 submissions to date):**
   - `pip install exergynet-gbench==0.2.1` · [EPIES-001 Standard](https://exergynet.org/epies.html) · [Evaluator Console](https://eval.exergynet.org/evaluator?src=github&repo=exergynet-python)
5. **Enterprise Engagement (EDT INC):** [exergynet.org/enterprise.html](https://exergynet.org/enterprise.html) · `ai@exergynet.org`
