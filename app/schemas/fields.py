"""Field schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.nodes import NodeResponse
from app.schemas.edges import EdgeResponse


class FieldCreate(BaseModel):
    """Request body for creating a field."""
    
    name: str = Field(..., min_length=1, max_length=255, description="Field name")
    goal: str | None = Field(None, max_length=2000, description="Field goal/purpose")
    mode: str | None = Field(
        "collaborative",
        max_length=50,
        description="Field mode (e.g., collaborative, competitive)",
    )
    max_nodes: int = Field(10, ge=1, le=100, description="Maximum nodes allowed")


class FieldResponse(BaseModel):
    """Response containing field details."""
    
    id: uuid.UUID
    owner_user_id: uuid.UUID
    name: str
    goal: str | None
    mode: str | None
    max_nodes: int
    created_at: datetime
    
    model_config = {"from_attributes": True}


class FieldGraph(BaseModel):
    """Response containing field graph structure."""
    
    field_id: uuid.UUID
    nodes: list[NodeResponse]
    edges: list[EdgeResponse]


class FieldInputRequest(BaseModel):
    """Request body for field input (user query)."""
    
    input_text: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="User query to the field",
    )
    wait_for_response: bool = Field(
        False,
        description="If true, wait for agents to respond before returning",
    )


class FieldOutputResponse(BaseModel):
    """Response containing field output."""
    
    id: uuid.UUID
    field_id: uuid.UUID
    input_text: str
    output_text: str | None
    status: str = Field(
        ...,
        description="Status: 'pending' if tasks are still in progress, 'complete' if done",
    )
    created_at: datetime
    
    model_config = {"from_attributes": True}
