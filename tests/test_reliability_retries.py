"""Reliability, timeout, and idempotency-safe retry tests."""

from __future__ import annotations

import httpx
import pytest

from exergynet import ExergyNetClient, RequestTimeoutError, ServerError


def test_get_retries_on_503_then_succeeds():
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(503, json={"error": "temporary"})
        return httpx.Response(200, json={"ok": True})

    client = ExergyNetClient(
        max_retries=2,
        transport=httpx.MockTransport(handler),
    )
    res = client.health()
    assert res.ok is True
    assert calls == 2


def test_post_never_retries_without_idempotency_key():
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(503, json={"error": "upstream unavailable"})

    client = ExergyNetClient(
        api_key="sk-exergy-0123456789abcdef0123456789abcdef",
        max_retries=2,
        transport=httpx.MockTransport(handler),
    )
    with pytest.raises(ServerError):
        client.chat_completions(
            model="vanguard-standard",
            messages=[{"role": "user", "content": "hi"}],
        )
    assert calls == 1


def test_post_with_idempotency_key_can_retry():
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        assert request.headers["Idempotency-Key"] == "idem-123"
        if calls == 1:
            return httpx.Response(503, json={"error": "retry"})
        return httpx.Response(
            200,
            json={
                "id": "chatcmpl-retry",
                "model": "vanguard-standard",
                "choices": [{"index": 0, "message": {"role": "assistant", "content": "ok"}}],
            },
        )

    client = ExergyNetClient(
        api_key="sk-exergy-0123456789abcdef0123456789abcdef",
        max_retries=2,
        transport=httpx.MockTransport(handler),
    )
    resp = client.chat_completions(
        model="vanguard-standard",
        messages=[{"role": "user", "content": "hi"}],
        idempotency_key="idem-123",
    )
    assert resp.choices[0].message.content == "ok"
    assert calls == 2


def test_timeout_raises_request_timeout_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    client = ExergyNetClient(max_retries=0, transport=httpx.MockTransport(handler))
    with pytest.raises(RequestTimeoutError):
        client.health()
