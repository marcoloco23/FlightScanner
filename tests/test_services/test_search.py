"""Tests for the search aggregation service."""

from __future__ import annotations

import datetime
from unittest.mock import AsyncMock

import pytest

from flightscanner.schemas.flight import FlightResult, SearchRequest
from flightscanner.services.search import SearchService


@pytest.fixture
def search_request() -> SearchRequest:
    return SearchRequest(
        origin="JFK",
        destination="LAX",
        departure_date=datetime.date(2026, 6, 15),
    )


def _make_result(price: float, provider: str, stops: int = 0) -> FlightResult:
    return FlightResult(
        origin="JFK",
        destination="LAX",
        departure_date=datetime.date(2026, 6, 15),
        price=price,
        airline="AA",
        stops=stops,
        provider=provider,
    )


async def test_search_merges_providers(search_request: SearchRequest) -> None:
    """Results from multiple providers are merged and sorted by price."""
    provider_a = AsyncMock()
    provider_a.name = "ProviderA"
    provider_a.search.return_value = [_make_result(300, "ProviderA")]

    provider_b = AsyncMock()
    provider_b.name = "ProviderB"
    provider_b.search.return_value = [_make_result(150, "ProviderB")]

    service = SearchService([provider_a, provider_b])
    response = await service.search(search_request)

    assert response.count == 2
    assert response.results[0].price == 150  # Cheapest first
    assert response.cheapest is not None
    assert response.cheapest.provider == "ProviderB"


async def test_search_handles_provider_failure(search_request: SearchRequest) -> None:
    """If one provider fails, the other results still come through."""
    good_provider = AsyncMock()
    good_provider.name = "Good"
    good_provider.search.return_value = [_make_result(200, "Good")]

    bad_provider = AsyncMock()
    bad_provider.name = "Bad"
    bad_provider.search.side_effect = RuntimeError("API down")

    service = SearchService([good_provider, bad_provider])
    response = await service.search(search_request)

    assert response.count == 1
    assert response.results[0].provider == "Good"


async def test_search_filters_by_max_stops() -> None:
    """max_stops filter removes flights with too many stops."""
    provider = AsyncMock()
    provider.name = "Test"
    provider.search.return_value = [
        _make_result(100, "Test", stops=0),
        _make_result(80, "Test", stops=2),
    ]

    request = SearchRequest(
        origin="JFK",
        destination="LAX",
        departure_date=datetime.date(2026, 6, 15),
        max_stops=0,
    )
    service = SearchService([provider])
    response = await service.search(request)

    assert response.count == 1
    assert response.results[0].stops == 0


async def test_search_empty_results(search_request: SearchRequest) -> None:
    """No providers returning results yields empty response."""
    provider = AsyncMock()
    provider.name = "Empty"
    provider.search.return_value = []

    service = SearchService([provider])
    response = await service.search(search_request)

    assert response.count == 0
    assert response.cheapest is None
