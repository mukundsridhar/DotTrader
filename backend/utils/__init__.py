"""
Utility functions for DotTrader.
"""

from .market_hours import is_market_open, get_next_market_open
from .logger import setup_logger, get_logger

__all__ = [
    "is_market_open",
    "get_next_market_open",
    "setup_logger",
    "get_logger",
]


