"""
Main trading engine that orchestrates signal generation, contract selection, and order execution.

Runs scheduled checks for signals and executes trades based on strategy outputs.
WITH SCALE-IN, STOP-LOSS, AND TAKE-PROFIT SUPPORT.
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, and_

from backend.models import Trade, Position, Signal, StrategyConfig, SymbolConfig, GlobalConfig
from backend.signal_engine import SignalEngine
from backend.options_selector import OptionsSelector
from backend.webull_client import WebullClient
from backend.notification_service import NotificationService
from backend.utils.logger import get_logger
from backend.utils.market_hours import is_market_open
from backend.config import settings

logger = get_logger(__name__)


class TradingEngine:
    """Main trading engine for automated options trading with advanced features."""

    def __init__(self, db_session: AsyncSession):
        """
        Initialize trading engine.

        Args:
            db_session: Database session
        """
        self.db_session = db_session
        self.running = False

        # Initialize components
        # Note: paper_trading mode will be determined from database config
        self.webull_client = None  # Will be initialized in start()
        self.signal_engine = SignalEngine(db_session)
        self.options_selector = None  # Will be initialized in start()
        self.notification_service = NotificationService()

        # Trading state
        self.last_trade_times = {}

    async def _get_global_config(self) -> GlobalConfig:
        """
        Get global configuration from database.

        Returns fresh config on each call - no caching.
        Falls back to creating default config if none exists.
        """
        result = await self.db_session.execute(select(GlobalConfig).limit(1))
        config = result.scalar_one_or_none()

        if not config:
            # Create default config from settings
            config = GlobalConfig(
                trading_mode=settings.trading_mode,
                default_timeframe=settings.default_timeframe,
                check_interval_seconds=settings.check_interval_seconds,
                max_positions=settings.max_positions,
                max_position_size_percent=settings.max_position_size_percent,
                min_account_balance=settings.min_account_balance,
                cooldown_period_minutes=settings.cooldown_period_minutes,
                scale_in_aggression=settings.scale_in_aggression,
                stop_loss_pct=settings.stop_loss_pct,
                take_profit_pct=settings.take_profit_pct,
                options_expiry_days=settings.options_expiry_days,
                min_open_interest=settings.min_open_interest,
                max_bid_ask_spread_percent=settings.max_bid_ask_spread_percent
            )
            self.db_session.add(config)
            await self.db_session.commit()
            await self.db_session.refresh(config)

        return config

    async def start(self):
        """Start the trading engine."""
        if self.running:
            logger.warning("Trading engine is already running")
            return

        # Get config from database
        global_config = await self._get_global_config()
        paper_trading = global_config.trading_mode == "paper"

        logger.info("Starting trading engine...")
        logger.info(f"Mode: {global_config.trading_mode}")
        logger.info(f"Advanced settings: Scale-in {global_config.scale_in_aggression}%, Stop-loss {global_config.stop_loss_pct}%, Take-profit {global_config.take_profit_pct}%")

        # Initialize Webull client with current mode
        self.webull_client = WebullClient(paper_trading=paper_trading)
        self.options_selector = OptionsSelector(self.webull_client)

        self.running = True

        # Authenticate with Webull
        if not paper_trading:
            authenticated = await self.webull_client.login()
            if not authenticated:
                logger.error("Failed to authenticate with Webull. Stopping engine.")
                self.running = False
                return

        # Send startup notification
        await self.notification_service.send_system_notification(
            "Trading Engine Started",
            f"Mode: {global_config.trading_mode.upper()}\nScale-in: {global_config.scale_in_aggression}%\nStop-loss: {global_config.stop_loss_pct}%\nTake-profit: {global_config.take_profit_pct}%"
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

        # Update positions with current prices and check stop-loss/take-profit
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
        if not await self._check_cooldown(symbol):
            logger.debug(f"Symbol {symbol} is in cooldown period")
            return

        # Get symbol-specific configuration
        symbol_config = await self._get_symbol_config(symbol)
        params = await self._get_trading_params(symbol_config)

        # Generate signal
        signal = await self.signal_engine.generate_signal(
            symbol,
            strategy_name,
            timeframe=params['timeframe']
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
            await self._execute_buy(symbol, strategy_name, recent_signals[0].indicator_values if recent_signals else {}, params)
        elif signal == 'SELL':
            # Only process SELL signals if take_profit is disabled
            # When take_profit is enabled, we ignore VMC sell signals
            if params['take_profit_pct'] == 0:
                await self._execute_sell(symbol, strategy_name, signal_triggered=False)

    async def _execute_buy(self, symbol: str, strategy_name: str, indicator_values: Dict[str, Any], params: Dict[str, float]):
        """
        Execute buy trade for a symbol with scale-in support.

        Args:
            symbol: Stock symbol
            strategy_name: Strategy name
            indicator_values: Current indicator values (for entry_wt2)
            params: Trading parameters (scale_in_aggression, stop_loss_pct, take_profit_pct, max_position_size_pct)
        """
        try:
            # Check if we already have a position for this symbol
            result = await self.db_session.execute(
                select(Position).where(
                    and_(
                        Position.symbol == symbol,
                        Position.is_paper == self.paper_trading
                    )
                )
            )
            existing_position = result.scalar_one_or_none()

            # Get current price
            df = await self.signal_engine.get_market_data(symbol, timeframe="1h", period="1d")
            if df.empty:
                logger.error(f"No market data for {symbol}")
                return

            current_stock_price = float(df.iloc[-1]['close'])

            # Get account balance
            account_balance = await self.webull_client.get_account_balance()
            if account_balance < settings.min_account_balance:
                logger.warning(f"Account balance (${account_balance:.2f}) below minimum (${settings.min_account_balance:.2f})")
                return

            # Calculate maximum position value allowed (use symbol-specific max_position_size_pct)
            max_position_value = account_balance * (params['max_position_size_pct'] / 100.0)

            # If position exists, check capacity for scale-in
            if existing_position:
                logger.info(f"Existing position found for {symbol}. Checking scale-in capacity...")

                # Calculate current position cost
                current_cost = existing_position.total_cost

                # Calculate remaining capacity
                remaining_capacity = max_position_value - current_cost

                if remaining_capacity <= 0:
                    logger.info(f"Position for {symbol} is already at maximum capacity. Skipping buy.")
                    return

                # Calculate this buy size based on symbol-specific scale-in aggression
                buy_size_pct = params['scale_in_aggression'] / 100.0
                this_buy_value = max_position_value * buy_size_pct

                # Don't exceed remaining capacity
                this_buy_value = min(this_buy_value, remaining_capacity)

                logger.info(f"Scaling into {symbol}: ${this_buy_value:.2f} (of ${remaining_capacity:.2f} remaining) [Aggression: {params['scale_in_aggression']}%]")

            else:
                # New position - check position limits
                current_positions = await self._get_open_positions()
                if len(current_positions) >= self.max_positions:
                    logger.warning(f"Maximum positions ({self.max_positions}) reached. Skipping buy for {symbol}")
                    return

                # Calculate initial buy size based on symbol-specific scale-in aggression
                buy_size_pct = params['scale_in_aggression'] / 100.0
                this_buy_value = max_position_value * buy_size_pct

                logger.info(f"Opening new position for {symbol}: ${this_buy_value:.2f} ({buy_size_pct*100:.0f}% of max ${max_position_value:.2f}) [Aggression: {params['scale_in_aggression']}%]")

            # Select options contract
            contract = await self.options_selector.select_contract(
                symbol,
                'BUY',
                current_stock_price
            )

            if not contract:
                logger.warning(f"No suitable options contract found for {symbol}")
                return

            contract_price = contract.get('ask', 0)

            # Calculate quantity based on this buy value
            quantity = int(this_buy_value / (contract_price * 100))

            if quantity == 0:
                logger.warning(f"Calculated position size is 0 for {symbol}")
                return

            logger.info(f"Executing BUY: {quantity} contracts of {symbol} at ${contract_price:.2f}")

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

            # Calculate cost of this buy
            buy_cost = quantity * contract_price * 100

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

            # Update or create position
            if existing_position:
                # Scale in - add to existing position
                await self._add_to_position(
                    position=existing_position,
                    quantity=quantity,
                    price=contract_price,
                    stock_price=current_stock_price,
                    wt2=indicator_values.get('wt2', 0.0) if indicator_values else 0.0
                )
                logger.info(f"Scaled into {symbol}. Total contracts: {existing_position.quantity + quantity}, Avg price: ${(existing_position.total_cost + buy_cost) / ((existing_position.quantity + quantity) * 100):.2f}")
            else:
                # Create new position
                await self._create_position(
                    symbol=symbol,
                    contract=contract,
                    quantity=quantity,
                    entry_price=contract_price,
                    stock_price=current_stock_price,
                    strategy_name=strategy_name,
                    wt2=indicator_values.get('wt2', 0.0) if indicator_values else 0.0
                )
                logger.info(f"Opened new position for {symbol}")

            # Update cooldown
            self.last_trade_times[symbol] = datetime.now()

            # Send notification
            await self.notification_service.send_trade_notification(
                symbol, 'BUY', contract, quantity, contract_price, success=True
            )

        except Exception as e:
            logger.error(f"Error executing buy for {symbol}: {e}", exc_info=True)
            await self.notification_service.send_error_notification(
                "Buy Execution Error",
                str(e),
                {'symbol': symbol}
            )

    async def _add_to_position(
        self,
        position: Position,
        quantity: int,
        price: float,
        stock_price: float,
        wt2: float
    ):
        """
        Add to an existing position (scale-in).

        Args:
            position: Existing position
            quantity: Number of contracts to add
            price: Option price
            stock_price: Current stock price
            wt2: Current WT2 value
        """
        # Add entry to entries list
        entries = position.entries or []
        entries.append({
            'quantity': quantity,
            'price': price,
            'stock_price': stock_price,
            'wt2': wt2,
            'timestamp': datetime.now().isoformat()
        })

        # Update position totals
        new_total_cost = position.total_cost + (quantity * price * 100)
        new_quantity = position.quantity + quantity
        new_avg_price = new_total_cost / (new_quantity * 100)

        position.entries = entries
        position.quantity = new_quantity
        position.entry_price = new_avg_price
        position.total_cost = new_total_cost
        position.last_updated = datetime.now()

        await self.db_session.commit()

    async def _execute_sell(self, symbol: str, strategy_name: str, signal_triggered: bool = False,
                           triggered_by: str = "SIGNAL"):
        """
        Execute sell trade for a symbol.

        Args:
            symbol: Stock symbol
            strategy_name: Strategy name
            signal_triggered: Whether this is from an automatic trigger (stop-loss/take-profit)
            triggered_by: What triggered the sell ("SIGNAL", "STOP_LOSS", "TAKE_PROFIT")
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

            logger.info(f"Executing SELL ({triggered_by}): {quantity} contracts of {symbol}")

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
            proceeds = quantity * contract_price * 100
            pnl = proceeds - position.total_cost
            pnl_pct = (pnl / position.total_cost) * 100 if position.total_cost > 0 else 0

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

            logger.info(f"Sell order executed successfully for {symbol}. P&L: ${pnl:.2f} ({pnl_pct:.1f}%) - Triggered by: {triggered_by}")

        except Exception as e:
            logger.error(f"Error executing sell for {symbol}: {e}", exc_info=True)
            await self.notification_service.send_error_notification(
                "Sell Execution Error",
                str(e),
                {'symbol': symbol}
            )

    async def _check_cooldown(self, symbol: str) -> bool:
        """
        Check if symbol is in cooldown period.

        Args:
            symbol: Stock symbol

        Returns:
            bool: True if cooldown period has passed
        """
        if symbol not in self.last_trade_times:
            return True

        global_config = await self._get_global_config()
        last_trade = self.last_trade_times[symbol]
        cooldown_end = last_trade + timedelta(minutes=global_config.cooldown_period_minutes)

        return datetime.now() >= cooldown_end

    async def _get_symbol_config(self, symbol: str) -> Optional[SymbolConfig]:
        """
        Get symbol-specific configuration from database.

        Args:
            symbol: Stock symbol

        Returns:
            SymbolConfig or None if no custom config exists
        """
        result = await self.db_session.execute(
            select(SymbolConfig).where(SymbolConfig.symbol == symbol.upper())
        )
        return result.scalar_one_or_none()

    async def _get_trading_params(self, symbol_config: Optional[SymbolConfig]) -> Dict[str, float]:
        """
        Get trading parameters for a symbol, using symbol-specific config or global defaults.

        Args:
            symbol_config: Symbol-specific configuration (or None for global)

        Returns:
            Dictionary with trading parameters
        """
        if symbol_config and symbol_config.is_active:
            return {
                'timeframe': symbol_config.timeframe,
                'scale_in_aggression': symbol_config.scale_in_aggression,
                'stop_loss_pct': symbol_config.stop_loss_pct,
                'take_profit_pct': symbol_config.take_profit_pct,
                'max_position_size_pct': symbol_config.max_position_size_pct
            }
        else:
            # Fall back to global config from database
            global_config = await self._get_global_config()
            return {
                'timeframe': global_config.default_timeframe,
                'scale_in_aggression': global_config.scale_in_aggression,
                'stop_loss_pct': global_config.stop_loss_pct,
                'take_profit_pct': global_config.take_profit_pct,
                'max_position_size_pct': global_config.max_position_size_percent
            }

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
        stock_price: float,
        strategy_name: str,
        wt2: float
    ):
        """Create position record in database."""
        # Create entries list with first entry
        entries = [{
            'quantity': quantity,
            'price': entry_price,
            'stock_price': stock_price,
            'wt2': wt2,
            'timestamp': datetime.now().isoformat()
        }]

        position = Position(
            symbol=symbol,
            contract=contract,
            quantity=quantity,
            entry_price=entry_price,
            current_price=entry_price,
            unrealized_pnl=0.0,
            strategy_name=strategy_name,
            is_paper=self.paper_trading,
            entries=entries,
            total_cost=quantity * entry_price * 100,
            entry_wt2=wt2
        )

        self.db_session.add(position)
        await self.db_session.commit()

    async def _update_positions(self):
        """
        Update current prices for all open positions and check for stop-loss/take-profit triggers.
        Uses per-symbol configurations with fallback to global settings.
        """
        positions = await self._get_open_positions()

        for position in positions:
            try:
                # Get symbol-specific configuration
                symbol_config = await self._get_symbol_config(position.symbol)
                params = await self._get_trading_params(symbol_config)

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
                        price_change_pct = (current_stock_price - position.entries[0]['stock_price']) / position.entries[0]['stock_price']
                        estimated_option_price = position.entry_price * (1 + price_change_pct * 2)  # Options have higher sensitivity
                    else:
                        estimated_option_price = current_stock_price * 0.1  # Fallback estimation

                    position.current_price = estimated_option_price

                    # Calculate current value and P&L
                    current_value = position.quantity * estimated_option_price * 100
                    unrealized_pnl = current_value - position.total_cost
                    pnl_pct = (unrealized_pnl / position.total_cost) * 100 if position.total_cost > 0 else 0

                    position.unrealized_pnl = unrealized_pnl

                    # Check stop-loss trigger (use symbol-specific setting)
                    if params['stop_loss_pct'] > 0 and pnl_pct <= -params['stop_loss_pct']:
                        logger.warning(f"STOP-LOSS TRIGGERED for {position.symbol}: {pnl_pct:.1f}% <= -{params['stop_loss_pct']:.0f}%")
                        await self._execute_sell(position.symbol, position.strategy_name, signal_triggered=True, triggered_by="STOP_LOSS")
                        continue  # Position was sold, skip further checks

                    # Check take-profit trigger (use symbol-specific setting)
                    if params['take_profit_pct'] > 0 and pnl_pct >= params['take_profit_pct']:
                        logger.info(f"TAKE-PROFIT TRIGGERED for {position.symbol}: {pnl_pct:.1f}% >= +{params['take_profit_pct']:.0f}%")
                        await self._execute_sell(position.symbol, position.strategy_name, signal_triggered=True, triggered_by="TAKE_PROFIT")
                        continue  # Position was sold, skip further checks

                    await self.db_session.commit()

            except Exception as e:
                logger.error(f"Error updating position for {position.symbol}: {e}")
