"""
Webull API client wrapper for trading operations.

Provides integration with Webull for placing trades, checking positions,
and retrieving account information. Supports both paper and live trading modes.
"""

import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
import json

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
            # Return mock data for paper trading
            return self._generate_mock_options_chain(symbol)
        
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
    
    def _generate_mock_options_chain(self, symbol: str) -> List[Dict[str, Any]]:
        """
        Generate mock options chain for paper trading.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            List[Dict]: Mock options chain
        """
        # This is a simplified mock - in real usage, you'd want more realistic data
        base_price = 150  # Mock stock price
        options = []
        
        # Generate options for various expirations
        for months in [1, 3, 6, 9, 12]:
            expiry = datetime.now() + timedelta(days=30 * months)
            
            # Generate strikes around the base price
            for strike_offset in [-20, -10, 0, 10, 20]:
                strike = base_price + strike_offset
                
                for option_type in ['CALL', 'PUT']:
                    option = {
                        'underlying_symbol': symbol,
                        'strike': strike,
                        'expiration_date': expiry.strftime('%Y-%m-%d'),
                        'option_type': option_type,
                        'bid': strike * 0.05,
                        'ask': strike * 0.06,
                        'open_interest': 1000,
                        'volume': 100,
                        'option_id': f"{symbol}_{expiry.strftime('%y%m%d')}_{option_type[0]}{strike}"
                    }
                    options.append(option)
        
        return options


from datetime import timedelta


