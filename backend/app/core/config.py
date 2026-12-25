"""Environment-based application configuration."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed configuration loaded strictly from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    vela_env: Literal["development", "staging", "production", "test"] = "development"
    vela_debug: bool = False
    vela_api_prefix: str = "/api/v1"
    vela_cors_origins: str = "http://localhost:3000,http://localhost:8081"

    # Security
    vela_jwt_secret: str = Field(default="dev-only-insecure-secret-change-in-production-32chars")
    vela_jwt_algorithm: str = "HS256"
    vela_access_token_ttl_minutes: int = 60
    vela_realtime_token_ttl_seconds: int = 300
    vela_encryption_key: str = ""

    # Database & Redis
    database_url: str = "sqlite+aiosqlite:///./vela_dev.db"
    redis_url: str = "redis://localhost:6379/0"
    redis_enabled: bool = False

    # Realtime / LiveKit
    livekit_url: str = "ws://localhost:7880"
    livekit_api_key: str = ""
    livekit_api_secret: str = ""

    # AI Strategy & Defaults
    default_execution_strategy: Literal["native_realtime", "modular_inference"] = (
        "native_realtime"
    )
    default_realtime_provider: str = "google"
    default_vision_provider: str = "google"
    default_reasoning_provider: str = "openai"

    # OpenAI
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_realtime_model: str = "gpt-4o-realtime-preview"
    openai_vision_model: str = "gpt-4o"
    openai_reasoning_model: str = "gpt-4o"

    # Google Gemini
    gemini_api_key: str = ""
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    gemini_realtime_model: str = "gemini-2.0-flash-live-001"
    gemini_vision_model: str = "gemini-2.0-flash"
    gemini_reasoning_model: str = "gemini-2.5-pro"

    # Sarvam
    sarvam_api_key: str = ""
    sarvam_reasoning_model: str = "deepseekv4.1-flash-1214"

    # Local OpenAI-Compatible Inference
    local_ai_enabled: bool = False
    local_ai_base_url: str = "http://localhost:11434/v1"
    local_ai_api_key: str = "local-no-key-required"
    local_vision_model: str = "llava:13b"
    local_reasoning_model: str = "qwen2.5:14b"

    # Screen Processing Defaults
    screen_max_fps: float = 2.0
    screen_max_dimension: int = 1280
    screen_jpeg_quality: int = 75
    screen_adaptive_sampling: bool = True
    screen_discard_duplicates: bool = True
    screen_diff_threshold: float = 0.04

    # Rate Limiting
    rate_limit_requests_per_minute: int = 120
    rate_limit_frames_per_second: int = 4

    # Privacy & Retention
    memory_default_retention_days: int = 90
    session_ttl_minutes: int = 60
    store_screen_frames: bool = False

    # Agent safety limits
    agent_max_steps: int = 12
    agent_action_timeout_seconds: int = 20

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.vela_cors_origins.split(",") if origin.strip()]

    @property
    def screen_config(self) -> dict[str, int | float | str | bool]:
        return {
            "max_frames_per_second": self.screen_max_fps,
            "max_image_dimension": self.screen_max_dimension,
            "image_format": "jpeg",
            "jpeg_quality": self.screen_jpeg_quality,
            "adaptive_sampling": self.screen_adaptive_sampling,
            "discard_duplicate_frames": self.screen_discard_duplicates,
            "diff_threshold": self.screen_diff_threshold,
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
