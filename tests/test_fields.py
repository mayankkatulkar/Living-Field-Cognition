"""Tests for field endpoints."""

import pytest
from httpx import AsyncClient


async def get_auth_headers(client: AsyncClient, test_user_data) -> dict:
    """Helper to get authentication headers."""
    response = await client.post("/v1/auth/register", json=test_user_data)
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_create_field(client: AsyncClient, test_user_data, test_field_data):
    """Test field creation."""
    headers = await get_auth_headers(client, test_user_data)
    
    response = await client.post(
        "/v1/fields",
        json=test_field_data,
        headers=headers,
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == test_field_data["name"]
    assert data["goal"] == test_field_data["goal"]
    assert data["max_nodes"] == test_field_data["max_nodes"]
    assert "id" in data


@pytest.mark.asyncio
async def test_list_fields(client: AsyncClient, test_user_data, test_field_data):
    """Test listing fields."""
    headers = await get_auth_headers(client, test_user_data)
    
    # Create a field
    await client.post("/v1/fields", json=test_field_data, headers=headers)
    
    # List fields
    response = await client.get("/v1/fields", headers=headers)
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == test_field_data["name"]


@pytest.mark.asyncio
async def test_get_field(client: AsyncClient, test_user_data, test_field_data):
    """Test getting a specific field."""
    headers = await get_auth_headers(client, test_user_data)
    
    # Create a field
    create_response = await client.post("/v1/fields", json=test_field_data, headers=headers)
    field_id = create_response.json()["id"]
    
    # Get field
    response = await client.get(f"/v1/fields/{field_id}", headers=headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == field_id
    assert data["name"] == test_field_data["name"]


@pytest.mark.asyncio
async def test_get_field_not_found(client: AsyncClient, test_user_data):
    """Test getting a nonexistent field."""
    headers = await get_auth_headers(client, test_user_data)
    
    response = await client.get(
        "/v1/fields/00000000-0000-0000-0000-000000000000",
        headers=headers,
    )
    
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_field_graph(client: AsyncClient, test_user_data, test_field_data):
    """Test getting field graph (nodes and edges)."""
    headers = await get_auth_headers(client, test_user_data)
    
    # Create a field
    create_response = await client.post("/v1/fields", json=test_field_data, headers=headers)
    field_id = create_response.json()["id"]
    
    # Get graph
    response = await client.get(f"/v1/fields/{field_id}/graph", headers=headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["field_id"] == field_id
    assert "nodes" in data
    assert "edges" in data
    assert isinstance(data["nodes"], list)
    assert isinstance(data["edges"], list)


@pytest.mark.asyncio
async def test_field_input(client: AsyncClient, test_user_data, test_field_data):
    """Test field input (user query)."""
    headers = await get_auth_headers(client, test_user_data)
    
    # Create a field
    create_response = await client.post("/v1/fields", json=test_field_data, headers=headers)
    field_id = create_response.json()["id"]
    
    # Submit query
    response = await client.post(
        f"/v1/fields/{field_id}/input",
        json={"input_text": "What are the key insights?"},
        headers=headers,
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["field_id"] == field_id
    assert "input_text" in data
    assert "output_text" in data
    assert "status" in data


@pytest.mark.asyncio
async def test_unauthorized_access(client: AsyncClient, test_field_data):
    """Test that unauthorized access is rejected."""
    response = await client.post("/v1/fields", json=test_field_data)
    
    assert response.status_code == 401
