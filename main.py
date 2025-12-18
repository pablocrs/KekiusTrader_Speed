import asyncio
from core.engine import SpeedEngine
from loguru import logger
import signal

async def main():
    engine = SpeedEngine()
    
    # Handle signals
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, lambda: asyncio.create_task(engine.stop()))
    
    try:
        await engine.start()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
    finally:
        await engine.stop()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
