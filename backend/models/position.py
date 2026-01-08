"""
Position model for tracking open positions.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Boolean
from backend.database import Base


class Position(Base):
    """Model for tracking open positions with scale-in support."""

    __tablename__ = "positions"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True, nullable=False)
    contract = Column(JSON, nullable=False)  # Options contract details
    quantity = Column(Integer, nullable=False)  # Total contracts (sum of all entries)
    entry_price = Column(Float, nullable=False)  # Average entry price
    current_price = Column(Float)
    unrealized_pnl = Column(Float, default=0.0)
    entry_timestamp = Column(DateTime, default=datetime.utcnow)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    strategy_name = Column(String)
    is_paper = Column(Boolean, default=True)
    trade_id = Column(Integer)  # Reference to opening trade

    # Scale-in support fields
    entries = Column(JSON, default=list)  # List of entry dicts: [{price, quantity, timestamp, stock_price, wt2}]
    total_cost = Column(Float, default=0.0)  # Total cost paid for all entries
    entry_wt2 = Column(Float)  # WT2 value at first entry (for modified sell signal)
    
    def __repr__(self):
        return f"<Position(id={self.id}, symbol={self.symbol}, quantity={self.quantity}, unrealized_pnl={self.unrealized_pnl})>"


