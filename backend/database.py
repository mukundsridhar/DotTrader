"""
Database connection and session management.
"""

import logging
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from backend.config import settings

logger = logging.getLogger(__name__)

# Create async engine
engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    future=True,
    connect_args={"check_same_thread": False} if "sqlite" in settings.database_url else {}
)

# Create session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Base class for models
Base = declarative_base()


async def get_db() -> AsyncSession:
    """
    Dependency function to get database session.
    
    Yields:
        AsyncSession: Database session
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """Initialize database tables and default data."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Add default VuManChu Cipher B strategy
    await _add_default_strategy()


async def close_db():
    """Close database connections."""
    await engine.dispose()


async def _add_default_strategy():
    """Add default VuManChu Cipher B strategy to database."""
    from backend.models import StrategyConfig
    from sqlalchemy import select
    
    async with AsyncSessionLocal() as session:
        try:
            # Check if strategy already exists
            result = await session.execute(
                select(StrategyConfig).where(StrategyConfig.name == "VuManChuCipher_B")
            )
            existing = result.scalar_one_or_none()
            
            if not existing:
                # Create default strategy
                strategy = StrategyConfig(
                    name="VuManChuCipher_B",
                    description="VuManChu Cipher B Divergences - Multi-indicator strategy with WaveTrend, RSI, MFI, and divergence detection",
                    parameters={
                        'wt_channel_len': 9,
                        'wt_average_len': 12,
                        'wt_ma_len': 3,
                        'ob_level': 53,
                        'ob_level2': 60,
                        'ob_level3': 100,
                        'os_level': -53,
                        'os_level2': -60,
                        'os_level3': -75,
                        'wt_div_ob_level': 45,
                        'wt_div_os_level': -65,
                        'rsi_length': 14,
                        'rsi_oversold': 30,
                        'rsi_overbought': 60,
                        'rsi_mfi_period': 60,
                        'rsi_mfi_multiplier': 150,
                        'stoch_length': 14,
                        'stoch_rsi_length': 14,
                        'stoch_k_smooth': 3,
                        'stoch_d_smooth': 3,
                        'tc_length': 10,
                        'tc_fast_length': 23,
                        'tc_slow_length': 50,
                        'tc_factor': 0.5,
                    },
                    active=True
                )
                session.add(strategy)
                await session.commit()
                logger.info("Default VuManChuCipher_B strategy added to database")
        except Exception as e:
            # Log the error but continue - strategy might already exist
            logger.debug(f"Could not add default strategy (may already exist): {e}")

