"""Synchronous client tests with httpx.MockTransport."""

from __future__ import annotations

import json

import httpx

from exergynet import ExergyNetClient


def _mock_client(handler):
    return ExergyNetClient(
        api_key="sk-exergy-unit-test-dummy-token-0000",
        transport=httpx.MockTransport(handler),
    )


def test_health_and_discovery_unauthenticated():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.method, str(request.url)))
        if request.url.path == "/health":
            return httpx.Response(200, json={"ok": True, "service": "biological_proxy"})
        if request.url.path == "/api/l0/stats":
            return httpx.Response(
                200,
                json={
                    "ok": True,
                    "network": "exergynet-l0-testnet",
                    "latest_block_number": 65193950,
                },
            )
        if request.url.path == "/api/v1/state":
            return httpx.Response(200, json={"active_nodes": 0, "chain_id": 8453})
        return httpx.Response(404)

    with ExergyNetClient(transport=httpx.MockTransport(handler)) as client:
        h = client.health()
        assert h.ok is True
        stats = client.l0_stats()
        assert stats.latest_block_number == 65193950
        state = client.explorer_state()
        assert state["chain_id"] == 8453

    assert seen[2][1].startswith("https://explorer-api.exergynet.org/")


def test_xlmp_ingest_and_zk_query():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"].startswith("Bearer sk-exergy-")
        if request.url.path == "/api/xlmp/ingest":
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "hollow_object": {
                        "xlmp_root": "abc123",
                        "shard_count": 2,
                        "byte_size": 128,
                    },
                },
            )
        if request.url.path == "/api/xlmp/zk-query":
            body = json.loads(request.content.decode())
            assert body["xlmp_root"] == "abc123"
            return httpx.Response(
                200,
                json={
                    "journal": {
                        "status": "found",
                        "result": "42",
                        "confidence": 0.95,
                        "zk_sealed": False,
                    },
                    "seal": {
                        "sha256_integrity": True,
                        "groth16_proof_status": "not_started",
                        "groth16_verified": False,
                    },
                },
            )
        return httpx.Response(404)

    with _mock_client(handler) as client:
        ing = client.xlmp_ingest("hello world", filename="hello.txt")
        assert ing.root == "abc123"
        q = client.xlmp_zk_query(xlmp_root=ing.root, query="what is the answer")
        assert q.journal is not None and q.journal.result == "42"
        assert q.seal is not None and q.seal.sha256_integrity is True


def test_vanguard_chat_completions_and_extract():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/chat/completions":
            return httpx.Response(
                200,
                headers={"x-request-id": "req_001"},
                json={
                    "id": "chatcmpl-1",
                    "object": "chat.completion",
                    "model": "vanguard-standard",
                    "choices": [
                        {
                            "index": 0,
                            "message": {"role": "assistant", "content": "OK"},
                            "finish_reason": "stop",
                        }
                    ],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 2, "total_tokens": 12},
                },
            )
        if request.url.path == "/v1/extract":
            return httpx.Response(200, json={"extraction": {"blood_pressure": "120/80"}})
        return httpx.Response(404)

    with _mock_client(handler) as client:
        resp = client.chat_completions(
            model="vanguard-standard",
            messages=[{"role": "user", "content": "ping"}],
        )
        assert resp.request_id == "req_001"
        assert resp.choices[0].message.content == "OK"
        ext = client.extract(
            text="BP 120/80",
            schema={"blood_pressure": "string"},
            domain="clinical",
        )
        assert ext.extraction["blood_pressure"] == "120/80"


def test_vanguard_chat_completions_architecture_header():
    seen_arch = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_arch.append(request.headers.get("x-exergynet-architecture"))
        return httpx.Response(
            200,
            json={
                "id": "chatcmpl-gen1",
                "object": "chat.completion",
                "model": "vanguard-pro",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": "GEN1_OK"},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 5, "completion_tokens": 2, "total_tokens": 7},
            },
        )

    with _mock_client(handler) as client:
        resp = client.chat_completions(
            model="vanguard-pro",
            messages=[{"role": "user", "content": "ping"}],
            architecture="gen1",
        )
        assert resp.choices[0].message.content == "GEN1_OK"
        assert seen_arch == ["gen1"]
