from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from typing import List, Dict, Any
import asyncio
import json
from decimal import Decimal

class CustomJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return str(obj)
        return super().default(obj)

class WebSocketServer:
    """
    WebSocket server for broadcasting real-time price updates.
    Ultra-low latency price streaming service.
    """
    def __init__(self, engine=None):
        self.app = FastAPI(title="KekiusTrader_Speed", version="1.0.0")
        self.active_connections: List[WebSocket] = []
        self.engine = engine  # Reference to SpeedEngine for subscription management
        self.setup_routes()
        self.setup_cors()

    def setup_cors(self):
        """Configure CORS"""
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    def setup_routes(self):
        """Setup FastAPI routes"""
        
        @self.app.get("/health")
        async def health_check():
            return {
                "status": "healthy",
                "active_connections": len(self.active_connections),
                "service": "KekiusTrader_Speed",
                "subscribed_mints": len(self.engine.get_subscribed_mints()) if self.engine else 0
            }
        
        @self.app.post("/subscribe/{mint}")
        async def subscribe_mint(mint: str):
            """Subscribe to price updates for a specific mint"""
            if not self.engine:
                return {"status": "error", "error": "Engine not available"}
            result = await self.engine.subscribe_to_mint(mint)
            return result
        
        @self.app.post("/unsubscribe/{mint}")
        async def unsubscribe_mint(mint: str):
            """Unsubscribe from price updates for a specific mint"""
            if not self.engine:
                return {"status": "error", "error": "Engine not available"}
            result = await self.engine.unsubscribe_from_mint(mint)
            return result
        
        @self.app.get("/subscribed")
        async def get_subscribed_mints():
            """Get list of currently subscribed mints"""
            if not self.engine:
                return {"status": "error", "error": "Engine not available", "mints": []}
            mints = self.engine.get_subscribed_mints()
            return {"status": "ok", "mints": mints, "count": len(mints)}

        @self.app.websocket("/ws")
        async def websocket_endpoint(websocket: WebSocket):
            await self.connect(websocket)
            try:
                while True:
                    # Keep connection alive
                    await websocket.receive_text()
            except WebSocketDisconnect:
                await self.disconnect(websocket)

    async def connect(self, websocket: WebSocket):
        """Accept and register new WebSocket connection"""
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"✅ WebSocket client connected. Total connections: {len(self.active_connections)}")

    async def disconnect(self, websocket: WebSocket):
        """Remove WebSocket connection"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(f"❌ WebSocket client disconnected. Total connections: {len(self.active_connections)}")

    async def broadcast_price_update(self, mint: str, price_data: Dict[str, Any]):
        """
        Broadcast price update to all connected clients.
        Ultra-low latency broadcast.
        """
        message = {
            "type": "price_update",
            "mint": mint,
            "data": price_data,
            "timestamp": price_data.get("timestamp")
        }
        
        json_message = json.dumps(message, cls=CustomJSONEncoder)
        
        # Broadcast to all connections
        for connection in self.active_connections[:]:  # Use slice to avoid modification during iteration
            try:
                await connection.send_text(json_message)
            except Exception as e:
                logger.error(f"Error broadcasting to client: {e}")
                await self.disconnect(connection)
