"""
APOS - Autonomous Persona Operating System
FastAPI Backend Application
"""

import os
import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, status, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from core.config import settings
from core.exceptions import APOSException
from api.v1 import a2a, auth, swarm, platforms, monetization, media, personas

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format=settings.LOG_FORMAT,
)
logger = logging.getLogger("apos")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """Application lifespan handler"""
    # Startup
    logger.info("🚀 Starting APOS Sovereign Orchestrator...")
    logger.info(f"📡 A2A Version: {settings.A2A_VERSION}")
    logger.info(f"🗄️ Database: {settings.DATABASE_URL}")
    
    # Initialize services
    # await init_services()
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down APOS...")


# Create FastAPI application
app = FastAPI(
    title="APOS Sovereign API",
    description="Autonomous Persona Operating System - AI Orchestrator",
    version="3.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan,
)

ALLOWED_ORIGINS = [origin.strip() for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(APOSException)
async def apos_exception_handler(request: Request, exc: APOSException):
    """Handle custom APOS exceptions"""
    logger.error(f"APOS Exception: {exc.message}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.__class__.__name__,
            "message": exc.message,
            "details": exc.details,
        },
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    """Handle unhandled exceptions"""
    logger.exception(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "InternalServerError",
            "message": "An unexpected error occurred",
        },
    )


# Health check endpoints
@app.get("/health")
async def health_check():
    """Basic health check"""
    return {
        "status": "healthy",
        "service": "apos-api",
        "version": "3.0.0",
    }


@app.get("/health/deep")
async def deep_health_check():
    """Deep health check including dependencies"""
    checks = {
        "api": "healthy",
        "database": "unknown",  # Will be updated after DB integration
        "redis": "unknown",     # Will be updated after Redis integration
    }
    
    # TODO: Add actual dependency checks
    
    return {
        "status": "healthy",
        "service": "apos-api",
        "version": "3.0.0",
        "checks": checks,
    }


# API Router
api_router = APIRouter()

# Include routers
api_router.include_router(a2a.router, prefix="/a2a", tags=["A2A Protocol"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(swarm.router, prefix="/swarm", tags=["Swarm Intelligence"])
api_router.include_router(platforms.router, prefix="/platforms", tags=["Platforms"])
api_router.include_router(monetization.router, prefix="/monetization", tags=["Monetization"])
api_router.include_router(media.router, prefix="/media", tags=["Media Synthesis"])
api_router.include_router(personas.router, prefix="/personas", tags=["Personas"])

app.include_router(api_router, prefix="/api/v1")


# A2A Protocol Well-Known Endpoint
@app.get("/.well-known/a2a.json")
async def a2a_agent_card():
    """Serve A2A agent card for discovery"""
    import json
    from pathlib import Path
    
    manifest_path = Path(__file__).parent.parent / "configs" / "A2A_Capability_Manifest.json"
    
    if manifest_path.exists():
        with open(manifest_path) as f:
            return json.load(f)
    
    return {
        "error": "A2A manifest not found",
        "agent_id": "apos-sovereign-001",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
