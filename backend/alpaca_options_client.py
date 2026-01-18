"""
Alpaca Historical Options Data Client

Fetches historical options pricing data from Alpaca Markets API.
Data is available from February 2024 onwards (free tier: indicative data with 15-min delay).
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Tuple

from backend.config import settings
from backend.utils.logger import get_logger

logger = get_logger(__name__)

# Alpaca options data availability cutoff
ALPACA_DATA_CUTOFF = datetime(2024, 2, 1)


class AlpacaOptionsClient:
    """Client for fetching historical options data from Alpaca."""

    def __init__(self):
        """Initialize the Alpaca options client."""
        self._client = None
        self._cache: Dict[str, Tuple[datetime, Any]] = {}
        self._cache_ttl = timedelta(minutes=15)  # Cache for 15 minutes

    @property
    def is_configured(self) -> bool:
        """Check if Alpaca credentials are configured."""
        return bool(settings.alpaca_api_key and settings.alpaca_api_secret)

    def _get_client(self):
        """Lazy-initialize the Alpaca client."""
        if self._client is None:
            if not self.is_configured:
                raise ValueError("Alpaca API credentials not configured")

            from alpaca.data.historical.option import OptionHistoricalDataClient

            self._client = OptionHistoricalDataClient(
                api_key=settings.alpaca_api_key,
                secret_key=settings.alpaca_api_secret
            )
        return self._client

    @staticmethod
    def build_occ_symbol(
        underlying: str,
        expiry_date: datetime,
        strike_price: float,
        option_type: str  # 'CALL' or 'PUT'
    ) -> str:
        """
        Build OCC option symbol format.

        Format: SYMBOL + YYMMDD + C/P + Strike (8 digits, strike * 1000)
        Example: AAPL240119C00100000 for AAPL Jan 19, 2024 $100 Call

        Args:
            underlying: Stock ticker symbol
            expiry_date: Option expiration date
            strike_price: Strike price
            option_type: 'CALL' or 'PUT'

        Returns:
            str: OCC format option symbol
        """
        # Use underlying as-is (uppercase)
        padded_underlying = underlying.upper()

        # Format date as YYMMDD
        date_str = expiry_date.strftime('%y%m%d')

        # Option type indicator
        type_char = 'C' if option_type.upper() == 'CALL' else 'P'

        # Strike price: multiply by 1000 and pad to 8 digits
        strike_int = int(strike_price * 1000)
        strike_str = str(strike_int).zfill(8)

        return f"{padded_underlying}{date_str}{type_char}{strike_str}"

    @staticmethod
    def is_data_available(date: datetime) -> bool:
        """
        Check if Alpaca data is available for a given date.

        Args:
            date: Date to check

        Returns:
            bool: True if Alpaca data should be available
        """
        # Handle both datetime and pandas Timestamp
        if hasattr(date, 'to_pydatetime'):
            date = date.to_pydatetime()
        if hasattr(date, 'replace'):
            # Remove timezone info for comparison
            date = date.replace(tzinfo=None) if hasattr(date, 'tzinfo') else date
        return date >= ALPACA_DATA_CUTOFF

    def _get_cache_key(self, symbol: str, date: datetime) -> str:
        """Generate cache key for an option lookup."""
        date_str = date.strftime('%Y%m%d') if hasattr(date, 'strftime') else str(date)[:10]
        return f"{symbol}_{date_str}"

    def _check_cache(self, cache_key: str) -> Optional[Any]:
        """Check if we have a cached result."""
        if cache_key in self._cache:
            cached_time, cached_data = self._cache[cache_key]
            if datetime.now() - cached_time < self._cache_ttl:
                return cached_data
            else:
                del self._cache[cache_key]
        return None

    def _set_cache(self, cache_key: str, data: Any):
        """Cache a result."""
        self._cache[cache_key] = (datetime.now(), data)

    _first_call_logged = False  # Class-level flag to log config status once

    def get_option_price(
        self,
        underlying: str,
        expiry_date: datetime,
        strike_price: float,
        option_type: str,
        as_of_date: datetime
    ) -> Optional[Dict[str, Any]]:
        """
        Fetch historical option price from Alpaca.

        Args:
            underlying: Stock ticker symbol
            expiry_date: Option expiration date
            strike_price: Strike price
            option_type: 'CALL' or 'PUT'
            as_of_date: Date for which to get the price

        Returns:
            Dict with price data or None if not available
            {
                'price': float,  # Close price
                'open': float,
                'high': float,
                'low': float,
                'volume': int,
                'source': 'alpaca',
                'timestamp': datetime,
                'occ_symbol': str
            }
        """
        # Log configuration status on first call
        if not AlpacaOptionsClient._first_call_logged:
            AlpacaOptionsClient._first_call_logged = True
            has_key = bool(settings.alpaca_api_key)
            has_secret = bool(settings.alpaca_api_secret)
            logger.info(f"Alpaca config check: API key={'set' if has_key else 'MISSING'}, API secret={'set' if has_secret else 'MISSING'}, is_configured={self.is_configured}")

        if not self.is_configured:
            logger.debug("Alpaca not configured, skipping")
            return None

        if not self.is_data_available(as_of_date):
            logger.debug(f"Date {as_of_date} is before Alpaca data cutoff (Feb 2024)")
            return None

        occ_symbol = self.build_occ_symbol(
            underlying, expiry_date, strike_price, option_type
        )

        # Log the lookup details (first few calls only)
        if not hasattr(self, '_lookup_log_count'):
            self._lookup_log_count = 0
        if self._lookup_log_count < 5:
            self._lookup_log_count += 1
            logger.info(f"Alpaca lookup: {occ_symbol} for date {as_of_date.date() if hasattr(as_of_date, 'date') else as_of_date}")

        cache_key = self._get_cache_key(occ_symbol, as_of_date)
        cached = self._check_cache(cache_key)
        if cached is not None:
            logger.debug(f"Cache hit for {occ_symbol}")
            return cached if cached != 'NOT_FOUND' else None

        try:
            client = self._get_client()

            from alpaca.data.requests import OptionBarsRequest
            from alpaca.data.timeframe import TimeFrame

            # Normalize as_of_date to remove timezone
            if hasattr(as_of_date, 'to_pydatetime'):
                as_of_date = as_of_date.to_pydatetime()
            if hasattr(as_of_date, 'tzinfo') and as_of_date.tzinfo is not None:
                as_of_date = as_of_date.replace(tzinfo=None)

            # Look back up to 14 days to find the most recent available price
            # LEAPS options often have low volume and may not trade every day
            lookback_days = 14
            end_dt = as_of_date.replace(hour=23, minute=59, second=59, microsecond=0)
            start_dt = (as_of_date - timedelta(days=lookback_days)).replace(hour=0, minute=0, second=0, microsecond=0)

            request = OptionBarsRequest(
                symbol_or_symbols=occ_symbol,
                timeframe=TimeFrame.Day,
                start=start_dt,
                end=end_dt
            )

            bars = client.get_option_bars(request)

            # Log what we got back from the API (first few calls only)
            if not hasattr(self, '_api_response_log_count'):
                self._api_response_log_count = 0
            if self._api_response_log_count < 3:
                self._api_response_log_count += 1
                # BarSet object - access data attribute or iterate
                try:
                    if hasattr(bars, 'data'):
                        available_symbols = list(bars.data.keys()) if bars.data else []
                        total_bars = sum(len(bars.data[s]) for s in bars.data) if bars.data else 0
                    else:
                        # Try direct access for the symbol
                        available_symbols = [occ_symbol] if bars[occ_symbol] else []
                        total_bars = len(bars[occ_symbol]) if bars[occ_symbol] else 0
                    logger.info(f"Alpaca API response for {occ_symbol}: {len(available_symbols)} symbols, {total_bars} total bars")
                except Exception as log_err:
                    logger.info(f"Alpaca API response type: {type(bars).__name__}, error logging details: {log_err}")

            # Access bars - BarSet can be accessed like bars[symbol] directly
            symbol_bars = None
            try:
                symbol_bars = bars[occ_symbol]
            except (KeyError, TypeError):
                # Try accessing via .data attribute if direct access fails
                if hasattr(bars, 'data') and occ_symbol in bars.data:
                    symbol_bars = bars.data[occ_symbol]

            if symbol_bars and len(symbol_bars) > 0:
                # Get the most recent bar (closest to as_of_date)
                bar = symbol_bars[-1]
                bar_date = bar.timestamp.date() if hasattr(bar.timestamp, 'date') else bar.timestamp

                result = {
                    'price': float(bar.close),
                    'open': float(bar.open),
                    'high': float(bar.high),
                    'low': float(bar.low),
                    'volume': int(bar.volume) if bar.volume else 0,
                    'source': 'alpaca',
                    'timestamp': bar.timestamp,
                    'occ_symbol': occ_symbol,
                    'data_date': str(bar_date)  # Track actual date of the data
                }

                self._set_cache(cache_key, result)
                days_old = (as_of_date.date() - bar_date).days if hasattr(as_of_date, 'date') else 0
                if days_old > 0:
                    logger.info(f"Fetched Alpaca price for {occ_symbol}: ${result['price']:.2f} (data from {days_old} days ago: {bar_date})")
                else:
                    logger.info(f"Fetched Alpaca price for {occ_symbol}: ${result['price']:.2f}")
                return result
            else:
                logger.info(f"No Alpaca data for {occ_symbol} in past {lookback_days} days from {as_of_date.date()} (option may not exist or no trades)")
                self._set_cache(cache_key, 'NOT_FOUND')
                return None

        except Exception as e:
            logger.warning(f"Alpaca API error for {occ_symbol}: {e}")
            return None

    def get_option_quote(
        self,
        underlying: str,
        expiry_date: datetime,
        strike_price: float,
        option_type: str
    ) -> Optional[Dict[str, Any]]:
        """
        Fetch latest option quote from Alpaca.

        Args:
            underlying: Stock ticker symbol
            expiry_date: Option expiration date
            strike_price: Strike price
            option_type: 'CALL' or 'PUT'

        Returns:
            Dict with quote data or None if not available
        """
        if not self.is_configured:
            return None

        occ_symbol = self.build_occ_symbol(
            underlying, expiry_date, strike_price, option_type
        )

        try:
            client = self._get_client()

            from alpaca.data.requests import OptionLatestQuoteRequest

            request = OptionLatestQuoteRequest(symbol_or_symbols=occ_symbol)
            quotes = client.get_option_latest_quote(request)

            if occ_symbol in quotes:
                quote = quotes[occ_symbol]

                # Calculate mid price
                bid = float(quote.bid_price) if quote.bid_price else 0
                ask = float(quote.ask_price) if quote.ask_price else 0
                mid_price = (bid + ask) / 2 if bid and ask else (bid or ask)

                return {
                    'price': mid_price,
                    'bid': bid,
                    'ask': ask,
                    'bid_size': quote.bid_size if hasattr(quote, 'bid_size') else 0,
                    'ask_size': quote.ask_size if hasattr(quote, 'ask_size') else 0,
                    'source': 'alpaca',
                    'timestamp': quote.timestamp if hasattr(quote, 'timestamp') else None,
                    'occ_symbol': occ_symbol
                }

            return None

        except Exception as e:
            logger.warning(f"Error fetching Alpaca quote for {occ_symbol}: {e}")
            return None

    def clear_cache(self):
        """Clear the internal cache."""
        self._cache.clear()
        logger.info("Alpaca options cache cleared")


# Global singleton instance
_alpaca_client: Optional[AlpacaOptionsClient] = None


def get_alpaca_client() -> AlpacaOptionsClient:
    """Get the global Alpaca options client instance."""
    global _alpaca_client
    if _alpaca_client is None:
        _alpaca_client = AlpacaOptionsClient()
    return _alpaca_client
