"""FastAPI application factory."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import structlog
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from flightscanner.config import settings
from flightscanner.providers.amadeus import AmadeusProvider
from flightscanner.providers.base import FlightProvider
from flightscanner.providers.kiwi import KiwiProvider
from flightscanner.services.search import SearchService

_search_service: SearchService | None = None
_static_dir = Path(__file__).parent / "static"


def _configure_logging() -> None:
    """Set up structlog for structured JSON logging."""
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    logging.basicConfig(level=log_level, format="%(message)s")
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.processors.TimeStamper(fmt="iso"),
            (
                structlog.dev.ConsoleRenderer()
                if settings.is_development
                else structlog.processors.JSONRenderer()
            ),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def _build_providers() -> list[FlightProvider]:
    """Instantiate all configured flight data providers."""
    providers: list[Any] = []

    if settings.amadeus_api_key:
        providers.append(AmadeusProvider())
    if settings.kiwi_api_key:
        providers.append(KiwiProvider())

    return providers


def get_search_service() -> SearchService:
    """Get the search service singleton. Used by API routers."""
    if _search_service is None:
        raise RuntimeError("App not initialized — search service unavailable")
    return _search_service


@asynccontextmanager
async def lifespan(app: FastAPI):  # type: ignore[no-untyped-def]
    """Application lifespan — initialize providers on startup, clean up on shutdown."""
    global _search_service
    _configure_logging()

    providers = _build_providers()
    _search_service = SearchService(providers)

    log = structlog.get_logger()
    await log.ainfo(
        "FlightScanner started",
        providers=[p.name for p in providers],
        environment=settings.app_env,
    )
    yield
    _search_service = None
    await log.ainfo("FlightScanner stopped")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="FlightScanner",
        description="A flight deal scanner that monitors prices across multiple providers.",
        version="0.1.0",
        lifespan=lifespan,
    )

    # Mount static files
    if _static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(_static_dir)), name="static")

    # Register API routers
    from flightscanner.api.alerts import router as alerts_router
    from flightscanner.api.flights import router as flights_router
    from flightscanner.api.health import router as health_router
    from flightscanner.api.pages import router as pages_router

    app.include_router(health_router)
    app.include_router(flights_router)
    app.include_router(alerts_router)
    app.include_router(pages_router)

    return app


# Module-level app instance for `uvicorn flightscanner.app:app`
app = create_app()
