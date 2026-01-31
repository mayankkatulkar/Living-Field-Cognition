"""
Main field orchestrator for LFC.

In Living Field Cognition:
- Orchestration is continuous, not session-based
- Each step: decay energy, prune inactive, expire leases
- Field input creates tasks and aggregates responses
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Field, FieldOutput, Node, Packet, Task, TaskStatus
from app.orchestrator.energy import decay_energy, prune_inactive_nodes
from app.orchestrator.coupling import decay_coupling_weights
from app.orchestrator.scheduler import create_task, expire_stale_leases
from app.schemas.fields import FieldOutputResponse


async def orchestrate_step(db: AsyncSession, field: Field) -> None:
    """
    Execute one orchestration step for a field.
    
    This should be called periodically (e.g., on each request or via background job).
    
    Steps:
    1. Decay all node energies
    2. Prune nodes below threshold
    3. Decay coupling weights
    4. Expire stale task leases
    
    Args:
        db: Database session
        field: Field to orchestrate
    """
    # Get all nodes
    result = await db.execute(
        select(Node).where(Node.field_id == field.id)
    )
    nodes = result.scalars().all()
    
    # 1. Decay energies
    for node in nodes:
        if node.is_active:
            await decay_energy(db, node)
    
    # 2. Prune inactive nodes
    await prune_inactive_nodes(db, nodes)
    
    # 3. Decay coupling weights
    await decay_coupling_weights(db, field.id)
    
    # 4. Expire stale leases
    await expire_stale_leases(db, field.id)
    
    await db.flush()


async def process_field_input(
    db: AsyncSession,
    field: Field,
    user_id: uuid.UUID,
    input_text: str,
    wait_for_response: bool = False,
) -> FieldOutputResponse:
    """
    Process a user query to the field.
    
    Steps:
    1. Run an orchestration step
    2. Get top-k nodes by energy
    3. Create tasks for those nodes
    4. Aggregate existing packets or return pending status
    5. Store and return field output
    
    Args:
        db: Database session
        field: Field to query
        user_id: User making the query
        input_text: The user's query
        wait_for_response: Whether to wait for responses (not implemented for MVP)
        
    Returns:
        FieldOutputResponse with aggregated output or pending status
    """
    # Run orchestration step
    await orchestrate_step(db, field)
    
    # Get top-k active nodes by energy
    k = 5  # Number of nodes to engage
    result = await db.execute(
        select(Node)
        .where(
            Node.field_id == field.id,
            Node.is_active == True,
        )
        .order_by(Node.energy.desc())
        .limit(k)
    )
    top_nodes = result.scalars().all()
    
    # Create tasks for top nodes
    task_titles = generate_task_titles(input_text)
    created_tasks = []
    
    for title, instructions in task_titles[:len(top_nodes)]:
        task = await create_task(db, field.id, title, instructions)
        created_tasks.append(task)
    
    # Aggregate recent packets for output
    output_text = await aggregate_recent_packets(db, field.id)
    
    # Determine status
    result = await db.execute(
        select(Task).where(
            Task.field_id == field.id,
            Task.status.in_([TaskStatus.PENDING, TaskStatus.LEASED]),
        )
    )
    pending_tasks = result.scalars().all()
    status = "pending" if pending_tasks else "complete"
    
    # Create field output record
    field_output = FieldOutput(
        field_id=field.id,
        user_id=user_id,
        input_text=input_text,
        output_text=output_text,
    )
    db.add(field_output)
    await db.flush()
    await db.refresh(field_output)
    
    return FieldOutputResponse(
        id=field_output.id,
        field_id=field_output.field_id,
        input_text=field_output.input_text,
        output_text=field_output.output_text,
        status=status,
        created_at=field_output.created_at,
    )


def generate_task_titles(input_text: str) -> list[tuple[str, str]]:
    """
    Generate task titles and instructions based on user input.
    
    This is a simple heuristic - in production, could use LLM to generate.
    
    Args:
        input_text: User's query
        
    Returns:
        List of (title, instructions) tuples
    """
    # Simple task generation based on query
    tasks = [
        (
            f"Summarize perspectives on: {input_text[:50]}...",
            f"Provide a summary of key perspectives related to: {input_text}",
        ),
        (
            f"Find counterarguments for: {input_text[:50]}...",
            f"Identify potential counterarguments or opposing views to: {input_text}",
        ),
        (
            f"Extract risks in: {input_text[:50]}...",
            f"Identify potential risks or concerns related to: {input_text}",
        ),
        (
            f"Propose actions for: {input_text[:50]}...",
            f"Suggest actionable steps or recommendations based on: {input_text}",
        ),
        (
            f"Analyze patterns in: {input_text[:50]}...",
            f"Identify patterns or trends relevant to: {input_text}",
        ),
    ]
    return tasks


async def aggregate_recent_packets(
    db: AsyncSession,
    field_id: uuid.UUID,
    limit: int = 20,
) -> str:
    """
    Aggregate recent packets into a coherent output.
    
    Args:
        db: Database session
        field_id: Field ID
        limit: Maximum number of packets to consider
        
    Returns:
        Aggregated text output
    """
    result = await db.execute(
        select(Packet)
        .options(selectinload(Packet.node))
        .where(Packet.field_id == field_id)
        .order_by(Packet.created_at.desc())
        .limit(limit)
    )
    packets = result.scalars().all()
    
    if not packets:
        return "No observations available yet. Tasks have been created for field agents."
    
    # Group by kind
    observations = []
    summaries = []
    proposals = []
    risks = []
    
    for packet in packets:
        entry = f"[{packet.node.agent_name_snapshot}] (confidence: {packet.confidence:.0%}): {packet.content[:500]}"
        
        if packet.kind.value == "observation":
            observations.append(entry)
        elif packet.kind.value == "summary":
            summaries.append(entry)
        elif packet.kind.value == "proposal":
            proposals.append(entry)
        elif packet.kind.value == "risk":
            risks.append(entry)
    
    # Build output
    sections = []
    
    if summaries:
        sections.append("## Summaries\n" + "\n".join(f"- {s}" for s in summaries[:3]))
    
    if observations:
        sections.append("## Observations\n" + "\n".join(f"- {o}" for o in observations[:5]))
    
    if proposals:
        sections.append("## Proposals\n" + "\n".join(f"- {p}" for p in proposals[:3]))
    
    if risks:
        sections.append("## Risks\n" + "\n".join(f"- {r}" for r in risks[:3]))
    
    if not sections:
        return "No observations available yet. Tasks have been created for field agents."
    
    return "\n\n".join(sections)
