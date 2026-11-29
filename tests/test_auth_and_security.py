"""Authentication, credential masking, and error-mapping tests."""

from __future__ import annotations

import httpx
import pytest

from exergynet import (
    AuthenticationError,
    ClientConfig,
    ExergyNetClient,
    ForbiddenError,
    NotFoundError,
    PaymentRequiredError,
    ValidationError,
)
from exergynet._http import redact_headers


def test_secret_masking_in_repr_and_headers():
    secret = "sk-exergy-abcdef1234567890abcdef1234567890"
    cfg = ClientConfig(api_key=secret)
    assert secret not in repr(cfg)
    assert "sk-exe" in repr(cfg)
    client = ExergyNetClient(
        api_key=secret,
        transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"ok": True})),
    )
    assert secret not in repr(client)
    redacted = redact_headers({"Authorization": f"Bearer {secret}", "Accept": "application/json"})
    assert redacted["Authorization"] == "<REDACTED>"
    assert redacted["Accept"] == "application/json"


def test_missing_api_key_fails_closed():
    client = ExergyNetClient(
        api_key="",
        transport=httpx.MockTransport(lambda r: httpx.Response(200, json={})),
    )
    with pytest.raises(AuthenticationError):
        client.developer_me()


def test_http_error_mapping():
    def handler(request: httpx.Request) -> httpx.Response:
        code = int(request.url.path.split("/")[-1])
        return httpx.Response(code, json={"error": f"err_{code}"})

    client = ExergyNetClient(
        api_key="sk-exergy-0123456789abcdef0123456789abcdef",
        max_retries=0,
        transport=httpx.MockTransport(handler),
    )
    with pytest.raises(AuthenticationError):
        client._request("GET", "/401")
    with pytest.raises(PaymentRequiredError):
        client._request("GET", "/402")
    with pytest.raises(ForbiddenError):
        client._request("GET", "/403")
    with pytest.raises(NotFoundError):
        client._request("GET", "/404")
    with pytest.raises(ValidationError):
        client._request("GET", "/400")
