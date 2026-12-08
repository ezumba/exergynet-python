"""Typed response and accounting models for the ExergyNet Python SDK."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class _ExergyModel(BaseModel):
    model_config = ConfigDict(extra="allow")


class RegisterResponse(_ExergyModel):
    api_key: Optional[str] = None
    api_key_preview: Optional[str] = None
    token: Optional[str] = None
    note: Optional[str] = None


class LoginResponse(_ExergyModel):
    token: str


class RotateKeyResponse(_ExergyModel):
    api_key: str
    note: Optional[str] = None


class DeveloperProfile(_ExergyModel):
    id: str
    email: Optional[str] = None
    active: Optional[bool] = None
    usdc_micro_balance: Optional[int] = None
    usdc_balance_usd: Optional[str] = None
    api_key_preview: Optional[str] = None
    created_at: Optional[str] = None


class DeveloperStats(_ExergyModel):
    total_tokens: int = 0
    total_jobs: int = 0
    total_bypassed_layers: int = 0
    by_status: Dict[str, int] = Field(default_factory=dict)


class HollowObject(_ExergyModel):
    xlmp_root: str
    shard_count: Optional[int] = None
    byte_size: Optional[int] = None
    timestamp: Optional[str] = None


class XlmpIngestResponse(_ExergyModel):
    success: Optional[bool] = None
    hollow_object: Optional[HollowObject] = None
    xlmp_root: Optional[str] = None
    shard_count: Optional[int] = None
    total_bytes: Optional[int] = None
    created_at: Optional[str] = None

    @property
    def root(self) -> Optional[str]:
        if self.hollow_object is not None:
            return self.hollow_object.xlmp_root
        return self.xlmp_root


class XlmpJournal(_ExergyModel):
    status: Optional[str] = None
    result: Optional[str] = None
    confidence: Optional[float] = None
    citations: List[str] = Field(default_factory=list)
    zk_sealed: Optional[bool] = None


class XlmpSealReport(_ExergyModel):
    sha256_integrity: Optional[bool] = None
    sha256_receipt: Optional[str] = None
    groth16_proof_status: Optional[str] = None
    groth16_receipt: Optional[str] = None
    groth16_verified: Optional[bool] = None


class XlmpQueryResponse(_ExergyModel):
    query_id: Optional[str] = None
    proof_size_bytes: Optional[int] = None
    latency_ms: Optional[int] = None
    proof_type: Optional[str] = None
    journal: Optional[XlmpJournal] = None


class XlmpZkQueryResponse(_ExergyModel):
    journal: Optional[XlmpJournal] = None
    seal: Optional[XlmpSealReport] = None


class XlmpProofStatusResponse(_ExergyModel):
    xlmp_root: Optional[str] = None
    status: Optional[str] = None
    started_at: Optional[str] = None
    note: Optional[str] = None


class VaultListResponse(_ExergyModel):
    count: int = 0
    hollow_objects: List[Dict[str, Any]] = Field(default_factory=list)


class UsageBreakdown(_ExergyModel):
    """Normalized usage & accounting breakdown preserving provider vs ExergyNet distinctions.

    Fields that are not returned by the endpoint remain ``None`` rather than being estimated
    or equated to RHO balances.
    """

    model_provider: Optional[str] = None
    model: Optional[str] = None
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    cached_tokens: Optional[int] = None
    provider_reported_usage: Optional[Dict[str, Any]] = None
    estimated_cost_usd: Optional[float] = None
    actual_billed_cost_usd: Optional[float] = None
    exergynet_service_charge_usd: Optional[float] = None
    rho_accounting: Optional[Dict[str, Any]] = None
    settlement_record: Optional[Dict[str, Any]] = None


class ChatMessage(_ExergyModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: Optional[str] = None


class ChatChoice(_ExergyModel):
    index: int = 0
    message: ChatMessage
    finish_reason: Optional[str] = None


class ChatCompletionResponse(_ExergyModel):
    id: Optional[str] = None
    object: Optional[str] = None
    model: Optional[str] = None
    choices: List[ChatChoice] = Field(default_factory=list)
    usage: Optional[Dict[str, Any]] = None
    request_id: Optional[str] = None

    def normalized_usage(self, *, model_provider: Optional[str] = None) -> UsageBreakdown:
        u = self.usage or {}
        prompt_details = u.get("prompt_tokens_details") or {}
        cached = u.get("cached_tokens", prompt_details.get("cached_tokens"))
        return UsageBreakdown(
            model_provider=model_provider or self.model_extra.get("provider"),  # type: ignore[union-attr]
            model=self.model,
            prompt_tokens=u.get("prompt_tokens"),
            completion_tokens=u.get("completion_tokens"),
            total_tokens=u.get("total_tokens"),
            cached_tokens=cached,
            provider_reported_usage=dict(u) if u else None,
            estimated_cost_usd=self.model_extra.get("estimated_cost_usd"),  # type: ignore[union-attr]
            actual_billed_cost_usd=self.model_extra.get("actual_billed_cost_usd"),  # type: ignore[union-attr]
            exergynet_service_charge_usd=self.model_extra.get("exergynet_service_charge_usd"),  # type: ignore[union-attr]
            rho_accounting=self.model_extra.get("rho_accounting"),  # type: ignore[union-attr]
            settlement_record=self.model_extra.get("settlement_record"),  # type: ignore[union-attr]
        )


class ExtractResponse(_ExergyModel):
    extraction: Dict[str, Any] = Field(default_factory=dict)


class OmegaModelsResponse(_ExergyModel):
    models: List[Dict[str, Any]] = Field(default_factory=list)


class OmegaAgentsResponse(_ExergyModel):
    agents: List[Dict[str, Any]] = Field(default_factory=list)
    total: int = 0


class ServiceCatalogResponse(_ExergyModel):
    services: List[Dict[str, Any]] = Field(default_factory=list)


class HealthResponse(_ExergyModel):
    ok: bool = True
    service: Optional[str] = None
    ts: Optional[str] = None


class L0StatsResponse(_ExergyModel):
    ok: bool = True
    network: Optional[str] = None
    latest_block_number: Optional[int] = None
    registered_nodes: Optional[int] = None
    active_nodes: Optional[int] = None
    metric_provenance: Optional[Dict[str, Any]] = None


class SettlementHealthResponse(_ExergyModel):
    ok: bool = True
    service: Optional[str] = None
    status: Optional[str] = None
    chain_id: Optional[int] = None
    settlement_contract: Optional[str] = None
    supported_envelopes: List[int] = Field(default_factory=list)
    default_tariff_id: Optional[str] = None
    default_fee_per_obligation_usd: Optional[str] = None
    custody_boundary: Optional[Dict[str, Any]] = None
    totals: Optional[Dict[str, Any]] = None


class SettlementTariffsResponse(_ExergyModel):
    ok: bool = True
    currency: Optional[str] = None
    unit: Optional[str] = None
    existing_gen0_gen1_uncharged_without_opt_in: Optional[bool] = None
    tariffs: List[Dict[str, Any]] = Field(default_factory=list)


class SettlementQuoteResponse(_ExergyModel):
    ok: bool = True
    quote: Dict[str, Any] = Field(default_factory=dict)


class SettlementIngestResponse(_ExergyModel):
    ok: bool = True
    ingested: Optional[bool] = None
    idempotent: Optional[bool] = None
    batch_id: Optional[str] = None
    status: Optional[str] = None
    funding_mode: Optional[str] = None
    custody_mode: Optional[str] = None
    tariff_id: Optional[str] = None
    batch_merkle_root: Optional[str] = None
    obligation_count: Optional[int] = None
    gross_value_micro: Optional[str] = None
    service_fee_micro: Optional[str] = None
    service_fee_usd: Optional[str] = None
    obligations: List[Dict[str, Any]] = Field(default_factory=list)


class SettlementStatusResponse(_ExergyModel):
    ok: bool = True
    kind: Optional[str] = None
    batch: Optional[Dict[str, Any]] = None
    obligation: Optional[Dict[str, Any]] = None


class SettlementReceiptResponse(_ExergyModel):
    ok: bool = True
    receipt: Dict[str, Any] = Field(default_factory=dict)


class SettlementExportResponse(_ExergyModel):
    ok: bool = True
    developer_id: Optional[str] = None
    record_count: int = 0
    totals: Optional[Dict[str, Any]] = None
    records: List[Dict[str, Any]] = Field(default_factory=list)
    csv_text: Optional[str] = None

