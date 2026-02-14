"""Database models for RegimeSignal."""

from datetime import datetime
from typing import Optional

from sqlalchemy import String, Integer, JSON, DateTime, Float, Text, Boolean
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from regime_signal.core.config import get_settings

settings = get_settings()

# Create async engine
async_engine = create_async_engine(
    settings.database_url.replace("postgresql://", "postgresql+asyncpg://"),
    echo=settings.debug,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

# Create async session factory
async_session_factory = async_sessionmaker(
    async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Base class for all models."""
    pass


class RegimeDetection(Base):
    """Regime detection record."""

    __tablename__ = "regime_detections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    regime: Mapped[str] = mapped_column(String(50), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)

    # Market snapshot
    close_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    volatility: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    volume: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Indicators stored as JSON
    indicators: Mapped[dict] = mapped_column(JSON, nullable=True)
    reasoning: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Metadata
    detection_method: Mapped[str] = mapped_column(String(50), nullable=False, default="composite")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "detection_id": self.id,
            "symbol": self.symbol,
            "regime": self.regime,
            "confidence": self.confidence,
            "timestamp": self.timestamp.isoformat(),
            "close_price": self.close_price,
            "volatility": self.volatility,
            "volume": self.volume,
            "indicators": self.indicators,
            "reasoning": self.reasoning,
            "detection_method": self.detection_method,
            "created_at": self.created_at.isoformat(),
        }


async def get_db() -> AsyncSession:
    """Async database session dependency."""
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()


__all__ = [
    "Base",
    "async_engine",
    "async_session_factory",
    "async_session",
    "get_db",
    "RegimeDetection",
]
