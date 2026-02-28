"""Pydantic schemas for price alerts."""

from __future__ import annotations

import datetime

from pydantic import BaseModel, EmailStr, Field


class AlertCreate(BaseModel):
    """Request to create a new price alert."""

    origin: str = Field(min_length=3, max_length=3)
    destination: str = Field(min_length=3, max_length=3)
    max_price: float = Field(gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    departure_from: datetime.date | None = None
    departure_to: datetime.date | None = None
    email: EmailStr | None = None


class AlertResponse(BaseModel):
    """Response for a price alert."""

    id: str
    origin: str
    destination: str
    max_price: float
    currency: str
    departure_from: datetime.date | None = None
    departure_to: datetime.date | None = None
    email: str | None = None
    is_active: bool
    created_at: datetime.datetime
