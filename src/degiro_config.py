#!/usr/bin/env python3
"""
DeGiro Configuration - Stock/ETF specific configuration system

Adapts the crypto bot configuration system for stock trading with DeGiro.
Reuses existing configuration structure with stock-specific defaults.
"""

import os
import logging
from dataclasses import dataclass
from decimal import Decimal
from typing import List, Dict, Optional
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env.degiro")
except ImportError:
    logging.warning("python-dotenv not available")

logger = logging.getLogger(__name__)


@dataclass
class DeGiroAPIConfig:
    """DeGiro API connection configuration."""
    username: str
    password: str
    user_token: Optional[str] = None
    totp_secret_key: Optional[str] = None
    timeout: int = 30
    max_retries: int = 3
    retry_delay: int = 5


@dataclass
class TradingConfig:
    """Stock trading configuration - adapted from crypto bot."""
    max_trade_amount: float = 500.0  # Conservative for stocks
    min_profit_pct: float = 12.0     # Higher stop loss for stocks
    trailing_pct: float = 5.0        # Trailing stop percentage
    check_interval: int = 30         # Check every 30 seconds
    max_retries: int = 3
    retry_delay: int = 5
    operator_id: int = 1001          # Required for order tracking


@dataclass 
class DipLevel:
    """DCA level configuration."""
    threshold_pct: float
    capital_allocation: float


@dataclass
class ProfitLevel:
    """Profit taking level configuration."""
    threshold_pct: float
    position_allocation: float


@dataclass
class SwingLevel:
    """Swing trading level configuration."""
    threshold_pct: float
    action: str  # 'sell' or 'rebuy'
    allocation: float  # For sell: % of position, For rebuy: % of cash reserve


@dataclass
class DynamicRebuyConfig:
    """Configuration for dynamic rebuy system."""
    enabled: bool = True
    min_recovery_threshold_pct: Decimal = Decimal('15.0')  # Minimum drop to track
    recovery_bounce_pct: Decimal = Decimal('8.0')          # Bounce % to trigger rebuy
    recovery_rebuy_allocation: Decimal = Decimal('0.3')    # Portion of cash to use


@dataclass
class AssetProtectionConfig:
    """Asset protection configuration for stocks/ETFs."""
    enabled: bool = True
    protected_assets: List[str] = None
    max_protection_budget: float = 1000.0
    
    # Enhanced trailing protection (conservative for stocks)
    enhanced_protection_enabled: bool = True
    trailing_start_gain_pct: float = 8.0     # Start trailing at +8%
    trailing_distance_pct: float = 5.0       # Trail 5% below highest
    trailing_increment_pct: float = 3.0      # Sell 3% per trigger
    buyback_tolerance_pct: float = 4.0       # Buy within 4% of sell price
    min_trade_value_eur: float = 50.0        # Higher minimum for stocks
    
    # DCA configuration
    dca_enabled: bool = True
    dca_levels: List[DipLevel] = None
    
    # Directional DCA (smart timing based on momentum)
    directional_dca_enabled: bool = True
    dca_momentum_hours: int = 1              # Hours to look back for momentum
    dca_falling_multiplier: float = 0.5      # Reduce DCA amount when falling through level
    dca_bouncing_multiplier: float = 1.5     # Increase DCA amount when bouncing off level
    dca_momentum_threshold: float = 0.5      # Minimum % momentum to trigger bouncing logic
    
    # Traditional profit taking
    profit_taking_enabled: bool = False
    profit_levels: List[ProfitLevel] = None
    
    # Risk management
    base_stop_loss_pct: float = 12.0         # Conservative stop loss
    emergency_stop_loss_pct: float = 20.0    # Emergency threshold
    volatility_multiplier: float = 1.5
    volatility_window_hours: int = 24
    
    # Swing trading configuration
    swing_trading_enabled: bool = False
    swing_levels: List[SwingLevel] = None
    swing_cash_reserve_pct: float = 85.0     # % of sell proceeds to reserve for rebuy
    max_position_multiplier: float = 2.0     # Max 2x original position size
    position_size_check_enabled: bool = True # Enable position size monitoring
    loss_circuit_breaker_pct: float = 15.0  # Stop all buying if loss exceeds this %
    circuit_breaker_enabled: bool = True     # Enable loss circuit breaker
    
    # Dynamic Recovery Rebuy System
    dynamic_rebuy_enabled: bool = True
    dynamic_rebuy_config: DynamicRebuyConfig = None
    
    # Portfolio management
    rebalancing_enabled: bool = False
    target_allocations: Dict[str, float] = None
    max_daily_trades: int = 10
    rebalancing_threshold_pct: float = 5.0
    
    def __post_init__(self):
        if self.protected_assets is None:
            self.protected_assets = []
        if self.dca_levels is None:
            # Conservative DCA levels for stocks
            self.dca_levels = [
                DipLevel(10.0, 0.4),  # -10%: 40% of budget
                DipLevel(20.0, 0.4),  # -20%: 40% of budget  
                DipLevel(30.0, 0.2)   # -30%: 20% of budget
            ]
        if self.profit_levels is None:
            self.profit_levels = [
                ProfitLevel(15.0, 0.25),  # +15%: sell 25%
                ProfitLevel(30.0, 0.50)   # +30%: sell 50%
            ]
        if self.target_allocations is None:
            self.target_allocations = {}
        if self.swing_levels is None:
            # Protective swing trading levels - avoid conflicts with DCA
            self.swing_levels = [
                SwingLevel(5.0, 'sell', 0.15),   # -5%: sell 15% (reduce exposure early)
                SwingLevel(8.0, 'sell', 0.20),   # -8%: sell 20% (before -10% DCA level)
                SwingLevel(30.0, 'rebuy', 0.40), # -30%: rebuy 40% (after major drop)
                SwingLevel(40.0, 'rebuy', 0.60)  # -40%: rebuy 60% (confirmed bottom)
            ]
        if self.dynamic_rebuy_config is None:
            self.dynamic_rebuy_config = DynamicRebuyConfig()


