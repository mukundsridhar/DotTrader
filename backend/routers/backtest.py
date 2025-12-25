"""
Backtesting API router.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from pydantic import BaseModel
from datetime import datetime
from typing import Dict, Any, Optional

from backend.database import get_db
from backend.models import BacktestResult
from backend.backtest_engine import BacktestEngine

router = APIRouter(prefix="/api/backtest", tags=["backtest"])


class BacktestRequest(BaseModel):
    """Backtest request model."""
    symbol: str
    strategy_name: str
    start_date: str
    end_date: str
    initial_balance: float = 100000.0
    timeframe: str = "1h"
    parameters: Optional[Dict[str, Any]] = None


@router.post("/run")
async def run_backtest(request: BacktestRequest, db: AsyncSession = Depends(get_db)):
    """Run a backtest."""
    backtest_engine = BacktestEngine(db)
    
    start_date = datetime.fromisoformat(request.start_date)
    end_date = datetime.fromisoformat(request.end_date)
    
    results = await backtest_engine.run_backtest(
        symbol=request.symbol,
        strategy_name=request.strategy_name,
        start_date=start_date,
        end_date=end_date,
        initial_balance=request.initial_balance,
        timeframe=request.timeframe,
        parameters=request.parameters
    )
    
    return results


@router.get("/results")
async def get_backtest_results(
    limit: int = Query(10, le=100),
    db: AsyncSession = Depends(get_db)
):
    """Get recent backtest results."""
    result = await db.execute(
        select(BacktestResult).order_by(desc(BacktestResult.created_at)).limit(limit)
    )
    results = result.scalars().all()
    
    return [
        {
            "id": res.id,
            "strategy_name": res.strategy_name,
            "symbol": res.symbol,
            "start_date": res.start_date.isoformat() if res.start_date else None,
            "end_date": res.end_date.isoformat() if res.end_date else None,
            "timeframe": res.timeframe,
            "metrics": res.metrics,
            "parameters": res.parameters,
            "created_at": res.created_at.isoformat() if res.created_at else None
        }
        for res in results
    ]


@router.get("/results/{result_id}")
async def get_backtest_result(result_id: int, db: AsyncSession = Depends(get_db)):
    """Get detailed backtest result."""
    result = await db.execute(
        select(BacktestResult).where(BacktestResult.id == result_id)
    )
    backtest_result = result.scalar_one_or_none()
    
    if not backtest_result:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Backtest result not found")
    
    return {
        "id": backtest_result.id,
        "strategy_name": backtest_result.strategy_name,
        "symbol": backtest_result.symbol,
        "start_date": backtest_result.start_date.isoformat() if backtest_result.start_date else None,
        "end_date": backtest_result.end_date.isoformat() if backtest_result.end_date else None,
        "timeframe": backtest_result.timeframe,
        "metrics": backtest_result.metrics,
        "trades": backtest_result.trades,
        "equity_curve": backtest_result.equity_curve,
        "parameters": backtest_result.parameters,
        "created_at": backtest_result.created_at.isoformat() if backtest_result.created_at else None
    }


