"""Settlement-as-a-Service (EDT-SINK-009) SDK unit tests (sync & async)."""

from __future__ import annotations

import asyncio
import json

import httpx
import pytest

from exergynet import AsyncExergyNetClient, ExergyNetClient, ValidationError


def test_settlement_sync_lifecycle():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/settlement/health":
            return httpx.Response(200, json={"ok": True, "status": "READY", "chain_id": 8453})
        if request.url.path == "/v1/settlement/tariffs":
            return httpx.Response(
                200,
                json={
                    "ok": True,
                    "tariffs": [{"tariff_id": "saas_per_ob_v1", "fee_per_obligation_micro": "100"}],
                },
            )
        if request.url.path == "/v1/settlement/quote":
            body = json.loads(request.content.decode())
            assert body["obligation_count"] == 10000
            return httpx.Response(200, json={"ok": True, "quote": {"service_fee_usd": "1.000000"}})
        if request.url.path == "/v1/settlement/obligations" and request.method == "POST":
            assert request.headers["Idempotency-Key"] == "idem-sdk-1"
            body = json.loads(request.content.decode())
            assert body["obligations"][0]["external_obligation_id"] == "ext-1"
            return httpx.Response(
                201,
                json={
                    "ok": True,
                    "ingested": True,
                    "batch_id": "0xbatch1",
                    "batch_merkle_root": "0xroot1",
                    "obligation_count": 1,
                    "service_fee_micro": "100",
                    "obligations": [{"id": "ob-1", "external_obligation_id": "ext-1"}],
                },
            )
        if request.url.path == "/v1/settlement/status/ob-1":
            return httpx.Response(
                200,
                json={"ok": True, "kind": "obligation", "obligation": {"id": "ob-1"}},
            )
        if request.url.path == "/v1/settlement/receipts/ob-1":
            return httpx.Response(
                200,
                json={"ok": True, "receipt": {"obligation_id": "ob-1", "merkle_verified": True}},
            )
        if request.url.path == "/v1/settlement/export":
            if request.url.params.get("format") == "csv":
                return httpx.Response(
                    200,
                    text="obligation_id,service_fee_micro\nob-1,100\n",
                    headers={"Content-Type": "text/csv"},
                )
            return httpx.Response(
                200,
                json={"ok": True, "record_count": 1, "records": [{"obligation_id": "ob-1"}]},
            )
        return httpx.Response(404)

    with ExergyNetClient(
        api_key="sk-exergy-unit-test-dummy-token-0000",
        transport=httpx.MockTransport(handler),
    ) as c:
        assert c.settlement_health().status == "READY"
        assert c.settlement_tariffs().tariffs[0]["tariff_id"] == "saas_per_ob_v1"
        assert c.settlement_quote(obligation_count=10000).quote["service_fee_usd"] == "1.000000"
        ing = c.settlement_ingest(
            idempotency_key="idem-sdk-1",
            obligations=[
                {
                    "external_obligation_id": "ext-1",
                    "source_platform": "x402",
                    "subject_ref": "agent-1",
                    "counterparty_ref": "api-1",
                    "gross_value_micro": 50000,
                }
            ],
        )
        assert ing.batch_id == "0xbatch1"
        assert c.settlement_status("ob-1").kind == "obligation"
        assert c.settlement_receipt("ob-1").receipt["merkle_verified"] is True
        exp_json = c.settlement_export(format="json")
        assert exp_json.record_count == 1
        exp_csv = c.settlement_export(format="csv")
        assert exp_csv.record_count == 1
        assert "ob-1,100" in (exp_csv.csv_text or "")

        with pytest.raises(ValidationError):
            c.settlement_ingest(obligations=[], idempotency_key="k1")


def test_settlement_async_ingest_and_receipt():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/settlement/obligations":
            return httpx.Response(201, json={"ok": True, "ingested": True, "batch_id": "0xab1"})
        if request.url.path == "/v1/settlement/receipts/0xab1":
            return httpx.Response(200, json={"ok": True, "receipt": {"merkle_verified": True}})
        return httpx.Response(404)

    async def _run() -> None:
        async with AsyncExergyNetClient(
            api_key="sk-exergy-unit-test-dummy-token-0000",
            transport=httpx.MockTransport(handler),
        ) as c:
            ing = await c.settlement_ingest(
                idempotency_key="async-idem-1",
                obligations=[
                    {
                        "external_obligation_id": "ax-1",
                        "source_platform": "depin",
                        "subject_ref": "node-1",
                        "counterparty_ref": "pool-1",
                        "gross_value_micro": 10000,
                    }
                ],
            )
            assert ing.batch_id == "0xab1"
            rcpt = await c.settlement_receipt("0xab1")
            assert rcpt.receipt["merkle_verified"] is True

    asyncio.run(_run())
