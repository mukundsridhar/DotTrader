"""
Test script for VuManChu Cipher B strategy
"""

import asyncio
import yfinance as yf
from strategies.vumanchucipher_b import VuManChuCipher_B


async def test_strategy():
    """Test the VuManChu Cipher B strategy."""
    print("Testing VuManChu Cipher B Strategy")
    print("=" * 50)
    
    # Initialize strategy with default parameters
    strategy = VuManChuCipher_B()
    
    # Fetch some test data
    print("\nFetching test data for AAPL...")
    ticker = yf.Ticker("AAPL")
    df = ticker.history(period="3mo", interval="1h")
    
    if df.empty:
        print("Error: Could not fetch data")
        return
    
    # Standardize column names
    df.columns = [col.lower() for col in df.columns]
    df.reset_index(inplace=True)
    
    print(f"Fetched {len(df)} bars of data")
    
    # Calculate indicators
    print("\nCalculating indicators...")
    df = strategy.calculate_indicators(df)
    
    # Get current values
    print("\nCurrent Indicator Values:")
    print("-" * 50)
    indicators = strategy.get_indicator_values(df)
    for key, value in indicators.items():
        if isinstance(value, float):
            print(f"{key:20s}: {value:8.2f}")
        else:
            print(f"{key:20s}: {value}")
    
    # Generate signal
    signal = strategy.generate_signal(df)
    print(f"\nCurrent Signal: {signal}")
    
    # Show last 10 signals
    print("\nLast 10 Signals:")
    print("-" * 50)
    signals = []
    for i in range(max(0, len(df) - 10), len(df)):
        temp_df = df.iloc[:i+1].copy()
        sig = strategy.generate_signal(temp_df)
        if sig != 'HOLD':
            date = df.iloc[i].get('date', df.iloc[i].get('datetime', i))
            close = df.iloc[i]['close']
            wt1 = df.iloc[i]['wt1']
            wt2 = df.iloc[i]['wt2']
            rsi = df.iloc[i]['rsi']
            print(f"{date} | {sig:4s} | Close: ${close:.2f} | WT1: {wt1:.2f} | WT2: {wt2:.2f} | RSI: {rsi:.2f}")
    
    print("\nTest completed successfully!")


if __name__ == "__main__":
    asyncio.run(test_strategy())


