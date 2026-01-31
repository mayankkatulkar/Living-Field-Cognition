"""Agent schemas."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class AgentCreate(BaseModel):
    """Request body for creating an agent."""
    
    name: str = Field(..., min_length=1, max_length=255, description="Agent name")
    capabilities: list[str] | None = Field(
        None,
        description="List of capability tags (e.g., ['summarize', 'analyze'])",
    )


class AgentUpdate(BaseModel):
    """Request body for updating an agent."""
    
    name: str | None = Field(None, min_length=1, max_length=255)
    capabilities: list[str] | None = None
    is_enabled: bool | None = None


class AgentResponse(BaseModel):
    """Response containing agent details."""
    
    id: uuid.UUID
    owner_user_id: uuid.UUID
    name: str
    capabilities: list[Any] | None
    is_enabled: bool
    created_at: datetime
    
    model_config = {"from_attributes": True}


class AgentTokenCreate(BaseModel):
    """Request body for creating an agent token (empty, no params needed)."""
    
    pass


class AgentTokenResponse(BaseModel):
    """Response containing agent token details."""
    
    id: uuid.UUID
    agent_id: uuid.UUID
    token: str | None = Field(
        None,
        description="Plaintext token (only shown once at creation)",
    )
    created_at: datetime
    revoked_at: datetime | None
    
    model_config = {"from_attributes": True}


class AgentTokenListResponse(BaseModel):
    """Response for listing agent tokens (no plaintext)."""
    
    id: uuid.UUID
    agent_id: uuid.UUID
    created_at: datetime
    revoked_at: datetime | None
    
    model_config = {"from_attributes": True}
