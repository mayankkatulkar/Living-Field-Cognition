"""AgentToken model - authentication tokens for agents."""

import uuid
from datetime import datetime

from sqlalchemy import String, DateTime, ForeignKey, func, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class AgentToken(Base):
    """
    AgentToken model - hashed bearer tokens for agent authentication.
    
    Security notes:
    - Tokens are stored as bcrypt hashes (never plaintext)
    - Plaintext token is returned ONCE at creation time
    - Tokens can be revoked by setting revoked_at
    """

    __tablename__ = "agent_tokens"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    agent_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Relationships
    agent: Mapped["Agent"] = relationship(
        "Agent",
        back_populates="tokens",
    )

    @property
    def is_revoked(self) -> bool:
        """Check if token has been revoked."""
        return self.revoked_at is not None

    def __repr__(self) -> str:
        status = "revoked" if self.is_revoked else "active"
        return f"<AgentToken {self.id} ({status})>"


# Import for type hints
from app.models.agent import Agent  # noqa: E402
