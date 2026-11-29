"""Configuration handling for the ExergyNet Python SDK."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional

from .exceptions import ConfigurationError

DEFAULT_BASE_URL = "https://portal.exergynet.org"
DEFAULT_EXPLORER_BASE_URL = "https://explorer-api.exergynet.org"
DEFAULT_CONNECT_TIMEOUT = 10.0
DEFAULT_READ_TIMEOUT = 60.0
DEFAULT_MAX_RETRIES = 2


def mask_secret(value: Optional[str]) -> str:
    """Return a non-reversible masked representation of a credential."""
    if not value:
        return "<unset>"
    if len(value) <= 12:
        return "***"
    return f"{value[:6]}...{value[-4:]}"


@dataclass(frozen=True)
class ClientConfig:
    """Immutable configuration for ExergyNet clients."""

    api_key: Optional[str] = field(default=None, repr=False)
    base_url: str = DEFAULT_BASE_URL
    explorer_base_url: str = DEFAULT_EXPLORER_BASE_URL
    connect_timeout: float = DEFAULT_CONNECT_TIMEOUT
    read_timeout: float = DEFAULT_READ_TIMEOUT
    max_retries: int = DEFAULT_MAX_RETRIES
    verify_ssl: bool = True
    user_agent: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.base_url.startswith(("https://", "http://")):
            raise ConfigurationError("base_url must begin with https:// or http://")
        if not self.explorer_base_url.startswith(("https://", "http://")):
            raise ConfigurationError("explorer_base_url must begin with https:// or http://")
        if self.connect_timeout <= 0 or self.read_timeout <= 0:
            raise ConfigurationError("Timeouts must be strictly positive")
        if self.max_retries < 0 or self.max_retries > 5:
            raise ConfigurationError("max_retries must be between 0 and 5")

    def __repr__(self) -> str:
        return (
            f"ClientConfig(base_url={self.base_url!r}, "
            f"explorer_base_url={self.explorer_base_url!r}, "
            f"api_key={mask_secret(self.api_key)!r}, "
            f"connect_timeout={self.connect_timeout}, "
            f"read_timeout={self.read_timeout}, "
            f"max_retries={self.max_retries}, "
            f"verify_ssl={self.verify_ssl})"
        )

    @classmethod
    def from_env(
        cls,
        *,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        explorer_base_url: Optional[str] = None,
        connect_timeout: float = DEFAULT_CONNECT_TIMEOUT,
        read_timeout: float = DEFAULT_READ_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        verify_ssl: bool = True,
        user_agent: Optional[str] = None,
    ) -> "ClientConfig":
        resolved_key = api_key if api_key is not None else os.environ.get("EXERGYNET_API_KEY")
        if resolved_key is not None:
            resolved_key = resolved_key.strip() or None
        resolved_base = (
            base_url
            or os.environ.get("EXERGYNET_BASE_URL")
            or DEFAULT_BASE_URL
        ).rstrip("/")
        resolved_explorer = (
            explorer_base_url
            or os.environ.get("EXERGYNET_EXPLORER_BASE_URL")
            or DEFAULT_EXPLORER_BASE_URL
        ).rstrip("/")
        return cls(
            api_key=resolved_key,
            base_url=resolved_base,
            explorer_base_url=resolved_explorer,
            connect_timeout=connect_timeout,
            read_timeout=read_timeout,
            max_retries=max_retries,
            verify_ssl=verify_ssl,
            user_agent=user_agent,
        )
