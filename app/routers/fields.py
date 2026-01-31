"""Field management endpoints for human users."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import Field, Node, Edge
from app.schemas.fields import (
    FieldCreate,
    FieldGraph,
    FieldInputRequest,
    FieldOutputResponse,
    FieldResponse,
)
from app.schemas.nodes import NodeResponse
from app.schemas.edges import EdgeResponse
from app.security.jwt import get_current_user_id
from app.orchestrator.field import process_field_input

router = APIRouter(prefix="/v1/fields", tags=["Fields"])


@router.post(
    "",
    response_model=FieldResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_field(
    request: FieldCreate,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> FieldResponse:
    """
    Create a new field.
    
    A field is a persistent cognitive substrate where agents join and contribute.
    """
    field = Field(
        owner_user_id=user_id,
        name=request.name,
        goal=request.goal,
        mode=request.mode,
        max_nodes=request.max_nodes,
    )
    db.add(field)
    await db.flush()
    await db.refresh(field)
    
    return FieldResponse.model_validate(field)


@router.get("", response_model=list[FieldResponse])
async def list_fields(
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> list[FieldResponse]:
    """
    List all fields owned by the current user.
    """
    result = await db.execute(
        select(Field)
        .where(Field.owner_user_id == user_id)
        .order_by(Field.created_at.desc())
    )
    fields = result.scalars().all()
    
    return [FieldResponse.model_validate(f) for f in fields]


@router.get("/{field_id}", response_model=FieldResponse)
async def get_field(
    field_id: uuid.UUID,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> FieldResponse:
    """
    Get details of a specific field.
    """
    result = await db.execute(
        select(Field).where(
            Field.id == field_id,
            Field.owner_user_id == user_id,
        )
    )
    field = result.scalar_one_or_none()
    
    if not field:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Field not found",
        )
    
    return FieldResponse.model_validate(field)


@router.get("/{field_id}/graph", response_model=FieldGraph)
async def get_field_graph(
    field_id: uuid.UUID,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> FieldGraph:
    """
    Get the field graph: all nodes and edges with their energies and weights.
    """
    # Verify field ownership
    result = await db.execute(
        select(Field).where(
            Field.id == field_id,
            Field.owner_user_id == user_id,
        )
    )
    field = result.scalar_one_or_none()
    
    if not field:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Field not found",
        )
    
    # Get all nodes
    nodes_result = await db.execute(
        select(Node).where(Node.field_id == field_id)
    )
    nodes = nodes_result.scalars().all()
    
    # Get all edges
    edges_result = await db.execute(
        select(Edge).where(Edge.field_id == field_id)
    )
    edges = edges_result.scalars().all()
    
    return FieldGraph(
        field_id=field_id,
        nodes=[NodeResponse.model_validate(n) for n in nodes],
        edges=[EdgeResponse.model_validate(e) for e in edges],
    )


@router.post("/{field_id}/input", response_model=FieldOutputResponse)
async def field_input(
    field_id: uuid.UUID,
    request: FieldInputRequest,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> FieldOutputResponse:
    """
    Submit a query to the field and get aggregated output.
    
    This:
    1. Creates tasks for top-k nodes by energy
    2. Optionally waits for responses
    3. Aggregates packets into output
    """
    # Verify field ownership
    result = await db.execute(
        select(Field).where(
            Field.id == field_id,
            Field.owner_user_id == user_id,
        )
    )
    field = result.scalar_one_or_none()
    
    if not field:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Field not found",
        )
    
    # Process the input through the field orchestrator
    output = await process_field_input(
        db=db,
        field=field,
        user_id=user_id,
        input_text=request.input_text,
        wait_for_response=request.wait_for_response,
    )
    
    return output
