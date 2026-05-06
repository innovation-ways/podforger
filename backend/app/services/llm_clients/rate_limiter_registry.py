"""
Global Rate Limiter Registry (F112).

Provides shared rate limiters per LLM provider to ensure concurrent
episode generations respect provider rate limits.

The registry ensures that multiple LLM client instances for the same provider
(e.g., multiple parallel summarization tasks using Cerebras) share a single
rate limiter. This prevents exceeding provider rate limits when running
concurrent operations.

Usage:
    from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

    # In OpenAICompatibleClient.__init__
    self.rate_limiter = get_rate_limiter(
        provider_name="cerebras",
        rpm=25
    )

Thread Safety:
    Uses threading.Lock for safe concurrent access from multiple coroutines.
"""

import threading
from typing import Any

import structlog

from app.services.llm_clients.rate_limiter import RateLimiter

logger = structlog.get_logger(__name__)

# Global registry storage
_rate_limiters: dict[str, RateLimiter] = {}
_registry_lock = threading.Lock()


def get_rate_limiter(provider_name: str, rpm: int) -> RateLimiter:
    """
    Get or create a shared rate limiter for the given provider.

    Thread-safe: Uses lock for registry access.

    Args:
        provider_name: Unique provider identifier (e.g., "cerebras", "groq")
        rpm: Requests per minute limit (used only on first creation)

    Returns:
        Shared RateLimiter instance for this provider

    Note:
        If called with different RPM for existing provider, logs warning
        and returns existing limiter (first RPM wins). This indicates
        a configuration inconsistency that should be investigated.

    Example:
        # First call creates limiter
        limiter1 = get_rate_limiter("cerebras", rpm=25)

        # Second call returns same instance
        limiter2 = get_rate_limiter("cerebras", rpm=25)
        assert limiter1 is limiter2
    """
    with _registry_lock:
        existing = _rate_limiters.get(provider_name)

        if existing is not None:
            # Warn if RPM mismatch (configuration inconsistency)
            if existing.rpm != rpm:
                logger.warning(
                    "rpm_mismatch",
                    provider=provider_name,
                    existing_rpm=existing.rpm,
                    requested_rpm=rpm,
                    message="Rate limiter already exists with different RPM. Using existing.",
                )
            return existing

        # Create new rate limiter
        limiter = RateLimiter(rpm=rpm)
        _rate_limiters[provider_name] = limiter

        logger.info(
            "rate_limiter_registered",
            provider=provider_name,
            rpm=rpm,
        )

        return limiter


def reset_all_limiters() -> None:
    """
    Reset all rate limiters.

    Primarily for testing to ensure clean state between tests.
    Should not be called in production code.
    """
    global _rate_limiters
    with _registry_lock:
        _rate_limiters = {}

    logger.debug("rate_limiter_registry_reset")


def get_limiter_stats() -> dict[str, dict[str, Any]]:
    """
    Get statistics for all registered limiters.

    Useful for monitoring and debugging rate limiter state across providers.

    Returns:
        Dict mapping provider name to stats dict with:
        - rpm: Configured RPM limit
        - available_tokens: Currently available tokens (integer)

    Example:
        stats = get_limiter_stats()
        # {
        #     "cerebras": {"rpm": 25, "available_tokens": 20},
        #     "groq": {"rpm": 30, "available_tokens": 30}
        # }
    """
    with _registry_lock:
        stats: dict[str, dict[str, Any]] = {}
        for provider_name, limiter in _rate_limiters.items():
            stats[provider_name] = {
                "rpm": limiter.rpm,
                "available_tokens": limiter.available_tokens(),
            }
        return stats
