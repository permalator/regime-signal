"""Statistical regime detection analyzers."""

import numpy as np
import pandas as pd
from typing import Optional

from regime_signal.core.enums import RegimeType, TrendDirection


class StatisticalAnalyzer:
    """Statistical analyzer for regime detection."""

    def __init__(self, lookback: int = 100):
        """Initialize analyzer.

        Args:
            lookback: Number of periods to look back
        """
        self.lookback = lookback

    def analyze(self, df: pd.DataFrame) -> dict:
        """Analyze market data for regime detection.

        Args:
            df: DataFrame with OHLCV data

        Returns:
            Analysis results with regime classification
        """
        if len(df) < self.lookback:
            return {
                "regime": RegimeType.CHOP,
                "confidence": 0.1,
                "indicators": {},
            }

        # Calculate indicators
        indicators = self._calculate_indicators(df)

        # Classify regime
        regime, confidence = self._classify_regime(indicators)

        return {
            "regime": regime,
            "confidence": confidence,
            "indicators": indicators,
        }

    def _calculate_indicators(self, df: pd.DataFrame) -> dict:
        """Calculate technical indicators.

        Args:
            df: Price data

        Returns:
            Dictionary of indicators
        """
        close = df["close"]

        # Returns
        returns = close.pct_change()
        log_returns = np.log(close / close.shift(1))

        # Volatility
        volatility = returns.rolling(20).std() * np.sqrt(252)  # Annualized
        atr = self._calculate_atr(df)

        # Trend indicators
        sma_50 = close.rolling(50).mean()
        sma_200 = close.rolling(200).mean()

        # ADF test for stationarity
        from statsmodels.tsa.stattools import adfuller

        try:
            adf_result = adfuller(close.dropna(), maxlag=20)
            adf_pvalue = adf_result[1]  # p-value
            is_stationary = adf_pvalue < 0.05
        except Exception:
            adf_pvalue = 1.0
            is_stationary = False

        # Hurst exponent (trend persistence)
        hurst = self._calculate_hurst_exponent(log_returns.dropna())

        # Price momentum
        rsi = self._calculate_rsi(df)

        return {
            "volatility": volatility.iloc[-1] if len(volatility) > 0 else 0,
            "atr": atr.iloc[-1] if len(atr) > 0 else 0,
            "sma_50": sma_50.iloc[-1] if len(sma_50) > 0 else 0,
            "sma_200": sma_200.iloc[-1] if len(sma_200) > 0 else 0,
            "price_vs_sma50": (close.iloc[-1] / sma_50.iloc[-1] - 1) if len(sma_50) > 0 else 0,
            "price_vs_sma200": (close.iloc[-1] / sma_200.iloc[-1] - 1) if len(sma_200) > 0 else 0,
            "adf_pvalue": adf_pvalue,
            "is_stationary": is_stationary,
            "hurst_exponent": hurst,
            "rsi": rsi,
        }

    def _classify_regime(self, indicators: dict) -> tuple[RegimeType, float]:
        """Classify market regime based on indicators.

        Args:
            indicators: Technical indicators

        Returns:
            Tuple of (regime, confidence)
        """
        vol = indicators["volatility"]
        hurst = indicators["hurst_exponent"]
        vs_sma50 = indicators["price_vs_sma50"]
        rsi = indicators["rsi"]

        # Panic regime: Extreme volatility
        if vol > 0.5:  # Very high volatility
            return RegimeType.PANIC, 0.8

        # Compression regime: Low volatility
        if vol < 0.15:
            return RegimeType.COMPRESSION, 0.7

        # Trend regime: Strong directional movement
        if hurst > 0.55 and abs(vs_sma50) > 0.02:
            direction = TrendDirection.BULLISH if vs_sma50 > 0 else TrendDirection.BEARISH
            return RegimeType.TREND, 0.75

        # Chop regime: Range-bound, low persistence
        if hurst < 0.45 or abs(vs_sma50) < 0.01:
            return RegimeType.CHOP, 0.65

        # Cascade: Rapid price drops with high volume
        # This would need volume data analysis
        # Default to trend if unsure
        return RegimeType.TREND, 0.5

    def _calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate Average True Range.

        Args:
            df: OHLC data
            period: ATR period

        Returns:
            ATR series
        """
        high = df["high"]
        low = df["low"]
        close = df["close"]

        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))

        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

        return tr.rolling(period).mean()

    def _calculate_rsi(self, df: pd.DataFrame, period: int = 14) -> float:
        """Calculate Relative Strength Index.

        Args:
            df: OHLC data
            period: RSI period

        Returns:
            RSI value
        """
        close = df["close"]
        delta = close.diff()

        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()

        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))

        return rsi.iloc[-1] if len(rsi) > 0 else 50

    def _calculate_hurst_exponent(self, log_returns: pd.Series, max_lag: int = 20) -> float:
        """Calculate Hurst exponent for trend persistence.

        Args:
            log_returns: Log returns series
            max_lag: Maximum lag for calculation

        Returns:
            Hurst exponent (0-1 range)
        """
        try:
            from statsmodels.tsa.stattools import acf

            # Calculate autocorrelation
            acf_values = acf(log_returns.dropna(), nlags=max_lag)

            # Simple Hurst approximation
            # H > 0.5: trending, H < 0.5: mean-reverting
            if len(acf_values) < 2:
                return 0.5

            # Use R/S analysis approximation
            cumulative = log_returns.cumsum()
            range_value = cumulative.max() - cumulative.min()
            std_value = log_returns.std()

            if std_value == 0:
                return 0.5

            hurst = np.log(range_value / std_value) / np.log(len(log_returns))

            # Normalize to 0-1 range
            return max(0, min(1, hurst))

        except Exception:
            return 0.5  # Default to neutral
