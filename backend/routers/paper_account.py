"""
Paper trading account API router.
"""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, Field
from typing import Optional

from backend.database import get_db
from backend.models.paper_account import PaperAccount
from backend.config import settings

router = APIRouter(prefix="/api/paper-account", tags=["paper-account"])


class PaperAccountResponse(BaseModel):
    """Response model for paper account."""
    id: int
    initial_balance: float
    current_balance: float
    cash_available: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    total_pnl: float
    total_return_pct: float
    win_rate: float
    created_at: str
    updated_at: str
    last_reset_at: str

    class Config:
        from_attributes = True


class UpdateBalanceRequest(BaseModel):
    """Request to update account balance."""
    balance: float = Field(ge=0, description="New account balance")


class AdjustBalanceRequest(BaseModel):
    """Request to add or subtract from balance."""
    amount: float = Field(description="Amount to add (positive) or subtract (negative)")
    reason: Optional[str] = Field(default=None, description="Reason for adjustment")


class ResetAccountRequest(BaseModel):
    """Request to reset paper account."""
    initial_balance: Optional[float] = Field(
        default=None,
        ge=0,
        description="New initial balance. If not provided, uses config default."
    )


async def get_or_create_paper_account(db: AsyncSession) -> PaperAccount:
    """Get or create the paper trading account."""
    result = await db.execute(select(PaperAccount).limit(1))
    account = result.scalar_one_or_none()

    if not account:
        # Create default account with config initial balance
        initial_balance = settings.paper_trading_initial_balance
        account = PaperAccount(
            initial_balance=initial_balance,
            current_balance=initial_balance,
            cash_available=initial_balance
        )
        db.add(account)
        await db.commit()
        await db.refresh(account)

    return account


@router.get("", response_model=PaperAccountResponse)
async def get_paper_account(db: AsyncSession = Depends(get_db)):
    """Get paper trading account status."""
    account = await get_or_create_paper_account(db)

    return PaperAccountResponse(
        id=account.id,
        initial_balance=account.initial_balance,
        current_balance=account.current_balance,
        cash_available=account.cash_available,
        total_trades=account.total_trades,
        winning_trades=account.winning_trades,
        losing_trades=account.losing_trades,
        total_pnl=account.total_pnl,
        total_return_pct=account.total_return_pct,
        win_rate=account.win_rate,
        created_at=account.created_at.isoformat(),
        updated_at=account.updated_at.isoformat(),
        last_reset_at=account.last_reset_at.isoformat()
    )


@router.put("/balance", response_model=PaperAccountResponse)
async def update_balance(
    request: UpdateBalanceRequest,
    db: AsyncSession = Depends(get_db)
):
    """Set paper account balance to a specific amount."""
    account = await get_or_create_paper_account(db)

    account.current_balance = request.balance
    account.cash_available = request.balance

    await db.commit()
    await db.refresh(account)

    return PaperAccountResponse(
        id=account.id,
        initial_balance=account.initial_balance,
        current_balance=account.current_balance,
        cash_available=account.cash_available,
        total_trades=account.total_trades,
        winning_trades=account.winning_trades,
        losing_trades=account.losing_trades,
        total_pnl=account.total_pnl,
        total_return_pct=account.total_return_pct,
        win_rate=account.win_rate,
        created_at=account.created_at.isoformat(),
        updated_at=account.updated_at.isoformat(),
        last_reset_at=account.last_reset_at.isoformat()
    )


@router.post("/adjust", response_model=PaperAccountResponse)
async def adjust_balance(
    request: AdjustBalanceRequest,
    db: AsyncSession = Depends(get_db)
):
    """Add or subtract from paper account balance."""
    account = await get_or_create_paper_account(db)

    new_balance = account.current_balance + request.amount
    if new_balance < 0:
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient balance. Current: ${account.current_balance:,.2f}, Adjustment: ${request.amount:,.2f}"
        )

    account.current_balance = new_balance
    account.cash_available = new_balance

    await db.commit()
    await db.refresh(account)

    return PaperAccountResponse(
        id=account.id,
        initial_balance=account.initial_balance,
        current_balance=account.current_balance,
        cash_available=account.cash_available,
        total_trades=account.total_trades,
        winning_trades=account.winning_trades,
        losing_trades=account.losing_trades,
        total_pnl=account.total_pnl,
        total_return_pct=account.total_return_pct,
        win_rate=account.win_rate,
        created_at=account.created_at.isoformat(),
        updated_at=account.updated_at.isoformat(),
        last_reset_at=account.last_reset_at.isoformat()
    )


@router.post("/reset", response_model=PaperAccountResponse)
async def reset_account(
    request: ResetAccountRequest = None,
    db: AsyncSession = Depends(get_db)
):
    """Reset paper account to initial state."""
    account = await get_or_create_paper_account(db)

    # Determine new initial balance
    if request and request.initial_balance is not None:
        initial_balance = request.initial_balance
    else:
        initial_balance = settings.paper_trading_initial_balance

    # Reset all values
    account.initial_balance = initial_balance
    account.current_balance = initial_balance
    account.cash_available = initial_balance
    account.total_trades = 0
    account.winning_trades = 0
    account.losing_trades = 0
    account.total_pnl = 0.0
    account.last_reset_at = datetime.utcnow()

    await db.commit()
    await db.refresh(account)

    return PaperAccountResponse(
        id=account.id,
        initial_balance=account.initial_balance,
        current_balance=account.current_balance,
        cash_available=account.cash_available,
        total_trades=account.total_trades,
        winning_trades=account.winning_trades,
        losing_trades=account.losing_trades,
        total_pnl=account.total_pnl,
        total_return_pct=account.total_return_pct,
        win_rate=account.win_rate,
        created_at=account.created_at.isoformat(),
        updated_at=account.updated_at.isoformat(),
        last_reset_at=account.last_reset_at.isoformat()
    )
