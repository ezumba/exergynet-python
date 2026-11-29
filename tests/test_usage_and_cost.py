"""Usage and billing distinction tests (no fabricated costs or RHO equivalence)."""

from __future__ import annotations

from exergynet import ChatCompletionResponse


def test_normalized_usage_preserves_none_for_unreported_cost_fields():
    resp = ChatCompletionResponse.model_validate(
        {
            "id": "chatcmpl-123",
            "model": "vanguard-pro",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": "hi"}}],
            "usage": {
                "prompt_tokens": 120,
                "completion_tokens": 30,
                "total_tokens": 150,
                "prompt_tokens_details": {"cached_tokens": 40},
            },
        }
    )
    u = resp.normalized_usage(model_provider="exergynet-vanguard")
    assert u.model_provider == "exergynet-vanguard"
    assert u.model == "vanguard-pro"
    assert u.prompt_tokens == 120
    assert u.completion_tokens == 30
    assert u.total_tokens == 150
    assert u.cached_tokens == 40
    assert u.provider_reported_usage == {
        "prompt_tokens": 120,
        "completion_tokens": 30,
        "total_tokens": 150,
        "prompt_tokens_details": {"cached_tokens": 40},
    }
    # Must NOT fabricate prices or RHO conversions
    assert u.estimated_cost_usd is None
    assert u.actual_billed_cost_usd is None
    assert u.exergynet_service_charge_usd is None
    assert u.rho_accounting is None
    assert u.settlement_record is None
