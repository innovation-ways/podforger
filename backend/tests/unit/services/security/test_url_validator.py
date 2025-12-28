"""
Unit tests for services/security/url_validator.py - SSRF Protection.

Tests URL validation for Server-Side Request Forgery (SSRF) protection,
including scheme validation, hostname blocking, IP range checking, and DNS resolution.

Following TDD best practices:
- Test valid URLs pass validation
- Test blocked hosts are rejected
- Test private IPs are blocked
- Test reserved IPs are blocked
- Test DNS resolution failures
- Test allow_private flag
- Target: 95%+ coverage (critical security module)
"""

import ipaddress
import socket
from unittest.mock import patch

import pytest

from app.services.security.url_validator import (
    ALL_BLOCKED_RANGES,
    BLOCKED_HOSTS,
    PRIVATE_RANGES,
    RESERVED_RANGES,
    SSRFValidationError,
    validate_url_safe,
    validate_url_safe_or_none,
)


class TestConstantsDefinition:
    """Test security constants are properly defined."""

    def test_blocked_hosts_contains_localhost(self):
        """Test BLOCKED_HOSTS includes localhost variants."""
        assert "localhost" in BLOCKED_HOSTS
        assert "127.0.0.1" in BLOCKED_HOSTS
        assert "::1" in BLOCKED_HOSTS

    def test_blocked_hosts_contains_cloud_metadata(self):
        """Test BLOCKED_HOSTS includes cloud metadata endpoints."""
        assert "169.254.169.254" in BLOCKED_HOSTS
        assert "metadata.google.internal" in BLOCKED_HOSTS

    def test_private_ranges_defined(self):
        """Test private IP ranges are defined."""
        assert len(PRIVATE_RANGES) > 0
        # Check RFC 1918 ranges
        assert any("10.0.0.0/8" in str(r) for r in PRIVATE_RANGES)
        assert any("172.16.0.0/12" in str(r) for r in PRIVATE_RANGES)
        assert any("192.168.0.0/16" in str(r) for r in PRIVATE_RANGES)

    def test_reserved_ranges_defined(self):
        """Test reserved IP ranges are defined."""
        assert len(RESERVED_RANGES) > 0
        # Check some key reserved ranges
        assert any("224.0.0.0/4" in str(r) for r in RESERVED_RANGES)  # Multicast
        assert any("0.0.0.0/8" in str(r) for r in RESERVED_RANGES)  # Current network

    def test_all_blocked_ranges_combines_both(self):
        """Test ALL_BLOCKED_RANGES combines private and reserved."""
        assert len(ALL_BLOCKED_RANGES) == len(PRIVATE_RANGES) + len(RESERVED_RANGES)


class TestSSRFValidationErrorException:
    """Test SSRFValidationError exception."""

    def test_exception_is_value_error(self):
        """Test SSRFValidationError inherits from ValueError."""
        assert issubclass(SSRFValidationError, ValueError)

    def test_exception_can_be_raised(self):
        """Test exception can be raised with message."""
        with pytest.raises(SSRFValidationError) as exc_info:
            raise SSRFValidationError("Test error message")

        assert "Test error message" in str(exc_info.value)


class TestValidURLsPass:
    """Test that valid public URLs pass validation."""

    def test_valid_https_url(self):
        """Test valid HTTPS URL passes."""
        with patch("socket.gethostbyname", return_value="93.184.216.34"):  # example.com IP
            validate_url_safe("https://example.com/path")
            # Should not raise

    def test_valid_http_url(self):
        """Test valid HTTP URL passes."""
        with patch("socket.gethostbyname", return_value="93.184.216.34"):
            validate_url_safe("http://example.com/feed.rss")
            # Should not raise

    def test_valid_url_with_port(self):
        """Test valid URL with port passes."""
        with patch("socket.gethostbyname", return_value="93.184.216.34"):
            validate_url_safe("https://example.com:8080/api")
            # Should not raise

    def test_valid_url_with_query_params(self):
        """Test valid URL with query parameters passes."""
        with patch("socket.gethostbyname", return_value="93.184.216.34"):
            validate_url_safe("https://example.com/search?q=test&page=1")
            # Should not raise

    def test_valid_url_with_fragment(self):
        """Test valid URL with fragment passes."""
        with patch("socket.gethostbyname", return_value="93.184.216.34"):
            validate_url_safe("https://example.com/page#section")
            # Should not raise

    def test_valid_subdomain_url(self):
        """Test URL with subdomain passes."""
        with patch("socket.gethostbyname", return_value="93.184.216.34"):
            validate_url_safe("https://api.example.com/v1/data")
            # Should not raise


