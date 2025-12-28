"""
Integration tests for RSSParser.

Tests RSS and Atom feed parsing with mocked HTTP requests.
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import patch, AsyncMock, MagicMock

import httpx

from app.services.rss_parser import RSSParser

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestRSSParser:
    """Tests for RSSParser."""

    @pytest.fixture
    def parser(self) -> RSSParser:
        """Create RSSParser instance."""
        return RSSParser()

    @pytest.fixture
    def parser_with_client(self) -> tuple[RSSParser, AsyncMock]:
        """Create RSSParser with mock HTTP client."""
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        parser = RSSParser(http_client=mock_client)
        return parser, mock_client

    @pytest.fixture
    def sample_rss_feed(self) -> str:
        """Create sample RSS 2.0 feed."""
        return """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0">
            <channel>
                <title>Tech News Feed</title>
                <description>Latest technology news</description>
                <item>
                    <title>First Article Title</title>
                    <link>https://example.com/article1</link>
                    <description>Summary of the first article</description>
                    <author>john@example.com</author>
                    <pubDate>Mon, 15 Jan 2025 10:00:00 GMT</pubDate>
                </item>
                <item>
                    <title>Second Article Title</title>
                    <link>https://example.com/article2</link>
                    <description>Summary of the second article</description>
                    <author>jane@example.com</author>
                    <pubDate>Sun, 14 Jan 2025 09:00:00 GMT</pubDate>
                </item>
            </channel>
        </rss>
        """

    @pytest.fixture
    def sample_atom_feed(self) -> str:
        """Create sample Atom feed."""
        return """<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom">
            <title>Atom Feed Title</title>
            <subtitle>Atom feed description</subtitle>
            <entry>
                <title>Atom Entry Title</title>
                <link href="https://example.com/atom-article"/>
                <summary>Summary of the atom entry</summary>
                <author><name>Atom Author</name></author>
                <updated>2025-01-15T10:00:00Z</updated>
            </entry>
        </feed>
        """

    @pytest.fixture
    def malformed_feed(self) -> str:
        """Create malformed feed."""
        return """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0">
            <channel>
                <title>Malformed Feed
                <item>
                    <title>Missing closing tags
        """

    # =========================================================================
    # fetch_and_parse_feed Tests
    # =========================================================================

    async def test_fetch_and_parse_feed_success(
        self, parser_with_client: tuple[RSSParser, AsyncMock], sample_rss_feed: str
    ):
        """Test successful feed fetch and parse."""
        parser, mock_client = parser_with_client

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = sample_rss_feed
        mock_client.get.return_value = mock_response

        with patch("app.services.rss_parser.validate_url_safe"):
            result = await parser.fetch_and_parse_feed("https://example.com/feed.xml")

        assert result["title"] == "Tech News Feed"
        assert len(result["entries"]) == 2
        mock_client.get.assert_called_once()

    async def test_fetch_and_parse_feed_validates_url(self, parser: RSSParser):
        """Test that URL is validated for SSRF protection."""
        with patch("app.services.rss_parser.validate_url_safe") as mock_validate:
            from app.services.security.url_validator import SSRFValidationError

            mock_validate.side_effect = SSRFValidationError("Invalid URL")

            with pytest.raises(SSRFValidationError):
                await parser.fetch_and_parse_feed("http://localhost:8000/internal")

    async def test_fetch_and_parse_feed_non_200_status(
        self, parser_with_client: tuple[RSSParser, AsyncMock]
    ):
        """Test handling of non-200 HTTP status."""
        parser, mock_client = parser_with_client

        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_client.get.return_value = mock_response

        with patch("app.services.rss_parser.validate_url_safe"):
            with pytest.raises(Exception, match="status 404"):
                await parser.fetch_and_parse_feed("https://example.com/missing.xml")

    async def test_fetch_and_parse_feed_without_client(
        self, parser: RSSParser, sample_rss_feed: str
    ):
        """Test fetch creates client if none provided."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = sample_rss_feed

        with patch("app.services.rss_parser.validate_url_safe"):
            with patch("httpx.AsyncClient") as mock_client_class:
                mock_client = AsyncMock()
                mock_client.get.return_value = mock_response
                mock_client.__aenter__ = AsyncMock(return_value=mock_client)
                mock_client.__aexit__ = AsyncMock()
                mock_client_class.return_value = mock_client

                result = await parser.fetch_and_parse_feed("https://example.com/feed.xml")

        assert result["title"] == "Tech News Feed"

    # =========================================================================
    # parse_feed Tests
    # =========================================================================

    async def test_parse_feed_rss(self, parser: RSSParser, sample_rss_feed: str):
        """Test parsing RSS 2.0 feed."""
        result = await parser.parse_feed(sample_rss_feed)

        assert result["title"] == "Tech News Feed"
        assert result["description"] == "Latest technology news"
        assert result["bozo"] is False  # Valid feed
        assert len(result["entries"]) == 2

        # Check first entry
        entry = result["entries"][0]
        assert entry["title"] == "First Article Title"
        assert entry["url"] == "https://example.com/article1"
        assert entry["summary"] == "Summary of the first article"
        assert entry["author"] == "john@example.com"

    async def test_parse_feed_atom(self, parser: RSSParser, sample_atom_feed: str):
        """Test parsing Atom feed."""
        result = await parser.parse_feed(sample_atom_feed)

        assert result["title"] == "Atom Feed Title"
        assert len(result["entries"]) == 1

        entry = result["entries"][0]
        assert entry["title"] == "Atom Entry Title"
        assert entry["url"] == "https://example.com/atom-article"
        assert "Summary of the atom entry" in entry["summary"]
        assert entry["author"] == "Atom Author"

    async def test_parse_feed_malformed(self, parser: RSSParser, malformed_feed: str):
        """Test parsing malformed feed sets bozo flag."""
        result = await parser.parse_feed(malformed_feed)

        # Feedparser sets bozo=True for malformed feeds
        assert result["bozo"] is True
        # Should still return structure (may have partial data)
        assert "entries" in result

    async def test_parse_feed_empty_entries(self, parser: RSSParser):
        """Test parsing feed with no entries."""
        empty_feed = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0">
            <channel>
                <title>Empty Feed</title>
                <description>No articles</description>
            </channel>
        </rss>
        """

        result = await parser.parse_feed(empty_feed)

        assert result["title"] == "Empty Feed"
        assert len(result["entries"]) == 0

    # =========================================================================
    # _parse_entry Tests
    # =========================================================================

    async def test_parse_entry_extracts_all_fields(self, parser: RSSParser, sample_rss_feed: str):
        """Test entry parsing extracts all expected fields."""
        result = await parser.parse_feed(sample_rss_feed)
        entry = result["entries"][0]

        assert "title" in entry
        assert "url" in entry
        assert "summary" in entry
        assert "author" in entry
        assert "published_date" in entry

    async def test_parse_entry_missing_optional_fields(self, parser: RSSParser):
        """Test entry parsing handles missing optional fields."""
        minimal_feed = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0">
            <channel>
                <title>Minimal Feed</title>
                <item>
                    <title>Minimal Entry</title>
                    <link>https://example.com/minimal</link>
                </item>
            </channel>
        </rss>
        """

        result = await parser.parse_feed(minimal_feed)
        entry = result["entries"][0]

        assert entry["title"] == "Minimal Entry"
        assert entry["url"] == "https://example.com/minimal"
        # Missing fields should have default values
        assert entry["author"] == ""
        assert entry["summary"] == ""

    # =========================================================================
    # _parse_date Tests
    # =========================================================================

    async def test_parse_date_rfc822(self, parser: RSSParser, sample_rss_feed: str):
        """Test parsing RFC 822 date format (RSS)."""
        result = await parser.parse_feed(sample_rss_feed)
        entry = result["entries"][0]

        published_date = entry["published_date"]
        assert isinstance(published_date, datetime)
        # Should be January 15, 2025
        assert published_date.year == 2025
        assert published_date.month == 1
        assert published_date.day == 15

    async def test_parse_date_iso8601(self, parser: RSSParser, sample_atom_feed: str):
        """Test parsing ISO 8601 date format (Atom)."""
        result = await parser.parse_feed(sample_atom_feed)
        entry = result["entries"][0]

        published_date = entry["published_date"]
        assert isinstance(published_date, datetime)
        assert published_date.year == 2025

    async def test_parse_date_missing_uses_current(self, parser: RSSParser):
        """Test that missing date defaults to current time."""
        feed_no_date = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0">
            <channel>
                <title>No Date Feed</title>
                <item>
                    <title>No Date Entry</title>
                    <link>https://example.com/nodate</link>
                </item>
            </channel>
        </rss>
        """

        result = await parser.parse_feed(feed_no_date)
        entry = result["entries"][0]

        published_date = entry["published_date"]
        assert isinstance(published_date, datetime)
        # Should be close to current time
        assert (datetime.now(timezone.utc) - published_date).total_seconds() < 60

    # =========================================================================
    # Integration Scenarios
    # =========================================================================

    async def test_parse_real_world_rss_structure(self, parser: RSSParser):
        """Test parsing a more realistic RSS structure."""
        realistic_feed = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/">
            <channel>
                <title>Technology Weekly</title>
                <link>https://techweekly.com</link>
                <description>Your weekly dose of tech news</description>
                <language>en-us</language>
                <lastBuildDate>Mon, 15 Jan 2025 12:00:00 GMT</lastBuildDate>
                <item>
                    <title>AI Advances in 2025</title>
                    <link>https://techweekly.com/ai-2025</link>
                    <description><![CDATA[<p>Exciting developments in artificial intelligence...</p>]]></description>
                    <author>tech@example.com (Tech Editor)</author>
                    <pubDate>Mon, 15 Jan 2025 10:00:00 GMT</pubDate>
                    <guid isPermaLink="true">https://techweekly.com/ai-2025</guid>
                    <category>AI</category>
                    <category>Technology</category>
                </item>
            </channel>
        </rss>
        """

        result = await parser.parse_feed(realistic_feed)

        assert result["title"] == "Technology Weekly"
        assert len(result["entries"]) == 1

        entry = result["entries"][0]
        assert entry["title"] == "AI Advances in 2025"
        assert "techweekly.com" in entry["url"]

    async def test_parse_multiple_link_formats(self, parser: RSSParser):
        """Test parsing entries with different link formats."""
        multi_link_feed = """<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom">
            <title>Multi Link Feed</title>
            <entry>
                <title>Entry with multiple links</title>
                <link href="https://example.com/article" rel="alternate" type="text/html"/>
                <link href="https://example.com/article.json" rel="alternate" type="application/json"/>
                <summary>Test entry</summary>
            </entry>
        </feed>
        """

        result = await parser.parse_feed(multi_link_feed)
        entry = result["entries"][0]

        # Should get the first/primary link
        assert "example.com" in entry["url"]
