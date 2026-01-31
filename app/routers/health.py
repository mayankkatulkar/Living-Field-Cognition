"""Health check endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db

router = APIRouter(tags=["Operations"])


@router.get("/healthz")
async def health_check() -> dict:
    """
    Basic health check endpoint.
    
    Returns 200 if the service is running.
    """
    return {"status": "healthy"}


@router.get("/readyz")
async def readiness_check(db: AsyncSession = Depends(get_db)) -> dict:
    """
    Readiness check endpoint.
    
    Returns 200 if the service is ready to accept traffic.
    Checks database connectivity.
    """
    try:
        # Check database connection
        await db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {str(e)}"
    
    return {
        "status": "ready" if db_status == "connected" else "not_ready",
        "database": db_status,
    }
