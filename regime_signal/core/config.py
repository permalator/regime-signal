"""Configuration settings for RegimeSignal."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "RegimeSignal"
    app_version: str = "0.1.0"
    debug: bool = False
    log_level: str = "INFO"

    # API
    api_prefix: str = "/api/v1"
    host: str = "0.0.0.0"
    port: int = 8003

    # Database
    database_url: str = Field(
        default="postgresql://user:password@localhost:5432/regime_signal"
    )

    # Redis (optional, for caching)
    redis_url: str = Field(default="redis://localhost:6379/0")

    # Security
    secret_key: str = Field(default="change-me-in-production")
    jwt_expire_minutes: int = 60 * 24 * 7  # 7 days

    # Market Data Provider
    ccxt_api_key: str | None = None
    ccxt_api_secret: str | None = None
    ccxt_exchange: str = "binance"
    default_symbol: str = "BTC/USDT:USDT"
    timeframe: str = "1h"
    lookback_period: int = 100

    # Analysis Configuration
    min_confidence_threshold: float = 0.6
    regime_update_interval: int = 60  # seconds
    enable_cache: bool = True

    # AI Provider
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
