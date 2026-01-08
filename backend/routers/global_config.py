"""
Global trading configuration API router.

Provides endpoints to view and update global trading settings stored in database.
Changes take effect immediately without requiring backend restart.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, Field
from typing import Optional, List
import json

from backend.database import get_db
from backend.models.global_config import GlobalConfig
from backend.config import settings

router = APIRouter(prefix="/api/global-config", tags=["global-config"])


class GlobalConfigUpdate(BaseModel):
    """Request model for updating global configuration."""
    trading_mode: Optional[str] = Field(default=None, pattern="^(paper|live)$")
    default_timeframe: Optional[str] = Field(default=None, pattern="^(1h|4h|1d)$")
    check_interval_seconds: Optional[int] = Field(default=None, ge=60, le=3600)
    max_positions: Optional[int] = Field(default=None, ge=1, le=20)
    max_position_size_percent: Optional[float] = Field(default=None, ge=1.0, le=100.0)
    min_account_balance: Optional[float] = Field(default=None, ge=0.0)
    cooldown_period_minutes: Optional[int] = Field(default=None, ge=0, le=1440)
    scale_in_aggression: Optional[float] = Field(default=None, ge=5.0, le=100.0)
    stop_loss_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    take_profit_pct: Optional[float] = Field(default=None, ge=0.0, le=500.0)
    options_expiry_days: Optional[int] = Field(default=None, ge=1, le=1825)
    min_open_interest: Optional[int] = Field(default=None, ge=0, le=100000)
    max_bid_ask_spread_percent: Optional[float] = Field(default=None, ge=0.1, le=50.0)


class GlobalConfigResponse(BaseModel):
    """Response model for global configuration."""
    id: int
    trading_mode: str
    default_timeframe: str
    check_interval_seconds: int
    max_positions: int
    max_position_size_percent: float
    min_account_balance: float
    cooldown_period_minutes: int
    scale_in_aggression: float
    stop_loss_pct: float
    take_profit_pct: float
    options_expiry_days: int
    min_open_interest: int
    max_bid_ask_spread_percent: float
    symbols_to_trade: List[str]
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


async def get_or_create_global_config(db: AsyncSession) -> GlobalConfig:
    """
    Get or create the global configuration.

    If no config exists, create one with defaults from settings.
    This is a singleton pattern - only one global config should exist.
    """
    result = await db.execute(select(GlobalConfig).limit(1))
    config = result.scalar_one_or_none()

    if not config:
        # Create default config from current settings
        config = GlobalConfig(
            trading_mode=settings.trading_mode,
            default_timeframe=settings.default_timeframe,
            check_interval_seconds=settings.check_interval_seconds,
            max_positions=settings.max_positions,
            max_position_size_percent=settings.max_position_size_percent,
            min_account_balance=settings.min_account_balance,
            cooldown_period_minutes=settings.cooldown_period_minutes,
            scale_in_aggression=settings.scale_in_aggression,
            stop_loss_pct=settings.stop_loss_pct,
            take_profit_pct=settings.take_profit_pct,
            options_expiry_days=settings.options_expiry_days,
            min_open_interest=settings.min_open_interest,
            max_bid_ask_spread_percent=settings.max_bid_ask_spread_percent
        )
        db.add(config)
        await db.commit()
        await db.refresh(config)

    return config


@router.get("", response_model=GlobalConfigResponse)
async def get_global_config(db: AsyncSession = Depends(get_db)):
    """Get global trading configuration."""
    config = await get_or_create_global_config(db)

    # Parse symbols from JSON string
    try:
        symbols = json.loads(config.symbols_to_trade)
    except (json.JSONDecodeError, TypeError):
        symbols = ["AAPL", "MSFT", "GOOGL"]  # Fallback to defaults

    return GlobalConfigResponse(
        id=config.id,
        trading_mode=config.trading_mode,
        default_timeframe=config.default_timeframe,
        check_interval_seconds=config.check_interval_seconds,
        max_positions=config.max_positions,
        max_position_size_percent=config.max_position_size_percent,
        min_account_balance=config.min_account_balance,
        cooldown_period_minutes=config.cooldown_period_minutes,
        scale_in_aggression=config.scale_in_aggression,
        stop_loss_pct=config.stop_loss_pct,
        take_profit_pct=config.take_profit_pct,
        options_expiry_days=config.options_expiry_days,
        min_open_interest=config.min_open_interest,
        max_bid_ask_spread_percent=config.max_bid_ask_spread_percent,
        symbols_to_trade=symbols,
        created_at=config.created_at.isoformat(),
        updated_at=config.updated_at.isoformat()
    )


@router.put("", response_model=GlobalConfigResponse)
async def update_global_config(
    config_data: GlobalConfigUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    Update global trading configuration.

    Changes take effect immediately on the next trading cycle.
    No backend restart required.
    """
    config = await get_or_create_global_config(db)

    # Update fields that were provided
    if config_data.trading_mode is not None:
        config.trading_mode = config_data.trading_mode
    if config_data.default_timeframe is not None:
        config.default_timeframe = config_data.default_timeframe
    if config_data.check_interval_seconds is not None:
        config.check_interval_seconds = config_data.check_interval_seconds
    if config_data.max_positions is not None:
        config.max_positions = config_data.max_positions
    if config_data.max_position_size_percent is not None:
        config.max_position_size_percent = config_data.max_position_size_percent
    if config_data.min_account_balance is not None:
        config.min_account_balance = config_data.min_account_balance
    if config_data.cooldown_period_minutes is not None:
        config.cooldown_period_minutes = config_data.cooldown_period_minutes
    if config_data.scale_in_aggression is not None:
        config.scale_in_aggression = config_data.scale_in_aggression
    if config_data.stop_loss_pct is not None:
        config.stop_loss_pct = config_data.stop_loss_pct
    if config_data.take_profit_pct is not None:
        config.take_profit_pct = config_data.take_profit_pct
    if config_data.options_expiry_days is not None:
        config.options_expiry_days = config_data.options_expiry_days
    if config_data.min_open_interest is not None:
        config.min_open_interest = config_data.min_open_interest
    if config_data.max_bid_ask_spread_percent is not None:
        config.max_bid_ask_spread_percent = config_data.max_bid_ask_spread_percent

    await db.commit()
    await db.refresh(config)

    # Parse symbols from JSON string
    try:
        symbols = json.loads(config.symbols_to_trade)
    except (json.JSONDecodeError, TypeError):
        symbols = ["AAPL", "MSFT", "GOOGL"]

    return GlobalConfigResponse(
        id=config.id,
        trading_mode=config.trading_mode,
        default_timeframe=config.default_timeframe,
        check_interval_seconds=config.check_interval_seconds,
        max_positions=config.max_positions,
        max_position_size_percent=config.max_position_size_percent,
        min_account_balance=config.min_account_balance,
        cooldown_period_minutes=config.cooldown_period_minutes,
        scale_in_aggression=config.scale_in_aggression,
        stop_loss_pct=config.stop_loss_pct,
        take_profit_pct=config.take_profit_pct,
        options_expiry_days=config.options_expiry_days,
        min_open_interest=config.min_open_interest,
        max_bid_ask_spread_percent=config.max_bid_ask_spread_percent,
        symbols_to_trade=symbols,
        created_at=config.created_at.isoformat(),
        updated_at=config.updated_at.isoformat()
    )


