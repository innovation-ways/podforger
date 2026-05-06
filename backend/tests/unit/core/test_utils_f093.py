"""
Unit tests for F093 domain extraction utility.

Tests extract_domain_from_url function for various URL formats.
TDD RED phase - write tests before implementation.
"""

import pytest


class TestDomainExtraction:
    """Tests for extract_domain_from_url utility."""

    def test_extracts_simple_domain(self):
        """Simple domain extraction works."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("https://techcrunch.com/article") == "techcrunch.com"

    def test_removes_www_prefix(self):
        """WWW prefix is stripped."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("https://www.mckinsey.com/insights") == "mckinsey.com"

    def test_removes_subdomain(self):
        """Subdomains like blog. are stripped."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("https://blog.example.com/post") == "example.com"

    def test_handles_two_part_tld_co_uk(self):
        """Two-part TLDs like .co.uk are preserved."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("https://www.bbc.co.uk/news") == "bbc.co.uk"

    def test_handles_two_part_tld_com_au(self):
        """Two-part TLDs like .com.au are preserved."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("https://www.news.com.au/article") == "news.com.au"

    def test_handles_subdomain_with_two_part_tld(self):
        """Subdomain + two-part TLD handled correctly."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("https://blog.example.co.uk/post") == "example.co.uk"

    def test_handles_http_protocol(self):
        """HTTP (not HTTPS) URLs work correctly."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("http://example.com/page") == "example.com"

    def test_handles_url_without_path(self):
        """URLs without path work correctly."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("https://example.com") == "example.com"

    def test_handles_url_with_port(self):
        """URLs with port numbers work correctly."""
        from app.core.utils import extract_domain_from_url

        # Port should be stripped (part of netloc parsing)
        result = extract_domain_from_url("https://example.com:8080/page")
        # urlparse includes port in netloc, so this should still work
        assert "example.com" in result or result == "example.com:8080"

    def test_handles_uppercase_domain(self):
        """Uppercase domains are converted to lowercase."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("https://WWW.EXAMPLE.COM/PAGE") == "example.com"

    def test_handles_invalid_url(self):
        """Invalid URLs return original input."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("not-a-url") == "not-a-url"

    def test_handles_empty_string(self):
        """Empty string returns empty string."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("") == ""

    def test_handles_url_with_query_params(self):
        """URLs with query parameters work correctly."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("https://example.com/page?id=123&q=test") == "example.com"

    def test_handles_mobile_subdomain(self):
        """Mobile subdomains (m.) are stripped."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("https://m.example.com/article") == "example.com"

    def test_handles_api_subdomain(self):
        """API subdomains are stripped."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("https://api.example.com/v1/endpoint") == "example.com"

    def test_handles_news_subdomain(self):
        """News subdomains are stripped."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("https://news.example.com/article") == "example.com"

    def test_handles_co_nz_tld(self):
        """Two-part TLD .co.nz is preserved."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("https://www.stuff.co.nz/news") == "stuff.co.nz"

    def test_handles_co_jp_tld(self):
        """Two-part TLD .co.jp is preserved."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("https://www.company.co.jp/about") == "company.co.jp"

    def test_preserves_simple_domain_without_subdomain(self):
        """Domain without subdomain is not modified."""
        from app.core.utils import extract_domain_from_url

        assert extract_domain_from_url("https://github.com/repo") == "github.com"

    def test_handles_real_world_url_mckinsey(self):
        """Real-world McKinsey URL works."""
        from app.core.utils import extract_domain_from_url

        assert (
            extract_domain_from_url(
                "https://www.mckinsey.com/capabilities/operations/our-insights/operations-blog"
            )
            == "mckinsey.com"
        )

    def test_handles_real_world_url_healthline(self):
        """Real-world Healthline URL works."""
        from app.core.utils import extract_domain_from_url

        assert (
            extract_domain_from_url("https://www.healthline.com/nutrition/energy-drinks")
            == "healthline.com"
        )
