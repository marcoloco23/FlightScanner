"""Shared test fixtures."""

from __future__ import annotations

import datetime
from collections.abc import AsyncGenerator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from flightscanner.db import Base, get_session

# Import models so they register with Base.metadata
from flightscanner.models.alert import PriceAlert  # noqa: F401
from flightscanner.models.flight import FlightPrice  # noqa: F401
from flightscanner.schemas.flight import FlightResult, SearchRequest

_TEST_DB_PATH = Path("test.db")
TEST_DATABASE_URL = f"sqlite+aiosqlite:///{_TEST_DB_PATH}"


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide a clean async database session backed by SQLite file."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)

    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    # Drop tables and clean up
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

    if _TEST_DB_PATH.exists():  # noqa: ASYNC240
        _TEST_DB_PATH.unlink()  # noqa: ASYNC240


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Provide an httpx async test client with DB session override."""
    from flightscanner.app import create_app

    app = create_app()

    async def _override_session() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_session] = _override_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def sample_search_request() -> SearchRequest:
    """A reusable sample search request."""
    return SearchRequest(
        origin="JFK",
        destination="LAX",
        departure_date=datetime.date(2026, 6, 15),
        adults=1,
    )


@pytest.fixture
def sample_flight_result() -> FlightResult:
    """A reusable sample flight result."""
    return FlightResult(
        origin="JFK",
        destination="LAX",
        departure_date=datetime.date(2026, 6, 15),
        price=199.99,
        currency="USD",
        airline="AA",
        stops=0,
        duration_minutes=330,
        provider="TestProvider",
    )
