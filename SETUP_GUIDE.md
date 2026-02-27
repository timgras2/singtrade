# DeGiro Swing Trading Bot - Setup Guide

## Quick Setup (3 Steps)

### 1. Install Dependencies
```bash
cd "C:\Users\tgra\OneDrive - Superp Technology Consultants B.V\Prive\AI\Claude Code\DeGiro_Swing_Trading"
pip install -r requirements.txt
```

### 2. Copy Shared Components
```bash
python copy_shared_components.py
```

### 3. Configure Environment
```bash
# Copy the example file
copy .env.degiro.example .env.degiro

# Edit .env.degiro with your settings:
DEGIRO_USERNAME=your_username
DEGIRO_PASSWORD=your_password
PROTECTED_ASSETS=AAPL,MSFT,GOOGL
MAX_PROTECTION_BUDGET=1000.0
```

## Test Before Running

```bash
# Test connection and configuration
python test_connection.py

# Should show:
# ✅ Market hours test passed
# ✅ Configuration validation passed  
# ✅ DeGiro connection test passed
```

## Start the Bot

```bash
# Run the swing trading bot
python start_degiro_bot.py
```

## Expected Output

```
🤖 DeGiro Swing Trading Bot is now active...
💰 Max protection budget: €1000.0
🔄 Checking every 30 seconds
📅 Market hours: 09:00-17:30 Europe/Amsterdam
🟢 Market status: Market is OPEN for trading
🛡️  Asset protection: ENABLED
🔒 Protected assets: AAPL, MSFT, GOOGL
📈 Enhanced trailing protection: ENABLED
📊 DCA levels: -10%, -20%, -30%
🔌 DeGiro API: ✅ Connected
------------------------------------------------------------
🟢 09:45:23 | Market OPENED - Asset protection active
🕐 09:47:23 | ✅ Bot running | 🛡️  Protecting 3 assets | Scan #4
```

## Key Features Working

- **Market Hours Awareness**: Only trades during 9:00-17:30 European hours
- **Asset Protection**: Monitors your AAPL, MSFT, GOOGL positions
- **DCA Buying**: Automatically buys dips at -10%, -20%, -30%
- **Trailing Profits**: Takes profits as prices rise with dynamic buybacks
- **Stop Losses**: 12% dynamic stop loss, 20% emergency stop

## Configuration Options

### Conservative Settings (Recommended)
```bash
TRAILING_START_GAIN_PCT=8.0      # Start trailing at +8%
TRAILING_DISTANCE_PCT=5.0        # Trail 5% below highest
DCA_LEVELS=10:0.4,20:0.4,30:0.2  # Conservative DCA levels
BASE_STOP_LOSS_PCT=12.0          # 12% stop loss
```

### Aggressive Settings (Higher Risk)
```bash
TRAILING_START_GAIN_PCT=5.0      # Start trailing at +5%
TRAILING_DISTANCE_PCT=3.0        # Tighter trailing
DCA_LEVELS=5:0.3,15:0.4,25:0.3   # More aggressive DCA
BASE_STOP_LOSS_PCT=8.0           # Tighter stop loss
```

## Safety Features

- **Market Hours Only**: No overnight positions
- **Daily Budget Limits**: Won't exceed €1000/day
- **Emergency Stops**: Hard stop at -20% loss
- **Circuit Breakers**: API failure protection
- **State Persistence**: Recovers after restarts

## Monitoring

Bot creates logs in `logs/degiro_trading.log`:
```
2024-01-15 10:30:45 - AssetProtectionManager - INFO - DCA opportunity: AAPL level 1 at 10.2% drop
2024-01-15 10:30:46 - AssetProtectionManager - INFO - Executed dca_buy for AAPL: €400 at €150.50
```

## Troubleshooting

### DeGiro Authentication Failed
- Check username/password in `.env.degiro`
- Verify DeGiro account is active
- Check for 2FA requirements

### "Market is Closed" 
- Bot waits for market hours (9:00-17:30)
- Check timezone setting: `MARKET_TIMEZONE=Europe/Amsterdam`

### No Protected Assets Found
- Verify you own the stocks listed in `PROTECTED_ASSETS`
- Check stock symbols (use AAPL not APPLE)

### API Connection Issues
- DeGiro API is unofficial and may be unstable
- Try restarting the bot if connection fails
- Check DeGiro server status

## Next Steps

1. **Start Small**: Begin with €100-200 budget
2. **Monitor Closely**: Watch first few trades carefully  
3. **Tune Parameters**: Adjust based on your risk tolerance
4. **Scale Up**: Increase budget once comfortable

The bot reuses 90% of the proven crypto bot logic - just adapted for stock trading with market hours awareness!