import asyncio
import uvloop
from loguru import logger
from config import settings
from core.websocket_server import WebSocketServer
from core.solana_client import SolanaClient
import uvicorn

# Use uvloop for higher performance
asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())

class SpeedEngine:
    """
    Main orchestration engine for KekiusTrader_Speed.
    """
    def __init__(self):
        self.solana_client = SolanaClient(self.on_price_update)
        self.websocket_server = WebSocketServer(engine=self)  # Pass engine reference
        self.running = False
        self.subscribed_mints: set = set()  # Track subscribed mints

    async def start(self):
        """Start all components"""
        logger.info(f"🏎️ Starting {settings.SERVICE_NAME}...")
        
        # Start Solana Client
        await self.solana_client.connect()
        
        # Start listener task
        self.running = True
        asyncio.create_task(self.solana_client.listen())
        
        logger.info("✅ Speed Engine running")
        
        # Start FastAPI/WebSocket server
        config = uvicorn.Config(
            self.websocket_server.app,
            host="0.0.0.0",
            port=8002,
            log_level="info"
        )
        server = uvicorn.Server(config)
        await server.serve()

    async def on_price_update(self, mint: str, price_data: dict):
        """Callback when Solana Client receives a price update"""
        # Forward to WebSocket Server
        await self.websocket_server.broadcast_price_update(mint, price_data)
    
    async def subscribe_to_mint(self, mint: str) -> dict:
        """
        Subscribe to price updates for a specific mint.
        
        Args:
            mint: Token mint address
            
        Returns:
            Status dictionary
        """
        try:
            if mint in self.subscribed_mints:
                logger.info(f"Mint {mint[:10]}... already subscribed")
                return {"status": "already_subscribed", "mint": mint}
            
            # Subscribe via Solana Client
            await self.solana_client.subscribe_to_token(mint)
            self.subscribed_mints.add(mint)
            self.solana_client.subscribed_mints.add(mint)
            
            logger.info(f"✅ Subscribed to mint: {mint[:10]}...")
            return {"status": "subscribed", "mint": mint}
        except Exception as e:
            logger.error(f"Error subscribing to mint {mint[:10]}...: {e}")
            return {"status": "error", "mint": mint, "error": str(e)}
    
    async def unsubscribe_from_mint(self, mint: str) -> dict:
        """
        Unsubscribe from price updates for a specific mint.
        
        Args:
            mint: Token mint address
            
        Returns:
            Status dictionary
        """
        try:
            if mint not in self.subscribed_mints:
                return {"status": "not_subscribed", "mint": mint}
            
            result = await self.solana_client.unsubscribe_from_mint(mint)
            if result.get("status") in {"unsubscribed", "partial"}:
                self.subscribed_mints.discard(mint)
            logger.info(f"Unsubscribe result for {mint[:10]}...: {result}")
            return result
        except Exception as e:
            logger.error(f"Error unsubscribing from mint {mint[:10]}...: {e}")
            return {"status": "error", "mint": mint, "error": str(e)}
    
    def get_subscribed_mints(self) -> list:
        """Get list of currently subscribed mints"""
        return list(self.subscribed_mints)

    async def stop(self):
        """Graceful shutdown"""
        logger.info("Stopping Speed Engine...")
        self.running = False
        await self.solana_client.stop()
