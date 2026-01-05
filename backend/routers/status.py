"""
Status API router.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from backend.database import get_db
from backend.config import settings
from backend.models.symbol_config import SymbolConfig

router = APIRouter(prefix="/api/status", tags=["status"])


# Reference to trading engine (set by trading router)
def get_trading_engine_status():
    """Get trading engine running status."""
    from backend.routers.trading import trading_engine_instance
    if trading_engine_instance and trading_engine_instance.running:
        return {
            "running": True,
            "symbols": getattr(trading_engine_instance, 'active_symbols', []),
            "strategy": getattr(trading_engine_instance, 'active_strategy', None)
        }
    return {"running": False, "symbols": [], "strategy": None}


@router.get("")
async def get_status(db: AsyncSession = Depends(get_db)):
    """Get system status including trading engine state."""
    # Get trading engine status
    engine_status = get_trading_engine_status()

    # Get count of active symbol configs
    result = await db.execute(
        select(func.count()).select_from(SymbolConfig).where(SymbolConfig.is_active == True)
    )
    active_configs_count = result.scalar() or 0

    return {
        "status": "running",
        "trading_mode": settings.trading_mode,
        "version": "1.0.0",
        "environment": settings.environment,
        "trading_engine": engine_status,
        "active_symbol_configs": active_configs_count,
        "check_interval_seconds": settings.check_interval_seconds
    }


