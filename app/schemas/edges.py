"""Edge schemas."""

import uuid

from pydantic import BaseModel


class EdgeResponse(BaseModel):
    """Response containing edge details."""
    
    id: uuid.UUID
    field_id: uuid.UUID
    src_node_id: uuid.UUID
    dst_node_id: uuid.UUID
    weight: float
    
    model_config = {"from_attributes": True}
