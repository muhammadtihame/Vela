"""WebSocket realtime event protocol, barge-in interruption, and reconnection tests."""

from __future__ import annotations

import json

from starlette.testclient import TestClient


def test_ws_protocol_interruption_and_reconnect(app) -> None:
    with TestClient(app) as tc:
        reg = tc.post(
            "/api/v1/auth/register",
            json={"email": "ws@vela.ai", "password": "StrongPassword123!", "full_name": "WS User"},
        )
        assert reg.status_code == 201
        headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
        sess = tc.post("/api/v1/sessions", headers=headers, json={})
        sid = sess.json()["id"]
        tok = tc.post(f"/api/v1/sessions/{sid}/token", headers=headers).json()["ws_token"]

        with tc.websocket_connect(f"/api/v1/sessions/{sid}/events?token={tok}") as ws:
            started = json.loads(ws.receive_text())
            assert started["event"]["type"] == "session.started"

            # Natural barge-in interruption
            ws.send_text(json.dumps({"type": "user.speech.started"}))
            interrupted = json.loads(ws.receive_text())
            assert interrupted["event"]["type"] == "agent.interrupted"

            # Recovery event
            ws.send_text(json.dumps({"type": "session.reconnect"}))
            reconnected = json.loads(ws.receive_text())
            assert reconnected["event"]["type"] == "session.reconnected"
            assert reconnected["event"]["lastSequence"] >= 2

            ws.send_text(json.dumps({"type": "session.end"}))
            ended = json.loads(ws.receive_text())
            assert ended["event"]["type"] == "session.ended"
