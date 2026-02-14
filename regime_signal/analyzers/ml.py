"""ML-based regime detection using LangChain."""

from typing import Optional

from regime_signal.core.enums import RegimeType


class MLAnalyzer:
    """Machine learning analyzer for regime detection.

    Uses LangChain to analyze market patterns.
    """

    def __init__(self, model: str = "gpt-4o-mini"):
        """Initialize ML analyzer.

        Args:
            model: Model to use for analysis
        """
        self.model = model
        self._provider = None

    def _get_provider(self):
        """Lazy load AI provider."""
        if self._provider is None:
            from regime_signal.providers.ai import get_ai_provider
            self._provider = get_ai_provider()
        return self._provider

    async def analyze(self, market_data: dict) -> dict:
        """Analyze market data using AI.

        Args:
            market_data: Market data dictionary

        Returns:
            Analysis results with regime classification
        """
        provider = self._get_provider()

        # Build analysis prompt
        prompt = self._build_prompt(market_data)

        try:
            # Get AI analysis
            response = await provider.generate(prompt)

            # Parse response
            return self._parse_response(response, market_data)

        except Exception as e:
            # Fallback to simple rules
            return self._fallback_analysis(market_data)

    def _build_prompt(self, data: dict) -> str:
        """Build analysis prompt for AI.

        Args:
            data: Market data

        Returns:
            Analysis prompt
        """
        return f"""Analyze the following market data and classify the market regime.

Market Data:
- Symbol: {data.get('symbol', 'UNKNOWN')}
- Current Price: {data.get('close', 0)}
- 1h Change: {data.get('change_1h_pct', 0):.2f}%
- 24h Change: {data.get('change_24h_pct', 0):.2f}%
- Volatility (20-period): {data.get('volatility', 0):.4f}
- RSI (14): {data.get('rsi', 50):.1f}
- Price vs SMA50: {data.get('price_vs_sma50', 0):.2f}%
- Price vs SMA200: {data.get('price_vs_sma200', 0):.2f}%
- Volume Trend: {data.get('volume_trend', 'neutral')}
- Hurst Exponent: {data.get('hurst_exponent', 0.5):.3f}

Regime Types:
1. TREND - Strong directional movement with momentum
2. CHOP - Range-bound sideways with no clear direction
3. PANIC - Extreme volatility, panic selling/buying
4. COMPRESSION - Low volatility, potential breakout incoming
5. CASCADE - Liquidation cascade, rapid moves

Respond in JSON format:
{{"regime": "regime_type", "confidence": 0.0-1.0, "reasoning": "explanation"}}"""

    def _parse_response(self, response: str, market_data: dict) -> dict:
        """Parse AI response.

        Args:
            response: AI response text
            market_data: Original market data

        Returns:
            Parsed analysis
        """
        import json
        import re

        try:
            # Extract JSON from response
            match = re.search(r'\{[^}]+\}', response)
            if match:
                result = json.loads(match.group(0))

                regime_str = result.get("regime", "chop").upper()

                # Validate regime type
                try:
                    regime = RegimeType(regime_str)
                except ValueError:
                    regime = RegimeType.CHOP

                return {
                    "regime": regime,
                    "confidence": max(0.0, min(1.0, result.get("confidence", 0.5))),
                    "indicators": market_data,
                    "reasoning": result.get("reasoning", ""),
                }

        except Exception:
            pass

        # Fallback
        return self._fallback_analysis(market_data)

    def _fallback_analysis(self, data: dict) -> dict:
        """Fallback analysis using simple rules.

        Args:
            data: Market data

        Returns:
            Rule-based analysis
        """
        vol = data.get("volatility", 0)
        change_24h = data.get("change_24h_pct", 0)

        # Simple rules
        if vol > 0.4 or abs(change_24h) > 15:
            regime = RegimeType.PANIC
            confidence = 0.7
        elif vol < 0.1:
            regime = RegimeType.COMPRESSION
            confidence = 0.6
        elif abs(change_24h) > 5:
            regime = RegimeType.TREND
            confidence = 0.65
        else:
            regime = RegimeType.CHOP
            confidence = 0.5

        return {
            "regime": regime,
            "confidence": confidence,
            "indicators": data,
            "reasoning": "Rule-based fallback analysis",
        }