class TestInvalidSchemes:
    """Test that invalid URL schemes are rejected."""

    def test_ftp_scheme_rejected(self):
        """Test FTP scheme is rejected."""
        with pytest.raises(SSRFValidationError) as exc_info:
            validate_url_safe("ftp://example.com/file.txt")

        assert "Invalid URL scheme" in str(exc_info.value)
        assert "ftp" in str(exc_info.value).lower()

    def test_file_scheme_rejected(self):
        """Test file:// scheme is rejected."""
        with pytest.raises(SSRFValidationError) as exc_info:
            validate_url_safe("file:///etc/passwd")

        assert "Invalid URL scheme" in str(exc_info.value)

    def test_javascript_scheme_rejected(self):
        """Test javascript: scheme is rejected."""
        with pytest.raises(SSRFValidationError) as exc_info:
            validate_url_safe("javascript:alert(1)")

        assert "Invalid URL scheme" in str(exc_info.value)

    def test_data_scheme_rejected(self):
        """Test data: scheme is rejected."""
        with pytest.raises(SSRFValidationError) as exc_info:
            validate_url_safe("data:text/plain,hello")

        assert "Invalid URL scheme" in str(exc_info.value)

    def test_gopher_scheme_rejected(self):
        """Test gopher:// scheme is rejected."""
        with pytest.raises(SSRFValidationError) as exc_info:
            validate_url_safe("gopher://example.com")

        assert "Invalid URL scheme" in str(exc_info.value)


class TestBlockedHosts:
    """Test that blocked hosts are rejected."""

    def test_localhost_blocked(self):
        """Test localhost hostname is blocked."""
        with pytest.raises(SSRFValidationError) as exc_info:
            validate_url_safe("http://localhost/admin")

        assert "blocked hostname" in str(exc_info.value).lower()
        assert "localhost" in str(exc_info.value).lower()

    def test_127_0_0_1_blocked(self):
        """Test 127.0.0.1 is blocked."""
        with pytest.raises(SSRFValidationError) as exc_info:
            validate_url_safe("http://127.0.0.1/admin")

        assert "blocked hostname" in str(exc_info.value).lower()

    def test_ipv6_localhost_blocked(self):
        """Test IPv6 localhost (::1) is blocked."""
        with pytest.raises(SSRFValidationError) as exc_info:
            validate_url_safe("http://[::1]/admin")

        assert "blocked hostname" in str(exc_info.value).lower()

    def test_aws_metadata_blocked(self):
        """Test AWS metadata endpoint is blocked."""
        with pytest.raises(SSRFValidationError) as exc_info:
            validate_url_safe("http://169.254.169.254/latest/meta-data")

        assert "blocked hostname" in str(exc_info.value).lower()

    def test_gcp_metadata_blocked(self):
        """Test GCP metadata endpoint is blocked."""
        with pytest.raises(SSRFValidationError) as exc_info:
            validate_url_safe("http://metadata.google.internal/computeMetadata")

        assert "blocked hostname" in str(exc_info.value).lower()


class TestPrivateIPBlocking:
    """Test that private IP addresses are blocked."""

    def test_private_class_a_blocked(self):
        """Test private Class A network (10.0.0.0/8) is blocked."""
        with patch("socket.gethostbyname", return_value="10.1.2.3"):
            with pytest.raises(SSRFValidationError) as exc_info:
                validate_url_safe("http://internal.company.local")

            assert "private/reserved ip" in str(exc_info.value).lower()

    def test_private_class_b_blocked(self):
        """Test private Class B network (172.16.0.0/12) is blocked."""
        with patch("socket.gethostbyname", return_value="172.16.0.1"):
            with pytest.raises(SSRFValidationError) as exc_info:
                validate_url_safe("http://server.internal")

            assert "private/reserved ip" in str(exc_info.value).lower()

    def test_private_class_c_blocked(self):
        """Test private Class C network (192.168.0.0/16) is blocked."""
        with patch("socket.gethostbyname", return_value="192.168.1.100"):
            with pytest.raises(SSRFValidationError) as exc_info:
                validate_url_safe("http://router.local")

            assert "private/reserved ip" in str(exc_info.value).lower()

    def test_loopback_range_blocked(self):
        """Test loopback range (127.0.0.0/8) is blocked."""
        with patch("socket.gethostbyname", return_value="127.0.0.100"):
            with pytest.raises(SSRFValidationError) as exc_info:
                validate_url_safe("http://loopback.test")

            assert "private/reserved ip" in str(exc_info.value).lower()

    def test_link_local_blocked(self):
        """Test link-local range (169.254.0.0/16) is blocked."""
        with patch("socket.gethostbyname", return_value="169.254.1.1"):
            with pytest.raises(SSRFValidationError) as exc_info:
                validate_url_safe("http://link-local.test")

            assert "private/reserved ip" in str(exc_info.value).lower()


