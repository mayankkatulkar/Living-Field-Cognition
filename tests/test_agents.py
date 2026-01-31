"""Tests for agent endpoints."""

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AgentToken


async def get_auth_headers(client: AsyncClient, test_user_data) -> dict:
    """Helper to get authentication headers."""
    response = await client.post("/v1/auth/register", json=test_user_data)
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_create_agent(client: AsyncClient, test_user_data, test_agent_data):
    """Test agent creation."""
    headers = await get_auth_headers(client, test_user_data)
    
    response = await client.post(
        "/v1/agents",
        json=test_agent_data,
        headers=headers,
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == test_agent_data["name"]
    assert data["capabilities"] == test_agent_data["capabilities"]
    assert data["is_enabled"] is True
    assert "id" in data


@pytest.mark.asyncio
async def test_list_agents(client: AsyncClient, test_user_data, test_agent_data):
    """Test listing agents."""
    headers = await get_auth_headers(client, test_user_data)
    
    # Create an agent
    await client.post("/v1/agents", json=test_agent_data, headers=headers)
    
    # List agents
    response = await client.get("/v1/agents", headers=headers)
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == test_agent_data["name"]


@pytest.mark.asyncio
async def test_update_agent_disable(client: AsyncClient, test_user_data, test_agent_data):
    """Test disabling an agent."""
    headers = await get_auth_headers(client, test_user_data)
    
    # Create an agent
    create_response = await client.post("/v1/agents", json=test_agent_data, headers=headers)
    agent_id = create_response.json()["id"]
    
    # Disable agent
    response = await client.patch(
        f"/v1/agents/{agent_id}",
        json={"is_enabled": False},
        headers=headers,
    )
    
    assert response.status_code == 200
    assert response.json()["is_enabled"] is False


@pytest.mark.asyncio
async def test_create_agent_token(client: AsyncClient, test_user_data, test_agent_data):
    """Test agent token creation returns plaintext token once."""
    headers = await get_auth_headers(client, test_user_data)
    
    # Create an agent
    create_response = await client.post("/v1/agents", json=test_agent_data, headers=headers)
    agent_id = create_response.json()["id"]
    
    # Create token
    response = await client.post(
        f"/v1/agents/{agent_id}/tokens",
        headers=headers,
    )
    
    assert response.status_code == 201
    data = response.json()
    assert "token" in data
    assert data["token"] is not None  # Plaintext token returned
    assert len(data["token"]) > 20  # Token should be substantial


@pytest.mark.asyncio
async def test_agent_token_is_hashed_in_db(
    client: AsyncClient,
    test_user_data,
    test_agent_data,
    test_session: AsyncSession,
):
    """Test that agent tokens are stored hashed in the database."""
    headers = await get_auth_headers(client, test_user_data)
    
    # Create an agent
    create_response = await client.post("/v1/agents", json=test_agent_data, headers=headers)
    agent_id = create_response.json()["id"]
    
    # Create token
    token_response = await client.post(
        f"/v1/agents/{agent_id}/tokens",
        headers=headers,
    )
    plaintext_token = token_response.json()["token"]
    token_id = token_response.json()["id"]
    
    # Check database - token should be hashed
    result = await test_session.execute(
        select(AgentToken).where(AgentToken.id == token_id)
    )
    db_token = result.scalar_one_or_none()
    
    assert db_token is not None
    assert db_token.token_hash != plaintext_token  # Should not be plaintext
    assert db_token.token_hash.startswith("$2b$")  # bcrypt hash format


@pytest.mark.asyncio
async def test_list_agent_tokens_no_plaintext(
    client: AsyncClient,
    test_user_data,
    test_agent_data,
):
    """Test that listing tokens does not return plaintext."""
    headers = await get_auth_headers(client, test_user_data)
    
    # Create an agent
    create_response = await client.post("/v1/agents", json=test_agent_data, headers=headers)
    agent_id = create_response.json()["id"]
    
    # Create token
    await client.post(f"/v1/agents/{agent_id}/tokens", headers=headers)
    
    # List tokens
    response = await client.get(f"/v1/agents/{agent_id}/tokens", headers=headers)
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["token"] is None  # Should not return plaintext


@pytest.mark.asyncio
async def test_revoke_agent_token(client: AsyncClient, test_user_data, test_agent_data):
    """Test revoking an agent token."""
    headers = await get_auth_headers(client, test_user_data)
    
    # Create an agent
    create_response = await client.post("/v1/agents", json=test_agent_data, headers=headers)
    agent_id = create_response.json()["id"]
    
    # Create token
    token_response = await client.post(f"/v1/agents/{agent_id}/tokens", headers=headers)
    token_id = token_response.json()["id"]
    
    # Revoke token
    response = await client.delete(
        f"/v1/agents/{agent_id}/tokens/{token_id}",
        headers=headers,
    )
    
    assert response.status_code == 204
    
    # Verify token is revoked
    list_response = await client.get(f"/v1/agents/{agent_id}/tokens", headers=headers)
    tokens = list_response.json()
    assert tokens[0]["revoked_at"] is not None
