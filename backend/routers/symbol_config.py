"""
Symbol configuration API router.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, Field
from typing import List, Optional
import yfinance as yf

from backend.database import get_db
from backend.models.symbol_config import SymbolConfig

router = APIRouter(prefix="/api/symbol-config", tags=["symbol-config"])


class SymbolConfigCreate(BaseModel):
    """Request model for creating symbol configuration."""
    symbol: str
    timeframe: str = Field(default="1h")  # 1m, 5m, 15m, 1h, 4h, 1d
    scale_in_aggression: float = Field(default=25.0, ge=5.0, le=100.0)
    stop_loss_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    take_profit_pct: float = Field(default=0.0, ge=0.0, le=500.0)
    max_position_size_pct: float = Field(default=10.0, ge=1.0, le=100.0)
    options_expiry_days: int = Field(default=365, ge=1, le=1825)  # 1 day to 5 years
    min_open_interest: int = Field(default=100, ge=0, le=100000)
    max_bid_ask_spread_percent: float = Field(default=5.0, ge=0.1, le=50.0)
    is_active: bool = True


class SymbolConfigUpdate(BaseModel):
    """Request model for updating symbol configuration."""
    timeframe: Optional[str] = None  # 1m, 5m, 15m, 1h, 4h, 1d
    scale_in_aggression: Optional[float] = Field(default=None, ge=5.0, le=100.0)
    stop_loss_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    take_profit_pct: Optional[float] = Field(default=None, ge=0.0, le=500.0)
    max_position_size_pct: Optional[float] = Field(default=None, ge=1.0, le=100.0)
    options_expiry_days: Optional[int] = Field(default=None, ge=1, le=1825)
    min_open_interest: Optional[int] = Field(default=None, ge=0, le=100000)
    max_bid_ask_spread_percent: Optional[float] = Field(default=None, ge=0.1, le=50.0)
    is_active: Optional[bool] = None


class SymbolConfigResponse(BaseModel):
    """Response model for symbol configuration."""
    id: int
    symbol: str
    timeframe: str
    scale_in_aggression: float
    stop_loss_pct: float
    take_profit_pct: float
    max_position_size_pct: float
    options_expiry_days: int
    min_open_interest: int
    max_bid_ask_spread_percent: float
    is_active: bool
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


@router.get("", response_model=List[SymbolConfigResponse])
async def get_all_symbol_configs(db: AsyncSession = Depends(get_db)):
    """Get all symbol configurations."""
    result = await db.execute(select(SymbolConfig))
    configs = result.scalars().all()

    return [
        SymbolConfigResponse(
            id=config.id,
            symbol=config.symbol,
            timeframe=config.timeframe,
            scale_in_aggression=config.scale_in_aggression,
            stop_loss_pct=config.stop_loss_pct,
            take_profit_pct=config.take_profit_pct,
            max_position_size_pct=config.max_position_size_pct,
            options_expiry_days=config.options_expiry_days,
            min_open_interest=config.min_open_interest,
            max_bid_ask_spread_percent=config.max_bid_ask_spread_percent,
            is_active=config.is_active,
            created_at=config.created_at.isoformat(),
            updated_at=config.updated_at.isoformat()
        )
        for config in configs
    ]


@router.get("/{symbol}", response_model=SymbolConfigResponse)
async def get_symbol_config(symbol: str, db: AsyncSession = Depends(get_db)):
    """Get configuration for a specific symbol."""
    result = await db.execute(
        select(SymbolConfig).where(SymbolConfig.symbol == symbol.upper())
    )
    config = result.scalar_one_or_none()

    if not config:
        raise HTTPException(status_code=404, detail=f"No configuration found for {symbol}")

    return SymbolConfigResponse(
        id=config.id,
        symbol=config.symbol,
        timeframe=config.timeframe,
        scale_in_aggression=config.scale_in_aggression,
        stop_loss_pct=config.stop_loss_pct,
        take_profit_pct=config.take_profit_pct,
        max_position_size_pct=config.max_position_size_pct,
        options_expiry_days=config.options_expiry_days,
        min_open_interest=config.min_open_interest,
        max_bid_ask_spread_percent=config.max_bid_ask_spread_percent,
        is_active=config.is_active,
        created_at=config.created_at.isoformat(),
        updated_at=config.updated_at.isoformat()
    )


@router.post("", response_model=SymbolConfigResponse)
async def create_symbol_config(
    config_data: SymbolConfigCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new symbol configuration."""
    # Check if config already exists
    result = await db.execute(
        select(SymbolConfig).where(SymbolConfig.symbol == config_data.symbol.upper())
    )
    existing = result.scalar_one_or_none()

    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Configuration for {config_data.symbol} already exists. Use PUT to update."
        )

    # Create new config
    new_config = SymbolConfig(
        symbol=config_data.symbol.upper(),
        timeframe=config_data.timeframe,
        scale_in_aggression=config_data.scale_in_aggression,
        stop_loss_pct=config_data.stop_loss_pct,
        take_profit_pct=config_data.take_profit_pct,
        max_position_size_pct=config_data.max_position_size_pct,
        options_expiry_days=config_data.options_expiry_days,
        min_open_interest=config_data.min_open_interest,
        max_bid_ask_spread_percent=config_data.max_bid_ask_spread_percent,
        is_active=config_data.is_active
    )

    db.add(new_config)
    await db.commit()
    await db.refresh(new_config)

    return SymbolConfigResponse(
        id=new_config.id,
        symbol=new_config.symbol,
        timeframe=new_config.timeframe,
        scale_in_aggression=new_config.scale_in_aggression,
        stop_loss_pct=new_config.stop_loss_pct,
        take_profit_pct=new_config.take_profit_pct,
        max_position_size_pct=new_config.max_position_size_pct,
        options_expiry_days=new_config.options_expiry_days,
        min_open_interest=new_config.min_open_interest,
        max_bid_ask_spread_percent=new_config.max_bid_ask_spread_percent,
        is_active=new_config.is_active,
        created_at=new_config.created_at.isoformat(),
        updated_at=new_config.updated_at.isoformat()
    )


