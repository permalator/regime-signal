"""RegimeSignal main application."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, WebSocket, status
from fastapi.middleware.cors import CORSMiddleware

from regime_signal.api import regimes
from regime_signal.api import websockets
from regime_signal.core.config import get_settings
from regime_signal.core.errors import handle_exception
from regime_signal.core.logging import setup_logging, get_logger
from regime_signal.core.security import SecurityMiddleware
from regime_signal.models import async_engine, Base

# Setup logging first
setup_logging()
logger = get_logger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    logger.info("Starting RegimeSignal...")
    logger.info(f"Environment: {'Development' if settings.debug else 'Production'}")

    # Create database tables
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    logger.info("Database tables created/verified")

    yield

    logger.info("Shutting down RegimeSignal...")


# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Market regime detection service using AI and statistical analysis",
    lifespan=lifespan,
)

# Exception handlers
app.add_exception_handler(Exception, handle_exception)

# Security middleware
app.add_middleware(SecurityMiddleware)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request ID middleware
@app.middleware("http")
async def add_request_id(request: Request, call_next):
    """Add unique request ID to all requests."""
    import uuid

    request_id = str(uuid.uuid4())
    request.state.request_id = request_id

    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


# Include routers
app.include_router(regimes.router, prefix=f"{settings.api_prefix}", tags=["regimes"])


@app.get("/")
async def root(request: Request):
    """Root endpoint."""
    request_id = getattr(request.state, "request_id", "unknown")
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "request_id": request_id,
        "docs": "/docs",
        "regime_types": ["trend", "chop", "panic", "compression", "cascade"],
    }


@app.get("/health")
async def health(request: Request):
    """Health check endpoint."""
    request_id = getattr(request.state, "request_id", "unknown")

    # Check database connectivity
    db_status = "unhealthy"
    db_error = None

    try:
        from regime_signal.models import async_session

        async with async_session() as session:
            await session.execute("SELECT 1")
        db_status = "healthy"
    except Exception as e:
        db_error = str(e)
        logger.error(f"Database health check failed: {e}")

    health_status = {
        "status": "healthy" if db_status == "healthy" else "degraded",
        "request_id": request_id,
        "checks": {
            "database": {
                "status": db_status,
                "error": db_error,
            }
        },
    }

    if db_status != "healthy":
        from fastapi.responses import JSONResponse

        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=health_status,
        )

    return health_status


@app.websocket("/ws/regimes/{symbol}")
async def websocket_regime_updates(websocket: WebSocket, symbol: str):
    """WebSocket endpoint for live regime updates.

    Args:
        websocket: WebSocket connection
        symbol: Trading pair symbol to subscribe
    """
    await websockets.websocket_endpoint(websocket, symbol)


if __name__ == "__main__":
    import uvicorn

    logger.info(f"Starting server on {settings.host}:{settings.port}")
    uvicorn.run(
        "regime_signal.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
