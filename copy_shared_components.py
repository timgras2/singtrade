#!/usr/bin/env python3
"""
Copy shared components from crypto bot to DeGiro swing trader
"""

import shutil
from pathlib import Path

# Define paths
crypto_src = Path("../crypto_bot_main/src")
degiro_shared = Path("src/shared")

# Ensure shared directory exists
degiro_shared.mkdir(exist_ok=True)

# Components to copy
components = [
    "asset_protection_manager.py",
    "protected_asset_state.py", 
    "volatility_calculator.py",
    "circuit_breaker.py",
    "enhanced_asset_protection.py"
]

print("Copying shared components from crypto bot...")

for component in components:
    src_file = crypto_src / component
    dst_file = degiro_shared / component
    
    if src_file.exists():
        shutil.copy2(src_file, dst_file)
        print(f"✅ Copied {component}")
    else:
        print(f"❌ Source file not found: {src_file}")

print("\n🔧 Components copied! You may need to update imports in the shared files.")
print("   Change imports from 'config' to 'degiro_config'")
print("   Change imports from 'requests_handler' to 'degiro_api_wrapper'")