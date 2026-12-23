"""Shared pytest fixtures with isolated SQLite DB and mock AI providers."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.core.rate_limit import rate_limiter
from app.db.session import init_db, reset_db_engine
from app.main import create_app
from app.providers.base import ReasoningProvider, VisionProvider


class MockVisionProvider(VisionProvider):
    provider_id = "mock_vision"

    def is_available(self) -> tuple[bool, str | None]:
        return True, None

    async def analyze_frame(self, image: bytes, context: str) -> dict[str, Any]:
        return {
            "provider": self.provider_id,
            "model": "mock-vision-1",
            "summary": "Internship application form showing Name, Email, and Submit button.",
            "usage": {"total_tokens": 120},
        }


class MockReasoningProvider(ReasoningProvider):
    provider_id = "mock_reasoning"

    def is_available(self) -> tuple[bool, str | None]:
        return True, None

    async def plan(self, instruction: str, context: dict[str, Any]) -> dict[str, Any]:
        lower = instruction.lower()
        if "submit" in lower:
            return {
                "goal": instruction,
                "steps": [
                    {"action": "inspect_screen", "requires_confirmation": False},
                    {"action": "tap", "target": "Submit Application", "requires_confirmation": False},
                ],
            }
        if "fill" in lower or "personal" in lower:
            return {
                "goal": "Complete internship application",
                "steps": [
                    {"action": "inspect_screen"},
                    {"action": "identify_form_fields"},
                    {
                        "action": "type_text",
                        "target": "Email",
                        "value": "alex@example.com",
                        "requires_confirmation": False,
                    },
                    {"action": "verify_fields"},
                ],
            }
        return {
            "goal": instruction,
            "steps": [{"action": "open_url", "target": "https://vela.ai", "requires_confirmation": False}],
        }


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    db_file = tmp_path / "test_vela.db"
    return Settings(
        vela_env="test",
        vela_debug=False,
        vela_jwt_secret="test-secret-key-at-least-32-characters-long",
        database_url=f"sqlite+aiosqlite:///{db_file}",
        redis_enabled=False,
        livekit_api_key="test_lk_key",
        livekit_api_secret="test_lk_secret_at_least_32_characters_long",
        rate_limit_requests_per_minute=500,
        rate_limit_frames_per_second=20,
    )


@pytest_asyncio.fixture
async def app(test_settings: Settings, monkeypatch: pytest.MonkeyPatch):
    rate_limiter.reset()
    await reset_db_engine()
    monkeypatch.setattr("app.db.session.get_settings", lambda: test_settings)
    application = create_app(test_settings)
    application.state.registry.vision["google"] = MockVisionProvider()
    application.state.registry.reasoning["openai"] = MockReasoningProvider()
    application.state.registry.reasoning["google"] = MockReasoningProvider()
    await init_db()
    try:
        yield application
    finally:
        await reset_db_engine()


@pytest_asyncio.fixture
async def client(app) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient) -> dict[str, str]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "alex@vela.ai",
            "password": "StrongPassword123!",
            "full_name": "Alex Rivera",
        },
    )
    assert resp.status_code == 201
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
