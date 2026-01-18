"""
Options Pricing Module using Black-Scholes Model

Provides realistic options price estimation based on:
- Black-Scholes formula for theoretical pricing
- Historical volatility calculation from stock data
- Time decay (theta) simulation
"""

import numpy as np
import pandas as pd
from scipy.stats import norm
from typing import Tuple, Optional
from datetime import datetime, timedelta
import os

from backend.utils.logger import get_logger

logger = get_logger(__name__)

# Default risk-free rate (annualized).
# Can be overridden at runtime via the RISK_FREE_RATE environment variable.
# NOTE: This fallback should be periodically reviewed and updated to reflect
# prevailing market conditions if no explicit configuration is provided.
DEFAULT_RISK_FREE_RATE = 0.045
_env_risk_free_rate = os.getenv("RISK_FREE_RATE")
if _env_risk_free_rate is not None:
    try:
        DEFAULT_RISK_FREE_RATE = float(_env_risk_free_rate)
    except ValueError:
        logger.warning(
            "Invalid RISK_FREE_RATE environment value '%s'; falling back to %.4f",
            _env_risk_free_rate,
            DEFAULT_RISK_FREE_RATE,
        )


class BlackScholesOptionsPricer:
    """Calculate options prices using Black-Scholes model with historical volatility."""

    def __init__(self, risk_free_rate: Optional[float] = None):
        """
        Initialize the options pricer.

        Args:
            risk_free_rate: Annual risk-free interest rate. If None (the default),
                the value is taken from the RISK_FREE_RATE environment variable
                when set, otherwise from DEFAULT_RISK_FREE_RATE defined in this
                module. These defaults should be reviewed periodically to ensure
                they reflect current market conditions.
        """
        if risk_free_rate is None:
            self.risk_free_rate = DEFAULT_RISK_FREE_RATE
            logger.info(
                "Using default risk-free rate: %.4f (set via env RISK_FREE_RATE or module default)",
                self.risk_free_rate,
            )
        else:
            self.risk_free_rate = risk_free_rate

    def calculate_historical_volatility(
        self,
        prices: pd.Series,
        window: int = 30
    ) -> pd.Series:
        """
        Calculate annualized historical volatility from price data.

        Args:
            prices: Series of historical prices
            window: Rolling window for volatility calculation (default 30 days)

        Returns:
            pd.Series: Annualized volatility values
        """
        # Calculate log returns
        returns = np.log(prices / prices.shift(1))

        # Calculate rolling standard deviation and annualize (252 trading days)
        volatility = returns.rolling(window=window).std() * np.sqrt(252)

        # Fill NaN values with overall historical volatility
        overall_vol = returns.std() * np.sqrt(252)
        volatility = volatility.fillna(overall_vol)

        return volatility

    def black_scholes_call(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float
    ) -> float:
        """
        Calculate call option price using Black-Scholes formula.

        Args:
            S: Current stock price
            K: Strike price
            T: Time to expiration (in years)
            r: Risk-free interest rate
            sigma: Volatility (annualized)

        Returns:
            float: Call option price
        """
        if T <= 0:
            # At expiration, option worth is max(S-K, 0)
            return max(S - K, 0)

        if sigma <= 0:
            logger.warning(f"Invalid volatility {sigma}, using default 0.3")
            sigma = 0.3

        try:
            d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
            d2 = d1 - sigma * np.sqrt(T)

            call_price = S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)

            return max(call_price, 0.01)  # Minimum price of $0.01

        except Exception as e:
            logger.error(f"Error calculating call price: {e}")
            # Fallback to intrinsic value
            return max(S - K, 0.01)

    def black_scholes_put(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float
    ) -> float:
        """
        Calculate put option price using Black-Scholes formula.

        Args:
            S: Current stock price
            K: Strike price
            T: Time to expiration (in years)
            r: Risk-free interest rate
            sigma: Volatility (annualized)

        Returns:
            float: Put option price
        """
        if T <= 0:
            # At expiration, option worth is max(K-S, 0)
            return max(K - S, 0)

        if sigma <= 0:
            logger.warning(f"Invalid volatility {sigma}, using default 0.3")
            sigma = 0.3

        try:
            d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
            d2 = d1 - sigma * np.sqrt(T)

            put_price = K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)

            return max(put_price, 0.01)  # Minimum price of $0.01

        except Exception as e:
            logger.error(f"Error calculating put price: {e}")
            # Fallback to intrinsic value
            return max(K - S, 0.01)

    def get_option_price(
        self,
        stock_price: float,
        strike_price: float,
        days_to_expiration: float,
        volatility: float,
        option_type: str = 'CALL'
    ) -> float:
        """
        Get option price for given parameters.

        Args:
            stock_price: Current stock price
            strike_price: Option strike price
            days_to_expiration: Days until option expires
            volatility: Annualized volatility
            option_type: 'CALL' or 'PUT'

        Returns:
            float: Option price
        """
        # Convert days to years
        T = days_to_expiration / 365.0

        if option_type.upper() == 'CALL':
            return self.black_scholes_call(
                S=stock_price,
                K=strike_price,
                T=T,
                r=self.risk_free_rate,
                sigma=volatility
            )
        else:  # PUT
            return self.black_scholes_put(
                S=stock_price,
                K=strike_price,
                T=T,
                r=self.risk_free_rate,
                sigma=volatility
            )

    def get_option_price_with_fallback(
        self,
        stock_price: float,
        strike_price: float,
        days_to_expiration: float,
        volatility: float,
        option_type: str = 'CALL',
        underlying: str = None,
        expiry_date: datetime = None,
        as_of_date: datetime = None
    ) -> Tuple[float, str]:
        """
        Get option price with Alpaca data fallback to Black-Scholes.

        Attempts to fetch real market data from Alpaca for dates after Feb 2024.
        Falls back to Black-Scholes model for earlier dates or API failures.

        Args:
            stock_price: Current stock price
            strike_price: Option strike price
            days_to_expiration: Days until option expires
            volatility: Annualized volatility
            option_type: 'CALL' or 'PUT'
            underlying: Stock symbol (required for Alpaca lookup)
            expiry_date: Option expiration date (required for Alpaca lookup)
            as_of_date: Date for historical price lookup

        Returns:
            Tuple[float, str]: (option_price, pricing_source)
            pricing_source is 'alpaca' or 'black_scholes'
        """
        pricing_source = 'black_scholes'

        # Log on first call to debug
        if not hasattr(self, '_alpaca_debug_logged'):
            self._alpaca_debug_logged = True
            logger.info(f"get_option_price_with_fallback called: underlying={underlying}, expiry_date={expiry_date}, as_of_date={as_of_date}")

        # Try Alpaca first if we have the required info
        if underlying and expiry_date and as_of_date:
            try:
                from backend.alpaca_options_client import get_alpaca_client, AlpacaOptionsClient
                from backend.config import settings as app_settings

                alpaca_client = get_alpaca_client()

                # Log config status on first call
                if not hasattr(self, '_alpaca_config_logged'):
                    self._alpaca_config_logged = True
                    has_key = bool(app_settings.alpaca_api_key)
                    has_secret = bool(app_settings.alpaca_api_secret)
                    is_configured = alpaca_client.is_configured
                    logger.info(f"Alpaca credentials: key={'SET' if has_key else 'MISSING'}, secret={'SET' if has_secret else 'MISSING'}, is_configured={is_configured}")
                    if has_key:
                        logger.info(f"Alpaca API key starts with: {app_settings.alpaca_api_key[:4]}...")

                if alpaca_client.is_configured and AlpacaOptionsClient.is_data_available(as_of_date):
                    alpaca_data = alpaca_client.get_option_price(
                        underlying=underlying,
                        expiry_date=expiry_date,
                        strike_price=strike_price,
                        option_type=option_type,
                        as_of_date=as_of_date
                    )

                    if alpaca_data and alpaca_data.get('price'):
                        logger.debug(f"Using Alpaca price: ${alpaca_data['price']:.2f} for {underlying} {option_type}")
                        return alpaca_data['price'], 'alpaca'
            except ImportError:
                logger.debug("Alpaca client not available, using Black-Scholes")
            except Exception as e:
                logger.debug(f"Alpaca lookup failed, falling back to Black-Scholes: {e}")

        # Fallback to Black-Scholes
        bs_price = self.get_option_price(
            stock_price=stock_price,
            strike_price=strike_price,
            days_to_expiration=days_to_expiration,
            volatility=volatility,
            option_type=option_type
        )

        logger.debug(f"Using Black-Scholes price: ${bs_price:.2f}")
        return bs_price, pricing_source

    def calculate_greeks(
        self,
        S: float,
        K: float,
        T: float,
        sigma: float,
        option_type: str = 'CALL'
    ) -> dict:
        """
        Calculate option Greeks (Delta, Gamma, Theta, Vega).

        Args:
            S: Current stock price
            K: Strike price
            T: Time to expiration (years)
            sigma: Volatility
            option_type: 'CALL' or 'PUT'

        Returns:
            dict: Greeks values
        """
        if T <= 0 or sigma <= 0:
            return {'delta': 0, 'gamma': 0, 'theta': 0, 'vega': 0}

        try:
            r = self.risk_free_rate
            d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
            d2 = d1 - sigma * np.sqrt(T)

            # Delta
            if option_type.upper() == 'CALL':
                delta = norm.cdf(d1)
            else:
                delta = norm.cdf(d1) - 1

            # Gamma (same for calls and puts)
            gamma = norm.pdf(d1) / (S * sigma * np.sqrt(T))

            # Theta (annualized, divide by 365 for daily)
            if option_type.upper() == 'CALL':
                theta = (-(S * norm.pdf(d1) * sigma) / (2 * np.sqrt(T)) -
                        r * K * np.exp(-r * T) * norm.cdf(d2))
            else:
                theta = (-(S * norm.pdf(d1) * sigma) / (2 * np.sqrt(T)) +
                        r * K * np.exp(-r * T) * norm.cdf(-d2))

            # Vega (sensitivity to 1% change in volatility)
            vega = S * norm.pdf(d1) * np.sqrt(T) / 100

            return {
                'delta': delta,
                'gamma': gamma,
                'theta': theta / 365,  # Daily theta
                'vega': vega
            }
        except Exception as e:
            logger.error(f"Error calculating Greeks: {e}")
            return {'delta': 0, 'gamma': 0, 'theta': 0, 'vega': 0}


