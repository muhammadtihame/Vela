"""AI provider discovery, selection, and cost estimation endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_registry
from app.db.models import UserModel
from app.db.session import get_db
from app.providers.registry import ProviderRegistry
from app.schemas.providers import ProviderListResponse, SelectProviderRequest

router = APIRouter(prefix="/providers", tags=["providers"])


@router.get("", response_model=ProviderListResponse)
async def list_providers(
    current_user: UserModel = Depends(get_current_user),
    registry: ProviderRegistry = Depends(get_registry),
) -> ProviderListResponse:
    return ProviderListResponse(
        providers=registry.list_providers(),
        active_strategy=current_user.preferred_strategy,  # type: ignore[arg-type]
        selected_realtime=current_user.preferred_realtime_provider,
        selected_vision=current_user.preferred_vision_provider,
        selected_reasoning=current_user.preferred_reasoning_provider,
    )


@router.post("/select", response_model=ProviderListResponse)
async def select_provider(
    payload: SelectProviderRequest,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    registry: ProviderRegistry = Depends(get_registry),
) -> ProviderListResponse:
    valid_realtime = set(registry.realtime.keys())
    valid_vision = set(registry.vision.keys())
    valid_reasoning = set(registry.reasoning.keys())

    if payload.realtime_provider is not None:
        if payload.realtime_provider not in valid_realtime:
            raise HTTPException(status_code=400, detail="Unsupported realtime provider.")
        current_user.preferred_realtime_provider = payload.realtime_provider
    if payload.vision_provider is not None:
        if payload.vision_provider not in valid_vision:
            raise HTTPException(status_code=400, detail="Unsupported vision provider.")
        current_user.preferred_vision_provider = payload.vision_provider
    if payload.reasoning_provider is not None:
        if payload.reasoning_provider not in valid_reasoning:
            raise HTTPException(status_code=400, detail="Unsupported reasoning provider.")
        current_user.preferred_reasoning_provider = payload.reasoning_provider
    if payload.strategy is not None:
        current_user.preferred_strategy = payload.strategy

    await db.commit()
    await db.refresh(current_user)
    return ProviderListResponse(
        providers=registry.list_providers(),
        active_strategy=current_user.preferred_strategy,  # type: ignore[arg-type]
        selected_realtime=current_user.preferred_realtime_provider,
        selected_vision=current_user.preferred_vision_provider,
        selected_reasoning=current_user.preferred_reasoning_provider,
    )
