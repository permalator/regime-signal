"""Enum definitions for regime types."""

from enum import Enum


class RegimeType(str, Enum):
    """Market regime types."""

    TREND = "trend"
    CHOP = "chop"
    PANIC = "panic"
    COMPRESSION = "compression"
    CASCADE = "cascade"

    @classmethod
    def from_string(cls, value: str) -> "RegimeType":
        """Convert string to RegimeType.

        Args:
            value: String value

        Returns:
            RegimeType or raises ValueError
        """
        try:
            return cls(value.upper())
        except ValueError:
            valid = [r.value for r in cls]
            raise ValueError(f"Invalid regime type: {value}. Valid options: {valid}")


class TrendDirection(str, Enum):
    """Trend direction."""

    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"


class ConfidenceLevel(str, Enum):
    """Confidence levels for regime detection."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"
