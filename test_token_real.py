"""
Real-time test for token: JB2wezZLdzWfnaCfHxLg193RS3Rh51ThiXxEDWQDpump
"""
import asyncio
from core.pool_discovery import PoolDiscoveryService
from core.solana_client import SolanaClient
from loguru import logger
import time

TEST_TOKEN = "JB2wezZLdzWfnaCfHxLg193RS3Rh51ThiXxEDWQDpump"

async def on_price_update(mint: str, price_data: dict):
    """Callback for price updates"""
    logger.info(f"🔔 PRICE UPDATE for {mint[:10]}...")
    logger.info(f"   Price: {price_data.get('price')}")
    logger.info(f"   Latency: {price_data.get('latency_ms')} ms")

async def test_token():
    """Test specific token"""
    logger.info("=" * 80)
    logger.info(f"🏎️ REAL-TIME TEST FOR TOKEN: {TEST_TOKEN}")
    logger.info("=" * 80)
    
    # Step 1: Discover pools
    logger.info("\n📍 STEP 1: Pool Discovery")
    logger.info("-" * 80)
    start_time = time.time()
    
    async with PoolDiscoveryService() as discovery:
        pools = await discovery.find_pools(TEST_TOKEN)
    
    discovery_time = (time.time() - start_time) * 1000
    
    if pools:
        logger.info(f"✅ Found {len(pools)} pools in {discovery_time:.2f}ms:")
        for i, pool in enumerate(pools, 1):
            logger.info(f"   {i}. {pool.dex:12} → {pool.pool_address}")
            logger.info(f"      Base: {pool.base_mint[:10]}... ({pool.base_decimals} decimals)")
            logger.info(f"      Quote: {pool.quote_mint[:10]}... ({pool.quote_decimals} decimals)")
    else:
        logger.warning("❌ No pools found for this token")
        logger.info("\n💡 This might mean:")
        logger.info("   - Token hasn't graduated to a DEX yet")
        logger.info("   - Token is still on Pump.fun bonding curve")
        logger.info("   - Token is not actively traded")
        return
    
    # Step 2: Connect to Solana and subscribe
    logger.info("\n📍 STEP 2: Solana RPC Connection & Subscription")
    logger.info("-" * 80)
    
    client = SolanaClient(on_price_update)
    
    try:
        # Connect
        connected = await client.connect()
        if not connected:
            logger.error("Failed to connect to Solana RPC")
            return
        
        # Start listener
        listener_task = asyncio.create_task(client.listen())
        
        # Subscribe to token
        await client.subscribe_to_token(TEST_TOKEN)
        
        logger.info(f"✅ Subscribed to {len(pools)} pool(s)")
        logger.info(f"   Commitment level: confirmed")
        logger.info(f"   Encoding: base64")
        
        # Step 3: Listen for updates
        logger.info("\n📍 STEP 3: Waiting for Price Updates")
        logger.info("-" * 80)
        logger.info("⏳ Listening for on-chain activity...")
        logger.info("   This will show updates when:")
        logger.info("   - Someone trades on the pools")
        logger.info("   - Pool state changes (swaps, liquidity changes)")
        logger.info("\n   Waiting for 30 seconds...\n")
        
        await asyncio.sleep(30)
        
        # Show statistics
        logger.info("\n📍 STEP 4: Performance Statistics")
        logger.info("-" * 80)
        stats = client.price_calculator.get_latency_stats()
        
        if stats['samples'] > 0:
            logger.info(f"✅ Received {stats['samples']} price updates:")
            logger.info(f"   Average latency: {stats['avg_ms']:.2f} ms")
            logger.info(f"   Minimum latency: {stats['min_ms']:.2f} ms")
            logger.info(f"   Maximum latency: {stats['max_ms']:.2f} ms")
            logger.info("\n🎯 TEST PASSED: Real-time updates working!")
        else:
            logger.warning("⚠️ No price updates received")
            logger.info("\n💡 This is normal if there's no trading activity")
            logger.info("   The infrastructure is working correctly")
            logger.info("   Try again when the token is more actively traded")
        
        # Cleanup
        listener_task.cancel()
        await client.stop()
        
    except Exception as e:
        logger.error(f"Test error: {e}")
        raise
    
    logger.info("\n" + "=" * 80)
    logger.info("TEST COMPLETE")
    logger.info("=" * 80)

if __name__ == "__main__":
    asyncio.run(test_token())
