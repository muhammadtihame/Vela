"""Health, readiness, and Prometheus-compatible metrics endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import PlainTextResponse

from app.core.telemetry import estimate_cost_per_hour

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "vela-backend"}


@router.get("/ready")
async def ready(request: Request) -> dict[str, object]:
    registry = request.app.state.registry
    providers = [
        {"id": p.id, "available": p.available}
        for p in registry.list_providers()
    ]
    return {
        "status": "ready",
        "redis_connected": request.app.state.ephemeral.is_redis_connected,
        "providers": providers,
        "hourly_cost_estimates": {
            "google": estimate_cost_per_hour("google"),
            "openai": estimate_cost_per_hour("openai"),
            "local": estimate_cost_per_hour("local"),
        },
    }


@router.get("/metrics", response_class=PlainTextResponse)
async def metrics(request: Request) -> str:
    registry = request.app.state.registry
    lines = [
        "# HELP vela_provider_available Whether an AI provider has valid config (1/0).",
        "# TYPE vela_provider_available gauge",
    ]
    for p in registry.list_providers():
        lines.append(f'vela_provider_available{{provider="{p.id}"}} {1 if p.available else 0}')
    return "\n".join(lines) + "\n"
