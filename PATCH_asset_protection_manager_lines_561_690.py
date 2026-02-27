"""
PATCH FILE for asset_protection_manager.py
Replace lines 561-690 with this content.

INSTRUCTIONS:
1. Open asset_protection_manager.py in your IDE
2. Select and delete lines 561 through approximately line 690 (up to but NOT including the _is_downtrend_confirmed method)
3. Copy-paste this entire section below (starting from the _update_volatility_stops method)
4. Save the file
5. Run: python tests/test_rebalancing.py
"""

    def _update_volatility_stops(self) -> None:
        """Update dynamic stop losses based on current volatility."""
        try:
            protected_assets = self.state_manager.get_all_protected_assets()
            
            for market, asset_info in protected_assets.items():
                # Check if volatility update is needed (every few hours)
                hours_since_check = (datetime.now() - asset_info.last_volatility_check).total_seconds() / 3600
                
                if hours_since_check >= 4:  # Update every 4 hours
                    new_stop_pct = self.volatility_calc.get_volatility_adjusted_stop_loss(
                        market=market,
                        base_stop_pct=self.config.base_stop_loss_pct,
                        volatility_multiplier=self.config.volatility_multiplier,
                        window_hours=self.config.volatility_window_hours
                    )
                    
                    if abs(new_stop_pct - asset_info.current_stop_loss_pct) > Decimal('1.0'):
                        logger.info(f"Updating {market} stop loss: {asset_info.current_stop_loss_pct:.1f}% → {new_stop_pct:.1f}%")
                        self.state_manager.update_stop_loss(market, new_stop_pct)
                        
        except Exception as e:
            logger.error(f"Error updating volatility stops: {e}")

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
