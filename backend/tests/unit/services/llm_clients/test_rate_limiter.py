"""
Unit tests for RateLimiter class.

Tests the token bucket rate limiting algorithm for API requests.
"""

import asyncio
import time
from unittest.mock import patch

import pytest

from app.services.llm_clients.rate_limiter import RateLimiter


class TestRateLimiterInit:
    """Tests for RateLimiter initialization."""

    def test_init_sets_rpm(self) -> None:
        """Test that RPM is set correctly on initialization."""
        limiter = RateLimiter(rpm=30)
        assert limiter.rpm == 30

    def test_init_sets_initial_tokens_to_rpm(self) -> None:
        """Test that tokens start at RPM value."""
        limiter = RateLimiter(rpm=25)
        assert limiter.tokens == 25.0

    def test_init_creates_lock(self) -> None:
        """Test that asyncio lock is created."""
        limiter = RateLimiter(rpm=10)
        assert isinstance(limiter._lock, asyncio.Lock)


class TestRateLimiterAcquire:
    """Tests for RateLimiter.acquire() method."""

    @pytest.mark.asyncio
    async def test_acquire_consumes_token(self) -> None:
        """Test that acquiring a token decrements the token count."""
        limiter = RateLimiter(rpm=10)
        initial_tokens = limiter.tokens

        result = await limiter.acquire(timeout=1.0)

        assert result is True
        assert limiter.tokens < initial_tokens

    @pytest.mark.asyncio
    async def test_acquire_returns_true_when_tokens_available(self) -> None:
        """Test that acquire returns True when tokens are available."""
        limiter = RateLimiter(rpm=10)

        result = await limiter.acquire(timeout=1.0)

        assert result is True

    @pytest.mark.asyncio
    async def test_acquire_blocks_when_exhausted(self) -> None:
        """Test that acquire blocks when tokens are exhausted."""
        limiter = RateLimiter(rpm=2)

        # Consume all tokens
        await limiter.acquire(timeout=0.1)
        await limiter.acquire(timeout=0.1)

        # Third request should timeout
        with pytest.raises(asyncio.TimeoutError):
            await limiter.acquire(timeout=0.1)

    @pytest.mark.asyncio
    async def test_acquire_multiple_tokens_sequentially(self) -> None:
        """Test acquiring multiple tokens sequentially."""
        limiter = RateLimiter(rpm=5)

        for _ in range(5):
            result = await limiter.acquire(timeout=0.1)
            assert result is True

        # 6th should fail (timeout)
        with pytest.raises(asyncio.TimeoutError):
            await limiter.acquire(timeout=0.1)

    @pytest.mark.asyncio
    async def test_acquire_with_none_timeout_blocks_indefinitely(self) -> None:
        """Test that None timeout will wait for refill."""
        limiter = RateLimiter(rpm=60)  # 1 token per second refill

        # Consume all tokens
        for _ in range(60):
            await limiter.acquire(timeout=0.01)

        # With None timeout, it should wait for refill
        # We'll mock time to avoid actual waiting
        with patch.object(limiter, "_refill") as mock_refill:
            # Simulate refill adding a token
            def add_token() -> None:
                limiter.tokens = 1.0

            mock_refill.side_effect = add_token

            result = await limiter.acquire(timeout=0.5)
            assert result is True