@dataclass
class MarketHoursConfig:
    """Market hours configuration."""
    timezone: str = "Europe/Amsterdam"
    trading_start_hour: int = 9
    trading_end_hour: int = 17
    trading_start_minute: int = 0
    trading_end_minute: int = 30
    trade_premarket: bool = False
    trade_afterhours: bool = False


def load_config() -> tuple[TradingConfig, DeGiroAPIConfig, None, AssetProtectionConfig, MarketHoursConfig]:
    """
    Load DeGiro configuration from environment variables.
    
    Returns tuple compatible with crypto bot: (trading, api, dip, asset_protection, market_hours)
    Note: dip config is None as it's integrated into asset protection for stocks
    """
    try:
        # DeGiro API Configuration
        api_config = DeGiroAPIConfig(
            username=os.getenv("DEGIRO_USERNAME", ""),
            password=os.getenv("DEGIRO_PASSWORD", ""),
            user_token=os.getenv("DEGIRO_USER_TOKEN"),
            totp_secret_key=os.getenv("DEGIRO_TOTP_SECRET_KEY"),
            timeout=int(os.getenv("API_TIMEOUT", "30")),
            max_retries=int(os.getenv("MAX_RETRIES", "3")),
            retry_delay=int(os.getenv("RETRY_DELAY", "5"))
        )
        
        if not api_config.username or not api_config.password:
            raise ValueError("DEGIRO_USERNAME and DEGIRO_PASSWORD are required")
        
        # Trading Configuration
        trading_config = TradingConfig(
            max_trade_amount=float(os.getenv("MAX_PROTECTION_BUDGET", "1000.0")),
            min_profit_pct=float(os.getenv("BASE_STOP_LOSS_PCT", "12.0")),
            trailing_pct=float(os.getenv("TRAILING_DISTANCE_PCT", "5.0")),
            check_interval=int(os.getenv("CHECK_INTERVAL", "30")),
            max_retries=int(os.getenv("MAX_RETRIES", "3")),
            retry_delay=int(os.getenv("RETRY_DELAY", "5")),
            operator_id=int(os.getenv("OPERATOR_ID", "1001"))
        )
        
        # Asset Protection Configuration
        protected_assets_str = os.getenv("PROTECTED_ASSETS", "")
        protected_assets = [asset.strip().upper() for asset in protected_assets_str.split(",") if asset.strip()]
        
        # Parse DCA levels
        dca_levels = []
        dca_levels_str = os.getenv("DCA_LEVELS", "10:0.4,20:0.4,30:0.2")
        if dca_levels_str:
            for level_str in dca_levels_str.split(","):
                if ":" in level_str:
                    threshold, allocation = level_str.strip().split(":")
                    dca_levels.append(DipLevel(
                        threshold_pct=float(threshold),
                        capital_allocation=float(allocation)
                    ))
        
        # Parse profit levels
        profit_levels = []
        profit_levels_str = os.getenv("PROFIT_TAKING_LEVELS", "")
        if profit_levels_str:
            for level_str in profit_levels_str.split(","):
                if ":" in level_str:
                    threshold, allocation = level_str.strip().split(":")
                    profit_levels.append(ProfitLevel(
                        threshold_pct=float(threshold),
                        position_allocation=float(allocation)
                    ))
        
        # Parse target allocations
        target_allocations = {}
        allocations_str = os.getenv("TARGET_ALLOCATIONS", "")
        if allocations_str and allocations_str.strip():
            for allocation_str in allocations_str.split(","):
                if ":" in allocation_str:
                    parts = allocation_str.strip().split(":")
                    if len(parts) >= 2:
                        symbol = parts[0].strip()
                        percentage_str = parts[1].strip()
                        # Remove any comments (text after #)
                        if '#' in percentage_str:
                            percentage_str = percentage_str.split('#')[0].strip()
                        if symbol and percentage_str:
                            try:
                                target_allocations[symbol.upper()] = float(percentage_str)
                            except ValueError as e:
                                logger.warning(f"Invalid allocation for {symbol}: {percentage_str} - {e}")
        
        # Parse swing levels
        swing_levels = []
        swing_levels_str = os.getenv("SWING_LEVELS", "")
        if swing_levels_str:
            for level_str in swing_levels_str.split(","):
                if ":" in level_str:
                    parts = level_str.strip().split(":")
                    if len(parts) == 3:
                        threshold, action, allocation = parts
                        swing_levels.append(SwingLevel(
                            threshold_pct=float(threshold),
                            action=action.strip(),
                            allocation=float(allocation)
                        ))
        
        # Dynamic rebuy configuration
        dynamic_rebuy_config = DynamicRebuyConfig(
            enabled=os.getenv("RECOVERY_REBUY_ENABLED", "true").lower() == "true",
            min_recovery_threshold_pct=Decimal(os.getenv("MIN_RECOVERY_THRESHOLD_PCT", "15.0")),
            recovery_bounce_pct=Decimal(os.getenv("RECOVERY_BOUNCE_PCT", "8.0")),
            recovery_rebuy_allocation=Decimal(os.getenv("RECOVERY_REBUY_ALLOCATION", "0.3"))
        )

        asset_protection_config = AssetProtectionConfig(
            enabled=os.getenv("ASSET_PROTECTION_ENABLED", "true").lower() == "true",
            protected_assets=protected_assets,
            max_protection_budget=float(os.getenv("MAX_PROTECTION_BUDGET", "1000.0")),
            
            enhanced_protection_enabled=os.getenv("ENHANCED_PROTECTION_ENABLED", "true").lower() == "true",
            trailing_start_gain_pct=float(os.getenv("TRAILING_START_GAIN_PCT", "8.0")),
            trailing_distance_pct=float(os.getenv("TRAILING_DISTANCE_PCT", "5.0")),
            trailing_increment_pct=float(os.getenv("TRAILING_INCREMENT_PCT", "3.0")),
            buyback_tolerance_pct=float(os.getenv("BUYBACK_TOLERANCE_PCT", "4.0")),
            min_trade_value_eur=float(os.getenv("MIN_TRADE_VALUE_EUR", "50.0")),
            
            dca_enabled=os.getenv("DCA_ENABLED", "true").lower() == "true",
            dca_levels=dca_levels,
            
            directional_dca_enabled=os.getenv("DIRECTIONAL_DCA_ENABLED", "true").lower() == "true",
            dca_momentum_hours=int(os.getenv("DCA_MOMENTUM_HOURS", "1")),
            dca_falling_multiplier=float(os.getenv("DCA_FALLING_MULTIPLIER", "0.5")),
            dca_bouncing_multiplier=float(os.getenv("DCA_BOUNCING_MULTIPLIER", "1.5")),
            dca_momentum_threshold=float(os.getenv("DCA_MOMENTUM_THRESHOLD", "0.5")),
            
            profit_taking_enabled=os.getenv("PROFIT_TAKING_ENABLED", "false").lower() == "true",
            profit_levels=profit_levels,
            
            base_stop_loss_pct=float(os.getenv("BASE_STOP_LOSS_PCT", "12.0")),
            emergency_stop_loss_pct=float(os.getenv("EMERGENCY_STOP_LOSS_PCT", "20.0")),
            volatility_multiplier=float(os.getenv("VOLATILITY_MULTIPLIER", "1.5")),
            volatility_window_hours=int(os.getenv("VOLATILITY_WINDOW_HOURS", "24")),
            
            swing_trading_enabled=os.getenv("SWING_TRADING_ENABLED", "false").lower() == "true",
            swing_levels=swing_levels,
            swing_cash_reserve_pct=float(os.getenv("SWING_CASH_RESERVE_PCT", "85.0")),
            max_position_multiplier=float(os.getenv("MAX_POSITION_MULTIPLIER", "2.0")),
            position_size_check_enabled=os.getenv("POSITION_SIZE_CHECK_ENABLED", "true").lower() == "true",
            loss_circuit_breaker_pct=float(os.getenv("LOSS_CIRCUIT_BREAKER_PCT", "15.0")),
            circuit_breaker_enabled=os.getenv("CIRCUIT_BREAKER_ENABLED", "true").lower() == "true",
            
            dynamic_rebuy_enabled=os.getenv("RECOVERY_REBUY_ENABLED", "true").lower() == "true",
            dynamic_rebuy_config=dynamic_rebuy_config,
            
            rebalancing_enabled=os.getenv("REBALANCING_ENABLED", "false").lower() == "true",
            target_allocations=target_allocations,
            max_daily_trades=int(os.getenv("MAX_DAILY_TRADES", "10")),
            rebalancing_threshold_pct=float(os.getenv("REBALANCING_THRESHOLD_PCT", "5.0"))
        )
        
        # Market Hours Configuration
        market_hours_config = MarketHoursConfig(
            timezone=os.getenv("MARKET_TIMEZONE", "Europe/Amsterdam"),
            trading_start_hour=int(os.getenv("TRADING_START_HOUR", "9")),
            trading_end_hour=int(os.getenv("TRADING_END_HOUR", "17")),
            trading_start_minute=int(os.getenv("TRADING_START_MINUTE", "0")),
            trading_end_minute=int(os.getenv("TRADING_END_MINUTE", "30")),
            trade_premarket=os.getenv("TRADE_PREMARKET", "false").lower() == "true",
            trade_afterhours=os.getenv("TRADE_AFTERHOURS", "false").lower() == "true"
        )
        
        logger.info("Configuration loaded successfully")
        logger.info(f"Protected assets: {protected_assets}")
        logger.info(f"Max protection budget: €{asset_protection_config.max_protection_budget}")
        logger.info(f"Market hours: {market_hours_config.trading_start_hour:02d}:{market_hours_config.trading_start_minute:02d}-{market_hours_config.trading_end_hour:02d}:{market_hours_config.trading_end_minute:02d} {market_hours_config.timezone}")
        
        # Return tuple compatible with crypto bot (dip_config is None for stocks)
        return trading_config, api_config, None, asset_protection_config, market_hours_config
        
    except Exception as e:
        logger.error(f"Configuration loading failed: {e}")
        raise


