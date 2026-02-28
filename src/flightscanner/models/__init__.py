"""SQLAlchemy models."""

from flightscanner.models.alert import PriceAlert
from flightscanner.models.flight import FlightPrice

__all__ = ["FlightPrice", "PriceAlert"]
