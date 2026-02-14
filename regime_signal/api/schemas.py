"""API schemas for RegimeSignal."""

from typing import Optional
from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    """Schema for regime analysis request."""

    symbol: str = Field(..., min_length=1, max_length=50)
    timeframe: Optional[str] = Field(default="1h", max_length=10)
    use_ml: bool = Field(default=True)


class RegimeResponse(BaseModel):
    """Schema for regime response."""

    detection_id: int
    symbol: str
    regime: str
    confidence: float
    timestamp: str
    close_price: Optional[float]
    volatility: Optional[float]
    indicators: dict
    reasoning: Optional[str]


class RegimeHistoryResponse(BaseModel):
    """Schema for regime history."""

    symbol: str
    total_detections: int
    detections: list[dict]


class BacktestRequest(BaseModel):
    """Schema for backtesting request."""

    symbol: str = Field(..., min_length=1, max_length=50)
    start_date: str = Field(..., min_length=10)
    end_date: str = Field(..., min_length=10)
    timeframe: Optional[str] = Field(default="1h")


class BacktestResponse(BaseModel):
    """Schema for backtest response."""

    symbol: str
    total_periods: int
    regime_distribution: dict[str, int]
    accuracy_metrics: dict
