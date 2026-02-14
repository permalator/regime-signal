"""AI provider for ML-based analysis."""

from functools import lru_cache

from regime_signal.core.config import get_settings


@lru_cache
def get_ai_provider():
    """Get AI provider instance.

    Returns:
        Configured AI provider
    """
    from regime_signal.providers.openai_provider import OpenAIProvider
    from regime_signal.providers.anthropic_provider import AnthropicProvider

    settings = get_settings()

    # Prefer OpenAI if available
    if settings.openai_api_key:
        return OpenAIProvider()
    elif settings.anthropic_api_key:
        return AnthropicProvider()
    else:
        # Use mock provider for testing
        return MockProvider()


class BaseAIProvider:
    """Base AI provider."""

    async def generate(self, prompt: str) -> str:
        """Generate response from prompt.

        Args:
            prompt: Input prompt

        Returns:
            Generated text
        """
        raise NotImplementedError


class OpenAIProvider(BaseAIProvider):
    """OpenAI provider."""

    def __init__(self):
        """Initialize OpenAI provider."""
        from regime_signal.core.config import get_settings

        settings = get_settings()
        self._client = None

    def _get_client(self):
        """Lazy load OpenAI client."""
        if self._client is None:
            try:
                import openai
                from regime_signal.core.config import get_settings

                settings = get_settings()
                self._client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
            except ImportError:
                raise RuntimeError("OpenAI package required")
        return self._client

    async def generate(self, prompt: str) -> str:
        """Generate completion."""
        client = self._get_client()

        try:
            response = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a market regime analyst."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=500,
            )

            return response.choices[0].message.content

        except Exception as e:
            raise RuntimeError(f"OpenAI generation failed: {e}")


class AnthropicProvider(BaseAIProvider):
    """Anthropic Claude provider."""

    def __init__(self):
        """Initialize Anthropic provider."""
        self._client = None

    def _get_client(self):
        """Lazy load Anthropic client."""
        if self._client is None:
            try:
                import anthropic
                from regime_signal.core.config import get_settings

                settings = get_settings()
                self._client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
            except ImportError:
                raise RuntimeError("Anthropic package required")
        return self._client

    async def generate(self, prompt: str) -> str:
        """Generate completion."""
        client = self._get_client()

        try:
            response = await client.messages.create(
                model="claude-3-5-haiku-20241022",
                max_tokens=500,
                temperature=0.3,
                messages=[
                    {"role": "user", "content": prompt},
                ],
            )

            return response.content[0].text

        except Exception as e:
            raise RuntimeError(f"Anthropic generation failed: {e}")


class MockProvider(BaseAIProvider):
    """Mock provider for testing."""

    async def generate(self, prompt: str) -> str:
        """Generate mock response."""
        import json

        # Simple rule-based mock
        return json.dumps({
            "regime": "chop",
            "confidence": 0.6,
            "reasoning": "Mock analysis - no AI configured",
        })