def validate_config(trading_config: TradingConfig, api_config: DeGiroAPIConfig, 
                   asset_protection_config: AssetProtectionConfig) -> bool:
    """Validate configuration parameters."""
    try:
        # Validate API credentials
        if not api_config.username or not api_config.password:
            logger.error("DeGiro credentials are required")
            return False
        
        # Validate protected assets
        if asset_protection_config.enabled and not asset_protection_config.protected_assets:
            logger.error("Protected assets list cannot be empty when asset protection is enabled")
            return False
        
        # Validate budget
        if asset_protection_config.max_protection_budget <= 0:
            logger.error("Max protection budget must be positive")
            return False
        
        # Validate DCA levels
        if asset_protection_config.dca_enabled:
            total_allocation = sum(level.capital_allocation for level in asset_protection_config.dca_levels)
            if abs(total_allocation - 1.0) > 0.01:  # Allow small floating point errors
                logger.warning(f"DCA allocations sum to {total_allocation:.2f}, should be 1.0")
        
        # Validate profit levels
        if asset_protection_config.profit_taking_enabled:
            for level in asset_protection_config.profit_levels:
                if level.position_allocation <= 0 or level.position_allocation > 1:
                    logger.error(f"Invalid profit level allocation: {level.position_allocation}")
                    return False
        
        # Validate stop loss percentages
        if asset_protection_config.base_stop_loss_pct <= 0:
            logger.error("Base stop loss percentage must be positive")
            return False
        
        if asset_protection_config.emergency_stop_loss_pct <= asset_protection_config.base_stop_loss_pct:
            logger.error("Emergency stop loss must be greater than base stop loss")
            return False
        
        logger.info("Configuration validation passed")
        return True
        
    except Exception as e:
        logger.error(f"Configuration validation failed: {e}")
        return False


if __name__ == "__main__":
    # Test configuration loading
    try:
        configs = load_config()
        trading_config, api_config, dip_config, asset_protection_config, market_hours_config = configs
        
        print("Configuration loaded successfully:")
        print(f"Protected assets: {asset_protection_config.protected_assets}")
        print(f"Budget: €{asset_protection_config.max_protection_budget}")
        print(f"DCA levels: {len(asset_protection_config.dca_levels)}")
        print(f"Market hours: {market_hours_config.timezone}")
        
        if validate_config(trading_config, api_config, asset_protection_config):
            print("Configuration validation passed")
        else:
            print("Configuration validation failed")
            
    except Exception as e:
        print(f"Configuration loading failed: {e}")