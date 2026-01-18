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
    options_dte: int = 365  # Days to expiration for options
    position_size_pct: float = 10.0  # Max percentage of balance to use per position
    scale_in_aggression: float = 25.0  # Scale-in aggression (5-100%)
    stop_loss_pct: float = 0.0  # Stop-loss percentage (0 = disabled, e.g., 20 = exit at -20%)
    take_profit_pct: float = 0.0  # Take-profit percentage (0 = disabled, e.g., 50 = exit at +50%)
    parameters: Optional[Dict[str, Any]] = None


@router.post("/run")
async def run_backtest(request: BacktestRequest, db: AsyncSession = Depends(get_db)):
    """Run a backtest."""
    from fastapi import HTTPException
    from datetime import datetime, timezone
    
    backtest_engine = BacktestEngine(db)
    
    try:
        start_date = datetime.fromisoformat(request.start_date)
        end_date = datetime.fromisoformat(request.end_date)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {e}")
    
    if end_date <= start_date:
        raise HTTPException(status_code=400, detail="End date must be after start date")
    
    # Check if dates are in the future
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if start_date.tzinfo is not None:
        start_date = start_date.replace(tzinfo=None)
    if end_date.tzinfo is not None:
        end_date = end_date.replace(tzinfo=None)
    
    if start_date > now:
        raise HTTPException(
            status_code=400, 
            detail=f"Start date ({start_date.date()}) cannot be in the future. Today is {now.date()}. Please use historical dates."
        )
    
    if end_date > now:
        raise HTTPException(
            status_code=400,
            detail=f"End date ({end_date.date()}) cannot be in the future. Today is {now.date()}. Please use historical dates."
        )
    
    results = await backtest_engine.run_backtest(
        symbol=request.symbol,
        strategy_name=request.strategy_name,
        start_date=start_date,
        end_date=end_date,
        initial_balance=request.initial_balance,
        timeframe=request.timeframe,
        parameters=request.parameters,
        options_dte=request.options_dte,
        max_position_size_pct=request.position_size_pct,
        scale_in_aggression=request.scale_in_aggression,
        stop_loss_pct=request.stop_loss_pct,
        take_profit_pct=request.take_profit_pct
    )
    
    # Check if backtest returned empty results
    if not results or not results.get('metrics'):
        raise HTTPException(
            status_code=500, 
            detail="Backtest completed but generated no results. Check if historical data is available for the selected date range and symbol."
        )
    
    # Add pricing_info from the backtest results
    pricing_stats = results.get('pricing_stats', {})
    results['pricing_info'] = {
        'used_estimated_pricing': pricing_stats.get('used_estimated_pricing', False),
        'alpaca_trades': pricing_stats.get('alpaca_count', 0),
        'estimated_trades': pricing_stats.get('black_scholes_count', 0),
        'sample_estimated_dates': pricing_stats.get('black_scholes_dates_sample', [])
    }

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


