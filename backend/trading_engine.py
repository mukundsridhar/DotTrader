"""
Main trading engine that orchestrates signal generation, contract selection, and order execution.

Runs scheduled checks for signals and executes trades based on strategy outputs.
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, and_

from backend.models import Trade, Position, Signal, StrategyConfig
from backend.signal_engine import SignalEngine
from backend.options_selector import OptionsSelector
from backend.webull_client import WebullClient
from backend.notification_service import NotificationService
from backend.utils.logger import get_logger
from backend.utils.market_hours import is_market_open
from backend.config import settings

logger = get_logger(__name__)


class TradingEngine:
    """Main trading engine for automated options trading."""
    
    def __init__(self, db_session: AsyncSession):
        """
        Initialize trading engine.
        
        Args:
            db_session: Database session
        """
        self.db_session = db_session
        self.running = False
        self.paper_trading = settings.trading_mode == "paper"
        
        # Initialize components
        self.webull_client = WebullClient(paper_trading=self.paper_trading)
        self.signal_engine = SignalEngine(db_session)
        self.options_selector = OptionsSelector(self.webull_client)
        self.notification_service = NotificationService()
        
        # Trading constraints
        self.max_positions = settings.max_positions
        self.cooldown_minutes = settings.cooldown_period_minutes
        self.last_trade_times = {}
    
    async def start(self):
        """Start the trading engine."""
        if self.running:
            logger.warning("Trading engine is already running")
            return
        
        logger.info("Starting trading engine...")
        self.running = True
        
        # Authenticate with Webull
        if not self.paper_trading:
            authenticated = await self.webull_client.login()
            if not authenticated:
                logger.error("Failed to authenticate with Webull. Stopping engine.")
                self.running = False
                return
        
        # Send startup notification
        await self.notification_service.send_system_notification(
            "Trading Engine Started",
            f"Mode: {settings.trading_mode.upper()}"
        )
        
        logger.info("Trading engine started successfully")
    
    async def stop(self):
        """Stop the trading engine."""
        if not self.running:
            logger.warning("Trading engine is not running")
            return
        
        logger.info("Stopping trading engine...")
        self.running = False
        
        # Send shutdown notification
        await self.notification_service.send_system_notification(
            "Trading Engine Stopped",
            "Trading engine has been shut down"
        )
        
        logger.info("Trading engine stopped")
    
    async def run_trading_cycle(self, symbols: List[str], strategy_name: str):
        """
        Run one trading cycle - check signals and execute trades.
        
        Args:
            symbols: List of symbols to monitor
            strategy_name: Name of strategy to use
        """
        if not self.running:
            logger.warning("Trading engine is not running")
            return
        
        # Check if market is open
        if not is_market_open():
            logger.info("Market is closed - skipping trading cycle")
            return
        
        logger.info(f"Running trading cycle for {len(symbols)} symbols")
        
        for symbol in symbols:
            try:
                await self._process_symbol(symbol, strategy_name)
            except Exception as e:
                logger.error(f"Error processing {symbol}: {e}", exc_info=True)
                await self.notification_service.send_error_notification(
                    "Symbol Processing Error",
                    str(e),
                    {'symbol': symbol, 'strategy': strategy_name}
                )
        
        # Update positions with current prices
        await self._update_positions()
    
    async def _process_symbol(self, symbol: str, strategy_name: str):
        """
        Process a single symbol - generate signal and execute trade if needed.
        
        Args:
            symbol: Stock symbol
            strategy_name: Strategy name
        """
        logger.debug(f"Processing {symbol}...")
        
        # Check cooldown period
        if not self._check_cooldown(symbol):
            logger.debug(f"Symbol {symbol} is in cooldown period")
            return
        
        # Generate signal
        signal = await self.signal_engine.generate_signal(
            symbol,
            strategy_name,
            timeframe="1h"
        )
        
        if not signal or signal == 'HOLD':
            logger.debug(f"No actionable signal for {symbol}")
            return
        
        logger.info(f"Signal for {symbol}: {signal}")
        
        # Send signal notification
        recent_signals = await self.signal_engine.get_recent_signals(symbol, limit=1)
        if recent_signals:
            await self.notification_service.send_signal_notification(
                symbol,
                signal,
                strategy_name,
                recent_signals[0].indicator_values or {}
            )
        
        # Execute trade based on signal
        if signal == 'BUY':
            await self._execute_buy(symbol, strategy_name)
        elif signal == 'SELL':
            await self._execute_sell(symbol, strategy_name)
    
    async def _execute_buy(self, symbol: str, strategy_name: str):
        """
        Execute buy trade for a symbol.
        
        Args:
            symbol: Stock symbol
            strategy_name: Strategy name
        """
        try:
            # Check position limits
            current_positions = await self._get_open_positions()
            if len(current_positions) >= self.max_positions:
                logger.warning(f"Maximum positions ({self.max_positions}) reached. Skipping buy for {symbol}")
                return
            
            # Get current price
            df = await self.signal_engine.get_market_data(symbol, timeframe="1h", period="1d")
            if df.empty:
                logger.error(f"No market data for {symbol}")
                return
            
            current_price = float(df.iloc[-1]['close'])
            
            # Select options contract
            contract = await self.options_selector.select_contract(
                symbol,
                'BUY',
                current_price
            )
            
            if not contract:
                logger.warning(f"No suitable options contract found for {symbol}")
                return
            
            # Calculate position size
            account_balance = await self.webull_client.get_account_balance()
            if account_balance < settings.min_account_balance:
                logger.warning(f"Account balance (${account_balance:.2f}) below minimum (${settings.min_account_balance:.2f})")
                return
            
            contract_price = contract.get('ask', 0)
            quantity = self.options_selector.calculate_position_size(
                account_balance,
                contract_price
            )
            
            if quantity == 0:
                logger.warning(f"Calculated position size is 0 for {symbol}")
                return
            
            logger.info(f"Executing BUY: {quantity} contracts of {symbol}")
            
            # Place order
            order_id = await self.webull_client.place_order(
                symbol,
                contract,
                quantity,
                'BUY'
            )
            
            if not order_id:
                logger.error(f"Failed to place buy order for {symbol}")
                await self.notification_service.send_trade_notification(
                    symbol, 'BUY', contract, quantity, contract_price, success=False
                )
                return
            
            # Record trade
            await self._record_trade(
                symbol=symbol,
                action='BUY',
                contract=contract,
                quantity=quantity,
                price=contract_price,
                strategy_name=strategy_name,
                order_id=order_id
            )
            
            # Create position
            await self._create_position(
                symbol=symbol,
                contract=contract,
                quantity=quantity,
                entry_price=contract_price,
                strategy_name=strategy_name
            )
            
            # Update cooldown
            self.last_trade_times[symbol] = datetime.now()
            
            # Send notification
            await self.notification_service.send_trade_notification(
                symbol, 'BUY', contract, quantity, contract_price, success=True
            )
            
            logger.info(f"Buy order executed successfully for {symbol}")
            
        except Exception as e:
            logger.error(f"Error executing buy for {symbol}: {e}", exc_info=True)
            await self.notification_service.send_error_notification(
                "Buy Execution Error",
                str(e),
                {'symbol': symbol}
            )
    
    async def _execute_sell(self, symbol: str, strategy_name: str):
        """
        Execute sell trade for a symbol.
        
        Args:
            symbol: Stock symbol
            strategy_name: Strategy name
        """
        try:
            # Find open position
            result = await self.db_session.execute(
                select(Position).where(
                    and_(
                        Position.symbol == symbol,
                        Position.is_paper == self.paper_trading
                    )
                )
            )
            position = result.scalar_one_or_none()
            
            if not position:
                logger.warning(f"No open position found for {symbol}")
                return
            
            contract = position.contract
            quantity = position.quantity
            entry_price = position.entry_price
            
            # Get current contract price
            contract_price = contract.get('bid', entry_price)
            
            logger.info(f"Executing SELL: {quantity} contracts of {symbol}")
            
            # Place order
            order_id = await self.webull_client.place_order(
                symbol,
                contract,
                quantity,
                'SELL'
            )
            
            if not order_id:
                logger.error(f"Failed to place sell order for {symbol}")
                await self.notification_service.send_trade_notification(
                    symbol, 'SELL', contract, quantity, contract_price, success=False
                )
                return
            
            # Calculate P&L
            pnl = (contract_price - entry_price) * quantity * 100
            
            # Record trade
            await self._record_trade(
                symbol=symbol,
                action='SELL',
                contract=contract,
                quantity=quantity,
                price=contract_price,
                strategy_name=strategy_name,
                order_id=order_id,
                pnl=pnl
            )
            
            # Remove position
            await self.db_session.delete(position)
            await self.db_session.commit()
            
            # Update cooldown
            self.last_trade_times[symbol] = datetime.now()
            
            # Send notification
            await self.notification_service.send_trade_notification(
                symbol, 'SELL', contract, quantity, contract_price, success=True
            )
            
            logger.info(f"Sell order executed successfully for {symbol}. P&L: ${pnl:.2f}")
            
        except Exception as e:
            logger.error(f"Error executing sell for {symbol}: {e}", exc_info=True)
            await self.notification_service.send_error_notification(
                "Sell Execution Error",
                str(e),
                {'symbol': symbol}
            )
    
    def _check_cooldown(self, symbol: str) -> bool:
        """
        Check if symbol is in cooldown period.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            bool: True if cooldown period has passed
        """
        if symbol not in self.last_trade_times:
            return True
        
        last_trade = self.last_trade_times[symbol]
        cooldown_end = last_trade + timedelta(minutes=self.cooldown_minutes)
        
        return datetime.now() >= cooldown_end
    
    async def _get_open_positions(self) -> List[Position]:
        """Get all open positions."""
        result = await self.db_session.execute(
            select(Position).where(Position.is_paper == self.paper_trading)
        )
        return list(result.scalars().all())
    
    async def _record_trade(
        self,
        symbol: str,
        action: str,
        contract: Dict[str, Any],
        quantity: int,
        price: float,
        strategy_name: str,
        order_id: str,
        pnl: float = 0.0
    ):
        """Record trade in database."""
        trade = Trade(
            symbol=symbol,
            action=action,
            contract_details=contract,
            quantity=quantity,
            entry_price=price if action == 'BUY' else None,
            exit_price=price if action == 'SELL' else None,
            pnl=pnl,
            strategy_name=strategy_name,
            order_id=order_id,
            timestamp=datetime.utcnow()
        )
        
        self.db_session.add(trade)
        await self.db_session.commit()
    
    async def _create_position(
        self,
        symbol: str,
        contract: Dict[str, Any],
        quantity: int,
        entry_price: float,
        strategy_name: str
    ):
        """Create position record in database."""
        position = Position(
            symbol=symbol,
            contract=contract,
            quantity=quantity,
            entry_price=entry_price,
            current_price=entry_price,
            unrealized_pnl=0.0,
            strategy_name=strategy_name,
            is_paper=self.paper_trading
        )
        
        self.db_session.add(position)
        await self.db_session.commit()
    
    async def _update_positions(self):
        """Update current prices for all open positions."""
        positions = await self._get_open_positions()
        
        for position in positions:
            try:
                # Get current market data
                df = await self.signal_engine.get_market_data(
                    position.symbol,
                    timeframe="1h",
                    period="1d"
                )
                
                if not df.empty:
                    # Estimate current options price (simplified)
                    # In real implementation, fetch actual options price
                    current_stock_price = float(df.iloc[-1]['close'])
                    if position.entry_price and position.entry_price > 0:
                        price_change_pct = (current_stock_price - position.entry_price) / position.entry_price
                        estimated_option_price = position.entry_price * (1 + price_change_pct * 2)  # Options have higher sensitivity
                    else:
                        estimated_option_price = current_stock_price * 0.1  # Fallback estimation
                    
                    position.current_price = estimated_option_price
                    position.unrealized_pnl = (estimated_option_price - position.entry_price) * position.quantity * 100
                    
                    await self.db_session.commit()
                    
            except Exception as e:
                logger.error(f"Error updating position for {position.symbol}: {e}")


