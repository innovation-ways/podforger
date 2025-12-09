"""
Integration tests for ContentExtractor.

Tests article content extraction from URLs with mocked HTTP/browser requests.
"""

import pytest
from unittest.mock import patch, MagicMock, AsyncMock

from app.services.content_extractor import ContentExtractor

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestContentExtractor:
    """Tests for ContentExtractor."""

    @pytest.fixture
    def extractor(self) -> ContentExtractor:
        """Create ContentExtractor instance."""
        return ContentExtractor(
            min_content_length=200,
            target_word_count=1500
        )

    @pytest.fixture
    def sample_html(self) -> str:
        """Create sample HTML article content."""
        return """
        <!DOCTYPE html>
        <html>
        <head><title>Test Article Title</title></head>
        <body>
            <article>
                <h1>Test Article Title</h1>
                <p>This is the first paragraph of a very long and detailed article about technology trends.
                The content continues with more information about various topics that are relevant to our readers.
                We explore different aspects of the subject matter in great detail.</p>
                <p>The second paragraph provides additional context and information. It discusses various
                important points that help the reader understand the topic better. This content is designed
                to be informative and engaging.</p>
                <p>In conclusion, this article has covered many important topics. We hope you found this
                content valuable and informative. Thank you for reading our detailed analysis.</p>
            </article>
        </body>
        </html>
        """

    @pytest.fixture
    def minimal_html(self) -> str:
        """Create HTML with minimal content."""
        return """
        <!DOCTYPE html>
        <html>
        <head><title>Short Article</title></head>
        <body>
            <article><p>Very short content.</p></article>
        </body>
        </html>
        """

    @pytest.fixture
    def mock_playwright_context(self, sample_html: str):
        """Create mock Playwright context."""
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.wait_for_load_state = AsyncMock()
        mock_page.wait_for_timeout = AsyncMock()
        mock_page.content = AsyncMock(return_value=sample_html)

        mock_context = AsyncMock()
        mock_context.new_page = AsyncMock(return_value=mock_page)

        mock_browser = AsyncMock()
        mock_browser.new_context = AsyncMock(return_value=mock_context)
        mock_browser.close = AsyncMock()

        return mock_browser, mock_page

    # =========================================================================
    # extract_content Tests
    # =========================================================================

    async def test_extract_content_success(
        self, extractor: ContentExtractor, sample_html: str, mock_playwright_context
    ):
        """Test successful content extraction."""
        mock_browser, mock_page = mock_playwright_context

        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            # Set up the context manager chain
            mock_pw_instance = AsyncMock()
            mock_pw_instance.chromium.launch = AsyncMock(return_value=mock_browser)
            mock_playwright.return_value.__aenter__ = AsyncMock(return_value=mock_pw_instance)
            mock_playwright.return_value.__aexit__ = AsyncMock()

            with patch("app.services.content_extractor.validate_url_safe"):
                result = await extractor.extract_content("https://example.com/article")

        assert result is not None
        assert "content" in result
        assert "title" in result
        assert "word_count" in result
        assert "extraction_method" in result
        assert result["extraction_method"] == "playwright"

    async def test_extract_content_validates_url(self, extractor: ContentExtractor):
        """Test that URL is validated for SSRF protection."""
        with patch("app.services.content_extractor.validate_url_safe") as mock_validate:
            from app.services.security.url_validator import SSRFValidationError
            mock_validate.side_effect = SSRFValidationError("Invalid URL")

            with pytest.raises(SSRFValidationError):
                await extractor.extract_content("http://localhost:8000/internal")

            mock_validate.assert_called_once()

    async def test_extract_content_timeout_handling(
        self, extractor: ContentExtractor, mock_playwright_context
    ):
        """Test handling of page load timeout."""
        mock_browser, mock_page = mock_playwright_context

        # Make goto raise timeout
        from playwright.async_api import TimeoutError as PlaywrightTimeout
        mock_page.goto.side_effect = PlaywrightTimeout("Timeout")

        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            mock_pw_instance = AsyncMock()
            mock_pw_instance.chromium.launch = AsyncMock(return_value=mock_browser)
            mock_playwright.return_value.__aenter__ = AsyncMock(return_value=mock_pw_instance)
            mock_playwright.return_value.__aexit__ = AsyncMock()

            with patch("app.services.content_extractor.validate_url_safe"):
                result = await extractor.extract_content("https://slow-site.com/article")

        assert result is None

    async def test_extract_content_error_handling(self, extractor: ContentExtractor):
        """Test general error handling returns None."""
        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            mock_playwright.return_value.__aenter__.side_effect = Exception("Browser error")

            with patch("app.services.content_extractor.validate_url_safe"):
                result = await extractor.extract_content("https://example.com/article")

        assert result is None

    async def test_extract_content_word_count(
        self, extractor: ContentExtractor, sample_html: str, mock_playwright_context
    ):
        """Test word count is calculated correctly."""
        mock_browser, mock_page = mock_playwright_context

        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            mock_pw_instance = AsyncMock()
            mock_pw_instance.chromium.launch = AsyncMock(return_value=mock_browser)
            mock_playwright.return_value.__aenter__ = AsyncMock(return_value=mock_pw_instance)
            mock_playwright.return_value.__aexit__ = AsyncMock()

            with patch("app.services.content_extractor.validate_url_safe"):
                result = await extractor.extract_content("https://example.com/article")

        assert result is not None
        assert isinstance(result["word_count"], int)
        assert result["word_count"] > 0

    async def test_extract_content_below_target_word_count(
        self, extractor: ContentExtractor, minimal_html: str, mock_playwright_context
    ):
        """Test extraction with content below target word count."""
        mock_browser, mock_page = mock_playwright_context
        mock_page.content = AsyncMock(return_value=minimal_html)

        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            mock_pw_instance = AsyncMock()
            mock_pw_instance.chromium.launch = AsyncMock(return_value=mock_browser)
            mock_playwright.return_value.__aenter__ = AsyncMock(return_value=mock_pw_instance)
            mock_playwright.return_value.__aexit__ = AsyncMock()

            with patch("app.services.content_extractor.validate_url_safe"):
                result = await extractor.extract_content("https://example.com/short")

        assert result is not None
        # Content is returned even if below target
        assert result["meets_target"] is False
        assert result["word_count"] < 1500

    # =========================================================================
    # Configuration Tests
    # =========================================================================

    async def test_extractor_configuration(self):
        """Test extractor accepts configuration parameters."""
        extractor = ContentExtractor(
            min_content_length=500,
            target_word_count=2000
        )

        assert extractor.min_content_length == 500
        assert extractor.target_word_count == 2000

    async def test_extractor_default_configuration(self):
        """Test extractor default configuration."""
        extractor = ContentExtractor()

        assert extractor.min_content_length == 200
        assert extractor.target_word_count == 1500

    async def test_extractor_user_agent(self):
        """Test extractor has proper user agent."""
        extractor = ContentExtractor()

        assert "PodForger" in extractor.user_agent
        assert "compatible" in extractor.user_agent

    # =========================================================================
    # HTML Processing Tests
    # =========================================================================

    async def test_extract_removes_html_tags(
        self, extractor: ContentExtractor, mock_playwright_context
    ):
        """Test that HTML tags are removed from content."""
        html_with_tags = """
        <html><body>
            <article>
                <p>This is <strong>bold</strong> and <em>italic</em> text.</p>
                <p>More <a href="#">linked</a> content here.</p>
            </article>
        </body></html>
        """
        mock_browser, mock_page = mock_playwright_context
        mock_page.content = AsyncMock(return_value=html_with_tags)

        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            mock_pw_instance = AsyncMock()
            mock_pw_instance.chromium.launch = AsyncMock(return_value=mock_browser)
            mock_playwright.return_value.__aenter__ = AsyncMock(return_value=mock_pw_instance)
            mock_playwright.return_value.__aexit__ = AsyncMock()

            with patch("app.services.content_extractor.validate_url_safe"):
                result = await extractor.extract_content("https://example.com/article")

        assert result is not None
        # Content should not contain HTML tags
        assert "<strong>" not in result["content"]
        assert "<em>" not in result["content"]
        assert "<a " not in result["content"]

    async def test_extract_decodes_html_entities(
        self, extractor: ContentExtractor, mock_playwright_context
    ):
        """Test that HTML entities are decoded."""
        html_with_entities = """
        <html><body>
            <article>
                <p>This contains &amp; ampersand and &quot;quotes&quot; and &lt;brackets&gt;.</p>
            </article>
        </body></html>
        """
        mock_browser, mock_page = mock_playwright_context
        mock_page.content = AsyncMock(return_value=html_with_entities)

        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            mock_pw_instance = AsyncMock()
            mock_pw_instance.chromium.launch = AsyncMock(return_value=mock_browser)
            mock_playwright.return_value.__aenter__ = AsyncMock(return_value=mock_pw_instance)
            mock_playwright.return_value.__aexit__ = AsyncMock()

            with patch("app.services.content_extractor.validate_url_safe"):
                result = await extractor.extract_content("https://example.com/article")

        assert result is not None
        # HTML entities should be decoded
        assert "&amp;" not in result["content"]
        assert "&quot;" not in result["content"]

    async def test_extract_normalizes_whitespace(
        self, extractor: ContentExtractor, mock_playwright_context
    ):
        """Test that whitespace is normalized."""
        html_with_whitespace = """
        <html><body>
            <article>
                <p>Multiple    spaces     between     words.</p>
                <p>

                Multiple newlines too.

                </p>
            </article>
        </body></html>
        """
        mock_browser, mock_page = mock_playwright_context
        mock_page.content = AsyncMock(return_value=html_with_whitespace)

        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            mock_pw_instance = AsyncMock()
            mock_pw_instance.chromium.launch = AsyncMock(return_value=mock_browser)
            mock_playwright.return_value.__aenter__ = AsyncMock(return_value=mock_pw_instance)
            mock_playwright.return_value.__aexit__ = AsyncMock()

            with patch("app.services.content_extractor.validate_url_safe"):
                result = await extractor.extract_content("https://example.com/article")

        assert result is not None
        # Should not have multiple consecutive spaces
        assert "  " not in result["content"]

    # =========================================================================
    # Title Extraction Tests
    # =========================================================================

    async def test_extract_title(
        self, extractor: ContentExtractor, sample_html: str, mock_playwright_context
    ):
        """Test that title is extracted."""
        mock_browser, mock_page = mock_playwright_context

        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            mock_pw_instance = AsyncMock()
            mock_pw_instance.chromium.launch = AsyncMock(return_value=mock_browser)
            mock_playwright.return_value.__aenter__ = AsyncMock(return_value=mock_pw_instance)
            mock_playwright.return_value.__aexit__ = AsyncMock()

            with patch("app.services.content_extractor.validate_url_safe"):
                result = await extractor.extract_content("https://example.com/article")

        assert result is not None
        assert "title" in result
        # Title should be extracted from HTML
        assert len(result["title"]) > 0
