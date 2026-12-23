"""Session lifecycle, LiveKit/WS token issuance, and frame ingestion endpoint tests."""

from __future__ import annotations

import io

from httpx import AsyncClient
from PIL import Image


def _make_jpeg(color: tuple[int, int, int]) -> bytes:
    img = Image.new("RGB", (640, 480), color=color)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


async def test_session_lifecycle_and_tokens(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    created = await client.post(
        "/api/v1/sessions",
        headers=auth_headers,
        json={"strategy": "native_realtime", "microphone_consent": True},
    )
    assert created.status_code == 201
    sid = created.json()["id"]
    assert created.json()["status"] == "active"

    token_resp = await client.post(f"/api/v1/sessions/{sid}/token", headers=auth_headers)
    assert token_resp.status_code == 200
    tok = token_resp.json()
    assert tok["livekit_configured"] is True
    assert len(tok["livekit_token"]) > 20
    assert len(tok["ws_token"]) > 20

    # First frame accepted & analyzed by mock vision provider
    f1 = await client.post(
        f"/api/v1/sessions/{sid}/frames",
        headers=auth_headers,
        data={"sequence": "1", "analyze": "true"},
        files={"frame": ("f1.jpg", _make_jpeg((15, 25, 45)), "image/jpeg")},
    )
    assert f1.status_code == 200
    body1 = f1.json()
    assert body1["accepted"] is True
    assert "Internship" in (body1["vision_summary"] or "")

    # Duplicate frame discarded
    f2 = await client.post(
        f"/api/v1/sessions/{sid}/frames",
        headers=auth_headers,
        data={"sequence": "2"},
        files={"frame": ("f2.jpg", _make_jpeg((15, 25, 45)), "image/jpeg")},
    )
    assert f2.status_code == 200
    assert f2.json()["accepted"] is False
    assert f2.json()["reason"] == "duplicate"

    # Password field skipped
    f3 = await client.post(
        f"/api/v1/sessions/{sid}/frames",
        headers=auth_headers,
        data={"sequence": "3", "contains_password_field": "true"},
        files={"frame": ("f3.jpg", _make_jpeg((250, 250, 250)), "image/jpeg")},
    )
    assert f3.status_code == 200
    assert f3.json()["accepted"] is False
    assert f3.json()["reason"] == "sensitive_content"

    # End session immediately terminates sharing
    ended = await client.delete(f"/api/v1/sessions/{sid}", headers=auth_headers)
    assert ended.status_code == 200
    assert ended.json()["status"] == "ended"
    assert ended.json()["screen_sharing_active"] is False
