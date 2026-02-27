"""
Missing methods to be inserted into asset_protection_manager.py after line 603
"""

def _check_portfolio_rebalancing(self) -> None:
    """Check if portfolio rebalancing is needed."""
    try:
        if not self.config.target_allocations:
            return
        
        # Get current portfolio state
        portfolio_summary = self.state_manager.get_portfolio_summary()
        total_value = Decimal(str(portfolio_summary['total_current_value_eur']))
        
        if total_value <= 0:
            return
        
        sells = []
        buys = []
        
        # Check each asset's allocation drift
        for market, target_pct in self.config.target_allocations.items():
            asset_info = self.state_manager.get_asset_info(market)
            if not asset_info:
                continue
            
            # Convert target_pct to Decimal for consistent arithmetic
            target_pct_decimal = Decimal(str(target_pct))
            
            # Calculate current allocation
            current_allocation_pct = (asset_info.current_position_eur / total_value)
            allocation_diff = current_allocation_pct - target_pct_decimal
            
            if abs(allocation_diff) * 100 >= self.config.rebalancing_threshold_pct:
                logger.info(f"Rebalancing needed for {market}: "
                          f"current {current_allocation_pct:.1%}, target {target_pct:.1%}")
                
                target_value = total_value * target_pct_decimal
                diff_value = asset_info.current_position_eur - target_value
                
                if diff_value > 0:
                    # Overweight - Sell
                    sells.append((market, diff_value))
                else:
                    # Underweight - Buy
                    buys.append((market, abs(diff_value)))
        
        # Execute Sells first to free up cash
        for market, amount in sells:
            # Calculate percentage to sell
            asset_info = self.state_manager.get_asset_info(market)
            if asset_info and asset_info.current_position_eur > 0:
                sell_pct = amount / asset_info.current_position_eur
                # Cap at 100%
                if sell_pct > 1:
                    sell_pct = Decimal('1.0')
                    
                if self._execute_partial_sell(market, sell_pct, "rebalance_sell", 
                                            f"Rebalancing: overweight by €{amount:.2f}"):
                    print(f"⚖️ REBALANCE SELL: {market} - €{amount:.2f}")
        
        # Execute Buys
        for market, amount in buys:
            # Check position limits
            if self._check_position_size_limits(market, amount):
                 if self._execute_buy_order(market, amount, "rebalance_buy", 
                                          f"Rebalancing: underweight by €{amount:.2f}"):
                    print(f"⚖️ REBALANCE BUY: {market} - €{amount:.2f}")
                
    except Exception as e:
        logger.error(f"Error checking portfolio rebalancing: {e}")

def _check_position_size_limits(self, market: str, additional_amount_eur: Decimal) -> bool:
    """Check if additional purchase would exceed position size limits."""
    try:
        if not self.config.position_size_check_enabled:
            return True
            
        asset_info = self.state_manager.get_asset_info(market)
        if not asset_info:
            return True
        
        # Calculate what the position would be after this purchase
        current_position_value = asset_info.current_position_eur
        total_after_purchase = current_position_value + additional_amount_eur
        
        # Check against initial investment multiplier
        max_allowed_position = asset_info.total_invested_eur * Decimal(str(self.config.max_position_multiplier))
        
        if total_after_purchase > max_allowed_position:
            logger.warning(f"Position size limit exceeded for {market}: "
                         f"would be €{total_after_purchase:.2f}, max allowed €{max_allowed_position:.2f}")
            return False
            
        return True
        
    except Exception as e:
        logger.error(f"Error checking position size limits for {market}: {e}")
        return True  # Default to allowing the trade if check fails

def _has_daily_budget(self, amount_eur: Decimal) -> bool:
    """Check if there's sufficient daily budget remaining."""
    remaining = self.config.max_protection_budget - self._daily_spent
    return amount_eur <= remaining
