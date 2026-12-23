"""Abstract provider-independent AI interfaces."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from typing import Any


class ProviderError(Exception):
    """Base error raised by AI provider adapters."""


class ProviderUnavailableError(ProviderError):
    """Raised when a provider is unconfigured, disabled, or unreachable."""


class RealtimeProvider(ABC):
    """Full-duplex realtime multimodal streaming session provider."""

    provider_id: str

    @abstractmethod
    def is_available(self) -> tuple[bool, str | None]:
        """Return (available, reason_if_unavailable)."""

    @abstractmethod
    async def create_session(self, config: dict[str, Any]) -> str:
        """Create and open a realtime session, returning its session_id."""

    @abstractmethod
    async def send_audio(self, session_id: str, audio: bytes) -> None:
        """Stream PCM16/Opus audio bytes to the provider."""

    @abstractmethod
    async def send_video_frame(self, session_id: str, frame: bytes) -> None:
        """Stream compressed JPEG screen frame bytes to the provider."""

    @abstractmethod
    async def interrupt(self, session_id: str) -> None:
        """Signal user barge-in to cancel in-flight assistant audio output."""

    @abstractmethod
    def receive_events(self, session_id: str) -> AsyncIterator[dict[str, Any]]:
        """Yield normalized AgentEvent dictionaries."""

    @abstractmethod
    async def close_session(self, session_id: str) -> None:
        """Close the provider session and free network resources."""


class VisionProvider(ABC):
    """Single-frame or multi-frame visual understanding provider."""

    provider_id: str

    @abstractmethod
    def is_available(self) -> tuple[bool, str | None]:
        """Return (available, reason_if_unavailable)."""

    @abstractmethod
    async def analyze_frame(self, image: bytes, context: str) -> dict[str, Any]:
        """Analyze a JPEG frame with optional contextual prompt."""


class ReasoningProvider(ABC):
    """Structured planning and verification reasoning provider."""

    provider_id: str

    @abstractmethod
    def is_available(self) -> tuple[bool, str | None]:
        """Return (available, reason_if_unavailable)."""

    @abstractmethod
    async def plan(self, instruction: str, context: dict[str, Any]) -> dict[str, Any]:
        """Return a structured plan JSON object for the given instruction and context."""


class ToolProvider(ABC):
    """Abstract tool execution provider."""

    @abstractmethod
    async def execute(self, action: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Execute a named tool action with structured arguments."""
