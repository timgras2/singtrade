import unittest
from datetime import datetime, date
import sys
import os

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from market_hours import MarketHours

class TestMarketHours(unittest.TestCase):
    def setUp(self):
        self.market_hours = MarketHours()

    def test_holidays_2025(self):
        # Test known holidays in 2025 (Netherlands)
        holidays_2025 = [
            date(2025, 1, 1),   # New Year's Day
            date(2025, 4, 18),  # Good Friday
            date(2025, 4, 21),  # Easter Monday
            date(2025, 12, 25), # Christmas Day
            date(2025, 12, 26), # Boxing Day
        ]
        
        for holiday in holidays_2025:
            dt = datetime(holiday.year, holiday.month, holiday.day, 12, 0)
            self.assertTrue(self.market_hours.is_holiday(dt), f"{holiday} should be a holiday")
            self.assertFalse(self.market_hours.is_market_open(dt), f"Market should be closed on {holiday}")

    def test_regular_trading_day(self):
        # A random Tuesday in 2025 that is not a holiday
        # Jan 7, 2025 is a Tuesday
        dt = datetime(2025, 1, 7, 14, 0) # 14:00 is within trading hours
        self.assertFalse(self.market_hours.is_holiday(dt))
        # We can't easily test is_market_open without mocking timezone or ensuring test runs in correct timezone context
        # But we can check is_holiday is False

if __name__ == '__main__':
    unittest.main()
