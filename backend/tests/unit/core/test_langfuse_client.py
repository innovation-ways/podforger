"""Unit tests for core/langfuse_client.py - Langfuse LLM observability client.

Tests Langfuse client initialization, trace creation, and logging functions.
"""

import pytest
from unittest.mock import patch, MagicMock


class TestLangfuseClientInitialization:
    """Tests for LangfuseClient initialization."""

    def test_client_disabled_without_credentials(self):
        """Test client is disabled when credentials are missing."""
        with patch("app.core.langfuse_client.settings") as mock_settings:
            mock_settings.LANGFUSE_PUBLIC_KEY = None
            mock_settings.LANGFUSE_SECRET_KEY = None

            # Re-import to reinitialize
            from app.core.langfuse_client import LangfuseClient

            client = LangfuseClient()

            assert client.enabled is False
            assert client._client is None

    def test_client_enabled_with_credentials(self):
        """Test client is enabled when credentials are provided."""
        with (
            patch("app.core.langfuse_client.settings") as mock_settings,
            patch("app.core.langfuse_client.Langfuse") as MockLangfuse,
        ):
            mock_settings.LANGFUSE_PUBLIC_KEY = "pk-test"
            mock_settings.LANGFUSE_SECRET_KEY = "sk-test"
            mock_settings.LANGFUSE_URL = "http://localhost:3000"

            mock_langfuse_instance = MagicMock()
            MockLangfuse.return_value = mock_langfuse_instance

            from app.core.langfuse_client import LangfuseClient

            client = LangfuseClient()

            assert client._enabled is True

    def test_client_disabled_on_initialization_error(self):
        """Test client is disabled when initialization fails."""
        with (
            patch("app.core.langfuse_client.settings") as mock_settings,
            patch("app.core.langfuse_client.Langfuse") as MockLangfuse,
        ):
            mock_settings.LANGFUSE_PUBLIC_KEY = "pk-test"
            mock_settings.LANGFUSE_SECRET_KEY = "sk-test"
            mock_settings.LANGFUSE_URL = "http://localhost:3000"

            MockLangfuse.side_effect = Exception("Connection failed")

            from app.core.langfuse_client import LangfuseClient

            client = LangfuseClient()

            assert client._enabled is False


class TestLangfuseClientEnabled:
    """Tests for enabled property."""

    def test_enabled_returns_false_when_disabled(self):
        """Test enabled returns False when client is disabled."""
        with patch("app.core.langfuse_client.settings") as mock_settings:
            mock_settings.LANGFUSE_PUBLIC_KEY = None
            mock_settings.LANGFUSE_SECRET_KEY = None

            from app.core.langfuse_client import LangfuseClient

            client = LangfuseClient()

            assert client.enabled is False

    def test_enabled_returns_true_when_enabled(self):
        """Test enabled returns True when client is properly initialized."""
        with (
            patch("app.core.langfuse_client.settings") as mock_settings,
            patch("app.core.langfuse_client.Langfuse") as MockLangfuse,
        ):
            mock_settings.LANGFUSE_PUBLIC_KEY = "pk-test"
            mock_settings.LANGFUSE_SECRET_KEY = "sk-test"
            mock_settings.LANGFUSE_URL = "http://localhost:3000"

            mock_langfuse_instance = MagicMock()
            MockLangfuse.return_value = mock_langfuse_instance

            from app.core.langfuse_client import LangfuseClient

            client = LangfuseClient()

            assert client.enabled is True


