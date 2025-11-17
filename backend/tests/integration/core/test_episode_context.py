"""Tests for episode context manager

Following TDD methodology - these tests are written FIRST before implementation.
Target coverage: 95%+
"""

import pytest
import structlog

from app.core.episode_context import episode_context


@pytest.fixture(autouse=True)
def reset_logging():
    """Reset logging configuration before each test"""
    structlog.reset_defaults()
    structlog.contextvars.clear_contextvars()
    yield
    structlog.reset_defaults()
    structlog.contextvars.clear_contextvars()


@pytest.mark.asyncio
class TestEpisodeContext:
    """Test episode context manager functionality"""

    async def test_episode_context_binds_episode_id(self):
        """Test context manager binds episode_id to contextvars"""
        logger = structlog.get_logger(__name__)

        async with episode_context(episode_id=123):
            # Episode ID should be bound to context
            bound_vars = structlog.contextvars.get_contextvars().copy()
            assert "episode_id" in bound_vars
            assert bound_vars["episode_id"] == 123

    async def test_episode_context_clears_on_exit(self):
        """Test context manager clears episode_id on exit"""
        async with episode_context(episode_id=123):
            pass

        # Context should be cleared after exit
        bound_vars = structlog.contextvars.get_contextvars().copy()
        assert "episode_id" not in bound_vars

    async def test_episode_context_logs_lifecycle(self, capsys):
        """Test context manager logs episode_started and episode_completed"""
        from io import StringIO
        from app.core.logging import configure_logging

        stream = StringIO()
        configure_logging("production", stream=stream)

        async with episode_context(episode_id=456):
            pass

        output = stream.getvalue()
        assert "episode_started" in output
        assert '"episode_id":456' in output or '"episode_id": 456' in output
        assert "episode_completed" in output

    async def test_episode_context_with_segment_id(self):
        """Test context manager supports optional segment_id"""
        async with episode_context(episode_id=123, segment_id=789):
            bound_vars = structlog.contextvars.get_contextvars().copy()
            assert bound_vars["episode_id"] == 123
            assert bound_vars["segment_id"] == 789

    async def test_episode_context_nested(self):
        """Test nested context managers work correctly"""
        async with episode_context(episode_id=111):
            bound_vars_outer = structlog.contextvars.get_contextvars().copy()
            assert bound_vars_outer["episode_id"] == 111

            async with episode_context(episode_id=222, segment_id=333):
                bound_vars_inner = structlog.contextvars.get_contextvars().copy()
                # Inner context should override episode_id and add segment_id
                assert bound_vars_inner["episode_id"] == 222
                assert bound_vars_inner["segment_id"] == 333

            # After inner context exits, should restore outer context
            bound_vars_restored = structlog.contextvars.get_contextvars().copy()
            assert bound_vars_restored["episode_id"] == 111
            assert "segment_id" not in bound_vars_restored

    async def test_episode_context_exception_handling(self):
        """Test context manager cleans up even when exception occurs"""
        from io import StringIO
        from app.core.logging import configure_logging

        stream = StringIO()
        configure_logging("production", stream=stream)

        with pytest.raises(ValueError):
            async with episode_context(episode_id=999):
                raise ValueError("Test error")

        # Context should be cleared even after exception
        bound_vars = structlog.contextvars.get_contextvars().copy()
        assert "episode_id" not in bound_vars

        # Should log episode_failed instead of episode_completed
        output = stream.getvalue()
        assert "episode_failed" in output
        assert '"episode_id":999' in output or '"episode_id": 999' in output
        assert "ValueError" in output

    async def test_episode_context_includes_id_in_all_logs(self):
        """Test episode_id appears in all logs during context"""
        from io import StringIO
        from app.core.logging import configure_logging
        import json

        stream = StringIO()
        configure_logging("production", stream=stream)
        logger = structlog.get_logger(__name__)

        async with episode_context(episode_id=777):
            logger.info("custom_event", key="value")

        output = stream.getvalue()
        log_lines = [line for line in output.strip().split("\n") if line and "episode" in line]

        # All log lines should have episode_id
        for line in log_lines:
            log_data = json.loads(line)
            assert "episode_id" in log_data
            assert log_data["episode_id"] == 777

    async def test_episode_context_with_only_segment_id_fails(self):
        """Test context manager requires episode_id (segment_id alone is invalid)"""
        with pytest.raises(TypeError):
            # Should fail because episode_id is required positional argument
            async with episode_context(segment_id=123):
                pass