class SymbolsUpdate(BaseModel):
    """Request model for updating symbols list."""
    symbols: List[str] = Field(..., min_items=1, max_items=50)


@router.get("/symbols")
async def get_symbols(db: AsyncSession = Depends(get_db)):
    """Get the list of symbols to trade."""
    config = await get_or_create_global_config(db)

    try:
        symbols = json.loads(config.symbols_to_trade)
    except (json.JSONDecodeError, TypeError):
        symbols = ["AAPL", "MSFT", "GOOGL"]

    return {"symbols": symbols}


@router.put("/symbols")
async def update_symbols(
    symbols_data: SymbolsUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update the list of symbols to trade."""
    config = await get_or_create_global_config(db)

    # Validate symbols are uppercase and not empty
    cleaned_symbols = [s.strip().upper() for s in symbols_data.symbols if s.strip()]

    if not cleaned_symbols:
        raise HTTPException(status_code=400, detail="At least one valid symbol is required")

    # Store as JSON string
    config.symbols_to_trade = json.dumps(cleaned_symbols)

    await db.commit()
    await db.refresh(config)

    return {"symbols": cleaned_symbols, "message": "Symbols updated successfully"}


@router.post("/symbols/add")
async def add_symbol(
    symbol: str,
    db: AsyncSession = Depends(get_db)
):
    """Add a single symbol to the trading list."""
    config = await get_or_create_global_config(db)

    # Parse current symbols
    try:
        symbols = json.loads(config.symbols_to_trade)
    except (json.JSONDecodeError, TypeError):
        symbols = []

    # Clean and validate the new symbol
    clean_symbol = symbol.strip().upper()
    if not clean_symbol:
        raise HTTPException(status_code=400, detail="Symbol cannot be empty")

    # Check if already exists
    if clean_symbol in symbols:
        raise HTTPException(status_code=400, detail=f"Symbol {clean_symbol} already exists")

    # Add symbol
    symbols.append(clean_symbol)
    config.symbols_to_trade = json.dumps(symbols)

    await db.commit()

    return {"symbols": symbols, "message": f"Added {clean_symbol}"}


@router.delete("/symbols/{symbol}")
async def remove_symbol(
    symbol: str,
    db: AsyncSession = Depends(get_db)
):
    """Remove a symbol from the trading list."""
    config = await get_or_create_global_config(db)

    # Parse current symbols
    try:
        symbols = json.loads(config.symbols_to_trade)
    except (json.JSONDecodeError, TypeError):
        symbols = []

    # Clean symbol
    clean_symbol = symbol.strip().upper()

    # Check if exists
    if clean_symbol not in symbols:
        raise HTTPException(status_code=404, detail=f"Symbol {clean_symbol} not found")

    # Remove symbol
    symbols.remove(clean_symbol)

    if not symbols:
        raise HTTPException(status_code=400, detail="Cannot remove last symbol. At least one symbol is required.")

    config.symbols_to_trade = json.dumps(symbols)

    await db.commit()

    return {"symbols": symbols, "message": f"Removed {clean_symbol}"}
