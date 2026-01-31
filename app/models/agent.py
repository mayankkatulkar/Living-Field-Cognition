"""Agent model - represents an external agent (e.g., Moltbot, OpenClaw agent)."""

import uuid
from datetime import datetime

from sqlalchemy import String, Boolean, DateTime, ForeignKey, func, Uuid, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Agent(Base):
    """
    Agent model - represents an external agent that can join fields.
    
    Agents are managed by users but authenticate separately with agent tokens.
    Each agent can join multiple fields and maintain nodes in each.
    
    Capabilities define what types of tasks the agent can handle.
    """

    __tablename__ = "agents"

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
    capabilities: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        default=list,
    )
    is_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    owner: Mapped["User"] = relationship(
        "User",
        back_populates="agents",
    )
    tokens: Mapped[list["AgentToken"]] = relationship(
        "AgentToken",
        back_populates="agent",
        cascade="all, delete-orphan",
    )
    nodes: Mapped[list["Node"]] = relationship(
        "Node",
        back_populates="agent",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Agent {self.name}>"


# Import for type hints
from app.models.user import User  # noqa: E402
from app.models.agent_token import AgentToken  # noqa: E402
from app.models.node import Node  # noqa: E402
