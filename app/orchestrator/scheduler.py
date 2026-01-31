"""
Task scheduler for LFC fields.

In Living Field Cognition:
- Tasks are assigned to high-energy nodes
- Leasing prevents double-work
- Lease TTL is 5 minutes by default
- Expired leases return tasks to pending
"""

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import Node, Task, TaskStatus


async def lease_next_task(
    db: AsyncSession,
    field_id: uuid.UUID,
    node: Node,
) -> Task | None:
    """
    Lease the next available task to a node.
    
    Selection criteria:
    - Task must be pending or have an expired lease
    - Select the oldest pending task
    
    Args:
        db: Database session
        field_id: Field ID
        node: Node to lease the task to
        
    Returns:
        The leased task, or None if no tasks available
    """
    settings = get_settings()
    now = datetime.now(timezone.utc)
    lease_ttl = timedelta(minutes=settings.task_lease_ttl_minutes)
    
    # Find next available task
    # Either pending, or leased but expired
    result = await db.execute(
        select(Task)
        .where(
            Task.field_id == field_id,
            or_(
                Task.status == TaskStatus.PENDING,
                and_(
                    Task.status == TaskStatus.LEASED,
                    Task.lease_expires_at < now,
                ),
            ),
        )
        .order_by(Task.created_at.asc())
        .limit(1)
        .with_for_update(skip_locked=True)  # Prevent race conditions
    )
    task = result.scalar_one_or_none()
    
    if not task:
        return None
    
    # Lease the task
    task.status = TaskStatus.LEASED
    task.leased_to_node_id = node.id
    task.lease_expires_at = now + lease_ttl
    
    await db.flush()
    await db.refresh(task)
    
    return task


async def expire_stale_leases(db: AsyncSession, field_id: uuid.UUID) -> int:
    """
    Expire stale task leases and return tasks to pending.
    
    Called during orchestration to reclaim abandoned tasks.
    
    Args:
        db: Database session
        field_id: Field ID
        
    Returns:
        Number of tasks returned to pending
    """
    now = datetime.now(timezone.utc)
    
    result = await db.execute(
        select(Task).where(
            Task.field_id == field_id,
            Task.status == TaskStatus.LEASED,
            Task.lease_expires_at < now,
        )
    )
    stale_tasks = result.scalars().all()
    
    for task in stale_tasks:
        task.status = TaskStatus.PENDING
        task.leased_to_node_id = None
        task.lease_expires_at = None
    
    await db.flush()
    
    return len(stale_tasks)


async def create_task(
    db: AsyncSession,
    field_id: uuid.UUID,
    title: str,
    instructions: str | None = None,
) -> Task:
    """
    Create a new task in a field.
    
    Args:
        db: Database session
        field_id: Field ID
        title: Task title
        instructions: Optional detailed instructions
        
    Returns:
        The created task
    """
    task = Task(
        field_id=field_id,
        status=TaskStatus.PENDING,
        title=title,
        instructions=instructions,
    )
    db.add(task)
    await db.flush()
    await db.refresh(task)
    
    return task
