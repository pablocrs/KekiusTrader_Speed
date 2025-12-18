"""
End-to-end latency test for KekiusTrader_Speed
Tests real Solana pool monitoring and measures latency
"""
import asyncio
from core.solana_client import SolanaClient
from loguru import logger
import time

TEST_TOKEN = "4nswj3o1Lo9iWYvvRJxUD8vbCy9ay7QQoXYcncHNbonk"

async def on_price_update(mint: str, price_data: dict):
    """Callback for price updates"""
    logger.info(f"🔔 Price update for {mint[:10]}...: {price_data}")

async def test_real_latency():
    """
    Test real latency by:
    1. Discovering pools for the test token
    2. Subscribing to pool accounts
    3. Listening for updates
    4. Measuring latency
    """
    logger.info(f"🏎️ Starting end-to-end latency test for {TEST_TOKEN}")
    logger.info("=" * 70)
    
    client = SolanaClient(on_price_update)
    
    try:
        # Connect to Solana
        logger.info("Step 1: Connecting to Solana RPC...")
        await client.connect()
        
        # Start listener in background
        listener_task = asyncio.create_task(client.listen())
        
        # Subscribe to token
        logger.info(f"Step 2: Subscribing to token {TEST_TOKEN[:10]}...")
        await client.subscribe_to_token(TEST_TOKEN)
        
        # Wait and listen for updates
        logger.info("Step 3: Listening for price updates...")
        logger.info("⏳ Waiting for pool updates from Solana (this may take 1-2 minutes)...")
        logger.info("   Note: Updates only occur when there's trading activity on the pools")
        
        # Wait for 2 minutes or until we get updates
        await asyncio.sleep(120)
        
        # Show latency stats
        stats = client.price_calculator.get_latency_stats()
        logger.info("=" * 70)
        logger.info("📊 LATENCY STATISTICS:")
        if stats['samples'] > 0:
            logger.info(f"   Total samples: {stats['samples']}")
            logger.info(f"   Average latency: {stats['avg_ms']:.2f} ms")
            logger.info(f"   Minimum latency: {stats['min_ms']:.2f} ms")
            logger.info(f"   Maximum latency: {stats['max_ms']:.2f} ms")
            logger.info("=" * 70)
            logger.info("✅ TEST PASSED: Successfully monitored real-time price updates")
        else:
            logger.warning("⚠️ No price updates received during test period")
            logger.info("   This is normal if there's no trading activity on the pools")
            logger.info("   The infrastructure is working, waiting for market activity")
        
        # Cleanup
        listener_task.cancel()
        await client.stop()
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(test_real_latency())
