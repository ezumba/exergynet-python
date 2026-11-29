"""Asynchronous client tests with httpx.MockTransport."""

from __future__ import annotations

import asyncio

import httpx

from exergynet import AsyncExergyNetClient


def test_async_client_flow():
    async def run() -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/health":
                return httpx.Response(200, json={"ok": True})
            if request.url.path == "/developer/me":
                return httpx.Response(
                    200,
                    json={"id": "dev_1", "active": True, "usdc_micro_balance": 1000000},
                )
            if request.url.path == "/v1/chat/completions":
                return httpx.Response(
                    200,
                    json={
                        "id": "chatcmpl-async",
                        "model": "vanguard-standard",
                        "choices": [
                            {"index": 0, "message": {"role": "assistant", "content": "async-ok"}}
                        ],
                        "usage": {"prompt_tokens": 5, "completion_tokens": 2, "total_tokens": 7},
                    },
                )
            return httpx.Response(404)

        async with AsyncExergyNetClient(
            api_key="sk-exergy-0123456789abcdef0123456789abcdef",
            transport=httpx.MockTransport(handler),
        ) as client:
            h = await client.health()
            assert h.ok is True
            me = await client.developer_me()
            assert me.usdc_micro_balance == 1000000
            comp = await client.chat_completions(
                model="vanguard-standard",
                messages=[{"role": "user", "content": "hi"}],
            )
            assert comp.choices[0].message.content == "async-ok"

    asyncio.run(run())
