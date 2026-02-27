# Lessons Learned - API Integration Best Practices

This document captures important lessons learned during the development of this project to prevent similar issues in future integrations.

## Critical Mistake: Assuming API Structure Without Verification

### What Happened
During the initial implementation of the DeGiro API wrapper, I wrote code assuming the degiro-connector package used a v2.x API structure with direct method calls like:
- `trading_api.get_account_info()`
- `trading_api.search_products()`
- `trading_api.place_order()`

However, the actually installed package was degiro-connector v3.x (version 3.0.29), which uses a completely different action-based API structure:
- `trading_api.load('get_account_info')`
- `trading_api.load('product_search')`
- Two-step order process: `check_order` then `confirm_order`

### The Impact
- Configuration tests passed but API connection tests failed
- Significant development time wasted on debugging
- Had to completely rewrite the API wrapper implementation

### Root Cause
**I made assumptions about the API structure without first investigating the actual installed package.**

## Best Practices for API Integrations

### 1. **Always Check Package Version First**
Before writing any integration code:

```bash
pip show package-name
```

Check:
- Version number
- Dependencies
- Installation location

### 2. **Explore the API Structure Interactively**
Use Python REPL to explore the actual API:

```python
import package_name
print(dir(package_name))

# For classes
from package_name import APIClass
print(dir(APIClass))
help(APIClass.__init__)

# Test basic imports
try:
    from package_name.module import Class
    print("Import successful")
except ImportError as e:
    print(f"Import failed: {e}")
```

### 3. **Read Current Documentation**
- Always check the official documentation for the CURRENT version
- Don't rely on outdated examples or tutorials
- Look for migration guides if upgrading between major versions

### 4. **Test Authentication First**
Before implementing complex functionality:
1. Get basic authentication working
2. Test a simple API call
3. Verify the response structure

### 5. **Version Pin Your Dependencies**
In `requirements.txt`, specify exact versions:
```txt
# Bad
degiro-connector

# Good  
degiro-connector==3.0.29
```

### 6. **Document API Version Assumptions**
In your code comments and README:
- State which API version you're targeting
- Note any version-specific implementation details
- Include migration notes for version changes

## DeGiro-Connector Specific Lessons

### v2.x vs v3.x Key Differences

#### v2.x (Assumed - Incorrect)
```python
from degiro_connector.trading.api import API as TradingAPI
from degiro_connector.trading.models.trading_pb2 import Credentials

credentials = Credentials(username="user", password="pass")
api = TradingAPI(credentials=credentials)
result = api.get_account_info()  # Direct method call
```

#### v3.x (Actual - Correct)
```python
from degiro_connector.trading.api import API as TradingAPI  
from degiro_connector.trading.models.credentials import Credentials

credentials = Credentials(username="user", password="pass", totp_secret_key="secret")
api = TradingAPI(credentials=credentials)
action = api.load('get_account_info')  # Load action first
result = action()  # Then call it
```

### v3.x Available Actions
```python
api.action_list  # Shows all available actions
# ['get_account_info', 'get_account_overview', 'product_search', 
#  'check_order', 'confirm_order', 'get_products_info', ...]
```

## Implementation Recovery Strategy

When you discover an API version mismatch:

1. **Don't panic-rewrite everything** - Update incrementally
2. **Keep the same external interface** - Maintain compatibility with existing code  
3. **Update internal implementation** - Change how you call the external API
4. **Test each change** - Verify authentication, then basic calls, then complex flows
5. **Document the changes** - Update README and comments

## Preventive Checklist

Before starting any new API integration:

- [ ] Check installed package version with `pip show`
- [ ] Read current official documentation
- [ ] Test basic imports interactively
- [ ] Verify authentication method
- [ ] Test one simple API call
- [ ] Check for breaking changes between versions
- [ ] Pin exact version in requirements.txt
- [ ] Document version assumptions in code

## Tools That Help

- **Python REPL**: Interactive exploration
- **`pip show package`**: Version and dependency info
- **`dir()` and `help()`**: API exploration
- **Package documentation**: Official API reference
- **GitHub releases/changelog**: Version differences

## Remember

> "Measure twice, cut once" - Always verify the actual API structure before implementing integrations.

The time spent investigating upfront is always less than the time spent debugging wrong assumptions later.