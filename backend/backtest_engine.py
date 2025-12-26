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
    
    async def run_backtest(
        self,
        symbol: str,
        strategy_name: str,
        start_date: datetime,
        end_date: datetime,
        initial_balance: float = 100000.0,
        timeframe: str = "1h",
        parameters: Dict[str, Any] = None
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
            parameters: Strategy parameters
            
        Returns:
            Dict: Backtest results with metrics
        """
        logger.info(f"Starting backtest: {strategy_name} on {symbol}")
        logger.info(f"Period: {start_date} to {end_date}")
        
        try:
            # Fetch historical data
            period_days = (end_date - start_date).days
            period_str = f"{period_days}d" if period_days < 365 else f"{period_days//365}y"
            
            df = await self.signal_engine.get_market_data(
                symbol,
                timeframe=timeframe,
                period=period_str
            )
            
            if df.empty:
                logger.error(f"No historical data available for {symbol}")
                return {}
            
            # Filter by date range
            if 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'])
                df = df[(df['date'] >= start_date) & (df['date'] <= end_date)]
            elif 'datetime' in df.columns:
                df['datetime'] = pd.to_datetime(df['datetime'])
                df = df[(df['datetime'] >= start_date) & (df['datetime'] <= end_date)]
            
            if df.empty:
                logger.error("No data in specified date range")
                return {}
            
            # Load strategy
            strategy_class = self.signal_engine._load_strategy_class(strategy_name)
            if not strategy_class:
                logger.error(f"Could not load strategy {strategy_name}")
                return {}
            
            strategy = strategy_class(parameters or {})
            
            # Calculate indicators
            df = strategy.calculate_indicators(df)
            
            # Run simulation
            results = self._simulate_trading(
                df,
                strategy,
                initial_balance,
                symbol
            )
            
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
                'equity_curve': results['equity_curve']
            }
            
        except Exception as e:
            logger.error(f"Error running backtest: {e}", exc_info=True)
            return {}
    
    def _simulate_trading(
        self,
        df: pd.DataFrame,
        strategy: Any,
        initial_balance: float,
        symbol: str
    ) -> Dict[str, Any]:
        """
        Simulate trading on historical data.
        
        Args:
            df: Historical price data with indicators
            strategy: Strategy instance
            initial_balance: Starting capital
            symbol: Stock symbol
            
        Returns:
            Dict: Simulation results
        """
        balance = initial_balance
        position = None
        trades = []
        equity_curve = []
        
        for i in range(len(df)):
            # Get data up to current point
            current_df = df.iloc[:i+1].copy()
            
            # Generate signal
            signal = strategy.generate_signal(current_df)
            
            current_price = float(current_df.iloc[-1]['close'])
            current_date = current_df.iloc[-1].get('date', current_df.iloc[-1].get('datetime', i))
            
            # Simulate options pricing (simplified)
            # In reality, you'd need historical options data
            options_multiplier = 0.1  # Simplified: option costs 10% of stock price
            option_price = current_price * options_multiplier
            
            # Process signal
            if signal == 'BUY' and position is None:
                # Calculate position size (10% of balance)
                position_value = balance * 0.1
                num_contracts = int(position_value / (option_price * 100))
                
                if num_contracts > 0:
                    cost = num_contracts * option_price * 100
                    balance -= cost
                    
                    position = {
                        'entry_price': option_price,
                        'entry_date': current_date,
                        'num_contracts': num_contracts,
                        'stock_price_at_entry': current_price
                    }
                    
                    trades.append({
                        'date': str(current_date),
                        'action': 'BUY',
                        'price': option_price,
                        'stock_price': current_price,
                        'quantity': num_contracts,
                        'balance': balance
                    })
            
            elif signal == 'SELL' and position is not None:
                # Exit position
                exit_price = option_price
                proceeds = position['num_contracts'] * exit_price * 100
                balance += proceeds
                
                # Calculate P&L
                cost = position['num_contracts'] * position['entry_price'] * 100
                pnl = proceeds - cost
                pnl_pct = (pnl / cost) * 100 if cost > 0 else 0
                
                trades.append({
                    'date': str(current_date),
                    'action': 'SELL',
                    'price': exit_price,
                    'stock_price': current_price,
                    'quantity': position['num_contracts'],
                    'balance': balance,
                    'pnl': pnl,
                    'pnl_pct': pnl_pct
                })
                
                position = None
            
            # Calculate current equity
            current_equity = balance
            if position is not None:
                # Mark to market
                current_option_value = position['num_contracts'] * option_price * 100
                current_equity += current_option_value
            
            equity_curve.append({
                'date': str(current_date),
                'equity': current_equity
            })
        
        # Close any open position at end
        if position is not None:
            final_price = float(df.iloc[-1]['close']) * options_multiplier
            proceeds = position['num_contracts'] * final_price * 100
            balance += proceeds
            
            cost = position['num_contracts'] * position['entry_price'] * 100
            pnl = proceeds - cost
            
            trades.append({
                'date': str(df.iloc[-1].get('date', df.iloc[-1].get('datetime', len(df)-1))),
                'action': 'SELL',
                'price': final_price,
                'stock_price': float(df.iloc[-1]['close']),
                'quantity': position['num_contracts'],
                'balance': balance,
                'pnl': pnl,
                'pnl_pct': (pnl / cost) * 100 if cost > 0 else 0
            })
        
        return {
            'trades': trades,
            'equity_curve': equity_curve,
            'final_balance': balance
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
        
        # Total return
        total_return = ((final_balance - initial_balance) / initial_balance) * 100
        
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
            'final_balance': final_balance,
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


