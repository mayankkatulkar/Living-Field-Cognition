"""Tests for authentication endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_user(client: AsyncClient, test_user_data):
    """Test user registration."""
    response = await client.post("/v1/auth/register", json=test_user_data)
    
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient, test_user_data):
    """Test that duplicate email registration fails."""
    # Register first user
    await client.post("/v1/auth/register", json=test_user_data)
    
    # Try to register with same email
    response = await client.post("/v1/auth/register", json=test_user_data)
    
    assert response.status_code == 409
    assert "already registered" in response.json()["detail"]


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient, test_user_data):
    """Test successful login."""
    # Register user
    await client.post("/v1/auth/register", json=test_user_data)
    
    # Login
    response = await client.post("/v1/auth/login", json=test_user_data)
    
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data


@pytest.mark.asyncio
async def test_login_invalid_password(client: AsyncClient, test_user_data):
    """Test login with invalid password."""
    # Register user
    await client.post("/v1/auth/register", json=test_user_data)
    
    # Try to login with wrong password
    response = await client.post("/v1/auth/login", json={
        "email": test_user_data["email"],
        "password": "wrongpassword",
    })
    
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_nonexistent_user(client: AsyncClient):
    """Test login with nonexistent user."""
    response = await client.post("/v1/auth/login", json={
        "email": "nonexistent@example.com",
        "password": "password123",
    })
    
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token(client: AsyncClient, test_user_data):
    """Test token refresh."""
    # Register user
    register_response = await client.post("/v1/auth/register", json=test_user_data)
    refresh_token = register_response.json()["refresh_token"]
    
    # Refresh
    response = await client.post("/v1/auth/refresh", json={
        "refresh_token": refresh_token,
    })
    
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
