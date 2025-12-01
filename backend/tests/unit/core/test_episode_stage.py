"""Unit tests for core/episode_stage.py - Episode stage tracking.

Tests the async context manager for tracking episode processing stages
with automatic timing and logging.
"""

import time

import pytest
import structlog

from app.core.episode_stage import track_stage


@pytest.fixture(autouse=True)
def reset_structlog_context():
    """Reset structlog context before and after each test."""
    structlog.contextvars.clear_contextvars()
    yield
    structlog.contextvars.clear_contextvars()


class TestTrackStage:
    """Tests for track_stage async context manager."""

    @pytest.mark.asyncio
    async def test_binds_stage_name_to_context(self):
        """Test that stage_name is bound to context."""
        async with track_stage("fetch_articles"):
            ctx = structlog.contextvars.get_contextvars()
            assert ctx.get("stage_name") == "fetch_articles"

    @pytest.mark.asyncio
    async def test_clears_stage_name_after_exit(self):
        """Test that stage_name is cleared after normal exit."""
        async with track_stage("generate_script"):
            pass

        ctx = structlog.contextvars.get_contextvars()
        assert "stage_name" not in ctx

    @pytest.mark.asyncio
    async def test_clears_stage_name_after_exception(self):
        """Test that stage_name is cleared even after exception."""
        with pytest.raises(RuntimeError):
            async with track_stage("process_audio"):
                raise RuntimeError("Processing failed")

        ctx = structlog.contextvars.get_contextvars()
        assert "stage_name" not in ctx

    @pytest.mark.asyncio
    async def test_reraises_exception(self):
        """Test that exceptions are re-raised."""
        with pytest.raises(ValueError) as exc_info:
            async with track_stage("validate"):
                raise ValueError("Validation failed")

        assert str(exc_info.value) == "Validation failed"

    @pytest.mark.asyncio
    async def test_nested_stages_restore_outer(self):
        """Test that nested stages restore outer context on exit."""
        structlog.contextvars.bind_contextvars(episode_id=123)

        async with track_stage("outer_stage"):
            async with track_stage("inner_stage"):
                ctx = structlog.contextvars.get_contextvars()
                assert ctx.get("stage_name") == "inner_stage"

            # After inner exits, should restore outer stage
            ctx = structlog.contextvars.get_contextvars()
            assert ctx.get("stage_name") == "outer_stage"

        # After outer exits, episode_id should remain
        ctx = structlog.contextvars.get_contextvars()
        assert ctx.get("episode_id") == 123

    @pytest.mark.asyncio
    async def test_preserves_existing_context(self):
        """Test that existing context is preserved and restored."""
        structlog.contextvars.bind_contextvars(
            request_id="req-abc",
            user_id=99
        )

        async with track_stage("my_stage"):
            ctx = structlog.contextvars.get_contextvars()
            assert ctx.get("stage_name") == "my_stage"

        # After exit, original context restored
        ctx = structlog.contextvars.get_contextvars()
        assert ctx.get("request_id") == "req-abc"
        assert ctx.get("user_id") == 99

    @pytest.mark.asyncio
    async def test_yields_none(self):
        """Test that context manager yields None."""
        async with track_stage("test_stage") as result:
            assert result is None

    @pytest.mark.asyncio
    async def test_various_stage_names(self):
        """Test with various stage names."""
        stage_names = [
            "fetch_articles",
            "generate_script",
            "process_audio",
            "upload_to_s3",
            "send_notification",
            "stage_with_underscore_and_123"
        ]

        for stage_name in stage_names:
            async with track_stage(stage_name):
                ctx = structlog.contextvars.get_contextvars()
                assert ctx.get("stage_name") == stage_name

    @pytest.mark.asyncio
    async def test_empty_stage_name(self):
        """Test with empty stage name."""
        async with track_stage(""):
            ctx = structlog.contextvars.get_contextvars()
            assert ctx.get("stage_name") == ""

    @pytest.mark.asyncio
    async def test_timing_is_tracked(self):
        """Test that timing is tracked (basic sanity check)."""
        import asyncio

        start = time.time()
        async with track_stage("timed_stage"):
            await asyncio.sleep(0.01)  # Sleep 10ms
        elapsed = time.time() - start

        # Should have taken at least 10ms
        assert elapsed >= 0.01

    @pytest.mark.asyncio
    async def test_sequential_stages(self):
        """Test running stages sequentially."""
        async with track_stage("stage_1"):
            ctx = structlog.contextvars.get_contextvars()
            assert ctx.get("stage_name") == "stage_1"

        async with track_stage("stage_2"):
            ctx = structlog.contextvars.get_contextvars()
            assert ctx.get("stage_name") == "stage_2"

        async with track_stage("stage_3"):
            ctx = structlog.contextvars.get_contextvars()
            assert ctx.get("stage_name") == "stage_3"

        # After all stages, context should be clean
        ctx = structlog.contextvars.get_contextvars()
        assert "stage_name" not in ctx
