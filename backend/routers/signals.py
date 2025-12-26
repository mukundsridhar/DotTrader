"""
Signals API router.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import Optional

from backend.database import get_db
from backend.models import Signal

router = APIRouter(prefix="/api/signals", tags=["signals"])


@router.get("")
async def get_signals(
    symbol: Optional[str] = Query(None),
    limit: int = Query(50, le=500),
    db: AsyncSession = Depends(get_db)
):
    """Get recent signals."""
    query = select(Signal).order_by(desc(Signal.timestamp)).limit(limit)
    
    if symbol:
        query = query.where(Signal.symbol == symbol)
    
    result = await db.execute(query)
    signals = result.scalars().all()
    
    return [
        {
            "id": sig.id,
            "symbol": sig.symbol,
            "signal_type": sig.signal_type,
            "timeframe": sig.timeframe,
            "indicator_values": sig.indicator_values,
            "price": sig.price,
            "strategy_name": sig.strategy_name,
            "timestamp": sig.timestamp.isoformat() if sig.timestamp else None
        }
        for sig in signals
    ]


