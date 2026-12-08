"""Synchronous and asynchronous clients for ExergyNet APIs."""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any, Dict, Optional, Sequence, Union

import httpx

from ._http import (
    build_headers,
    is_retryable_request,
    logger,
    map_httpx_exception,
    parse_retry_after,
    raise_for_response,
    redact_headers,
)
from .config import ClientConfig
from .exceptions import ValidationError
from .types import (
    ChatCompletionResponse,
    DeveloperProfile,
    DeveloperStats,
    ExtractResponse,
    HealthResponse,
    L0StatsResponse,
    LoginResponse,
    OmegaAgentsResponse,
    OmegaModelsResponse,
    RegisterResponse,
    RotateKeyResponse,
    ServiceCatalogResponse,
    SettlementExportResponse,
    SettlementHealthResponse,
    SettlementIngestResponse,
    SettlementQuoteResponse,
    SettlementReceiptResponse,
    SettlementStatusResponse,
    SettlementTariffsResponse,
    VaultListResponse,
    XlmpIngestResponse,
    XlmpProofStatusResponse,
    XlmpQueryResponse,
    XlmpZkQueryResponse,
)

DEFAULT_XLMP_IMAGE_ID = "0xb226f60a6a3406e5cd3792b4bbe86ed996e2e2cc8dd31ddbe7989a20a897092d"


def _backoff_seconds(attempt: int, retry_after: Optional[float] = None) -> float:
    if retry_after is not None:
        return min(retry_after, 10.0)
    return min(0.25 * (2**attempt), 4.0)


def _validate_non_empty(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field_name} must be a non-empty string")
    return value


