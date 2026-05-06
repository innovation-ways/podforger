"""
Rate Limiter for OpenAI-Compatible API Requests.

Implements a token bucket algorithm to enforce requests per minute (RPM) limits
for OpenAI-compatible API providers like Cerebras and Groq.
"""

import asyncio
import time

import structlog

logger = structlog.get_logger(__name__)


class RateLimiter:
    """
    Token bucket rate limiter for API requests.

    Implements a simple token bucket algorithm where:
    - Bucket has a maximum of `rpm` tokens
    - Tokens refill at rate of `rpm` per minute (1 token per 60/rpm seconds)
    - Each request consumes 1 token
    - If no tokens available, acquire() blocks until timeout or token available

    Example:
        limiter = RateLimiter(rpm=30)  # 30 requests per minute
        await limiter.acquire()  # Blocks if no tokens available
        # Make API request
    """

    def __init__(self, rpm: int) -> None:
        """
        Initialize rate limiter.

        Args:
            rpm: Maximum requests per minute allowed
        """
        if rpm < 1:
            raise ValueError("RPM must be at least 1")

        self.rpm = rpm
        self.tokens: float = float(rpm)  # Start with full bucket
        self.last_refill = time.monotonic()
        self._lock = asyncio.Lock()

        logger.debug(
            "rate_limiter_initialized",
            rpm=rpm,
            tokens=self.tokens,
        )

    async def acquire(self, timeout: float | None = 60.0) -> bool:
        """
        Acquire a token, blocking if necessary.

        Attempts to acquire a rate limit token. If no tokens are available,
        waits for token refill up to the specified timeout.

        Args:
            timeout: Maximum time to wait for a token (seconds).
                     None for no timeout (wait indefinitely).
                     0 for immediate return (no waiting).

        Returns:
            True if token acquired successfully

        Raises:
            TimeoutError: If timeout exceeded while waiting for token
        """
        start_time = time.monotonic()

        while True:
            async with self._lock:
                self._refill()

                if self.tokens >= 1:
                    self.tokens -= 1
                    logger.debug(
                        "rate_limit_token_acquired",
                        remaining_tokens=int(self.tokens),
                        rpm=self.rpm,
                    )
                    return True

            # Check timeout
            elapsed = time.monotonic() - start_time
            if timeout is not None and elapsed >= timeout:
                logger.warning(
                    "rate_limit_timeout",
                    elapsed=elapsed,
                    timeout=timeout,
                    rpm=self.rpm,
                )
                raise TimeoutError("Rate limit timeout - no tokens available")

            # Calculate wait time (time until next token available)
            wait_time = 60.0 / self.rpm  # Time for one token to refill

            # Don't wait longer than remaining timeout
            if timeout is not None:
                remaining_timeout = timeout - elapsed
                wait_time = min(wait_time, remaining_timeout)

            if wait_time > 0:
                await asyncio.sleep(wait_time)

    def _refill(self) -> None:
        """
        Refill tokens based on elapsed time.

        Calculates how many tokens should be added based on time since last refill.
        Tokens are capped at the RPM limit (can't exceed bucket capacity).
        """
        now = time.monotonic()
        elapsed = now - self.last_refill

        # Calculate tokens to add (rpm tokens per 60 seconds)
        tokens_to_add = (elapsed / 60.0) * self.rpm

        if tokens_to_add > 0:
            old_tokens = self.tokens
            self.tokens = min(self.rpm, self.tokens + tokens_to_add)
            self.last_refill = now

            if self.tokens != old_tokens:
                logger.debug(
                    "rate_limit_tokens_refilled",
                    tokens_added=self.tokens - old_tokens,
                    total_tokens=self.tokens,
                    elapsed_seconds=elapsed,
                )

    def available_tokens(self) -> int:
        """
        Return number of available tokens (without acquiring).

        Returns:
            Integer count of currently available tokens
        """
        return int(self.tokens)

    def reset(self) -> None:
        """Reset the rate limiter to full capacity."""
        self.tokens = float(self.rpm)
        self.last_refill = time.monotonic()
        logger.debug("rate_limiter_reset", tokens=self.tokens)
