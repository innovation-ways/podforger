"""
Structured Logging Configuration

Configures structlog for environment-specific logging output.
Supports both development (human-readable) and production (JSON) formats.
"""

import logging
import sys
from typing import Any

import structlog


def configure_logging(environment: str = "development", stream: Any = None) -> None:
    """
    Configure structured logging for the application.

    Sets up structlog with environment-specific renderers and processors.
    Must be called once during application startup before any logging occurs.

    Args:
        environment: Environment name ("development" or "production").
                     Defaults to "development".
                     - "development": Human-readable console output
                     - "production": JSON output for log aggregation
        stream: Optional output stream. Defaults to sys.stdout if not provided.
                Used for testing to capture log output.

    Returns:
        None

    Raises:
        ValueError: If environment is not "development" or "production"

    Side Effects:
        - Configures global structlog instance
        - Configures standard library logging
        - Sets up log level (DEBUG for dev, INFO for prod)

    Example:
        >>> from app.core.logging import configure_logging
        >>> configure_logging("production")
        # All subsequent logger.info() calls will output JSON
    """

    # Validate environment
    if environment not in ("development", "production"):
        raise ValueError(
            f"Invalid environment '{environment}'. Must be 'development' or 'production'"
        )

    # Use provided stream or default to stdout
    output_stream = stream if stream is not None else sys.stdout

    # Shared processors for both structlog and stdlib logging
    shared_processors: list[Any] = [
        # Merge context variables (request_id, episode_id, etc.)
        structlog.contextvars.merge_contextvars,
        # Add log level to output
        structlog.stdlib.add_log_level,
        # Add logger name to output
        structlog.stdlib.add_logger_name,
        # Add ISO 8601 timestamp
        structlog.processors.TimeStamper(fmt="iso"),
        # Add stack info for exceptions
        structlog.processors.StackInfoRenderer(),
    ]

    # Environment-specific processors
    if environment == "development":
        # Human-readable console output for development
        processors = shared_processors + [structlog.dev.ConsoleRenderer(colors=True)]
        log_level = logging.DEBUG
    else:
        # JSON output for production (easier to parse)
        processors = shared_processors + [
            # Format tracebacks as dicts for JSON
            structlog.processors.dict_tracebacks,
            # Render as JSON
            structlog.processors.JSONRenderer(),
        ]
        log_level = logging.INFO

    # Configure structlog
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=output_stream,
        level=log_level,
        force=True,  # Force reconfiguration even if already configured
    )

    # Log configuration completion
    logger = structlog.get_logger(__name__)
    logger.info(
        "logging_configured",
        environment=environment,
        log_level=logging.getLevelName(log_level),
        output_format="json" if environment == "production" else "console",
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """
    Get a logger instance for the given module name.

    Convenience function for getting structured loggers.

    Args:
        name: Module name (usually __name__)

    Returns:
        Configured structlog logger instance

    Example:
        >>> logger = get_logger(__name__)
        >>> logger.info("event_name", key="value")
    """
    from typing import cast

    return cast(structlog.stdlib.BoundLogger, structlog.get_logger(name))
