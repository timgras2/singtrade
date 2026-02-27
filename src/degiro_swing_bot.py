#!/usr/bin/env python3
"""
DeGiro Swing Trading Bot - Main orchestrator

Adapted from crypto bot main.py for stock/ETF swing trading on DeGiro.
Reuses existing asset protection logic with market hours awareness.
"""

import logging
import signal
import time
from pathlib import Path
import sys

# Add shared components to path
sys.path.insert(0, str(Path(__file__).parent / "shared"))

from degiro_config import load_config, validate_config
from degiro_api_wrapper import DeGiroAPI
from market_hours import MarketHours, is_market_open
from asset_protection_manager import AssetProtectionManager

logger = logging.getLogger(__name__)


class DeGiroSwingBot:
    """
    Main DeGiro swing trading bot orchestrator.
    
    Focuses on asset protection for existing stock/ETF positions:
    - Protects holdings with dynamic stop-losses
    - Implements DCA buying on significant dips  
    - Takes trailing profits with dynamic buybacks
    - Respects market hours and trading sessions
    """
    
    def __init__(self) -> None:
        # Load configuration
        configs = load_config()
        self.trading_config, self.api_config, _, self.asset_protection_config, self.market_hours_config = configs
        
        # Validate configuration
        if not validate_config(self.trading_config, self.api_config, self.asset_protection_config):
            raise ValueError("Configuration validation failed")
        
        # Initialize DeGiro API
        self.api = DeGiroAPI(self.api_config)
        
        # Initialize market hours manager
        self.market_hours = MarketHours(
            timezone=self.market_hours_config.timezone,
            start_hour=self.market_hours_config.trading_start_hour,
            end_hour=self.market_hours_config.trading_end_hour,
            start_minute=self.market_hours_config.trading_start_minute,
            end_minute=self.market_hours_config.trading_end_minute
        )
        
        # Initialize asset protection manager (only if enabled)
        self.asset_protection_manager = None
        if self.asset_protection_config.enabled:
            try:
                data_dir = Path("data")
                self.asset_protection_manager = AssetProtectionManager(
                    api=self.api,
                    config=self.asset_protection_config,
                    trading_config=self.trading_config,
                    data_dir=data_dir,
                    check_interval=30,  # Check every 30 seconds
                    market_open_checker=self.market_hours.is_market_open
                )
                logger.info("Asset protection manager initialized")
            except Exception as e:
                logger.error(f"Failed to initialize asset protection manager: {e}")
                self.asset_protection_config.enabled = False
        
        # Bot state
        self.running = True
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self.handle_shutdown)
        signal.signal(signal.SIGTERM, self.handle_shutdown)
        
        logger.info("DeGiroSwingBot initialized successfully")
    
    def authenticate_api(self) -> bool:
        """Authenticate with DeGiro API."""
        try:
            success = self.api.authenticate()
            if success:
                logger.info("✅ DeGiro API authentication successful")
                return True
            else:
                logger.error("❌ DeGiro API authentication failed")
                return False
        except Exception as e:
            logger.error(f"DeGiro API authentication error: {e}")
            return False
    
    def handle_shutdown(self, signum, frame) -> None:
        """Handle shutdown signals."""
        print("\n🛑 SHUTDOWN REQUESTED - Cleaning up safely...")
        logger.info("Received shutdown signal. Cleaning up...")
        self.running = False
    
    def shutdown(self) -> None:
        """Perform cleanup operations."""
        print("🔄 Preparing for graceful shutdown...")
        logger.info("Shutting down DeGiro swing bot...")
        
        # Stop asset protection service
        if self.asset_protection_manager:
            self.asset_protection_manager.stop()
            print("🛡️  Asset protection monitoring stopped")
        
        # Disconnect from DeGiro API
        try:
            self.api.disconnect()
            print("🔌 Disconnected from DeGiro API")
        except Exception as e:
            logger.warning(f"Error disconnecting from DeGiro: {e}")
        
        print("✅ Bot shutdown complete")
        logger.info("DeGiro swing bot shutdown complete")
    
    def run(self) -> None:
        """Main bot loop."""
        logger.info("Starting DeGiro swing trading bot...")
        
        # Authenticate with DeGiro
        if not self.authenticate_api():
            raise RuntimeError("Failed to authenticate with DeGiro API")
        
        # Display startup information
        self._display_startup_info()
        
        # Start asset protection service if enabled
        if self.asset_protection_manager:
            self.asset_protection_manager.start()
            print("🛡️  Asset protection service started")
        
        print("-" * 60)
        
        # Main monitoring loop
        scan_count = 0
        last_market_status = None
        
        while self.running:
            try:
                scan_count += 1
                current_time = time.strftime("%H:%M:%S")
                market_status = self.market_hours.get_market_status()
                
                # Show market status changes
                if market_status['is_open'] != last_market_status:
                    if market_status['is_open']:
                        print(f"🟢 {current_time} | Market OPENED - Asset protection active")
                        logger.info("Market opened - asset protection monitoring active")
                    else:
                        print(f"🔴 {current_time} | Market CLOSED - {market_status['status_message']}")
                        logger.info(f"Market closed - {market_status['status_message']}")
                    last_market_status = market_status['is_open']
                
                # Show periodic status (every 2 minutes during market hours, every 10 minutes when closed)
                status_interval = 4 if market_status['is_open'] else 20  # 4 * 30sec = 2min, 20 * 30sec = 10min
                
                if scan_count % status_interval == 1:
                    if market_status['is_open']:
                        protected_count = len(self.asset_protection_config.protected_assets)
                        print(f"🕐 {current_time} | ✅ Bot running | 🛡️  Protecting {protected_count} assets | Scan #{scan_count}")
                    else:
                        # Show time until market opens
                        if market_status.get('time_until_open'):
                            hours = market_status['time_until_open'] // 3600
                            minutes = (market_status['time_until_open'] % 3600) // 60
                            print(f"🕐 {current_time} | ⏰ Market opens in {hours}h {minutes}m | Scan #{scan_count}")
                        else:
                            print(f"🕐 {current_time} | ⏸️  Market closed | Scan #{scan_count}")
                
                # Sleep with interruptible pattern
                for _ in range(self.trading_config.check_interval):
                    if not self.running:
                        break
                    time.sleep(1)
                
            except Exception as e:
                print(f"🚨 ERROR in main loop: {str(e)}")
                logger.exception(f"Error in main loop: {str(e)}")
                
                # Use interruptible sleep for error retry delay
                for _ in range(self.trading_config.retry_delay):
                    if not self.running:
                        break
                    time.sleep(1)
    
    def _display_startup_info(self) -> None:
        """Display bot startup information."""
        print("🤖 DeGiro Swing Trading Bot is now active...")
        print(f"💰 Max protection budget: €{self.asset_protection_config.max_protection_budget}")
        print(f"🔄 Checking every {self.trading_config.check_interval} seconds")
        
        # Market hours info
        market_status = self.market_hours.get_market_status()
        print(f"📅 Market hours: {market_status['market_hours']} {market_status['timezone']}")
        print(f"🟢 Market status: {market_status['status_message']}")
        
        # Asset protection status
        if self.asset_protection_config.enabled:
            print(f"🛡️  Asset protection: ENABLED")
            if self.asset_protection_config.protected_assets:
                assets_str = ", ".join(self.asset_protection_config.protected_assets)
                print(f"🔒 Protected assets: {assets_str}")
                print(f"💰 Protection budget: €{self.asset_protection_config.max_protection_budget}")
            
            # Enhanced protection features
            if self.asset_protection_config.enhanced_protection_enabled:
                print(f"📈 Enhanced trailing protection: ENABLED")
                print(f"   Start trailing: +{self.asset_protection_config.trailing_start_gain_pct}%")
                print(f"   Trailing distance: {self.asset_protection_config.trailing_distance_pct}%")
                print(f"   Buyback tolerance: {self.asset_protection_config.buyback_tolerance_pct}%")
            
            # DCA levels
            if self.asset_protection_config.dca_enabled and self.asset_protection_config.dca_levels:
                dca_str = ", ".join([f"-{level.threshold_pct}%" for level in self.asset_protection_config.dca_levels])
                print(f"📊 DCA levels: {dca_str}")
            
            # Stop losses
            print(f"🛑 Stop loss: {self.asset_protection_config.base_stop_loss_pct}%")
            print(f"🚨 Emergency stop: {self.asset_protection_config.emergency_stop_loss_pct}%")
        else:
            print(f"🛡️  Asset protection: DISABLED")
        
        # API status
        connection_status = self.api.get_connection_status()
        print(f"🔌 DeGiro API: {'✅ Connected' if connection_status['authenticated'] else '❌ Not connected'}")


def main() -> None:
    """Entry point for the DeGiro swing trading bot."""
    # Configure logging
    logs_dir = Path(__file__).parent.parent / "logs"
    logs_dir.mkdir(exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(logs_dir / 'degiro_trading.log'),
            logging.StreamHandler()
        ]
    )
    
    print("Initializing DeGiro Swing Trading Bot...")
    
    try:
        bot = DeGiroSwingBot()
        print("✅ Bot initialized successfully")
        
        # Check market status before starting
        market_status = bot.market_hours.get_market_status()
        if not market_status['is_open']:
            print(f"ℹ️  Note: Market is currently closed - {market_status['status_message']}")
            if market_status.get('time_until_open'):
                hours = market_status['time_until_open'] // 3600
                minutes = (market_status['time_until_open'] % 3600) // 60
                print(f"📅 Market opens in {hours}h {minutes}m")
        
        bot.run()
        
    except KeyboardInterrupt:
        print("\n⌨️  Keyboard interrupt received")
        logger.info("KeyboardInterrupt received.")
    except Exception as e:
        print(f"\n🚨 Unexpected error: {e}")
        logger.exception("Unexpected error in main")
    finally:
        if 'bot' in locals():
            bot.shutdown()


if __name__ == '__main__':
    main()
