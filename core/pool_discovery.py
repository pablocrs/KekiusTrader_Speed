"""
Pool Discovery Service
Finds liquidity pools for a given token mint address
"""
import aiohttp
import asyncio
from typing import List, Dict, Optional
from dataclasses import dataclass
from loguru import logger
import time

@dataclass
class PoolInfo:
    """Information about a liquidity pool"""
    dex: str
    pool_address: str
    base_mint: str
    quote_mint: str
    base_decimals: int
    quote_decimals: int
    reserves_base: Optional[int] = None
    reserves_quote: Optional[int] = None

class PoolDiscoveryService:
    """
    Discovers liquidity pools for tokens using multiple APIs
    """
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self.cache: Dict[str, tuple[List[PoolInfo], float]] = {}
        self.cache_ttl = 300  # 5 minutes
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def find_pools(self, mint: str) -> List[PoolInfo]:
        """
        Find all liquidity pools for a given token mint
        
        Args:
            mint: Token mint address
            
        Returns:
            List of PoolInfo objects
        """
        # Check cache
        if mint in self.cache:
            pools, cached_time = self.cache[mint]
            if time.time() - cached_time < self.cache_ttl:
                logger.debug(f"Returning cached pools for {mint[:10]}...")
                return pools
        
        pools = []
        
        # Try Jupiter API first
        try:
            jupiter_pools = await self._get_jupiter_pools(mint)
            pools.extend(jupiter_pools)
            logger.info(f"Found {len(jupiter_pools)} pools from Jupiter for {mint[:10]}...")
        except Exception as e:
            logger.error(f"Jupiter API error: {e}")
        
        # Try DexScreener as fallback
        if not pools:
            try:
                dexscreener_pools = await self._get_dexscreener_pools(mint)
                pools.extend(dexscreener_pools)
                logger.info(f"Found {len(dexscreener_pools)} pools from DexScreener for {mint[:10]}...")
            except Exception as e:
                logger.error(f"DexScreener API error: {e}")
        
        # Cache results
        if pools:
            self.cache[mint] = (pools, time.time())
        
        return pools
    
    async def _get_jupiter_pools(self, mint: str) -> List[PoolInfo]:
        """Get pools from Jupiter API"""
        # Jupiter doesn't have a direct "get all pools" endpoint
        # We'll use the quote API to find tradeable pairs
        # This is a simplified approach - in production you'd want to use Jupiter's pool data
        
        url = f"https://quote-api.jup.ag/v6/quote"
        pools = []
        
        # Try to get quotes against USDC and SOL
        quote_mints = [
            "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",  # USDC
            "So11111111111111111111111111111111111111112"    # SOL (wrapped)
        ]
        
        for quote_mint in quote_mints:
            try:
                params = {
                    "inputMint": mint,
                    "outputMint": quote_mint,
                    "amount": "1000000",  # 1 token with 6 decimals
                    "slippageBps": "50"
                }
                
                async with self.session.get(url, params=params, timeout=5) as response:
                    if response.status == 200:
                        data = await response.json()
                        # Jupiter returns routes, extract pool info
                        # This is simplified - real implementation would extract actual pool addresses
                        logger.debug(f"Jupiter quote response for {mint[:10]}... -> {quote_mint[:10]}...")
                        
            except Exception as e:
                logger.debug(f"Jupiter quote error for {mint[:10]}... / {quote_mint[:10]}...: {e}")
        
        return pools
    
    async def _get_dexscreener_pools(self, mint: str) -> List[PoolInfo]:
        """Get pools from DexScreener API"""
        url = f"https://api.dexscreener.com/latest/dex/tokens/{mint}"
        pools = []
        
        try:
            async with self.session.get(url, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    pairs = data.get("pairs", [])
                    
                    for pair in pairs:
                        if pair.get("chainId") != "solana":
                            continue
                        
                        # Extract pool info
                        pool = PoolInfo(
                            dex=pair.get("dexId", "unknown"),
                            pool_address=pair.get("pairAddress", ""),
                            base_mint=pair.get("baseToken", {}).get("address", ""),
                            quote_mint=pair.get("quoteToken", {}).get("address", ""),
                            base_decimals=int(pair.get("baseToken", {}).get("decimals", 9)),
                            quote_decimals=int(pair.get("quoteToken", {}).get("decimals", 9))
                        )
                        pools.append(pool)
                        logger.debug(f"Found pool on {pool.dex}: {pool.pool_address[:10]}...")
                    
                elif response.status == 404:
                    logger.warning(f"No pools found for {mint[:10]}... on DexScreener")
                else:
                    logger.error(f"DexScreener API returned status {response.status}")
                    
        except asyncio.TimeoutError:
            logger.error("DexScreener API timeout")
        except Exception as e:
            logger.error(f"DexScreener API error: {e}")
        
        return pools

# Test
if __name__ == "__main__":
    async def test():
        test_mint = "4nswj3o1Lo9iWYvvRJxUD8vbCy9ay7QQoXYcncHNbonk"
        
        async with PoolDiscoveryService() as service:
            pools = await service.find_pools(test_mint)
            
            if pools:
                logger.info(f"✅ Found {len(pools)} pools:")
                for pool in pools:
                    logger.info(f"  - {pool.dex}: {pool.pool_address}")
            else:
                logger.warning("❌ No pools found")
    
    asyncio.run(test())
