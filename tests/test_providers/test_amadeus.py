"""Tests for the Amadeus provider — uses mocked HTTP responses."""

from __future__ import annotations

import datetime

from flightscanner.providers.amadeus import AmadeusProvider
from flightscanner.schemas.flight import SearchRequest


def test_parse_duration() -> None:
    """ISO 8601 duration parsing works correctly."""
    assert AmadeusProvider._parse_duration("PT2H30M") == 150
    assert AmadeusProvider._parse_duration("PT5H") == 300
    assert AmadeusProvider._parse_duration("PT45M") == 45
    assert AmadeusProvider._parse_duration("") is None


def test_parse_results_handles_empty() -> None:
    """Empty API response yields empty list."""
    provider = AmadeusProvider()
    request = SearchRequest(
        origin="JFK",
        destination="LAX",
        departure_date=datetime.date(2026, 6, 15),
    )
    results = provider._parse_results({"data": []}, request)
    assert results == []


def test_parse_results_extracts_flights() -> None:
    """Well-formed Amadeus response is correctly parsed."""
    provider = AmadeusProvider()
    request = SearchRequest(
        origin="JFK",
        destination="LAX",
        departure_date=datetime.date(2026, 6, 15),
    )
    api_response = {
        "data": [
            {
                "price": {"total": "199.99", "currency": "USD"},
                "itineraries": [
                    {
                        "duration": "PT5H30M",
                        "segments": [
                            {"carrierCode": "AA", "departure": {}, "arrival": {}},
                        ],
                    }
                ],
            },
            {
                "price": {"total": "299.99", "currency": "USD"},
                "itineraries": [
                    {
                        "duration": "PT8H15M",
                        "segments": [
                            {"carrierCode": "DL", "departure": {}, "arrival": {}},
                            {"carrierCode": "DL", "departure": {}, "arrival": {}},
                        ],
                    }
                ],
            },
        ]
    }

    results = provider._parse_results(api_response, request)

    assert len(results) == 2
    assert results[0].price == 199.99
    assert results[0].airline == "AA"
    assert results[0].stops == 0
    assert results[0].duration_minutes == 330

    assert results[1].price == 299.99
    assert results[1].airline == "DL"
    assert results[1].stops == 1
    assert results[1].duration_minutes == 495