class TestReservedIPBlocking:
    """Test that reserved IP addresses are blocked."""

    def test_multicast_blocked(self):
        """Test multicast range (224.0.0.0/4) is blocked."""
        with patch("socket.gethostbyname", return_value="224.0.0.1"):
            with pytest.raises(SSRFValidationError) as exc_info:
                validate_url_safe("http://multicast.test")

            assert "private/reserved ip" in str(exc_info.value).lower()

    def test_broadcast_blocked(self):
        """Test broadcast address is blocked."""
        with patch("socket.gethostbyname", return_value="255.255.255.255"):
            with pytest.raises(SSRFValidationError) as exc_info:
                validate_url_safe("http://broadcast.test")

            assert "private/reserved ip" in str(exc_info.value).lower()

    def test_test_net_blocked(self):
        """Test TEST-NET ranges are blocked."""
        with patch("socket.gethostbyname", return_value="192.0.2.1"):
            with pytest.raises(SSRFValidationError) as exc_info:
                validate_url_safe("http://testnet.test")

            assert "private/reserved ip" in str(exc_info.value).lower()


class TestDNSResolutionFailure:
    """Test handling of DNS resolution failures."""

    def test_dns_resolution_failure(self):
        """Test DNS resolution failure is caught."""
        with patch(
            "socket.gethostbyname", side_effect=socket.gaierror("Name or service not known")
        ):
            with pytest.raises(SSRFValidationError) as exc_info:
                validate_url_safe("http://nonexistent-domain-12345.com")

            assert "cannot resolve hostname" in str(exc_info.value).lower()

    def test_invalid_hostname(self):
        """Test invalid hostname format is rejected."""
        with pytest.raises(SSRFValidationError) as exc_info:
            validate_url_safe("http://")

        assert "valid hostname" in str(exc_info.value).lower()


class TestAllowPrivateFlag:
    """Test allow_private flag for testing purposes."""

    def test_private_ip_allowed_with_flag(self):
        """Test private IPs are allowed when allow_private=True."""
        with patch("socket.gethostbyname", return_value="192.168.1.1"):
            # Should not raise with allow_private=True
            validate_url_safe("http://internal.test", allow_private=True)

    def test_localhost_still_blocked_with_flag(self):
        """Test blocked hosts are still blocked even with allow_private=True."""
        with pytest.raises(SSRFValidationError):
            validate_url_safe("http://localhost/admin", allow_private=True)

    def test_metadata_still_blocked_with_flag(self):
        """Test metadata endpoints blocked even with allow_private=True."""
        with pytest.raises(SSRFValidationError):
            validate_url_safe("http://169.254.169.254/meta-data", allow_private=True)

    def test_allow_private_only_for_private_ranges(self):
        """Test allow_private only affects private/reserved IP ranges."""
        # Public IP should work with or without allow_private
        with patch("socket.gethostbyname", return_value="93.184.216.34"):
            validate_url_safe("http://example.com", allow_private=False)
            validate_url_safe("http://example.com", allow_private=True)


class TestValidateURLSafeOrNone:
    """Test validate_url_safe_or_none wrapper function."""

    def test_safe_url_returns_url(self):
        """Test safe URL is returned."""
        with patch("socket.gethostbyname", return_value="93.184.216.34"):
            url = "https://example.com/feed"
            result = validate_url_safe_or_none(url)

            assert result == url

    def test_unsafe_url_returns_none(self):
        """Test unsafe URL returns None."""
        result = validate_url_safe_or_none("http://localhost/admin")

        assert result is None

    def test_invalid_scheme_returns_none(self):
        """Test invalid scheme returns None."""
        result = validate_url_safe_or_none("ftp://example.com/file")

        assert result is None

    def test_private_ip_returns_none(self):
        """Test private IP returns None."""
        with patch("socket.gethostbyname", return_value="192.168.1.1"):
            result = validate_url_safe_or_none("http://internal.test")

            assert result is None

    def test_allow_private_flag_works(self):
        """Test allow_private flag works with wrapper."""
        with patch("socket.gethostbyname", return_value="192.168.1.1"):
            # Without allow_private - returns None
            result1 = validate_url_safe_or_none("http://internal.test", allow_private=False)
            assert result1 is None

            # With allow_private - returns URL
            result2 = validate_url_safe_or_none("http://internal.test", allow_private=True)
            assert result2 == "http://internal.test"


