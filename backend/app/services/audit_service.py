"""Immutable audit event logger for security-relevant agent and user actions."""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.db.models import AuditEventModel

logger = get_logger(__name__)


async def record_audit_event(
    db: AsyncSession,
    event_type: str,
    *,
    user_id: str | None = None,
    session_id: str | None = None,
    severity: str = "info",
    details: dict[str, Any] | None = None,
) -> AuditEventModel:
    event = AuditEventModel(
        user_id=user_id,
        session_id=session_id,
        event_type=event_type,
        severity=severity,
        details_json=details or {},
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    logger.info(
        "Audit event recorded",
        extra={
            "structured": {
                "event_type": event_type,
                "severity": severity,
                "user_id": user_id,
                "session_id": session_id,
            }
        },
    )
    return event