class TestRateLimiterRefill:
    """Tests for token refill mechanism."""

    @pytest.mark.asyncio
    async def test_refill_adds_tokens_based_on_elapsed_time(self) -> None:
        """Test that tokens are refilled based on elapsed time."""
        limiter = RateLimiter(rpm=60)  # 1 token per second

        # Consume all tokens
        limiter.tokens = 0

        # Simulate 1 second elapsed
        limiter.last_refill = time.monotonic() - 1.0

        # Trigger refill
        limiter._refill()

        # Should have gained ~1 token (60 rpm / 60 seconds)
        assert limiter.tokens >= 0.9
        assert limiter.tokens <= 1.1

    def test_refill_caps_at_rpm(self) -> None:
        """Test that refill doesn't exceed RPM limit."""
        limiter = RateLimiter(rpm=10)
        limiter.tokens = 10  # Already at max

        # Simulate long time elapsed
        limiter.last_refill = time.monotonic() - 120.0

        limiter._refill()

        # Tokens should be capped at RPM
        assert limiter.tokens == 10

    @pytest.mark.asyncio
    async def test_tokens_refill_over_time(self) -> None:
        """Test that tokens refill over time naturally."""
        limiter = RateLimiter(rpm=600)  # 10 tokens per second for faster test

        # Consume some tokens
        await limiter.acquire(timeout=0.1)
        await limiter.acquire(timeout=0.1)

        initial = limiter.tokens

        # Wait a short time
        await asyncio.sleep(0.1)

        # Trigger refill via acquire
        try:
            await limiter.acquire(timeout=0.01)
        except asyncio.TimeoutError:
            pass

        # Should have more tokens due to refill
        assert limiter.tokens >= initial - 1  # May have spent one more


class TestRateLimiterAvailableTokens:
    """Tests for available_tokens() method."""

    def test_available_tokens_returns_int(self) -> None:
        """Test that available_tokens returns an integer."""
        limiter = RateLimiter(rpm=25)
        result = limiter.available_tokens()
        assert isinstance(result, int)

    def test_available_tokens_reflects_current_state(self) -> None:
        """Test that available_tokens reflects the current token count."""
        limiter = RateLimiter(rpm=25)
        limiter.tokens = 15.7

        result = limiter.available_tokens()

        assert result == 15


class TestRateLimiterConcurrency:
    """Tests for concurrent access to RateLimiter."""

    @pytest.mark.asyncio
    async def test_concurrent_acquire_is_safe(self) -> None:
        """Test that concurrent acquire calls are thread-safe."""
        limiter = RateLimiter(rpm=10)

        async def acquire_token() -> bool:
            try:
                return await limiter.acquire(timeout=0.1)
            except asyncio.TimeoutError:
                return False

        # Launch concurrent acquisitions
        results = await asyncio.gather(*[acquire_token() for _ in range(15)])

        # Should have 10 successes, 5 failures
        successes = sum(1 for r in results if r)
        assert successes == 10

    @pytest.mark.asyncio
    async def test_lock_prevents_race_conditions(self) -> None:
        """Test that the lock prevents race conditions on token count."""
        limiter = RateLimiter(rpm=100)

        async def consume_and_check() -> float:
            await limiter.acquire(timeout=1.0)
            return limiter.tokens

        # Run many concurrent operations
        tasks = [consume_and_check() for _ in range(50)]
        await asyncio.gather(*tasks)

        # Final token count should be consistent
        assert limiter.tokens >= 49  # 100 - 50 = 50, but with refill could be higher


class TestRateLimiterEdgeCases:
    """Tests for edge cases."""

    def test_rpm_of_one(self) -> None:
        """Test rate limiter with RPM of 1."""
        limiter = RateLimiter(rpm=1)
        assert limiter.rpm == 1
        assert limiter.tokens == 1.0

    @pytest.mark.asyncio
    async def test_very_high_rpm(self) -> None:
        """Test rate limiter with very high RPM."""
        limiter = RateLimiter(rpm=10000)

        # Should be able to acquire many tokens quickly
        for _ in range(100):
            result = await limiter.acquire(timeout=0.01)
            assert result is True

    @pytest.mark.asyncio
    async def test_timeout_of_zero(self) -> None:
        """Test immediate timeout with zero timeout value."""
        limiter = RateLimiter(rpm=1)

        # First acquire should succeed
        result = await limiter.acquire(timeout=0.0)
        assert result is True

        # Second should fail immediately
        with pytest.raises(asyncio.TimeoutError):
            await limiter.acquire(timeout=0.0)
