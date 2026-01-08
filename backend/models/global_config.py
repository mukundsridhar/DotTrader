"""
Global trading configuration model stored in database.

This allows dynamic configuration changes without requiring backend restart.
Single-row table (singleton pattern) similar to PaperAccount.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, Float, String, DateTime
from backend.database import Base


class GlobalConfig(Base):
    """Model for storing global trading configuration."""

    __tablename__ = "global_configs"

    id = Column(Integer, primary_key=True, index=True)

    # Trading Mode & Timeframe
    trading_mode = Column(String, nullable=False, default="paper")  # paper or live
    default_timeframe = Column(String, nullable=False, default="1h")  # 1h, 4h, 1d
    check_interval_seconds = Column(Integer, nullable=False, default=300)

    # Risk Management
    max_positions = Column(Integer, nullable=False, default=5)
    max_position_size_percent = Column(Float, nullable=False, default=10.0)
    min_account_balance = Column(Float, nullable=False, default=1000.0)
    cooldown_period_minutes = Column(Integer, nullable=False, default=60)

    # Advanced Trading Parameters
    scale_in_aggression = Column(Float, nullable=False, default=25.0)  # 5-100%
    stop_loss_pct = Column(Float, nullable=False, default=0.0)  # 0 = disabled
    take_profit_pct = Column(Float, nullable=False, default=0.0)  # 0 = disabled

    # Options Selection Criteria
    options_expiry_days = Column(Integer, nullable=False, default=365)
    min_open_interest = Column(Integer, nullable=False, default=100)
    max_bid_ask_spread_percent = Column(Float, nullable=False, default=5.0)

    # Trading Symbols (stored as JSON string)
    symbols_to_trade = Column(String, nullable=False, default='["AAPL","MSFT","GOOGL"]')

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<GlobalConfig(mode={self.trading_mode}, timeframe={self.default_timeframe})>"
