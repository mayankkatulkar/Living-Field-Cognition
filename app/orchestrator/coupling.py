"""
Coupling dynamics for LFC nodes.

In Living Field Cognition:
- Coupling replaces routing
- Nodes influence each other via weighted directed edges
- Weights adapt based on contribution usefulness
- The field maintains fully-connected edges among active nodes
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import Edge, Field, Node


async def create_edges_for_node(
    db: AsyncSession,
    field: Field,
    new_node: Node,
) -> None:
    """
    Create fully-connected edges for a new node joining the field.
    
    For each active node in the field:
    - Create edge from new_node to existing_node
    - Create edge from existing_node to new_node
    
    Default edge weight is 0.5.
    
    Args:
        db: Database session
        field: The field the node is joining
        new_node: The newly created node
    """
    settings = get_settings()
    default_weight = settings.default_edge_weight
    
    # Get all active nodes in the field (except the new one)
    result = await db.execute(
        select(Node).where(
            Node.field_id == field.id,
            Node.is_active == True,
            Node.id != new_node.id,
        )
    )
    existing_nodes = result.scalars().all()
    
    # Create bidirectional edges
    for existing_node in existing_nodes:
        # Edge from new to existing
        edge_out = Edge(
            field_id=field.id,
            src_node_id=new_node.id,
            dst_node_id=existing_node.id,
            weight=default_weight,
        )
        db.add(edge_out)
        
        # Edge from existing to new
        edge_in = Edge(
            field_id=field.id,
            src_node_id=existing_node.id,
            dst_node_id=new_node.id,
            weight=default_weight,
        )
        db.add(edge_in)
    
    await db.flush()


async def update_coupling_weights(
    db: AsyncSession,
    field_id,
    source_node_id,
    topic: str | None = None,
    boost_factor: float = 0.05,
) -> None:
    """
    Update coupling weights based on a contribution.
    
    When a node makes a useful contribution:
    - Edges from that node to others are strengthened
    - If topics match, strengthen edges to nodes with similar topics
    
    Args:
        db: Database session
        field_id: Field ID
        source_node_id: Node that made the contribution
        topic: Optional topic for similarity matching
        boost_factor: How much to boost weights (default 0.05)
    """
    # Get outgoing edges from the source node
    result = await db.execute(
        select(Edge).where(
            Edge.field_id == field_id,
            Edge.src_node_id == source_node_id,
        )
    )
    edges = result.scalars().all()
    
    for edge in edges:
        # Simple heuristic: boost all outgoing edges slightly
        edge.weight = min(1.0, edge.weight + boost_factor)
    
    await db.flush()


async def decay_coupling_weights(
    db: AsyncSession,
    field_id,
    decay_factor: float = 0.99,
) -> None:
    """
    Apply decay to all coupling weights in a field.
    
    This prevents weights from accumulating indefinitely
    and allows the field structure to adapt over time.
    
    Args:
        db: Database session
        field_id: Field ID
        decay_factor: Decay multiplier (default 0.99)
    """
    result = await db.execute(
        select(Edge).where(Edge.field_id == field_id)
    )
    edges = result.scalars().all()
    
    for edge in edges:
        edge.weight *= decay_factor
        # Ensure minimum weight
        if edge.weight < 0.01:
            edge.weight = 0.01
    
    await db.flush()
