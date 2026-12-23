"""Session lifecycle and realtime token schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class CreateSessionRequest(BaseModel):
    strategy: Literal["native_realtime", "modular_inference"] | None = None
    realtime_provider: str | None = None
    vision_provider: str | None = None
    reasoning_provider: str | None = None
    screen_sharing_consent: bool = False
    microphone_consent: bool = False


class SessionResponse(BaseModel):
    id: str
    user_id: str
    status: str
    strategy: str
    realtime_provider: str
    vision_provider: str
    reasoning_provider: str
    screen_sharing_active: bool
    microphone_active: bool
    frames_received: int
    frames_processed: int
    audio_seconds: float
    estimated_cost_usd: float
    created_at: datetime
    expires_at: datetime


class RealtimeTokenResponse(BaseModel):
    session_id: str
    livekit_url: str
    livekit_token: str
    livekit_configured: bool
    room_name: str
    ws_url: str
    ws_token: str
    expires_in_seconds: int = Field(gt=0)
