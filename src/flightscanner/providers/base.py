"""Abstract flight provider protocol.

All flight data sources implement this protocol. Adding a new source means
creating one new file with a class that satisfies this interface — zero changes
elsewhere in the codebase.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from flightscanner.schemas.flight import FlightResult, SearchRequest


@runtime_checkable
class FlightProvider(Protocol):
    """Protocol that all flight data providers must implement."""

    @property
    def name(self) -> str:
        """Human-readable provider name (e.g. 'Amadeus', 'Kiwi')."""
        ...

    async def search(self, request: SearchRequest) -> list[FlightResult]:
        """Search for flights matching the request.

        Returns a list of FlightResult objects. Providers should handle their own
        rate limiting, authentication, and error handling internally.
        An empty list means no results (not an error).
        """
        ...

    async def health_check(self) -> bool:
        """Return True if this provider is reachable and authenticated."""
        ...
