"""
Symbol-specific trading configuration model.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean
from backend.database import Base


class SymbolConfig(Base):
    """Model for storing per-symbol trading configurations."""

    __tablename__ = "symbol_configs"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, unique=True, index=True, nullable=False)

    # Advanced trading parameters (overrides global settings)
    timeframe = Column(String, nullable=False, default="1h")  # 1m, 5m, 15m, 1h, 4h, 1d
    scale_in_aggression = Column(Float, nullable=False, default=25.0)  # 5-100%
    stop_loss_pct = Column(Float, nullable=False, default=0.0)  # 0 = disabled
    take_profit_pct = Column(Float, nullable=False, default=0.0)  # 0 = disabled
    max_position_size_pct = Column(Float, nullable=False, default=10.0)  # % of account

    # Options-specific parameters (overrides global settings)
    options_expiry_days = Column(Integer, nullable=False, default=365)  # Max days to expiry
    min_open_interest = Column(Integer, nullable=False, default=100)  # Minimum open interest
    max_bid_ask_spread_percent = Column(Float, nullable=False, default=5.0)  # Max bid-ask spread %

    # Enable/disable trading for this symbol
    is_active = Column(Boolean, default=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<SymbolConfig(symbol={self.symbol}, take_profit={self.take_profit_pct}%, stop_loss={self.stop_loss_pct}%)>"
