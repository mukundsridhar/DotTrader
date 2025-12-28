#!/usr/bin/env python3
"""
Test Black-Scholes Pricing Calculations
Verify that option prices are realistic
"""

import sys
import os
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import pandas as pd
import numpy as np
from backend.options_pricing import BlackScholesOptionsPricer

# Test with realistic AAPL parameters
pricer = BlackScholesOptionsPricer(risk_free_rate=0.045)

# Scenario 1: AAPL at $180
stock_price = 180.0
strike_price = 180.0  # ATM

print("=" * 80)
print("BLACK-SCHOLES PRICING TEST")
print("=" * 80)
print(f"\nStock Price: ${stock_price:.2f}")
print(f"Strike Price: ${strike_price:.2f} (ATM)")
print(f"Risk-Free Rate: 4.5%")
print("\n" + "-" * 80)

# Test different DTEs and volatilities
test_cases = [
    # (DTE, Volatility, Description)
    (45, 0.20, "45 DTE, Low Vol (20%)"),
    (45, 0.30, "45 DTE, Normal Vol (30%)"),
    (45, 0.50, "45 DTE, High Vol (50%)"),
    (365, 0.20, "1 Year DTE, Low Vol (20%)"),
    (365, 0.30, "1 Year DTE, Normal Vol (30%)"),
    (365, 0.50, "1 Year DTE, High Vol (50%)"),
]

print(f"{'DTE':<8} {'Vol':<10} {'Call Price':<12} {'% of Stock':<12} {'Description':<30}")
print("-" * 80)

for dte, vol, desc in test_cases:
    call_price = pricer.get_option_price(
        stock_price=stock_price,
        strike_price=strike_price,
        days_to_expiration=dte,
        volatility=vol,
        option_type='CALL'
    )
    pct_of_stock = (call_price / stock_price) * 100

    print(f"{dte:<8} {vol*100:>5.0f}%    ${call_price:>8.2f}    {pct_of_stock:>8.2f}%    {desc:<30}")

# Test volatility calculation with sample data
print("\n" + "=" * 80)
print("VOLATILITY CALCULATION TEST")
print("=" * 80)

# Simulate some price movements (daily returns)
np.random.seed(42)
days = 100
daily_returns = np.random.normal(0.001, 0.02, days)  # 0.1% mean, 2% std daily
prices = pd.Series([180.0])

for ret in daily_returns:
    new_price = prices.iloc[-1] * (1 + ret)
    prices = pd.concat([prices, pd.Series([new_price])], ignore_index=True)

volatility_series = pricer.calculate_historical_volatility(prices, window=30)
final_vol = volatility_series.iloc[-1]

print(f"\nSimulated {len(prices)} days of price data")
print(f"Price range: ${prices.min():.2f} - ${prices.max():.2f}")
print(f"Final price: ${prices.iloc[-1]:.2f}")
print(f"Calculated 30-day historical volatility: {final_vol:.2%}")
print(f"\nExpected annualized vol (from simulation): ~{0.02 * np.sqrt(252):.2%}")

# Real-world comparison
print("\n" + "=" * 80)
print("REAL-WORLD COMPARISON")
print("=" * 80)
print("\nTypical AAPL option prices (for reference):")
print("  45 DTE ATM call with 25% IV: ~$6-8 (3-4% of stock)")
print("  365 DTE ATM call with 25% IV: ~$18-25 (10-14% of stock)")
print("\nIf you're seeing much higher prices, volatility might be too high!")
print("=" * 80)