class TestLoggingBehavior:
    """Test logging of validation attempts."""

    def test_logs_blocked_host_attempt(self):
        """Test blocked host attempts are logged."""
        with patch("app.services.security.url_validator.logger") as mock_logger:
            with pytest.raises(SSRFValidationError):
                validate_url_safe("http://localhost/admin")

            # Should log warning
            mock_logger.warning.assert_called()
            call_args = mock_logger.warning.call_args[0]
            assert "ssrf_validation_blocked_host" in call_args

    def test_logs_private_ip_attempt(self):
        """Test private IP attempts are logged."""
        with patch("socket.gethostbyname", return_value="192.168.1.1"):
            with patch("app.services.security.url_validator.logger") as mock_logger:
                with pytest.raises(SSRFValidationError):
                    validate_url_safe("http://internal.test")

                # Should log warning
                mock_logger.warning.assert_called()
                call_args = mock_logger.warning.call_args[0]
                assert "ssrf_validation_private_ip" in call_args

    def test_logs_dns_resolution_failure(self):
        """Test DNS resolution failures are logged."""
        with patch("socket.gethostbyname", side_effect=socket.gaierror("DNS error")):
            with patch("app.services.security.url_validator.logger") as mock_logger:
                with pytest.raises(SSRFValidationError):
                    validate_url_safe("http://nonexistent.test")

                # Should log warning
                mock_logger.warning.assert_called()

    def test_logs_successful_validation(self):
        """Test successful validations are logged."""
        with patch("socket.gethostbyname", return_value="93.184.216.34"):
            with patch("app.services.security.url_validator.logger") as mock_logger:
                validate_url_safe("https://example.com")

                # Should log info
                mock_logger.info.assert_called()
                call_args = mock_logger.info.call_args[0]
                assert "ssrf_validation_passed" in call_args


class TestEdgeCases:
    """Test edge cases and unusual inputs."""

    def test_url_with_uppercase_hostname(self):
        """Test URL with uppercase hostname is normalized."""
        with patch("socket.gethostbyname", return_value="93.184.216.34"):
            # Should work (hostnames are case-insensitive)
            validate_url_safe("https://EXAMPLE.COM/path")

    def test_url_with_ipv6_address(self):
        """Test URL with IPv6 address in brackets."""
        with patch("socket.gethostbyname", return_value="::1"):
            with pytest.raises(SSRFValidationError):
                # IPv6 loopback should be blocked
                validate_url_safe("http://[::1]/admin")

    def test_url_with_username_password(self):
        """Test URL with credentials is handled."""
        with patch("socket.gethostbyname", return_value="93.184.216.34"):
            # Should still validate hostname
            validate_url_safe("https://user:pass@example.com/api")

    def test_very_long_hostname(self):
        """Test URL with very long hostname."""
        long_hostname = "a" * 253 + ".com"
        with patch("socket.gethostbyname", return_value="93.184.216.34"):
            validate_url_safe(f"https://{long_hostname}/path")

    def test_url_with_default_ports(self):
        """Test URLs with default ports."""
        with patch("socket.gethostbyname", return_value="93.184.216.34"):
            validate_url_safe("http://example.com:80/path")
            validate_url_safe("https://example.com:443/path")


class TestSecurityVectors:
    """Test various SSRF attack vectors are blocked."""

    def test_ip_address_bypass_attempt(self):
        """Test direct IP address usage for private networks."""
        with patch("socket.gethostbyname", return_value="192.168.1.1"):
            with pytest.raises(SSRFValidationError):
                validate_url_safe("http://192.168.1.1/admin")

    def test_hex_encoded_ip(self):
        """Test hex-encoded IP addresses."""
        # 0x7f000001 = 127.0.0.1
        with patch("socket.gethostbyname", return_value="127.0.0.1"):
            with pytest.raises(SSRFValidationError):
                validate_url_safe("http://0x7f000001/")

    def test_decimal_encoded_ip(self):
        """Test decimal-encoded IP (2130706433 = 127.0.0.1)."""
        with patch("socket.gethostbyname", return_value="127.0.0.1"):
            with pytest.raises(SSRFValidationError):
                validate_url_safe("http://2130706433/")

    def test_url_with_embedded_credentials_bypass(self):
        """Test URLs with credentials don't bypass hostname checks."""
        with pytest.raises(SSRFValidationError):
            validate_url_safe("http://admin:pass@localhost/api")
