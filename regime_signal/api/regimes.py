"""Regime API endpoints."""

import time
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from regime_signal.models import get_db, RegimeDetection
from regime_signal.api.schemas import AnalyzeRequest, RegimeResponse, RegimeHistoryResponse
from regime_signal.providers import CCXTProvider
from regime_signal.analyzers import CompositeAnalyzer
from regime_signal.core.logging import get_logger, log_context
from regime_signal.core.errors import NotFoundError

router = APIRouter()
logger = get_logger(__name__)


@router.post("/analyze", response_model=RegimeResponse)
async def analyze_regime(
    data: AnalyzeRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> RegimeResponse:
    """Analyze current market regime."""
    with log_context(action="analyze", symbol=data.symbol):
        try:
            # Initialize provider and analyzer
            provider = CCXTProvider()
            analyzer = CompositeAnalyzer()

            # Fetch market snapshot
            snapshot = await provider.get_market_snapshot(data.symbol)

            # Fetch historical data for statistical analysis
            df = await provider.fetch_ohlcv(symbol=data.symbol, timeframe=data.timeframe)

            # Run analysis
            if data.use_ml:
                result = await analyzer.analyze(df, snapshot)
            else:
                from regime_signal.analyzers import StatisticalAnalyzer
                stat_analyzer = StatisticalAnalyzer()
                result = stat_analyzer.analyze(df)

            # Store detection
            detection = RegimeDetection(
                symbol=data.symbol,
                regime=result["regime"].value,
                confidence=result["confidence"],
                timestamp=time.time(),
                close_price=snapshot.get("close"),
                volatility=snapshot.get("volatility"),
                volume=snapshot.get("volume"),
                indicators=result.get("indicators", {}),
                reasoning=result.get("reasoning"),
            )

            db.add(detection)
            await db.commit()
            await db.refresh(detection)

            # Return response
            return RegimeResponse(
                detection_id=detection.id,
                symbol=data.symbol,
                regime=result["regime"].value,
                confidence=result["confidence"],
                timestamp=detection.timestamp.isoformat(),
                close_price=detection.close_price,
                volatility=detection.volatility,
                indicators=result.get("indicators", {}),
                reasoning=detection.reasoning,
            )

        except Exception as e:
            logger.error(f"Failed to analyze regime: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to analyze: {str(e)}",
            )


@router.get("", response_model=List[dict])
async def list_detections(
    symbol: str | None = None,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
) -> List[dict]:
    """List regime detections."""
    with log_context(action="list_detections"):
        try:
            query = select(RegimeDetection).order_by(desc(RegimeDetection.timestamp))

            if symbol:
                query = query.where(RegimeDetection.symbol == symbol)

            query = query.offset(skip).limit(min(limit, 1000))

            result = await db.execute(query)
            detections = result.scalars().all()

            return [d.to_dict() for d in detections]

        except Exception as e:
            logger.error(f"Failed to list detections: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to list: {str(e)}",
            )


@router.get("/{symbol}/current", response_model=RegimeResponse)
async def get_current_regime(
    symbol: str,
    db: AsyncSession = Depends(get_db),
) -> RegimeResponse:
    """Get most recent regime for symbol."""
    with log_context(action="get_current", symbol=symbol):
        try:
            result = await db.execute(
                select(RegimeDetection)
                .where(RegimeDetection.symbol == symbol)
                .order_by(desc(RegimeDetection.timestamp))
                .limit(1)
            )

            detection = result.scalar_one_or_none()

            if not detection:
                raise NotFoundError(f"No detections found for {symbol}")

            return RegimeResponse(
                detection_id=detection.id,
                symbol=detection.symbol,
                regime=detection.regime,
                confidence=detection.confidence,
                timestamp=detection.timestamp.isoformat(),
                close_price=detection.close_price,
                volatility=detection.volatility,
                indicators=detection.indicators or {},
                reasoning=detection.reasoning,
            )

        except NotFoundError:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
        except Exception as e:
            logger.error(f"Failed to get current regime: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to get: {str(e)}",
            )


@router.get("/{symbol}/history", response_model=RegimeHistoryResponse)
async def get_regime_history(
    symbol: str,
    start_date: str | None = None,
    end_date: str | None = None,
    db: AsyncSession = Depends(get_db),
) -> RegimeHistoryResponse:
    """Get regime history for symbol."""
    with log_context(action="get_history", symbol=symbol):
        try:
            from datetime import datetime

            query = select(RegimeDetection).where(
                RegimeDetection.symbol == symbol
            ).order_by(desc(RegimeDetection.timestamp))

            # Filter by date range
            if start_date:
                start = datetime.fromisoformat(start_date)
                query = query.where(RegimeDetection.timestamp >= start)

            if end_date:
                end = datetime.fromisoformat(end_date)
                query = query.where(RegimeDetection.timestamp <= end)

            result = await db.execute(query)
            detections = result.scalars().all()

            return RegimeHistoryResponse(
                symbol=symbol,
                total_detections=len(detections),
                detections=[d.to_dict() for d in detections],
            )

        except Exception as e:
            logger.error(f"Failed to get regime history: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to get history: {str(e)}",
            )
