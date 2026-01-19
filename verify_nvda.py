"""Verify NVDA stock and option prices for April 2025."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import yfinance as yf
import numpy as np
from datetime import datetime, timedelta

def check_nvda():
    """Check NVDA data around April 23, 2025."""

    # Fetch NVDA data
    ticker = yf.Ticker("NVDA")
    df = ticker.history(start="2025-04-01", end="2025-04-30", interval="1d")

    if df.empty:
        print("No NVDA data available")
        return

    print("NVDA Stock Data (April 2025):")
    print("=" * 70)

    # Calculate log returns and volatility
    df['log_return'] = np.log(df['Close'] / df['Close'].shift(1))
    df['volatility_30d'] = df['log_return'].rolling(window=20, min_periods=5).std() * np.sqrt(252)

    for idx, row in df.iterrows():
        date_str = idx.strftime('%Y-%m-%d') if hasattr(idx, 'strftime') else str(idx)[:10]
        vol_str = f"{row['volatility_30d']*100:.1f}%" if not np.isnan(row['volatility_30d']) else "N/A"
        print(f"{date_str}: Close=${row['Close']:.2f}, Vol={vol_str}")

    print("\n" + "=" * 70)
    print("Now checking Alpaca option data for NVDA Jul 18, 2025 $105 Call:")
    print("=" * 70)

    from backend.alpaca_options_client import get_alpaca_client, AlpacaOptionsClient
    from backend.config import settings

    client = get_alpaca_client()

    if not client.is_configured:
        print("Alpaca not configured")
        return

    # Position 3 from screenshot: Strike $105, Expiry Jul 18, 2025
    underlying = "NVDA"
    strike_price = 105.0
    expiry_date = datetime(2025, 7, 18)
    option_type = "CALL"

    occ_symbol = AlpacaOptionsClient.build_occ_symbol(
        underlying, expiry_date, strike_price, option_type
    )
    print(f"\nOCC Symbol: {occ_symbol}")

    # Get historical bars
    from alpaca.data.historical.option import OptionHistoricalDataClient
    from alpaca.data.requests import OptionBarsRequest
    from alpaca.data.timeframe import TimeFrame

    hist_client = OptionHistoricalDataClient(
        api_key=settings.alpaca_api_key,
        secret_key=settings.alpaca_api_secret
    )

    start_dt = datetime(2025, 4, 1)
    end_dt = datetime(2025, 4, 30, 23, 59, 59)

    request = OptionBarsRequest(
        symbol_or_symbols=occ_symbol,
        timeframe=TimeFrame.Day,
        start=start_dt,
        end=end_dt
    )

    bars = hist_client.get_option_bars(request)

    try:
        symbol_bars = bars[occ_symbol]
        if symbol_bars:
            print(f"\nFound {len(symbol_bars)} option bars in April 2025:")
            for bar in symbol_bars:
                print(f"  {bar.timestamp.date()}: O=${bar.open:.2f}, H=${bar.high:.2f}, L=${bar.low:.2f}, C=${bar.close:.2f}, Vol={bar.volume}")
        else:
            print("No option bars found")
    except (KeyError, TypeError) as e:
        print(f"Error: {e}")

    # Also try the $95 strike (Position 2)
    print("\n" + "=" * 70)
    print("Also checking NVDA Jul 18, 2025 $95 Call (Position 2):")
    print("=" * 70)

    occ_symbol_95 = AlpacaOptionsClient.build_occ_symbol(
        underlying, expiry_date, 95.0, option_type
    )
    print(f"OCC Symbol: {occ_symbol_95}")

    request2 = OptionBarsRequest(
        symbol_or_symbols=occ_symbol_95,
        timeframe=TimeFrame.Day,
        start=start_dt,
        end=end_dt
    )

    bars2 = hist_client.get_option_bars(request2)

    try:
        symbol_bars2 = bars2[occ_symbol_95]
        if symbol_bars2:
            print(f"\nFound {len(symbol_bars2)} option bars:")
            for bar in symbol_bars2:
                print(f"  {bar.timestamp.date()}: O=${bar.open:.2f}, H=${bar.high:.2f}, L=${bar.low:.2f}, C=${bar.close:.2f}, Vol={bar.volume}")
        else:
            print("No option bars found")
    except (KeyError, TypeError) as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    check_nvda()
