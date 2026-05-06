"""
Unit tests for TavilyClient service.

Tests the Tavily Search API client with mocked HTTP responses.
Following TDD RED phase - writing tests before implementation.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.services.tavily_client import (
    TavilyAPIError,
    TavilyClient,
    TavilyRateLimitError,
    TavilySearchResult,
)


class TestTavilySearchResult:
    """Tests for TavilySearchResult dataclass."""

    def test_search_result_creation(self):
        """Test TavilySearchResult can be created with all fields."""
        result = TavilySearchResult(
            title="Test Article",
            url="https://example.com/article",
            content="This is the article content.",
            score=0.95,
            position=1,
        )

        assert result.title == "Test Article"
        assert result.url == "https://example.com/article"
        assert result.content == "This is the article content."
        assert result.score == 0.95
        assert result.position == 1

    def test_search_result_with_empty_content(self):
        """Test TavilySearchResult with empty content."""
        result = TavilySearchResult(
            title="No Content Article",
            url="https://example.com/empty",
            content="",
            score=0.5,
            position=2,
        )

        assert result.content == ""


class TestTavilyClientInitialization:
    """Tests for TavilyClient initialization."""

    def test_init_with_api_key(self):
        """Test initialization with provided API key."""
        client = TavilyClient(api_key="tvly-test-key")
        assert client.api_key == "tvly-test-key"

    def test_init_without_api_key_raises_error(self):
        """Test initialization without API key raises ValueError."""
        with patch("app.services.tavily_client.settings") as mock_settings:
            mock_settings.TAVILY_API_KEY = None
            with pytest.raises(ValueError, match="TAVILY_API_KEY not configured"):
                TavilyClient()

    def test_init_uses_settings_api_key(self):
        """Test initialization uses settings API key when not provided."""
        with patch("app.services.tavily_client.settings") as mock_settings:
            mock_settings.TAVILY_API_KEY = "tvly-settings-key"
            client = TavilyClient()
            assert client.api_key == "tvly-settings-key"


class TestTavilyClientSearch:
    """Tests for TavilyClient.search method."""

    @pytest.fixture
    def client(self):
        """Create TavilyClient with test API key."""
        return TavilyClient(api_key="tvly-test-key")

    @pytest.fixture
    def mock_response_success(self):
        """Create mock successful Tavily API response."""
        return {
            "query": "AI regulation EU 2025",
            "results": [
                {
                    "title": "EU AI Act: Complete Guide",
                    "url": "https://example.com/eu-ai-act",
                    "content": "The European Union's AI Act is a landmark regulation...",
                    "score": 0.95,
                },
                {
                    "title": "AI Regulation in Europe",
                    "url": "https://example.com/ai-europe",
                    "content": "European regulators have introduced new AI rules...",
                    "score": 0.87,
                },
            ],
        }

    @pytest.mark.asyncio
    async def test_search_success(self, client, mock_response_success):
        """Test successful search returns TavilySearchResult list."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_success

        with patch("httpx.AsyncClient") as MockClient:
            mock_client_instance = AsyncMock()
            mock_client_instance.post.return_value = mock_response
            mock_client_instance.__aenter__.return_value = mock_client_instance
            mock_client_instance.__aexit__.return_value = None
            MockClient.return_value = mock_client_instance

            results = await client.search("AI regulation EU 2025")

            assert len(results) == 2
            assert isinstance(results[0], TavilySearchResult)
            assert results[0].title == "EU AI Act: Complete Guide"
            assert results[0].url == "https://example.com/eu-ai-act"
            assert results[0].score == 0.95
            assert results[0].position == 1
            assert results[1].position == 2

    @pytest.mark.asyncio
    async def test_search_result_parsing(self, client, mock_response_success):
        """Test search results are parsed correctly."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_success

        with patch("httpx.AsyncClient") as MockClient:
            mock_client_instance = AsyncMock()
            mock_client_instance.post.return_value = mock_response
            mock_client_instance.__aenter__.return_value = mock_client_instance
            mock_client_instance.__aexit__.return_value = None
            MockClient.return_value = mock_client_instance

            results = await client.search("test query", max_results=5)

            # Verify API was called with correct parameters
            mock_client_instance.post.assert_called_once()
            call_args = mock_client_instance.post.call_args
            assert call_args[1]["json"]["query"] == "test query"
            assert call_args[1]["json"]["max_results"] == 5
            assert call_args[1]["json"]["api_key"] == "tvly-test-key"

    @pytest.mark.asyncio
    async def test_search_empty_results(self, client):
        """Test empty results returns empty list."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"query": "obscure query", "results": []}

        with patch("httpx.AsyncClient") as MockClient:
            mock_client_instance = AsyncMock()
            mock_client_instance.post.return_value = mock_response
            mock_client_instance.__aenter__.return_value = mock_client_instance
            mock_client_instance.__aexit__.return_value = None
            MockClient.return_value = mock_client_instance

            results = await client.search("obscure query")

            assert results == []

    @pytest.mark.asyncio
    async def test_search_rate_limit_raises_error(self, client):
        """Test 429 response raises TavilyRateLimitError."""
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.text = "Rate limit exceeded"

        with patch("httpx.AsyncClient") as MockClient:
            mock_client_instance = AsyncMock()
            mock_client_instance.post.return_value = mock_response
            mock_client_instance.__aenter__.return_value = mock_client_instance
            mock_client_instance.__aexit__.return_value = None
            MockClient.return_value = mock_client_instance

            with pytest.raises(TavilyRateLimitError, match="rate limit exceeded"):
                await client.search("test query")

    @pytest.mark.asyncio
    async def test_search_api_error_raises_error(self, client):
        """Test non-200 response raises TavilyAPIError."""
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal server error"

        with patch("httpx.AsyncClient") as MockClient:
            mock_client_instance = AsyncMock()
            mock_client_instance.post.return_value = mock_response
            mock_client_instance.__aenter__.return_value = mock_client_instance
            mock_client_instance.__aexit__.return_value = None
            MockClient.return_value = mock_client_instance

            with pytest.raises(TavilyAPIError, match="Tavily API error: 500"):
                await client.search("test query")

    @pytest.mark.asyncio
    async def test_search_timeout_raises_error(self, client):
        """Test timeout raises TavilyAPIError."""
        with patch("httpx.AsyncClient") as MockClient:
            mock_client_instance = AsyncMock()
            mock_client_instance.post.side_effect = httpx.TimeoutException("Timeout")
            mock_client_instance.__aenter__.return_value = mock_client_instance
            mock_client_instance.__aexit__.return_value = None
            MockClient.return_value = mock_client_instance

            with pytest.raises(TavilyAPIError, match="timed out"):
                await client.search("test query")

    @pytest.mark.asyncio
    async def test_search_with_custom_params(self, client):
        """Test search with custom max_results and search_depth."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"query": "test", "results": []}

        with patch("httpx.AsyncClient") as MockClient:
            mock_client_instance = AsyncMock()
            mock_client_instance.post.return_value = mock_response
            mock_client_instance.__aenter__.return_value = mock_client_instance
            mock_client_instance.__aexit__.return_value = None
            MockClient.return_value = mock_client_instance

            await client.search("test", max_results=10, search_depth="basic")

            call_args = mock_client_instance.post.call_args
            assert call_args[1]["json"]["max_results"] == 10
            assert call_args[1]["json"]["search_depth"] == "basic"

    @pytest.mark.asyncio
    async def test_search_handles_missing_fields(self, client):
        """Test search handles missing optional fields in response."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "query": "test",
            "results": [
                {
                    "title": "Minimal Result",
                    "url": "https://example.com",
                    # Missing content and score
                }
            ],
        }

        with patch("httpx.AsyncClient") as MockClient:
            mock_client_instance = AsyncMock()
            mock_client_instance.post.return_value = mock_response
            mock_client_instance.__aenter__.return_value = mock_client_instance
            mock_client_instance.__aexit__.return_value = None
            MockClient.return_value = mock_client_instance

            results = await client.search("test")

            assert len(results) == 1
            assert results[0].title == "Minimal Result"
            assert results[0].content == ""
            assert results[0].score == 0.0


class TestTavilyClientLangfuseIntegration:
    """Tests for Langfuse logging integration."""

    @pytest.fixture
    def client(self):
        """Create TavilyClient with test API key."""
        return TavilyClient(api_key="tvly-test-key")

    @pytest.mark.asyncio
    async def test_search_creates_langfuse_trace(self, client):
        """Test search creates Langfuse trace when enabled."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"query": "test", "results": []}

        with patch("httpx.AsyncClient") as MockClient:
            mock_client_instance = AsyncMock()
            mock_client_instance.post.return_value = mock_response
            mock_client_instance.__aenter__.return_value = mock_client_instance
            mock_client_instance.__aexit__.return_value = None
            MockClient.return_value = mock_client_instance

            with patch("app.services.tavily_client.langfuse_client") as mock_langfuse:
                mock_langfuse.create_trace.return_value = MagicMock(id="trace-123")

                await client.search("test query")

                mock_langfuse.create_trace.assert_called_once()
                call_args = mock_langfuse.create_trace.call_args
                assert call_args[1]["name"] == "tavily_search"
                assert call_args[1]["metadata"]["query"] == "test query"
