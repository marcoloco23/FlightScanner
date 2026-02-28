"""Tests for the price alerts API endpoints."""

from __future__ import annotations

from httpx import AsyncClient


async def test_create_and_list_alerts(client: AsyncClient) -> None:
    """Create an alert, then verify it appears in the list."""
    # Create
    response = await client.post(
        "/api/alerts",
        json={
            "origin": "JFK",
            "destination": "LAX",
            "max_price": 200.0,
        },
    )
    assert response.status_code == 201
    alert = response.json()
    assert alert["origin"] == "JFK"
    assert alert["destination"] == "LAX"
    assert alert["max_price"] == 200.0
    assert alert["is_active"] is True
    alert_id = alert["id"]

    # List
    response = await client.get("/api/alerts")
    assert response.status_code == 200
    alerts = response.json()
    assert len(alerts) == 1
    assert alerts[0]["id"] == alert_id


async def test_delete_alert(client: AsyncClient) -> None:
    """Create an alert, delete it, verify it's gone."""
    response = await client.post(
        "/api/alerts",
        json={"origin": "SFO", "destination": "ORD", "max_price": 150.0},
    )
    alert_id = response.json()["id"]

    # Delete
    response = await client.delete(f"/api/alerts/{alert_id}")
    assert response.status_code == 204

    # Verify gone from list
    response = await client.get("/api/alerts")
    assert response.json() == []


async def test_delete_nonexistent_alert(client: AsyncClient) -> None:
    """Deleting a non-existent alert returns 404."""
    response = await client.delete("/api/alerts/nonexistent-id")
    assert response.status_code == 404
