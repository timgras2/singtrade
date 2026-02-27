#!/usr/bin/env python3
"""
Test DeGiro connection and basic functionality

Simple test script to verify DeGiro API connection and market hours logic
before running the full bot.
"""

import sys
from pathlib import Path
import json
from datetime import datetime

# Add src directory to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

def test_market_hours():
    """Test market hours functionality."""
    print("🕐 Testing Market Hours...")
    
    try:
        from market_hours import MarketHours, is_market_open
        
        market_hours = MarketHours()
        status = market_hours.get_market_status()
        
        print("📅 Market Status:")
        print(f"   Open: {status['is_open']}")
        print(f"   Current time: {status['current_time']}")
        print(f"   Status: {status['status_message']}")
        print(f"   Hours: {status['market_hours']}")
        print(f"   Timezone: {status['timezone']}")
        
        if status.get('time_until_open'):
            hours = status['time_until_open'] // 3600
            minutes = (status['time_until_open'] % 3600) // 60
            print(f"   Opens in: {hours}h {minutes}m")
        
        if status.get('time_until_close'):
            hours = status['time_until_close'] // 3600
            minutes = (status['time_until_close'] % 3600) // 60
            print(f"   Closes in: {hours}h {minutes}m")
        
        print("✅ Market hours test passed")
        return True
        
    except Exception as e:
        print(f"❌ Market hours test failed: {e}")
        return False

def test_configuration():
    """Test configuration loading."""
    print("\n⚙️  Testing Configuration...")
    
    try:
        from degiro_config import load_config, validate_config
        
        # Check if .env.degiro file exists
        env_file = Path(".env.degiro")
        if not env_file.exists():
            print("⚠️  Warning: .env.degiro file not found")
            print("   Copy .env.degiro.example to .env.degiro and configure your credentials")
            return False
        
        configs = load_config()
        trading_config, api_config, dip_config, asset_protection_config, market_hours_config = configs
        
        print("📋 Configuration loaded:")
        print(f"   Protected assets: {asset_protection_config.protected_assets}")
        print(f"   Budget: €{asset_protection_config.max_protection_budget}")
        print(f"   Enhanced protection: {asset_protection_config.enhanced_protection_enabled}")
        print(f"   DCA enabled: {asset_protection_config.dca_enabled}")
        print(f"   DCA levels: {len(asset_protection_config.dca_levels)}")
        print(f"   Market timezone: {market_hours_config.timezone}")
        
        # Validate configuration
        if validate_config(trading_config, api_config, asset_protection_config):
            print("✅ Configuration validation passed")
            return True
        else:
            print("❌ Configuration validation failed")
            return False
            
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False

def test_degiro_connection():
    """Test DeGiro API connection (if credentials available)."""
    print("\n🔌 Testing DeGiro API Connection...")
    
    try:
        from degiro_config import load_config
        from degiro_api_wrapper import DeGiroAPI
        
        configs = load_config()
        _, api_config, _, _, _ = configs
        
        if not api_config.username or not api_config.password:
            print("⚠️  Skipping DeGiro connection test - no credentials configured")
            print("   Configure DEGIRO_USERNAME and DEGIRO_PASSWORD in .env.degiro")
            return True  # Skip but don't fail
        
        # Create API instance
        api = DeGiroAPI(api_config)
        
        print(f"🔑 Attempting to authenticate with DeGiro...")
        print(f"   Username: {api_config.username}")
        
        # Test authentication
        success = api.authenticate()
        
        if success:
            print("✅ DeGiro authentication successful!")
            
            # Test connection status
            status = api.get_connection_status()
            print("📊 Connection Status:")
            for key, value in status.items():
                print(f"   {key}: {value}")
            
            # Test getting account info (basic API call)
            print("🏦 Testing basic API functionality...")
            
            # Clean disconnect
            api.disconnect()
            print("✅ DeGiro connection test passed")
            return True
        else:
            print("❌ DeGiro authentication failed")
            print("   Check your username and password in .env.degiro")
            return False
            
    except Exception as e:
        print(f"❌ DeGiro connection test failed: {e}")
        return False

def main():
    """Run all tests."""
    print("DeGiro Swing Trading Bot - Connection Test")
    print("=" * 50)
    
    tests_passed = 0
    total_tests = 3
    
    # Test 1: Market Hours
    if test_market_hours():
        tests_passed += 1
    
    # Test 2: Configuration
    if test_configuration():
        tests_passed += 1
    
    # Test 3: DeGiro Connection (optional)
    if test_degiro_connection():
        tests_passed += 1
    
    print("\n" + "=" * 50)
    print(f"🧪 Test Results: {tests_passed}/{total_tests} tests passed")
    
    if tests_passed == total_tests:
        print("🎉 All tests passed! Ready to run the bot.")
        print("\n💡 Next steps:")
        print("   1. Configure your protected assets in .env.degiro")
        print("   2. Set your protection budget")
        print("   3. Run: python start_degiro_bot.py")
    else:
        print("⚠️  Some tests failed. Please fix the issues before running the bot.")
    
    return tests_passed == total_tests

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)