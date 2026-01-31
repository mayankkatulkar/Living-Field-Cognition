"""FieldOutput model - aggregated outputs from field queries."""

import uuid
from datetime import datetime

from sqlalchemy import Text, DateTime, ForeignKey, func, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class FieldOutput(Base):
    """
    FieldOutput model - user queries and aggregated responses.
    
    When a user queries a field:
    1. Tasks are created for top-k nodes
    2. Agents work on tasks and submit packets
    3. Packets are aggregated into an output
    4. The output is stored here for history
    """

    __tablename__ = "field_outputs"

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
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    input_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    output_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    field: Mapped["Field"] = relationship(
        "Field",
        back_populates="outputs",
    )
    user: Mapped["User"] = relationship(
        "User",
        back_populates="field_outputs",
    )

    def __repr__(self) -> str:
        return f"<FieldOutput field={self.field_id}>"


# Import for type hints
from app.models.field import Field  # noqa: E402
from app.models.user import User  # noqa: E402
