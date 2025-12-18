# KekiusTrader_Speed

Ultra-low latency real-time price monitoring service for Solana tokens with full on-chain integration.

## Overview

KekiusTrader_Speed is a high-performance microservice that provides real-time price updates for Solana tokens by directly subscribing to liquidity pool accounts on-chain. It discovers pools, monitors AMM state changes, and broadcasts price updates via WebSocket with sub-500ms latency.

## Features

### Core Capabilities
- **🔍 Pool Discovery**: Automatically finds liquidity pools for any token using DexScreener API
- **⚡ Real-time Monitoring**: Direct Solana RPC WebSocket subscriptions to pool accounts
- **🏦 Multi-DEX Support**: Parses Raydium AMM V4 and Pump.fun bonding curves
- **📊 Price Calculation**: Calculates prices from pool reserves with decimal precision
- **📡 WebSocket Broadcasting**: Ultra-low latency price streaming to connected clients
- **📈 Latency Tracking**: Built-in metrics for monitoring end-to-end latency
- **🐳 Docker Ready**: Complete containerization with docker-compose

### Supported DEX Protocols
- **Raydium**: AMM V4 liquidity pools
- **Pump.fun**: Bonding curve mechanics
- **Meteora**: Dynamic pools (via DexScreener)
- **Extensible**: Easy to add new DEX parsers

## Architecture

```
┌─────────────────┐
│  Solana RPC WS  │
└────────┬────────┘
         │ accountSubscribe
         ▼
┌─────────────────────┐      ┌──────────────────┐
│  Pool Discovery     │─────▶│  Solana Client   │
│  - DexScreener API  │      │  - WS Connection │
│  - 5min cache       │      │  - Auto-reconnect│
└─────────────────────┘      └────────┬─────────┘
                                      │
                   ┌──────────────────┴──────────────────┐
                   │                                     │
            ┌──────▼──────┐                     ┌───────▼──────┐
            │ Raydium     │                     │  Pump.fun    │
            │ Parser      │                     │  Parser      │
            └──────┬──────┘                     └───────┬──────┘
                   │                                     │
                   └──────────────────┬──────────────────┘
                                      ▼
                              ┌───────────────┐
                              │ Price Calc    │
                              │ + Latency     │
                              └───────┬───────┘
                                      │
                                      ▼
                              ┌───────────────┐
                              │ WebSocket     │
                              │ Broadcast     │
                              └───────────────┘
                                      │
                         ┌────────────┼────────────┐
                         ▼            ▼            ▼
                    [Client 1]  [Client 2]  [Sniper]
```

## Installation

### Docker (Recommended)

```bash
# Clone the repository
cd KekiusTrader_Speed

# Build and start
docker-compose up -d

# View logs
docker-compose logs -f speed
```

### Local Development

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the service
python main.py
```

## Configuration

Create a `.env` file (see `.env.example`):

```env
# Solana RPC Configuration
# For production, use a premium RPC provider (Helius, QuickNode, Triton)
SOLANA_WS_URL=wss://api.mainnet-beta.solana.com
SOLANA_RPC_URL=https://api.mainnet-beta.solana.com

# Logging
LOG_LEVEL=INFO

# Service
SERVICE_NAME=KekiusTrader_Speed
```

## API Endpoints

### Health Check
```
GET /health
```

Returns service status and active connections.

**Response:**
```json
{
  "status": "healthy",
  "active_connections": 3,
  "service": "KekiusTrader_Speed"
}
```

### WebSocket Price Stream
```
WS /ws
```

Connect to receive real-time price updates.

**Message Format:**
```json
{
  "type": "price_update",
  "mint": "4nswj3o1Lo9iWYvvRJxUD8vbCy9ay7QQoXYcncHNbonk",
  "data": {
    "price": "1.23456789",
    "base_reserve": 1000000000,
    "quote_reserve": 1234567890,
    "latency_ms": 245.3,
    "timestamp": 1234567890.123
  }
}
```

## Testing

### Pool Discovery Test
```bash
python core/pool_discovery.py
```

Tests pool discovery for a sample token. Should find multiple pools across different DEXes.

### WebSocket Test
```bash
python test_speed.py
```

Tests WebSocket broadcasting with simulated price updates.

### Real Latency Test
```bash
python test_real_latency.py
```

Subscribes to real Solana pools and measures end-to-end latency. Requires active trading on monitored pools.

## Performance Metrics

Based on testing with token `4nswj3o1Lo9iWYvvRJxUD8vbCy9ay7QQoXYcncHNbonk`:

- **Pool Discovery**: ~300ms (DexScreener API, cached 5min)
- **Pools Found**: 10 pools (2 Raydium, 8 Meteora)
- **Expected Latency**: 100-400ms (Solana confirmation + network)
- **Target Latency**: <500ms end-to-end

### Event Loop
- **uvloop**: 2-4x faster than standard asyncio
- **WebSocket Protocol**: Minimal overhead
- **Direct RPC**: No intermediary services

## Integration with KekiusTrader Ecosystem

### Sniper Integration
The Sniper service connects to Speed via WebSocket at `ws://kekius_speed:8002/ws` (Docker) for real-time price feeds.

### Network Configuration
Ensure all services are on the same Docker network:
```yaml
networks:
  kekius-network:
    external: true
```

## Development

### Project Structure
```
KekiusTrader_Speed/
├── core/
│   ├── amm_parsers/          # DEX-specific parsers
│   │   ├── raydium.py        # Raydium AMM V4
│   │   └── pumpfun.py        # Pump.fun bonding curve
│   ├── pool_discovery.py     # Pool discovery service
│   ├── price_calculator.py   # Price calculation + metrics
│   ├── solana_client.py      # Solana RPC WebSocket
│   ├── websocket_server.py   # FastAPI WebSocket server
│   └── engine.py             # Main orchestration
├── config.py                 # Configuration
├── main.py                   # Entry point
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

### Adding New DEX Support

1. Create parser in `core/amm_parsers/your_dex.py`
2. Implement `parse_pool_data(account_data: bytes)` method
3. Add to `solana_client.py` parser chain
4. Update documentation

## Troubleshooting

### No Price Updates Received
- **Cause**: No trading activity on monitored pools
- **Solution**: Normal behavior during low volume periods

### Connection Timeouts
- **Cause**: Public RPC rate limiting
- **Solution**: Use premium RPC provider (Helius, QuickNode)

### High Latency
- **Cause**: Network distance to RPC or slow RPC
- **Solution**: Use geographically closer RPC or premium provider

## License

MIT

## Contributing

Contributions welcome! Please ensure:
- Code follows existing style
- Tests pass
- Documentation updated
- Latency impact minimized

