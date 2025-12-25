"""
API routers for DotTrader.
"""

from .status import router as status_router
from .positions import router as positions_router
from .trades import router as trades_router
from .signals import router as signals_router
from .strategy import router as strategy_router
from .trading import router as trading_router
from .backtest import router as backtest_router
from .config import router as config_router

__all__ = [
    "status_router",
    "positions_router",
    "trades_router",
    "signals_router",
    "strategy_router",
    "trading_router",
    "backtest_router",
    "config_router",
]

