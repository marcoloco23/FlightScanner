"""Price alert API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from flightscanner.db import get_session
from flightscanner.schemas.alert import AlertCreate, AlertResponse
from flightscanner.services import alerts as alert_service

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.post("", response_model=AlertResponse, status_code=201)
async def create_alert(
    data: AlertCreate,
    session: AsyncSession = Depends(get_session),
) -> AlertResponse:
    """Create a new price alert."""
    return await alert_service.create_alert(session, data)


@router.get("", response_model=list[AlertResponse])
async def list_alerts(
    session: AsyncSession = Depends(get_session),
) -> list[AlertResponse]:
    """List all active price alerts."""
    return await alert_service.list_alerts(session)


@router.delete("/{alert_id}", status_code=204)
async def delete_alert(
    alert_id: str,
    session: AsyncSession = Depends(get_session),
) -> None:
    """Deactivate a price alert."""
    found = await alert_service.delete_alert(session, alert_id)
    if not found:
        raise HTTPException(status_code=404, detail="Alert not found")
