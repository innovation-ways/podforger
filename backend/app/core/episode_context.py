"""
Episode Context Manager

Provides async context manager for episode-scoped logging with automatic
episode_id binding to structlog context variables.
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

import structlog


@asynccontextmanager
async def episode_context(
    episode_id: int, segment_id: int | None = None
) -> AsyncGenerator[None, Any]:
    """
    Async context manager for episode-scoped logging.

    Automatically binds episode_id (and optional segment_id) to structlog
    contextvars for automatic inclusion in all logs during episode processing.
    Logs episode lifecycle events and cleans up context on exit.

    Args:
        episode_id: Database ID of the episode
        segment_id: Optional segment ID for segment-specific logging

    Yields:
        None

    Side Effects:
        - Binds episode_id to structlog contextvars
        - Binds segment_id if provided
        - Logs episode_started on entry
        - Logs episode_completed on normal exit
        - Logs episode_failed on exception
        - Clears bound contextvars on exit (normal or exception)

    Example:
        >>> async with episode_context(episode_id=123):
        ...     logger.info("processing_episode")  # episode_id=123 auto-included
        ...     async with episode_context(episode_id=123, segment_id=456):
        ...         logger.info("processing_segment")  # both IDs included

    Notes:
        - Supports nested contexts (e.g., episode → segment)
        - Inner contexts override episode_id if different
        - Cleanup happens even if exceptions occur
        - Always use with async context manager pattern
    """
    logger = structlog.get_logger(__name__)

    # Save current context to restore later (for nested contexts)
    saved_context = structlog.contextvars.get_contextvars().copy()

    try:
        # Bind episode_id to context
        structlog.contextvars.bind_contextvars(episode_id=episode_id)

        # Bind segment_id if provided
        if segment_id is not None:
            structlog.contextvars.bind_contextvars(segment_id=segment_id)

        # Log episode start
        logger.info("episode_started")

        # Yield control to context block
        yield

        # Log successful completion (only if no exception)
        logger.info("episode_completed")

    except Exception as exc:
        # Log failure with exception info
        logger.exception(
            "episode_failed",
            error=str(exc),
            error_type=type(exc).__name__,
        )
        # Re-raise exception to preserve original behavior
        raise

    finally:
        # Clear current context
        structlog.contextvars.clear_contextvars()

        # Restore saved context (for nested contexts)
        if saved_context:
            structlog.contextvars.bind_contextvars(**saved_context)
