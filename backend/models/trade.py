"""
Trade model for storing executed trades.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, JSON
from backend.database import Base


class Trade(Base):
    """Model for storing trade records."""
    
    __tablename__ = "trades"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True, nullable=False)
    action = Column(String, nullable=False)  # BUY or SELL
    contract_details = Column(JSON, nullable=False)  # Options contract details
    quantity = Column(Integer, nullable=False)
    entry_price = Column(Float)
    exit_price = Column(Float)
    pnl = Column(Float, default=0.0)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    strategy_name = Column(String)
    notes = Column(String)
    order_id = Column(String)
    
    def __repr__(self):
        return f"<Trade(id={self.id}, symbol={self.symbol}, action={self.action}, timestamp={self.timestamp})>"


