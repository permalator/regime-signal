"""Composite analyzer combining statistical and ML approaches."""

from typing import Optional

import pandas as pd

from regime_signal.analyzers.statistical import StatisticalAnalyzer
from regime_signal.analyzers.ml import MLAnalyzer
from regime_signal.core.enums import RegimeType


class CompositeAnalyzer:
    """Composite analyzer using multiple methods."""

    def __init__(self, lookback: int = 100):
        """Initialize composite analyzer.

        Args:
            lookback: Number of periods to look back
        """
        self.statistical = StatisticalAnalyzer(lookback=lookback)
        self.ml = MLAnalyzer()

    async def analyze(self, df: df, market_data: dict) -> dict:
        """Analyze using both statistical and ML methods.

        Args:
            df: Historical price data
            market_data: Current market snapshot

        Returns:
            Composite analysis results
        """
        # Get statistical analysis
        stat_result = self.statistical.analyze(df)

        # Get ML analysis
        ml_result = await self.ml.analyze(market_data)

        # Combine results with weighted voting
        return self._combine_results(stat_result, ml_result)

    def _combine_results(self, stat: dict, ml: dict) -> dict:
        """Combine statistical and ML results.

        Args:
            stat: Statistical analysis result
            ml: ML analysis result

        Returns:
            Combined analysis
        """
        stat_regime = stat["regime"]
        ml_regime = ml["regime"]
        stat_conf = stat["confidence"]
        ml_conf = ml["confidence"]

        # Weighted voting (ML gets 60% weight if confident)
        if ml_conf > 0.7:
            # Trust ML more when highly confident
            weights = {"stat": 0.3, "ml": 0.7}
        else:
            # Equal weights otherwise
            weights = {"stat": 0.5, "ml": 0.5}

        # Count votes
        votes = {
            stat_regime: weights["stat"],
            ml_regime: weights["ml"],
        }

        # Winner takes all
        winning_regime = max(votes, key=votes.get)
        combined_confidence = votes[winning_regime] + (
            min(stat_conf, ml_conf) * 0.2
        )  # Boost with agreement

        return {
            "regime": winning_regime,
            "confidence": min(1.0, combined_confidence),
            "indicators": stat["indicators"],
            "statistical_result": stat_regime.value,
            "ml_result": ml_regime.value,
            "reasoning": f"Composite: stat={stat_regime.value}, ml={ml_regime.value}",
        }
