"""
Signal model for storing trading signals.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, JSON
from backend.database import Base


class Signal(Base):
    """Model for storing trading signals."""
    
    __tablename__ = "signals"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True, nullable=False)
    signal_type = Column(String, nullable=False)  # BUY, SELL, HOLD
    timeframe = Column(String)  # 1m, 5m, 15m, 1h, 1d
    indicator_values = Column(JSON)  # Dictionary of indicator values
    price = Column(JSON)  # Current price data (open, high, low, close)
    strategy_name = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    def __repr__(self):
        return f"<Signal(id={self.id}, symbol={self.symbol}, signal_type={self.signal_type}, timestamp={self.timestamp})>"


