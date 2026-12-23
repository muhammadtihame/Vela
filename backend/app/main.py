"""Vela FastAPI application entrypoint."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.agent.orchestrator import AgentOrchestrator
from app.api.v1.router import api_router
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging, get_logger
from app.core.rate_limit import rate_limiter
from app.db.redis import EphemeralStateStore
from app.db.session import close_db, init_db
from app.providers.registry import ProviderRegistry
from app.services.frame_processor import AdaptiveFrameProcessor
from app.services.session_manager import SessionManager

logger = get_logger(__name__)


def create_app(settings_override: Settings | None = None) -> FastAPI:
    settings = settings_override or get_settings()
    configure_logging(debug=settings.vela_debug)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        await init_db()
        await app.state.ephemeral.connect()
        logger.info("Vela backend started", extra={"structured": {"env": settings.vela_env}})
        try:
            yield
        finally:
            await app.state.ephemeral.close()
            await close_db()
            logger.info("Vela backend shut down")

    app = FastAPI(
        title="Vela Multimodal AI Mobile Agent API",
        version="1.0.0",
        description="Backend gateway, provider-independent AI layer, and agent orchestrator for Vela.",
        lifespan=lifespan,
    )

    ephemeral = EphemeralStateStore(redis_url=settings.redis_url, enabled=settings.redis_enabled)
    frame_processor = AdaptiveFrameProcessor(
        max_dimension=settings.screen_max_dimension,
        jpeg_quality=settings.screen_jpeg_quality,
        max_fps=settings.screen_max_fps,
        diff_threshold=settings.screen_diff_threshold,
        adaptive_sampling=settings.screen_adaptive_sampling,
        discard_duplicates=settings.screen_discard_duplicates,
    )
    registry = ProviderRegistry(settings)
    session_manager = SessionManager(settings, ephemeral, frame_processor)
    orchestrator = AgentOrchestrator(settings, registry)

    app.state.settings = settings
    app.state.ephemeral = ephemeral
    app.state.frame_processor = frame_processor
    app.state.registry = registry
    app.state.session_manager = session_manager
    app.state.orchestrator = orchestrator

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def rate_limit_middleware(request: Request, call_next) -> Response:
        if request.url.path.endswith(("/health", "/ready", "/metrics")):
            return await call_next(request)
        client_ip = request.client.host if request.client else "unknown"
        allowed, retry_after = rate_limiter.allow(
            f"ip:{client_ip}",
            max_events=settings.rate_limit_requests_per_minute,
            window_seconds=60.0,
        )
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Retry shortly."},
                headers={"Retry-After": str(int(retry_after) + 1)},
            )
        return await call_next(request)

    app.include_router(api_router, prefix=settings.vela_api_prefix)
    return app


app = create_app()
