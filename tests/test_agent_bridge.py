"""Tests for agent bridge endpoints."""

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Node


async def get_auth_headers(client: AsyncClient, test_user_data) -> dict:
    """Helper to get authentication headers for user."""
    response = await client.post("/v1/auth/register", json=test_user_data)
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


async def create_agent_with_token(
    client: AsyncClient,
    headers: dict,
    test_agent_data: dict,
) -> tuple[str, str]:
    """Create an agent and return (agent_id, token)."""
    # Create agent
    agent_response = await client.post("/v1/agents", json=test_agent_data, headers=headers)
    agent_id = agent_response.json()["id"]
    
    # Create token
    token_response = await client.post(f"/v1/agents/{agent_id}/tokens", headers=headers)
    token = token_response.json()["token"]
    
    return agent_id, token


@pytest.mark.asyncio
async def test_agent_join_field(
    client: AsyncClient,
    test_user_data,
    test_agent_data,
    test_field_data,
):
    """Test agent joining a field creates a node."""
    user_headers = await get_auth_headers(client, test_user_data)
    
    # Create field
    field_response = await client.post("/v1/fields", json=test_field_data, headers=user_headers)
    field_id = field_response.json()["id"]
    
    # Create agent with token
    agent_id, agent_token = await create_agent_with_token(client, user_headers, test_agent_data)
    agent_headers = {"Authorization": f"Bearer {agent_token}"}
    
    # Join field
    response = await client.post(
        f"/v1/agent/fields/{field_id}/join",
        headers=agent_headers,
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["field_id"] == field_id
    assert data["agent_id"] == agent_id
    assert data["energy"] == 1.0
    assert data["is_active"] is True


@pytest.mark.asyncio
async def test_agent_join_creates_node_in_db(
    client: AsyncClient,
    test_user_data,
    test_agent_data,
    test_field_data,
    test_session: AsyncSession,
):
    """Test that joining a field creates a node in the database."""
    user_headers = await get_auth_headers(client, test_user_data)
    
    # Create field
    field_response = await client.post("/v1/fields", json=test_field_data, headers=user_headers)
    field_id = field_response.json()["id"]
    
    # Create agent with token
    agent_id, agent_token = await create_agent_with_token(client, user_headers, test_agent_data)
    agent_headers = {"Authorization": f"Bearer {agent_token}"}
    
    # Join field
    join_response = await client.post(f"/v1/agent/fields/{field_id}/join", headers=agent_headers)
    node_id = join_response.json()["id"]
    
    # Verify in database
    result = await test_session.execute(
        select(Node).where(Node.id == node_id)
    )
    node = result.scalar_one_or_none()
    
    assert node is not None
    assert str(node.field_id) == field_id
    assert str(node.agent_id) == agent_id
    assert node.is_active is True


@pytest.mark.asyncio
async def test_get_next_task(
    client: AsyncClient,
    test_user_data,
    test_agent_data,
    test_field_data,
):
    """Test agent getting next task."""
    user_headers = await get_auth_headers(client, test_user_data)
    
    # Create field
    field_response = await client.post("/v1/fields", json=test_field_data, headers=user_headers)
    field_id = field_response.json()["id"]
    
    # Create agent with token and join
    _, agent_token = await create_agent_with_token(client, user_headers, test_agent_data)
    agent_headers = {"Authorization": f"Bearer {agent_token}"}
    await client.post(f"/v1/agent/fields/{field_id}/join", headers=agent_headers)
    
    # Create tasks by submitting input
    await client.post(
        f"/v1/fields/{field_id}/input",
        json={"input_text": "Test query"},
        headers=user_headers,
    )
    
    # Get next task
    response = await client.get(
        f"/v1/agent/fields/{field_id}/tasks/next",
        headers=agent_headers,
    )
    
    assert response.status_code == 200
    # May be None if no tasks, or a task object
    data = response.json()
    if data is not None:
        assert "id" in data
        assert "title" in data
        assert data["status"] == "leased"


@pytest.mark.asyncio
async def test_post_packet(
    client: AsyncClient,
    test_user_data,
    test_agent_data,
    test_field_data,
):
    """Test agent posting a packet."""
    user_headers = await get_auth_headers(client, test_user_data)
    
    # Create field
    field_response = await client.post("/v1/fields", json=test_field_data, headers=user_headers)
    field_id = field_response.json()["id"]
    
    # Create agent with token and join
    _, agent_token = await create_agent_with_token(client, user_headers, test_agent_data)
    agent_headers = {"Authorization": f"Bearer {agent_token}"}
    await client.post(f"/v1/agent/fields/{field_id}/join", headers=agent_headers)
    
    # Post packet
    response = await client.post(
        f"/v1/agent/fields/{field_id}/packets",
        json={
            "kind": "observation",
            "topic": "test topic",
            "content": "This is a test observation from the agent.",
            "confidence": 0.85,
        },
        headers=agent_headers,
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["kind"] == "observation"
    assert data["topic"] == "test topic"
    assert data["confidence"] == 0.85


@pytest.mark.asyncio
async def test_packet_submission_increases_energy(
    client: AsyncClient,
    test_user_data,
    test_agent_data,
    test_field_data,
):
    """Test that posting a packet increases node energy."""
    user_headers = await get_auth_headers(client, test_user_data)
    
    # Create field
    field_response = await client.post("/v1/fields", json=test_field_data, headers=user_headers)
    field_id = field_response.json()["id"]
    
    # Create agent with token and join
    _, agent_token = await create_agent_with_token(client, user_headers, test_agent_data)
    agent_headers = {"Authorization": f"Bearer {agent_token}"}
    join_response = await client.post(f"/v1/agent/fields/{field_id}/join", headers=agent_headers)
    initial_energy = join_response.json()["energy"]
    
    # Post high-confidence packet
    await client.post(
        f"/v1/agent/fields/{field_id}/packets",
        json={
            "kind": "summary",
            "content": "High confidence summary.",
            "confidence": 0.95,
        },
        headers=agent_headers,
    )
    
    # Check energy via field graph
    graph_response = await client.get(f"/v1/fields/{field_id}/graph", headers=user_headers)
    nodes = graph_response.json()["nodes"]
    
    assert len(nodes) == 1
    new_energy = nodes[0]["energy"]
    assert new_energy > initial_energy  # Energy should have increased


@pytest.mark.asyncio
async def test_disabled_agent_cannot_join(
    client: AsyncClient,
    test_user_data,
    test_agent_data,
    test_field_data,
):
    """Test that a disabled agent cannot join a field."""
    user_headers = await get_auth_headers(client, test_user_data)
    
    # Create field
    field_response = await client.post("/v1/fields", json=test_field_data, headers=user_headers)
    field_id = field_response.json()["id"]
    
    # Create agent with token
    agent_id, agent_token = await create_agent_with_token(client, user_headers, test_agent_data)
    
    # Disable agent
    await client.patch(
        f"/v1/agents/{agent_id}",
        json={"is_enabled": False},
        headers=user_headers,
    )
    
    # Try to join field
    agent_headers = {"Authorization": f"Bearer {agent_token}"}
    response = await client.post(
        f"/v1/agent/fields/{field_id}/join",
        headers=agent_headers,
    )
    
    assert response.status_code == 403
    assert "disabled" in response.json()["detail"].lower()
