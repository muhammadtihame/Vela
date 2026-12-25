"""Provider registry with modality, availability, latency, cost selection & fallback."""

from __future__ import annotations

from app.core.config import Settings
from app.core.telemetry import estimate_cost_per_hour
from app.providers.base import (
    ProviderUnavailableError,
    RealtimeProvider,
    ReasoningProvider,
    VisionProvider,
)
from app.providers.google.realtime import GeminiRealtimeProvider
from app.providers.google.vision import GeminiReasoningProvider, GeminiVisionProvider
from app.providers.local.reasoning import LocalReasoningProvider
from app.providers.local.vision import LocalVisionProvider
from app.providers.openai.realtime import OpenAIRealtimeProvider
from app.providers.openai.vision import OpenAIReasoningProvider, OpenAIVisionProvider
from app.providers.sarvam import SarvamReasoningProvider
from app.schemas.providers import ProviderInfo


class ProviderRegistry:
    """Manages all registered AI provider adapters and handles fallback selection."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.realtime: dict[str, RealtimeProvider] = {
            "google": GeminiRealtimeProvider(
                api_key=settings.gemini_api_key,
                model=settings.gemini_realtime_model,
            ),
            "openai": OpenAIRealtimeProvider(
                api_key=settings.openai_api_key,
                model=settings.openai_realtime_model,
            ),
        }
        self.vision: dict[str, VisionProvider] = {
            "google": GeminiVisionProvider(
                api_key=settings.gemini_api_key,
                base_url=settings.gemini_base_url,
                model=settings.gemini_vision_model,
            ),
            "openai": OpenAIVisionProvider(
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url,
                model=settings.openai_vision_model,
            ),
            "local": LocalVisionProvider(
                enabled=settings.local_ai_enabled,
                base_url=settings.local_ai_base_url,
                api_key=settings.local_ai_api_key,
                model=settings.local_vision_model,
            ),
        }
        self.reasoning: dict[str, ReasoningProvider] = {
            "sarvam": SarvamReasoningProvider(
                api_key=settings.sarvam_api_key,
                model=settings.sarvam_reasoning_model,
            ),
            "google": GeminiReasoningProvider(
                api_key=settings.gemini_api_key,
                base_url=settings.gemini_base_url,
                model=settings.gemini_reasoning_model,
            ),
            "openai": OpenAIReasoningProvider(
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url,
                model=settings.openai_reasoning_model,
            ),
            "local": LocalReasoningProvider(
                enabled=settings.local_ai_enabled,
                base_url=settings.local_ai_base_url,
                api_key=settings.local_ai_api_key,
                model=settings.local_reasoning_model,
            ),
        }

    def list_providers(self) -> list[ProviderInfo]:
        g_avail, g_reason = self.realtime["google"].is_available()
        o_avail, o_reason = self.realtime["openai"].is_available()
        l_avail, l_reason = self.vision["local"].is_available()

        g_cost = estimate_cost_per_hour("google")
        o_cost = estimate_cost_per_hour("openai")
        l_cost = estimate_cost_per_hour("local")

        return [
            ProviderInfo(
                id="google",
                name="Google Gemini",
                modalities=["realtime_audio", "realtime_video", "vision", "reasoning", "tools"],
                available=g_avail,
                availability_reason=g_reason,
                estimated_cost_per_hour_usd=float(g_cost["total_per_hour_usd"]),
                cost_breakdown=g_cost,
                latency_tier="low",
                supports_streaming=True,
                supports_tool_calling=True,
                models={
                    "realtime": self.settings.gemini_realtime_model,
                    "vision": self.settings.gemini_vision_model,
                    "reasoning": self.settings.gemini_reasoning_model,
                },
            ),
            ProviderInfo(
                id="openai",
                name="OpenAI",
                modalities=["realtime_audio", "realtime_video", "vision", "reasoning", "tools"],
                available=o_avail,
                availability_reason=o_reason,
                estimated_cost_per_hour_usd=float(o_cost["total_per_hour_usd"]),
                cost_breakdown=o_cost,
                latency_tier="low",
                supports_streaming=True,
                supports_tool_calling=True,
                models={
                    "realtime": self.settings.openai_realtime_model,
                    "vision": self.settings.openai_vision_model,
                    "reasoning": self.settings.openai_reasoning_model,
                },
            ),
            ProviderInfo(
                id="local",
                name="Local OpenAI-Compatible (Ollama / vLLM)",
                modalities=["vision", "reasoning"],
                available=l_avail,
                availability_reason=l_reason,
                estimated_cost_per_hour_usd=float(l_cost["total_per_hour_usd"]),
                cost_breakdown=l_cost,
                latency_tier="medium",
                supports_streaming=True,
                supports_tool_calling=False,
                models={
                    "vision": self.settings.local_vision_model,
                    "reasoning": self.settings.local_reasoning_model,
                },
            ),
        ]

    def get_realtime(self, preferred: str | None = None, allow_fallback: bool = True) -> RealtimeProvider:
        candidates = [preferred or self.settings.default_realtime_provider, "google", "openai"]
        seen: set[str] = set()
        for cid in candidates:
            if not cid or cid in seen:
                continue
            seen.add(cid)
            provider = self.realtime.get(cid)
            if provider:
                available, _ = provider.is_available()
                if available:
                    return provider
            if not allow_fallback:
                break
        raise ProviderUnavailableError(
            "No realtime AI provider is configured. Set GEMINI_API_KEY or OPENAI_API_KEY."
        )

    def get_vision(self, preferred: str | None = None, allow_fallback: bool = True) -> VisionProvider:
        candidates = [
            preferred or self.settings.default_vision_provider,
            "google",
            "openai",
            "local",
        ]
        seen: set[str] = set()
        for cid in candidates:
            if not cid or cid in seen:
                continue
            seen.add(cid)
            provider = self.vision.get(cid)
            if provider:
                available, _ = provider.is_available()
                if available:
                    return provider
            if not allow_fallback:
                break
        raise ProviderUnavailableError(
            "No vision AI provider is configured. Set GEMINI_API_KEY, OPENAI_API_KEY, "
            "or enable LOCAL_AI_ENABLED."
        )

    def get_reasoning(
        self, preferred: str | None = None, allow_fallback: bool = True
    ) -> ReasoningProvider:
        candidates = [
            preferred or self.settings.default_reasoning_provider,
            "sarvam",
            "openai",
            "google",
            "local",
        ]
        seen: set[str] = set()
        for cid in candidates:
            if not cid or cid in seen:
                continue
            seen.add(cid)
            provider = self.reasoning.get(cid)
            if provider:
                available, _ = provider.is_available()
                if available:
                    return provider
            if not allow_fallback:
                break
        raise ProviderUnavailableError(
            "No reasoning AI provider is configured. Set OPENAI_API_KEY, GEMINI_API_KEY, "
            "or enable LOCAL_AI_ENABLED."
        )
