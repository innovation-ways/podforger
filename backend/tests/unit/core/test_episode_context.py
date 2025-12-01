"""Unit tests for core/episode_context.py - Episode context manager.

Tests the async context manager for episode-scoped logging with automatic
episode_id binding to structlog context variables.
"""

import pytest
import structlog

from app.core.episode_context import episode_context


@pytest.fixture(autouse=True)
def reset_structlog_context():
    """Reset structlog context before and after each test."""
    structlog.contextvars.clear_contextvars()
    yield
    structlog.contextvars.clear_contextvars()


class TestEpisodeContext:
    """Tests for episode_context async context manager."""

    @pytest.mark.asyncio
    async def test_binds_episode_id_to_context(self):
        """Test that episode_id is bound to context."""
        async with episode_context(episode_id=123):
            ctx = structlog.contextvars.get_contextvars()
            assert ctx.get("episode_id") == 123

    @pytest.mark.asyncio
    async def test_binds_segment_id_when_provided(self):
        """Test that segment_id is bound when provided."""
        async with episode_context(episode_id=123, segment_id=456):
            ctx = structlog.contextvars.get_contextvars()
            assert ctx.get("episode_id") == 123
            assert ctx.get("segment_id") == 456

    @pytest.mark.asyncio
    async def test_clears_context_after_exit(self):
        """Test that context is cleared after normal exit."""
        async with episode_context(episode_id=123):
            pass

        ctx = structlog.contextvars.get_contextvars()
        assert "episode_id" not in ctx

    @pytest.mark.asyncio
    async def test_clears_context_after_exception(self):
        """Test that context is cleared even after exception."""
        with pytest.raises(ValueError):
            async with episode_context(episode_id=123):
                raise ValueError("Test error")

        ctx = structlog.contextvars.get_contextvars()
        assert "episode_id" not in ctx

    @pytest.mark.asyncio
    async def test_reraises_exception(self):
        """Test that exceptions are re-raised."""
        with pytest.raises(ValueError) as exc_info:
            async with episode_context(episode_id=123):
                raise ValueError("Original error")

        assert str(exc_info.value) == "Original error"

    @pytest.mark.asyncio
    async def test_nested_contexts_restore_outer(self):
        """Test that nested contexts restore outer context on exit."""
        structlog.contextvars.bind_contextvars(outer_key="outer_value")

        async with episode_context(episode_id=100):
            async with episode_context(episode_id=200, segment_id=50):
                ctx = structlog.contextvars.get_contextvars()
                assert ctx.get("episode_id") == 200
                assert ctx.get("segment_id") == 50

            # After inner context exits, should have episode_id=100
            ctx = structlog.contextvars.get_contextvars()
            assert ctx.get("episode_id") == 100

        # After outer context exits, original context restored
        ctx = structlog.contextvars.get_contextvars()
        assert ctx.get("outer_key") == "outer_value"

    @pytest.mark.asyncio
    async def test_without_segment_id(self):
        """Test context without segment_id."""
        async with episode_context(episode_id=999):
            ctx = structlog.contextvars.get_contextvars()
            assert ctx.get("episode_id") == 999
            assert "segment_id" not in ctx

    @pytest.mark.asyncio
    async def test_preserves_existing_context(self):
        """Test that existing context is preserved and restored."""
        structlog.contextvars.bind_contextvars(
            request_id="req-123",
            user_id=42
        )

        async with episode_context(episode_id=100):
            # Inside context, episode_id should be added
            ctx = structlog.contextvars.get_contextvars()
            assert ctx.get("episode_id") == 100

        # After exit, original context should be restored
        ctx = structlog.contextvars.get_contextvars()
        assert ctx.get("request_id") == "req-123"
        assert ctx.get("user_id") == 42

    @pytest.mark.asyncio
    async def test_yields_none(self):
        """Test that context manager yields None."""
        async with episode_context(episode_id=123) as result:
            assert result is None

    @pytest.mark.asyncio
    async def test_different_episode_ids(self):
        """Test with various episode_id values."""
        for episode_id in [0, 1, 999999, -1]:
            async with episode_context(episode_id=episode_id):
                ctx = structlog.contextvars.get_contextvars()
                assert ctx.get("episode_id") == episode_id

    @pytest.mark.asyncio
    async def test_segment_id_zero(self):
        """Test with segment_id=0 (should be bound, not treated as falsy)."""
        async with episode_context(episode_id=123, segment_id=0):
            ctx = structlog.contextvars.get_contextvars()
            assert ctx.get("segment_id") == 0
