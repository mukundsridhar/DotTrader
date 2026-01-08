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
from .symbol_config import router as symbol_config_router
from .paper_account import router as paper_account_router
from .global_config import router as global_config_router

__all__ = [
    "status_router",
    "positions_router",
    "trades_router",
    "signals_router",
    "strategy_router",
    "trading_router",
    "backtest_router",
    "config_router",
    "symbol_config_router",
    "paper_account_router",
    "global_config_router",
]

