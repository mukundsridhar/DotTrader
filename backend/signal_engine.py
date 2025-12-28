"""
Signal generation engine for trading strategies.

Fetches market data, calculates indicators, and generates buy/sell signals.
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from datetime import datetime
import pandas as pd
import yfinance as yf
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from backend.models import Signal, StrategyConfig
from backend.utils.logger import get_logger
from backend.config import settings

logger = get_logger(__name__)


class SignalEngine:
    """Engine for generating trading signals from strategies."""
    
    def __init__(self, db_session: AsyncSession):
        """
        Initialize signal engine.
        
        Args:
            db_session: Database session
        """
        self.db_session = db_session
        self.cache = {}
        self.cache_expiry = {}
        self.cache_duration = timedelta(minutes=1)
    
    async def get_market_data(
        self,
        symbol: str,
        timeframe: str = "1h",
        period: str = "1mo",
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> pd.DataFrame:
        """
        Fetch market data for a symbol.
        
        Args:
            symbol: Stock symbol
            timeframe: Timeframe (1m, 5m, 15m, 1h, 1d)
            period: Historical period to fetch
            
        Returns:
            pd.DataFrame: OHLCV data
        """
        cache_key = f"{symbol}_{timeframe}_{period}"
        
        # Check cache
        if cache_key in self.cache:
            if datetime.now() < self.cache_expiry.get(cache_key, datetime.min):
                logger.debug(f"Using cached data for {cache_key}")
                return self.cache[cache_key]
        
        try:
            logger.info(f"Fetching market data for {symbol} ({timeframe}, period={period})")
            
            # Map timeframe to yfinance interval
            interval_map = {
                "1m": "1m",
                "5m": "5m",
                "15m": "15m",
                "1h": "1h",
                "4h": "1h",  # yfinance doesn't support 4h directly, we'll resample
                "1d": "1d",
                "1wk": "1wk"
            }
            interval = interval_map.get(timeframe, "1h")
            
            # Fetch data with retries and better error handling
            # yfinance is blocking, so run in thread pool
            import concurrent.futures
            
            max_retries = 3
            retry_delay = 2  # seconds
            df = pd.DataFrame()
            
            def fetch_yfinance_data(symbol, period, interval, start_date, end_date):
                """Synchronous function to fetch yfinance data."""
                try:
                    # yfinance 0.2.66+ uses curl_cffi internally, so don't pass custom session
                    ticker = yf.Ticker(symbol)

                    # Prefer start/end dates over period (more reliable)
                    if start_date and end_date:
                        df = ticker.history(start=start_date, end=end_date, interval=interval)
                    else:
                        df = ticker.history(period=period, interval=interval)

                    return df
                except Exception as e:
                    logger.warning(f"yfinance fetch error: {str(e)}")
                    raise
            
            for attempt in range(max_retries):
                try:
                    # Run yfinance in thread pool (it's blocking)
                    loop = asyncio.get_event_loop()
                    df = await loop.run_in_executor(
                        None,
                        fetch_yfinance_data,
                        symbol,
                        period,
                        interval,
                        start_date,
                        end_date
                    )
                    
                    if not df.empty:
                        logger.info(f"Successfully fetched data on attempt {attempt + 1}")
                        break  # Success!
                    
                    # Method 2: Try alternative download method if history() fails
                    if df.empty and attempt == max_retries - 1:
                        logger.info(f"Trying alternative download method for {symbol}...")
                        try:
                            def download_data():
                                if start_date and end_date:
                                    return yf.download(
                                        tickers=symbol,
                                        start=start_date,
                                        end=end_date,
                                        interval=interval,
                                        progress=False,
                                        show_errors=False
                                    )
                                else:
                                    return yf.download(
                                        tickers=symbol,
                                        period=period,
                                        interval=interval,
                                        progress=False,
                                        show_errors=False
                                    )
                            
                            df = await loop.run_in_executor(None, download_data)
                            
                            if not df.empty:
                                # Convert multi-index to single index if needed
                                if isinstance(df.columns, pd.MultiIndex):
                                    df.columns = df.columns.droplevel(1)
                                df.reset_index(inplace=True)
                                logger.info("Alternative download method succeeded")
                                break
                        except Exception as e2:
                            logger.warning(f"Alternative download method also failed: {e2}")
                    
                    if attempt < max_retries - 1:
                        logger.warning(f"Attempt {attempt + 1}/{max_retries} failed for {symbol}, retrying in {retry_delay}s...")
                        await asyncio.sleep(retry_delay)
                    
                except Exception as e:
                    logger.warning(f"Attempt {attempt + 1}/{max_retries} error for {symbol}: {str(e)}")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(retry_delay)
                    else:
                        # Last attempt failed, log detailed error
                        logger.error(f"All {max_retries} attempts failed for {symbol}")
                        logger.error(f"Error details: {type(e).__name__}: {str(e)}")
                        raise
            
            if df.empty:
                logger.error(f"No data received for {symbol} after {max_retries} attempts")
                logger.error(f"This could be due to: rate limiting, invalid symbol, or Yahoo Finance API issues")
                return pd.DataFrame()

            # Standardize column names
            df.columns = [col.lower() for col in df.columns]
            df.reset_index(inplace=True)

            # If 4h timeframe requested, resample from 1h data
            if timeframe == "4h":
                logger.info(f"Resampling 1h data to 4h for {symbol}")
                # Find the datetime column
                date_col = None
                for col in ['datetime', 'date', 'Datetime', 'Date']:
                    if col in df.columns:
                        date_col = col
                        break

                if date_col:
                    df[date_col] = pd.to_datetime(df[date_col])
                    df.set_index(date_col, inplace=True)

                    # Resample to 4-hour bars
                    df = df.resample('4H').agg({
                        'open': 'first',
                        'high': 'max',
                        'low': 'min',
                        'close': 'last',
                        'volume': 'sum'
                    }).dropna()

                    df.reset_index(inplace=True)
                    logger.info(f"Resampled to {len(df)} 4h bars")

            # Ensure required columns exist
            required_cols = ['open', 'high', 'low', 'close', 'volume']
            for col in required_cols:
                if col not in df.columns:
                    logger.error(f"Missing required column: {col}")
                    return pd.DataFrame()

            # Cache the data
            self.cache[cache_key] = df
            self.cache_expiry[cache_key] = datetime.now() + self.cache_duration

            logger.info(f"Successfully fetched {len(df)} bars for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Error fetching market data for {symbol}: {e}")
            return pd.DataFrame()
    
    async def generate_signal(
        self,
        symbol: str,
        strategy_name: str,
        timeframe: str = "1h"
    ) -> Optional[str]:
        """
        Generate trading signal for a symbol using a strategy.
        
        Args:
            symbol: Stock symbol
            strategy_name: Name of the strategy to use
            timeframe: Timeframe for analysis
            
        Returns:
            Optional[str]: 'BUY', 'SELL', or 'HOLD' signal
        """
        try:
            # Get strategy configuration
            result = await self.db_session.execute(
                select(StrategyConfig).where(
                    StrategyConfig.name == strategy_name,
                    StrategyConfig.active == True
                )
            )
            strategy_config = result.scalar_one_or_none()
            
            if not strategy_config:
                logger.warning(f"Strategy {strategy_name} not found or inactive")
                return None
            
            # Fetch market data
            df = await self.get_market_data(symbol, timeframe)
            if df.empty:
                logger.warning(f"No market data available for {symbol}")
                return None
            
            # Load and execute strategy
            strategy_class = self._load_strategy_class(strategy_name)
            if not strategy_class:
                logger.error(f"Could not load strategy class for {strategy_name}")
                return None
            
            strategy = strategy_class(strategy_config.parameters)
            
            # Calculate indicators
            df = strategy.calculate_indicators(df)
            
            # Generate signal
            signal = strategy.generate_signal(df)
            
            # Store signal in database
            await self._store_signal(
                symbol=symbol,
                signal_type=signal,
                timeframe=timeframe,
                strategy_name=strategy_name,
                indicator_values=self._extract_indicator_values(df),
                price=self._extract_price_data(df)
            )
            
            logger.info(f"Generated {signal} signal for {symbol} using {strategy_name}")
            return signal
            
        except Exception as e:
            logger.error(f"Error generating signal for {symbol}: {e}", exc_info=True)
            return None
    
    def _load_strategy_class(self, strategy_name: str):
        """
        Dynamically load strategy class.
        
        Args:
            strategy_name: Name of the strategy
            
        Returns:
            Strategy class or None
        """
        try:
            # Try to import from strategies module
            import importlib
            
            # Map strategy names to their module paths
            strategy_map = {
                'Simple_Moving_Average_Crossover': 'strategies.simple_moving_average_crossover',
                'VuManChuCipher_B': 'strategies.vumanchucipher_b',
            }
            
            # Get module path
            module_path = strategy_map.get(strategy_name)
            if not module_path:
                # Try default mapping
                module_path = f"strategies.{strategy_name.lower()}"
            
            module = importlib.import_module(module_path)
            
            # Get the strategy class (assumes class name matches strategy name)
            strategy_class = getattr(module, strategy_name, None)
            return strategy_class
            
        except Exception as e:
            logger.error(f"Error loading strategy {strategy_name}: {e}")
            return None
    
    async def _store_signal(
        self,
        symbol: str,
        signal_type: str,
        timeframe: str,
        strategy_name: str,
        indicator_values: Dict[str, float],
        price: Dict[str, float]
    ):
        """Store generated signal in database."""
        try:
            signal = Signal(
                symbol=symbol,
                signal_type=signal_type,
                timeframe=timeframe,
                strategy_name=strategy_name,
                indicator_values=indicator_values,
                price=price,
                timestamp=datetime.utcnow()
            )
            
            self.db_session.add(signal)
            await self.db_session.commit()
            
        except Exception as e:
            logger.error(f"Error storing signal: {e}")
            await self.db_session.rollback()
    
    def _extract_indicator_values(self, df: pd.DataFrame) -> Dict[str, float]:
        """Extract indicator values from dataframe."""
        if df.empty:
            return {}
        
        last_row = df.iloc[-1]
        indicator_values = {}
        
        # Extract all non-OHLCV columns as indicators
        exclude_cols = ['date', 'datetime', 'open', 'high', 'low', 'close', 'volume', 'dividends', 'stock splits']
        for col in df.columns:
            if col.lower() not in exclude_cols:
                value = last_row[col]
                if pd.notna(value):
                    indicator_values[col] = float(value)
        
        return indicator_values
    
    def _extract_price_data(self, df: pd.DataFrame) -> Dict[str, float]:
        """Extract current price data from dataframe."""
        if df.empty:
            return {}
        
        last_row = df.iloc[-1]
        return {
            'open': float(last_row['open']),
            'high': float(last_row['high']),
            'low': float(last_row['low']),
            'close': float(last_row['close']),
            'volume': float(last_row['volume'])
        }
    
    async def get_recent_signals(
        self,
        symbol: Optional[str] = None,
        limit: int = 50
    ) -> List[Signal]:
        """
        Get recent signals from database.
        
        Args:
            symbol: Optional symbol filter
            limit: Maximum number of signals to return
            
        Returns:
            List[Signal]: Recent signals
        """
        try:
            query = select(Signal).order_by(desc(Signal.timestamp)).limit(limit)
            
            if symbol:
                query = query.where(Signal.symbol == symbol)
            
            result = await self.db_session.execute(query)
            signals = result.scalars().all()
            
            return list(signals)
            
        except Exception as e:
            logger.error(f"Error fetching recent signals: {e}")
            return []

