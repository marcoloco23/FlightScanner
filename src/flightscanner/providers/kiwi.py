"""Kiwi (Tequila) flight provider — uses the Tequila/Kiwi.com API.

Free tier available. Known for "virtual interlining" — combining flights from
different airlines that don't normally sell together.
Docs: https://tequila.kiwi.com/
"""

from __future__ import annotations

import datetime
import logging
from typing import Any

import httpx

from flightscanner.config import settings
from flightscanner.schemas.flight import FlightResult, SearchRequest

logger = logging.getLogger(__name__)

_SEARCH_URL = "https://api.tequila.kiwi.com/v2/search"


class KiwiProvider:
    """Kiwi/Tequila API provider."""

    def __init__(self) -> None:
        self._client = httpx.AsyncClient(timeout=30.0)

    @property
    def name(self) -> str:
        return "Kiwi"

    async def search(self, request: SearchRequest) -> list[FlightResult]:
        """Search Kiwi for flights."""
        if not settings.kiwi_api_key:
            logger.warning("Kiwi API key not configured, skipping provider")
            return []

        params: dict[str, Any] = {
            "fly_from": request.origin.upper(),
            "fly_to": request.destination.upper(),
            "date_from": request.departure_date.strftime("%d/%m/%Y"),
            "date_to": request.departure_date.strftime("%d/%m/%Y"),
            "adults": request.adults,
            "curr": request.currency,
            "limit": 50,
            "sort": "price",
        }
        if request.return_date:
            params["return_from"] = request.return_date.strftime("%d/%m/%Y")
            params["return_to"] = request.return_date.strftime("%d/%m/%Y")
            params["flight_type"] = "round"
        else:
            params["flight_type"] = "oneway"

        if request.max_stops is not None:
            params["max_stopovers"] = request.max_stops

        try:
            resp = await self._client.get(
                _SEARCH_URL,
                params=params,
                headers={"apikey": settings.kiwi_api_key},
            )
            resp.raise_for_status()
        except httpx.HTTPError:
            logger.exception("Kiwi search request failed")
            return []

        return self._parse_results(resp.json(), request)

    def _parse_results(self, data: dict[str, Any], request: SearchRequest) -> list[FlightResult]:
        """Parse Kiwi response into FlightResult objects."""
        results: list[FlightResult] = []
        for flight in data.get("data", []):
            try:
                price = float(flight["price"])
                airline_codes: list[str] = flight.get("airlines", [])
                airline = ", ".join(airline_codes) if airline_codes else "Unknown"

                # Count route segments for stops
                route = flight.get("route", [])
                outbound_stops = max(0, len(route) - 1)

                # Duration in minutes
                duration = flight.get("duration", {}).get("departure")
                duration_minutes = duration // 60 if duration else None

                deep_link = flight.get("deep_link")

                results.append(
                    FlightResult(
                        origin=request.origin.upper(),
                        destination=request.destination.upper(),
                        departure_date=request.departure_date,
                        return_date=request.return_date,
                        price=price,
                        currency=request.currency,
                        airline=airline,
                        stops=outbound_stops,
                        duration_minutes=duration_minutes,
                        provider=self.name,
                        deep_link=deep_link,
                    )
                )
            except (KeyError, ValueError, IndexError):
                logger.debug("Skipping malformed Kiwi result", exc_info=True)
                continue

        return results

    async def health_check(self) -> bool:
        """Check if Kiwi API is reachable."""
        if not settings.kiwi_api_key:
            return False
        try:
            resp = await self._client.get(
                "https://api.tequila.kiwi.com/v2/search",
                params={
                    "fly_from": "JFK",
                    "fly_to": "LAX",
                    "date_from": (datetime.date.today() + datetime.timedelta(days=30)).strftime(
                        "%d/%m/%Y"
                    ),
                    "date_to": (datetime.date.today() + datetime.timedelta(days=30)).strftime(
                        "%d/%m/%Y"
                    ),
                    "adults": 1,
                    "limit": 1,
                },
                headers={"apikey": settings.kiwi_api_key},
            )
            return resp.status_code == 200
        except httpx.HTTPError:
            return False
