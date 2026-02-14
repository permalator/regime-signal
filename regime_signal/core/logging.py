"""Structured logging configuration."""

import logging
import sys
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

from pythonjsonlogger import jsonlogger

from regime_signal.core.config import get_settings

settings = get_settings()

# Context variables for request tracking
_request_id_ctx: ContextVar[str] = ContextVar("request_id", default="")
_symbol_ctx: ContextVar[str] = ContextVar("symbol", default="")
_action_ctx: ContextVar[str] = ContextVar("action", default="")


def setup_logging() -> None:
    """Configure structured logging for application."""
    log_level = settings.log_level if hasattr(settings, "log_level") else "INFO"

    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level, logging.INFO))

    # Clear existing handlers
    root_logger.handlers.clear()

    # Console handler with JSON formatting
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level, logging.INFO))

    formatter = jsonlogger.JsonFormatter(
        fmt="%(asctime)s %(name)s %(levelname)s %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance.

    Args:
        name: Logger name (usually __name__)

    Returns:
        Logger instance
    """
    return logging.getLogger(name)


@contextmanager
def log_context(**kwargs: Any):
    """Set log context for current scope.

    Args:
        **kwargs: Context key-value pairs (request_id, symbol, action, etc.)
    """
    tokens = []

    for key, value in kwargs.items():
        if value is not None:
            if key == "request_id":
                tokens.append(_request_id_ctx.set(str(value))
            elif key == "symbol":
                tokens.append(_symbol_ctx.set(str(value))
            elif key == "action":
                tokens.append(_action_ctx.set(str(value))

    try:
        yield
    finally:
        for token in tokens:
            token.reset()


class LoggingAdapter(logging.LoggerAdapter):
    """Logging adapter with context."""

    def process(self, msg: Any, kwargs: Any) -> tuple[Any, Any]:
        """Add context to log messages."""
        extra = kwargs.get("extra", {})

        request_id = _request_id_ctx.get()
        symbol = _symbol_ctx.get()
        action = _action_ctx.get()

        if request_id:
            extra["request_id"] = request_id
        if symbol:
            extra["symbol"] = symbol
        if action:
            extra["action"] = action

        kwargs["extra"] = extra
        return msg, kwargs
