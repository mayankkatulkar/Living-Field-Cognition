# Routers package
from app.routers.auth import router as auth_router
from app.routers.fields import router as fields_router
from app.routers.agents import router as agents_router
from app.routers.agent_bridge import router as agent_bridge_router
from app.routers.health import router as health_router

__all__ = [
    "auth_router",
    "fields_router",
    "agents_router",
    "agent_bridge_router",
    "health_router",
]
