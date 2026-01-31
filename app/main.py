"""
Living Field Cognition - Main Application

A cognitive architecture where intelligence emerges from dynamic fields,
and agents are temporary contributors whose influence is governed by
energy, coupling, and continuous learning.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import (
    auth_router,
    fields_router,
    agents_router,
    agent_bridge_router,
    health_router,
)
from app.security.middleware import setup_middleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    yield
    # Shutdown


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    
    app = FastAPI(
        title="Living Field Cognition",
        description=(
            "A cognitive architecture where intelligence emerges from dynamic fields. "
            "Agents are temporary contributors whose influence is governed by energy, "
            "coupling, and continuous learning."
        ),
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )
    
    # Setup security middleware
    setup_middleware(app)
    
    # Setup CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Include routers
    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(fields_router)
    app.include_router(agents_router)
    app.include_router(agent_bridge_router)
    
    return app


# Create the application instance
app = create_app()