@router.put("/{symbol}", response_model=SymbolConfigResponse)
async def update_symbol_config(
    symbol: str,
    config_data: SymbolConfigUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update an existing symbol configuration."""
    result = await db.execute(
        select(SymbolConfig).where(SymbolConfig.symbol == symbol.upper())
    )
    config = result.scalar_one_or_none()

    if not config:
        raise HTTPException(status_code=404, detail=f"No configuration found for {symbol}")

    # Update fields
    if config_data.timeframe is not None:
        config.timeframe = config_data.timeframe
    if config_data.scale_in_aggression is not None:
        config.scale_in_aggression = config_data.scale_in_aggression
    if config_data.stop_loss_pct is not None:
        config.stop_loss_pct = config_data.stop_loss_pct
    if config_data.take_profit_pct is not None:
        config.take_profit_pct = config_data.take_profit_pct
    if config_data.max_position_size_pct is not None:
        config.max_position_size_pct = config_data.max_position_size_pct
    if config_data.options_expiry_days is not None:
        config.options_expiry_days = config_data.options_expiry_days
    if config_data.min_open_interest is not None:
        config.min_open_interest = config_data.min_open_interest
    if config_data.max_bid_ask_spread_percent is not None:
        config.max_bid_ask_spread_percent = config_data.max_bid_ask_spread_percent
    if config_data.is_active is not None:
        config.is_active = config_data.is_active

    await db.commit()
    await db.refresh(config)

    return SymbolConfigResponse(
        id=config.id,
        symbol=config.symbol,
        timeframe=config.timeframe,
        scale_in_aggression=config.scale_in_aggression,
        stop_loss_pct=config.stop_loss_pct,
        take_profit_pct=config.take_profit_pct,
        max_position_size_pct=config.max_position_size_pct,
        options_expiry_days=config.options_expiry_days,
        min_open_interest=config.min_open_interest,
        max_bid_ask_spread_percent=config.max_bid_ask_spread_percent,
        is_active=config.is_active,
        created_at=config.created_at.isoformat(),
        updated_at=config.updated_at.isoformat()
    )


@router.delete("/{symbol}")
async def delete_symbol_config(symbol: str, db: AsyncSession = Depends(get_db)):
    """Delete a symbol configuration (will fall back to global settings)."""
    result = await db.execute(
        select(SymbolConfig).where(SymbolConfig.symbol == symbol.upper())
    )
    config = result.scalar_one_or_none()

    if not config:
        raise HTTPException(status_code=404, detail=f"No configuration found for {symbol}")

    await db.delete(config)
    await db.commit()

    return {
        "success": True,
        "message": f"Configuration for {symbol} deleted. Will use global settings."
    }


@router.get("/validate/{symbol}")
async def validate_symbol(symbol: str):
    """
    Validate if a symbol is a valid stock ticker.

    Uses yfinance to check if the symbol exists and has valid data.
    Returns validation result with company name if valid.
    """
    try:
        symbol = symbol.upper().strip()

        # Basic format check - allow letters, dots, dashes (e.g., BRK.B, BF-A)
        # Length up to 10 to support longer symbols
        if not symbol or len(symbol) > 10:
            return {
                "valid": False,
                "symbol": symbol,
                "error": "Symbol too long (max 10 characters)"
            }

        # Allow alphanumeric plus dots, dashes, and underscores
        if not all(c.isalnum() or c in '.-_' for c in symbol):
            return {
                "valid": False,
                "symbol": symbol,
                "error": "Invalid characters in symbol (allowed: letters, numbers, . - _)"
            }

        # Check with yfinance
        ticker = yf.Ticker(symbol)
        info = ticker.info

        # Check if we got valid data
        # yfinance returns a dict with 'symbol' key if valid
        if not info or 'symbol' not in info or info.get('regularMarketPrice') is None:
            return {
                "valid": False,
                "symbol": symbol,
                "error": "Symbol not found or no market data available"
            }

        # Extract company name if available
        company_name = info.get('longName') or info.get('shortName') or symbol

        return {
            "valid": True,
            "symbol": symbol,
            "name": company_name,
            "type": info.get('quoteType', 'EQUITY')
        }

    except Exception as e:
        # If yfinance fails, symbol is likely invalid
        return {
            "valid": False,
            "symbol": symbol,
            "error": f"Validation failed: {str(e)}"
        }
