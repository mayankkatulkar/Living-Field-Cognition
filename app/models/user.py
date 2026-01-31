"""User model - represents human users of the system."""

import uuid
from datetime import datetime

from sqlalchemy import String, DateTime, func, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    """
    User model for human API users.
    
    Users can:
    - Create and manage fields
    - Create and manage agents
    - Query fields for aggregated outputs
    """

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )
    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    fields: Mapped[list["Field"]] = relationship(
        "Field",
        back_populates="owner",
        cascade="all, delete-orphan",
    )
    agents: Mapped[list["Agent"]] = relationship(
        "Agent",
        back_populates="owner",
        cascade="all, delete-orphan",
    )
    field_outputs: Mapped[list["FieldOutput"]] = relationship(
        "FieldOutput",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<User {self.email}>"


# Import for type hints
from app.models.field import Field  # noqa: E402
from app.models.agent import Agent  # noqa: E402
from app.models.field_output import FieldOutput  # noqa: E402
