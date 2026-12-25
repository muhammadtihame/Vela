"""Provider registry, unavailable error handling, and cost model tests."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.agent.tool_router import build_mobile_action
from app.core.config import Settings
from app.core.telemetry import estimate_cost_per_hour, estimate_usage_cost
from app.providers.base import ProviderUnavailableError
from app.providers.registry import ProviderRegistry


async def test_providers_list_and_select(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    resp = await client.get("/api/v1/providers", headers=auth_headers)
    assert resp.status_code == 200
    ids = {p["id"] for p in resp.json()["providers"]}
    assert ids == {"google", "openai", "local"}

    sel = await client.post(
        "/api/v1/providers/select",
        headers=auth_headers,
        json={"strategy": "modular_inference", "vision_provider": "openai"},
    )
    assert sel.status_code == 200
    assert sel.json()["active_strategy"] == "modular_inference"
    assert sel.json()["selected_vision"] == "openai"


def test_unconfigured_realtime_provider_raises_explicit_error() -> None:
    settings = Settings(gemini_api_key="", openai_api_key="", local_ai_enabled=False)
    reg = ProviderRegistry(settings)
    with pytest.raises(ProviderUnavailableError):
        reg.get_realtime()


def test_cost_estimation_model() -> None:
    g = estimate_cost_per_hour("google", frames_per_second=2.0, duplicate_skip_ratio=0.7)
    o = estimate_cost_per_hour("openai", frames_per_second=2.0, duplicate_skip_ratio=0.7)
    loc = estimate_cost_per_hour("local", frames_per_second=2.0, duplicate_skip_ratio=0.7)
    assert float(g["total_per_hour_usd"]) < float(o["total_per_hour_usd"])
    assert float(loc["total_per_hour_usd"]) == 0.0
    assert estimate_usage_cost("google", audio_input_seconds=60, frames_processed=10) > 0


def test_unknown_mobile_action_is_not_converted_to_tap() -> None:
    with pytest.raises(ValueError, match="Unsupported mobile action"):
        build_mobile_action("unknown", platform="android")


def test_scroll_value_becomes_mobile_scroll_direction() -> None:
    action = build_mobile_action("scroll", platform="android", value="up")

    assert action.payload["direction"] == "up"
