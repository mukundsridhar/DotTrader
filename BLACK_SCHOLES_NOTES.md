# Black-Scholes Options Pricing - Implementation Notes

## Summary of Changes

### 1. **Default Options Expiry: 365 Days (1-Year LEAPS)**
- Changed from 45 DTE to **365 DTE** by default
- This means backtests now use 1-year options contracts (LEAPS)
- Can be configured via `options_dte` parameter in `run_backtest()`

### 2. **Added Expiry Date Display**
- Trade table now shows:
  - **Expiry**: The expiration date of the option
  - **DTE**: Days to expiration at time of trade

### 3. **Volatility Calculation**
- Uses 30-day rolling historical volatility from stock prices
- Annualized using √252 (trading days)
- Default fallback: 30% if insufficient data

## Checking if Pricing is Accurate

### Expected Option Prices (ATM Calls)

For AAPL at $180:

| DTE | Volatility | Expected Price | % of Stock |
|-----|------------|---------------|------------|
| 45d | 20-30% | $6-10 | 3-5% |
| 365d | 20-30% | $18-30 | 10-17% |

### Red Flags (Pricing Too High)

If you see:
- **45 DTE options > 10% of stock price** → Volatility likely too high
- **365 DTE options > 25% of stock price** → Volatility likely unrealistic
- **Very high option prices** → Check the volatility in logs

### How to Verify

1. **Check the logs** during backtest for lines like:
   ```
   BUY trade - Stock: $180.00, Strike: $180.00, Option: $25.50,
   DTE: 365, Expiry: 2025-12-26, Vol: 28.50%, Contracts: 15
   ```

2. **Look at volatility** - Should be:
   - Normal: 20-35% for most stocks
   - High: 35-50% for volatile stocks
   - Too high: >50% (probably data issue)

3. **Sanity check**: 1-year ATM option should cost roughly 10-15% of stock price for normal vol

## Volatility Issues

### If Volatility Seems Too High:

The historical volatility calculation uses actual price movements. If AAPL moved a lot during your backtest period, the volatility WILL be high, and options WILL be expensive.

**To check:**
```python
# Run the test script
python3 test_bs_pricing.py
```

This will show you:
- Sample option prices at different volatilities
- What volatility is being calculated from your data

### Potential Fixes:

1. **Cap volatility** at reasonable level (edit `backend/options_pricing.py`):
   ```python
   # Line 46: Add max cap
   volatility = volatility.fillna(overall_vol).clip(upper=0.50)  # Cap at 50%
   ```

2. **Use longer window** for smoother volatility:
   ```python
   # Line 32: Change window from 30 to 60 days
   self.calculate_historical_volatility(df['close'], window=60)
   ```

3. **Use fixed volatility** instead of historical:
   ```python
   # In backtest_engine.py line 254, replace:
   current_volatility = 0.25  # Fixed 25% vol
   ```

## Comparing to 10% Multiplier

### Old Method (10% multiplier):
- AAPL at $180 → Option always $18.00
- Unrealistic but consistent

### New Method (Black-Scholes with 365 DTE, 25% vol):
- AAPL at $180 → Option ~$20-25
- More realistic but varies with volatility

### Why Different?
- Time value: 1-year options have significant time value
- Volatility: Market expects ~25% annual moves
- Risk-free rate: assumed ~4.5% (use current market/configured rate) adds to option value

## What to Watch For

1. **Very volatile option prices** between trades
   - If option price swings wildly, volatility calculation might be too sensitive
   - Solution: Use longer volatility window or cap volatility

2. **Unrealistic returns**
   - If backtest shows 100%+ returns, option pricing likely too low
   - If backtest shows negative returns when stock went up, pricing might be too high

3. **Check specific trades**
   - Look at a BUY trade: Does the option price make sense for that stock price?
   - For 1-year ATM options: ~10-15% of stock price is normal
   - For 1-year OTM options: Should be cheaper

## Files Modified

- `backend/backtest_engine.py`: Added `options_dte` parameter, expiry tracking
- `backend/options_pricing.py`: Black-Scholes implementation
- `frontend/src/pages/Backtesting.jsx`: Display expiry date and DTE
- `requirements.txt`: Added scipy for calculations

## Testing

Run diagnostics:
```bash
python3 test_bs_pricing.py
```

This shows sample prices and calculated volatilities to verify pricing is reasonable.
