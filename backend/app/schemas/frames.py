"""Screen frame ingestion schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class FrameIngestResponse(BaseModel):
    accepted: bool
    reason: str | None = None
    sequence: int
    change_score: float = 0.0
    next_recommended_interval_ms: int = 1000
    original_bytes: int = 0
    processed_bytes: int = 0
    width: int = 0
    height: int = 0
    redacted_sensitive: bool = False
    vision_summary: str | None = None
    prompt_injection_flagged: bool = False


class FrameMetadataInput(BaseModel):
    sequence: int = Field(ge=0)
    source: str = "unknown"
    app_package: str | None = None
    ocr_text: str | None = None
    contains_password_field: bool = False
    contains_payment_field: bool = False
