"""
Price Calculator
Calculates token prices from pool reserves with latency tracking
"""
from decimal import Decimal
from typing import Dict, Optional
from loguru import logger
import time

class PriceCalculator:
    """
    Calculates token prices from AMM reserves
    Tracks latency metrics
    """
    
    def __init__(self):
        self.latency_samples = []
        self.max_samples = 100
    
    def calculate_price(
        self,
        base_reserve: int,
        quote_reserve: int,
        base_decimals: int = 9,
        quote_decimals: int = 9,
        slot_time: Optional[float] = None
    ) -> Dict:
        """
        Calculate price from pool reserves
        
        Args:
            base_reserve: Base token reserve amount (raw, not decimal-adjusted)
            quote_reserve: Quote token reserve amount (raw)
            base_decimals: Base token decimals
            quote_decimals: Quote token decimals
            slot_time: Solana slot timestamp (for latency tracking)
            
        Returns:
            Dict with price, latency_ms, timestamp
        """
        try:
            receive_time = time.time()
            
            # Calculate price
            # price = (quote_reserve / quote_decimals) / (base_reserve / base_decimals)
            # Simplified: price = quote_reserve / base_reserve * 10^(base_decimals - quote_decimals)
            
            if base_reserve == 0:
                logger.warning("Base reserve is 0, cannot calculate price")
                return None
            
            decimal_adjustment = Decimal(10) ** (base_decimals - quote_decimals)
            price = (Decimal(quote_reserve) / Decimal(base_reserve)) * decimal_adjustment
            
            # Calculate latency
            latency_ms = None
            if slot_time:
                latency_ms = (receive_time - slot_time) * 1000
                self._record_latency(latency_ms)
            
            return {
                "price": price,
                "base_reserve": base_reserve,
                "quote_reserve": quote_reserve,
                "latency_ms": latency_ms,
                "timestamp": receive_time
            }
            
        except Exception as e:
            logger.error(f"Error calculating price: {e}")
            return None
    
    def calculate_pumpfun_price(
        self,
        virtual_sol_reserves: int,
        virtual_token_reserves: int,
        sol_decimals: int = 9,
        token_decimals: int = 6,
        slot_time: Optional[float] = None
    ) -> Dict:
        """
        Calculate price for Pump.fun bonding curve
        
        Pump.fun uses virtual reserves in the constant product formula
        """
        return self.calculate_price(
            base_reserve=virtual_token_reserves,
            quote_reserve=virtual_sol_reserves,
            base_decimals=token_decimals,
            quote_decimals=sol_decimals,
            slot_time=slot_time
        )
    
    def _record_latency(self, latency_ms: float):
        """Record latency sample for statistics"""
        self.latency_samples.append(latency_ms)
        if len(self.latency_samples) > self.max_samples:
            self.latency_samples.pop(0)
    
    def get_latency_stats(self) -> Dict:
        """Get latency statistics"""
        if not self.latency_samples:
            return {
                "avg_ms": None,
                "min_ms": None,
                "max_ms": None,
                "samples": 0
            }
        
        return {
            "avg_ms": sum(self.latency_samples) / len(self.latency_samples),
            "min_ms": min(self.latency_samples),
            "max_ms": max(self.latency_samples),
            "samples": len(self.latency_samples)
        }
