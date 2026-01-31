"""Node schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel


class NodeResponse(BaseModel):
    """Response containing node details."""
    
    id: uuid.UUID
    field_id: uuid.UUID
    agent_id: uuid.UUID
    agent_name_snapshot: str
    energy: float
    is_active: bool
    last_active: datetime
    created_at: datetime
    
    model_config = {"from_attributes": True}
