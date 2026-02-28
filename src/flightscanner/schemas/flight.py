"""Pydantic schemas for flight search requests and responses."""

from __future__ import annotations

import datetime

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    """Inbound search request from the user."""

    origin: str = Field(min_length=3, max_length=3, description="IATA origin airport code")
    destination: str = Field(
        min_length=3, max_length=3, description="IATA destination airport code"
    )
    departure_date: datetime.date = Field(description="Outbound departure date")
    return_date: datetime.date | None = Field(default=None, description="Optional return date")
    adults: int = Field(default=1, ge=1, le=9)
    max_stops: int | None = Field(default=None, ge=0, le=3)
    currency: str = Field(default="USD", min_length=3, max_length=3)


class FlightResult(BaseModel):
    """A single flight option returned from search."""

    origin: str
    destination: str
    departure_date: datetime.date
    return_date: datetime.date | None = None
    price: float
    currency: str = "USD"
    airline: str
    stops: int = 0
    duration_minutes: int | None = None
    provider: str
    deep_link: str | None = None


class SearchResponse(BaseModel):
    """Aggregated search response."""

    results: list[FlightResult]
    count: int
    cheapest: FlightResult | None = None
