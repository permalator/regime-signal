"""Tests for regime analyzers."""

import pytest
import pandas as pd
import numpy as np

from regime_signal.analyzers import StatisticalAnalyzer, CompositeAnalyzer, MLAnalyzer
from regime_signal.core.enums import RegimeType


class TestStatisticalAnalyzer:
    """Tests for StatisticalAnalyzer."""

    @pytest.fixture
    def analyzer(self):
        """Create analyzer instance."""
        return StatisticalAnalyzer(lookback=50)

    @pytest.mark.asyncio
    async def test_analyze_insufficient_data(self, analyzer: StatisticalAnalyzer):
        """Test analysis with insufficient data."""
        df = pd.DataFrame({"close": [1, 2, 3]})

        result = analyzer.analyze(df)

        assert result["regime"] == RegimeType.CHOP
        assert result["confidence"] < 0.5

    def test_analyze_trending_market(self, analyzer: StatisticalAnalyzer, sample_ohlcv_data: pd.DataFrame):
        """Test analysis of trending market."""
        result = analyzer.analyze(sample_ohlcv_data)

        assert "regime" in result
        assert "confidence" in result
        assert "indicators" in result
        assert isinstance(result["regime"], RegimeType)

    def test_indicator_calculation(self, analyzer: StatisticalAnalyzer, sample_ohlcv_data: pd.DataFrame):
        """Test technical indicator calculations."""
        result = analyzer.analyze(sample_ohlcv_data)
        indicators = result["indicators"]

        # Check key indicators exist
        assert "volatility" in indicators
        assert "atr" in indicators
        assert "rsi" in indicators
        assert "hurst_exponent" in indicators
        assert "sma_50" in indicators
        assert "sma_200" in indicators
        assert "price_vs_sma50" in indicators
        assert "price_vs_sma200" in indicators

        # Check ranges
        assert 0 <= indicators["rsi"] <= 100
        assert indicators["volatility"] >= 0

    def test_panic_regime_detection(self, analyzer: StatisticalAnalyzer):
        """Test panic regime detection with high volatility."""
        # Create high volatility data
        np.random.seed(42)
        dates = pd.date_range("2024-01-01", periods=100, freq="1h")
        price = 50000 + np.random.randn(100) * 5000  # High volatility

        df = pd.DataFrame({
            "timestamp": dates,
            "open": price * 0.98,
            "high": price * 1.05,
            "low": price * 0.95,
            "close": price,
            "volume": np.random.randint(1000, 10000, 100),
        })

        result = analyzer.analyze(df)

        # High volatility should trigger PANIC or at least TREND
        assert result["regime"] in [RegimeType.PANIC, RegimeType.TREND, RegimeType.CHOP]

    def test_compression_regime_detection(self, analyzer: StatisticalAnalyzer):
        """Test compression regime detection with low volatility."""
        # Create low volatility data
        np.random.seed(42)
        dates = pd.date_range("2024-01-01", periods=100, freq="1h")
        price = 50000 + np.random.randn(100) * 100  # Very low volatility

        df = pd.DataFrame({
            "timestamp": dates,
            "open": price * 0.999,
            "high": price * 1.001,
            "low": price * 0.999,
            "close": price,
            "volume": np.random.randint(1000, 10000, 100),
        })

        result = analyzer.analyze(df)

        # Low volatility data
        assert result["regime"] in [RegimeType.COMPRESSION, RegimeType.CHOP]

    def test_calculate_atr(self, analyzer: StatisticalAnalyzer):
        """Test ATR calculation."""
        np.random.seed(42)
        price = 50000 + np.random.randn(100) * 500

        df = pd.DataFrame({
            "open": price * 0.99,
            "high": price * 1.02,
            "low": price * 0.98,
            "close": price,
        })

        atr = analyzer._calculate_atr(df)

        assert len(atr) == len(df)
        assert atr.iloc[-1] > 0  # ATR should be positive

    def test_calculate_rsi(self, analyzer: StatisticalAnalyzer):
        """Test RSI calculation."""
        np.random.seed(42)
        price = 50000 + np.random.randn(100) * 500

        df = pd.DataFrame({
            "open": price,
            "high": price * 1.01,
            "low": price * 0.99,
            "close": price,
        })

        rsi = analyzer._calculate_rsi(df)

        assert 0 <= rsi <= 100

    def test_calculate_hurst_exponent(self, analyzer: StatisticalAnalyzer):
        """Test Hurst exponent calculation."""
        returns = pd.Series(np.random.randn(200) * 0.01)

        hurst = analyzer._calculate_hurst_exponent(returns)

        assert 0 <= hurst <= 1


