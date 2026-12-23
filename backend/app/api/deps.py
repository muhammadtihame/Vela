"""FastAPI dependency injection helpers."""

from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.orchestrator import AgentOrchestrator
from app.core.config import Settings, get_settings
from app.core.security import TokenError, decode_token
from app.db.models import UserModel
from app.db.session import get_db
from app.providers.registry import ProviderRegistry
from app.services.session_manager import SessionManager

bearer_scheme = HTTPBearer(auto_error=False)


def get_app_settings(request: Request) -> Settings:
    return getattr(request.app.state, "settings", get_settings())


def get_registry(request: Request) -> ProviderRegistry:
    return request.app.state.registry


def get_session_manager(request: Request) -> SessionManager:
    return request.app.state.session_manager


def get_orchestrator(request: Request) -> AgentOrchestrator:
    return request.app.state.orchestrator


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> UserModel:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication bearer token.",
        )
    try:
        payload = decode_token(credentials.credentials, settings, expected_type="access")
    except TokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    user_id = str(payload["sub"])
    result = await db.execute(select(UserModel).where(UserModel.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found.",
        )
    return user
