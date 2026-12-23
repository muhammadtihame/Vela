"""User-controlled memory endpoints."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_app_settings, get_current_user
from app.core.config import Settings
from app.db.models import UserModel
from app.db.session import get_db
from app.schemas.memory import (
    MemoryCreateRequest,
    MemoryExportResponse,
    MemoryResponse,
)
from app.services.memory_service import (
    SensitiveMemoryError,
    create_memory,
    delete_memory,
    list_memories,
)

router = APIRouter(prefix="/memory", tags=["memory"])


@router.get("", response_model=list[MemoryResponse])
async def get_memories(
    category: str | None = Query(default=None),
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> list[MemoryResponse]:
    return await list_memories(db, settings, current_user.id, category=category)


@router.get("/export", response_model=MemoryExportResponse)
async def export_memories(
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> MemoryExportResponse:
    records = await list_memories(db, settings, current_user.id)
    return MemoryExportResponse(
        user_id=current_user.id,
        exported_at=datetime.now(UTC),
        count=len(records),
        records=records,
    )


@router.post("", response_model=MemoryResponse, status_code=status.HTTP_201_CREATED)
async def add_memory(
    payload: MemoryCreateRequest,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> MemoryResponse:
    try:
        return await create_memory(
            db,
            settings,
            user_id=current_user.id,
            category=payload.category,
            content=payload.content,
            expires_in_days=payload.expires_in_days,
            user_approved=payload.user_approved,
        )
    except SensitiveMemoryError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_memory(
    memory_id: str,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    deleted = await delete_memory(db, current_user.id, memory_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Memory record not found.")
