"""Provider token usage accounting and estimated hourly cost model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProviderPricing:
    provider_id: str
    model: str
    audio_input_per_minute_usd: float
    audio_output_per_minute_usd: float
    image_tokens_per_frame: int
    input_cost_per_million_tokens_usd: float
    output_cost_per_million_tokens_usd: float
    avg_text_output_tokens_per_minute: int = 120


PRICING_TABLE: dict[str, ProviderPricing] = {
    "google": ProviderPricing(
        provider_id="google",
        model="gemini-2.0-flash-live-001",
        audio_input_per_minute_usd=0.004,
        audio_output_per_minute_usd=0.016,
        image_tokens_per_frame=258,
        input_cost_per_million_tokens_usd=0.10,
        output_cost_per_million_tokens_usd=0.40,
    ),
    "openai": ProviderPricing(
        provider_id="openai",
        model="gpt-4o-realtime-preview",
        audio_input_per_minute_usd=0.06,
        audio_output_per_minute_usd=0.24,
        image_tokens_per_frame=765,
        input_cost_per_million_tokens_usd=2.50,
        output_cost_per_million_tokens_usd=10.00,
    ),
    "local": ProviderPricing(
        provider_id="local",
        model="local-oss-model",
        audio_input_per_minute_usd=0.0,
        audio_output_per_minute_usd=0.0,
        image_tokens_per_frame=512,
        input_cost_per_million_tokens_usd=0.0,
        output_cost_per_million_tokens_usd=0.0,
    ),
}


def estimate_cost_per_hour(
    provider_id: str,
    frames_per_second: float = 0.5,
    user_speaking_fraction: float = 0.30,
    assistant_speaking_fraction: float = 0.35,
    duplicate_skip_ratio: float = 0.65,
) -> dict[str, float | str]:
    """Estimate USD cost per active hour factoring adaptive frame deduplication."""
    pricing = PRICING_TABLE.get(provider_id, PRICING_TABLE["google"])
    minutes_per_hour = 60.0
    audio_in_cost = minutes_per_hour * user_speaking_fraction * pricing.audio_input_per_minute_usd
    audio_out_cost = (
        minutes_per_hour * assistant_speaking_fraction * pricing.audio_output_per_minute_usd
    )

    raw_frames = frames_per_second * 3600.0
    effective_frames = raw_frames * (1.0 - max(0.0, min(0.95, duplicate_skip_ratio)))
    image_tokens = effective_frames * pricing.image_tokens_per_frame
    image_cost = (image_tokens / 1_000_000.0) * pricing.input_cost_per_million_tokens_usd

    text_out_tokens = minutes_per_hour * pricing.avg_text_output_tokens_per_minute
    text_out_cost = (text_out_tokens / 1_000_000.0) * pricing.output_cost_per_million_tokens_usd

    total = round(audio_in_cost + audio_out_cost + image_cost + text_out_cost, 4)
    return {
        "provider_id": provider_id,
        "model": pricing.model,
        "effective_frames_per_hour": round(effective_frames, 1),
        "audio_input_usd": round(audio_in_cost, 4),
        "audio_output_usd": round(audio_out_cost, 4),
        "vision_usd": round(image_cost, 4),
        "text_output_usd": round(text_out_cost, 4),
        "total_per_hour_usd": total,
    }


def estimate_usage_cost(
    provider_id: str,
    audio_input_seconds: float = 0.0,
    audio_output_seconds: float = 0.0,
    frames_processed: int = 0,
    input_tokens: int = 0,
    output_tokens: int = 0,
) -> float:
    pricing = PRICING_TABLE.get(provider_id, PRICING_TABLE["google"])
    cost = (
        (audio_input_seconds / 60.0) * pricing.audio_input_per_minute_usd
        + (audio_output_seconds / 60.0) * pricing.audio_output_per_minute_usd
        + ((frames_processed * pricing.image_tokens_per_frame + input_tokens) / 1_000_000.0)
        * pricing.input_cost_per_million_tokens_usd
        + (output_tokens / 1_000_000.0) * pricing.output_cost_per_million_tokens_usd
    )
    return round(cost, 6)