class ExergyNetClient:
    """Synchronous client for ExergyNet Portal & Explorer external APIs."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        explorer_base_url: Optional[str] = None,
        connect_timeout: float = 10.0,
        read_timeout: float = 60.0,
        max_retries: int = 2,
        verify_ssl: bool = True,
        user_agent: Optional[str] = None,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self.config = ClientConfig.from_env(
            api_key=api_key,
            base_url=base_url,
            explorer_base_url=explorer_base_url,
            connect_timeout=connect_timeout,
            read_timeout=read_timeout,
            max_retries=max_retries,
            verify_ssl=verify_ssl,
            user_agent=user_agent,
        )
        timeout = httpx.Timeout(
            connect=self.config.connect_timeout,
            read=self.config.read_timeout,
            write=self.config.read_timeout,
            pool=self.config.connect_timeout,
        )
        self._client = httpx.Client(
            timeout=timeout,
            verify=self.config.verify_ssl,
            transport=transport,
        )

    def __repr__(self) -> str:
        return f"ExergyNetClient(config={self.config!r})"

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "ExergyNetClient":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def _request(
        self,
        method: str,
        path: str,
        *,
        require_auth: bool = True,
        use_explorer: bool = False,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        files: Optional[Dict[str, Any]] = None,
        idempotency_key: Optional[str] = None,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        base = self.config.explorer_base_url if use_explorer else self.config.base_url
        url = f"{base}{path}"
        extra: Dict[str, str] = dict(extra_headers or {})
        if idempotency_key:
            extra["Idempotency-Key"] = idempotency_key
        headers = build_headers(self.config, require_auth=require_auth, extra_headers=extra)
        logger.debug("ExergyNet request %s %s headers=%s", method, url, redact_headers(headers))

        attempt = 0
        while True:
            try:
                response = self._client.request(
                    method,
                    url,
                    headers=headers,
                    params=params,
                    json=json_body,
                    files=files,
                )
            except httpx.HTTPError as exc:
                if (
                    attempt < self.config.max_retries
                    and is_retryable_request(method, idempotency_key=idempotency_key)
                ):
                    time.sleep(_backoff_seconds(attempt))
                    attempt += 1
                    continue
                raise map_httpx_exception(exc) from exc

            if (
                attempt < self.config.max_retries
                and is_retryable_request(
                    method,
                    status_code=response.status_code,
                    idempotency_key=idempotency_key,
                )
            ):
                delay = _backoff_seconds(attempt, parse_retry_after(response.headers))
                time.sleep(delay)
                attempt += 1
                continue

            raise_for_response(response)
            data = response.json()
            if isinstance(data, dict):
                req_id = response.headers.get("x-request-id") or response.headers.get("request-id")
                if req_id and "request_id" not in data:
                    data["request_id"] = req_id
                return data
            return {"data": data}

    # ── Discovery & Public Telemetry ────────────────────────────────────────

    def health(self) -> HealthResponse:
        return HealthResponse.model_validate(
            self._request("GET", "/health", require_auth=False)
        )

    def services_catalog(self) -> ServiceCatalogResponse:
        return ServiceCatalogResponse.model_validate(
            self._request("GET", "/api/docs/services", require_auth=False)
        )

    def l0_stats(self, *, network: str = "testnet") -> L0StatsResponse:
        return L0StatsResponse.model_validate(
            self._request("GET", "/api/l0/stats", require_auth=False, params={"network": network})
        )

    def l0_transactions(
        self,
        *,
        network: str = "testnet",
        job_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {"network": network}
        if job_id:
            params["job_id"] = job_id
        return self._request("GET", "/api/l0/transactions", require_auth=False, params=params)

    def explorer_state(self) -> Dict[str, Any]:
        return self._request("GET", "/api/v1/state", require_auth=False, use_explorer=True)

    def public_apps(self) -> Dict[str, Any]:
        return self._request("GET", "/api/apps/public", require_auth=False)

    # ── Auth & Developer Account ────────────────────────────────────────────

    def auth_register(self, *, email: str, password: str) -> RegisterResponse:
        _validate_non_empty(email, "email")
        if len(password) < 8:
            raise ValidationError("password must be at least 8 characters")
        return RegisterResponse.model_validate(
            self._request(
                "POST",
                "/auth/register",
                require_auth=False,
                json_body={"email": email, "password": password},
            )
        )

    def auth_login(self, *, email: str, password: str) -> LoginResponse:
        _validate_non_empty(email, "email")
        _validate_non_empty(password, "password")
        return LoginResponse.model_validate(
            self._request(
                "POST",
                "/auth/login",
                require_auth=False,
                json_body={"email": email, "password": password},
            )
        )

    def auth_me(self) -> DeveloperProfile:
        return DeveloperProfile.model_validate(self._request("GET", "/auth/me"))

    def auth_rotate_key(self) -> RotateKeyResponse:
        return RotateKeyResponse.model_validate(self._request("POST", "/auth/rotate-key"))

    def developer_me(self) -> DeveloperProfile:
        return DeveloperProfile.model_validate(self._request("GET", "/developer/me"))

    def developer_stats(self) -> DeveloperStats:
        return DeveloperStats.model_validate(self._request("GET", "/developer/stats"))

    def developer_jobs(self) -> Dict[str, Any]:
        return self._request("GET", "/developer/jobs")

    def developer_transfers(self) -> Dict[str, Any]:
        return self._request("GET", "/developer/transfers")

    # ── xLMP Persistent Memory & Proofs ─────────────────────────────────────

    def xlmp_ingest(
        self,
        content: Union[bytes, str],
        *,
        filename: str = "document.txt",
        content_type: str = "text/plain",
    ) -> XlmpIngestResponse:
        payload = content.encode("utf-8") if isinstance(content, str) else content
        if not payload:
            raise ValidationError("content must not be empty")
        return XlmpIngestResponse.model_validate(
            self._request(
                "POST",
                "/api/xlmp/ingest",
                files={"file": (filename, payload, content_type)},
            )
        )

    def xlmp_query(
        self,
        *,
        xlmp_root: str,
        intent: str,
        image_id: str = DEFAULT_XLMP_IMAGE_ID,
    ) -> XlmpQueryResponse:
        _validate_non_empty(xlmp_root, "xlmp_root")
        _validate_non_empty(intent, "intent")
        return XlmpQueryResponse.model_validate(
            self._request(
                "POST",
                "/api/xlmp/query",
                json_body={
                    "xlmp_root": xlmp_root,
                    "image_id": image_id,
                    "query_params": {"intent": intent},
                },
            )
        )

    def xlmp_zk_query(
        self,
        *,
        xlmp_root: str,
        query: str,
        image_id: Optional[str] = None,
    ) -> XlmpZkQueryResponse:
        _validate_non_empty(xlmp_root, "xlmp_root")
        _validate_non_empty(query, "query")
        body: Dict[str, Any] = {"xlmp_root": xlmp_root, "query": query}
        if image_id:
            body["image_id"] = image_id
        return XlmpZkQueryResponse.model_validate(
            self._request("POST", "/api/xlmp/zk-query", json_body=body)
        )

    def xlmp_governed_query(self, *, xlmp_root: str, intent: str) -> Dict[str, Any]:
        _validate_non_empty(xlmp_root, "xlmp_root")
        _validate_non_empty(intent, "intent")
        return self._request(
            "POST",
            "/api/xlmp/query/governed",
            json_body={"xlmp_root": xlmp_root, "intent": intent},
        )

    def xlmp_prove(self, *, xlmp_root: str) -> XlmpProofStatusResponse:
        _validate_non_empty(xlmp_root, "xlmp_root")
        return XlmpProofStatusResponse.model_validate(
            self._request("POST", "/api/xlmp/prove", json_body={"xlmp_root": xlmp_root})
        )

    def xlmp_proof_status(self, *, xlmp_root: str) -> Dict[str, Any]:
        _validate_non_empty(xlmp_root, "xlmp_root")
        return self._request("GET", "/api/xlmp/proof-status", params={"xlmp_root": xlmp_root})

    def vault_list(self) -> VaultListResponse:
        return VaultListResponse.model_validate(self._request("GET", "/api/v1/vault/list"))

    def vault_content(self, *, root: str) -> Dict[str, Any]:
        _validate_non_empty(root, "root")
        return self._request("GET", "/api/v1/vault/content", params={"root": root})

    # ── Vanguard Inference & Extraction ─────────────────────────────────────

    def chat_completions(
        self,
        *,
        model: str,
        messages: Sequence[Dict[str, Any]],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        stream: bool = False,
        architecture: Optional[str] = None,
        extra_body: Optional[Dict[str, Any]] = None,
        idempotency_key: Optional[str] = None,
    ) -> ChatCompletionResponse:
        _validate_non_empty(model, "model")
        if stream:
            raise ValidationError("Use chat_completions_raw or streaming endpoint for stream=True")
        if not messages:
            raise ValidationError("messages must not be empty")
        extra_hdrs: Dict[str, str] = {}
        if architecture is not None:
            arch_norm = architecture.strip().lower()
            if arch_norm not in ("gen0", "gen1"):
                raise ValidationError("architecture must be 'gen0' or 'gen1'")
            extra_hdrs["X-ExergyNet-Architecture"] = arch_norm
        body: Dict[str, Any] = {
            "model": model,
            "messages": list(messages),
            "stream": False,
        }
        if max_tokens is not None:
            body["max_tokens"] = max_tokens
        if temperature is not None:
            body["temperature"] = temperature
        if extra_body:
            body.update(extra_body)
        return ChatCompletionResponse.model_validate(
            self._request(
                "POST",
                "/v1/chat/completions",
                json_body=body,
                idempotency_key=idempotency_key,
                extra_headers=extra_hdrs or None,
            )
        )

    def extract(
        self,
        *,
        text: str,
        schema: Dict[str, str],
        domain: Optional[str] = None,
    ) -> ExtractResponse:
        _validate_non_empty(text, "text")
        if not schema:
            raise ValidationError("schema must be a non-empty field-to-type mapping")
        body: Dict[str, Any] = {"text": text, "schema": schema}
        if domain:
            body["domain"] = domain
        return ExtractResponse.model_validate(
            self._request("POST", "/v1/extract", json_body=body)
        )

    # ── Omega Agent Control & Models ────────────────────────────────────────

    def omega_overview(self) -> Dict[str, Any]:
        return self._request("GET", "/api/omega/overview")

    def omega_models(self) -> OmegaModelsResponse:
        return OmegaModelsResponse.model_validate(self._request("GET", "/api/omega/models"))

    def omega_agents(self) -> OmegaAgentsResponse:
        return OmegaAgentsResponse.model_validate(self._request("GET", "/api/omega/agents"))

    def omega_create_agent(self, *, name: str, description: Optional[str] = None) -> Dict[str, Any]:
        _validate_non_empty(name, "name")
        body: Dict[str, Any] = {"name": name}
        if description is not None:
            body["description"] = description
        return self._request("POST", "/api/omega/agents", json_body=body)

    def omega_budget_intents(self, *, agent_id: str) -> Dict[str, Any]:
        _validate_non_empty(agent_id, "agent_id")
        return self._request("GET", f"/api/omega/agents/{agent_id}/budget-intents")

    def omega_create_budget_intent(
        self,
        *,
        agent_id: str,
        amount_micro_usdc: int,
        purpose: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        _validate_non_empty(agent_id, "agent_id")
        if amount_micro_usdc <= 0:
            raise ValidationError("amount_micro_usdc must be positive")
        body: Dict[str, Any] = {"amount_micro_usdc": amount_micro_usdc}
        if purpose:
            body["purpose"] = purpose
        return self._request(
            "POST",
            f"/api/omega/agents/{agent_id}/budget-intents",
            json_body=body,
            idempotency_key=idempotency_key,
        )

    # ── AERIS Witness ───────────────────────────────────────────────────────

    def aeris_witness(
        self,
        *,
        target_url: str,
        json_path: str,
        condition_value: Optional[float] = None,
        pool_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        _validate_non_empty(target_url, "target_url")
        _validate_non_empty(json_path, "json_path")
        body: Dict[str, Any] = {"target_url": target_url, "json_path": json_path}
        if condition_value is not None:
            body["condition_value"] = condition_value
        if pool_id is not None:
            body["pool_id"] = pool_id
        return self._request("POST", "/api/aeris/witness", json_body=body)

    # ── Settlement-as-a-Service (EDT-SINK-009) ───────────────────────────────

    def settlement_health(self) -> SettlementHealthResponse:
        return SettlementHealthResponse.model_validate(
            self._request("GET", "/v1/settlement/health", require_auth=False)
        )

    def settlement_tariffs(self) -> SettlementTariffsResponse:
        return SettlementTariffsResponse.model_validate(
            self._request("GET", "/v1/settlement/tariffs", require_auth=False)
        )

    def settlement_quote(
        self,
        *,
        obligation_count: int,
        gross_value_per_obligation_micro: int = 10_000,
        batch_size: int = 10_000,
        tariff_id: str = "saas_per_ob_v1",
    ) -> SettlementQuoteResponse:
        if obligation_count <= 0:
            raise ValidationError("obligation_count must be positive")
        return SettlementQuoteResponse.model_validate(
            self._request(
                "POST",
                "/v1/settlement/quote",
                require_auth=False,
                json_body={
                    "obligation_count": obligation_count,
                    "gross_value_per_obligation_micro": gross_value_per_obligation_micro,
                    "batch_size": batch_size,
                    "tariff_id": tariff_id,
                },
            )
        )

    def settlement_ingest(
        self,
        *,
        obligations: Sequence[Dict[str, Any]],
        idempotency_key: str,
        tariff_id: str = "saas_per_ob_v1",
        mode: str = "production",
    ) -> SettlementIngestResponse:
        if not obligations:
            raise ValidationError("obligations must not be empty")
        _validate_non_empty(idempotency_key, "idempotency_key")
        return SettlementIngestResponse.model_validate(
            self._request(
                "POST",
                "/v1/settlement/obligations",
                idempotency_key=idempotency_key,
                json_body={
                    "obligations": list(obligations),
                    "idempotency_key": idempotency_key,
                    "tariff_id": tariff_id,
                    "mode": mode,
                },
            )
        )

    def settlement_list(
        self,
        *,
        status: Optional[str] = None,
        source_platform: Optional[str] = None,
        batch_id: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {"limit": limit, "offset": offset}
        if status:
            params["status"] = status
        if source_platform:
            params["source_platform"] = source_platform
        if batch_id:
            params["batch_id"] = batch_id
        return self._request("GET", "/v1/settlement/obligations", params=params)

    def settlement_status(self, target_id: str) -> SettlementStatusResponse:
        _validate_non_empty(target_id, "target_id")
        return SettlementStatusResponse.model_validate(
            self._request("GET", f"/v1/settlement/status/{target_id}")
        )

    def settlement_receipt(self, target_id: str) -> SettlementReceiptResponse:
        _validate_non_empty(target_id, "target_id")
        return SettlementReceiptResponse.model_validate(
            self._request("GET", f"/v1/settlement/receipts/{target_id}")
        )

    def settlement_export(
        self,
        *,
        format: str = "json",
        batch_id: Optional[str] = None,
    ) -> SettlementExportResponse:
        fmt = format.strip().lower()
        if fmt not in ("json", "csv"):
            raise ValidationError("format must be 'json' or 'csv'")
        params: Dict[str, Any] = {"format": fmt}
        if batch_id:
            params["batch_id"] = batch_id
        if fmt == "csv":
            headers = build_headers(self.config, require_auth=True)
            resp = self._client.request(
                "GET",
                f"{self.config.base_url}/v1/settlement/export",
                headers=headers,
                params=params,
            )
            raise_for_response(resp)
            lines = [ln for ln in resp.text.splitlines() if ln.strip()]
            return SettlementExportResponse(
                ok=True,
                record_count=max(0, len(lines) - 1),
                csv_text=resp.text,
            )
        return SettlementExportResponse.model_validate(
            self._request("GET", "/v1/settlement/export", params=params)
        )


class AsyncExergyNetClient:
    """Asynchronous client for ExergyNet Portal & Explorer external APIs."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        explorer_base_url: Optional[str] = None,
        connect_timeout: float = 10.0,
        read_timeout: float = 60.0,
        max_retries: int = 2,
        verify_ssl: bool = True,
        user_agent: Optional[str] = None,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ) -> None:
        self.config = ClientConfig.from_env(
            api_key=api_key,
            base_url=base_url,
            explorer_base_url=explorer_base_url,
            connect_timeout=connect_timeout,
            read_timeout=read_timeout,
            max_retries=max_retries,
            verify_ssl=verify_ssl,
            user_agent=user_agent,
        )
        timeout = httpx.Timeout(
            connect=self.config.connect_timeout,
            read=self.config.read_timeout,
            write=self.config.read_timeout,
            pool=self.config.connect_timeout,
        )
        self._client = httpx.AsyncClient(
            timeout=timeout,
            verify=self.config.verify_ssl,
            transport=transport,
        )

    def __repr__(self) -> str:
        return f"AsyncExergyNetClient(config={self.config!r})"

    async def close(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> "AsyncExergyNetClient":
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()

    async def _request(
        self,
        method: str,
        path: str,
        *,
        require_auth: bool = True,
        use_explorer: bool = False,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        files: Optional[Dict[str, Any]] = None,
        idempotency_key: Optional[str] = None,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        base = self.config.explorer_base_url if use_explorer else self.config.base_url
        url = f"{base}{path}"
        extra: Dict[str, str] = dict(extra_headers or {})
        if idempotency_key:
            extra["Idempotency-Key"] = idempotency_key
        headers = build_headers(self.config, require_auth=require_auth, extra_headers=extra)
        logger.debug(
            "ExergyNet async request %s %s headers=%s",
            method,
            url,
            redact_headers(headers),
        )

        attempt = 0
        while True:
            try:
                response = await self._client.request(
                    method,
                    url,
                    headers=headers,
                    params=params,
                    json=json_body,
                    files=files,
                )
            except httpx.HTTPError as exc:
                if (
                    attempt < self.config.max_retries
                    and is_retryable_request(method, idempotency_key=idempotency_key)
                ):
                    await asyncio.sleep(_backoff_seconds(attempt))
                    attempt += 1
                    continue
                raise map_httpx_exception(exc) from exc

            if (
                attempt < self.config.max_retries
                and is_retryable_request(
                    method,
                    status_code=response.status_code,
                    idempotency_key=idempotency_key,
                )
            ):
                delay = _backoff_seconds(attempt, parse_retry_after(response.headers))
                await asyncio.sleep(delay)
                attempt += 1
                continue

            raise_for_response(response)
            data = response.json()
            if isinstance(data, dict):
                req_id = response.headers.get("x-request-id") or response.headers.get("request-id")
                if req_id and "request_id" not in data:
                    data["request_id"] = req_id
                return data
            return {"data": data}

    async def health(self) -> HealthResponse:
        return HealthResponse.model_validate(
            await self._request("GET", "/health", require_auth=False)
        )

    async def developer_me(self) -> DeveloperProfile:
        return DeveloperProfile.model_validate(await self._request("GET", "/developer/me"))

    async def omega_models(self) -> OmegaModelsResponse:
        return OmegaModelsResponse.model_validate(await self._request("GET", "/api/omega/models"))

    async def xlmp_ingest(
        self,
        content: Union[bytes, str],
        *,
        filename: str = "document.txt",
        content_type: str = "text/plain",
    ) -> XlmpIngestResponse:
        payload = content.encode("utf-8") if isinstance(content, str) else content
        if not payload:
            raise ValidationError("content must not be empty")
        return XlmpIngestResponse.model_validate(
            await self._request(
                "POST",
                "/api/xlmp/ingest",
                files={"file": (filename, payload, content_type)},
            )
        )

    async def xlmp_zk_query(
        self,
        *,
        xlmp_root: str,
        query: str,
        image_id: Optional[str] = None,
    ) -> XlmpZkQueryResponse:
        _validate_non_empty(xlmp_root, "xlmp_root")
        _validate_non_empty(query, "query")
        body: Dict[str, Any] = {"xlmp_root": xlmp_root, "query": query}
        if image_id:
            body["image_id"] = image_id
        return XlmpZkQueryResponse.model_validate(
            await self._request("POST", "/api/xlmp/zk-query", json_body=body)
        )

    async def chat_completions(
        self,
        *,
        model: str,
        messages: Sequence[Dict[str, Any]],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        architecture: Optional[str] = None,
        extra_body: Optional[Dict[str, Any]] = None,
        idempotency_key: Optional[str] = None,
    ) -> ChatCompletionResponse:
        _validate_non_empty(model, "model")
        if not messages:
            raise ValidationError("messages must not be empty")
        extra_hdrs: Dict[str, str] = {}
        if architecture is not None:
            arch_norm = architecture.strip().lower()
            if arch_norm not in ("gen0", "gen1"):
                raise ValidationError("architecture must be 'gen0' or 'gen1'")
            extra_hdrs["X-ExergyNet-Architecture"] = arch_norm
        body: Dict[str, Any] = {"model": model, "messages": list(messages), "stream": False}
        if max_tokens is not None:
            body["max_tokens"] = max_tokens
        if temperature is not None:
            body["temperature"] = temperature
        if extra_body:
            body.update(extra_body)
        return ChatCompletionResponse.model_validate(
            await self._request(
                "POST",
                "/v1/chat/completions",
                json_body=body,
                idempotency_key=idempotency_key,
                extra_headers=extra_hdrs or None,
            )
        )

    async def settlement_health(self) -> SettlementHealthResponse:
        return SettlementHealthResponse.model_validate(
            await self._request("GET", "/v1/settlement/health", require_auth=False)
        )

    async def settlement_tariffs(self) -> SettlementTariffsResponse:
        return SettlementTariffsResponse.model_validate(
            await self._request("GET", "/v1/settlement/tariffs", require_auth=False)
        )

    async def settlement_quote(
        self,
        *,
        obligation_count: int,
        gross_value_per_obligation_micro: int = 10_000,
        batch_size: int = 10_000,
        tariff_id: str = "saas_per_ob_v1",
    ) -> SettlementQuoteResponse:
        if obligation_count <= 0:
            raise ValidationError("obligation_count must be positive")
        return SettlementQuoteResponse.model_validate(
            await self._request(
                "POST",
                "/v1/settlement/quote",
                require_auth=False,
                json_body={
                    "obligation_count": obligation_count,
                    "gross_value_per_obligation_micro": gross_value_per_obligation_micro,
                    "batch_size": batch_size,
                    "tariff_id": tariff_id,
                },
            )
        )

    async def settlement_ingest(
        self,
        *,
        obligations: Sequence[Dict[str, Any]],
        idempotency_key: str,
        tariff_id: str = "saas_per_ob_v1",
        mode: str = "production",
    ) -> SettlementIngestResponse:
        if not obligations:
            raise ValidationError("obligations must not be empty")
        _validate_non_empty(idempotency_key, "idempotency_key")
        return SettlementIngestResponse.model_validate(
            await self._request(
                "POST",
                "/v1/settlement/obligations",
                idempotency_key=idempotency_key,
                json_body={
                    "obligations": list(obligations),
                    "idempotency_key": idempotency_key,
                    "tariff_id": tariff_id,
                    "mode": mode,
                },
            )
        )

    async def settlement_status(self, target_id: str) -> SettlementStatusResponse:
        _validate_non_empty(target_id, "target_id")
        return SettlementStatusResponse.model_validate(
            await self._request("GET", f"/v1/settlement/status/{target_id}")
        )

    async def settlement_receipt(self, target_id: str) -> SettlementReceiptResponse:
        _validate_non_empty(target_id, "target_id")
        return SettlementReceiptResponse.model_validate(
            await self._request("GET", f"/v1/settlement/receipts/{target_id}")
        )


def _json_dumps(data: Any) -> str:
    return json.dumps(data, sort_keys=True)
