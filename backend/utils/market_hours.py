"""
Market hours utilities.
"""

from datetime import datetime, time
import pytz


def is_market_open(dt: datetime = None) -> bool:
    """
    Check if the market is currently open.
    
    Args:
        dt: DateTime to check (defaults to current time)
        
    Returns:
        bool: True if market is open, False otherwise
    """
    if dt is None:
        dt = datetime.now(pytz.timezone('America/New_York'))
    elif dt.tzinfo is None:
        dt = pytz.timezone('America/New_York').localize(dt)
    else:
        dt = dt.astimezone(pytz.timezone('America/New_York'))
    
    # Check if weekend
    if dt.weekday() >= 5:  # Saturday = 5, Sunday = 6
        return False
    
    # Market hours: 9:30 AM - 4:00 PM ET
    market_open = time(9, 30)
    market_close = time(16, 0)
    
    current_time = dt.time()
    
    return market_open <= current_time <= market_close


def get_next_market_open(dt: datetime = None) -> datetime:
    """
    Get the next market open datetime.
    
    Args:
        dt: DateTime to start from (defaults to current time)
        
    Returns:
        datetime: Next market open time
    """
    if dt is None:
        dt = datetime.now(pytz.timezone('America/New_York'))
    elif dt.tzinfo is None:
        dt = pytz.timezone('America/New_York').localize(dt)
    else:
        dt = dt.astimezone(pytz.timezone('America/New_York'))
    
    # If it's currently market hours, return current time
    if is_market_open(dt):
        return dt
    
    # Find next market open
    market_open_time = time(9, 30)
    
    # Start with tomorrow if we're past market close today
    if dt.time() >= time(16, 0):
        dt = dt.replace(hour=9, minute=30, second=0, microsecond=0)
        dt += timedelta(days=1)
    else:
        dt = dt.replace(hour=9, minute=30, second=0, microsecond=0)
    
    # Skip weekends
    while dt.weekday() >= 5:
        dt += timedelta(days=1)
    
    return dt


from datetime import timedelta


