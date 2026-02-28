"""Deal detection service — identifies flights priced significantly below average."""

from __future__ import annotations

import logging

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from flightscanner.models.flight import FlightPrice
from flightscanner.schemas.flight import FlightResult

logger = logging.getLogger(__name__)

# A flight is a "deal" if it's this much below the historical average
DEAL_THRESHOLD_PERCENT = 0.20  # 20% below average


async def is_deal(session: AsyncSession, flight: FlightResult) -> bool:
    """Check if a flight price is significantly below the historical average for this route."""
    stmt = select(func.avg(FlightPrice.price)).where(
        FlightPrice.origin == flight.origin,
        FlightPrice.destination == flight.destination,
    )
    result = await session.execute(stmt)
    avg_price = result.scalar()

    if avg_price is None:
        # No history — can't determine if it's a deal yet
        return False

    threshold = float(avg_price) * (1 - DEAL_THRESHOLD_PERCENT)
    return flight.price <= threshold


async def store_price(session: AsyncSession, flight: FlightResult) -> None:
    """Store a flight price observation for historical tracking."""
    record = FlightPrice(
        origin=flight.origin,
        destination=flight.destination,
        departure_date=flight.departure_date,
        return_date=flight.return_date,
        price=flight.price,
        currency=flight.currency,
        airline=flight.airline,
        stops=flight.stops,
        duration_minutes=flight.duration_minutes,
        provider=flight.provider,
        deep_link=flight.deep_link,
    )
    session.add(record)
    await session.commit()
