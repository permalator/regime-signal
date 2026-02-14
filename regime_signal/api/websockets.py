"""WebSocket support for live regime updates."""

import asyncio
import json
from typing import Set

from fastapi import WebSocket, WebSocketDisconnect, status

from regime_signal.providers import CCXTProvider
from regime_signal.analyzers import CompositeAnalyzer
from regime_signal.core.logging import get_logger

logger = get_logger(__name__)


class ConnectionManager:
    """Manage WebSocket connections."""

    def __init__(self):
        """Initialize connection manager."""
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket, symbol: str):
        """Accept new connection.

        Args:
            websocket: WebSocket connection
            symbol: Symbol subscription
        """
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"WebSocket connected for {symbol}. Total: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket, symbol: str):
        """Remove connection.

        Args:
            websocket: WebSocket connection
            symbol: Symbol subscription
        """
        self.active_connections.discard(websocket)
        logger.info(f"WebSocket disconnected for {symbol}. Total: {len(self.active_connections)}")

    async def broadcast(self, symbol: str, message: dict):
        """Broadcast message to all subscribers of a symbol.

        Args:
            symbol: Target symbol
            message: Message to broadcast
        """
        # Only send to connections interested in this symbol
        # For now, send to all (can be optimized)
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(message))
            except Exception as e:
                logger.error(f"Failed to send WebSocket message: {e}")


# Global connection manager
manager = ConnectionManager()


async def regime_stream_task(symbol: str, interval: int = 60):
    """Background task to stream regime updates.

    Args:
        symbol: Trading pair symbol
        interval: Update interval in seconds
    """
    provider = CCXTProvider()
    analyzer = CompositeAnalyzer()

    while True:
        try:
            # Fetch latest data
            snapshot = await provider.get_market_snapshot(symbol)
            df = await provider.fetch_ohlcv(symbol=symbol, limit=100)

            # Analyze
            result = await analyzer.analyze(df, snapshot)

            # Broadcast
            await manager.broadcast(symbol, {
                "type": "regime_update",
                "symbol": symbol,
                "data": {
                    "regime": result["regime"].value,
                    "confidence": result["confidence"],
                    "timestamp": snapshot.get("timestamp"),
                    "close_price": snapshot.get("close"),
                },
            })

        except Exception as e:
            logger.error(f"Error in regime stream for {symbol}: {e}")

        await asyncio.sleep(interval)


async def websocket_endpoint(websocket: WebSocket, symbol: str):
    """WebSocket endpoint for live regime updates.

    Args:
        websocket: WebSocket connection
        symbol: Trading pair to subscribe
    """
    await manager.connect(websocket, symbol)

    try:
        # Start background streaming task
        task = asyncio.create_task(regime_stream_task(symbol))

        # Keep connection alive
        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        manager.disconnect(websocket, symbol)
        if task:
            task.cancel()
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket, symbol)
        if task:
            task.cancel()
