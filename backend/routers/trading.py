"""
Trading control API router.
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import List

from backend.database import get_db
from backend.trading_engine import TradingEngine

router = APIRouter(prefix="/api/trading", tags=["trading"])

# Global trading engine instance
trading_engine_instance = None


class TradingStartRequest(BaseModel):
    """Request to start trading."""
    symbols: List[str]
    strategy_name: str


@router.post("/start")
async def start_trading(
    request: TradingStartRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Start the trading engine."""
    global trading_engine_instance
    
    if trading_engine_instance and trading_engine_instance.running:
        raise HTTPException(status_code=400, detail="Trading engine is already running")
    
    trading_engine_instance = TradingEngine(db)
    await trading_engine_instance.start()
    
    # Schedule trading cycles in background
    async def run_cycles():
        while trading_engine_instance and trading_engine_instance.running:
            await trading_engine_instance.run_trading_cycle(
                request.symbols,
                request.strategy_name
            )
            await asyncio.sleep(300)  # Run every 5 minutes
    
    background_tasks.add_task(run_cycles)
    
    return {"status": "started", "symbols": request.symbols, "strategy": request.strategy_name}


@router.post("/stop")
async def stop_trading(db: AsyncSession = Depends(get_db)):
    """Stop the trading engine."""
    global trading_engine_instance
    
    if not trading_engine_instance or not trading_engine_instance.running:
        raise HTTPException(status_code=400, detail="Trading engine is not running")
    
    await trading_engine_instance.stop()
    
    return {"status": "stopped"}


@router.post("/orders/manual")
async def place_manual_order(db: AsyncSession = Depends(get_db)):
    """Place a manual order."""
    # TODO: Implement manual order placement
    raise HTTPException(status_code=501, detail="Manual order placement not yet implemented")


import asyncio


