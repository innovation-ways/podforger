"""Tests for episode stage tracking

Following TDD methodology - these tests are written FIRST before implementation.
Target coverage: 95%+
"""

import pytest
import structlog
from io import StringIO

from app.core.episode_stage import track_stage
from app.core.logging import configure_logging


@pytest.fixture(autouse=True)
def reset_logging():
    """Reset logging configuration before each test"""
    structlog.reset_defaults()
    structlog.contextvars.clear_contextvars()
    yield
    structlog.reset_defaults()
    structlog.contextvars.clear_contextvars()


@pytest.mark.asyncio
class TestEpisodeStageTracking:
    """Test episode stage tracking functionality"""

    async def test_track_stage_logs_start_and_end(self):
        """Test stage tracking logs stage_started and stage_completed"""
        stream = StringIO()
        configure_logging("production", stream=stream)

        async with track_stage(stage_name="fetch_articles"):
            pass

        output = stream.getvalue()
        assert "stage_started" in output
        assert (
            '"stage_name":"fetch_articles"' in output or '"stage_name": "fetch_articles"' in output
        )
        assert "stage_completed" in output

    async def test_track_stage_binds_stage_name_to_context(self):
        """Test stage tracking binds stage_name to contextvars"""
        async with track_stage(stage_name="classify_articles"):
            bound_vars = structlog.contextvars.get_contextvars().copy()
            assert "stage_name" in bound_vars
            assert bound_vars["stage_name"] == "classify_articles"

    async def test_track_stage_clears_on_exit(self):
        """Test stage tracking clears stage_name on exit"""
        async with track_stage(stage_name="generate_script"):
            pass

        bound_vars = structlog.contextvars.get_contextvars().copy()
        assert "stage_name" not in bound_vars

    async def test_track_stage_logs_duration(self):
        """Test stage tracking logs duration_seconds"""
        stream = StringIO()
        configure_logging("production", stream=stream)

        async with track_stage(stage_name="generate_audio"):
            pass

        output = stream.getvalue()
        # Check for stage_completed with duration
        assert "stage_completed" in output
        assert "duration_seconds" in output

    async def test_track_stage_handles_exceptions(self):
        """Test stage tracking logs stage_failed on exception"""
        stream = StringIO()
        configure_logging("production", stream=stream)

        with pytest.raises(ValueError):
            async with track_stage(stage_name="test_stage"):
                raise ValueError("Test error")

        output = stream.getvalue()
        assert "stage_failed" in output
        assert '"stage_name":"test_stage"' in output or '"stage_name": "test_stage"' in output
        assert "ValueError" in output
        assert "Test error" in output

    async def test_track_stage_clears_on_exception(self):
        """Test stage tracking clears stage_name even on exception"""
        with pytest.raises(ValueError):
            async with track_stage(stage_name="failing_stage"):
                raise ValueError("Failure")

        bound_vars = structlog.contextvars.get_contextvars().copy()
        assert "stage_name" not in bound_vars

    async def test_track_stage_includes_stage_name_in_all_logs(self):
        """Test stage_name appears in all logs during stage"""
        import json

        stream = StringIO()
        configure_logging("production", stream=stream)
        logger = structlog.get_logger(__name__)

        async with track_stage(stage_name="custom_stage"):
            logger.info("custom_event", key="value")

        output = stream.getvalue()
        log_lines = [line for line in output.strip().split("\n") if line and "stage" in line]

        # All log lines should have stage_name
        for line in log_lines:
            log_data = json.loads(line)
            assert "stage_name" in log_data
            assert log_data["stage_name"] == "custom_stage"
