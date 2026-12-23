"""Session lifecycle manager with ephemeral state recovery and event sequencing."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.db.models import SessionModel
from app.db.redis import EphemeralStateStore
from app.services.frame_processor import AdaptiveFrameProcessor


class SessionManager:
    """Coordinates persistent session records and ephemeral realtime state."""

    def __init__(
        self,
        settings: Settings,
        ephemeral_store: EphemeralStateStore,
        frame_processor: AdaptiveFrameProcessor,
    ) -> None:
        self.settings = settings
        self.ephemeral = ephemeral_store
        self.frame_processor = frame_processor
        self._cancelled_sessions: set[str] = set()

    async def create_session(
        self,
        db: AsyncSession,
        user_id: str,
        *,
        strategy: str | None = None,
        realtime_provider: str | None = None,
        vision_provider: str | None = None,
        reasoning_provider: str | None = None,
        screen_sharing_active: bool = False,
        microphone_active: bool = False,
    ) -> SessionModel:
        expires_at = datetime.now(UTC) + timedelta(minutes=self.settings.session_ttl_minutes)
        session = SessionModel(
            user_id=user_id,
            status="active",
            strategy=strategy or self.settings.default_execution_strategy,
            realtime_provider=realtime_provider or self.settings.default_realtime_provider,
            vision_provider=vision_provider or self.settings.default_vision_provider,
            reasoning_provider=reasoning_provider or self.settings.default_reasoning_provider,
            screen_sharing_active=screen_sharing_active,
            microphone_active=microphone_active,
            expires_at=expires_at,
        )
        db.add(session)
        await db.commit()
        await db.refresh(session)
        await self.ephemeral.set_json(
            f"session:{session.id}",
            {"user_id": user_id, "status": "active", "seq": 0},
            ttl_seconds=self.settings.session_ttl_minutes * 60,
        )
        return session

    async def get_user_session(
        self, db: AsyncSession, session_id: str, user_id: str
    ) -> SessionModel | None:
        result = await db.execute(
            select(SessionModel).where(
                SessionModel.id == session_id,
                SessionModel.user_id == user_id,
            )
        )
        session = result.scalar_one_or_none()
        if session and session.status == "active":
            exp = session.expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=UTC)
            if exp <= datetime.now(UTC):
                session.status = "expired"
                session.screen_sharing_active = False
                session.microphone_active = False
                await db.commit()
                await db.refresh(session)
        return session

    async def end_session(self, db: AsyncSession, session: SessionModel) -> SessionModel:
        session.status = "ended"
        session.screen_sharing_active = False
        session.microphone_active = False
        session.ended_at = datetime.now(UTC)
        self._cancelled_sessions.add(session.id)
        self.frame_processor.clear_session(session.id)
        await self.ephemeral.delete(f"session:{session.id}")
        await db.commit()
        await db.refresh(session)
        return session

    async def next_event_sequence(self, session_id: str) -> int:
        key = f"session:{session_id}"
        state = await self.ephemeral.get_json(key) or {"seq": 0}
        seq = int(state.get("seq", 0)) + 1
        state["seq"] = seq
        await self.ephemeral.set_json(
            key, state, ttl_seconds=self.settings.session_ttl_minutes * 60
        )
        return seq

    async def get_recovery_state(self, session_id: str) -> dict[str, Any]:
        return await self.ephemeral.get_json(f"session:{session_id}") or {"seq": 0}

    def is_cancelled(self, session_id: str) -> bool:
        return session_id in self._cancelled_sessions
