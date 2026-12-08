"""Independently reproducible ExergyNet Settlement-as-a-Service integration example.

Demonstrates:
1. Public tariff discovery & quote simulation (no API key required)
2. Authenticated obligation submission (`mode="sandbox"` or `"production"`)
3. Settlement status & cryptographic Merkle inclusion receipt lookup
4. CSV reconciliation export

Usage:
    python examples/settlement_saas.py                # Public health, tariffs, quote
    EXERGYNET_API_KEY=sk-exergy-... python examples/settlement_saas.py --ingest
"""

from __future__ import annotations

import os
import sys
import time

from exergynet import ExergyNetClient


def main() -> None:
    base_url = os.environ.get("EXERGYNET_BASE_URL", "https://portal.exergynet.org")
    api_key = os.environ.get("EXERGYNET_API_KEY", "")
    run_ingest = "--ingest" in sys.argv
    mode = "production" if "--production" in sys.argv else "sandbox"

    # Public read/quote client works without credentials when auth is not called
    client = ExergyNetClient(
        api_key=api_key or "sk-exergy-public-quote-only-00000000",
        base_url=base_url,
    )
    with client:
        health = client.settlement_health()
        print("Settlement health:", health.status, "contract:", health.settlement_contract)

        tariffs = client.settlement_tariffs()
        print("Active tariffs:", [t["tariff_id"] for t in tariffs.tariffs])

        quote = client.settlement_quote(
            obligation_count=10_000,
            gross_value_per_obligation_micro=10_000,
            tariff_id="saas_per_ob_v1",
        )
        print("10k-obligation quote:", quote.quote)

        if not run_ingest:
            print("Pass --ingest with EXERGYNET_API_KEY set to test obligation submission.")
            return
        if not api_key:
            raise SystemExit("EXERGYNET_API_KEY is required for --ingest")

        ts = int(time.time())
        batch = client.settlement_ingest(
            idempotency_key=f"sdk-example-{ts}",
            tariff_id="saas_per_ob_v1",
            mode=mode,
            obligations=[
                {
                    "external_obligation_id": f"x402-call-{ts}-1",
                    "source_platform": "x402",
                    "subject_ref": "agent-router-01",
                    "counterparty_ref": "api-provider-01",
                    "gross_value_micro": 50_000,
                },
                {
                    "external_obligation_id": f"depin-epoch-{ts}-2",
                    "source_platform": "depin",
                    "subject_ref": "gateway-node-07",
                    "counterparty_ref": "network-clearing",
                    "gross_value_micro": 25_000,
                },
            ],
        )
        print(
            "Ingested batch:",
            batch.batch_id,
            "status:",
            batch.status,
            "fee_usd:",
            batch.service_fee_usd,
        )

        ob_id = batch.obligations[0]["id"]
        status = client.settlement_status(ob_id)
        print("Obligation status:", status.kind, status.obligation["settlement_status"])

        receipt = client.settlement_receipt(ob_id)
        print(
            "Merkle verified:",
            receipt.receipt["merkle_verified"],
            "root:",
            receipt.receipt["batch_merkle_root"],
        )

        export = client.settlement_export(format="csv", batch_id=batch.batch_id)
        print("CSV reconciliation rows:", export.record_count)
        print(export.csv_text)


if __name__ == "__main__":
    main()
