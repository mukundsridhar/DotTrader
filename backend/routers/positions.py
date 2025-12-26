"""
Positions API router.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from backend.database import get_db
from backend.models import Position

router = APIRouter(prefix="/api/positions", tags=["positions"])


@router.get("")
async def get_positions(db: AsyncSession = Depends(get_db)):
    """Get all current positions."""
    result = await db.execute(select(Position))
    positions = result.scalars().all()
    
    return [
        {
            "id": pos.id,
            "symbol": pos.symbol,
            "contract": pos.contract,
            "quantity": pos.quantity,
            "entry_price": pos.entry_price,
            "current_price": pos.current_price,
            "unrealized_pnl": pos.unrealized_pnl,
            "entry_timestamp": pos.entry_timestamp.isoformat() if pos.entry_timestamp else None,
            "strategy_name": pos.strategy_name,
            "is_paper": pos.is_paper
        }
        for pos in positions
    ]


