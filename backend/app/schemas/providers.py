"""AI provider discovery and selection schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class ProviderInfo(BaseModel):
    id: str
    name: str
    modalities: list[Literal["realtime_audio", "realtime_video", "vision", "reasoning", "tools"]]
    available: bool
    availability_reason: str | None = None
    estimated_cost_per_hour_usd: float
    cost_breakdown: dict[str, float | str]
    latency_tier: Literal["low", "medium", "high"]
    supports_streaming: bool
    supports_tool_calling: bool
    models: dict[str, str]


class ProviderListResponse(BaseModel):
    providers: list[ProviderInfo]
    active_strategy: Literal["native_realtime", "modular_inference"]
    selected_realtime: str
    selected_vision: str
    selected_reasoning: str


class SelectProviderRequest(BaseModel):
    strategy: Literal["native_realtime", "modular_inference"] | None = None
    realtime_provider: str | None = None
    vision_provider: str | None = None
    reasoning_provider: str | None = None
