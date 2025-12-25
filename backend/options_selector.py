"""
Options contract selector for finding optimal options to trade.

Selects ATM (at-the-money) options contracts with ~1 year expiration.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import asyncio

from backend.utils.logger import get_logger
from backend.config import settings

logger = get_logger(__name__)


class OptionsSelector:
    """Selector for finding optimal options contracts."""
    
    def __init__(self, webull_client):
        """
        Initialize options selector.
        
        Args:
            webull_client: Webull client instance
        """
        self.webull_client = webull_client
        self.min_open_interest = settings.min_open_interest
        self.max_bid_ask_spread_percent = settings.max_bid_ask_spread_percent
        self.target_expiry_days = settings.options_expiry_days
    
    async def select_contract(
        self,
        symbol: str,
        signal_type: str,
        current_price: float
    ) -> Optional[Dict[str, Any]]:
        """
        Select optimal options contract for trading.
        
        Args:
            symbol: Stock symbol
            signal_type: 'BUY' or 'SELL'
            current_price: Current stock price
            
        Returns:
            Optional[Dict]: Contract details or None if no suitable contract found
        """
        try:
            logger.info(f"Selecting options contract for {symbol} (signal: {signal_type})")
            
            # Determine option type based on signal
            option_type = 'CALL' if signal_type == 'BUY' else 'PUT'
            
            # Get options chain
            options_chain = await self._fetch_options_chain(symbol)
            if not options_chain:
                logger.warning(f"No options chain available for {symbol}")
                return None
            
            # Filter by expiration date
            target_date = datetime.now() + timedelta(days=self.target_expiry_days)
            expiry_options = self._filter_by_expiration(
                options_chain,
                target_date,
                tolerance_days=60  # Allow ±60 days from target
            )
            
            if not expiry_options:
                logger.warning(f"No options found near target expiry for {symbol}")
                return None
            
            # Find ATM strike
            atm_contract = self._find_atm_contract(
                expiry_options,
                current_price,
                option_type
            )
            
            if not atm_contract:
                logger.warning(f"No ATM contract found for {symbol}")
                return None
            
            # Validate contract quality
            if not self._validate_contract(atm_contract):
                logger.warning(f"Selected contract failed validation for {symbol}")
                return None
            
            logger.info(f"Selected contract: {atm_contract}")
            return atm_contract
            
        except Exception as e:
            logger.error(f"Error selecting options contract for {symbol}: {e}", exc_info=True)
            return None
    
    async def _fetch_options_chain(self, symbol: str) -> List[Dict[str, Any]]:
        """
        Fetch options chain from Webull.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            List[Dict]: Options chain data
        """
        try:
            # Get options chain from Webull
            chain = await self.webull_client.get_options_chain(symbol)
            return chain if chain else []
            
        except Exception as e:
            logger.error(f"Error fetching options chain for {symbol}: {e}")
            return []
    
    def _filter_by_expiration(
        self,
        options: List[Dict[str, Any]],
        target_date: datetime,
        tolerance_days: int = 60
    ) -> List[Dict[str, Any]]:
        """
        Filter options by expiration date.
        
        Args:
            options: List of options contracts
            target_date: Target expiration date
            tolerance_days: Acceptable range in days
            
        Returns:
            List[Dict]: Filtered options
        """
        filtered = []
        min_date = target_date - timedelta(days=tolerance_days)
        max_date = target_date + timedelta(days=tolerance_days)
        
        for option in options:
            expiry_str = option.get('expiration_date', '')
            if not expiry_str:
                continue
            
            try:
                # Parse expiration date (format may vary)
                if 'T' in expiry_str:
                    expiry = datetime.fromisoformat(expiry_str.replace('Z', '+00:00'))
                else:
                    expiry = datetime.strptime(expiry_str, '%Y-%m-%d')
                
                if min_date <= expiry <= max_date:
                    option['expiry_datetime'] = expiry
                    filtered.append(option)
                    
            except Exception as e:
                logger.debug(f"Error parsing expiration date {expiry_str}: {e}")
                continue
        
        return filtered
    
    def _find_atm_contract(
        self,
        options: List[Dict[str, Any]],
        current_price: float,
        option_type: str
    ) -> Optional[Dict[str, Any]]:
        """
        Find at-the-money (ATM) contract.
        
        Args:
            options: List of options contracts
            current_price: Current stock price
            option_type: 'CALL' or 'PUT'
            
        Returns:
            Optional[Dict]: ATM contract or None
        """
        # Filter by option type
        type_filtered = [
            opt for opt in options
            if opt.get('option_type', '').upper() == option_type.upper()
        ]
        
        if not type_filtered:
            return None
        
        # Find strike closest to current price
        atm_contract = min(
            type_filtered,
            key=lambda x: abs(x.get('strike', 0) - current_price)
        )
        
        return atm_contract
    
    def _validate_contract(self, contract: Dict[str, Any]) -> bool:
        """
        Validate contract quality.
        
        Args:
            contract: Options contract to validate
            
        Returns:
            bool: True if contract passes validation
        """
        # Check open interest
        open_interest = contract.get('open_interest', 0)
        if open_interest < self.min_open_interest:
            logger.warning(f"Contract failed: Low open interest ({open_interest})")
            return False
        
        # Check bid-ask spread
        bid = contract.get('bid', 0)
        ask = contract.get('ask', 0)
        
        if ask == 0:
            logger.warning("Contract failed: Ask price is 0")
            return False
        
        spread_percent = ((ask - bid) / ask) * 100
        if spread_percent > self.max_bid_ask_spread_percent:
            logger.warning(f"Contract failed: Wide bid-ask spread ({spread_percent:.2f}%)")
            return False
        
        # Check that contract has valid pricing
        if bid <= 0 or ask <= 0:
            logger.warning("Contract failed: Invalid bid/ask prices")
            return False
        
        return True
    
    def calculate_position_size(
        self,
        account_balance: float,
        contract_price: float
    ) -> int:
        """
        Calculate position size based on risk management rules.
        
        Args:
            account_balance: Available account balance
            contract_price: Price per contract
            
        Returns:
            int: Number of contracts to buy
        """
        # Maximum amount to risk per trade
        max_position_value = account_balance * (settings.max_position_size_percent / 100)
        
        # Each option contract controls 100 shares
        contract_value = contract_price * 100
        
        if contract_value == 0:
            return 0
        
        # Calculate number of contracts
        num_contracts = int(max_position_value / contract_value)
        
        # Ensure at least 1 contract if we have enough balance
        if num_contracts == 0 and account_balance >= contract_value:
            num_contracts = 1
        
        logger.info(f"Calculated position size: {num_contracts} contracts")
        return num_contracts
    
    def format_contract_symbol(self, contract: Dict[str, Any]) -> str:
        """
        Format options contract symbol.
        
        Args:
            contract: Contract details
            
        Returns:
            str: Formatted contract symbol
        """
        symbol = contract.get('underlying_symbol', '')
        expiry = contract.get('expiration_date', '')
        strike = contract.get('strike', 0)
        option_type = contract.get('option_type', 'C')[0].upper()
        
        # Format: SYMBOL_YYMMDD_C/P_STRIKE
        # Example: AAPL_250117C00150000
        try:
            if 'T' in expiry:
                exp_date = datetime.fromisoformat(expiry.replace('Z', '+00:00'))
            else:
                exp_date = datetime.strptime(expiry, '%Y-%m-%d')
            
            date_str = exp_date.strftime('%y%m%d')
            strike_str = f"{int(strike * 1000):08d}"
            
            return f"{symbol}{date_str}{option_type}{strike_str}"
            
        except Exception as e:
            logger.error(f"Error formatting contract symbol: {e}")
            return f"{symbol}_contract"

