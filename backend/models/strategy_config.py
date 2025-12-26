"""
Strategy configuration model.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, JSON, Boolean
from backend.database import Base


class StrategyConfig(Base):
    """Model for storing strategy configurations."""
    
    __tablename__ = "strategy_configs"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False, index=True)
    description = Column(String)
    parameters = Column(JSON, nullable=False)  # Strategy parameters as JSON
    active = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<StrategyConfig(id={self.id}, name={self.name}, active={self.active})>"


