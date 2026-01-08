"""
Main FastAPI application for DotTrader.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from backend.config import settings
from backend.database import init_db, close_db
from backend.utils.logger import setup_logger
from backend.routers import (
    status_router,
    positions_router,
    trades_router,
    signals_router,
    strategy_router,
    trading_router,
    backtest_router,
    config_router,
    symbol_config_router,
    paper_account_router,
    global_config_router
)

# Set up logging
logger = setup_logger("dottrader")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    # Startup
    logger.info("Starting DotTrader application...")
    await init_db()
    logger.info("Database initialized")
    
    yield
    
    # Shutdown
    logger.info("Shutting down DotTrader application...")
    await close_db()
    logger.info("Application shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="DotTrader API",
    description="Automated Options Trading System",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(status_router)
app.include_router(positions_router)
app.include_router(trades_router)
app.include_router(signals_router)
app.include_router(strategy_router)
app.include_router(trading_router)
app.include_router(backtest_router)
app.include_router(config_router)
app.include_router(symbol_config_router)
app.include_router(paper_account_router)
app.include_router(global_config_router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "app": "DotTrader",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )

