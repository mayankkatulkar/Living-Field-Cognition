"""Packet schemas."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.packet import PacketKind


class PacketCreate(BaseModel):
    """Request body for creating a packet."""
    
    kind: PacketKind = Field(..., description="Type of packet")
    topic: str | None = Field(
        None,
        max_length=255,
        description="Topic/subject of the packet",
    )
    content: str = Field(
        ...,
        min_length=1,
        max_length=50000,
        description="Packet content",
    )
    confidence: float = Field(
        0.5,
        ge=0.0,
        le=1.0,
        description="Confidence score (0.0 to 1.0)",
    )
    meta: dict[str, Any] | None = Field(
        None,
        description="Additional metadata",
    )
    task_id: uuid.UUID | None = Field(
        None,
        description="Task ID if this packet completes a task",
    )


class PacketResponse(BaseModel):
    """Response containing packet details."""
    
    id: uuid.UUID
    field_id: uuid.UUID
    node_id: uuid.UUID
    kind: PacketKind
    topic: str | None
    content: str
    confidence: float
    meta: dict[str, Any] | None
    created_at: datetime
    
    model_config = {"from_attributes": True}
