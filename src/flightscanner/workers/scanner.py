"""Background scanner worker — periodically checks prices for active alerts.

Uses ARQ (async Redis queue) to schedule periodic price scanning tasks.
When a flight matches an alert (price below threshold), it logs the match
(email notification can be plugged in later).
"""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from flightscanner.db import async_session_factory
from flightscanner.models.alert import PriceAlert
from flightscanner.providers.amadeus import AmadeusProvider
from flightscanner.providers.kiwi import KiwiProvider
from flightscanner.schemas.flight import SearchRequest
from flightscanner.services.deals import store_price
from flightscanner.services.search import SearchService

logger = logging.getLogger(__name__)


async def scan_alerts(ctx: dict[str, object]) -> int:
    """Scan all active alerts and check current prices.

    Returns the number of matched alerts (flights found below max_price).
    """
    async with async_session_factory() as session:
        alerts = await _get_active_alerts(session)

    if not alerts:
        logger.info("No active alerts to scan")
        return 0

    # Build providers
    providers = [AmadeusProvider(), KiwiProvider()]
    search_service = SearchService([p for p in providers])

    matches = 0
    for alert in alerts:
        request = SearchRequest(
            origin=alert.origin,
            destination=alert.destination,
            departure_date=alert.departure_from or _next_flexible_date(),
            return_date=None,
            adults=1,
            currency=alert.currency,
        )

        response = await search_service.search(request)

        for flight in response.results:
            if flight.price <= float(alert.max_price):
                matches += 1
                logger.info(
                    "Deal found: %s->%s $%.2f (alert max: $%.2f)",
                    flight.origin,
                    flight.destination,
                    flight.price,
                    float(alert.max_price),
                )
                # Store for price history
                async with async_session_factory() as session:
                    await store_price(session, flight)

    logger.info("Scan complete: %d alerts checked, %d matches", len(alerts), matches)
    return matches


async def _get_active_alerts(session: AsyncSession) -> list[PriceAlert]:
    stmt = select(PriceAlert).where(PriceAlert.is_active.is_(True))
    result = await session.execute(stmt)
    return list(result.scalars().all())


def _next_flexible_date():  # type: ignore[no-untyped-def]
    """Default departure date when alert doesn't specify one."""
    import datetime

    return datetime.date.today() + datetime.timedelta(days=14)
