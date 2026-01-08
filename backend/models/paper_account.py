"""
Paper trading account model for tracking simulated trading.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, Float, DateTime, String, JSON
from backend.database import Base


class PaperAccount(Base):
    """Model for storing paper trading account state."""

    __tablename__ = "paper_accounts"

    id = Column(Integer, primary_key=True, index=True)

    # Account balance
    initial_balance = Column(Float, nullable=False, default=100000.0)
    current_balance = Column(Float, nullable=False, default=100000.0)
    cash_available = Column(Float, nullable=False, default=100000.0)

    # Performance tracking
    total_trades = Column(Integer, nullable=False, default=0)
    winning_trades = Column(Integer, nullable=False, default=0)
    losing_trades = Column(Integer, nullable=False, default=0)
    total_pnl = Column(Float, nullable=False, default=0.0)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_reset_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<PaperAccount(balance=${self.current_balance:,.2f}, pnl=${self.total_pnl:,.2f})>"

    @property
    def total_return_pct(self):
        """Calculate total return percentage."""
        if self.initial_balance == 0:
            return 0.0
        return ((self.current_balance - self.initial_balance) / self.initial_balance) * 100

    @property
    def win_rate(self):
        """Calculate win rate percentage."""
        if self.total_trades == 0:
            return 0.0
        return (self.winning_trades / self.total_trades) * 100
