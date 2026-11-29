"""Low-level HTTP helpers, safe logging, and retry policy for ExergyNet SDK."""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

import httpx

from ._version import __version__
from .config import ClientConfig
from .exceptions import (
    AuthenticationError,
    ConflictError,
    ExergyNetError,
    ForbiddenError,
    NotFoundError,
    PaymentRequiredError,
    RateLimitError,
    RequestTimeoutError,
    ServerError,
    TransportError,
    ValidationError,
)

logger = logging.getLogger("exergynet")

RETRYABLE_STATUSES = frozenset({429, 502, 503, 504})
SAFE_IDEMPOTENT_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def build_headers(
    config: ClientConfig,
    *,
    require_auth: bool = False,
    extra_headers: Optional[Dict[str, str]] = None,
) -> Dict[str, str]:
    headers: Dict[str, str] = {
        "User-Agent": config.user_agent or f"exergynet-python/{__version__}",
        "Accept": "application/json",
    }
    if config.api_key:
        headers["Authorization"] = f"Bearer {config.api_key}"
    elif require_auth:
        raise AuthenticationError(
            "EXERGYNET_API_KEY is not configured; provide api_key or set EXERGYNET_API_KEY."
        )
    if extra_headers:
        headers.update(extra_headers)
    return headers


def redact_headers(headers: Dict[str, str]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for k, v in headers.items():
        if k.lower() in {"authorization", "x-api-key", "payment-signature"}:
            out[k] = "<REDACTED>"
        else:
            out[k] = v
    return out


def parse_retry_after(headers: httpx.Headers) -> Optional[float]:
    raw = headers.get("Retry-After")
    if not raw:
        return None
    try:
        return max(0.0, float(raw))
    except ValueError:
        return None


def is_retryable_request(
    method: str,
    *,
    status_code: Optional[int] = None,
    idempotency_key: Optional[str] = None,
) -> bool:
    """Only retry safe HTTP methods or explicit idempotent requests."""
    upper = method.upper()
    if upper not in SAFE_IDEMPOTENT_METHODS and not idempotency_key:
        return False
    if status_code is None:
        return True
    return status_code in RETRYABLE_STATUSES


def raise_for_response(response: httpx.Response) -> None:
    if 200 <= response.status_code < 300:
        return

    req_id = response.headers.get("x-request-id") or response.headers.get("request-id")
    body: Any = None
    msg = f"HTTP {response.status_code}"
    err_code: Optional[str] = None
    try:
        body = response.json()
        if isinstance(body, dict):
            if isinstance(body.get("error"), dict):
                err_code = body["error"].get("type") or body["error"].get("code")
                msg = body["error"].get("message") or msg
            else:
                msg = str(body.get("error") or body.get("detail") or body.get("message") or msg)
                err_code = body.get("code")
    except ValueError:
        text = response.text.strip()
        if text:
            msg = text[:300]

    kwargs = {
        "status_code": response.status_code,
        "request_id": req_id,
        "error_code": err_code,
        "body": body,
    }

    code = response.status_code
    if code in (400, 422):
        raise ValidationError(msg, **kwargs)
    if code == 401:
        raise AuthenticationError(msg, **kwargs)
    if code == 402:
        raise PaymentRequiredError(msg, **kwargs)
    if code == 403:
        raise ForbiddenError(msg, **kwargs)
    if code == 404:
        raise NotFoundError(msg, **kwargs)
    if code == 409:
        raise ConflictError(msg, **kwargs)
    if code == 429:
        raise RateLimitError(msg, retry_after=parse_retry_after(response.headers), **kwargs)
    if code >= 500:
        raise ServerError(msg, **kwargs)
    raise ExergyNetError(msg, **kwargs)


def map_httpx_exception(exc: Exception) -> ExergyNetError:
    if isinstance(exc, httpx.TimeoutException):
        return RequestTimeoutError(f"Request timed out: {exc}")
    if isinstance(exc, httpx.HTTPError):
        return TransportError(f"HTTP transport error: {exc}")
    return TransportError(str(exc))
