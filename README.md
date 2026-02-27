# DeGiro Swing Trading Bot

A swing trading bot for DeGiro that protects existing stock/ETF positions from sudden dips and automatically buys back during market dips.

## Overview

This bot reuses the proven asset protection architecture from the crypto trading bot, adapted for traditional securities trading on DeGiro. It provides:

- **Asset Protection**: Protects existing stock/ETF holdings with dynamic stop-losses
- **DCA Strategy**: Automatically buys dips at configured price levels  
- **Trailing Profits**: Gradually takes profits as prices rise with dynamic buybacks
- **Market Hours Awareness**: Only trades during market hours
- **Risk Management**: Circuit breakers, daily limits, emergency stops

## Project Structure

```
DeGiro_Swing_Trading/
├── src/
│   ├── degiro_api_wrapper.py          # DeGiro API adapter
│   ├── market_hours.py                # Trading hours validation
│   ├── degiro_config.py               # Stock-specific configuration
│   ├── degiro_swing_bot.py            # Main bot orchestrator
│   └── shared/                        # Reused crypto bot components
│       ├── asset_protection_manager.py
│       ├── protected_asset_state.py
│       ├── volatility_calculator.py
│       ├── circuit_breaker.py
│       └── enhanced_asset_protection.py
├── data/                              # Data storage directory
├── logs/                              # Logging output directory
├── copy_shared_components.py          # Utility to copy shared components
├── test_connection.py                 # Connection testing script
├── requirements.txt                   # Python dependencies
├── start_degiro_bot.py               # Launcher script
├── SETUP_GUIDE.md                    # Detailed setup instructions
└── ASSET_PROTECTION_UPGRADE_GUIDE.md # Asset protection upgrade guide
```

## Quick Start

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment**:
   ```bash
   # Create environment file from template (if available)
   # Edit .env.degiro with your DeGiro credentials and settings
   # See SETUP_GUIDE.md for detailed configuration instructions
   ```

3. **Test Connection** (Optional):
   ```bash
   python test_connection.py
   ```

4. **Run the Bot**:
   ```bash
   python start_degiro_bot.py
   ```

## Configuration

### Protected Assets
```bash
PROTECTED_ASSETS=AAPL,MSFT,GOOGL,SPY,QQQ  # Stocks/ETFs to protect
MAX_PROTECTION_BUDGET=1000.0              # Daily EUR budget for DCA
```

### Trading Parameters (Conservative for Stocks)
```bash
TRAILING_START_GAIN_PCT=8.0      # Start trailing at +8% gains
TRAILING_DISTANCE_PCT=5.0        # Trail 5% below highest price
DCA_LEVELS=10:0.4,20:0.4,30:0.2  # Buy dips at -10%, -20%, -30%
BASE_STOP_LOSS_PCT=12.0          # 12% stop loss threshold
```

### Market Hours
```bash
MARKET_TIMEZONE=Europe/Amsterdam
TRADING_START_HOUR=9             # 9:00 AM
TRADING_END_HOUR=17              # 5:00 PM
```

## Safety Features

- **Market Hours Only**: No overnight exposure
- **Circuit Breakers**: Prevent API cascade failures
- **Daily Limits**: Maximum trades and budget per day
- **Emergency Stops**: Hard stop-loss at 20% loss
- **Position Limits**: Controlled exposure per asset

## Implementation Status

- [x] Project structure
- [x] Core module framework (degiro_swing_bot.py, degiro_config.py)  
- [x] Configuration system with environment parsing
- [x] Market hours validation framework (market_hours.py)
- [x] Shared components integration (asset protection, volatility calculation)
- [x] Utility scripts (copy_shared_components.py, test_connection.py)
- [x] Documentation (SETUP_GUIDE.md, ASSET_PROTECTION_UPGRADE_GUIDE.md)
- [x] DeGiro API wrapper (implemented for degiro-connector v3.x)
- [ ] Complete bot integration and testing
- [ ] Production deployment testing

## Implementation Notes

### DeGiro API Integration (v3.x)
The DeGiro API wrapper has been implemented for degiro-connector v3.x, which uses an action-based system rather than direct method calls. Key differences from earlier versions:

- **Authentication**: Uses `Credentials` model with username, password, and optional TOTP secret
- **API Calls**: Uses `api.load('action_name')` to get action functions dynamically
- **Available Actions**: `product_search`, `get_account_overview`, `get_products_info`, `check_order`, `confirm_order`, etc.
- **Order Flow**: Requires two-step process: `check_order` then `confirm_order`

**Lesson Learned**: Always verify the actual API version and structure before implementing integrations. The original implementation assumed v2.x structure without checking the installed package version.

## Additional Resources

- **SETUP_GUIDE.md**: Detailed setup and configuration instructions
- **ASSET_PROTECTION_UPGRADE_GUIDE.md**: Guide for upgrading asset protection features
- **LESSONS_LEARNED.md**: API integration best practices and lessons from this project
- **copy_shared_components.py**: Utility for copying shared components from crypto bot
- **test_connection.py**: Script to test DeGiro API connection

## Risk Disclaimer

This software is for educational purposes. Trading involves risk of loss. Always test with small amounts first and understand the risks involved.