"""Tests for health endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_healthz(client: AsyncClient):
    """Test health check endpoint."""
    response = await client.get("/healthz")
    
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_readyz(client: AsyncClient):
    """Test readiness check endpoint."""
    response = await client.get("/readyz")
    
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "database" in data
