"""Health check endpoint."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from flightscanner.app import get_search_service

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check() -> dict[str, Any]:
    """Application health check — reports provider status."""
    search_service = get_search_service()
    provider_statuses = {}
    for provider in search_service._providers:
        try:
            healthy = await provider.health_check()
        except Exception:
            healthy = False
        provider_statuses[provider.name] = "ok" if healthy else "unavailable"

    return {
        "status": "ok",
        "providers": provider_statuses,
    }
