"""
Webull API client wrapper for trading operations.

Provides integration with Webull for placing trades, checking positions,
and retrieving account information. Supports both paper and live trading modes.
"""

import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import json
import yfinance as yf

from backend.utils.logger import get_logger
from backend.config import settings

logger = get_logger(__name__)


class WebullClient:
    """Wrapper for Webull API operations."""
    
    def __init__(self, paper_trading: bool = True):
        """
        Initialize Webull client.
        
        Args:
            paper_trading: If True, use paper trading mode
        """
        self.paper_trading = paper_trading
        self.wb = None
        self.authenticated = False
        self.paper_positions = []  # For paper trading simulation
        self.paper_balance = 100000.0  # Starting paper balance
        
        # Initialize Webull instance
        self._init_webull()
    
    def _init_webull(self):
        """Initialize Webull API instance."""
        try:
            # Import webull library
            from webull import webull
            self.wb = webull()
            logger.info("Webull client initialized")
            
        except ImportError:
            logger.error("webull-python library not installed. Install with: pip install webull")
            self.wb = None
        except Exception as e:
            logger.error(f"Error initializing Webull client: {e}")
            self.wb = None
    
    async def login(self) -> bool:
        """
        Authenticate with Webull.
        
        Returns:
            bool: True if authentication successful
        """
        if self.paper_trading:
            logger.info("Paper trading mode - skipping Webull login")
            self.authenticated = True
            return True
        
        if not self.wb:
            logger.error("Webull client not initialized")
            return False
        
        try:
            logger.info("Logging into Webull...")
            
            # Login with credentials
            self.wb.login(
                settings.webull_username,
                settings.webull_password,
                device_name=settings.webull_device_id
            )
            
            # Get account info to verify login
            account = self.wb.get_account()
            if account:
                self.authenticated = True
                logger.info("Successfully authenticated with Webull")
                return True
            else:
                logger.error("Authentication failed - no account info returned")
                return False
                
        except Exception as e:
            logger.error(f"Error logging into Webull: {e}")
            return False
    
    async def get_account_balance(self) -> float:
        """
        Get current account balance.
        
        Returns:
            float: Account balance
        """
        if self.paper_trading:
            return self.paper_balance
        
        if not self.authenticated:
            logger.error("Not authenticated with Webull")
            return 0.0
        
        try:
            account = self.wb.get_account()
            balance = float(account.get('accountMembers', [{}])[0].get('value', 0))
            logger.info(f"Account balance: ${balance:,.2f}")
            return balance
            
        except Exception as e:
            logger.error(f"Error fetching account balance: {e}")
            return 0.0
    
    async def get_positions(self) -> List[Dict[str, Any]]:
        """
        Get current positions.
        
        Returns:
            List[Dict]: List of current positions
        """
        if self.paper_trading:
            return self.paper_positions
        
        if not self.authenticated:
            logger.error("Not authenticated with Webull")
            return []
        
        try:
            positions = self.wb.get_positions()
            logger.info(f"Retrieved {len(positions)} positions")
            return positions
            
        except Exception as e:
            logger.error(f"Error fetching positions: {e}")
            return []
    
    async def get_options_chain(self, symbol: str) -> List[Dict[str, Any]]:
        """
        Get options chain for a symbol.

        Args:
            symbol: Stock symbol

        Returns:
            List[Dict]: Options chain data
        """
        if self.paper_trading:
            # Use real options data from yfinance for paper trading
            return await self._fetch_real_options_chain(symbol)

        if not self.authenticated:
            logger.error("Not authenticated with Webull")
            return []

        try:
            # Get stock ID
            ticker = self.wb.get_ticker(symbol)
            if not ticker:
                logger.error(f"Could not find ticker for {symbol}")
                return []

            stock_id = ticker.get('tickerId')

            # Get options chain
            options = self.wb.get_options(stock=stock_id)
            logger.info(f"Retrieved options chain for {symbol}")
            return options

        except Exception as e:
            logger.error(f"Error fetching options chain for {symbol}: {e}")
            return []
    
    async def place_order(
        self,
        symbol: str,
        contract: Dict[str, Any],
        quantity: int,
        action: str,
        order_type: str = "MKT"
    ) -> Optional[str]:
        """
        Place an options order.
        
        Args:
            symbol: Stock symbol
            contract: Options contract details
            quantity: Number of contracts
            action: 'BUY' or 'SELL'
            order_type: 'MKT' or 'LMT'
            
        Returns:
            Optional[str]: Order ID if successful, None otherwise
        """
        if self.paper_trading:
            return await self._place_paper_order(symbol, contract, quantity, action)
        
        if not self.authenticated:
            logger.error("Not authenticated with Webull")
            return None
        
        try:
            logger.info(f"Placing {action} order for {quantity} contracts of {symbol}")
            
            # Prepare order parameters
            order_params = {
                'action': action,
                'orderType': order_type,
                'quantity': quantity,
                'optionId': contract.get('option_id'),
                'price': contract.get('ask' if action == 'BUY' else 'bid', 0)
            }
            
            # Place order
            result = self.wb.place_option_order(**order_params)
            
            if result:
                order_id = result.get('orderId')
                logger.info(f"Order placed successfully. Order ID: {order_id}")
                return order_id
            else:
                logger.error("Order placement failed")
                return None
                
        except Exception as e:
            logger.error(f"Error placing order: {e}", exc_info=True)
            return None
    
    async def get_order_status(self, order_id: str) -> Dict[str, Any]:
        """
        Get order status.
        
        Args:
            order_id: Order ID
            
        Returns:
            Dict: Order status information
        """
        if self.paper_trading:
            return {
                'order_id': order_id,
                'status': 'FILLED',
                'filled_quantity': 1
            }
        
        if not self.authenticated:
            logger.error("Not authenticated with Webull")
            return {}
        
        try:
            order = self.wb.get_order(order_id)
            return order
            
        except Exception as e:
            logger.error(f"Error fetching order status: {e}")
            return {}
    
    async def _place_paper_order(
        self,
        symbol: str,
        contract: Dict[str, Any],
        quantity: int,
        action: str
    ) -> str:
        """
        Simulate placing an order in paper trading mode.
        
        Args:
            symbol: Stock symbol
            contract: Options contract details
            quantity: Number of contracts
            action: 'BUY' or 'SELL'
            
        Returns:
            str: Simulated order ID
        """
        order_id = f"PAPER_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        price = contract.get('ask' if action == 'BUY' else 'bid', 0)
        cost = price * quantity * 100  # Each contract = 100 shares
        
        if action == 'BUY':
            # Check if we have enough balance
            if cost > self.paper_balance:
                logger.warning(f"Insufficient paper balance for order (need ${cost:.2f}, have ${self.paper_balance:.2f})")
                return None
            
            # Deduct from balance
            self.paper_balance -= cost
            
            # Add to positions
            position = {
                'symbol': symbol,
                'contract': contract,
                'quantity': quantity,
                'entry_price': price,
                'order_id': order_id,
                'timestamp': datetime.now()
            }
            self.paper_positions.append(position)
            logger.info(f"Paper trade executed: BUY {quantity} contracts at ${price:.2f}")
            
        elif action == 'SELL':
            # Find matching position
            for i, pos in enumerate(self.paper_positions):
                if pos['symbol'] == symbol and pos['quantity'] >= quantity:
                    # Calculate P&L
                    entry_price = pos['entry_price']
                    pnl = (price - entry_price) * quantity * 100
                    
                    # Add to balance
                    self.paper_balance += (price * quantity * 100)
                    
                    # Update or remove position
                    if pos['quantity'] == quantity:
                        self.paper_positions.pop(i)
                    else:
                        pos['quantity'] -= quantity
                    
                    logger.info(f"Paper trade executed: SELL {quantity} contracts at ${price:.2f}, P&L: ${pnl:.2f}")
                    break
        
        logger.info(f"Paper balance: ${self.paper_balance:.2f}")
        return order_id
    
    async def _fetch_real_options_chain(self, symbol: str) -> List[Dict[str, Any]]:
        """
        Fetch real options chain using yfinance for paper trading.

        Args:
            symbol: Stock symbol

        Returns:
            List[Dict]: Real options chain data from yfinance
        """
        try:
            logger.info(f"Fetching real options chain for {symbol} from yfinance...")

            # Run yfinance in thread pool (it's blocking)
            loop = asyncio.get_event_loop()

            def fetch_options_data():
                """Synchronous function to fetch options data from yfinance."""
                import pandas as pd

                # Helper functions to safely convert values, handling NaN
                def safe_float(val, default=0.0):
                    if pd.isna(val):
                        return default
                    try:
                        return float(val)
                    except (ValueError, TypeError):
                        return default

                def safe_int(val, default=0):
                    if pd.isna(val):
                        return default
                    try:
                        return int(val)
                    except (ValueError, TypeError):
                        return default

                ticker = yf.Ticker(symbol)

                # Get available expiration dates
                expiration_dates = ticker.options
                if not expiration_dates:
                    logger.warning(f"No options available for {symbol}")
                    return []

                options_list = []

                # Fetch options for each expiration date
                for expiry_date in expiration_dates:
                    try:
                        # Get options chain for this expiration
                        opt_chain = ticker.option_chain(expiry_date)

                        # Process calls
                        if opt_chain.calls is not None and not opt_chain.calls.empty:
                            for _, row in opt_chain.calls.iterrows():
                                option = {
                                    'underlying_symbol': symbol,
                                    'strike': safe_float(row['strike']),
                                    'expiration_date': expiry_date,
                                    'option_type': 'CALL',
                                    'bid': safe_float(row.get('bid', 0)),
                                    'ask': safe_float(row.get('ask', 0)),
                                    'last_price': safe_float(row.get('lastPrice', 0)),
                                    'volume': safe_int(row.get('volume', 0)),
                                    'open_interest': safe_int(row.get('openInterest', 0)),
                                    'implied_volatility': safe_float(row.get('impliedVolatility', 0)),
                                    'option_id': f"{symbol}_{expiry_date.replace('-', '')}_C{int(safe_float(row['strike']))}"
                                }
                                options_list.append(option)

                        # Process puts
                        if opt_chain.puts is not None and not opt_chain.puts.empty:
                            for _, row in opt_chain.puts.iterrows():
                                option = {
                                    'underlying_symbol': symbol,
                                    'strike': safe_float(row['strike']),
                                    'expiration_date': expiry_date,
                                    'option_type': 'PUT',
                                    'bid': safe_float(row.get('bid', 0)),
                                    'ask': safe_float(row.get('ask', 0)),
                                    'last_price': safe_float(row.get('lastPrice', 0)),
                                    'volume': safe_int(row.get('volume', 0)),
                                    'open_interest': safe_int(row.get('openInterest', 0)),
                                    'implied_volatility': safe_float(row.get('impliedVolatility', 0)),
                                    'option_id': f"{symbol}_{expiry_date.replace('-', '')}_P{int(safe_float(row['strike']))}"
                                }
                                options_list.append(option)

                    except Exception as e:
                        logger.warning(f"Error fetching options for {symbol} expiry {expiry_date}: {e}")
                        continue

                return options_list

            # Execute in thread pool
            options = await loop.run_in_executor(None, fetch_options_data)

            logger.info(f"Fetched {len(options)} real options contracts for {symbol}")
            return options

        except Exception as e:
            logger.error(f"Error fetching real options chain for {symbol}: {e}")
            return []

