"""Alert service — CRUD and matching for price alerts."""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from flightscanner.models.alert import PriceAlert
from flightscanner.schemas.alert import AlertCreate, AlertResponse
from flightscanner.schemas.flight import FlightResult

logger = logging.getLogger(__name__)


async def create_alert(session: AsyncSession, data: AlertCreate) -> AlertResponse:
    """Create a new price alert."""
    alert = PriceAlert(
        origin=data.origin.upper(),
        destination=data.destination.upper(),
        max_price=data.max_price,
        currency=data.currency,
        departure_from=data.departure_from,
        departure_to=data.departure_to,
        email=data.email,
    )
    session.add(alert)
    await session.commit()
    await session.refresh(alert)
    return _to_response(alert)


async def list_alerts(session: AsyncSession) -> list[AlertResponse]:
    """List all active price alerts."""
    stmt = select(PriceAlert).where(PriceAlert.is_active.is_(True)).order_by(PriceAlert.created_at)
    result = await session.execute(stmt)
    return [_to_response(a) for a in result.scalars().all()]


async def delete_alert(session: AsyncSession, alert_id: str) -> bool:
    """Deactivate a price alert. Returns True if found."""
    stmt = select(PriceAlert).where(PriceAlert.id == alert_id)
    result = await session.execute(stmt)
    alert = result.scalar_one_or_none()
    if alert is None:
        return False
    alert.is_active = False
    await session.commit()
    return True


async def find_matching_alerts(session: AsyncSession, flight: FlightResult) -> list[PriceAlert]:
    """Find all active alerts that match a given flight result."""
    stmt = select(PriceAlert).where(
        PriceAlert.is_active.is_(True),
        PriceAlert.origin == flight.origin,
        PriceAlert.destination == flight.destination,
        PriceAlert.max_price >= flight.price,
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


def _to_response(alert: PriceAlert) -> AlertResponse:
    return AlertResponse(
        id=alert.id,
        origin=alert.origin,
        destination=alert.destination,
        max_price=float(alert.max_price),
        currency=alert.currency,
        departure_from=alert.departure_from,
        departure_to=alert.departure_to,
        email=alert.email,
        is_active=alert.is_active,
        created_at=alert.created_at,
    )
