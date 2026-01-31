"""Agent bridge endpoints - called by agents using agent tokens."""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Field, Node, Packet, Task, TaskStatus
from app.schemas.nodes import NodeResponse
from app.schemas.packets import PacketCreate, PacketResponse
from app.schemas.tasks import TaskResponse
from app.security.agent_auth import AuthenticatedAgent, get_current_agent
from app.orchestrator.admission import check_admission
from app.orchestrator.coupling import create_edges_for_node
from app.orchestrator.energy import boost_energy
from app.orchestrator.scheduler import lease_next_task

router = APIRouter(prefix="/v1/agent", tags=["Agent Bridge"])


@router.post(
    "/fields/{field_id}/join",
    response_model=NodeResponse,
    status_code=status.HTTP_201_CREATED,
)
async def join_field(
    field_id: uuid.UUID,
    auth: AuthenticatedAgent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
) -> NodeResponse:
    """
    Join a field as a node.
    
    Creates or reactivates a node for this agent in the specified field.
    Admission policy is checked before allowing join.
    """
    agent = auth.agent
    
    # Get field
    result = await db.execute(
        select(Field).where(Field.id == field_id)
    )
    field = result.scalar_one_or_none()
    
    if not field:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Field not found",
        )
    
    # Check if node already exists for this agent in this field
    result = await db.execute(
        select(Node).where(
            Node.field_id == field_id,
            Node.agent_id == agent.id,
        )
    )
    existing_node = result.scalar_one_or_none()
    
    if existing_node:
        # Reactivate if inactive
        if not existing_node.is_active:
            # Check admission for reactivation
            admission_result = await check_admission(db, field, agent, reactivation=True)
            if not admission_result.allowed:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=admission_result.reason,
                )
            
            existing_node.is_active = True
            existing_node.energy = 1.0
            existing_node.last_active = datetime.now(timezone.utc)
            await db.flush()
            await db.refresh(existing_node)
        
        return NodeResponse.model_validate(existing_node)
    
    # Check admission for new node
    admission_result = await check_admission(db, field, agent)
    if not admission_result.allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=admission_result.reason,
        )
    
    # Create new node
    node = Node(
        field_id=field_id,
        agent_id=agent.id,
        agent_name_snapshot=agent.name,
        energy=1.0,
        is_active=True,
    )
    db.add(node)
    await db.flush()
    await db.refresh(node)
    
    # Create coupling edges
    await create_edges_for_node(db, field, node)
    
    return NodeResponse.model_validate(node)


@router.get("/fields/{field_id}/tasks/next", response_model=TaskResponse | None)
async def get_next_task(
    field_id: uuid.UUID,
    auth: AuthenticatedAgent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
) -> TaskResponse | None:
    """
    Get the next available task for this agent.
    
    Tasks are leased with a 5-minute TTL. The agent should complete
    the task and post a packet with the task_id before the TTL expires.
    """
    agent = auth.agent
    
    # Get node for this agent in this field
    result = await db.execute(
        select(Node).where(
            Node.field_id == field_id,
            Node.agent_id == agent.id,
            Node.is_active == True,
        )
    )
    node = result.scalar_one_or_none()
    
    if not node:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent has not joined this field or node is inactive",
        )
    
    # Lease next task
    task = await lease_next_task(db, field_id, node)
    
    if not task:
        return None
    
    return TaskResponse.model_validate(task)


@router.post(
    "/fields/{field_id}/packets",
    response_model=PacketResponse,
    status_code=status.HTTP_201_CREATED,
)
async def post_packet(
    field_id: uuid.UUID,
    request: PacketCreate,
    auth: AuthenticatedAgent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
) -> PacketResponse:
    """
    Post a packet (observation, summary, proposal, or risk) to the field.
    
    If task_id is provided, marks the task as complete.
    Packet submission boosts node energy based on confidence.
    """
    agent = auth.agent
    
    # Get node for this agent in this field
    result = await db.execute(
        select(Node).where(
            Node.field_id == field_id,
            Node.agent_id == agent.id,
            Node.is_active == True,
        )
    )
    node = result.scalar_one_or_none()
    
    if not node:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent has not joined this field or node is inactive",
        )
    
    # Create packet
    packet = Packet(
        field_id=field_id,
        node_id=node.id,
        kind=request.kind,
        topic=request.topic,
        content=request.content,
        confidence=request.confidence,
        meta=request.meta,
    )
    db.add(packet)
    await db.flush()
    await db.refresh(packet)
    
    # Update node energy
    await boost_energy(db, node, packet.confidence)
    
    # Update node last_active
    node.last_active = datetime.now(timezone.utc)
    
    # If task_id provided, mark task as done
    if request.task_id:
        result = await db.execute(
            select(Task).where(
                Task.id == request.task_id,
                Task.field_id == field_id,
                Task.leased_to_node_id == node.id,
            )
        )
        task = result.scalar_one_or_none()
        
        if task and task.status == TaskStatus.LEASED:
            task.status = TaskStatus.DONE
            task.result_packet_id = packet.id
    
    await db.flush()
    
    return PacketResponse.model_validate(packet)
