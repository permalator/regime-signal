"""Pytest configuration and fixtures."""

import pytest
import pandas as pd
import numpy as np


@pytest.fixture
def sample_ohlcv_data() -> pd.DataFrame:
    """Sample OHLCV data for testing."""
    dates = pd.date_range("2024-01-01", periods=100, freq="1h")

    # Generate synthetic price data
    np.random.seed(42)
    price = 50000 + np.random.randn(100).cumsum()

    df = pd.DataFrame({
        "timestamp": dates,
        "open": price,
        "high": price * 1.01,
        "low": price * 0.99,
        "close": price,
        "volume": np.random.randint(1000, 10000, 100),
    })

    return df


@pytest.fixture
def sample_indicators() -> dict:
    """Sample calculated indicators."""
    return {
        "volatility": 0.3,
        "atr": 500,
        "sma_50": 50500,
        "sma_200": 49800,
        "price_vs_sma50": 0.02,
        "price_vs_sma200": -0.01,
        "adf_pvalue": 0.01,
        "is_stationary": True,
        "hurst_exponent": 0.6,
        "rsi": 55,
    }
