#!/usr/bin/env python3
"""
DeGiro API Wrapper - Drop-in replacement for BitvavoAPI

This wrapper provides the same interface as BitvavoAPI, allowing the existing 
asset protection logic to work unchanged with DeGiro for stock/ETF trading.
"""

import logging
import time
from decimal import Decimal, InvalidOperation
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta

try:
    from degiro_connector.trading.api import API as TradingAPI
    from degiro_connector.trading.models.credentials import Credentials
    # Note: Using degiro-connector v3.x with updated API structure
    DEGIRO_AVAILABLE = True
except ImportError:
    DEGIRO_AVAILABLE = False
    logging.warning("DeGiro connector not available. Install with: pip install degiro-connector")

logger = logging.getLogger(__name__)


class DeGiroAPIConfig:
    """Configuration for DeGiro API connection."""
    
    def __init__(self, username: str, password: str, user_token: Optional[str] = None,
                 timeout: int = 30, max_retries: int = 3, retry_delay: int = 5):
        self.username = username
        self.password = password
        self.user_token = user_token
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay


class DeGiroAPI:
    """
    DeGiro API wrapper compatible with BitvavoAPI interface.
    
    Translates generic API calls used by the crypto bot into appropriate 
    DeGiro operations for stock/ETF trading.
    """
    
    def __init__(self, config: DeGiroAPIConfig):
        if not DEGIRO_AVAILABLE:
            raise ImportError("DeGiro connector not installed. Run: pip install degiro-connector")
        
        self.config = config
        self.trading_api: Optional[TradingAPI] = None
        self._authenticated = False
        self._last_auth_time = None
        self._product_cache: Dict[str, int] = {}  # symbol -> product_id mapping
        
        logger.info("DeGiroAPI initialized")
    
    def authenticate(self) -> bool:
        """Authenticate with DeGiro and establish connection."""
        try:
            credentials = Credentials(
                username=self.config.username,
                password=self.config.password,
                totp_secret_key=self.config.totp_secret_key
            )
            
            # Initialize trading API with new v3.x structure
            self.trading_api = TradingAPI(credentials=credentials)
            
            # Test connection - the new API auto-authenticates on initialization
            self._authenticated = True
            self._last_auth_time = datetime.now()
            logger.info("Successfully authenticated with DeGiro")
            
            return True
                
        except Exception as e:
            logger.error(f"DeGiro authentication error: {e}")
            self._authenticated = False
            return False
    
    def _ensure_authenticated(self) -> bool:
        """Ensure we have a valid authentication."""
        if not self._authenticated or not self.trading_api:
            return self.authenticate()
        
        # Check if we need to refresh (every 30 minutes)
        if self._last_auth_time:
            minutes_since_auth = (datetime.now() - self._last_auth_time).total_seconds() / 60
            if minutes_since_auth > 30:
                logger.info("Refreshing DeGiro authentication")
                return self.authenticate()
        
        return True
    
    def _get_product_id(self, symbol: str) -> Optional[int]:
        """Get DeGiro product ID for a stock symbol using v3.x API."""
        if symbol in self._product_cache:
            return self._product_cache[symbol]
        
        if not self._ensure_authenticated():
            return None
        
        try:
            # Load and use product_search action
            search_action = self.trading_api.load('product_search')
            if not search_action:
                logger.error("Failed to load product_search action")
                return None
            
            # Search for the product
            products = search_action(
                search_text=symbol,
                limit=10,
                product_type_id=1  # Stocks
            )
            
            if products and len(products) > 0:
                # Find exact symbol match
                for product in products:
                    if hasattr(product, 'symbol') and product.symbol == symbol:
                        self._product_cache[symbol] = product.id
                        logger.debug(f"Found product ID {product.id} for symbol {symbol}")
                        return product.id
                
                # If no exact match, use first result as fallback
                first_product = products[0]
                self._product_cache[symbol] = first_product.id
                logger.warning(f"No exact match for {symbol}, using {first_product.symbol} (ID: {first_product.id})")
                return first_product.id
            
            logger.error(f"No products found for symbol: {symbol}")
            return None
            
        except Exception as e:
            logger.error(f"Error searching for product {symbol}: {e}")
            return None
    
    def send_request(
        self,
        method: str,
        endpoint: str,
        body: Optional[Dict] = None,
        params: Optional[Dict] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Send request to DeGiro API - compatible with BitvavoAPI interface.
        
        Translates generic requests into appropriate DeGiro API calls:
        - /ticker/price?market=AAPL -> get current stock price
        - /balance -> get portfolio positions  
        - /order (POST) -> place stock order
        """
        if not self._ensure_authenticated():
            logger.error("Cannot send request - not authenticated")
            return None
        
        try:
            # Preserve compatibility with callers using query params payload style.
            if body is None and params is not None:
                body = params

            # Handle different endpoint types
            if endpoint.startswith("/ticker/price"):
                return self._handle_price_request(endpoint)
            elif endpoint.startswith("/balance"):
                return self._handle_balance_request()
            elif endpoint.startswith("/order") and method == "POST":
                return self._handle_order_request(body)
            else:
                logger.warning(f"Unsupported endpoint: {method} {endpoint}")
                return None
                
        except Exception as e:
            logger.error(f"Request error for {method} {endpoint}: {e}")
            return None
    
    def _handle_price_request(self, endpoint: str) -> Optional[Dict[str, Any]]:
        """Handle price request for a stock symbol using v3.x API."""
        try:
            # Extract symbol from endpoint like "/ticker/price?market=AAPL"
            if "market=" in endpoint:
                symbol = endpoint.split("market=")[1].split("&")[0].upper()
            else:
                logger.error(f"No symbol found in price endpoint: {endpoint}")
                return None
            
            product_id = self._get_product_id(symbol)
            if not product_id:
                return None
            
            # Try to get price from account overview first
            try:
                account_overview_action = self.trading_api.load('get_account_overview')
                if account_overview_action:
                    overview = account_overview_action()
                    if overview and hasattr(overview, 'portfolio') and overview.portfolio:
                        for position in overview.portfolio.values:
                            if hasattr(position, 'product_id') and position.product_id == product_id:
                                if hasattr(position, 'price') and position.price:
                                    return {
                                        'price': str(position.price),
                                        'symbol': symbol,
                                        'timestamp': datetime.now().isoformat()
                                    }
            except Exception as e:
                logger.debug(f"Account overview price lookup failed for {symbol}: {e}")
            
            # Try to get product info
            try:
                products_info_action = self.trading_api.load('get_products_info')
                if products_info_action:
                    product_info = products_info_action([product_id])
                    if product_info and len(product_info) > 0:
                        info = product_info[0]
                        if hasattr(info, 'closePrice') and info.closePrice:
                            return {
                                'price': str(info.closePrice),
                                'symbol': symbol,
                                'timestamp': datetime.now().isoformat(),
                                'note': 'close_price'  # Indicate this is previous close
                            }
            except Exception as e:
                logger.debug(f"Product info lookup failed for {symbol}: {e}")
            
            logger.error(f"Could not get price for {symbol} from any source")
            return None
            
        except Exception as e:
            logger.error(f"Error handling price request: {e}")
            return None
    
    def _handle_balance_request(self) -> Optional[List[Dict[str, Any]]]:
        """Handle balance request using v3.x API - return portfolio positions in BitvavoAPI format."""
        try:
            # Use get_account_overview action to get portfolio
            account_overview_action = self.trading_api.load('get_account_overview')
            if not account_overview_action:
                logger.error("Failed to load get_account_overview action")
                return []
            
            overview = account_overview_action()
            if not overview or not hasattr(overview, 'portfolio'):
                return []
            
            balance_list = []
            product_ids = []
            
            # Collect all product IDs first
            for position in overview.portfolio.values:
                if (hasattr(position, 'size') and hasattr(position, 'product_id') and 
                    position.size > 0):  # Only include positions we actually hold
                    product_ids.append(position.product_id)
            
            # Get product info in batch
            product_info_map = {}
            if product_ids:
                try:
                    products_info_action = self.trading_api.load('get_products_info')
                    if products_info_action:
                        products_info = products_info_action(product_ids)
                        for info in products_info:
                            if hasattr(info, 'id') and hasattr(info, 'symbol'):
                                product_info_map[info.id] = info.symbol
                except Exception as e:
                    logger.warning(f"Could not fetch product info: {e}")
            
            # Build balance list
            for position in overview.portfolio.values:
                if (hasattr(position, 'size') and hasattr(position, 'product_id') and 
                    position.size > 0):
                    
                    symbol = product_info_map.get(position.product_id, f"ID_{position.product_id}")
                    
                    balance_list.append({
                        'symbol': symbol,
                        'available': str(position.size),
                        'in_order': '0'  # Simplified - not tracking pending orders separately
                    })
            
            return balance_list
            
        except Exception as e:
            logger.error(f"Error getting portfolio balance: {e}")
            return []
    
    def _handle_order_request(self, order_params: Optional[Dict]) -> Optional[Dict[str, Any]]:
        """Handle order placement request."""
        if not order_params:
            logger.error("No order parameters provided")
            return None
        
        try:
            # Extract order parameters (compatible with BitvavoAPI format)
            market = order_params.get('market', '')
            symbol = market.replace('-EUR', '').upper()  # Remove -EUR suffix if present
            side = order_params.get('side', '').upper()
            order_type = order_params.get('orderType', 'market').upper()
            amount = order_params.get('amount')  # Share quantity
            amount_quote = order_params.get('amountQuote')  # EUR amount
            
            if not symbol or not side:
                logger.error("Missing required order parameters: symbol or side")
                return None
            
            product_id = self._get_product_id(symbol)
            if not product_id:
                logger.error(f"Could not find product ID for symbol: {symbol}")
                return None
            
            # Determine order size in shares
            if amount_quote:
                # Buy with EUR amount - calculate share quantity
                current_price = self._get_current_price_decimal(symbol)
                if not current_price or current_price <= 0:
                    logger.error(f"Could not get valid current price for {symbol}")
                    return None
                
                share_quantity = int(float(amount_quote) / float(current_price))
                if share_quantity <= 0:
                    logger.error(f"Order amount too small: €{amount_quote} at €{current_price}/share")
                    return None
            elif amount:
                share_quantity = int(float(amount))
                if share_quantity <= 0:
                    logger.error(f"Invalid share quantity: {amount}")
                    return None
            else:
                logger.error("No order amount specified (need 'amount' or 'amountQuote')")
                return None
            
            # Map order types
            degiro_order_type = 0  # Market order
            if order_type == 'LIMIT':
                degiro_order_type = 1
            
            # Map side to action
            action = 'BUY' if side == 'BUY' else 'SELL'
            
            # Place the order using v3.x API
            # Note: Order placement in v3.x requires check_order and confirm_order actions
            try:
                # First check the order
                check_order_action = self.trading_api.load('check_order')
                if not check_order_action:
                    logger.error("Failed to load check_order action")
                    return None
                
                order_check = check_order_action(
                    product_id=product_id,
                    size=share_quantity,
                    action=action,
                    order_type=degiro_order_type,
                    time_type=1  # Good for day (DAY)
                )
                
                if not order_check:
                    logger.error(f"Order check failed for {symbol}")
                    return None
                
                # Then confirm the order
                confirm_order_action = self.trading_api.load('confirm_order')
                if not confirm_order_action:
                    logger.error("Failed to load confirm_order action")
                    return None
                
                order = confirm_order_action(order_check)
                
                if order and hasattr(order, 'confirmation_id'):
                    logger.info(f"Order placed: {action} {share_quantity} shares of {symbol}")
                    return {
                        'orderId': str(order.confirmation_id),
                        'market': symbol,
                        'side': side.lower(),
                        'amount': str(share_quantity),
                        'status': 'placed'
                    }
                else:
                    logger.error(f"Order confirmation failed for {symbol}")
                    return None
                    
            except Exception as e:
                logger.error(f"Order placement error for {symbol}: {e}")
                return None
                
        except Exception as e:
            logger.error(f"Error placing order: {e}")
            return None
    
    def _get_current_price_decimal(self, symbol: str) -> Optional[Decimal]:
        """Get current price as Decimal for calculations."""
        price_response = self._handle_price_request(f"/ticker/price?market={symbol}")
        if price_response and 'price' in price_response:
            try:
                return Decimal(str(price_response['price']))
            except (ValueError, TypeError, InvalidOperation):
                pass
        return None
    
    def get_connection_status(self) -> Dict[str, Any]:
        """Get connection status information."""
        return {
            'authenticated': self._authenticated,
            'last_auth_time': self._last_auth_time.isoformat() if self._last_auth_time else None,
            'trading_api_available': self.trading_api is not None,
            'cached_products': len(self._product_cache),
            'degiro_connector_version': '3.x'
        }
    
    def disconnect(self) -> None:
        """Clean up connections."""
        try:
            if self.trading_api:
                logout_action = self.trading_api.load('logout')
                if logout_action:
                    logout_action()
        except Exception as e:
            logger.debug(f"Logout error: {e}")
        
        self._authenticated = False
        self.trading_api = None
        logger.info("Disconnected from DeGiro")
