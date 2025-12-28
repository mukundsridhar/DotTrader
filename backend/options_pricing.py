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
import logging
import os

logger = logging.getLogger(__name__)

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


def get_days_to_expiration(
    current_date: pd.Timestamp,
    target_days: int = 45
) -> Tuple[pd.Timestamp, int]:
    """
    Get appropriate options expiration date.

    For realistic backtesting, we typically use 30-60 DTE options.

    Args:
        current_date: Current date
        target_days: Target days to expiration (default 45)

    Returns:
        Tuple of (expiration_date, actual_days_to_expiration)
    """
    from datetime import timedelta

    # Simple approach: add target days
    # In production, you'd want to find actual 3rd Friday monthly expirations
    expiration_date = current_date + timedelta(days=target_days)

    return expiration_date, target_days
