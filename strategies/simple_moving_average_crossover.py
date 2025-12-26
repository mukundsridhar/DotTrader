"""
Simple Moving Average Crossover Strategy
"""

import pandas as pd
import numpy as np
from typing import Dict, Any


class Simple_Moving_Average_Crossover:
    """EMA crossover strategy with RSI filter."""
    
    def __init__(self, parameters: Dict[str, Any] = None):
        """
        Initialize strategy.
        
        Args:
            parameters: Strategy parameters
        """
        self.parameters = parameters or {}
        self.name = "Simple_Moving_Average_Crossover"
        
        # Strategy parameters
        self.fast_length = self.parameters.get('fast_length', 9)
        self.slow_length = self.parameters.get('slow_length', 21)
        self.rsi_length = self.parameters.get('rsi_length', 14)
        self.rsi_overbought = self.parameters.get('rsi_overbought', 70)
        self.rsi_oversold = self.parameters.get('rsi_oversold', 30)
    
    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate all indicators on the dataframe.
        
        Args:
            df: DataFrame with OHLCV data
            
        Returns:
            pd.DataFrame: DataFrame with added indicator columns
        """
        df = df.copy()
        
        # Calculate EMAs
        df['fast_ma'] = df['close'].ewm(span=self.fast_length, adjust=False).mean()
        df['slow_ma'] = df['close'].ewm(span=self.slow_length, adjust=False).mean()
        
        # Calculate RSI
        df['rsi'] = self._calculate_rsi(df['close'], self.rsi_length)
        
        return df
    
    def generate_signal(self, df: pd.DataFrame) -> str:
        """
        Generate trading signal based on current data.
        
        Args:
            df: DataFrame with OHLCV and indicator data
            
        Returns:
            str: 'BUY', 'SELL', or 'HOLD'
        """
        if len(df) < 2:
            return 'HOLD'
        
        # Get current and previous values
        current = df.iloc[-1]
        previous = df.iloc[-2]
        
        # Check for crossover (long condition)
        fast_cross_over = (previous['fast_ma'] <= previous['slow_ma'] and 
                          current['fast_ma'] > current['slow_ma'])
        
        if fast_cross_over and current['rsi'] < self.rsi_overbought:
            return 'BUY'
        
        # Check for crossunder (short/exit condition)
        fast_cross_under = (previous['fast_ma'] >= previous['slow_ma'] and 
                           current['fast_ma'] < current['slow_ma'])
        
        if fast_cross_under and current['rsi'] > self.rsi_oversold:
            return 'SELL'
        
        return 'HOLD'
    
    def _calculate_rsi(self, series: pd.Series, period: int) -> pd.Series:
        """Calculate RSI indicator."""
        delta = series.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

