"""
Strategy configuration API router.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Dict, Any

from backend.database import get_db
from backend.models import StrategyConfig

router = APIRouter(prefix="/api/strategy", tags=["strategy"])


class StrategyUpdate(BaseModel):
    """Strategy update model."""
    name: str
    parameters: Dict[str, Any]
    active: bool = True


@router.get("")
async def get_strategies(db: AsyncSession = Depends(get_db)):
    """Get all strategy configurations."""
    result = await db.execute(select(StrategyConfig))
    strategies = result.scalars().all()
    
    return [
        {
            "id": strat.id,
            "name": strat.name,
            "description": strat.description,
            "parameters": strat.parameters,
            "active": strat.active,
            "created_at": strat.created_at.isoformat() if strat.created_at else None,
            "updated_at": strat.updated_at.isoformat() if strat.updated_at else None
        }
        for strat in strategies
    ]


@router.get("/{strategy_name}")
async def get_strategy(strategy_name: str, db: AsyncSession = Depends(get_db)):
    """Get specific strategy configuration."""
    result = await db.execute(
        select(StrategyConfig).where(StrategyConfig.name == strategy_name)
    )
    strategy = result.scalar_one_or_none()
    
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    
    return {
        "id": strategy.id,
        "name": strategy.name,
        "description": strategy.description,
        "parameters": strategy.parameters,
        "active": strategy.active,
        "created_at": strategy.created_at.isoformat() if strategy.created_at else None,
        "updated_at": strategy.updated_at.isoformat() if strategy.updated_at else None
    }


@router.post("")
async def update_strategy(strategy_data: StrategyUpdate, db: AsyncSession = Depends(get_db)):
    """Create or update strategy configuration."""
    result = await db.execute(
        select(StrategyConfig).where(StrategyConfig.name == strategy_data.name)
    )
    strategy = result.scalar_one_or_none()
    
    if strategy:
        # Update existing
        strategy.parameters = strategy_data.parameters
        strategy.active = strategy_data.active
    else:
        # Create new
        strategy = StrategyConfig(
            name=strategy_data.name,
            parameters=strategy_data.parameters,
            active=strategy_data.active
        )
        db.add(strategy)
    
    await db.commit()
    await db.refresh(strategy)
    
    return {
        "id": strategy.id,
        "name": strategy.name,
        "parameters": strategy.parameters,
        "active": strategy.active
    }


