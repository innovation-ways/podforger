"""
RSS Parser Service.

Handles RSS and Atom feed parsing using feedparser.
"""

from datetime import UTC, datetime
from typing import Any

import feedparser
import httpx
from structlog import get_logger

from app.services.security.url_validator import validate_url_safe

logger = get_logger(__name__)

RSS_FEED_HEADERS = {
    "User-Agent": "PodForger/1.0 (RSS Aggregator; +https://podforger.com)",
    "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
}


class RSSParser:
    """
    RSS/Atom feed parser service.

    Uses feedparser library to parse RSS and Atom feeds,
    extracting article metadata for storage.
    """

    def __init__(self, http_client: httpx.AsyncClient | None = None) -> None:
        """
        Initialize RSS parser.

        Args:
            http_client: Optional HTTP client for testing
        """
        self.http_client = http_client

    async def fetch_and_parse_feed(self, feed_url: str) -> dict[str, Any]:
        """
        Fetch RSS feed from URL and parse it.

        Args:
            feed_url: URL of the RSS/Atom feed

        Returns:
            Parsed feed dictionary with title and entries

        Raises:
            SSRFValidationError: If URL fails security validation
            Exception: If feed fetch fails or returns non-200 status
        """
        # SSRF protection: validate URL before fetching
        validate_url_safe(feed_url)

        logger.info("fetching_feed", url=feed_url)

        # Fetch feed content
        if self.http_client:
            response = await self.http_client.get(
                feed_url, headers=RSS_FEED_HEADERS, follow_redirects=True, timeout=30.0
            )
        else:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    feed_url, headers=RSS_FEED_HEADERS, follow_redirects=True, timeout=30.0
                )

        if response.status_code != 200:
            raise Exception(f"Feed fetch failed with status {response.status_code}")

        feed_xml = response.text

        # Parse the feed
        result = await self.parse_feed(feed_xml)

        logger.info("feed_fetched", url=feed_url, articles_count=len(result.get("entries", [])))

        return result

    async def parse_feed(self, feed_xml: str) -> dict[str, Any]:
        """
        Parse RSS/Atom feed XML content.

        Args:
            feed_xml: XML content of the feed

        Returns:
            Dictionary with feed metadata and parsed entries
        """
        # Parse feed using feedparser
        feed = feedparser.parse(feed_xml)

        # Extract feed metadata
        result = {
            "title": feed.feed.get("title", ""),
            "description": feed.feed.get("description", ""),
            "bozo": bool(feed.bozo),  # Flag for malformed feed (convert to bool)
            "entries": [],
        }

        # Parse each entry
        for entry in feed.entries:
            parsed_entry = self._parse_entry(entry)
            result["entries"].append(parsed_entry)

        return result

    def _parse_entry(self, entry: Any) -> dict[str, Any]:
        """
        Parse a single feed entry.

        Args:
            entry: Feedparser entry object

        Returns:
            Dictionary with article metadata
        """
        # Extract URL (handle both RSS and Atom)
        url = entry.get("link", "")
        if not url and hasattr(entry, "links") and entry.links:
            url = entry.links[0].href if entry.links else ""

        # Extract published date
        published_date = self._parse_date(entry)

        # Extract author (truncate to 200 chars to match DB column limit)
        author = ""
        if hasattr(entry, "author"):
            author = entry.author
        elif hasattr(entry, "author_detail") and entry.author_detail:
            author = entry.author_detail.get("name", "")
        if author and len(author) > 200:
            author = author[:200]

        # Extract summary/description
        summary = ""
        if hasattr(entry, "summary"):
            summary = entry.summary
        elif hasattr(entry, "description"):
            summary = entry.description

        return {
            "title": entry.get("title", ""),
            "url": url,
            "summary": summary,
            "author": author,
            "published_date": published_date,
        }

    def _parse_date(self, entry: Any) -> datetime:
        """
        Parse published date from entry.

        Args:
            entry: Feedparser entry object

        Returns:
            Parsed datetime or current time if parsing fails
        """
        # Try published_parsed first (struct_time format)
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            try:
                import time

                timestamp = time.mktime(entry.published_parsed)
                return datetime.fromtimestamp(timestamp, tz=UTC)
            except (ValueError, TypeError):
                pass

        # Try updated_parsed
        if hasattr(entry, "updated_parsed") and entry.updated_parsed:
            try:
                import time

                timestamp = time.mktime(entry.updated_parsed)
                return datetime.fromtimestamp(timestamp, tz=UTC)
            except (ValueError, TypeError):
                pass

        # Default to current time
        return datetime.now(UTC)