class TestCreateTrace:
    """Tests for create_trace method."""

    def test_create_trace_returns_none_when_disabled(self):
        """Test create_trace returns None when client is disabled."""
        with patch("app.core.langfuse_client.settings") as mock_settings:
            mock_settings.LANGFUSE_PUBLIC_KEY = None
            mock_settings.LANGFUSE_SECRET_KEY = None

            from app.core.langfuse_client import LangfuseClient

            client = LangfuseClient()

            result = client.create_trace(name="test_trace")
            assert result is None

    def test_create_trace_calls_langfuse(self):
        """Test create_trace calls Langfuse trace method."""
        with (
            patch("app.core.langfuse_client.settings") as mock_settings,
            patch("app.core.langfuse_client.Langfuse") as MockLangfuse,
        ):
            mock_settings.LANGFUSE_PUBLIC_KEY = "pk-test"
            mock_settings.LANGFUSE_SECRET_KEY = "sk-test"
            mock_settings.LANGFUSE_URL = "http://localhost:3000"

            mock_trace = MagicMock()
            mock_trace.id = "trace-123"
            mock_langfuse_instance = MagicMock()
            mock_langfuse_instance.trace.return_value = mock_trace
            MockLangfuse.return_value = mock_langfuse_instance

            from app.core.langfuse_client import LangfuseClient

            client = LangfuseClient()

            result = client.create_trace(
                name="test_trace",
                user_id="user-123",
                metadata={"key": "value"},
                tags=["tag1", "tag2"],
            )

            assert result is mock_trace
            mock_langfuse_instance.trace.assert_called_once_with(
                name="test_trace",
                user_id="user-123",
                metadata={"key": "value"},
                tags=["tag1", "tag2"],
            )

    def test_create_trace_handles_exception(self):
        """Test create_trace handles exceptions gracefully."""
        with (
            patch("app.core.langfuse_client.settings") as mock_settings,
            patch("app.core.langfuse_client.Langfuse") as MockLangfuse,
        ):
            mock_settings.LANGFUSE_PUBLIC_KEY = "pk-test"
            mock_settings.LANGFUSE_SECRET_KEY = "sk-test"
            mock_settings.LANGFUSE_URL = "http://localhost:3000"

            mock_langfuse_instance = MagicMock()
            mock_langfuse_instance.trace.side_effect = Exception("API Error")
            MockLangfuse.return_value = mock_langfuse_instance

            from app.core.langfuse_client import LangfuseClient

            client = LangfuseClient()

            result = client.create_trace(name="test_trace")
            assert result is None


class TestLogArticleSelection:
    """Tests for log_article_selection method."""

    def test_log_article_selection_returns_none_when_disabled(self):
        """Test log_article_selection returns None when client is disabled."""
        with patch("app.core.langfuse_client.settings") as mock_settings:
            mock_settings.LANGFUSE_PUBLIC_KEY = None
            mock_settings.LANGFUSE_SECRET_KEY = None

            from app.core.langfuse_client import LangfuseClient

            client = LangfuseClient()

            result = client.log_article_selection(
                podcast_id=1,
                selected_count=5,
                candidate_count=20,
                selection_criteria={"min_confidence": 0.7},
                selected_articles=[],
            )
            assert result is None

    def test_log_article_selection_returns_trace_id(self):
        """Test log_article_selection returns trace ID on success."""
        with (
            patch("app.core.langfuse_client.settings") as mock_settings,
            patch("app.core.langfuse_client.Langfuse") as MockLangfuse,
        ):
            mock_settings.LANGFUSE_PUBLIC_KEY = "pk-test"
            mock_settings.LANGFUSE_SECRET_KEY = "sk-test"
            mock_settings.LANGFUSE_URL = "http://localhost:3000"

            mock_trace = MagicMock()
            mock_trace.id = "trace-456"
            mock_langfuse_instance = MagicMock()
            mock_langfuse_instance.trace.return_value = mock_trace
            MockLangfuse.return_value = mock_langfuse_instance

            from app.core.langfuse_client import LangfuseClient

            client = LangfuseClient()

            result = client.log_article_selection(
                podcast_id=1,
                selected_count=5,
                candidate_count=20,
                selection_criteria={"min_confidence": 0.7},
                selected_articles=[{"id": 1, "title": "Test"}],
            )

            assert result == "trace-456"


