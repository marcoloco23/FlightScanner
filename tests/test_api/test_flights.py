"""Tests for the flight search API endpoint."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from flightscanner.schemas.flight import FlightResult, SearchResponse


@pytest.fixture
def mock_search_response() -> SearchResponse:
    result = FlightResult(
        origin="JFK",
        destination="LAX",
        departure_date="2026-06-15",
        price=199.99,
        currency="USD",
        airline="AA",
        stops=0,
        duration_minutes=330,
        provider="TestProvider",
    )
    return SearchResponse(results=[result], count=1, cheapest=result)


async def test_search_flights(client: AsyncClient, mock_search_response: SearchResponse) -> None:
    """POST /api/flights/search returns flight results."""
    mock_service = AsyncMock()
    mock_service.search.return_value = mock_search_response

    with patch("flightscanner.api.flights.get_search_service", return_value=mock_service):
        response = await client.post(
            "/api/flights/search",
            json={
                "origin": "JFK",
                "destination": "LAX",
                "departure_date": "2026-06-15",
                "adults": 1,
            },
        )

    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 1
    assert data["results"][0]["price"] == 199.99
    assert data["results"][0]["airline"] == "AA"


async def test_search_validation_error(client: AsyncClient) -> None:
    """POST /api/flights/search rejects invalid IATA codes."""
    response = await client.post(
        "/api/flights/search",
        json={
            "origin": "X",  # too short
            "destination": "LAX",
            "departure_date": "2026-06-15",
        },
    )
    assert response.status_code == 422
