"""Error handlers for FastAPI."""

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse

from regime_signal.core.logging import get_logger

logger = get_logger(__name__)


class NotFoundError(Exception):
    """Resource not found error."""

    def __init__(self, message: str, details: dict | None = None):
        """Initialize NotFoundError.

        Args:
            message: Error message
            details: Optional error details
        """
        self.message = message
        self.details = details or {}
        super().__init__(message)


async def handle_exception(request: Request, exc: Exception) -> JSONResponse:
    """Global exception handler.

    Args:
        request: FastAPI request
        exc: Exception

    Returns:
        JSON error response
    """
    request_id = getattr(request.state, "request_id", "unknown")

    # Handle custom errors
    if hasattr(exc, "message"):
        error_detail = {
            "error": exc.__class__.__name__,
            "message": exc.message,
            "details": getattr(exc, "details", {}),
            "request_id": request_id,
        }

        status_code = status.HTTP_400_BAD_REQUEST

        if "NotFound" in exc.__class__.__name__:
            status_code = status.HTTP_404_NOT_FOUND

        logger.error(f"API error: {exc.__class__.__name__}: {exc.message}")

        return JSONResponse(
            status_code=status_code,
            content=error_detail,
        )

    # Handle HTTP exceptions
    if isinstance(exc, HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": "HTTPException",
                "message": exc.detail,
                "request_id": request_id,
            },
        )

    # Handle unknown exceptions
    logger.exception(f"Unhandled exception: {exc}")

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "InternalServerError",
            "message": "An unexpected error occurred",
            "request_id": request_id,
        },
    )
