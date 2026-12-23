"""Agent orchestration execute and confirmation endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.orchestrator import AgentOrchestrator
from app.api.deps import get_current_user, get_orchestrator, get_session_manager
from app.db.models import UserModel
from app.db.session import get_db
from app.providers.base import ProviderUnavailableError
from app.schemas.agent import (
    AgentConfirmRequest,
    AgentConfirmResponse,
    AgentExecuteRequest,
    AgentExecuteResponse,
)
from app.services.session_manager import SessionManager

router = APIRouter(prefix="/agent", tags=["agent"])


@router.post("/execute", response_model=AgentExecuteResponse)
async def execute_agent(
    payload: AgentExecuteRequest,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    manager: SessionManager = Depends(get_session_manager),
    orchestrator: AgentOrchestrator = Depends(get_orchestrator),
) -> AgentExecuteResponse:
    session = await manager.get_user_session(db, payload.session_id, current_user.id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    if session.status != "active":
        raise HTTPException(status_code=409, detail=f"Session is '{session.status}'.")

    try:
        return await orchestrator.execute_instruction(
            db,
            session,
            user_id=current_user.id,
            instruction=payload.instruction,
            platform=payload.platform,
            screen_context=payload.screen_context,
            ui_tree=payload.ui_tree,
        )
    except ProviderUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.post("/confirm", response_model=AgentConfirmResponse)
async def confirm_agent_action(
    payload: AgentConfirmRequest,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    manager: SessionManager = Depends(get_session_manager),
    orchestrator: AgentOrchestrator = Depends(get_orchestrator),
) -> AgentConfirmResponse:
    session = await manager.get_user_session(db, payload.session_id, current_user.id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found.")

    try:
        return await orchestrator.confirm_and_verify(
            db,
            session,
            user_id=current_user.id,
            action_id=payload.action_id,
            approved=payload.approved,
            platform=payload.platform,
            client_result=payload.client_result,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
