"""Explicit exception hierarchy for the ExergyNet Python SDK."""

from __future__ import annotations

from typing import Any, Optional


class ExergyNetError(Exception):
    """Base exception for all ExergyNet SDK errors."""

    def __init__(
        self,
        message: str,
        *,
        status_code: Optional[int] = None,
        request_id: Optional[str] = None,
        error_code: Optional[str] = None,
        body: Optional[Any] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.request_id = request_id
        self.error_code = error_code
        self.body = body


class ConfigurationError(ExergyNetError):
    """Raised when required SDK configuration or credentials are invalid or missing."""


class ValidationError(ExergyNetError):
    """Raised on HTTP 400/422 or invalid client-side input."""


class AuthenticationError(ExergyNetError):
    """Raised on HTTP 401 when credentials are missing, malformed, or rejected."""


class PaymentRequiredError(ExergyNetError):
    """Raised on HTTP 402 when account balance or x402 payment authorization is insufficient."""


class ForbiddenError(ExergyNetError):
    """Raised on HTTP 403 when the account or key lacks authorization."""


class NotFoundError(ExergyNetError):
    """Raised on HTTP 404 when a requested resource or xlmp_root is not found."""


class ConflictError(ExergyNetError):
    """Raised on HTTP 409 when a resource conflict occurs (e.g., duplicate registration)."""


class RateLimitError(ExergyNetError):
    """Raised on HTTP 429 when rate limits are exceeded."""

    def __init__(
        self,
        message: str,
        *,
        retry_after: Optional[float] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


class ServerError(ExergyNetError):
    """Raised on HTTP 5xx server or gateway errors."""


class TransportError(ExergyNetError):
    """Raised on network or TLS transport failures."""


class RequestTimeoutError(TransportError):
    """Raised when a request exceeds the configured timeout."""
