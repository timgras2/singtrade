import unittest
from unittest.mock import MagicMock, patch
from decimal import Decimal
import sys
import os

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src', 'shared')))

from shared.asset_protection_manager import AssetProtectionManager
from degiro_config import AssetProtectionConfig, TradingConfig

class TestRebalancing(unittest.TestCase):
    def setUp(self):
        self.mock_api = MagicMock()
        self.mock_config = MagicMock(spec=AssetProtectionConfig)
        self.mock_trading_config = MagicMock(spec=TradingConfig)
        self.mock_data_dir = MagicMock()
        
        # Setup config for rebalancing
        self.mock_config.enabled = True
        self.mock_config.rebalancing_enabled = True
        self.mock_config.rebalancing_threshold_pct = 5.0
        self.mock_config.target_allocations = {
            'AAPL': 0.5,
            'MSFT': 0.5
        }
        self.mock_config.max_protection_budget = Decimal('10000')
        self.mock_config.position_size_check_enabled = False
        
        # Initialize manager with mocked components
        with patch('shared.asset_protection_manager.ProtectedAssetStateManager') as MockStateManager, \
             patch('shared.asset_protection_manager.VolatilityCalculator') as MockVolCalc, \
             patch('shared.asset_protection_manager.EnhancedAssetProtectionManager') as MockEnhanced, \
             patch('shared.asset_protection_manager.create_api_circuit_breaker'), \
             patch('shared.asset_protection_manager.create_trading_circuit_breaker'), \
             patch('shared.asset_protection_manager.create_balance_circuit_breaker'):
            
            self.manager = AssetProtectionManager(
                self.mock_api, 
                self.mock_config, 
                self.mock_trading_config, 
                self.mock_data_dir
            )
            self.mock_state_manager = self.manager.state_manager

    def test_rebalancing_needed(self):
        # Setup portfolio state: AAPL overweight (70%), MSFT underweight (30%)
        # Total value = 10000
        # AAPL = 7000 (target 5000) -> Sell 2000
        # MSFT = 3000 (target 5000) -> Buy 2000
        
        self.mock_state_manager.get_portfolio_summary.return_value = {
            'total_current_value_eur': Decimal('10000')
        }
        
        # Mock asset info
        aapl_info = MagicMock()
        aapl_info.current_position_eur = Decimal('7000')
        
        msft_info = MagicMock()
        msft_info.current_position_eur = Decimal('3000')
        
        def get_asset_info_side_effect(market):
            if market == 'AAPL': return aapl_info
            if market == 'MSFT': return msft_info
            return None
            
        self.mock_state_manager.get_asset_info.side_effect = get_asset_info_side_effect
        
        # Mock execution methods
        self.manager._execute_partial_sell = MagicMock(return_value=True)
        self.manager._execute_buy_order = MagicMock(return_value=True)
        
        # Run rebalancing check
        self.manager._check_portfolio_rebalancing()
        
        # Verify Sell on AAPL
        # Amount to sell = 2000. Percentage = 2000 / 7000 = 0.2857
        self.manager._execute_partial_sell.assert_called_once()
        args, _ = self.manager._execute_partial_sell.call_args
        self.assertEqual(args[0], 'AAPL')
        self.assertAlmostEqual(float(args[1]), 2000/7000, places=4)
        
        # Verify Buy on MSFT
        # Amount to buy = 2000
        self.manager._execute_buy_order.assert_called_once()
        args, _ = self.manager._execute_buy_order.call_args
        self.assertEqual(args[0], 'MSFT')
        self.assertEqual(args[1], Decimal('2000'))

    def test_no_rebalancing_needed(self):
        # Setup portfolio state: Balanced
        self.mock_state_manager.get_portfolio_summary.return_value = {
            'total_current_value_eur': Decimal('10000')
        }
        
        aapl_info = MagicMock()
        aapl_info.current_position_eur = Decimal('5100') # 51% (drift 1% < 5%)
        
        msft_info = MagicMock()
        msft_info.current_position_eur = Decimal('4900') # 49%
        
        def get_asset_info_side_effect(market):
            if market == 'AAPL': return aapl_info
            if market == 'MSFT': return msft_info
            return None
            
        self.mock_state_manager.get_asset_info.side_effect = get_asset_info_side_effect
        
        # Mock execution methods
        self.manager._execute_partial_sell = MagicMock()
        self.manager._execute_buy_order = MagicMock()
        
        # Run rebalancing check
        self.manager._check_portfolio_rebalancing()
        
        # Verify no trades
        self.manager._execute_partial_sell.assert_not_called()
        self.manager._execute_buy_order.assert_not_called()

if __name__ == '__main__':
    unittest.main()
