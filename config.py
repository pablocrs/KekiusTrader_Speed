import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # Service Configuration
    SERVICE_NAME: str = "KekiusTrader_Speed"
    LOG_LEVEL: str = "INFO"
    
    # Solana Configuration
    # Default to a public RPC for now, but recommend a paid one for speed
    SOLANA_WS_URL: str = os.getenv("SOLANA_WS_URL", "wss://api.mainnet-beta.solana.com")
    SOLANA_RPC_URL: str = os.getenv("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
    
    # ZMQ Configuration
    ZMQ_PUB_PORT: int = 5555
    ZMQ_PUB_HOST: str = "127.0.0.1"
    
    # Monitoring Configuration
    PING_INTERVAL: int = 30  # Seconds to ping WebSocket

    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()
