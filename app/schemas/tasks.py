"""Task schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.task import TaskStatus


class TaskResponse(BaseModel):
    """Response containing task details."""
    
    id: uuid.UUID
    field_id: uuid.UUID
    status: TaskStatus
    title: str
    instructions: str | None
    created_at: datetime
    leased_to_node_id: uuid.UUID | None
    lease_expires_at: datetime | None
    result_packet_id: uuid.UUID | None
    
    model_config = {"from_attributes": True}
