"""Search service — fans out queries to multiple providers and aggregates results."""

from __future__ import annotations

import asyncio
import logging

from flightscanner.providers.base import FlightProvider
from flightscanner.schemas.flight import FlightResult, SearchRequest, SearchResponse

logger = logging.getLogger(__name__)


class SearchService:
    """Aggregates flight search across multiple providers."""

    def __init__(self, providers: list[FlightProvider]) -> None:
        self._providers = providers

    async def search(self, request: SearchRequest) -> SearchResponse:
        """Search all providers concurrently and merge results."""
        tasks = [self._safe_search(provider, request) for provider in self._providers]
        all_results_nested = await asyncio.gather(*tasks)

        # Flatten
        results: list[FlightResult] = []
        for provider_results in all_results_nested:
            results.extend(provider_results)

        # Sort by price
        results.sort(key=lambda r: r.price)

        # Apply max_stops filter if set
        if request.max_stops is not None:
            results = [r for r in results if r.stops <= request.max_stops]

        cheapest = results[0] if results else None

        return SearchResponse(
            results=results,
            count=len(results),
            cheapest=cheapest,
        )

    @staticmethod
    async def _safe_search(provider: FlightProvider, request: SearchRequest) -> list[FlightResult]:
        """Search a single provider, catching errors so one failure doesn't break all."""
        try:
            return await provider.search(request)
        except Exception:
            logger.exception("Provider %s failed", provider.name)
            return []
