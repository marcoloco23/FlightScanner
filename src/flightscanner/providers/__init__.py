"""Flight data providers — pluggable adapters for different flight APIs."""

from flightscanner.providers.base import FlightProvider

__all__ = ["FlightProvider"]