class TestLogStateTransition:
    """Tests for log_state_transition method."""

    def test_log_state_transition_returns_none_when_disabled(self):
        """Test log_state_transition returns None when client is disabled."""
        with patch("app.core.langfuse_client.settings") as mock_settings:
            mock_settings.LANGFUSE_PUBLIC_KEY = None
            mock_settings.LANGFUSE_SECRET_KEY = None

            from app.core.langfuse_client import LangfuseClient

            client = LangfuseClient()

            result = client.log_state_transition(
                episode_id=1,
                from_state="pending",
                to_state="processing",
                podcast_id=1,
                success=True,
            )
            assert result is None

    def test_log_state_transition_returns_trace_id(self):
        """Test log_state_transition returns trace ID on success."""
        with (
            patch("app.core.langfuse_client.settings") as mock_settings,
            patch("app.core.langfuse_client.Langfuse") as MockLangfuse,
        ):
            mock_settings.LANGFUSE_PUBLIC_KEY = "pk-test"
            mock_settings.LANGFUSE_SECRET_KEY = "sk-test"
            mock_settings.LANGFUSE_URL = "http://localhost:3000"

            mock_trace = MagicMock()
            mock_trace.id = "trace-789"
            mock_langfuse_instance = MagicMock()
            mock_langfuse_instance.trace.return_value = mock_trace
            MockLangfuse.return_value = mock_langfuse_instance

            from app.core.langfuse_client import LangfuseClient

            client = LangfuseClient()

            result = client.log_state_transition(
                episode_id=1,
                from_state="pending",
                to_state="processing",
                podcast_id=1,
                success=True,
            )

            assert result == "trace-789"

    def test_log_state_transition_with_error(self):
        """Test log_state_transition with error message."""
        with (
            patch("app.core.langfuse_client.settings") as mock_settings,
            patch("app.core.langfuse_client.Langfuse") as MockLangfuse,
        ):
            mock_settings.LANGFUSE_PUBLIC_KEY = "pk-test"
            mock_settings.LANGFUSE_SECRET_KEY = "sk-test"
            mock_settings.LANGFUSE_URL = "http://localhost:3000"

            mock_trace = MagicMock()
            mock_trace.id = "trace-error"
            mock_langfuse_instance = MagicMock()
            mock_langfuse_instance.trace.return_value = mock_trace
            MockLangfuse.return_value = mock_langfuse_instance

            from app.core.langfuse_client import LangfuseClient

            client = LangfuseClient()

            result = client.log_state_transition(
                episode_id=1,
                from_state="processing",
                to_state="failed",
                podcast_id=1,
                success=False,
                error="Script generation failed",
            )

            assert result == "trace-error"


class TestFlush:
    """Tests for flush method."""

    def test_flush_does_nothing_when_disabled(self):
        """Test flush does nothing when client is disabled."""
        with patch("app.core.langfuse_client.settings") as mock_settings:
            mock_settings.LANGFUSE_PUBLIC_KEY = None
            mock_settings.LANGFUSE_SECRET_KEY = None

            from app.core.langfuse_client import LangfuseClient

            client = LangfuseClient()

            # Should not raise
            client.flush()

    def test_flush_calls_langfuse_flush(self):
        """Test flush calls Langfuse flush method."""
        with (
            patch("app.core.langfuse_client.settings") as mock_settings,
            patch("app.core.langfuse_client.Langfuse") as MockLangfuse,
        ):
            mock_settings.LANGFUSE_PUBLIC_KEY = "pk-test"
            mock_settings.LANGFUSE_SECRET_KEY = "sk-test"
            mock_settings.LANGFUSE_URL = "http://localhost:3000"

            mock_langfuse_instance = MagicMock()
            MockLangfuse.return_value = mock_langfuse_instance

            from app.core.langfuse_client import LangfuseClient

            client = LangfuseClient()

            client.flush()
            mock_langfuse_instance.flush.assert_called_once()

    def test_flush_handles_exception(self):
        """Test flush handles exceptions gracefully."""
        with (
            patch("app.core.langfuse_client.settings") as mock_settings,
            patch("app.core.langfuse_client.Langfuse") as MockLangfuse,
        ):
            mock_settings.LANGFUSE_PUBLIC_KEY = "pk-test"
            mock_settings.LANGFUSE_SECRET_KEY = "sk-test"
            mock_settings.LANGFUSE_URL = "http://localhost:3000"

            mock_langfuse_instance = MagicMock()
            mock_langfuse_instance.flush.side_effect = Exception("Flush failed")
            MockLangfuse.return_value = mock_langfuse_instance

            from app.core.langfuse_client import LangfuseClient

            client = LangfuseClient()

            # Should not raise
            client.flush()


class TestGlobalClient:
    """Tests for global langfuse_client instance."""

    def test_global_client_exists(self):
        """Test global langfuse_client is available."""
        from app.core.langfuse_client import langfuse_client

        assert langfuse_client is not None

    def test_global_client_is_langfuse_client(self):
        """Test global langfuse_client is a LangfuseClient instance."""
        from app.core.langfuse_client import langfuse_client, LangfuseClient

        assert isinstance(langfuse_client, LangfuseClient)
