"""
Content Extractor Service Unit Tests.

Tests for full article content extraction using Playwright including:
- Full content extraction from URLs
- JavaScript-rendered page handling
- Timeout handling
- Fallback extraction methods
- Content validation (minimum length)
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime


class TestContentExtractor:
    """Test suite for ContentExtractor service."""

    @pytest.mark.asyncio
    async def test_extract_content_success(self):
        """Test successful content extraction from URL."""
        from app.services.content_extractor import ContentExtractor

        # Arrange
        url = "https://example.com/article"
        mock_html = """
        <html>
            <head><title>Test Article</title></head>
            <body>
                <article>
                    <h1>Test Article Title</h1>
                    <p>This is the first paragraph of the article.</p>
                    <p>This is the second paragraph with more content.</p>
                    <p>This article has sufficient content for testing purposes.</p>
                    <p>Additional paragraph to meet minimum word count requirements.</p>
                    <p>Even more content to ensure we extract meaningful articles.</p>
                </article>
            </body>
        </html>
        """

        extractor = ContentExtractor()

        # Mock Playwright
        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            mock_browser = AsyncMock()
            mock_context = AsyncMock()
            mock_page = AsyncMock()

            mock_page.goto = AsyncMock()
            mock_page.wait_for_load_state = AsyncMock()
            mock_page.content = AsyncMock(return_value=mock_html)

            mock_context.new_page = AsyncMock(return_value=mock_page)
            mock_browser.new_context = AsyncMock(return_value=mock_context)
            mock_browser.close = AsyncMock()

            mock_playwright_instance = AsyncMock()
            mock_playwright_instance.chromium.launch = AsyncMock(return_value=mock_browser)
            mock_playwright.return_value.__aenter__.return_value = mock_playwright_instance

            # Act
            result = await extractor.extract_content(url)

            # Assert
            assert result is not None
            assert "content" in result
            assert "title" in result
            assert "word_count" in result
            assert result["word_count"] > 0
            assert result["extraction_method"] == "playwright"
            assert len(result["content"]) > 200  # Meaningful content

    @pytest.mark.asyncio
    async def test_extract_content_javascript_rendering(self):
        """Test extraction from JavaScript-rendered page."""
        from app.services.content_extractor import ContentExtractor

        # Arrange
        url = "https://example.com/spa-article"
        mock_html = """
        <html>
            <body>
                <div id="react-root">
                    <article>
                        <h1>SPA Article</h1>
                        <p>This content was rendered by JavaScript framework.</p>
                        <p>Playwright can handle dynamic content loading.</p>
                        <p>Additional paragraphs for sufficient content length.</p>
                        <p>More content to meet minimum requirements.</p>
                    </article>
                </div>
            </body>
        </html>
        """

        extractor = ContentExtractor()

        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            mock_browser = AsyncMock()
            mock_context = AsyncMock()
            mock_page = AsyncMock()

            mock_page.goto = AsyncMock()
            mock_page.wait_for_load_state = AsyncMock()
            mock_page.content = AsyncMock(return_value=mock_html)

            mock_context.new_page = AsyncMock(return_value=mock_page)
            mock_browser.new_context = AsyncMock(return_value=mock_context)
            mock_browser.close = AsyncMock()

            mock_playwright_instance = AsyncMock()
            mock_playwright_instance.chromium.launch = AsyncMock(return_value=mock_browser)
            mock_playwright.return_value.__aenter__.return_value = mock_playwright_instance

            # Act
            result = await extractor.extract_content(url)

            # Assert
            assert result is not None
            # Implementation uses domcontentloaded to avoid waiting for ads/tracking
            mock_page.wait_for_load_state.assert_called_with("domcontentloaded", timeout=10000)

    @pytest.mark.asyncio
    async def test_extract_content_timeout(self):
        """Test handling of page load timeout."""
        from app.services.content_extractor import ContentExtractor
        from playwright.async_api import TimeoutError as PlaywrightTimeout

        # Arrange
        url = "https://example.com/slow-page"

        extractor = ContentExtractor()

        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            mock_browser = AsyncMock()
            mock_context = AsyncMock()
            mock_page = AsyncMock()

            # Simulate timeout on goto
            mock_page.goto.side_effect = PlaywrightTimeout("Navigation timeout")

            mock_context.new_page = AsyncMock(return_value=mock_page)
            mock_browser.new_context = AsyncMock(return_value=mock_context)
            mock_browser.close = AsyncMock()

            mock_playwright_instance = AsyncMock()
            mock_playwright_instance.chromium.launch = AsyncMock(return_value=mock_browser)
            mock_playwright.return_value.__aenter__.return_value = mock_playwright_instance

            # Act
            result = await extractor.extract_content(url)

            # Assert
            # Should fallback to alternative extraction or return None
            assert result is None or result.get("extraction_method") == "fallback"

    @pytest.mark.asyncio
    async def test_extract_content_short_content_warning(self):
        """Test warning when extracted content is below minimum length."""
        from app.services.content_extractor import ContentExtractor

        # Arrange
        url = "https://example.com/short-article"
        mock_html = """
        <html>
            <body>
                <article>
                    <h1>Short Article</h1>
                    <p>Very short content.</p>
                </article>
            </body>
        </html>
        """

        extractor = ContentExtractor(min_content_length=200)

        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            mock_browser = AsyncMock()
            mock_context = AsyncMock()
            mock_page = AsyncMock()

            mock_page.goto = AsyncMock()
            mock_page.wait_for_load_state = AsyncMock()
            mock_page.content = AsyncMock(return_value=mock_html)

            mock_context.new_page = AsyncMock(return_value=mock_page)
            mock_browser.new_context = AsyncMock(return_value=mock_context)
            mock_browser.close = AsyncMock()

            mock_playwright_instance = AsyncMock()
            mock_playwright_instance.chromium.launch = AsyncMock(return_value=mock_browser)
            mock_playwright.return_value.__aenter__.return_value = mock_playwright_instance

            # Act
            result = await extractor.extract_content(url)

            # Assert
            assert result is not None
            assert result["word_count"] < 200  # Below minimum
            # Should still return content but may be flagged

    @pytest.mark.asyncio
    async def test_extract_content_with_ads_and_navigation(self):
        """Test extraction filters out ads and navigation elements."""
        from app.services.content_extractor import ContentExtractor

        # Arrange
        url = "https://example.com/article-with-ads"
        mock_html = """
        <html>
            <body>
                <nav>Navigation menu</nav>
                <aside class="advertisement">Ad content here</aside>
                <article>
                    <h1>Real Article Content</h1>
                    <p>This is the actual article content we want to extract.</p>
                    <p>It contains meaningful information for the podcast.</p>
                    <p>More substantial content follows in multiple paragraphs.</p>
                    <p>Additional content to meet length requirements.</p>
                </article>
                <footer>Footer content</footer>
            </body>
        </html>
        """

        extractor = ContentExtractor()

        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            mock_browser = AsyncMock()
            mock_context = AsyncMock()
            mock_page = AsyncMock()

            mock_page.goto = AsyncMock()
            mock_page.wait_for_load_state = AsyncMock()
            mock_page.content = AsyncMock(return_value=mock_html)

            mock_context.new_page = AsyncMock(return_value=mock_page)
            mock_browser.new_context = AsyncMock(return_value=mock_context)
            mock_browser.close = AsyncMock()

            mock_playwright_instance = AsyncMock()
            mock_playwright_instance.chromium.launch = AsyncMock(return_value=mock_browser)
            mock_playwright.return_value.__aenter__.return_value = mock_playwright_instance

            # Act
            result = await extractor.extract_content(url)

            # Assert
            assert result is not None
            # readability-lxml should filter out ads and nav
            assert "advertisement" not in result["content"].lower()

    @pytest.mark.asyncio
    async def test_extract_content_general_exception(self):
        """Test handling of unexpected exceptions during extraction."""
        from app.services.content_extractor import ContentExtractor

        # Arrange
        url = "https://example.com/error-page"

        extractor = ContentExtractor()

        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            # Simulate unexpected error
            mock_playwright.side_effect = Exception("Unexpected error")

            # Act
            result = await extractor.extract_content(url)

            # Assert
            assert result is None  # Should handle gracefully

    @pytest.mark.asyncio
    async def test_extract_content_custom_user_agent(self):
        """Test extraction uses custom user agent."""
        from app.services.content_extractor import ContentExtractor

        # Arrange
        url = "https://example.com/article"
        mock_html = "<html><body><p>Content</p></body></html>"

        extractor = ContentExtractor()

        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            mock_browser = AsyncMock()
            mock_context = AsyncMock()
            mock_page = AsyncMock()

            mock_page.goto = AsyncMock()
            mock_page.wait_for_load_state = AsyncMock()
            mock_page.content = AsyncMock(return_value=mock_html)

            mock_context.new_page = AsyncMock(return_value=mock_page)
            mock_browser.new_context = AsyncMock(return_value=mock_context)
            mock_browser.close = AsyncMock()

            mock_playwright_instance = AsyncMock()
            mock_playwright_instance.chromium.launch = AsyncMock(return_value=mock_browser)
            mock_playwright.return_value.__aenter__.return_value = mock_playwright_instance

            # Act
            await extractor.extract_content(url)

            # Assert
            # Verify context was created with user agent
            mock_browser.new_context.assert_called_once()
            call_kwargs = mock_browser.new_context.call_args[1]
            assert "user_agent" in call_kwargs
            assert "PodForger" in call_kwargs["user_agent"]

    @pytest.mark.asyncio
    async def test_extract_content_returns_title(self):
        """Test extraction includes article title."""
        from app.services.content_extractor import ContentExtractor

        # Arrange
        url = "https://example.com/titled-article"
        mock_html = """
        <html>
            <head><title>Page Title</title></head>
            <body>
                <article>
                    <h1>Article Headline</h1>
                    <p>Article content goes here with sufficient length.</p>
                    <p>More content to meet requirements.</p>
                    <p>Additional paragraphs for testing.</p>
                </article>
            </body>
        </html>
        """

        extractor = ContentExtractor()

        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            mock_browser = AsyncMock()
            mock_context = AsyncMock()
            mock_page = AsyncMock()

            mock_page.goto = AsyncMock()
            mock_page.wait_for_load_state = AsyncMock()
            mock_page.content = AsyncMock(return_value=mock_html)

            mock_context.new_page = AsyncMock(return_value=mock_page)
            mock_browser.new_context = AsyncMock(return_value=mock_context)
            mock_browser.close = AsyncMock()

            mock_playwright_instance = AsyncMock()
            mock_playwright_instance.chromium.launch = AsyncMock(return_value=mock_browser)
            mock_playwright.return_value.__aenter__.return_value = mock_playwright_instance

            # Act
            result = await extractor.extract_content(url)

            # Assert
            assert result is not None
            assert "title" in result
            assert len(result["title"]) > 0

    @pytest.mark.asyncio
    async def test_extract_content_word_count_calculation(self):
        """Test accurate word count calculation."""
        from app.services.content_extractor import ContentExtractor

        # Arrange
        url = "https://example.com/word-count-test"
        # Create content with known word count
        words = ["word"] * 500  # 500 words
        content_text = " ".join(words)
        mock_html = f"""
        <html>
            <body>
                <article>
                    <p>{content_text}</p>
                </article>
            </body>
        </html>
        """

        extractor = ContentExtractor()

        with patch("app.services.content_extractor.async_playwright") as mock_playwright:
            mock_browser = AsyncMock()
            mock_context = AsyncMock()
            mock_page = AsyncMock()

            mock_page.goto = AsyncMock()
            mock_page.wait_for_load_state = AsyncMock()
            mock_page.content = AsyncMock(return_value=mock_html)

            mock_context.new_page = AsyncMock(return_value=mock_page)
            mock_browser.new_context = AsyncMock(return_value=mock_context)
            mock_browser.close = AsyncMock()

            mock_playwright_instance = AsyncMock()
            mock_playwright_instance.chromium.launch = AsyncMock(return_value=mock_browser)
            mock_playwright.return_value.__aenter__.return_value = mock_playwright_instance

            # Act
            result = await extractor.extract_content(url)

            # Assert
            assert result is not None
            assert result["word_count"] >= 400  # Allow some variance from readability processing
