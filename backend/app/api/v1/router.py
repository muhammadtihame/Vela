"""API v1 router aggregator."""

from fastapi import APIRouter

from app.api.v1 import agent, auth, health, memory, providers, sessions

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(sessions.router)
api_router.include_router(memory.router)
api_router.include_router(providers.router)
api_router.include_router(agent.router)
