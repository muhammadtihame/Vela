from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from sarvamai.core.api_error import ApiError

from app.providers.base import ProviderUnavailableError
from app.providers.sarvam import SarvamReasoningProvider


class FakeCompletions:
    def __init__(self, content: str) -> None:
        self.content = content
        self.arguments: dict[str, Any] | None = None

    async def completions_v2(self, **kwargs: Any) -> Any:
        self.arguments = kwargs
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=self.content))]
        )


class FakeClient:
    def __init__(self, content: str) -> None:
        self.chat = FakeCompletions(content)

class FailingCompletions:
    async def completions_v2(self, **_: Any) -> Any:
        raise ApiError(status_code=401)


class FailingClient:
    def __init__(self) -> None:
        self.chat = FailingCompletions()


async def test_sarvam_provider_returns_json_plan(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeClient('{"goal":"Open settings","steps":[{"action":"tap","target":"Settings"}]}')
    monkeypatch.setattr(
        "app.providers.sarvam.AsyncSarvamAI",
        lambda **_: fake,
    )
    provider = SarvamReasoningProvider(api_key="test-key", model="deepseekv4.1-flash-1214")

    plan = await provider.plan(
        "Open settings",
        {"platform": "android", "screen_context": "Settings icon"},
    )

    assert plan["goal"] == "Open settings"
    assert fake.chat.arguments is not None
    assert fake.chat.arguments["model"] == "deepseekv4.1-flash-1214"
    assert fake.chat.arguments["response_format"] == {"type": "json_object"}


async def test_sarvam_provider_rejects_malformed_plan(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeClient("not json")
    monkeypatch.setattr("app.providers.sarvam.AsyncSarvamAI", lambda **_: fake)
    provider = SarvamReasoningProvider(api_key="test-key", model="deepseekv4.1-flash-1214")

    with pytest.raises(ProviderUnavailableError, match="invalid JSON"):
        await provider.plan("Open settings", {})


async def test_sarvam_provider_rejects_malformed_steps(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeClient('{"goal":"Open settings","steps":"tap"}')
    monkeypatch.setattr("app.providers.sarvam.AsyncSarvamAI", lambda **_: fake)
    provider = SarvamReasoningProvider(api_key="test-key", model="deepseekv4.1-flash-1214")

    with pytest.raises(ProviderUnavailableError, match="action-step list"):
        await provider.plan("Open settings", {})


async def test_sarvam_provider_surfaces_api_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.providers.sarvam.AsyncSarvamAI", lambda **_: FailingClient())
    provider = SarvamReasoningProvider(api_key="test-key", model="deepseekv4.1-flash-1214")

    with pytest.raises(ProviderUnavailableError, match="HTTP 401"):
        await provider.plan("Open settings", {})
