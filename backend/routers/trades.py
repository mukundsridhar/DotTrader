"""
Trades API router.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import Optional

from backend.database import get_db
from backend.models import Trade

router = APIRouter(prefix="/api/trades", tags=["trades"])


@router.get("")
async def get_trades(
    symbol: Optional[str] = Query(None),
    limit: int = Query(100, le=1000),
    db: AsyncSession = Depends(get_db)
):
    """Get trade history."""
    query = select(Trade).order_by(desc(Trade.timestamp)).limit(limit)
    
    if symbol:
        query = query.where(Trade.symbol == symbol)
    
    result = await db.execute(query)
    trades = result.scalars().all()
    
    return [
        {
            "id": trade.id,
            "symbol": trade.symbol,
            "action": trade.action,
            "contract_details": trade.contract_details,
            "quantity": trade.quantity,
            "entry_price": trade.entry_price,
            "exit_price": trade.exit_price,
            "pnl": trade.pnl,
            "timestamp": trade.timestamp.isoformat() if trade.timestamp else None,
            "strategy_name": trade.strategy_name,
            "order_id": trade.order_id
        }
        for trade in trades
    ]


