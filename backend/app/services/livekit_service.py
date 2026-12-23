"""LiveKit JWT AccessToken generator for WebRTC audio/video rooms."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from jose import jwt

from app.core.config import Settings


def create_livekit_access_token(
    settings: Settings,
    room_name: str,
    identity: str,
    ttl_seconds: int | None = None,
) -> tuple[str, bool]:
    """Generate a standard HS256 LiveKit room token.

    Returns (token, is_configured). When LIVEKIT_API_KEY/SECRET are not set,
    returns an empty token and is_configured=False so the client knows to use
    the WebSocket realtime fallback or configure LiveKit credentials.
    """
    if not settings.livekit_api_key or not settings.livekit_api_secret:
        return "", False

    ttl = ttl_seconds or settings.vela_realtime_token_ttl_seconds
    now = datetime.now(UTC)
    claims = {
        "iss": settings.livekit_api_key,
        "sub": identity,
        "nbf": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=ttl)).timestamp()),
        "video": {
            "room": room_name,
            "roomJoin": True,
            "canPublish": True,
            "canSubscribe": True,
            "canPublishData": True,
        },
        "metadata": "vela-mobile-agent",
    }
    token = jwt.encode(claims, settings.livekit_api_secret, algorithm="HS256")
    return token, True
