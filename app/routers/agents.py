"""Agent management endpoints for human users."""

import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import Agent, AgentToken
from app.schemas.agents import (
    AgentCreate,
    AgentResponse,
    AgentTokenResponse,
    AgentUpdate,
)
from app.security.jwt import get_current_user_id
from app.security.password import hash_token

router = APIRouter(prefix="/v1/agents", tags=["Agents"])


@router.post(
    "",
    response_model=AgentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_agent(
    request: AgentCreate,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> AgentResponse:
    """
    Create a new agent.
    
    An agent represents an external entity (e.g., Moltbot, OpenClaw agent)
    that can join fields and contribute packets.
    """
    agent = Agent(
        owner_user_id=user_id,
        name=request.name,
        capabilities=request.capabilities or [],
        is_enabled=True,
    )
    db.add(agent)
    await db.flush()
    await db.refresh(agent)
    
    return AgentResponse.model_validate(agent)


@router.get("", response_model=list[AgentResponse])
async def list_agents(
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> list[AgentResponse]:
    """
    List all agents owned by the current user.
    """
    result = await db.execute(
        select(Agent)
        .where(Agent.owner_user_id == user_id)
        .order_by(Agent.created_at.desc())
    )
    agents = result.scalars().all()
    
    return [AgentResponse.model_validate(a) for a in agents]


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: uuid.UUID,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> AgentResponse:
    """
    Get details of a specific agent.
    """
    result = await db.execute(
        select(Agent).where(
            Agent.id == agent_id,
            Agent.owner_user_id == user_id,
        )
    )
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found",
        )
    
    return AgentResponse.model_validate(agent)


@router.patch("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: uuid.UUID,
    request: AgentUpdate,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> AgentResponse:
    """
    Update an agent (e.g., enable/disable).
    """
    result = await db.execute(
        select(Agent).where(
            Agent.id == agent_id,
            Agent.owner_user_id == user_id,
        )
    )
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found",
        )
    
    # Update fields if provided
    if request.name is not None:
        agent.name = request.name
    if request.capabilities is not None:
        agent.capabilities = request.capabilities
    if request.is_enabled is not None:
        agent.is_enabled = request.is_enabled
    
    await db.flush()
    await db.refresh(agent)
    
    return AgentResponse.model_validate(agent)


@router.post(
    "/{agent_id}/tokens",
    response_model=AgentTokenResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_agent_token(
    agent_id: uuid.UUID,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> AgentTokenResponse:
    """
    Create a new agent token.
    
    IMPORTANT: The plaintext token is only returned ONCE in this response.
    Store it securely - it cannot be retrieved later.
    """
    # Verify agent ownership
    result = await db.execute(
        select(Agent).where(
            Agent.id == agent_id,
            Agent.owner_user_id == user_id,
        )
    )
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found",
        )
    
    # Generate secure random token
    plain_token = secrets.token_urlsafe(32)
    
    # Hash and store
    token = AgentToken(
        agent_id=agent_id,
        token_hash=hash_token(plain_token),
    )
    db.add(token)
    await db.flush()
    await db.refresh(token)
    
    # Return with plaintext token (ONCE only)
    return AgentTokenResponse(
        id=token.id,
        agent_id=token.agent_id,
        token=plain_token,  # Only shown once!
        created_at=token.created_at,
        revoked_at=token.revoked_at,
    )


@router.get("/{agent_id}/tokens", response_model=list[AgentTokenResponse])
async def list_agent_tokens(
    agent_id: uuid.UUID,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> list[AgentTokenResponse]:
    """
    List all tokens for an agent (without plaintext).
    """
    # Verify agent ownership
    result = await db.execute(
        select(Agent).where(
            Agent.id == agent_id,
            Agent.owner_user_id == user_id,
        )
    )
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found",
        )
    
    # Get tokens
    result = await db.execute(
        select(AgentToken)
        .where(AgentToken.agent_id == agent_id)
        .order_by(AgentToken.created_at.desc())
    )
    tokens = result.scalars().all()
    
    return [
        AgentTokenResponse(
            id=t.id,
            agent_id=t.agent_id,
            token=None,  # Never return plaintext
            created_at=t.created_at,
            revoked_at=t.revoked_at,
        )
        for t in tokens
    ]


@router.delete(
    "/{agent_id}/tokens/{token_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def revoke_agent_token(
    agent_id: uuid.UUID,
    token_id: uuid.UUID,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> None:
    """
    Revoke an agent token.
    """
    from datetime import datetime, timezone
    
    # Verify agent ownership
    result = await db.execute(
        select(Agent).where(
            Agent.id == agent_id,
            Agent.owner_user_id == user_id,
        )
    )
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found",
        )
    
    # Get token
    result = await db.execute(
        select(AgentToken).where(
            AgentToken.id == token_id,
            AgentToken.agent_id == agent_id,
        )
    )
    token = result.scalar_one_or_none()
    
    if not token:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Token not found",
        )
    
    # Revoke
    token.revoked_at = datetime.now(timezone.utc)
    await db.flush()
