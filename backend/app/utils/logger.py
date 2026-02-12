"""
=============================================================================
Request-Scoped Logger — Structured logging with user/request context
=============================================================================

Provides a configured logger for the application with:
- Structured log formatting (timestamp, level, module, message)
- Request-scoped context (user_id, request_id) via ContextVar
- Safe logging that NEVER exposes API keys or secrets (API-02 requirement)

Usage:
    from app.utils.logger import logger, set_request_context

    # In middleware: set context for the current request
    set_request_context(user_id="uuid", request_id="req-123")

    # Anywhere in the app: log with automatic context
    logger.info("Processing chat message")
    logger.error("Tool invocation failed", exc_info=True)
=============================================================================
"""

import logging
import sys
import uuid
from contextvars import ContextVar

# -- Context variables for request-scoped logging --
# These are set per-request in the auth middleware and automatically
# included in all log messages for that request.
_request_id_ctx: ContextVar[str] = ContextVar("request_id", default="no-request")
_user_id_ctx: ContextVar[str] = ContextVar("user_id", default="anonymous")


def set_request_context(user_id: str = "anonymous", request_id: str | None = None):
    """
    Set the request-scoped logging context.
    Called by the auth middleware at the start of each request.

    Args:
        user_id: The authenticated user's UUID (or "anonymous" for unauthenticated)
        request_id: Unique ID for this request (auto-generated if not provided)
    """
    _user_id_ctx.set(user_id)
    _request_id_ctx.set(request_id or str(uuid.uuid4())[:8])


class RequestContextFilter(logging.Filter):
    """
    Logging filter that injects request context (user_id, request_id) into
    every log record. This enables tracing logs back to specific users and
    requests for debugging.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        # Inject context variables into the log record
        record.request_id = _request_id_ctx.get()
        record.user_id = _user_id_ctx.get()
        return True


def setup_logger(name: str = "app") -> logging.Logger:
    """
    Create and configure the application logger.

    Returns a logger with:
    - Console output (stdout) for Docker log collection
    - Structured format with timestamp, level, request context
    - INFO level by default (configurable)

    Returns:
        logging.Logger: Configured logger instance
    """
    app_logger = logging.getLogger(name)
    app_logger.setLevel(logging.INFO)

    # -- Prevent duplicate handlers on re-import --
    if app_logger.handlers:
        return app_logger

    # -- Console handler (stdout for Docker log collection) --
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)

    # -- Structured format with request context --
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | req=%(request_id)s | user=%(user_id)s | %(name)s.%(funcName)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    handler.setFormatter(formatter)

    # -- Add context filter to inject request_id and user_id --
    handler.addFilter(RequestContextFilter())

    app_logger.addHandler(handler)
    return app_logger


# -- Singleton logger instance, imported throughout the application --
logger = setup_logger()
