"""
Script to add VuManChu Cipher B strategy to the database
"""

import asyncio
import sys
sys.path.insert(0, '/Users/mukundsridhar/Documents/GitRepos/DotTrader')

from backend.database import AsyncSessionLocal, init_db
from backend.models import StrategyConfig


async def add_strategy():
    """Add VuManChu Cipher B strategy to database."""
    print("Initializing database...")
    await init_db()
    
    async with AsyncSessionLocal() as session:
        # Check if strategy already exists
        from sqlalchemy import select
        result = await session.execute(
            select(StrategyConfig).where(StrategyConfig.name == "VuManChuCipher_B")
        )
        existing = result.scalar_one_or_none()
        
        if existing:
            print("Strategy already exists. Updating...")
            existing.parameters = {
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
            }
            existing.active = True
            existing.description = "VuManChu Cipher B Divergences - Multi-indicator strategy with WaveTrend, RSI, MFI, and divergence detection"
        else:
            print("Creating new strategy...")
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
        print("Strategy added/updated successfully!")


if __name__ == "__main__":
    asyncio.run(add_strategy())