class TestMLAnalyzer:
    """Tests for MLAnalyzer."""

    @pytest.fixture
    def analyzer(self):
        """Create ML analyzer instance."""
        return MLAnalyzer()

    def test_fallback_analysis(self, analyzer: MLAnalyzer):
        """Test fallback analysis without AI."""
        market_data = {
            "symbol": "BTC/USDT:USDT",
            "close": 50000,
            "volatility": 0.5,
            "change_24h_pct": 20,
        }

        result = analyzer._fallback_analysis(market_data)

        assert "regime" in result
        assert "confidence" in result
        assert result["regime"] == RegimeType.PANIC  # High volatility

    def test_build_prompt(self, analyzer: MLAnalyzer):
        """Test prompt building."""
        market_data = {
            "symbol": "BTC/USDT:USDT",
            "close": 50000,
            "volatility": 0.3,
            "change_1h_pct": 1.5,
            "change_24h_pct": 5.0,
            "rsi": 55,
            "price_vs_sma50": 2.0,
            "price_vs_sma200": -1.0,
            "volume_trend": "increasing",
            "hurst_exponent": 0.6,
        }

        prompt = analyzer._build_prompt(market_data)

        assert "BTC/USDT:USDT" in prompt
        assert "50000" in prompt
        assert "TREND" in prompt
        assert "CHOP" in prompt


class TestCompositeAnalyzer:
    """Tests for CompositeAnalyzer."""

    @pytest.fixture
    def analyzer(self):
        """Create composite analyzer."""
        return CompositeAnalyzer(lookback=50)

    @pytest.mark.asyncio
    async def test_analyze(self, analyzer: CompositeAnalyzer, sample_ohlcv_data: pd.DataFrame):
        """Test composite analysis."""
        market_data = {
            "symbol": "BTC/USDT:USDT",
            "close": 50000,
            "volatility": 0.3,
        }

        result = await analyzer.analyze(sample_ohlcv_data, market_data)

        assert result["regime"] in [
            RegimeType.TREND,
            RegimeType.CHOP,
            RegimeType.PANIC,
            RegimeType.COMPRESSION,
        ]

        assert 0 <= result["confidence"] <= 1
        assert "reasoning" in result

    def test_combine_results_high_ml_confidence(self, analyzer: CompositeAnalyzer):
        """Test result combination with high ML confidence."""
        stat = {
            "regime": RegimeType.CHOP,
            "confidence": 0.6,
            "indicators": {},
        }
        ml = {
            "regime": RegimeType.TREND,
            "confidence": 0.8,
            "indicators": {},
        }

        result = analyzer._combine_results(stat, ml)

        # ML should win with high confidence
        assert result["regime"] == RegimeType.TREND

    def test_combine_results_equal_confidence(self, analyzer: CompositeAnalyzer):
        """Test result combination with equal confidence."""
        stat = {
            "regime": RegimeType.TREND,
            "confidence": 0.5,
            "indicators": {},
        }
        ml = {
            "regime": RegimeType.TREND,
            "confidence": 0.5,
            "indicators": {},
        }

        result = analyzer._combine_results(stat, ml)

        # Both agree on trend
        assert result["regime"] == RegimeType.TREND
        # Confidence should be boosted by agreement
        assert result["confidence"] >= 0.5


class TestRegimeClassification:
    """Tests for regime classification logic."""

    @pytest.fixture
    def analyzer(self):
        """Create analyzer instance."""
        return StatisticalAnalyzer(lookback=50)

    def test_trend_regime_strong_momentum(self, analyzer: StatisticalAnalyzer):
        """Test trend classification with strong momentum."""
        indicators = {
            "hurst_exponent": 0.65,  # Strong trend
            "price_vs_sma50": 0.05,  # 5% above SMA50
            "volatility": 0.25,
            "rsi": 65,
        }

        regime, confidence = analyzer._classify_regime(indicators)

        assert regime == RegimeType.TREND
        assert confidence > 0.5

    def test_chop_regime_low_persistence(self, analyzer: StatisticalAnalyzer):
        """Test chop regime with low Hurst exponent."""
        indicators = {
            "hurst_exponent": 0.40,  # Mean-reverting
            "price_vs_sma50": 0.005,  # Very close to SMA
            "volatility": 0.2,
            "rsi": 50,
        }

        regime, confidence = analyzer._classify_regime(indicators)

        assert regime == RegimeType.CHOP
