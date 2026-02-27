#!/usr/bin/env python3
"""
Market Hours Validation for Stock Trading

Simple module to check if European stock markets are open for trading.
Prevents the bot from attempting trades outside market hours.
"""

import logging
from datetime import datetime, time, timedelta
from typing import List, Optional
import pytz
import holidays

logger = logging.getLogger(__name__)


class MarketHours:
    """
    Handle market trading hours validation for European stock exchanges.
    
    Supports major European markets with configurable timezone and hours.
    """
    
    def __init__(self, timezone: str = "Europe/Amsterdam", 
                 start_hour: int = 9, end_hour: int = 17,
                 start_minute: int = 0, end_minute: int = 30):
        """
        Initialize market hours configuration.
        
        Args:
            timezone: Market timezone (default: Europe/Amsterdam for Euronext)
            start_hour: Market opening hour (default: 9 AM)  
            end_hour: Market closing hour (default: 5 PM)
            start_minute: Market opening minute (default: 0)
            end_minute: Market closing minute (default: 30)
        """
        try:
            self.timezone = pytz.timezone(timezone)
        except pytz.exceptions.UnknownTimeZoneError:
            logger.warning(f"Unknown timezone {timezone}, using Europe/Amsterdam")
            self.timezone = pytz.timezone("Europe/Amsterdam")
        
        self.market_open = time(start_hour, start_minute)
        self.market_close = time(end_hour, end_minute)
        
        # Initialize holidays for Netherlands (Euronext Amsterdam)
        # This covers major European market holidays (New Year, Good Friday, Easter, etc.)
        self.country_holidays = holidays.Netherlands()
        
        logger.info(f"MarketHours initialized: {timezone} {start_hour:02d}:{start_minute:02d}-{end_hour:02d}:{end_minute:02d}")
    
    def is_market_open(self, check_time: Optional[datetime] = None) -> bool:
        """
        Check if the market is currently open for trading.
        
        Args:
            check_time: Time to check (default: current time)
            
        Returns:
            True if market is open, False otherwise
        """
        if check_time is None:
            check_time = datetime.now(self.timezone)
        elif check_time.tzinfo is None:
            # Assume local time if no timezone info
            check_time = self.timezone.localize(check_time)
        else:
            # Convert to market timezone
            check_time = check_time.astimezone(self.timezone)
        
        # Check if it's a weekend
        if check_time.weekday() >= 5:  # Saturday = 5, Sunday = 6
            return False
        
        # Check if it's a holiday
        if self.is_holiday(check_time):
            return False
        
        # Check if within trading hours
        current_time = check_time.time()
        return self.market_open <= current_time <= self.market_close
    
    def is_holiday(self, check_date: datetime) -> bool:
        """Check if the given date is a market holiday."""
        return check_date in self.country_holidays
    
    def time_until_market_open(self) -> Optional[int]:
        """
        Calculate seconds until market opens.
        
        Returns:
            Seconds until market open, or None if market is currently open
        """
        now = datetime.now(self.timezone)
        
        if self.is_market_open(now):
            return None
        
        # Calculate next market open
        next_open = now.replace(
            hour=self.market_open.hour,
            minute=self.market_open.minute,
            second=0,
            microsecond=0
        )
        
        # If market already closed today, move to next business day
        if now.time() > self.market_close:
            next_open = self._next_business_day(next_open)
        
        # If it's weekend or holiday, move to next business day
        while next_open.weekday() >= 5 or self.is_holiday(next_open):
            next_open = self._next_business_day(next_open)
        
        return int((next_open - now).total_seconds())
    
    def time_until_market_close(self) -> Optional[int]:
        """
        Calculate seconds until market closes.
        
        Returns:
            Seconds until market close, or None if market is currently closed
        """
        now = datetime.now(self.timezone)
        
        if not self.is_market_open(now):
            return None
        
        market_close_today = now.replace(
            hour=self.market_close.hour,
            minute=self.market_close.minute,
            second=0,
            microsecond=0
        )
        
        return int((market_close_today - now).total_seconds())
    
    def _next_business_day(self, current_date: datetime) -> datetime:
        """Get the next business day."""
        next_day = current_date + timedelta(days=1)
        next_day = next_day.replace(
            hour=self.market_open.hour,
            minute=self.market_open.minute,
            second=0,
            microsecond=0
        )
        return next_day
    
    def get_market_status(self) -> dict:
        """Get comprehensive market status information."""
        now = datetime.now(self.timezone)
        is_open = self.is_market_open(now)
        
        status = {
            'is_open': is_open,
            'current_time': now.strftime('%Y-%m-%d %H:%M:%S %Z'),
            'is_weekend': now.weekday() >= 5,
            'is_holiday': self.is_holiday(now),
            'market_hours': f"{self.market_open.strftime('%H:%M')}-{self.market_close.strftime('%H:%M')}",
            'timezone': str(self.timezone)
        }
        
        if is_open:
            status['time_until_close'] = self.time_until_market_close()
            status['status_message'] = "Market is OPEN for trading"
        else:
            status['time_until_open'] = self.time_until_market_open()
            if now.weekday() >= 5:
                status['status_message'] = "Market closed - Weekend"
            elif self.is_holiday(now):
                status['status_message'] = "Market closed - Holiday"
            elif now.time() < self.market_open:
                status['status_message'] = "Market closed - Before opening hours"
            else:
                status['status_message'] = "Market closed - After closing hours"
        
        return status


# Global market hours instance (can be configured via environment)
_market_hours_instance: Optional[MarketHours] = None


def get_market_hours(timezone: str = "Europe/Amsterdam", 
                    start_hour: int = 9, end_hour: int = 17,
                    start_minute: int = 0, end_minute: int = 30) -> MarketHours:
    """Get or create the global market hours instance."""
    global _market_hours_instance
    
    if _market_hours_instance is None:
        _market_hours_instance = MarketHours(
            timezone=timezone,
            start_hour=start_hour, 
            end_hour=end_hour,
            start_minute=start_minute,
            end_minute=end_minute
        )
    
    return _market_hours_instance


def is_market_open() -> bool:
    """Simple function to check if market is currently open."""
    market_hours = get_market_hours()
    return market_hours.is_market_open()


def require_market_open(func):
    """Decorator to ensure trading functions only run during market hours."""
    def wrapper(*args, **kwargs):
        if not is_market_open():
            logger.warning(f"Skipping {func.__name__} - market is closed")
            return None
        return func(*args, **kwargs)
    return wrapper


if __name__ == "__main__":
    # Test market hours functionality
    import json
    
    market_hours = MarketHours()
    status = market_hours.get_market_status()
    
    print("Market Status:")
    print(json.dumps(status, indent=2))
    
    print(f"\nIs market open? {is_market_open()}")
    
    if status.get('time_until_open'):
        hours = status['time_until_open'] // 3600
        minutes = (status['time_until_open'] % 3600) // 60
        print(f"Time until market opens: {hours}h {minutes}m")
    
    if status.get('time_until_close'):
        hours = status['time_until_close'] // 3600
        minutes = (status['time_until_close'] % 3600) // 60
        print(f"Time until market closes: {hours}h {minutes}m")