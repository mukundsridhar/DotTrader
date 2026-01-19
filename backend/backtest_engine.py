"""
Backtesting engine for testing trading strategies on historical data.

Simulates options trading with historical price data and calculates performance metrics.
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import pandas as pd
import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import BacktestResult
from backend.signal_engine import SignalEngine
from backend.utils.logger import get_logger
from backend.options_pricing import BlackScholesOptionsPricer, get_atm_strike, get_days_to_expiration

logger = get_logger(__name__)


class BacktestEngine:
    """Engine for backtesting trading strategies."""
    
    def __init__(self, db_session: AsyncSession):
        """
        Initialize backtest engine.

        Args:
            db_session: Database session
        """
        self.db_session = db_session
        self.signal_engine = SignalEngine(db_session)
        self.options_pricer = BlackScholesOptionsPricer(risk_free_rate=0.045)  # 4.5% for 2024-2025
    
    async def run_backtest(
        self,
        symbol: str,
        strategy_name: str,
        start_date: datetime,
        end_date: datetime,
        initial_balance: float = 100000.0,
        timeframe: str = "1h",
        parameters: Dict[str, Any] = None,
        options_dte: int = 365,  # Days to expiration for options (default 1 year)
        max_position_size_pct: float = 10.0,  # Maximum position size as % of balance
        scale_in_aggression: float = 25.0,  # Scale-in aggression: 5% (least) to 100% (most)
        stop_loss_pct: float = 0.0,  # Stop-loss percentage (0 = disabled, e.g., 20 = exit at -20%)
        take_profit_pct: float = 0.0  # Take-profit percentage (0 = disabled, e.g., 50 = exit at +50%)
    ) -> Dict[str, Any]:
        """
        Run backtest for a strategy.

        Args:
            symbol: Stock symbol to backtest
            strategy_name: Name of strategy
            start_date: Start date for backtest
            end_date: End date for backtest
            initial_balance: Starting capital
            timeframe: Data timeframe
            options_dte: Days to expiration for options contracts (default 365 for 1-year LEAPS)
            max_position_size_pct: Maximum position size as % of balance (default 10%)
            scale_in_aggression: Percentage of max position per buy (5-100%, default 25%)
            parameters: Strategy parameters

        Returns:
            Dict: Backtest results with metrics
        """
        logger.info(f"Starting backtest: {strategy_name} on {symbol}")
        logger.info(f"Period: {start_date} to {end_date}")
        
        try:
            # Fetch historical data using start/end dates (more reliable than period)
            # Add a small buffer to ensure we get enough data
            from datetime import timedelta
            fetch_start = start_date - timedelta(days=5)  # Small buffer before start
            fetch_end = end_date + timedelta(days=1)  # Small buffer after end
            
            df = await self.signal_engine.get_market_data(
                symbol,
                timeframe=timeframe,
                period=None,  # Don't use period when we have dates
                start_date=fetch_start,
                end_date=fetch_end
            )
            
            if df.empty:
                logger.error(f"No historical data available for {symbol}")
                raise ValueError(f"No historical data available for symbol {symbol}. Please verify the symbol is correct.")
            
            logger.info(f"Fetched {len(df)} data points for {symbol}")
            logger.info(f"DataFrame columns: {df.columns.tolist()}")
            logger.info(f"DataFrame index type: {type(df.index).__name__}")
            if len(df) > 0:
                logger.info(f"First index value: {df.index[0]} (type: {type(df.index[0]).__name__})")

            # Filter by date range and set date as index
            # signal_engine.py lowercases all columns and does reset_index which creates a date column
            # For daily data, yfinance uses 'Date' -> becomes 'date' after lowercase
            # For hourly/intraday data, yfinance uses 'Datetime' -> becomes 'datetime' after lowercase
            # After reset_index, these become columns
            date_col = None

            # Check all possible date column names (lowercase first since signal_engine lowercases)
            possible_date_cols = ['datetime', 'date', 'Datetime', 'Date', 'index', 'Index']
            for col_name in possible_date_cols:
                if col_name in df.columns:
                    date_col = col_name
                    logger.info(f"Found date column: '{date_col}'")
                    break

            if date_col:
                # Convert to datetime and remove timezone for comparison
                df[date_col] = pd.to_datetime(df[date_col])
                if df[date_col].dt.tz is not None:
                    df[date_col] = df[date_col].dt.tz_localize(None)
                    logger.info(f"Removed timezone from '{date_col}' column")

                # Filter by date range
                df = df[(df[date_col] >= start_date) & (df[date_col] <= end_date)]

                # Set date as index for proper date handling
                df.set_index(date_col, inplace=True)
                logger.info(f"Set '{date_col}' as index, new index type: {type(df.index).__name__}")
            else:
                # No date column found - check if index is already a DatetimeIndex
                if isinstance(df.index, pd.DatetimeIndex):
                    logger.info("Index is already a DatetimeIndex")
                    # Remove timezone if present
                    if df.index.tz is not None:
                        df.index = df.index.tz_localize(None)
                        logger.info("Removed timezone from DatetimeIndex")
                    # Filter by date range
                    df = df[(df.index >= start_date) & (df.index <= end_date)]
                else:
                    # Try to convert the index to datetime
                    logger.warning(f"No date column found, index type: {type(df.index).__name__}")
                    logger.warning(f"Available columns: {df.columns.tolist()}")
                    try:
                        # Check if we can parse the index as dates
                        test_idx = pd.to_datetime(df.index)
                        # Verify it's not all epoch dates (which would be Jan 1, 1970)
                        if test_idx[0].year > 1971:
                            df.index = test_idx
                            if df.index.tz is not None:
                                df.index = df.index.tz_localize(None)
                            df = df[(df.index >= start_date) & (df.index <= end_date)]
                            logger.info(f"Converted index to DatetimeIndex")
                        else:
                            logger.error("Index appears to be epoch dates, data may be corrupted")
                    except Exception as e:
                        logger.error(f"Could not convert index to datetime: {e}")

            if df.empty:
                logger.error(f"No data in specified date range: {start_date} to {end_date}")
                raise ValueError(f"No data available for the date range {start_date.date()} to {end_date.date()}. Try a different date range.")

            logger.info(f"After date filtering: {len(df)} data points remain")
            logger.info(f"DataFrame index type: {type(df.index).__name__}")
            if len(df) > 0:
                first_idx = df.index[0]
                logger.info(f"First index value: {first_idx} (type: {type(first_idx).__name__})")

                # Validate that the index is a proper DatetimeIndex
                if not isinstance(df.index, pd.DatetimeIndex):
                    # Try to convert it
                    try:
                        df.index = pd.to_datetime(df.index)
                        logger.info(f"Converted index to DatetimeIndex: {type(df.index).__name__}")
                    except Exception as e:
                        logger.error(f"Failed to convert index to DatetimeIndex: {e}")
                        raise ValueError(f"Could not process dates in the market data. Error: {e}")

                # Check for epoch dates (year < 1980)
                if isinstance(df.index[0], pd.Timestamp) and df.index[0].year < 1980:
                    logger.error(f"Index contains epoch dates: {df.index[0]}")
                    raise ValueError("Market data contains invalid dates (epoch dates). Please try a different timeframe or date range.")

            # Fetch hourly data for exit checking if take-profit is enabled
            hourly_df = None
            if take_profit_pct > 0:
                logger.info(f"Take-profit enabled ({take_profit_pct}%), fetching hourly data for exit resolution...")
                try:
                    hourly_df = await self.signal_engine.get_market_data(
                        symbol,
                        timeframe="1h",
                        period=None,
                        start_date=fetch_start,
                        end_date=fetch_end
                    )

                    if not hourly_df.empty:
                        # Process hourly data similar to daily
                        hourly_date_col = None
                        for col_name in ['datetime', 'date', 'Datetime', 'Date', 'index', 'Index']:
                            if col_name in hourly_df.columns:
                                hourly_date_col = col_name
                                break

                        if hourly_date_col:
                            hourly_df[hourly_date_col] = pd.to_datetime(hourly_df[hourly_date_col])
                            if hourly_df[hourly_date_col].dt.tz is not None:
                                hourly_df[hourly_date_col] = hourly_df[hourly_date_col].dt.tz_localize(None)
                            hourly_df = hourly_df[(hourly_df[hourly_date_col] >= start_date) & (hourly_df[hourly_date_col] <= end_date)]
                            hourly_df.set_index(hourly_date_col, inplace=True)
                        elif isinstance(hourly_df.index, pd.DatetimeIndex):
                            if hourly_df.index.tz is not None:
                                hourly_df.index = hourly_df.index.tz_localize(None)
                            hourly_df = hourly_df[(hourly_df.index >= start_date) & (hourly_df.index <= end_date)]

                        logger.info(f"Fetched {len(hourly_df)} hourly data points for exit resolution")
                    else:
                        logger.warning("Could not fetch hourly data, falling back to daily resolution for exits")
                except Exception as e:
                    logger.warning(f"Error fetching hourly data: {e}. Falling back to daily resolution for exits")
                    hourly_df = None

            # Load strategy
            strategy_class = self.signal_engine._load_strategy_class(strategy_name)
            if not strategy_class:
                logger.error(f"Could not load strategy {strategy_name}")
                raise ValueError(f"Strategy '{strategy_name}' not found. Available strategies should be in the strategies/ folder.")
            
            logger.info(f"Loaded strategy: {strategy_name}")
            strategy = strategy_class(parameters or {})
            
            # Calculate indicators
            logger.info("Calculating indicators...")
            df = strategy.calculate_indicators(df)
            
            if df.empty:
                logger.error("DataFrame is empty after calculating indicators")
                raise ValueError("Failed to calculate indicators. The strategy may be incompatible with the data.")
            
            # Run simulation
            logger.info(f"Running trading simulation with {options_dte} DTE options, {max_position_size_pct}% max position size, {scale_in_aggression}% scale-in aggression...")
            results = self._simulate_trading(
                df,
                strategy,
                initial_balance,
                symbol,
                options_dte,
                max_position_size_pct,
                scale_in_aggression,
                stop_loss_pct,
                take_profit_pct,
                hourly_df
            )
            
            logger.info(f"Simulation complete. Generated {len(results['trades'])} trades")
            
            # Calculate metrics
            metrics = self._calculate_metrics(results, initial_balance)
            
            # Store results
            await self._store_backtest_result(
                strategy_name=strategy_name,
                symbol=symbol,
                start_date=start_date,
                end_date=end_date,
                timeframe=timeframe,
                metrics=metrics,
                trades=results['trades'],
                equity_curve=results['equity_curve'],
                parameters=parameters or {}
            )
            
            logger.info(f"Backtest completed. Total return: {metrics['total_return']:.2f}%")

            return {
                'metrics': metrics,
                'trades': results['trades'],
                'equity_curve': results['equity_curve'],
                'warnings': {
                    'skipped_buys_count': results.get('skipped_buys_count', 0),
                    'skipped_buys_sample': results.get('skipped_buys_sample', [])
                }
            }
            
        except Exception as e:
            logger.error(f"Error running backtest: {e}", exc_info=True)
            # Re-raise the exception so it can be handled by the router
            raise
    
    def _simulate_trading(
        self,
        df: pd.DataFrame,
        strategy: Any,
        initial_balance: float,
        symbol: str,
        options_dte: int = 365,
        max_position_size_pct: float = 10.0,
        scale_in_aggression: float = 25.0,
        stop_loss_pct: float = 0.0,
        take_profit_pct: float = 0.0,
        hourly_df: Optional[pd.DataFrame] = None
    ) -> Dict[str, Any]:
        """
        Simulate trading on historical data with scale-in capability, stop-loss, and take-profit.

        Args:
            df: Historical price data with indicators
            strategy: Strategy instance
            initial_balance: Starting capital
            symbol: Stock symbol
            options_dte: Days to expiration for options
            max_position_size_pct: Maximum position size as % of balance
            scale_in_aggression: Percentage of max position per buy (5-100%)
            hourly_df: Optional hourly data for higher-resolution exit checks (used when take-profit is enabled)

        Returns:
            Dict: Simulation results
        """
        balance = initial_balance
        position = None  # Will track accumulated position with multiple entries
        trades = []
        equity_curve = []

        # Track skipped buy signals due to insufficient capital
        skipped_buys = []

        # Track pricing sources for Alpaca vs Black-Scholes
        alpaca_pricing_count = 0
        black_scholes_pricing_count = 0
        black_scholes_dates_sample = []  # Keep sample of dates where BS was used

        # Note: We intentionally do NOT use hourly volatility for option pricing.
        # Hourly volatility with short windows produces unstable estimates that
        # can cause impossible scenarios (option gaining value when stock drops).
        # Instead, we use the daily volatility consistently for both entry and exit pricing.

        # Calculate historical volatility for the entire period (daily data)
        historical_volatility = self.options_pricer.calculate_historical_volatility(
            df['close'], window=30
        )

        # Debug: Count signals generated
        signal_counts = {'BUY': 0, 'SELL': 0, 'HOLD': 0}

        for i in range(len(df)):
            # Get data up to current point
            current_df = df.iloc[:i+1].copy()

            # Generate signal
            signal = strategy.generate_signal(current_df)
            signal_counts[signal] += 1

            # Debug logging for non-HOLD signals
            if signal != 'HOLD':
                current = current_df.iloc[-1]
                logger.info(f"Signal {signal} at index {i}: wt1={current.get('wt1', 'N/A'):.2f}, wt2={current.get('wt2', 'N/A'):.2f}, "
                           f"wt_cross={current.get('wt_cross', False)}, wt_cross_up={current.get('wt_cross_up', False)}, "
                           f"wt_cross_down={current.get('wt_cross_down', False)}, wt_oversold={current.get('wt_oversold', False)}, "
                           f"wt_overbought={current.get('wt_overbought', False)}")

            current_price = float(current_df.iloc[-1]['close'])

            # Get the actual date from the index
            # The DataFrame from yfinance has a DatetimeIndex after our preprocessing
            # Access by index position directly from the original df
            actual_index_value = df.index[i]

            if isinstance(actual_index_value, pd.Timestamp):
                # Convert to datetime, removing timezone if present
                if actual_index_value.tz is not None:
                    current_date = actual_index_value.tz_localize(None).to_pydatetime()
                else:
                    current_date = actual_index_value.to_pydatetime()
            elif isinstance(actual_index_value, datetime):
                # Already a datetime
                current_date = actual_index_value
            else:
                # If not a Timestamp or datetime, try to parse it
                try:
                    ts = pd.to_datetime(actual_index_value)
                    # Check if the result is a valid date (not epoch)
                    if ts.year < 1980:
                        logger.error(f"Invalid date at index {i}: {ts} (appears to be epoch date)")
                        # Skip this iteration
                        continue
                    # Remove timezone if present
                    if hasattr(ts, 'tz') and ts.tz is not None:
                        ts = ts.tz_localize(None)
                    current_date = ts.to_pydatetime() if hasattr(ts, 'to_pydatetime') else ts
                except Exception as e:
                    logger.error(f"Could not parse date at index {i}: {actual_index_value}, error: {e}")
                    # Skip this iteration as we can't determine the date
                    continue
            
            # Black-Scholes options pricing
            # Get current volatility
            current_volatility = historical_volatility.iloc[i] if i < len(historical_volatility) else 0.3

            # Determine option parameters
            # For new positions: use configured DTE (days to expiration)
            # For existing positions: track remaining DTE
            if position is None:
                # Setting up for potential new position
                strike_price = get_atm_strike(current_price, strike_interval=5.0)
                expiry_date, days_to_expiry = get_days_to_expiration(
                    pd.Timestamp(current_date) if not isinstance(current_date, pd.Timestamp) else current_date,
                    target_days=options_dte
                )
            else:
                # Use existing position parameters
                strike_price = position['strike_price']
                # Calculate remaining days to expiration
                current_ts = pd.Timestamp(current_date) if not isinstance(current_date, pd.Timestamp) else current_date
                expiry_ts = position['expiry_date']
                days_to_expiry_raw = (expiry_ts - current_ts).days
                days_to_expiry = max(days_to_expiry_raw, 1)  # At least 1 day for pricing

                # Check if option has expired
                if days_to_expiry_raw <= 0:
                    # Option expired - calculate intrinsic value
                    # For CALL options: intrinsic value = max(Stock Price - Strike Price, 0)
                    # For PUT options: intrinsic value = max(Strike Price - Stock Price, 0)
                    if position['option_type'] == 'CALL':
                        intrinsic_value = max(current_price - position['strike_price'], 0)
                    else:  # PUT
                        intrinsic_value = max(position['strike_price'] - current_price, 0)

                    # Calculate proceeds from intrinsic value
                    # Each contract controls 100 shares
                    final_option_value = intrinsic_value
                    proceeds = position['num_contracts'] * intrinsic_value * 100
                    balance += proceeds

                    # Determine if expired ITM or OTM
                    expired_status = "ITM" if intrinsic_value > 0 else "OTM"

                    logger.warning(f"Option EXPIRED {expired_status} at index {i}: Expiry {expiry_ts.date()}, Current {current_ts.date()}, Strike ${position['strike_price']:.2f}, Stock ${current_price:.2f}, Intrinsic Value ${intrinsic_value:.2f}")

                    # Format dates for trade record
                    if hasattr(current_date, 'isoformat'):
                        exit_date_str = current_date.isoformat()
                    else:
                        exit_date_str = str(current_date)

                    entry_date_obj = position['first_entry_date']
                    if hasattr(entry_date_obj, 'isoformat'):
                        entry_date_str = entry_date_obj.isoformat()
                    else:
                        entry_date_str = str(entry_date_obj)

                    expiry_str = expiry_ts.isoformat() if hasattr(expiry_ts, 'isoformat') else str(expiry_ts)

                    # Get first entry details and calculate average entry price
                    first_entry = position['entries'][0] if position['entries'] else {}
                    first_stock_price = first_entry.get('stock_price', 0)
                    cost = position['total_cost']
                    avg_entry_price = cost / (position['num_contracts'] * 100) if position['num_contracts'] > 0 else 0

                    # Calculate P&L
                    pnl = proceeds - cost
                    pnl_pct = (pnl / cost * 100) if cost > 0 else -100.0

                    logger.info(f"EXPIRED {expired_status} position closed - P&L: ${pnl:.2f} ({pnl_pct:.1f}%), {position['num_contracts']} contracts @ ${intrinsic_value:.2f} intrinsic")

                    trades.append({
                        'date': exit_date_str,
                        'action': 'SELL',
                        'signal_type': f'EXPIRED_{expired_status}',
                        'stock_price': current_price,
                        'option_type': position['option_type'],
                        'strike_price': position['strike_price'],
                        'option_price': final_option_value,  # Intrinsic value at expiry
                        'quantity': position['num_contracts'],
                        'total_proceeds': proceeds,
                        'balance': balance,
                        'entry_date': entry_date_str,
                        'entry_stock_price': first_stock_price,
                        'entry_option_price': avg_entry_price,
                        'entry_cost': cost,
                        'pnl': pnl,
                        'pnl_pct': pnl_pct,
                        'days_to_expiry': 0,
                        'expiry_date': expiry_str,
                        'implied_volatility': current_volatility,
                        'num_entries': len(position['entries']),
                        'avg_entry_price': avg_entry_price,
                        'pricing_source': 'intrinsic'  # Expired options use intrinsic value
                    })

                    position = None
                    continue  # Skip to next iteration

            # Determine option type based on signal
            # BUY signal = bullish = buy CALL options
            option_type = 'CALL' if signal == 'BUY' or position else None

            # Calculate option price using Alpaca historical data with Black-Scholes fallback
            pricing_source = 'black_scholes'
            if option_type:
                # Get expiry date for Alpaca lookup
                current_expiry_date = position['expiry_date'] if position else expiry_date

                option_price, pricing_source = self.options_pricer.get_option_price_with_fallback(
                    stock_price=current_price,
                    strike_price=strike_price,
                    days_to_expiration=days_to_expiry,
                    volatility=current_volatility,
                    option_type=option_type,
                    underlying=symbol,
                    expiry_date=current_expiry_date,
                    as_of_date=current_date
                )

                # Track pricing source
                if pricing_source == 'alpaca':
                    alpaca_pricing_count += 1
                else:
                    black_scholes_pricing_count += 1
                    # Keep sample of dates where Black-Scholes was used
                    if len(black_scholes_dates_sample) < 5:
                        date_str = current_date.isoformat() if hasattr(current_date, 'isoformat') else str(current_date)
                        black_scholes_dates_sample.append(date_str[:10])  # Just date part
            else:
                option_price = 0

            # Process BUY signal - with scale-in logic
            if signal == 'BUY':
                # Calculate maximum position value allowed
                max_position_value = balance * (max_position_size_pct / 100.0)

                # Calculate current position cost (if any)
                # Use the actual cost paid, not current market value
                current_position_cost = 0
                if position is not None:
                    # Use total cost paid for all entries so far
                    current_position_cost = position['total_cost']

                # Calculate remaining capacity for this position
                remaining_capacity = max_position_value - current_position_cost

                if remaining_capacity > 0:
                    # Calculate size of this buy based on scale-in aggression
                    # Aggression determines what % of MAX position to buy each time
                    buy_size_pct = scale_in_aggression / 100.0  # 0.2 to 1.0
                    this_buy_value = max_position_value * buy_size_pct

                    # Don't exceed remaining capacity
                    this_buy_value = min(this_buy_value, remaining_capacity)

                    # Calculate number of contracts for this buy
                    num_contracts = int(this_buy_value / (option_price * 100))

                    if num_contracts > 0:
                        cost = num_contracts * option_price * 100
                        balance -= cost

                        # Store WT2 value at first entry for profit target tracking
                        entry_wt2 = float(current_df.iloc[-1]['wt2']) if 'wt2' in current_df.columns else None

                        if position is None:
                            # First entry - create new position
                            position = {
                                'entries': [],  # Track all entries
                                'num_contracts': num_contracts,
                                'total_cost': cost,
                                'option_type': 'CALL',
                                'strike_price': strike_price,
                                'entry_wt2': entry_wt2,
                                'expiry_date': expiry_date,
                                'first_entry_date': current_date
                            }
                        else:
                            # Scaling in - add to existing position
                            position['num_contracts'] += num_contracts
                            position['total_cost'] += cost

                        # Record this entry
                        position['entries'].append({
                            'date': current_date,
                            'stock_price': current_price,
                            'option_price': option_price,
                            'num_contracts': num_contracts,
                            'cost': cost,
                            'volatility': current_volatility,
                            'pricing_source': pricing_source
                        })

                        # Calculate average entry price
                        avg_entry_price = position['total_cost'] / (position['num_contracts'] * 100)

                        # Format dates
                        if hasattr(current_date, 'isoformat'):
                            date_str = current_date.isoformat()
                        else:
                            date_str = str(current_date)

                        if hasattr(expiry_date, 'isoformat'):
                            expiry_str = expiry_date.isoformat()
                        elif hasattr(expiry_date, 'strftime'):
                            expiry_str = expiry_date.strftime('%Y-%m-%d')
                        else:
                            expiry_str = str(expiry_date)

                        is_scale_in = len(position['entries']) > 1

                        logger.info(f"{'SCALE-IN' if is_scale_in else 'INITIAL'} BUY - "
                                   f"Stock: ${current_price:.2f}, Strike: ${strike_price:.2f}, "
                                   f"Option: ${option_price:.2f}, DTE: {days_to_expiry}, "
                                   f"Contracts: +{num_contracts} (Total: {position['num_contracts']}), "
                                   f"Avg Entry: ${avg_entry_price:.2f}")

                        trades.append({
                            'date': date_str,
                            'action': 'BUY',
                            'signal_type': 'SCALE_IN' if is_scale_in else 'INITIAL_BUY',
                            'stock_price': current_price,
                            'option_type': 'CALL',
                            'strike_price': strike_price,
                            'option_price': option_price,
                            'quantity': num_contracts,
                            'total_cost': cost,
                            'balance': balance,
                            'days_to_expiry': days_to_expiry,
                            'expiry_date': expiry_str,
                            'implied_volatility': current_volatility,
                            'cumulative_contracts': position['num_contracts'],
                            'avg_entry_price': avg_entry_price,
                            'entry_number': len(position['entries']),
                            'pricing_source': pricing_source
                        })
                    else:
                        # Buy signal but insufficient capital to buy even 1 contract
                        logger.warning(f"SKIPPED BUY at index {i}: Insufficient capital. "
                                      f"Option price: ${option_price:.2f}, "
                                      f"Available: ${this_buy_value:.2f}, "
                                      f"Needed for 1 contract: ${option_price * 100:.2f}")
                        skipped_buys.append({
                            'stock_price': current_price,
                            'option_price': option_price,
                            'max_position_value': max_position_value,
                            'this_buy_value': this_buy_value,
                            'required_for_one_contract': option_price * 100
                        })

            # Modified SELL logic: allow SELL if crossdown occurs and WT2 moved +30 from entry
            # even if absolute WT2 value is below +10
            modified_sell_signal = False
            if position is not None and signal == 'HOLD' and 'wt2' in current_df.columns and position.get('entry_wt2') is not None:
                current = current_df.iloc[-1]
                # Check if this is a crossdown (wt1 crosses below wt2)
                if current.get('wt_cross_down', False):
                    current_wt2 = float(current['wt2'])
                    wt2_change = current_wt2 - position['entry_wt2']
                    # If WT2 moved +30 from entry, allow sell even if below +10 absolute
                    if wt2_change >= 30:
                        modified_sell_signal = True
                        logger.info(f"Modified SELL at index {i}: WT2 crossdown at {current_wt2:.2f} (moved +{wt2_change:.2f} from entry {position['entry_wt2']:.2f})")

            # Stop-loss and take-profit check with hourly resolution
            stop_loss_triggered = False
            take_profit_triggered = False
            hourly_exit_price = None
            hourly_exit_date = None
            hourly_exit_stock_price = None
            hourly_days_to_expiry = None
            hourly_exit_pricing_source = None  # Track actual pricing source for exits

            if position is not None:
                cost = position['total_cost']

                # If take-profit is enabled and hourly data is available, check hourly bars for exits
                if take_profit_pct > 0 and hourly_df is not None and not hourly_df.empty and i > 0:
                    # Get previous and current daily bar dates
                    prev_daily_date = df.index[i - 1]
                    curr_daily_date = df.index[i]

                    if isinstance(prev_daily_date, pd.Timestamp):
                        prev_daily_date = prev_daily_date.tz_localize(None) if prev_daily_date.tz else prev_daily_date
                    if isinstance(curr_daily_date, pd.Timestamp):
                        curr_daily_date = curr_daily_date.tz_localize(None) if curr_daily_date.tz else curr_daily_date

                    # IMPORTANT: Only look at hourly bars AFTER the position's entry date
                    # This prevents the bug where exit timestamps appear before entry dates
                    position_entry_date = position['first_entry_date']
                    if isinstance(position_entry_date, pd.Timestamp):
                        position_entry_ts = position_entry_date.tz_localize(None) if position_entry_date.tz else position_entry_date
                    else:
                        position_entry_ts = pd.Timestamp(position_entry_date)
                        if position_entry_ts.tz is not None:
                            position_entry_ts = position_entry_ts.tz_localize(None)

                    # Find hourly bars between previous daily bar and current daily bar,
                    # but ensure we don't look at bars before the position entry
                    # Use the later of (prev_daily_date, position_entry_date) as the start
                    start_date_for_hourly = max(prev_daily_date, position_entry_ts)
                    hourly_mask = (hourly_df.index > start_date_for_hourly) & (hourly_df.index <= curr_daily_date)
                    hourly_bars = hourly_df[hourly_mask]

                    # Check each hourly bar for exit triggers
                    for hourly_idx in range(len(hourly_bars)):
                        hourly_bar = hourly_bars.iloc[hourly_idx]
                        hourly_stock_price = float(hourly_bar['close'])
                        hourly_date_val = hourly_bars.index[hourly_idx]

                        # IMPORTANT: Use the DAILY volatility (current_volatility) for consistent pricing
                        # Using hourly volatility creates inconsistency between entry and exit pricing
                        # which can lead to impossible scenarios (option gaining value when stock drops)
                        hourly_vol = current_volatility

                        # Calculate remaining DTE for this hourly bar
                        hourly_ts = pd.Timestamp(hourly_date_val) if not isinstance(hourly_date_val, pd.Timestamp) else hourly_date_val
                        if hourly_ts.tz is not None:
                            hourly_ts = hourly_ts.tz_localize(None)
                        expiry_ts = position['expiry_date']
                        hourly_dte = max((expiry_ts - hourly_ts).days, 1)

                        # Calculate option price at this hourly bar
                        hourly_option_price = self.options_pricer.get_option_price(
                            stock_price=hourly_stock_price,
                            strike_price=position['strike_price'],
                            days_to_expiration=hourly_dte,
                            volatility=hourly_vol,
                            option_type=position['option_type']
                        )

                        # Calculate P&L at this hourly bar
                        hourly_value = position['num_contracts'] * hourly_option_price * 100
                        hourly_pnl_pct = ((hourly_value - cost) / cost) * 100 if cost > 0 else 0

                        # Check take-profit trigger
                        if hourly_pnl_pct >= take_profit_pct:
                            take_profit_triggered = True
                            hourly_exit_date = hourly_date_val
                            hourly_exit_stock_price = hourly_stock_price
                            hourly_days_to_expiry = hourly_dte

                            # IMPORTANT: Use Alpaca daily close for the exit price, not Black-Scholes
                            # This ensures consistent pricing between entry (Alpaca) and exit (Alpaca)
                            exit_date_for_alpaca = hourly_ts.to_pydatetime() if hasattr(hourly_ts, 'to_pydatetime') else hourly_ts
                            alpaca_exit_price, alpaca_exit_source = self.options_pricer.get_option_price_with_fallback(
                                stock_price=hourly_stock_price,
                                strike_price=position['strike_price'],
                                days_to_expiration=hourly_dte,
                                volatility=hourly_vol,
                                option_type=position['option_type'],
                                underlying=symbol,
                                expiry_date=position['expiry_date'],
                                as_of_date=exit_date_for_alpaca
                            )
                            hourly_exit_price = alpaca_exit_price
                            hourly_exit_pricing_source = alpaca_exit_source

                            # Recalculate actual P&L with Alpaca price
                            actual_exit_value = position['num_contracts'] * hourly_exit_price * 100
                            actual_pnl_pct = ((actual_exit_value - cost) / cost) * 100 if cost > 0 else 0

                            logger.info(f"HOURLY TAKE-PROFIT TRIGGERED at {hourly_date_val}: "
                                       f"BS P&L {hourly_pnl_pct:.1f}% >= +{take_profit_pct:.0f}% threshold, "
                                       f"Exit price ${hourly_exit_price:.2f} ({alpaca_exit_source}), "
                                       f"Actual P&L {actual_pnl_pct:.1f}%")
                            break

                        # Check stop-loss trigger
                        if stop_loss_pct > 0 and hourly_pnl_pct <= -stop_loss_pct:
                            stop_loss_triggered = True
                            hourly_exit_date = hourly_date_val
                            hourly_exit_stock_price = hourly_stock_price
                            hourly_days_to_expiry = hourly_dte

                            # IMPORTANT: Use Alpaca daily close for the exit price
                            exit_date_for_alpaca = hourly_ts.to_pydatetime() if hasattr(hourly_ts, 'to_pydatetime') else hourly_ts
                            alpaca_exit_price, alpaca_exit_source = self.options_pricer.get_option_price_with_fallback(
                                stock_price=hourly_stock_price,
                                strike_price=position['strike_price'],
                                days_to_expiration=hourly_dte,
                                volatility=hourly_vol,
                                option_type=position['option_type'],
                                underlying=symbol,
                                expiry_date=position['expiry_date'],
                                as_of_date=exit_date_for_alpaca
                            )
                            hourly_exit_price = alpaca_exit_price
                            hourly_exit_pricing_source = alpaca_exit_source

                            # Recalculate actual P&L with Alpaca price
                            actual_exit_value = position['num_contracts'] * hourly_exit_price * 100
                            actual_pnl_pct = ((actual_exit_value - cost) / cost) * 100 if cost > 0 else 0

                            logger.info(f"HOURLY STOP-LOSS TRIGGERED at {hourly_date_val}: "
                                       f"BS P&L {hourly_pnl_pct:.1f}% <= -{stop_loss_pct:.0f}% threshold, "
                                       f"Exit price ${hourly_exit_price:.2f} ({alpaca_exit_source}), "
                                       f"Actual P&L {actual_pnl_pct:.1f}%")
                            break

                # If no hourly exit triggered, check at daily resolution (fallback)
                if not take_profit_triggered and not stop_loss_triggered:
                    current_value = position['num_contracts'] * option_price * 100
                    current_pnl_pct = ((current_value - cost) / cost) * 100 if cost > 0 else 0

                    # Check stop-loss
                    if stop_loss_pct > 0 and current_pnl_pct <= -stop_loss_pct:
                        stop_loss_triggered = True
                        logger.info(f"STOP-LOSS TRIGGERED at daily bar {i}: P&L {current_pnl_pct:.1f}% <= -{stop_loss_pct:.0f}% threshold")

                    # Check take-profit (only if take_profit_pct > 0 but no hourly data)
                    if take_profit_pct > 0 and current_pnl_pct >= take_profit_pct:
                        take_profit_triggered = True
                        logger.info(f"TAKE-PROFIT TRIGGERED at daily bar {i}: P&L {current_pnl_pct:.1f}% >= +{take_profit_pct:.0f}% threshold")

            # Exit position logic:
            # - If take_profit_pct is set: IGNORE VuManChu signals, only exit on take-profit or stop-loss
            # - If take_profit_pct is 0: use normal signals (SELL, modified_sell, stop_loss)
            should_exit = False
            if position is not None:
                if take_profit_pct > 0:
                    # Take-profit mode: only exit on profit target or stop-loss, ignore VMC signals
                    should_exit = take_profit_triggered or stop_loss_triggered
                else:
                    # Normal mode: exit on any sell signal or stop-loss
                    should_exit = signal == 'SELL' or modified_sell_signal or stop_loss_triggered

            if should_exit and position is not None:
                # Use hourly exit values if available, otherwise use daily
                if hourly_exit_price is not None:
                    exit_price = hourly_exit_price
                    exit_date_actual = hourly_exit_date
                    exit_stock_price = hourly_exit_stock_price
                    exit_days_to_expiry = hourly_days_to_expiry
                else:
                    exit_price = option_price
                    exit_date_actual = current_date
                    exit_stock_price = current_price
                    exit_days_to_expiry = days_to_expiry

                # Exit entire accumulated position
                proceeds = position['num_contracts'] * exit_price * 100
                balance += proceeds

                # Calculate P&L based on total cost of all entries
                cost = position['total_cost']
                pnl = proceeds - cost
                pnl_pct = (pnl / cost) * 100 if cost > 0 else 0

                # Calculate average entry price for logging
                avg_entry_price = cost / (position['num_contracts'] * 100) if position['num_contracts'] > 0 else 0

                # Format dates properly - use the actual exit date (could be hourly)
                if hasattr(exit_date_actual, 'isoformat'):
                    exit_date_str = exit_date_actual.isoformat()
                else:
                    exit_date_str = str(exit_date_actual)

                # Use first entry date
                entry_date_obj = position['first_entry_date']
                if hasattr(entry_date_obj, 'isoformat'):
                    entry_date_str = entry_date_obj.isoformat()
                else:
                    entry_date_str = str(entry_date_obj)

                # Format expiry date from position
                expiry_ts = position.get('expiry_date')
                if hasattr(expiry_ts, 'isoformat'):
                    expiry_str = expiry_ts.isoformat()
                elif hasattr(expiry_ts, 'strftime'):
                    expiry_str = expiry_ts.strftime('%Y-%m-%d')
                else:
                    expiry_str = str(expiry_ts) if expiry_ts else 'N/A'

                # Get first entry details
                first_entry = position['entries'][0] if position['entries'] else {}
                first_stock_price = first_entry.get('stock_price', 0)

                # Determine signal type for logging
                if take_profit_triggered:
                    signal_type_str = 'TAKE_PROFIT'
                elif stop_loss_triggered:
                    signal_type_str = 'STOP_LOSS'
                else:
                    signal_type_str = 'SELL'

                logger.info(f"{signal_type_str} trade - Stock: ${exit_stock_price:.2f}, Strike: ${position['strike_price']:.2f}, "
                           f"Option: ${exit_price:.2f} (avg entry: ${avg_entry_price:.2f}), "
                           f"Contracts: {position['num_contracts']} ({len(position['entries'])} entries), "
                           f"DTE: {exit_days_to_expiry}, Expiry: {expiry_str}, P&L: ${pnl:.2f} ({pnl_pct:.1f}%)")

                trades.append({
                    'date': exit_date_str,
                    'action': 'SELL',
                    'signal_type': signal_type_str,
                    'stock_price': exit_stock_price,
                    'option_type': position['option_type'],
                    'strike_price': position['strike_price'],
                    'option_price': exit_price,
                    'quantity': position['num_contracts'],
                    'total_proceeds': proceeds,
                    'balance': balance,
                    # Entry details for reference
                    'entry_date': entry_date_str,
                    'entry_stock_price': first_stock_price,
                    'entry_option_price': avg_entry_price,
                    'entry_cost': cost,
                    # P&L
                    'pnl': pnl,
                    'pnl_pct': pnl_pct,
                    'days_to_expiry': exit_days_to_expiry,
                    'expiry_date': expiry_str,
                    'implied_volatility': current_volatility,
                    'hourly_resolution': hourly_exit_price is not None,  # Flag to show if hourly resolution was used
                    # Scale-in details
                    'num_entries': len(position['entries']),
                    'avg_entry_price': avg_entry_price,
                    # Use the actual exit pricing source (hourly_exit_pricing_source for hourly exits, pricing_source for daily)
                    'pricing_source': hourly_exit_pricing_source if hourly_exit_pricing_source else pricing_source
                })

                position = None
            
            # Calculate current equity
            current_equity = balance
            if position is not None:
                # Mark to market
                current_option_value = position['num_contracts'] * option_price * 100
                current_equity += current_option_value

            # Format date for equity curve
            if hasattr(current_date, 'isoformat'):
                equity_date_str = current_date.isoformat()
            else:
                equity_date_str = str(current_date)

            equity_curve.append({
                'date': equity_date_str,
                'equity': current_equity
            })
        
        # Close any open position at end
        if position is not None:
            final_stock_price = float(df.iloc[-1]['close'])

            # Calculate final option price using Black-Scholes
            final_volatility = historical_volatility.iloc[-1] if len(historical_volatility) > 0 else 0.3

            # Get final date and calculate remaining DTE
            final_index_value = df.index[len(df) - 1]
            if isinstance(final_index_value, pd.Timestamp):
                final_date_ts = final_index_value.tz_localize(None) if final_index_value.tz is not None else final_index_value
            else:
                final_date_ts = pd.Timestamp(final_index_value)

            expiry_ts = position['expiry_date']
            final_days_to_expiry = max((expiry_ts - final_date_ts).days, 1)

            # Get final date for Alpaca lookup
            final_date_for_alpaca = final_date_ts.to_pydatetime() if hasattr(final_date_ts, 'to_pydatetime') else final_date_ts

            final_option_price, final_pricing_source = self.options_pricer.get_option_price_with_fallback(
                stock_price=final_stock_price,
                strike_price=position['strike_price'],
                days_to_expiration=final_days_to_expiry,
                volatility=final_volatility,
                option_type=position['option_type'],
                underlying=symbol,
                expiry_date=expiry_ts,
                as_of_date=final_date_for_alpaca
            )

            # Track final pricing source
            if final_pricing_source == 'alpaca':
                alpaca_pricing_count += 1
            else:
                black_scholes_pricing_count += 1

            proceeds = position['num_contracts'] * final_option_price * 100
            balance += proceeds

            # Use total_cost from all accumulated entries
            cost = position['total_cost']
            pnl = proceeds - cost

            # Get final date properly - use the same approach as in the loop
            final_index_value = df.index[len(df) - 1]

            if isinstance(final_index_value, pd.Timestamp):
                # Remove timezone if present
                final_date = final_index_value.tz_localize(None) if final_index_value.tz is not None else final_index_value
                final_date = final_date.to_pydatetime()
            else:
                try:
                    ts = pd.to_datetime(final_index_value)
                    ts = ts.tz_localize(None) if ts.tz is not None else ts
                    final_date = ts.to_pydatetime()
                except:
                    final_date = final_index_value

            # Format dates
            if hasattr(final_date, 'isoformat'):
                final_date_str = final_date.isoformat()
            else:
                final_date_str = str(final_date)

            # Use first entry date
            entry_date_obj = position['first_entry_date']
            if hasattr(entry_date_obj, 'isoformat'):
                entry_date_str = entry_date_obj.isoformat()
            else:
                entry_date_str = str(entry_date_obj)

            # Format expiry date from position
            expiry_ts = position.get('expiry_date')
            if hasattr(expiry_ts, 'isoformat'):
                expiry_str = expiry_ts.isoformat()
            elif hasattr(expiry_ts, 'strftime'):
                expiry_str = expiry_ts.strftime('%Y-%m-%d')
            else:
                expiry_str = str(expiry_ts) if expiry_ts else 'N/A'

            # Get first entry details and calculate average entry price
            first_entry = position['entries'][0] if position['entries'] else {}
            first_stock_price = first_entry.get('stock_price', 0)
            avg_entry_price = cost / (position['num_contracts'] * 100) if position['num_contracts'] > 0 else 0

            trades.append({
                'date': final_date_str,
                'action': 'SELL',
                'signal_type': 'CLOSE_EOD',  # End of data period
                'stock_price': final_stock_price,
                'option_type': position['option_type'],
                'strike_price': position['strike_price'],
                'option_price': final_option_price,
                'quantity': position['num_contracts'],
                'total_proceeds': proceeds,
                'balance': balance,
                # Entry details for reference
                'entry_date': entry_date_str,
                'entry_stock_price': first_stock_price,
                'entry_option_price': avg_entry_price,
                'entry_cost': cost,
                # P&L
                'pnl': pnl,
                'pnl_pct': (pnl / cost) * 100 if cost > 0 else 0,
                'days_to_expiry': final_days_to_expiry,
                'expiry_date': expiry_str,
                'implied_volatility': final_volatility,
                # Scale-in details
                'num_entries': len(position['entries']),
                'avg_entry_price': avg_entry_price,
                'pricing_source': final_pricing_source
            })
        
        # Debug logging
        logger.info(f"Signal generation summary: BUY={signal_counts['BUY']}, SELL={signal_counts['SELL']}, HOLD={signal_counts['HOLD']}")
        logger.info(f"Trades executed: {len(trades)}")

        # Log skipped buys
        if skipped_buys:
            logger.warning(f"IMPORTANT: {len(skipped_buys)} buy signals were skipped due to insufficient capital!")
            logger.warning(f"This typically happens when: (1) Account size is too small, (2) Max position size % is too low, or (3) Options are too expensive (high DTE/volatility)")
            if skipped_buys:
                example = skipped_buys[0]
                logger.warning(f"Example: Option price ${example['option_price']:.2f} required ${example['required_for_one_contract']:.2f} for 1 contract, but only ${example['this_buy_value']:.2f} was available")

        # Log pricing source summary
        logger.info(f"Pricing sources: Alpaca={alpaca_pricing_count}, Black-Scholes={black_scholes_pricing_count}")

        return {
            'trades': trades,
            'equity_curve': equity_curve,
            'final_balance': balance,
            'skipped_buys_count': len(skipped_buys),
            'skipped_buys_sample': skipped_buys[:3] if skipped_buys else [],  # Return first 3 examples
            'pricing_stats': {
                'alpaca_count': alpaca_pricing_count,
                'black_scholes_count': black_scholes_pricing_count,
                'black_scholes_dates_sample': black_scholes_dates_sample,
                'used_estimated_pricing': black_scholes_pricing_count > 0
            }
        }
    
    def _calculate_metrics(
        self,
        results: Dict[str, Any],
        initial_balance: float
    ) -> Dict[str, float]:
        """
        Calculate performance metrics.
        
        Args:
            results: Simulation results
            initial_balance: Starting capital
            
        Returns:
            Dict: Performance metrics
        """
        trades = results['trades']
        equity_curve = results['equity_curve']
        final_balance = results['final_balance']

        # Total return (based on entire account balance)
        total_return = ((final_balance - initial_balance) / initial_balance) * 100
        total_return_dollars = final_balance - initial_balance

        # Calculate capital efficiency return (return based on max capital deployed)
        # Track the maximum capital deployed at any point during the backtest
        max_capital_deployed = 0
        current_position_cost = 0

        for trade in trades:
            if trade['action'] == 'BUY':
                # Add this buy to current position cost
                current_position_cost += trade.get('total_cost', 0)
                # Track the max
                max_capital_deployed = max(max_capital_deployed, current_position_cost)
            elif trade['action'] == 'SELL':
                # Position closed, reset current cost
                current_position_cost = 0

        # Calculate return on capital employed (ROCE)
        capital_efficiency_return = ((total_return_dollars) / max_capital_deployed * 100) if max_capital_deployed > 0 else 0
        
        # Win rate
        winning_trades = [t for t in trades if t.get('pnl', 0) > 0]
        total_closed_trades = len([t for t in trades if t['action'] == 'SELL'])
        win_rate = (len(winning_trades) / total_closed_trades * 100) if total_closed_trades > 0 else 0
        
        # Average win/loss
        wins = [t['pnl'] for t in trades if t.get('pnl', 0) > 0]
        losses = [t['pnl'] for t in trades if t.get('pnl', 0) < 0]
        
        avg_win = np.mean(wins) if wins else 0
        avg_loss = np.mean(losses) if losses else 0
        
        # Profit factor
        total_wins = sum(wins) if wins else 0
        total_losses = abs(sum(losses)) if losses else 0
        profit_factor = total_wins / total_losses if total_losses > 0 else 0
        
        # Maximum drawdown
        equity_values = [e['equity'] for e in equity_curve]
        max_drawdown = self._calculate_max_drawdown(equity_values)
        
        # Sharpe ratio (simplified - assuming daily returns)
        if len(equity_values) > 1:
            returns = np.diff(equity_values) / np.array(equity_values[:-1])
            std_returns = np.std(returns)
            sharpe_ratio = (np.mean(returns) / std_returns) * np.sqrt(252) if len(returns) > 0 and std_returns > 0 else 0
        else:
            sharpe_ratio = 0
        
        return {
            'total_return': total_return,
            'total_return_dollars': total_return_dollars,
            'capital_efficiency_return': capital_efficiency_return,
            'max_capital_deployed': max_capital_deployed,
            'final_balance': final_balance,
            'initial_balance': initial_balance,
            'total_trades': total_closed_trades,
            'win_rate': win_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor,
            'max_drawdown': max_drawdown,
            'sharpe_ratio': sharpe_ratio
        }
    
    def _calculate_max_drawdown(self, equity_values: List[float]) -> float:
        """Calculate maximum drawdown percentage."""
        if not equity_values:
            return 0.0
        
        peak = equity_values[0]
        max_dd = 0.0
        
        for value in equity_values:
            if value > peak:
                peak = value
            dd = ((peak - value) / peak) * 100
            if dd > max_dd:
                max_dd = dd
        
        return max_dd
    
    async def _store_backtest_result(
        self,
        strategy_name: str,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        timeframe: str,
        metrics: Dict[str, float],
        trades: List[Dict],
        equity_curve: List[Dict],
        parameters: Dict[str, Any]
    ):
        """Store backtest results in database."""
        try:
            result = BacktestResult(
                strategy_name=strategy_name,
                symbol=symbol,
                start_date=start_date,
                end_date=end_date,
                timeframe=timeframe,
                metrics=metrics,
                trades=trades,
                equity_curve=equity_curve,
                parameters=parameters
            )
            
            self.db_session.add(result)
            await self.db_session.commit()
            
            logger.info("Backtest results stored in database")
            
        except Exception as e:
            logger.error(f"Error storing backtest results: {e}")
            await self.db_session.rollback()
    
    async def optimize_parameters(
        self,
        symbol: str,
        strategy_name: str,
        start_date: datetime,
        end_date: datetime,
        parameter_ranges: Dict[str, List[Any]]
    ) -> Dict[str, Any]:
        """
        Optimize strategy parameters using grid search.
        
        Args:
            symbol: Stock symbol
            strategy_name: Strategy name
            start_date: Start date
            end_date: End date
            parameter_ranges: Dict of parameter names to list of values to try
            
        Returns:
            Dict: Best parameters and results
        """
        logger.info(f"Starting parameter optimization for {strategy_name}")
        
        # Generate all parameter combinations
        import itertools
        keys = parameter_ranges.keys()
        values = parameter_ranges.values()
        combinations = [dict(zip(keys, v)) for v in itertools.product(*values)]
        
        logger.info(f"Testing {len(combinations)} parameter combinations")
        
        best_result = None
        best_params = None
        best_return = float('-inf')
        
        for i, params in enumerate(combinations):
            logger.info(f"Testing combination {i+1}/{len(combinations)}: {params}")
            
            result = await self.run_backtest(
                symbol=symbol,
                strategy_name=strategy_name,
                start_date=start_date,
                end_date=end_date,
                parameters=params
            )
            
            if result and 'metrics' in result:
                total_return = result['metrics'].get('total_return', float('-inf'))
                
                if total_return > best_return:
                    best_return = total_return
                    best_params = params
                    best_result = result
        
        logger.info(f"Optimization complete. Best return: {best_return:.2f}%")
        logger.info(f"Best parameters: {best_params}")
        
        return {
            'best_parameters': best_params,
            'best_return': best_return,
            'best_result': best_result
        }