def get_atm_strike(stock_price: float, strike_interval: float = 5.0) -> float:
    """
    Get nearest at-the-money strike price.

    Args:
        stock_price: Current stock price
        strike_interval: Strike price interval (default $5)

    Returns:
        float: ATM strike price
    """
    return round(stock_price / strike_interval) * strike_interval


def get_third_friday(year: int, month: int) -> pd.Timestamp:
    """
    Get the 3rd Friday of a given month (standard monthly options expiration).

    Args:
        year: Year
        month: Month (1-12)

    Returns:
        pd.Timestamp: Date of the 3rd Friday
    """
    # Find the first day of the month
    first_day = datetime(year, month, 1)

    # Find the first Friday
    # weekday() returns 0=Monday, 4=Friday
    days_until_friday = (4 - first_day.weekday()) % 7
    first_friday = first_day + timedelta(days=days_until_friday)

    # The 3rd Friday is 14 days after the 1st Friday
    third_friday = first_friday + timedelta(days=14)

    return pd.Timestamp(third_friday)


def find_nearest_expiration(
    current_date: pd.Timestamp,
    target_days: int = 45
) -> Tuple[pd.Timestamp, int]:
    """
    Find the nearest valid monthly options expiration date to the target DTE.

    Monthly options expire on the 3rd Friday of each month.
    This function finds the expiration date closest to current_date + target_days.

    Args:
        current_date: Current date
        target_days: Target days to expiration

    Returns:
        Tuple of (expiration_date, actual_days_to_expiration)
    """
    # Calculate the target date
    target_date = current_date + timedelta(days=target_days)

    # Get the year and month of the target date
    target_year = target_date.year
    target_month = target_date.month

    # Get 3rd Friday of target month and adjacent months
    candidates = []

    # Previous month
    if target_month == 1:
        prev_year, prev_month = target_year - 1, 12
    else:
        prev_year, prev_month = target_year, target_month - 1
    candidates.append(get_third_friday(prev_year, prev_month))

    # Target month
    candidates.append(get_third_friday(target_year, target_month))

    # Next month
    if target_month == 12:
        next_year, next_month = target_year + 1, 1
    else:
        next_year, next_month = target_year, target_month + 1
    candidates.append(get_third_friday(next_year, next_month))

    # Find the closest expiration that is AFTER current_date (can't buy expired options)
    valid_candidates = [c for c in candidates if c > current_date]

    if not valid_candidates:
        # Fallback: go to next month's 3rd Friday
        if next_month == 12:
            fallback_year, fallback_month = next_year + 1, 1
        else:
            fallback_year, fallback_month = next_year, next_month + 1
        valid_candidates = [get_third_friday(fallback_year, fallback_month)]

    # Find the one closest to target_date
    target_ts = pd.Timestamp(target_date)
    closest = min(valid_candidates, key=lambda x: abs((x - target_ts).days))

    # Calculate actual days to expiration
    actual_dte = (closest - current_date).days

    # Log the expiration date selection (only on first few calls to avoid log spam)
    if not hasattr(find_nearest_expiration, '_log_count'):
        find_nearest_expiration._log_count = 0
    if find_nearest_expiration._log_count < 3:
        find_nearest_expiration._log_count += 1
        logger.info(f"Option expiration: target {target_days} DTE -> selected {closest.strftime('%Y-%m-%d')} (3rd Friday, actual {actual_dte} DTE)")

    return closest, actual_dte


def get_days_to_expiration(
    current_date: pd.Timestamp,
    target_days: int = 45
) -> Tuple[pd.Timestamp, int]:
    """
    Get appropriate options expiration date (3rd Friday of the month).

    Uses find_nearest_expiration to get a real, valid expiration date
    that is closest to the target DTE. This ensures option symbols
    match actual traded options for Alpaca data lookups.

    Args:
        current_date: Current date
        target_days: Target days to expiration (default 45)

    Returns:
        Tuple of (expiration_date, actual_days_to_expiration)
    """
    return find_nearest_expiration(current_date, target_days)
