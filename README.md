# RegimeSignal

Market regime detection service using LangChain agents to analyze volatility, trends, and liquidity patterns.

## Overview

RegimeSignal is an AI-powered market regime detection system that classifies market conditions into actionable states. By combining statistical analysis with machine learning, it provides real-time regime classification for trading agents to adapt their strategies.

## Features

- **Real-time Market Data**: Price, volume, and volatility tracking
- **Regime Classification**: Trend, Chop, Panic, Compression, Cascade
- **Statistical Analysis**: ADF test, Hurst exponent, rolling metrics
- **ML-Based Detection**: LangChain agents for pattern recognition
- **Historical Tracking**: Full regime history for analysis
- **WebSocket Support**: Live regime updates
- **Multi-Asset**: Support for perpetual futures markets

## Tech Stack

- **Backend**: Python FastAPI
- **AI Framework**: LangChain patterns
- **Database**: PostgreSQL + SQLAlchemy (async)
- **Migrations**: Alembic
- **Math**: NumPy, Pandas, Statsmodels
- **WebSocket**: FastAPI WebSocket support

## Regime Types

| Regime | Description | Characteristics |
|---------|-------------|------------------|
| **Trend** | Directional market movement | Strong momentum, clear direction |
| **Chop** | Range-bound sideways | Low volatility, no clear direction |
| **Panic** | Extreme volatility spike | High volume, rapid price moves |
| **Compression** | Volatility squeeze | Decreasing volatility range |
| **Cascade** | Liquidation event | Chain reaction liquidations |

## Quick Start

```bash
# Install dependencies
poetry install

# Set up environment
cp env.example .env
# Edit .env with your API keys

# Run database migrations
alembic upgrade head

# Start server
poetry run uvicorn regime_signal.main:app --reload
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://regimesignal:regimesignal123@localhost:5432/regime_signal` |
| `REDIS_URL` | Redis connection string (optional) | `redis://localhost:6379/0` |
| `SECRET_KEY` | JWT signing secret | **Generate new one!** |
| `CCXT_API_KEY` | Exchange API key | Required for live data |
| `DEFAULT_SYMBOL` | Default trading pair | `BTC/USDT:USDT` |
| `TIMEFRAME` | Analysis timeframe | `1h` |
| `LOOKBACK_PERIOD` | Historical lookback bars | `100` |
| `DEBUG` | Debug mode | `False` |
| `LOG_LEVEL` | Logging level | `INFO` |

## Project Structure

```
regime-signal/
├── regime_signal/
│   ├── __init__.py
│   ├── main.py              # FastAPI app
│   ├── api/                 # API routes
│   ├── core/                 # Config, logging, security
│   ├── models/               # Database models
│   ├── analyzers/            # Statistical analysis modules
│   ├── providers/             # Market data providers
│   └── storage/              # Cache & history
├── tests/                  # Test suite
├── alembic/               # Database migrations
├── logs/                  # Log files
├── pyproject.toml          # Poetry dependencies
├── Dockerfile             # Docker build
├── docker-compose.yml      # Docker Compose
├── env.example            # Environment template
└── README.md             # This file
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/analyze` | Analyze current market regime |
| GET | `/api/v1/regimes` | List detected regimes |
| GET | `/api/v1/regimes/{symbol}/current` | Get current regime |
| GET | `/api/v1/regimes/{symbol}/history` | Get regime history |
| WS | `/ws/regimes/{symbol}` | WebSocket for live updates |
| POST | `/api/v1/backtest` | Backtest regime detection |
| GET | `/api/v1/metrics/{symbol}` | Get market metrics |

## Usage Example

```python
from regime_signal import RegimeClient

# Initialize client
client = RegimeClient(
    api_url="http://localhost:8003"
)

# Analyze current regime
regime = await client.analyze_symbol("BTC/USDT:USDT")
print(f"Current regime: {regime['type']}")
print(f"Confidence: {regime['confidence']}")

# Get regime history
history = await client.get_regime_history("BTC/USDT:USDT")
for r in history:
    print(f"{r['timestamp']}: {r['type']}")
```

## Links

- Website: https://permalator.com/
- Docs: https://permalator.gitbook.io/documentation/
- X: https://x.com/permalator
- GitHub: https://github.com/permalator

## License

MIT License - see [LICENSE](LICENSE) for details.
