"""Sessions, realtime tokens, adaptive frame ingestion, and WebSocket event stream."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_app_settings,
    get_current_user,
    get_registry,
    get_session_manager,
)
from app.core.config import Settings
from app.core.rate_limit import rate_limiter
from app.core.security import TokenError, create_realtime_ws_token, decode_token
from app.core.telemetry import estimate_usage_cost
from app.db.models import SessionModel, UserModel
from app.db.session import get_db
from app.providers.base import ProviderUnavailableError
from app.providers.registry import ProviderRegistry
from app.schemas.frames import FrameIngestResponse
from app.schemas.session import (
    CreateSessionRequest,
    RealtimeTokenResponse,
    SessionResponse,
)
from app.services.audit_service import record_audit_event
from app.services.livekit_service import create_livekit_access_token
from app.services.prompt_guard import inspect_screen_content
from app.services.session_manager import SessionManager

router = APIRouter(prefix="/sessions", tags=["sessions"])


def _to_session_response(s: SessionModel) -> SessionResponse:
    return SessionResponse(
        id=s.id,
        user_id=s.user_id,
        status=s.status,
        strategy=s.strategy,
        realtime_provider=s.realtime_provider,
        vision_provider=s.vision_provider,
        reasoning_provider=s.reasoning_provider,
        screen_sharing_active=s.screen_sharing_active,
        microphone_active=s.microphone_active,
        frames_received=s.frames_received,
        frames_processed=s.frames_processed,
        audio_seconds=s.audio_seconds,
        estimated_cost_usd=s.estimated_cost_usd,
        created_at=s.created_at,
        expires_at=s.expires_at,
    )


@router.get("", response_model=list[SessionResponse])
async def list_sessions(
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[SessionResponse]:
    result = await db.execute(
        select(SessionModel)
        .where(SessionModel.user_id == current_user.id)
        .order_by(SessionModel.created_at.desc())
        .limit(50)
    )
    return [_to_session_response(row) for row in result.scalars().all()]


@router.post("", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    payload: CreateSessionRequest,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    manager: SessionManager = Depends(get_session_manager),
) -> SessionResponse:
    session = await manager.create_session(
        db,
        current_user.id,
        strategy=payload.strategy or current_user.preferred_strategy,
        realtime_provider=payload.realtime_provider or current_user.preferred_realtime_provider,
        vision_provider=payload.vision_provider or current_user.preferred_vision_provider,
        reasoning_provider=payload.reasoning_provider or current_user.preferred_reasoning_provider,
        screen_sharing_active=payload.screen_sharing_consent,
        microphone_active=payload.microphone_consent,
    )
    await record_audit_event(
        db,
        "session_started",
        user_id=current_user.id,
        session_id=session.id,
        details={
            "strategy": session.strategy,
            "screen_sharing_consent": payload.screen_sharing_consent,
            "microphone_consent": payload.microphone_consent,
        },
    )
    return _to_session_response(session)


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(
    session_id: str,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    manager: SessionManager = Depends(get_session_manager),
) -> SessionResponse:
    session = await manager.get_user_session(db, session_id, current_user.id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    return _to_session_response(session)


@router.delete("/{session_id}", response_model=SessionResponse)
async def delete_session(
    session_id: str,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    manager: SessionManager = Depends(get_session_manager),
) -> SessionResponse:
    session = await manager.get_user_session(db, session_id, current_user.id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    ended = await manager.end_session(db, session)
    await record_audit_event(
        db,
        "session_ended",
        user_id=current_user.id,
        session_id=session.id,
        details={"frames_processed": ended.frames_processed},
    )
    return _to_session_response(ended)


@router.post("/{session_id}/token", response_model=RealtimeTokenResponse)
async def issue_realtime_token(
    session_id: str,
    request: Request,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    manager: SessionManager = Depends(get_session_manager),
    settings: Settings = Depends(get_app_settings),
) -> RealtimeTokenResponse:
    session = await manager.get_user_session(db, session_id, current_user.id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    if session.status != "active":
        raise HTTPException(status_code=409, detail=f"Session is '{session.status}'.")

    room_name = f"vela-{session.id}"
    lk_token, lk_configured = create_livekit_access_token(
        settings,
        room_name=room_name,
        identity=current_user.id,
    )
    ws_token, ttl = create_realtime_ws_token(current_user.id, session.id, settings)

    scheme = "wss" if request.url.scheme == "https" else "ws"
    host = request.url.netloc
    ws_url = f"{scheme}://{host}{settings.vela_api_prefix}/sessions/{session.id}/events"

    return RealtimeTokenResponse(
        session_id=session.id,
        livekit_url=settings.livekit_url,
        livekit_token=lk_token,
        livekit_configured=lk_configured,
        room_name=room_name,
        ws_url=ws_url,
        ws_token=ws_token,
        expires_in_seconds=ttl,
    )


@router.post("/{session_id}/frames", response_model=FrameIngestResponse)
async def ingest_frame(
    session_id: str,
    frame: UploadFile = File(...),
    sequence: int = Form(0),
    ocr_text: str = Form(""),
    contains_password_field: bool = Form(False),
    contains_payment_field: bool = Form(False),
    analyze: bool = Form(False),
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    manager: SessionManager = Depends(get_session_manager),
    registry: ProviderRegistry = Depends(get_registry),
    settings: Settings = Depends(get_app_settings),
) -> FrameIngestResponse:
    session = await manager.get_user_session(db, session_id, current_user.id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    if session.status != "active":
        raise HTTPException(status_code=409, detail=f"Session is '{session.status}'.")

    allowed, retry_after = rate_limiter.allow(
        f"frames:{session_id}",
        max_events=settings.rate_limit_frames_per_second,
        window_seconds=1.0,
    )
    if not allowed:
        return FrameIngestResponse(
            accepted=False,
            reason="rate_limited",
            sequence=sequence,
            next_recommended_interval_ms=int(retry_after * 1000),
        )

    raw_bytes = await frame.read()
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=400, detail="Empty frame payload.")
    if len(raw_bytes) > 8 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Frame exceeds 8 MB limit.")

    guard = inspect_screen_content(ocr_text)
    sensitive = contains_password_field or contains_payment_field or guard.sensitive_data_detected
    processed = manager.frame_processor.process(
        session_id=session_id,
        raw_bytes=raw_bytes,
        contains_sensitive_field=sensitive,
    )

    session.frames_received += 1
    session.screen_sharing_active = True
    session.last_sequence = max(session.last_sequence, sequence)

    vision_summary: str | None = None
    if processed.accepted and processed.jpeg_bytes is not None:
        session.frames_processed += 1
        session.estimated_cost_usd = estimate_usage_cost(
            session.vision_provider,
            audio_input_seconds=session.audio_seconds * 0.5,
            audio_output_seconds=session.audio_seconds * 0.5,
            frames_processed=session.frames_processed,
        )
        if guard.injection_detected:
            await record_audit_event(
                db,
                "prompt_injection_detected_in_frame",
                user_id=current_user.id,
                session_id=session.id,
                severity="warning",
                details={"warnings": guard.warnings, "sequence": sequence},
            )
        if analyze:
            try:
                provider = registry.get_vision(session.vision_provider)
                vision_out = await provider.analyze_frame(
                    processed.jpeg_bytes,
                    context=guard.wrapped_content,
                )
                vision_summary = str(vision_out.get("summary", ""))
                session.last_screen_summary = vision_summary
            except ProviderUnavailableError:
                vision_summary = None

    await db.commit()

    return FrameIngestResponse(
        accepted=processed.accepted,
        reason=processed.reason,
        sequence=sequence,
        change_score=processed.change_score,
        next_recommended_interval_ms=processed.next_recommended_interval_ms,
        original_bytes=processed.original_bytes,
        processed_bytes=processed.processed_bytes,
        width=processed.width,
        height=processed.height,
        redacted_sensitive=sensitive,
        vision_summary=vision_summary,
        prompt_injection_flagged=guard.injection_detected,
    )


@router.websocket("/{session_id}/events")
async def session_events_ws(
    websocket: WebSocket,
    session_id: str,
    token: str = Query(...),
) -> None:
    settings: Settings = websocket.app.state.settings
    manager: SessionManager = websocket.app.state.session_manager

    # Authenticate short-lived WS token (or access token) before accepting
    user_id: str | None = None
    for expected_type in ("ws_session", "access"):
        try:
            payload = decode_token(token, settings, expected_type=expected_type)
            if expected_type == "ws_session" and payload.get("sid") != session_id:
                continue
            user_id = str(payload["sub"])
            break
        except TokenError:
            continue

    if user_id is None:
        await websocket.close(code=4401, reason="Invalid or expired realtime token")
        return

    await websocket.accept()
    seq = await manager.next_event_sequence(session_id)
    await websocket.send_text(
        json.dumps(
            {
                "seq": seq,
                "sessionId": session_id,
                "timestamp": datetime.now(UTC).isoformat(),
                "event": {
                    "type": "session.started",
                    "sessionId": session_id,
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            }
        )
    )

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                incoming = json.loads(raw)
            except json.JSONDecodeError:
                seq = await manager.next_event_sequence(session_id)
                await websocket.send_text(
                    json.dumps(
                        {
                            "seq": seq,
                            "sessionId": session_id,
                            "timestamp": datetime.now(UTC).isoformat(),
                            "event": {"type": "error", "message": "Invalid JSON message"},
                        }
                    )
                )
                continue

            event_type = incoming.get("type", "")
            seq = await manager.next_event_sequence(session_id)
            if event_type == "ping":
                await websocket.send_text(json.dumps({"type": "pong", "seq": seq}))
            elif event_type == "user.speech.started":
                # Natural barge-in: immediately emit agent.interrupted
                await websocket.send_text(
                    json.dumps(
                        {
                            "seq": seq,
                            "sessionId": session_id,
                            "timestamp": datetime.now(UTC).isoformat(),
                            "event": {"type": "agent.interrupted"},
                        }
                    )
                )
            elif event_type == "agent.interrupt":
                await websocket.send_text(
                    json.dumps(
                        {
                            "seq": seq,
                            "sessionId": session_id,
                            "timestamp": datetime.now(UTC).isoformat(),
                            "event": {"type": "agent.interrupted"},
                        }
                    )
                )
            elif event_type == "session.reconnect":
                recovery = await manager.get_recovery_state(session_id)
                await websocket.send_text(
                    json.dumps(
                        {
                            "seq": seq,
                            "sessionId": session_id,
                            "timestamp": datetime.now(UTC).isoformat(),
                            "event": {
                                "type": "session.reconnected",
                                "sessionId": session_id,
                                "lastSequence": recovery.get("seq", 0),
                            },
                        }
                    )
                )
            elif event_type == "user.speech.ended":
                await websocket.send_text(
                    json.dumps(
                        {
                            "seq": seq,
                            "sessionId": session_id,
                            "timestamp": datetime.now(UTC).isoformat(),
                            "event": {"type": "agent.thinking", "phase": "understanding"},
                        }
                    )
                )
            elif event_type == "session.end":
                await websocket.send_text(
                    json.dumps(
                        {
                            "seq": seq,
                            "sessionId": session_id,
                            "timestamp": datetime.now(UTC).isoformat(),
                            "event": {"type": "session.ended", "reason": "user_ended"},
                        }
                    )
                )
                break
            else:
                await websocket.send_text(
                    json.dumps(
                        {
                            "seq": seq,
                            "sessionId": session_id,
                            "timestamp": datetime.now(UTC).isoformat(),
                            "event": incoming,
                        }
                    )
                )
    except WebSocketDisconnect:
        return
