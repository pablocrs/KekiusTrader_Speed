"""
Test script for KekiusTrader_Speed service
Tests WebSocket broadcasting with a specific token
"""
import asyncio
import websockets
from core.websocket_server import WebSocketServer
from loguru import logger
import time
from decimal import Decimal

# Test token
TEST_TOKEN = "4nswj3o1Lo9iWYvvRJxUD8vbCy9ay7QQoXYcncHNbonk"

async def test_client():
    """Simulate a client connecting to Speed service"""
    uri = "ws://localhost:8002/ws"
    
    try:
        async with websockets.connect(uri) as websocket:
            logger.info("✅ Test client connected to Speed service")
            
            # Listen for price updates
            async for message in websocket:
                logger.info(f"📨 Received: {message}")
                
    except Exception as e:
        logger.error(f"Test client error: {e}")

async def test_server():
    """Start Speed server and simulate price updates"""
    import uvicorn
    from fastapi import FastAPI
    
    # Create WebSocket server
    ws_server = WebSocketServer()
    
    # Start FastAPI server in background
    config = uvicorn.Config(
        ws_server.app,
        host="0.0.0.0",
        port=8002,
        log_level="info"
    )
    server = uvicorn.Server(config)
    
    async def run_server():
        await server.serve()
    
    # Start server task
    server_task = asyncio.create_task(run_server())
    
    # Wait for server to start
    await asyncio.sleep(2)
    
    # Start test client
    client_task = asyncio.create_task(test_client())
    
    # Wait for client to connect
    await asyncio.sleep(2)
    
    # Simulate price updates
    logger.info("🔄 Simulating price updates...")
    for i in range(5):
        price = Decimal("1.23") + Decimal(str(i * 0.01))
        price_data = {
            "price": price,
            "volume": Decimal("100000"),
            "timestamp": time.time(),
            "source": "test"
        }
        
        logger.info(f"📡 Broadcasting price update #{i+1}: {price}")
        await ws_server.broadcast_price_update(TEST_TOKEN, price_data)
        await asyncio.sleep(1)
    
    logger.info("✅ Test completed!")
    
    # Cleanup
    await asyncio.sleep(2)
    server_task.cancel()
    client_task.cancel()

async def main():
    logger.info(f"🏎️ Testing KekiusTrader_Speed with token: {TEST_TOKEN}")
    await test_server()

if __name__ == "__main__":
    asyncio.run(main())
