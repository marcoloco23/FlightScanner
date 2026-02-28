"""Amadeus flight provider — uses the Amadeus Self-Service API.

Free tier: 500 API calls/month. Provides real GDS (Global Distribution System) data.
Docs: https://developers.amadeus.com/
"""

from __future__ import annotations

import datetime
import logging
from typing import Any

import httpx

from flightscanner.config import settings
from flightscanner.schemas.flight import FlightResult, SearchRequest

logger = logging.getLogger(__name__)

_TOKEN_URL = "https://api.amadeus.com/v1/security/oauth2/token"
_SEARCH_URL = "https://api.amadeus.com/v2/shopping/flight-offers"


class AmadeusProvider:
    """Amadeus Self-Service API provider."""

    def __init__(self) -> None:
        self._access_token: str | None = None
        self._token_expires_at: datetime.datetime | None = None
        self._client = httpx.AsyncClient(timeout=30.0)

    @property
    def name(self) -> str:
        return "Amadeus"

    async def _ensure_token(self) -> str:
        """Obtain or refresh the OAuth2 access token."""
        now = datetime.datetime.now(datetime.UTC)
        if self._access_token and self._token_expires_at and now < self._token_expires_at:
            return self._access_token

        resp = await self._client.post(
            _TOKEN_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": settings.amadeus_api_key,
                "client_secret": settings.amadeus_api_secret,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        self._access_token = data["access_token"]
        self._token_expires_at = now + datetime.timedelta(seconds=data["expires_in"] - 60)
        return self._access_token

    async def search(self, request: SearchRequest) -> list[FlightResult]:
        """Search Amadeus for flight offers."""
        if not settings.amadeus_api_key:
            logger.warning("Amadeus API key not configured, skipping provider")
            return []

        try:
            token = await self._ensure_token()
        except httpx.HTTPError:
            logger.exception("Failed to authenticate with Amadeus")
            return []

        params: dict[str, Any] = {
            "originLocationCode": request.origin.upper(),
            "destinationLocationCode": request.destination.upper(),
            "departureDate": request.departure_date.isoformat(),
            "adults": request.adults,
            "currencyCode": request.currency,
            "max": 50,
        }
        if request.return_date:
            params["returnDate"] = request.return_date.isoformat()
        if request.max_stops is not None:
            params["nonStop"] = request.max_stops == 0

        try:
            resp = await self._client.get(
                _SEARCH_URL,
                params=params,
                headers={"Authorization": f"Bearer {token}"},
            )
            resp.raise_for_status()
        except httpx.HTTPError:
            logger.exception("Amadeus search request failed")
            return []

        return self._parse_results(resp.json(), request)

    def _parse_results(self, data: dict[str, Any], request: SearchRequest) -> list[FlightResult]:
        """Parse Amadeus flight-offers response into FlightResult objects."""
        results: list[FlightResult] = []
        for offer in data.get("data", []):
            try:
                price = float(offer["price"]["total"])
                currency = offer["price"].get("currency", request.currency)

                # Extract first itinerary info
                itinerary = offer["itineraries"][0]
                segments = itinerary["segments"]
                airline = segments[0].get("carrierCode", "Unknown")
                stops = len(segments) - 1

                # Parse duration (ISO 8601 format like PT2H30M)
                duration_minutes = self._parse_duration(itinerary.get("duration", ""))

                results.append(
                    FlightResult(
                        origin=request.origin.upper(),
                        destination=request.destination.upper(),
                        departure_date=request.departure_date,
                        return_date=request.return_date,
                        price=price,
                        currency=currency,
                        airline=airline,
                        stops=stops,
                        duration_minutes=duration_minutes,
                        provider=self.name,
                    )
                )
            except (KeyError, ValueError, IndexError):
                logger.debug("Skipping malformed Amadeus offer", exc_info=True)
                continue

        return results

    @staticmethod
    def _parse_duration(iso_duration: str) -> int | None:
        """Parse ISO 8601 duration (e.g. 'PT2H30M') to minutes."""
        if not iso_duration:
            return None
        hours = 0
        minutes = 0
        remaining = iso_duration.replace("PT", "")
        if "H" in remaining:
            h_part, remaining = remaining.split("H", 1)
            hours = int(h_part)
        if "M" in remaining:
            m_part = remaining.replace("M", "")
            minutes = int(m_part) if m_part else 0
        return hours * 60 + minutes

    async def health_check(self) -> bool:
        """Check if Amadeus credentials are valid."""
        if not settings.amadeus_api_key:
            return False
        try:
            await self._ensure_token()
            return True
        except httpx.HTTPError:
            return False
