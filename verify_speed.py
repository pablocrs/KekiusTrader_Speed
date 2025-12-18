import asyncio
import websockets
import json
import sys

async def verify_speed():
    uri = "ws://localhost:8002/ws"
    print(f"Connecting to {uri}...")
    try:
        async with websockets.connect(uri) as websocket:
            print("Connected! Waiting for messages...")
            
            # Subscribe to a test mint (SOL)
            subscribe_msg = {
                "action": "subscribe",
                "mints": ["So11111111111111111111111111111111111111112"]
            }
            await websocket.send(json.dumps(subscribe_msg))
            print(f"Sent subscription: {subscribe_msg}")
            
            # Wait for a few messages
            for i in range(5):
                try:
                    message = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                    print(f"Received message {i+1}: {message}")
                except asyncio.TimeoutError:
                    print("Timeout waiting for message")
                    break
                    
            print("Verification complete.")
            
    except Exception as e:
        print(f"Connection failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(verify_speed())
