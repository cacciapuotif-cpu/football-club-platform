"""Test health endpoints."""

import pytest


def test_healthz(client):
    """Test health check endpoint."""
    response = client.get("/healthz")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "Football Club Platform" in data["service"]


def test_readyz(client):
    """Test readiness check endpoint."""
    response = client.get("/readyz")
    assert response.status_code in {200, 503}
    data = response.json()
    assert data["status"] in {"ready", "not_ready"}
    assert "checks" in data
    assert "database" in data["checks"]
    assert "redis" in data["checks"]


def test_root(client):
    """Test root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "Football Club Platform API"
    assert data["tagline"] == "Gestionale per Società di Calcio"
