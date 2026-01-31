"""Node model - an agent's presence in a field."""

import uuid
from datetime import datetime

from sqlalchemy import String, Float, Boolean, DateTime, ForeignKey, func, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Node(Base):
    """
    Node model - represents an agent's presence within a field.
    
    In LFC terminology, a node is an "agent-in-field" - a temporary
    excitation in the cognitive field. Nodes have:
    
    - Energy: represents relevance, usefulness, and trust
    - Activity status: nodes can be soft-pruned (marked inactive)
    
    Energy decays over time and is boosted by useful contributions.
    Nodes with energy < threshold are pruned (marked inactive).
    """

    __tablename__ = "nodes"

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
    agent_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    agent_name_snapshot: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    energy: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=1.0,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
    )
    last_active: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    field: Mapped["Field"] = relationship(
        "Field",
        back_populates="nodes",
    )
    agent: Mapped["Agent"] = relationship(
        "Agent",
        back_populates="nodes",
    )
    packets: Mapped[list["Packet"]] = relationship(
        "Packet",
        back_populates="node",
        cascade="all, delete-orphan",
    )
    leased_tasks: Mapped[list["Task"]] = relationship(
        "Task",
        back_populates="leased_to_node",
        foreign_keys="Task.leased_to_node_id",
    )
    # Edges where this node is source
    outgoing_edges: Mapped[list["Edge"]] = relationship(
        "Edge",
        back_populates="src_node",
        foreign_keys="Edge.src_node_id",
        cascade="all, delete-orphan",
    )
    # Edges where this node is destination
    incoming_edges: Mapped[list["Edge"]] = relationship(
        "Edge",
        back_populates="dst_node",
        foreign_keys="Edge.dst_node_id",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        status = "active" if self.is_active else "inactive"
        return f"<Node {self.agent_name_snapshot} energy={self.energy:.2f} ({status})>"


# Import for type hints
from app.models.field import Field  # noqa: E402
from app.models.agent import Agent  # noqa: E402
from app.models.packet import Packet  # noqa: E402
from app.models.task import Task  # noqa: E402
from app.models.edge import Edge  # noqa: E402
