"""Field model - the primary cognitive entity in LFC."""

import uuid
from datetime import datetime

from sqlalchemy import String, Integer, DateTime, ForeignKey, Text, func, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Field(Base):
    """
    Field model - the primary entity in Living Field Cognition.
    
    A field is a persistent cognitive substrate where:
    - Agents join as nodes
    - Energy and coupling dynamics govern influence
    - Intelligence emerges from interaction
    
    The field persists even when all agents leave.
    """

    __tablename__ = "fields"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    owner_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    goal: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    mode: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        default="collaborative",
    )
    max_nodes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=10,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    owner: Mapped["User"] = relationship(
        "User",
        back_populates="fields",
    )
    nodes: Mapped[list["Node"]] = relationship(
        "Node",
        back_populates="field",
        cascade="all, delete-orphan",
    )
    edges: Mapped[list["Edge"]] = relationship(
        "Edge",
        back_populates="field",
        cascade="all, delete-orphan",
    )
    packets: Mapped[list["Packet"]] = relationship(
        "Packet",
        back_populates="field",
        cascade="all, delete-orphan",
    )
    tasks: Mapped[list["Task"]] = relationship(
        "Task",
        back_populates="field",
        cascade="all, delete-orphan",
    )
    outputs: Mapped[list["FieldOutput"]] = relationship(
        "FieldOutput",
        back_populates="field",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Field {self.name}>"


# Import for type hints
from app.models.user import User  # noqa: E402
from app.models.node import Node  # noqa: E402
from app.models.edge import Edge  # noqa: E402
from app.models.packet import Packet  # noqa: E402
from app.models.task import Task  # noqa: E402
from app.models.field_output import FieldOutput  # noqa: E402
