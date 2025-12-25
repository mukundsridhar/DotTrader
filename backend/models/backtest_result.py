"""
Backtest result model.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, JSON
from backend.database import Base


class BacktestResult(Base):
    """Model for storing backtest results."""
    
    __tablename__ = "backtest_results"
    
    id = Column(Integer, primary_key=True, index=True)
    strategy_id = Column(Integer, index=True)
    strategy_name = Column(String)
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    symbol = Column(String)
    timeframe = Column(String)
    metrics = Column(JSON, nullable=False)  # Performance metrics
    trades = Column(JSON)  # List of simulated trades
    equity_curve = Column(JSON)  # Time series of portfolio value
    parameters = Column(JSON)  # Strategy parameters used
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<BacktestResult(id={self.id}, strategy_name={self.strategy_name}, created_at={self.created_at})>"


