import zmq
import zmq.asyncio
import json
from loguru import logger
from typing import Dict, Any
from config import settings

class StreamServer:
    """
    Publishes price updates to subscribers via ZeroMQ PUB socket.
    This allows for ultra-low latency IPC with the Sniper service.
    """
    def __init__(self):
        self.context = zmq.asyncio.Context()
        self.socket = self.context.socket(zmq.PUB)
        self.address = f"tcp://{settings.ZMQ_PUB_HOST}:{settings.ZMQ_PUB_PORT}"
        
    async def start(self):
        """Bind the ZMQ socket"""
        try:
            self.socket.bind(self.address)
            logger.info(f"🚀 ZMQ Stream Server bound to {self.address}")
        except Exception as e:
            logger.error(f"Failed to bind ZMQ socket: {e}")
            raise

    async def publish_price_update(self, mint: str, price_data: Dict[str, Any]):
        """
        Publish a price update for a specific mint.
        Topic format: 'price.<mint_address>'
        """
        topic = f"price.{mint}"
        message = {
            "type": "price_update",
            "mint": mint,
            "data": price_data,
            "timestamp": price_data.get("timestamp")
        }
        
        try:
            # Send multipart message: [topic, json_payload]
            await self.socket.send_multipart([
                topic.encode('utf-8'),
                json.dumps(message).encode('utf-8')
            ])
            # logger.debug(f"Published update for {mint}")
        except Exception as e:
            logger.error(f"Error publishing price update: {e}")

    async def stop(self):
        """Close the ZMQ socket and context"""
        self.socket.close()
        self.context.term()
        logger.info("ZMQ Stream Server stopped")
