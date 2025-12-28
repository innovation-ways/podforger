"""
Episode Stage Tracking

Provides async context manager for tracking episode processing stages with
automatic timing and logging.
"""

import time
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

import structlog


@asynccontextmanager
async def track_stage(stage_name: str) -> AsyncGenerator[None, Any]:
    """
    Async context manager for tracking episode processing stages.

    Automatically binds stage_name to structlog contextvars and logs stage
    lifecycle events with timing information.

    Args:
        stage_name: Name of the processing stage (e.g., "fetch_articles", "generate_script")

    Yields:
        None

    Side Effects:
        - Binds stage_name to structlog contextvars
        - Logs stage_started on entry
        - Logs stage_completed with duration on normal exit
        - Logs stage_failed with duration on exception
        - Clears stage_name from contextvars on exit

    Example:
        >>> async with track_stage(stage_name="fetch_articles"):
        ...     articles = await fetch_rss_articles()
        ...     logger.info("fetched_articles", count=len(articles))
        # Logs: stage_started, fetched_articles (with stage_name in context), stage_completed

    Notes:
        - Use in combination with episode_context for full correlation
        - Duration is calculated in seconds with millisecond precision
        - Always cleans up stage_name even if exceptions occur
    """
    logger = structlog.get_logger(__name__)

    # Save current context to restore later
    saved_context = structlog.contextvars.get_contextvars().copy()

    # Record start time
    start_time = time.time()

    try:
        # Bind stage_name to context
        structlog.contextvars.bind_contextvars(stage_name=stage_name)

        # Log stage start
        logger.info("stage_started")

        # Yield control to context block
        yield

        # Calculate duration
        duration_seconds = time.time() - start_time

        # Log successful completion
        logger.info(
            "stage_completed",
            duration_seconds=round(duration_seconds, 3),
        )

    except Exception as exc:
        # Calculate duration
        duration_seconds = time.time() - start_time

        # Log failure with exception info
        logger.exception(
            "stage_failed",
            duration_seconds=round(duration_seconds, 3),
            error=str(exc),
            error_type=type(exc).__name__,
        )

        # Re-raise exception to preserve original behavior
        raise

    finally:
        # Clear current context
        structlog.contextvars.clear_contextvars()

        # Restore saved context
        if saved_context:
            structlog.contextvars.bind_contextvars(**saved_context)
