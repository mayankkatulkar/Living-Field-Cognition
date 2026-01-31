"""
Energy dynamics for LFC nodes.

In Living Field Cognition:
- Energy represents relevance, usefulness, and trust
- Energy decays naturally over time (anytime learning)
- Useful contributions boost energy
- Low energy nodes are soft-pruned (marked inactive)
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import Node


async def decay_energy(db: AsyncSession, node: Node) -> None:
    """
    Apply energy decay to a node.
    
    Energy decays according to: energy *= decay_factor
    Default decay factor is 0.97 per orchestration step.
    
    Args:
        db: Database session
        node: Node to apply decay to
    """
    settings = get_settings()
    node.energy *= settings.energy_decay_factor
    
    # Ensure energy doesn't go below 0
    if node.energy < 0:
        node.energy = 0


async def boost_energy(
    db: AsyncSession,
    node: Node,
    confidence: float,
    novelty_factor: float = 1.0,
) -> None:
    """
    Boost a node's energy based on a contribution.
    
    The boost depends on:
    - confidence: how confident the agent is (0.0 to 1.0)
    - novelty_factor: how novel the contribution is (default 1.0)
    
    Formula: energy += base_boost * confidence * novelty_factor
    Energy is capped at 2.0 to prevent runaway accumulation.
    
    Args:
        db: Database session
        node: Node to boost
        confidence: Confidence score of the contribution (0.0 to 1.0)
        novelty_factor: Novelty multiplier (default 1.0)
    """
    base_boost = 0.1  # Base boost per contribution
    boost = base_boost * confidence * novelty_factor
    
    node.energy += boost
    
    # Cap energy at 2.0
    if node.energy > 2.0:
        node.energy = 2.0


def should_prune(node: Node) -> bool:
    """
    Check if a node should be pruned (marked inactive).
    
    Nodes with energy below the prune threshold should be soft-pruned.
    Soft pruning means marking as inactive, not deleting.
    
    Args:
        node: Node to check
        
    Returns:
        True if the node should be pruned, False otherwise
    """
    settings = get_settings()
    return node.energy < settings.energy_prune_threshold


async def prune_inactive_nodes(db: AsyncSession, nodes: list[Node]) -> int:
    """
    Soft-prune nodes that have fallen below the energy threshold.
    
    Args:
        db: Database session
        nodes: List of nodes to check
        
    Returns:
        Number of nodes pruned
    """
    pruned_count = 0
    
    for node in nodes:
        if node.is_active and should_prune(node):
            node.is_active = False
            pruned_count += 1
    
    return pruned_count
