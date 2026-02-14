"""CCXT market data provider."""

import ccxt.async_support as ccxt
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional

from regime_signal.core.config import get_settings
from regime_signal.core.enums import RegimeType


class CCXTProvider:
    """Market data provider using CCXT."""

    def __init__(
        self,
        exchange: Optional[str] = None,
        api_key: Optional[str] = None,
        secret: Optional[str] = None,
    ):
        """Initialize CCXT provider.

        Args:
            exchange: Exchange name (e.g., binance, bybit)
            api_key: API key
            secret: API secret
        """
        settings = get_settings()

        exchange_name = exchange or settings.ccxt_exchange

        # Initialize exchange
        exchange_class = getattr(ccxt, exchange_name)

        options = {
            "enableRateLimit": True,
        }

        if api_key:
            options["apiKey"] = api_key
        if secret:
            options["secret"] = secret

        self.exchange = exchange_class(options)
        self.symbol = settings.default_symbol

    async def fetch_ohlcv(
        self,
        symbol: Optional[str] = None,
        timeframe: Optional[str] = None,
        limit: int = 100,
    ) -> pd.DataFrame:
        """Fetch OHLCV data.

        Args:
            symbol: Trading pair
            timeframe: Timeframe (1m, 5m, 1h, etc.)
            limit: Number of candles

        Returns:
            DataFrame with OHLCV data
        """
        sym = symbol or self.symbol
        tf = timeframe or self.exchange.timeframes.get("1h", "1h")

        try:
            ohlcv = await self.exchange.fetch_ohlcv(sym, tf, limit=limit)

            df = pd.DataFrame(
                ohlcv,
                columns=["timestamp", "open", "high", "low", "close", "volume"],
            )

            # Convert timestamp
            df["datetime"] = pd.to_datetime(df["timestamp"], unit="ms")

            return df

        except Exception as e:
            raise RuntimeError(f"Failed to fetch OHLCV: {e}")

    async def fetch_ticker(self, symbol: Optional[str] = None) -> dict:
        """Fetch current ticker.

        Args:
            symbol: Trading pair

        Returns:
            Ticker data
        """
        sym = symbol or self.symbol

        try:
            ticker = await self.exchange.fetch_ticker(sym)

            return {
                "symbol": sym,
                "last": ticker.get("last"),
                "bid": ticker.get("bid"),
                "ask": ticker.get("ask"),
                "volume": ticker.get("baseVolume"),
                "change": ticker.get("change"),
                "percentage": ticker.get("percentage"),
            }

        except Exception as e:
            raise RuntimeError(f"Failed to fetch ticker: {e}")

    async def get_market_snapshot(self, symbol: Optional[str] = None) -> dict:
        """Get comprehensive market snapshot for analysis.

        Args:
            symbol: Trading pair

        Returns:
            Market snapshot data
        """
        sym = symbol or self.symbol
        settings = get_settings()

        # Fetch historical data
        df = await self.fetch_ohlcv(
            symbol=sym,
            timeframe=settings.timeframe,
            limit=settings.lookback_period,
        )

        if df.empty:
            return {"symbol": sym}

        # Calculate indicators
        close = df["close"]

        # Returns
        change_1h = close.pct_change(1).iloc[-1] * 100 if len(close) > 1 else 0
        change_24h = close.pct_change(24).iloc[-1] * 100 if len(close) > 24 else 0

        # Volatility
        returns = close.pct_change()
        volatility = returns.rolling(20).std() * np.sqrt(252)
        vol_value = volatility.iloc[-1] if len(volatility) > 0 else 0

        # Moving averages
        sma_50 = close.rolling(50).mean()
        sma_200 = close.rolling(200).mean()

        vs_sma50 = (close.iloc[-1] / sma_50.iloc[-1] - 1) * 100 if len(sma_50) > 0 else 0
        vs_sma200 = (close.iloc[-1] / sma_200.iloc[-1] - 1) * 100 if len(sma_200) > 0 else 0

        # RSI
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))

        # Volume trend
        volume_ma = df["volume"].rolling(20).mean()
        volume_trend = "increasing" if df["volume"].iloc[-1] > volume_ma.iloc[-1] else "decreasing"

        import numpy as np

        return {
            "symbol": sym,
            "timestamp": df["datetime"].iloc[-1].isoformat(),
            "close": close.iloc[-1],
            "change_1h_pct": change_1h,
            "change_24h_pct": change_24h,
            "volatility": vol_value,
            "rsi": rsi.iloc[-1] if len(rsi) > 0 else 50,
            "price_vs_sma50": vs_sma50,
            "price_vs_sma200": vs_sma200,
            "volume": df["volume"].iloc[-1],
            "volume_trend": volume_trend,
            "hurst_exponent": 0.5,  # Would be calculated in analyzer
        }

    async def close(self):
        """Close exchange connection."""
        await self.exchange.close()
