"""User-controlled memory service with encryption, retention, and sensitive-data filtering."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any, cast

from sqlalchemy import CursorResult, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.security import decrypt_sensitive_text, encrypt_sensitive_text
from app.db.models import MemoryRecordModel
from app.schemas.memory import MemoryCategory, MemoryResponse
from app.services.prompt_guard import contains_sensitive_memory_text


class SensitiveMemoryError(ValueError):
    """Raised when a memory entry appears to contain raw secrets or payment data."""


async def create_memory(
    db: AsyncSession,
    settings: Settings,
    user_id: str,
    category: MemoryCategory,
    content: str,
    expires_in_days: int | None = None,
    user_approved: bool = True,
) -> MemoryResponse:
    if contains_sensitive_memory_text(content):
        raise SensitiveMemoryError(
            "Refusing to store sensitive credentials, payment numbers, or SSNs in memory."
        )

    days = expires_in_days or settings.memory_default_retention_days
    expires_at = datetime.now(UTC) + timedelta(days=days) if days else None
    record = MemoryRecordModel(
        user_id=user_id,
        category=category,
        content_encrypted=encrypt_sensitive_text(content, settings),
        user_approved=user_approved,
        expires_at=expires_at,
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return _to_response(record, settings)


async def list_memories(
    db: AsyncSession,
    settings: Settings,
    user_id: str,
    category: str | None = None,
) -> list[MemoryResponse]:
    now = datetime.now(UTC)
    stmt = select(MemoryRecordModel).where(MemoryRecordModel.user_id == user_id)
    if category:
        stmt = stmt.where(MemoryRecordModel.category == category)
    stmt = stmt.order_by(MemoryRecordModel.created_at.desc())
    result = await db.execute(stmt)
    rows = result.scalars().all()
    responses: list[MemoryResponse] = []
    for row in rows:
        exp = row.expires_at
        if exp is not None:
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=UTC)
            if exp <= now:
                continue
        responses.append(_to_response(row, settings))
    return responses


async def delete_memory(db: AsyncSession, user_id: str, memory_id: str) -> bool:
    result = await db.execute(
        delete(MemoryRecordModel).where(
            MemoryRecordModel.id == memory_id,
            MemoryRecordModel.user_id == user_id,
        )
    )
    await db.commit()
    cursor_result = cast(CursorResult[Any], result)
    return (cursor_result.rowcount or 0) > 0


def _to_response(record: MemoryRecordModel, settings: Settings) -> MemoryResponse:
    return MemoryResponse(
        id=record.id,
        user_id=record.user_id,
        category=record.category,  # type: ignore[arg-type]
        content=decrypt_sensitive_text(record.content_encrypted, settings),
        created_at=record.created_at,
        expires_at=record.expires_at,
        user_approved=record.user_approved,
    )
