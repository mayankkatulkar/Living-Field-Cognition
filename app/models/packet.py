"""Packet model - data contributions from agents to the field."""

import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import String, Float, Text, DateTime, ForeignKey, Enum, func, Uuid, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PacketKind(str, PyEnum):
    """Types of packets that agents can submit."""
    
    OBSERVATION = "observation"  # Raw observations from the agent
    SUMMARY = "summary"          # Synthesized summaries
    PROPOSAL = "proposal"        # Proposed actions or conclusions
    RISK = "risk"                # Identified risks or concerns


class Packet(Base):
    """
    Packet model - data contributions from agents to the field.
    
    In LFC, packets are DATA ONLY - they are never executed as commands.
    The field decides how packets affect:
    - Memory
    - Energy (node boost)
    - Coupling weights
    - Task completion
    """

    __tablename__ = "packets"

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
    node_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("nodes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    kind: Mapped[PacketKind] = mapped_column(
        Enum(PacketKind, name="packet_kind", native_enum=False),
        nullable=False,
    )
    topic: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
    )
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    confidence: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.5,
    )
    meta: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    # Relationships
    field: Mapped["Field"] = relationship(
        "Field",
        back_populates="packets",
    )
    node: Mapped["Node"] = relationship(
        "Node",
        back_populates="packets",
    )
    # Task that this packet completes (if any)
    completed_task: Mapped["Task | None"] = relationship(
        "Task",
        back_populates="result_packet",
        foreign_keys="Task.result_packet_id",
        uselist=False,
    )

    def __repr__(self) -> str:
        return f"<Packet {self.kind.value} topic={self.topic} confidence={self.confidence:.2f}>"


# Import for type hints
from app.models.field import Field  # noqa: E402
from app.models.node import Node  # noqa: E402
from app.models.task import Task  # noqa: E402
