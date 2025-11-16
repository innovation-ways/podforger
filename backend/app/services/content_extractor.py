"""
Content Extractor Service.

Handles full article content extraction using Playwright and readability-lxml.
"""

from typing import Optional
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
from readability import Document
from structlog import get_logger

from app.services.security.url_validator import validate_url_safe, SSRFValidationError

logger = get_logger(__name__)


class ContentExtractor:
    """
    Full article content extraction service.

    Uses Playwright for JavaScript-rendered pages and readability-lxml
    for extracting clean article content.
    """

    def __init__(
        self,
        min_content_length: int = 200,
        target_word_count: int = 1500,
    ) -> None:
        """
        Initialize content extractor.

        Args:
            min_content_length: Minimum content length in characters
            target_word_count: Target word count for article extraction (default: 1500)
        """
        self.min_content_length = min_content_length
        self.target_word_count = target_word_count
        self.user_agent = (
            "Mozilla/5.0 (compatible; PodForger/1.0; "
            "+https://podforger.com/bot)"
        )

    async def extract_content(self, url: str) -> Optional[dict[str, any]]:
        """
        Extract full article content from URL.

        Args:
            url: Article URL to extract content from

        Returns:
            Dictionary with content, title, word_count, extraction_method
            or None if extraction fails

        Raises:
            SSRFValidationError: If URL fails security validation
        """
        # SSRF protection: validate URL before extraction
        validate_url_safe(url)

        logger.info("extracting_content", url=url)

        try:
            # Use Playwright to fetch page with JavaScript rendering
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context(
                    user_agent=self.user_agent
                )
                page = await context.new_page()

                try:
                    # Navigate to page with timeout
                    await page.goto(url, timeout=30000)

                    # Wait for dom content loaded (less strict than networkidle)
                    # This avoids waiting for ads/tracking scripts to finish
                    await page.wait_for_load_state("domcontentloaded", timeout=10000)

                    # Give a small additional wait for dynamic content
                    await page.wait_for_timeout(2000)

                    # Get page HTML
                    html = await page.content()

                except PlaywrightTimeout as e:
                    logger.warning("page_load_timeout", url=url, error=str(e))
                    await browser.close()
                    return None

                finally:
                    await browser.close()

            # Extract readable content using readability-lxml
            doc = Document(html)
            clean_html = doc.summary()
            title = doc.title()

            # Extract text from HTML
            import re
            from html import unescape

            # Remove HTML tags
            text = re.sub(r"<[^>]+>", " ", clean_html)
            # Decode HTML entities
            text = unescape(text)
            # Normalize whitespace
            text = re.sub(r"\s+", " ", text).strip()

            # Calculate word count
            word_count = len(text.split())

            # Validate word count meets target
            if word_count < self.target_word_count:
                logger.warning(
                    "content_below_target_word_count",
                    url=url,
                    word_count=word_count,
                    target_word_count=self.target_word_count,
                    shortfall=self.target_word_count - word_count,
                )

            # Validate minimum content length (log warning but still return)
            if len(text) < self.min_content_length:
                logger.warning(
                    "content_below_minimum_length",
                    url=url,
                    content_length=len(text),
                    min_content_length=self.min_content_length,
                )

            logger.info(
                "content_extracted",
                url=url,
                word_count=word_count,
                target_word_count=self.target_word_count,
                meets_target=word_count >= self.target_word_count,
                title=title
            )

            return {
                "content": text,
                "title": title,
                "word_count": word_count,
                "meets_target": word_count >= self.target_word_count,
                "extraction_method": "playwright"
            }

        except Exception as e:
            logger.error("content_extraction_failed", url=url, error=str(e))
            return None
