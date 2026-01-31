"""Edge model - coupling between nodes in a field."""

import uuid

from sqlalchemy import Float, ForeignKey, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Edge(Base):
    """
    Edge model - directed weighted edge between nodes in a field.
    
    In LFC, coupling replaces routing:
    - Edges represent influence between nodes
    - Weights indicate strength of coupling
    - Weights adapt based on contribution usefulness
    
    The field maintains fully-connected directed edges among active nodes.
    """

    __tablename__ = "edges"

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
    src_node_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("nodes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    dst_node_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("nodes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    weight: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.5,
    )

    # Unique constraint: only one edge per (src, dst) pair in a field
    __table_args__ = (
        UniqueConstraint("field_id", "src_node_id", "dst_node_id", name="uq_edge_pair"),
    )

    # Relationships
    field: Mapped["Field"] = relationship(
        "Field",
        back_populates="edges",
    )
    src_node: Mapped["Node"] = relationship(
        "Node",
        back_populates="outgoing_edges",
        foreign_keys=[src_node_id],
    )
    dst_node: Mapped["Node"] = relationship(
        "Node",
        back_populates="incoming_edges",
        foreign_keys=[dst_node_id],
    )

    def __repr__(self) -> str:
        return f"<Edge {self.src_node_id} -> {self.dst_node_id} weight={self.weight:.2f}>"


# Import for type hints
from app.models.field import Field  # noqa: E402
from app.models.node import Node  # noqa: E402
