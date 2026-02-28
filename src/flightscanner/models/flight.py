"""Flight price model — stores discovered flight prices for history and deal detection."""

from __future__ import annotations

import datetime
from uuid import uuid4

from sqlalchemy import DateTime, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from flightscanner.db import Base


class FlightPrice(Base):
    """A single flight price observation from a provider."""

    __tablename__ = "flight_prices"
    __table_args__ = (
        Index("ix_flight_prices_route", "origin", "destination"),
        Index("ix_flight_prices_departure", "departure_date"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    origin: Mapped[str] = mapped_column(String(3), nullable=False)
    destination: Mapped[str] = mapped_column(String(3), nullable=False)
    departure_date: Mapped[datetime.date] = mapped_column(nullable=False)
    return_date: Mapped[datetime.date | None] = mapped_column(nullable=True)
    price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    airline: Mapped[str] = mapped_column(String(100), nullable=False)
    stops: Mapped[int] = mapped_column(default=0)
    duration_minutes: Mapped[int | None] = mapped_column(nullable=True)
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    deep_link: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    observed_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.datetime.now(datetime.UTC),
    )
