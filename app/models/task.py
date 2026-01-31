"""Task model - work units assigned to nodes in a field."""

import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import String, Text, DateTime, ForeignKey, Enum, func, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class TaskStatus(str, PyEnum):
    """Status of a task."""
    
    PENDING = "pending"    # Available for assignment
    LEASED = "leased"      # Assigned to a node, work in progress
    DONE = "done"          # Completed successfully
    FAILED = "failed"      # Failed or expired


class Task(Base):
    """
    Task model - work units assigned to nodes.
    
    Tasks are created by field orchestration and assigned to
    high-energy nodes with matching capabilities.
    
    Leasing mechanism:
    - Tasks are leased to nodes with a TTL (default 5 minutes)
    - If not completed before TTL, task returns to pending
    - Completed tasks reference the result packet
    """

    __tablename__ = "tasks"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    field_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("fields.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[TaskStatus] = mapped_column(
        Enum(TaskStatus, name="task_status", native_enum=False),
        nullable=False,
        default=TaskStatus.PENDING,
        index=True,
    )
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    instructions: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    leased_to_node_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("nodes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    lease_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    result_packet_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("packets.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Relationships
    field: Mapped["Field"] = relationship(
        "Field",
        back_populates="tasks",
    )
    leased_to_node: Mapped["Node | None"] = relationship(
        "Node",
        back_populates="leased_tasks",
        foreign_keys=[leased_to_node_id],
    )
    result_packet: Mapped["Packet | None"] = relationship(
        "Packet",
        back_populates="completed_task",
        foreign_keys=[result_packet_id],
    )

    def __repr__(self) -> str:
        return f"<Task {self.title} status={self.status.value}>"


# Import for type hints
from app.models.field import Field  # noqa: E402
from app.models.node import Node  # noqa: E402
from app.models.packet import Packet  # noqa: E402
