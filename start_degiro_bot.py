#!/usr/bin/env python3
"""
DeGiro Swing Trading Bot Launcher

Simple launcher script for the DeGiro swing trading bot.
Handles Python path setup and provides a clean entry point.
"""

import sys
from pathlib import Path

# Add src directory to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

if __name__ == "__main__":
    # Import and run the main bot
    from degiro_swing_bot import main
    main()