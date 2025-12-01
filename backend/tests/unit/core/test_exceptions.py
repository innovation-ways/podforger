"""Unit tests for core/exceptions.py - Custom exception classes.

Tests all custom exception classes, their initialization, attributes,
and conversion to API-friendly dictionaries.
"""

import pytest

from app.core.exceptions import (
    QuotaExceededException,
    SingleEpisodeLimitException,
    InsufficientQuotaError,
    TooManyRequestsError,
)


class TestQuotaExceededException:
    """Tests for QuotaExceededException."""

    def test_init_with_defaults(self):
        """Test exception initialization with default values."""
        exc = QuotaExceededException(message="Quota exceeded")

        assert exc.message == "Quota exceeded"
        assert exc.quota_type == "monthly"
        assert exc.remaining == 0
        assert exc.extra_context == {}
        assert str(exc) == "Quota exceeded"

    def test_init_with_all_parameters(self):
        """Test exception initialization with all parameters."""
        exc = QuotaExceededException(
            message="Monthly quota exhausted",
            quota_type="alacarte",
            remaining=5,
            upgrade_url="https://example.com/upgrade",
            tier="free"
        )

        assert exc.message == "Monthly quota exhausted"
        assert exc.quota_type == "alacarte"
        assert exc.remaining == 5
        assert exc.extra_context == {
            "upgrade_url": "https://example.com/upgrade",
            "tier": "free"
        }

    def test_to_dict_basic(self):
        """Test to_dict with basic initialization."""
        exc = QuotaExceededException(message="Quota exceeded")
        result = exc.to_dict()

        assert result["error"] == "QUOTA_EXCEEDED"
        assert result["message"] == "Quota exceeded"
        assert result["quota_type"] == "monthly"
        assert result["remaining"] == 0

    def test_to_dict_with_extra_context(self):
        """Test to_dict includes extra context."""
        exc = QuotaExceededException(
            message="Episode limit reached",
            quota_type="episode_limit",
            remaining=0,
            upgrade_url="https://podforger.com/upgrade",
            current_tier="free"
        )
        result = exc.to_dict()

        assert result["error"] == "QUOTA_EXCEEDED"
        assert result["message"] == "Episode limit reached"
        assert result["quota_type"] == "episode_limit"
        assert result["remaining"] == 0
        assert result["upgrade_url"] == "https://podforger.com/upgrade"
        assert result["current_tier"] == "free"

    def test_exception_inheritance(self):
        """Test that QuotaExceededException is an Exception."""
        exc = QuotaExceededException(message="Test")
        assert isinstance(exc, Exception)

    def test_can_be_raised_and_caught(self):
        """Test exception can be raised and caught properly."""
        with pytest.raises(QuotaExceededException) as exc_info:
            raise QuotaExceededException(
                message="Monthly quota exceeded",
                quota_type="monthly",
                remaining=0
            )

        assert exc_info.value.message == "Monthly quota exceeded"
        assert exc_info.value.quota_type == "monthly"


class TestSingleEpisodeLimitException:
    """Tests for SingleEpisodeLimitException."""

    def test_init_with_default_processing_count(self):
        """Test exception initialization with default processing count."""
        exc = SingleEpisodeLimitException()

        assert exc.processing_count == 1
        assert "1 episode(s) currently processing" in exc.message
        assert "one episode at a time" in exc.message

    def test_init_with_custom_processing_count(self):
        """Test exception initialization with custom processing count."""
        exc = SingleEpisodeLimitException(processing_count=3)

        assert exc.processing_count == 3
        assert "3 episode(s) currently processing" in exc.message

    def test_message_format(self):
        """Test message formatting."""
        exc = SingleEpisodeLimitException(processing_count=2)

        assert "You can only generate one episode at a time" in exc.message
        assert "2 episode(s) currently processing" in exc.message
        assert "Please wait for your current episode to finish" in exc.message

    def test_to_dict(self):
        """Test to_dict conversion."""
        exc = SingleEpisodeLimitException(processing_count=2)
        result = exc.to_dict()

        assert result["error"] == "SINGLE_EPISODE_LIMIT"
        assert "2 episode(s)" in result["message"]
        assert result["processing_count"] == 2

    def test_exception_inheritance(self):
        """Test that SingleEpisodeLimitException is an Exception."""
        exc = SingleEpisodeLimitException()
        assert isinstance(exc, Exception)

    def test_can_be_raised_and_caught(self):
        """Test exception can be raised and caught properly."""
        with pytest.raises(SingleEpisodeLimitException) as exc_info:
            raise SingleEpisodeLimitException(processing_count=1)

        assert exc_info.value.processing_count == 1


class TestInsufficientQuotaError:
    """Tests for InsufficientQuotaError."""

    def test_init_basic(self):
        """Test basic initialization."""
        exc = InsufficientQuotaError(message="Not enough quota")

        assert exc.message == "Not enough quota"
        assert exc.context == {}
        assert str(exc) == "Not enough quota"

    def test_init_with_context(self):
        """Test initialization with context."""
        exc = InsufficientQuotaError(
            message="Insufficient minutes",
            requested=60,
            available=30,
            user_id=123
        )

        assert exc.message == "Insufficient minutes"
        assert exc.context == {
            "requested": 60,
            "available": 30,
            "user_id": 123
        }

    def test_exception_inheritance(self):
        """Test that InsufficientQuotaError is an Exception."""
        exc = InsufficientQuotaError(message="Test")
        assert isinstance(exc, Exception)

    def test_can_be_raised_and_caught(self):
        """Test exception can be raised and caught properly."""
        with pytest.raises(InsufficientQuotaError) as exc_info:
            raise InsufficientQuotaError(
                message="Not enough quota",
                remaining=10
            )

        assert exc_info.value.message == "Not enough quota"
        assert exc_info.value.context["remaining"] == 10


class TestTooManyRequestsError:
    """Tests for TooManyRequestsError."""

    def test_init_basic(self):
        """Test basic initialization."""
        exc = TooManyRequestsError(message="Too many requests")

        assert exc.message == "Too many requests"
        assert exc.retry_after is None
        assert str(exc) == "Too many requests"

    def test_init_with_retry_after(self):
        """Test initialization with retry_after."""
        exc = TooManyRequestsError(
            message="Rate limit exceeded",
            retry_after=60
        )

        assert exc.message == "Rate limit exceeded"
        assert exc.retry_after == 60

    def test_retry_after_none_by_default(self):
        """Test retry_after defaults to None."""
        exc = TooManyRequestsError(message="Too fast")
        assert exc.retry_after is None

    def test_exception_inheritance(self):
        """Test that TooManyRequestsError is an Exception."""
        exc = TooManyRequestsError(message="Test")
        assert isinstance(exc, Exception)

    def test_can_be_raised_and_caught(self):
        """Test exception can be raised and caught properly."""
        with pytest.raises(TooManyRequestsError) as exc_info:
            raise TooManyRequestsError(
                message="Rate limited",
                retry_after=30
            )

        assert exc_info.value.message == "Rate limited"
        assert exc_info.value.retry_after == 30
