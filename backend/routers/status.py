"""
Status API router.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from backend.database import get_db
from backend.config import settings

router = APIRouter(prefix="/api/status", tags=["status"])


@router.get("")
async def get_status(db: AsyncSession = Depends(get_db)):
    """Get system status."""
    return {
        "status": "running",
        "trading_mode": settings.trading_mode,
        "version": "1.0.0",
        "environment": settings.environment
    }


