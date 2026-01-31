"""
Admission policy for joining fields.

In Living Field Cognition:
- Fields have admission policies
- max_nodes limit controls field capacity
- Duplicate agents are prevented
- Only enabled agents can join
"""

from dataclasses import dataclass

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Agent, Field, Node


@dataclass
class AdmissionResult:
    """Result of an admission check."""
    
    allowed: bool
    reason: str | None = None


async def check_admission(
    db: AsyncSession,
    field: Field,
    agent: Agent,
    reactivation: bool = False,
) -> AdmissionResult:
    """
    Check if an agent can join (or rejoin) a field.
    
    Admission policy checks:
    1. Agent must be enabled
    2. Field must not be at max_nodes capacity
    3. Agent must not already have an active node in the field
    
    Args:
        db: Database session
        field: The field to join
        agent: The agent attempting to join
        reactivation: Whether this is a reactivation of an existing node
        
    Returns:
        AdmissionResult with allowed status and reason if denied
    """
    # Check 1: Agent must be enabled
    if not agent.is_enabled:
        return AdmissionResult(
            allowed=False,
            reason="Agent is disabled",
        )
    
    # For reactivation, skip capacity check (node already exists)
    if not reactivation:
        # Check 2: Field capacity
        result = await db.execute(
            select(func.count(Node.id)).where(
                Node.field_id == field.id,
                Node.is_active == True,
            )
        )
        active_node_count = result.scalar_one()
        
        if active_node_count >= field.max_nodes:
            return AdmissionResult(
                allowed=False,
                reason=f"Field has reached maximum capacity ({field.max_nodes} nodes)",
            )
        
        # Check 3: No duplicate active nodes
        result = await db.execute(
            select(Node).where(
                Node.field_id == field.id,
                Node.agent_id == agent.id,
                Node.is_active == True,
            )
        )
        existing_active = result.scalar_one_or_none()
        
        if existing_active:
            return AdmissionResult(
                allowed=False,
                reason="Agent already has an active node in this field",
            )
    
    return AdmissionResult(allowed=True)
