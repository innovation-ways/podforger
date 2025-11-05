"""Tests for structured logging configuration

Following TDD methodology - these tests are written FIRST before implementation.
Target coverage: 95%+
"""

import json
import logging
from io import StringIO
from unittest.mock import patch, MagicMock

import pytest
import structlog

from app.core.logging import configure_logging, get_logger


@pytest.fixture(autouse=True)
def reset_logging():
    """Reset logging configuration before each test"""
    # Clear structlog configuration
    structlog.reset_defaults()
    # Clear context variables
    structlog.contextvars.clear_contextvars()
    # Reset stdlib logging
    logging.root.handlers = []
    yield
    # Cleanup after test
    structlog.reset_defaults()
    structlog.contextvars.clear_contextvars()
    logging.root.handlers = []


class TestConfigureLogging:
    """Test logging configuration"""

    def test_configure_logging_development(self):
        """Test development environment configuration"""
        stream = StringIO()
        configure_logging("development", stream=stream)

        logger = get_logger(__name__)
        logger.info("test_event", key="value")

        output = stream.getvalue()
        assert "test_event" in output
        assert "key" in output or "value" in output

        lines = [line for line in output.strip().split("\n") if line]
        test_line = [l for l in lines if "test_event" in l][0]
        with pytest.raises(json.JSONDecodeError):
            json.loads(test_line)

    def test_configure_logging_production(self):
        """Test production environment configuration"""
        stream = StringIO()
        configure_logging("production", stream=stream)

        logger = get_logger(__name__)
        logger.info("test_event", key="value")

        output = stream.getvalue()
        log_lines = [line for line in output.strip().split("\n") if line]

        test_line = None
        for line in log_lines:
            if "test_event" in line:
                test_line = line
                break

        assert test_line is not None, "test_event not found in logs"
        log_data = json.loads(test_line)

        assert log_data["event"] == "test_event"
        assert log_data["key"] == "value"
        assert log_data["level"] == "info"
        assert "timestamp" in log_data

    def test_configure_logging_invalid_environment(self):
        """Test invalid environment raises ValueError"""
        with pytest.raises(ValueError) as exc_info:
            configure_logging("invalid")

        assert "Invalid environment" in str(exc_info.value)
        assert "Must be 'development' or 'production'" in str(exc_info.value)

    def test_logging_includes_context_variables(self):
        """Test context variables appear in logs"""
        stream = StringIO()
        configure_logging("production", stream=stream)

        logger = get_logger(__name__)
        structlog.contextvars.bind_contextvars(request_id="abc-123")
        logger.info("test_event")
        structlog.contextvars.clear_contextvars()

        output = stream.getvalue()
        log_lines = [line for line in output.strip().split("\n") if line]

        test_line = None
        for line in log_lines:
            if "test_event" in line:
                test_line = line
                break

        assert test_line is not None
        log_data = json.loads(test_line)
        assert log_data["request_id"] == "abc-123"

    def test_logging_includes_timestamp(self):
        """Test logs include ISO 8601 timestamp"""
        stream = StringIO()
        configure_logging("production", stream=stream)

        logger = get_logger(__name__)
        logger.info("test_event")

        output = stream.getvalue()
        log_lines = [line for line in output.strip().split("\n") if line]

        test_line = None
        for line in log_lines:
            if "test_event" in line:
                test_line = line
                break

        assert test_line is not None
        log_data = json.loads(test_line)
        assert "timestamp" in log_data
        assert "T" in log_data["timestamp"]  # ISO format contains T

    def test_logging_includes_log_level(self):
        """Test logs include log level"""
        stream = StringIO()
        configure_logging("production", stream=stream)

        logger = get_logger(__name__)
        logger.warning("test_warning")

        output = stream.getvalue()
        log_lines = [line for line in output.strip().split("\n") if line]

        test_line = None
        for line in log_lines:
            if "test_warning" in line:
                test_line = line
                break

        assert test_line is not None
        log_data = json.loads(test_line)
        assert log_data["level"] == "warning"

    def test_logging_includes_logger_name(self):
        """Test logs include logger name"""
        stream = StringIO()
        configure_logging("production", stream=stream)

        logger = get_logger("test.module")
        logger.info("test_event")

        output = stream.getvalue()
        log_lines = [line for line in output.strip().split("\n") if line]

        test_line = None
        for line in log_lines:
            if "test_event" in line:
                test_line = line
                break

        assert test_line is not None
        log_data = json.loads(test_line)
        assert log_data["logger"] == "test.module"

    def test_logging_exception_includes_traceback(self):
        """Test exception logging includes traceback"""
        stream = StringIO()
        configure_logging("production", stream=stream)

        logger = get_logger(__name__)

        try:
            raise ValueError("Test exception")
        except ValueError:
            logger.exception("exception_occurred")

        output = stream.getvalue()
        log_lines = [line for line in output.strip().split("\n") if line]

        test_line = None
        for line in log_lines:
            if "exception_occurred" in line:
                test_line = line
                break

        assert test_line is not None
        log_data = json.loads(test_line)
        assert log_data["event"] == "exception_occurred"
        assert "exception" in log_data or "exc_info" in log_data


class TestGetLogger:
    """Test get_logger convenience function"""

    def test_get_logger_returns_bound_logger(self):
        """Test get_logger returns structlog logger"""
        stream = StringIO()
        configure_logging("production", stream=stream)

        logger = get_logger(__name__)

        # Verify it's a structlog logger
        assert hasattr(logger, "info")
        assert hasattr(logger, "error")
        assert hasattr(logger, "warning")
