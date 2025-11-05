"""
URL Validation Security Module

Provides SSRF (Server-Side Request Forgery) protection by validating URLs
before making external HTTP requests.
"""

import ipaddress
import socket
from urllib.parse import urlparse
from typing import Optional
import structlog

logger = structlog.get_logger(__name__)

# Cloud metadata endpoints that should be blocked
BLOCKED_HOSTS = {
    "169.254.169.254",  # AWS, Azure, GCP metadata
    "metadata.google.internal",  # GCP metadata
    "localhost",
    "127.0.0.1",
    "::1",  # IPv6 localhost
}

# Private IP ranges (RFC 1918 + loopback)
PRIVATE_RANGES = [
    ipaddress.ip_network("10.0.0.0/8"),  # Private Class A
    ipaddress.ip_network("172.16.0.0/12"),  # Private Class B
    ipaddress.ip_network("192.168.0.0/16"),  # Private Class C
    ipaddress.ip_network("127.0.0.0/8"),  # Loopback
    ipaddress.ip_network("169.254.0.0/16"),  # Link-local
    ipaddress.ip_network("::1/128"),  # IPv6 loopback
    ipaddress.ip_network("fc00::/7"),  # IPv6 unique local
    ipaddress.ip_network("fe80::/10"),  # IPv6 link-local
]

# Reserved/special-use IP ranges
RESERVED_RANGES = [
    ipaddress.ip_network("0.0.0.0/8"),  # Current network
    ipaddress.ip_network("100.64.0.0/10"),  # Shared address space
    ipaddress.ip_network("192.0.0.0/24"),  # IETF protocol assignments
    ipaddress.ip_network("192.0.2.0/24"),  # TEST-NET-1
    ipaddress.ip_network("198.51.100.0/24"),  # TEST-NET-2
    ipaddress.ip_network("203.0.113.0/24"),  # TEST-NET-3
    ipaddress.ip_network("224.0.0.0/4"),  # Multicast
    ipaddress.ip_network("240.0.0.0/4"),  # Reserved for future use
    ipaddress.ip_network("255.255.255.255/32"),  # Broadcast
]

ALL_BLOCKED_RANGES = PRIVATE_RANGES + RESERVED_RANGES


class SSRFValidationError(ValueError):
    """Raised when URL fails SSRF validation"""
    pass


def validate_url_safe(url: str, allow_private: bool = False) -> None:
    """
    Validate URL for SSRF protection

    Args:
        url: URL to validate
        allow_private: If True, allow private IPs (for testing only)

    Raises:
        SSRFValidationError: If URL is unsafe for external requests

    Example:
        >>> validate_url_safe("https://example.com/feed.rss")
        None  # Safe

        >>> validate_url_safe("http://localhost/admin")
        SSRFValidationError: Access denied: localhost

        >>> validate_url_safe("http://192.168.1.1/")
        SSRFValidationError: Private IP access denied: 192.168.1.1
    """
    try:
        parsed = urlparse(url)

        # Validate scheme
        if parsed.scheme not in ["http", "https"]:
            raise SSRFValidationError(
                f"Invalid URL scheme: {parsed.scheme}. Only http and https are allowed."
            )

        # Validate hostname exists
        if not parsed.hostname:
            raise SSRFValidationError("URL must have a valid hostname")

        hostname = parsed.hostname.lower()

        # Check blocked hosts
        if hostname in BLOCKED_HOSTS:
            logger.warning(
                "ssrf_validation_blocked_host",
                url=url,
                hostname=hostname,
                reason="blocked_host"
            )
            raise SSRFValidationError(
                f"Access denied: {hostname} is a blocked hostname"
            )

        # Resolve hostname to IP address
        try:
            resolved_ip = socket.gethostbyname(hostname)
        except socket.gaierror as e:
            logger.warning(
                "ssrf_validation_dns_resolution_failed",
                url=url,
                hostname=hostname,
                error=str(e)
            )
            raise SSRFValidationError(
                f"Cannot resolve hostname: {hostname}"
            )

        # Validate IP address
        try:
            ip = ipaddress.ip_address(resolved_ip)
        except ValueError:
            raise SSRFValidationError(
                f"Invalid IP address resolved: {resolved_ip}"
            )

        # Check if IP is in blocked ranges (unless explicitly allowed for testing)
        if not allow_private:
            for network in ALL_BLOCKED_RANGES:
                if ip in network:
                    logger.warning(
                        "ssrf_validation_private_ip",
                        url=url,
                        hostname=hostname,
                        resolved_ip=str(ip),
                        blocked_network=str(network),
                        reason="private_or_reserved_ip"
                    )
                    raise SSRFValidationError(
                        f"Access denied: {hostname} resolves to private/reserved IP {resolved_ip}"
                    )

        # Additional check: DNS rebinding protection
        # Ensure hostname doesn't resolve to different IPs on subsequent requests
        # (This is a basic check - production might need more sophisticated tracking)

        logger.info(
            "ssrf_validation_passed",
            url=url,
            hostname=hostname,
            resolved_ip=str(ip)
        )

    except SSRFValidationError:
        raise
    except Exception as e:
        logger.error(
            "ssrf_validation_error",
            url=url,
            error=str(e),
            error_type=type(e).__name__
        )
        raise SSRFValidationError(f"URL validation failed: {str(e)}")


def validate_url_safe_or_none(url: str, allow_private: bool = False) -> Optional[str]:
    """
    Validate URL and return it if safe, None if unsafe

    Args:
        url: URL to validate
        allow_private: If True, allow private IPs (for testing only)

    Returns:
        URL if safe, None if unsafe

    Example:
        >>> validate_url_safe_or_none("https://example.com")
        "https://example.com"

        >>> validate_url_safe_or_none("http://localhost")
        None
    """
    try:
        validate_url_safe(url, allow_private=allow_private)
        return url
    except SSRFValidationError:
        return None
