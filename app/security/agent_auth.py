"""
Agent token authentication for agent bridge endpoints.

Security considerations:
- Agent tokens are stored as bcrypt hashes
- Tokens are verified against all non-revoked tokens for the agent
- Token lookup is done by iterating (no index on plaintext)
- Rate limiting should be applied to prevent brute force
"""

import uuid
from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import Agent, AgentToken
from app.security.password import verify_token

# Bearer token security scheme for agents
agent_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthenticatedAgent:
    """Container for authenticated agent information."""
    
    agent: Agent
    token: AgentToken


async def get_current_agent(
    credentials: HTTPAuthorizationCredentials | None = Depends(agent_bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> AuthenticatedAgent:
    """
    FastAPI dependency to authenticate an agent via bearer token.
    
    This verifies:
    1. Token is provided
    2. Token matches a non-revoked agent token
    3. The agent is enabled
    
    Usage:
        @router.post("/agent/endpoint")
        async def endpoint(auth: AuthenticatedAgent = Depends(get_current_agent)):
            agent = auth.agent
            ...
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing agent authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    plain_token = credentials.credentials
    
    # Get all non-revoked tokens with their agents
    result = await db.execute(
        select(AgentToken)
        .options(selectinload(AgentToken.agent))
        .where(AgentToken.revoked_at.is_(None))
    )
    tokens = result.scalars().all()
    
    # Find matching token (bcrypt verify)
    matching_token: AgentToken | None = None
    for token in tokens:
        if verify_token(plain_token, token.token_hash):
            matching_token = token
            break
    
    if matching_token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid agent token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    agent = matching_token.agent
    
    # Check if agent is enabled
    if not agent.is_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Agent is disabled",
        )
    
    return AuthenticatedAgent(agent=agent, token=matching_token)


async def get_agent_for_field(
    field_id: uuid.UUID,
    auth: AuthenticatedAgent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
) -> AuthenticatedAgent:
    """
    Dependency that also validates the agent can access the specified field.
    
    For now, this just returns the authenticated agent.
    Future: Could check field-level access controls.
    """
    # Future: Add field-level access control checks here
    return auth
