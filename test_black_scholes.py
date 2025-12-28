#!/usr/bin/env python3
"""
Test Black-Scholes Options Pricing Integration
"""

import sys
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(PROJECT_ROOT)
import asyncio
from backend.backtest_engine import BacktestEngine
from backend.database import get_db
from datetime import datetime


async def test_bs_pricing():
    """Test Black-Scholes pricing with a backtest"""
    db_gen = get_db()
    db = await db_gen.__anext__()

    try:
        engine = BacktestEngine(db)

        # Test with optimized -20/+20 thresholds
        parameters = {
            'os_level': -20,
            'ob_level': 20,
        }

        print("Running backtest with Black-Scholes options pricing...")
        print("=" * 80)

        result = await engine.run_backtest(
            symbol='AAPL',
            strategy_name='VuManChuCipher_B',
            start_date=datetime(2024, 12, 26),
            end_date=datetime(2025, 11, 26),
            initial_balance=100000,
            timeframe='1d',
            parameters=parameters
        )

        print('\n' + '=' * 80)
        print('BLACK-SCHOLES PRICING RESULTS')
        print('=' * 80)
        print(f"\nPerformance Metrics:")
        print(f"  Total Return: {result['metrics']['total_return']:.2f}%")
        print(f"  Total Trades: {result['metrics']['total_trades']}")
        print(f"  Win Rate: {result['metrics']['win_rate']:.1f}%")
        print(f"  Sharpe Ratio: {result['metrics']['sharpe_ratio']:.3f}")
        print(f"  Max Drawdown: {result['metrics']['max_drawdown']:.2f}%")
        print(f"  Profit Factor: {result['metrics'].get('profit_factor', 0):.2f}")

        # Show trade details with pricing information
        print('\n' + '=' * 80)
        print('TRADE DETAILS')
        print('=' * 80)

        for i, trade in enumerate(result['trades'][:10], 1):  # Show first 10 trades
            print(f"\n[{i}] {trade['action']} on {trade['date'][:10]}")
            print(f"    Stock Price: ${trade['stock_price']:.2f}")
            print(f"    Strike Price: ${trade['strike_price']:.2f}")
            print(f"    Option Price: ${trade['option_price']:.2f}")

            if 'days_to_expiry' in trade:
                print(f"    Days to Expiry: {trade['days_to_expiry']}")
            if 'implied_volatility' in trade:
                print(f"    Implied Volatility: {trade['implied_volatility']:.2%}")
            if 'pnl' in trade:
                print(f"    P&L: ${trade['pnl']:.2f} ({trade['pnl_pct']:.1f}%)")

        print('\n' + '=' * 80)

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await db_gen.aclose()


if __name__ == '__main__':
    asyncio.run(test_bs_pricing())
