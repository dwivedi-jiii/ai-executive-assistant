from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Dict, Any

from app.core.config import settings
from app.core.logger import logger
from app.database.session import get_db

# Initialize the FastAPI Application
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Production-grade AI Executive Assistant for managing Email, Calendar, and Tasks.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS Middleware
# Allows request sharing between different domains (e.g. if we build a React/Next.js frontend later)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["General"])
async def root() -> Dict[str, str]:
    """
    Root endpoint offering a simple welcome message.
    """
    return {
        "message": f"Welcome to the {settings.PROJECT_NAME} API!",
        "documentation": "/docs"
    }


@app.get("/health", tags=["Monitoring"], status_code=status.HTTP_200_OK)
async def health_check(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Liveness and readiness probe endpoint.
    Performs a heartbeat check against the PostgreSQL database to confirm connection status.
    """
    try:
        # Perform a fast check query to test DB connection liveness
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        db_status = "disconnected"
        # We raise a 503 Service Unavailable if database is unreachable
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection is unavailable"
        )

    return {
        "status": "healthy",
        "environment": settings.ENV,
        "database": db_status
    }
