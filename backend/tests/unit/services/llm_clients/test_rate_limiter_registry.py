"""
Unit tests for Rate Limiter Registry (F112).

Tests the global rate limiter registry that provides shared rate limiters
per LLM provider to ensure concurrent episodes respect provider rate limits.

TDD: These tests were written BEFORE the implementation.
"""

import asyncio
from unittest.mock import patch

import pytest


class TestRateLimiterRegistry:
    """Tests for rate limiter registry functions."""

    @pytest.fixture(autouse=True)
    def reset_registry(self):
        """Reset registry before each test."""
        from app.services.llm_clients.rate_limiter_registry import reset_all_limiters

        reset_all_limiters()
        yield
        reset_all_limiters()

    def test_get_rate_limiter_creates_new(self):
        """First call for a provider creates a new rate limiter."""
        from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

        limiter = get_rate_limiter(provider_name="cerebras", rpm=25)

        assert limiter is not None
        assert limiter.rpm == 25

    def test_get_rate_limiter_returns_existing(self):
        """Second call for same provider returns same instance."""
        from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

        limiter1 = get_rate_limiter(provider_name="cerebras", rpm=25)
        limiter2 = get_rate_limiter(provider_name="cerebras", rpm=25)

        assert limiter1 is limiter2  # Same object

    def test_get_rate_limiter_different_providers(self):
        """Different providers get different limiters."""
        from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

        cerebras = get_rate_limiter(provider_name="cerebras", rpm=25)
        groq = get_rate_limiter(provider_name="groq", rpm=30)

        assert cerebras is not groq
        assert cerebras.rpm == 25
        assert groq.rpm == 30

    def test_get_rate_limiter_rpm_mismatch_logs_warning(self):
        """Requesting same provider with different RPM logs warning."""
        from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

        with patch(
            "app.services.llm_clients.rate_limiter_registry.logger"
        ) as mock_logger:
            limiter1 = get_rate_limiter(provider_name="cerebras", rpm=25)
            limiter2 = get_rate_limiter(
                provider_name="cerebras", rpm=50
            )  # Different RPM

            # Should return existing limiter
            assert limiter1 is limiter2
            assert limiter1.rpm == 25  # First RPM wins

            # Should log warning
            mock_logger.warning.assert_called_once()
            call_args = mock_logger.warning.call_args
            assert "rpm_mismatch" in str(call_args)

    def test_reset_all_limiters(self):
        """reset_all_limiters clears all registered limiters."""
        from app.services.llm_clients.rate_limiter_registry import (
            get_rate_limiter,
            reset_all_limiters,
        )

        limiter1 = get_rate_limiter(provider_name="cerebras", rpm=25)
        reset_all_limiters()
        limiter2 = get_rate_limiter(provider_name="cerebras", rpm=25)

        assert limiter1 is not limiter2  # New instance after reset

    def test_get_limiter_stats(self):
        """get_limiter_stats returns stats for all registered limiters."""
        from app.services.llm_clients.rate_limiter_registry import (
            get_limiter_stats,
            get_rate_limiter,
        )

        get_rate_limiter(provider_name="cerebras", rpm=25)
        get_rate_limiter(provider_name="groq", rpm=30)

        stats = get_limiter_stats()

        assert "cerebras" in stats
        assert "groq" in stats
        assert stats["cerebras"]["rpm"] == 25
        assert stats["groq"]["rpm"] == 30

    def test_get_limiter_stats_includes_available_tokens(self):
        """get_limiter_stats includes available tokens for each limiter."""
        from app.services.llm_clients.rate_limiter_registry import (
            get_limiter_stats,
            get_rate_limiter,
        )

        get_rate_limiter(provider_name="cerebras", rpm=25)

        stats = get_limiter_stats()

        assert "available_tokens" in stats["cerebras"]
        # Initial tokens should equal RPM (full bucket)
        assert stats["cerebras"]["available_tokens"] == 25

    def test_get_limiter_stats_empty_registry(self):
        """get_limiter_stats returns empty dict for empty registry."""
        from app.services.llm_clients.rate_limiter_registry import get_limiter_stats

        stats = get_limiter_stats()

        assert stats == {}

    @pytest.mark.asyncio
    async def test_concurrent_access_returns_same_limiter(self):
        """Multiple concurrent requests for same provider get same limiter."""
        from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

        async def get_limiter():
            return get_rate_limiter(provider_name="cerebras", rpm=25)

        # Run 10 concurrent requests
        limiters = await asyncio.gather(*[get_limiter() for _ in range(10)])

        # All should be the same instance
        first = limiters[0]
        assert all(limiter is first for limiter in limiters)

    @pytest.mark.asyncio
    async def test_concurrent_access_different_providers(self):
        """Concurrent requests for different providers work correctly."""
        from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

        async def get_cerebras():
            return get_rate_limiter(provider_name="cerebras", rpm=25)

        async def get_groq():
            return get_rate_limiter(provider_name="groq", rpm=30)

        # Run concurrent requests for both providers
        tasks = [get_cerebras() for _ in range(5)] + [get_groq() for _ in range(5)]
        limiters = await asyncio.gather(*tasks)

        # First 5 should all be same cerebras limiter
        cerebras_limiters = limiters[:5]
        assert all(l is cerebras_limiters[0] for l in cerebras_limiters)

        # Last 5 should all be same groq limiter
        groq_limiters = limiters[5:]
        assert all(l is groq_limiters[0] for l in groq_limiters)

        # Cerebras and groq should be different
        assert cerebras_limiters[0] is not groq_limiters[0]

    def test_provider_name_case_sensitivity(self):
        """Provider names are case-sensitive."""
        from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

        limiter_lower = get_rate_limiter(provider_name="cerebras", rpm=25)
        limiter_upper = get_rate_limiter(provider_name="CEREBRAS", rpm=25)

        # Should be different limiters (case-sensitive)
        assert limiter_lower is not limiter_upper

    def test_limiter_is_valid_rate_limiter_instance(self):
        """Returned limiter is a valid RateLimiter instance."""
        from app.services.llm_clients.rate_limiter import RateLimiter
        from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

        limiter = get_rate_limiter(provider_name="cerebras", rpm=25)

        assert isinstance(limiter, RateLimiter)
        assert hasattr(limiter, "acquire")
        assert hasattr(limiter, "available_tokens")
