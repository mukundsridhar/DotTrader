"""
VuManChu Cipher B Divergences Strategy

This strategy combines multiple indicators:
- WaveTrend
- RSI + MFI
- Stochastic RSI
- Divergence detection
- Schaff Trend Cycle
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, Tuple


class VuManChuCipher_B:
    """VuManChu Cipher B Divergences trading strategy."""
    
    def __init__(self, parameters: Dict[str, Any] = None):
        """
        Initialize strategy with parameters.
        
        Args:
            parameters: Strategy parameters
        """
        self.parameters = parameters or {}
        self.name = "VuManChuCipher_B"
        
        # WaveTrend Settings
        self.wt_channel_len = self.parameters.get('wt_channel_len', 9)
        self.wt_average_len = self.parameters.get('wt_average_len', 12)
        self.wt_ma_len = self.parameters.get('wt_ma_len', 3)
        self.ob_level = self.parameters.get('ob_level', 53)
        self.ob_level2 = self.parameters.get('ob_level2', 60)
        self.ob_level3 = self.parameters.get('ob_level3', 100)
        self.os_level = self.parameters.get('os_level', -53)
        self.os_level2 = self.parameters.get('os_level2', -60)
        self.os_level3 = self.parameters.get('os_level3', -75)
        
        # Divergence Settings
        self.wt_div_ob_level = self.parameters.get('wt_div_ob_level', 45)
        self.wt_div_os_level = self.parameters.get('wt_div_os_level', -65)
        
        # RSI Settings
        self.rsi_length = self.parameters.get('rsi_length', 14)
        self.rsi_oversold = self.parameters.get('rsi_oversold', 30)
        self.rsi_overbought = self.parameters.get('rsi_overbought', 60)
        
        # MFI Settings
        self.rsi_mfi_period = self.parameters.get('rsi_mfi_period', 60)
        self.rsi_mfi_multiplier = self.parameters.get('rsi_mfi_multiplier', 150)
        
        # Stochastic RSI Settings
        self.stoch_length = self.parameters.get('stoch_length', 14)
        self.stoch_rsi_length = self.parameters.get('stoch_rsi_length', 14)
        self.stoch_k_smooth = self.parameters.get('stoch_k_smooth', 3)
        self.stoch_d_smooth = self.parameters.get('stoch_d_smooth', 3)
        
        # Schaff Trend Cycle Settings
        self.tc_length = self.parameters.get('tc_length', 10)
        self.tc_fast_length = self.parameters.get('tc_fast_length', 23)
        self.tc_slow_length = self.parameters.get('tc_slow_length', 50)
        self.tc_factor = self.parameters.get('tc_factor', 0.5)
    
    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate all indicators on the dataframe.
        
        Args:
            df: DataFrame with OHLCV data
            
        Returns:
            pd.DataFrame: DataFrame with added indicator columns
        """
        df = df.copy()
        
        # Calculate HLC3
        df['hlc3'] = (df['high'] + df['low'] + df['close']) / 3
        
        # Calculate WaveTrend
        df = self._calculate_wavetrend(df)
        
        # Calculate RSI
        df['rsi'] = self._calculate_rsi(df['close'], self.rsi_length)
        
        # Calculate RSI+MFI
        df['rsi_mfi'] = self._calculate_rsi_mfi(df)
        
        # Calculate Stochastic RSI
        df = self._calculate_stoch_rsi(df)
        
        # Calculate Schaff Trend Cycle
        df['tc'] = self._calculate_schaff_tc(df['close'])
        
        # Detect divergences
        df = self._detect_divergences(df)
        
        return df
    
    def _calculate_wavetrend(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate WaveTrend indicator."""
        src = df['hlc3']
        
        # Calculate ESA (Exponential Moving Average)
        esa = src.ewm(span=self.wt_channel_len, adjust=False).mean()
        
        # Calculate DE (Deviation)
        de = (src - esa).abs().ewm(span=self.wt_channel_len, adjust=False).mean()
        
        # Calculate CI (Channel Index)
        ci = (src - esa) / (0.015 * de)
        
        # Calculate WT1 and WT2
        df['wt1'] = ci.ewm(span=self.wt_average_len, adjust=False).mean()
        df['wt2'] = df['wt1'].rolling(window=self.wt_ma_len).mean()
        
        # WaveTrend VWAP
        df['wt_vwap'] = df['wt1'] - df['wt2']
        
        # Oversold/Overbought conditions
        df['wt_oversold'] = df['wt2'] <= self.os_level
        df['wt_overbought'] = df['wt2'] >= self.ob_level
        
        # Crossovers
        df['wt_cross_up'] = (df['wt1'].shift(1) <= df['wt2'].shift(1)) & (df['wt1'] > df['wt2'])
        df['wt_cross_down'] = (df['wt1'].shift(1) >= df['wt2'].shift(1)) & (df['wt1'] < df['wt2'])
        df['wt_cross'] = df['wt_cross_up'] | df['wt_cross_down']
        
        return df
    
    def _calculate_rsi(self, series: pd.Series, period: int) -> pd.Series:
        """Calculate RSI indicator."""
        delta = series.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def _calculate_rsi_mfi(self, df: pd.DataFrame) -> pd.Series:
        """Calculate RSI+MFI combined indicator."""
        mfi_raw = ((df['close'] - df['open']) / (df['high'] - df['low'])) * self.rsi_mfi_multiplier
        rsi_mfi = mfi_raw.rolling(window=self.rsi_mfi_period).mean() - 2.5
        return rsi_mfi
    
    def _calculate_stoch_rsi(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate Stochastic RSI."""
        # First calculate RSI
        rsi = self._calculate_rsi(df['close'], self.stoch_rsi_length)
        
        # Then calculate Stochastic of RSI
        rsi_min = rsi.rolling(window=self.stoch_length).min()
        rsi_max = rsi.rolling(window=self.stoch_length).max()
        
        stoch = 100 * (rsi - rsi_min) / (rsi_max - rsi_min)
        
        # Smooth with SMAs
        df['stoch_k'] = stoch.rolling(window=self.stoch_k_smooth).mean()
        df['stoch_d'] = df['stoch_k'].rolling(window=self.stoch_d_smooth).mean()
        
        return df
    
    def _calculate_schaff_tc(self, src: pd.Series) -> pd.Series:
        """Calculate Schaff Trend Cycle."""
        # Calculate MACD
        ema_fast = src.ewm(span=self.tc_fast_length, adjust=False).mean()
        ema_slow = src.ewm(span=self.tc_slow_length, adjust=False).mean()
        macd = ema_fast - ema_slow
        
        # First stochastic
        macd_min = macd.rolling(window=self.tc_length).min()
        macd_max = macd.rolling(window=self.tc_length).max()
        
        stoch1 = 100 * (macd - macd_min) / (macd_max - macd_min + 1e-10)
        stoch1 = stoch1.fillna(method='ffill')
        
        # Apply factor smoothing
        pf = pd.Series(index=src.index, dtype=float)
        pf.iloc[0] = stoch1.iloc[0]
        
        for i in range(1, len(pf)):
            if pd.notna(pf.iloc[i-1]) and pd.notna(stoch1.iloc[i]):
                pf.iloc[i] = pf.iloc[i-1] + self.tc_factor * (stoch1.iloc[i] - pf.iloc[i-1])
            else:
                pf.iloc[i] = stoch1.iloc[i]
        
        # Second stochastic
        pf_min = pf.rolling(window=self.tc_length).min()
        pf_max = pf.rolling(window=self.tc_length).max()
        
        stoch2 = 100 * (pf - pf_min) / (pf_max - pf_min + 1e-10)
        stoch2 = stoch2.fillna(method='ffill')
        
        # Apply factor smoothing again
        tc = pd.Series(index=src.index, dtype=float)
        tc.iloc[0] = stoch2.iloc[0]
        
        for i in range(1, len(tc)):
            if pd.notna(tc.iloc[i-1]) and pd.notna(stoch2.iloc[i]):
                tc.iloc[i] = tc.iloc[i-1] + self.tc_factor * (stoch2.iloc[i] - tc.iloc[i-1])
            else:
                tc.iloc[i] = stoch2.iloc[i]
        
        return tc
    
    def _detect_divergences(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect bullish and bearish divergences."""
        # Simplified divergence detection
        # In production, you'd want more sophisticated fractal detection
        
        # WT Divergences
        df['wt_bear_div'] = False
        df['wt_bull_div'] = False
        
        # Look for local peaks/troughs in WT2
        for i in range(4, len(df)):
            # Bearish divergence: Higher high in price, lower high in WT2
            if (df['wt2'].iloc[i] > self.wt_div_ob_level and
                df['high'].iloc[i] > df['high'].iloc[i-3:i].max() and
                df['wt2'].iloc[i] < df['wt2'].iloc[i-3:i].max()):
                df.loc[df.index[i], 'wt_bear_div'] = True
            
            # Bullish divergence: Lower low in price, higher low in WT2
            if (df['wt2'].iloc[i] < self.wt_div_os_level and
                df['low'].iloc[i] < df['low'].iloc[i-3:i].min() and
                df['wt2'].iloc[i] > df['wt2'].iloc[i-3:i].min()):
                df.loc[df.index[i], 'wt_bull_div'] = True
        
        return df
    
    def generate_signal(self, df: pd.DataFrame) -> str:
        """
        Generate trading signal based on current data.
        
        Args:
            df: DataFrame with OHLCV and indicator data
            
        Returns:
            str: 'BUY', 'SELL', or 'HOLD'
        """
        if len(df) < 20:  # Need sufficient data
            return 'HOLD'
        
        # Get current and previous values
        current = df.iloc[-1]
        previous = df.iloc[-2]
        
        # Buy Signals
        # 1. Basic WT Cross Up in oversold
        buy_signal_basic = (
            current['wt_cross_up'] and 
            current['wt_oversold']
        )
        
        # 2. Bullish divergence
        buy_signal_div = current['wt_bull_div']
        
        # 3. Gold Buy (strong buy)
        # WaveTrend bouncing from extreme oversold with RSI confirmation
        gold_buy = (
            current['wt_bull_div'] and
            previous['wt2'] <= self.os_level3 and
            current['wt2'] > self.os_level3 and
            (previous['wt2'] - current['wt2']) <= -5 and
            current['rsi'] < 30
        )
        
        # Additional confirmation from other indicators
        rsi_bullish = current['rsi'] < self.rsi_oversold
        mfi_bullish = current['rsi_mfi'] > 0
        stoch_bullish = current['stoch_k'] < 20
        
        # Combined buy logic
        if gold_buy:
            return 'BUY'  # Strongest buy signal
        elif buy_signal_basic and (rsi_bullish or mfi_bullish):
            return 'BUY'
        elif buy_signal_div and rsi_bullish:
            return 'BUY'
        
        # Sell Signals
        # 1. Basic WT Cross Down in overbought
        sell_signal_basic = (
            current['wt_cross_down'] and 
            current['wt_overbought']
        )
        
        # 2. Bearish divergence
        sell_signal_div = current['wt_bear_div']
        
        # Additional confirmation
        rsi_bearish = current['rsi'] > self.rsi_overbought
        mfi_bearish = current['rsi_mfi'] < 0
        stoch_bearish = current['stoch_k'] > 80
        
        # Combined sell logic
        if sell_signal_basic and (rsi_bearish or mfi_bearish):
            return 'SELL'
        elif sell_signal_div and rsi_bearish:
            return 'SELL'
        
        return 'HOLD'
    
    def get_indicator_values(self, df: pd.DataFrame) -> Dict[str, float]:
        """
        Get current indicator values for display/logging.
        
        Args:
            df: DataFrame with calculated indicators
            
        Returns:
            Dict: Dictionary of indicator values
        """
        if len(df) == 0:
            return {}
        
        current = df.iloc[-1]
        
        return {
            'wt1': float(current['wt1']) if pd.notna(current['wt1']) else 0,
            'wt2': float(current['wt2']) if pd.notna(current['wt2']) else 0,
            'wt_vwap': float(current['wt_vwap']) if pd.notna(current['wt_vwap']) else 0,
            'rsi': float(current['rsi']) if pd.notna(current['rsi']) else 0,
            'rsi_mfi': float(current['rsi_mfi']) if pd.notna(current['rsi_mfi']) else 0,
            'stoch_k': float(current['stoch_k']) if pd.notna(current['stoch_k']) else 0,
            'stoch_d': float(current['stoch_d']) if pd.notna(current['stoch_d']) else 0,
            'tc': float(current['tc']) if pd.notna(current['tc']) else 0,
            'wt_oversold': bool(current['wt_oversold']),
            'wt_overbought': bool(current['wt_overbought']),
            'wt_bull_div': bool(current['wt_bull_div']),
            'wt_bear_div': bool(current['wt_bear_div']),
        }

