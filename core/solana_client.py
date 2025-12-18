import asyncio
import json
import time
import base64
from typing import List, Dict, Callable, Set, Optional
import websockets
from loguru import logger
from config import settings
from core.pool_discovery import PoolDiscoveryService, PoolInfo
from core.amm_parsers import RaydiumParser, PumpfunParser
from core.price_calculator import PriceCalculator

class SolanaClient:
    """
    Manages WebSocket connection to Solana RPC and handles subscriptions.
    Optimized for low latency with real pool monitoring.
    """
    def __init__(self, on_price_update: Callable):
        self.ws_url = settings.SOLANA_WS_URL
        self.on_price_update = on_price_update
        self.connection = None
        self.running = False
        self.subscription_ids: Dict[str, int] = {}  # pool_address -> subscription_id
        self.pool_info: Dict[str, PoolInfo] = {}  # pool_address -> PoolInfo
        self.pool_to_mint: Dict[str, str] = {}  # pool_address -> mint (for tracking which mint a pool belongs to)
        self.pool_discovery = None
        self.price_calculator = PriceCalculator()
        self.request_id = 0

    async def connect(self):
        """Establish WebSocket connection"""
        try:
            self.connection = await websockets.connect(self.ws_url, ping_interval=30, ping_timeout=10)
            logger.info(f"✅ Connected to Solana WebSocket: {self.ws_url}")
            self.running = True
            
            # Initialize pool discovery
            self.pool_discovery = PoolDiscoveryService()
            await self.pool_discovery.__aenter__()
            
            return True
        except Exception as e:
            logger.error(f"❌ Failed to connect to Solana WebSocket: {e}")
            return False

    async def subscribe_to_token(self, mint: str):
        """
        Subscribe to price updates for a token by discovering and monitoring its pools
        
        Args:
            mint: Token mint address
        """
        try:
            # Discover pools for this token
            logger.info(f"🔍 Discovering pools for {mint[:10]}...")
            pools = await self.pool_discovery.find_pools(mint)
            
            if not pools:
                logger.warning(f"No pools found for {mint[:10]}...")
                return
            
            logger.info(f"Found {len(pools)} pools for {mint[:10]}...")
            
            # Subscribe to each pool and track mint association
            for pool in pools:
                await self.subscribe_to_pool(pool, mint)
                
        except Exception as e:
            logger.error(f"Error subscribing to token {mint[:10]}...: {e}")

    async def subscribe_to_pool(self, pool: PoolInfo, mint: str):
        """
        Subscribe to a specific pool account
        
        Args:
            pool: PoolInfo object with pool details
            mint: Token mint address this pool belongs to
        """
        if not self.connection or not self.running:
            logger.warning("Cannot subscribe: No connection")
            return
        
        if not pool.pool_address:
            logger.warning(f"Pool address is empty for {pool.dex}")
            return
        
        try:
            self.request_id += 1
            
            # Subscribe to account updates
            payload = {
                "jsonrpc": "2.0",
                "id": self.request_id,
                "method": "accountSubscribe",
                "params": [
                    pool.pool_address,
                    {
                        "encoding": "base64",
                        "commitment": "confirmed"  # "processed" for lower latency
                    }
                ]
            }
            
            await self.connection.send(json.dumps(payload))
            
            # Store pool info and track mint association
            self.pool_info[pool.pool_address] = pool
            self.pool_to_mint[pool.pool_address] = mint
            
            logger.info(f"📡 Subscribed to {pool.dex} pool: {pool.pool_address[:10]}... for mint {mint[:10]}...")
            
        except Exception as e:
            logger.error(f"Error subscribing to pool {pool.pool_address[:10]}...: {e}")

    async def listen(self):
        """Main loop to listen for messages"""
        while self.running:
            try:
                if not self.connection:
                    await self.connect()
                
                message = await self.connection.recv()
                await self._handle_message(message)
                
            except websockets.exceptions.ConnectionClosed:
                logger.warning("WebSocket connection closed. Reconnecting...")
                self.connection = None
                await asyncio.sleep(1)
            except Exception as e:
                logger.error(f"Error in listener loop: {e}")
                await asyncio.sleep(1)

    async def _handle_message(self, message: str):
        """Process incoming WebSocket messages"""
        try:
            data = json.loads(message)
            
            # Handle subscription confirmation
            if "result" in data and isinstance(data["result"], int):
                subscription_id = data["result"]
                request_id = data.get("id")
                logger.debug(f"Subscription confirmed: ID {subscription_id} for request {request_id}")
                # Store subscription ID - we'll need to map this back to pool address
                # For now, we'll rely on pool_to_mint mapping
                return

            # Handle account notification
            if "method" in data and data["method"] == "accountNotification":
                await self._handle_account_update(data)
                
        except Exception as e:
            logger.error(f"Error handling message: {e}")

    async def _handle_account_update(self, data: Dict):
        """Handle account update notification"""
        try:
            params = data.get("params", {})
            result = params.get("result", {})
            value = result.get("value", {})
            context = result.get("context", {})
            
            # Get account address from subscription
            account_address = params.get("subscription")
            if not account_address:
                # Try to get from result
                account_address = value.get("account", "")
            
            # Find which mint this pool belongs to
            pool_address = None
            mint = None
            
            # Try direct lookup by account address (most reliable)
            if account_address in self.pool_to_mint:
                pool_address = account_address
                mint = self.pool_to_mint[account_address]
            
            # If not found, try to find by subscription ID
            if not mint:
                for pool_addr, sub_id in self.subscription_ids.items():
                    if str(sub_id) == str(account_address):
                        pool_address = pool_addr
                        mint = self.pool_to_mint.get(pool_addr)
                        break
            
            # Get pool info to determine which mint we're tracking
            if pool_address and pool_address in self.pool_info:
                pool = self.pool_info[pool_address]
                # Use base_mint as the tracked mint (assuming we're tracking the base token)
                if not mint:
                    mint = pool.base_mint
            elif not mint:
                # Fallback: try to determine from account data
                logger.debug(f"Could not determine mint for pool update, trying to parse...")
            
            # Get slot for latency calculation
            slot = context.get("slot")
            slot_time = time.time()  # Approximate - real implementation would convert slot to timestamp
            
            # Get account data
            account_data_b64 = value.get("data")
            if not account_data_b64:
                return
            
            # Decode account data
            if isinstance(account_data_b64, list):
                account_data_b64 = account_data_b64[0]
            
            account_data = base64.b64decode(account_data_b64)
            
            # Try Raydium parser
            raydium_data = RaydiumParser.parse_pool_data(account_data)
            if raydium_data:
                logger.debug(f"📊 Raydium pool update - Base: {raydium_data['base_reserve']}, Quote: {raydium_data['quote_reserve']}")
                price_data = self.price_calculator.calculate_price(
                    base_reserve=raydium_data['base_reserve'],
                    quote_reserve=raydium_data['quote_reserve'],
                    slot_time=slot_time
                )
                if price_data and mint:
                    price_data['timestamp'] = slot_time
                    logger.info(f"💰 Price update for {mint[:10]}...: {price_data['price']} SOL, Latency: {price_data.get('latency_ms', 'N/A')} ms")
                    await self.on_price_update(mint, price_data)
                return
            
            # Try Pump.fun parser
            pumpfun_data = PumpfunParser.parse_bonding_curve(account_data)
            if pumpfun_data:
                logger.debug(f"📊 Pump.fun update - Virtual SOL: {pumpfun_data['virtual_sol_reserves']}, Virtual Token: {pumpfun_data['virtual_token_reserves']}")
                price_data = self.price_calculator.calculate_pumpfun_price(
                    virtual_sol_reserves=pumpfun_data['virtual_sol_reserves'],
                    virtual_token_reserves=pumpfun_data['virtual_token_reserves'],
                    slot_time=slot_time
                )
                if price_data and mint:
                    price_data['timestamp'] = slot_time
                    logger.info(f"💰 Price update for {mint[:10]}...: {price_data['price']} SOL, Latency: {price_data.get('latency_ms', 'N/A')} ms")
                    await self.on_price_update(mint, price_data)
                return
                
        except Exception as e:
            logger.error(f"Error handling account update: {e}")

    async def stop(self):
        """Stop the client"""
        self.running = False
        if self.pool_discovery:
            await self.pool_discovery.__aexit__(None, None, None)
        if self.connection:
            await self.connection.close()

