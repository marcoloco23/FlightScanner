"""Flight search API endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from flightscanner.app import get_search_service
from flightscanner.schemas.flight import SearchRequest, SearchResponse

router = APIRouter(prefix="/api/flights", tags=["flights"])


@router.post("/search", response_model=SearchResponse)
async def search_flights(request: SearchRequest) -> SearchResponse:
    """Search for flights across all configured providers.

    Fans out the search to all available flight data providers concurrently
    and returns merged, deduplicated, price-sorted results.
    """
    service = get_search_service()
    return await service.search(request)
