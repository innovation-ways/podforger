"""
Core utility functions.

F093: Contains domain extraction and other utility functions.
"""

from urllib.parse import urlparse


def extract_domain_from_url(url: str) -> str:
    """
    Extract clean domain from URL.

    Removes www. prefix and subdomain prefixes (blog., m., api., news., etc.)
    to return the base domain with TLD.

    Special handling for two-part TLDs like .co.uk, .com.au, .co.nz, etc.

    Examples:
        "https://www.mckinsey.com/path" -> "mckinsey.com"
        "https://blog.example.com/path" -> "example.com"
        "https://techcrunch.com/path" -> "techcrunch.com"
        "http://sub.domain.example.co.uk/" -> "example.co.uk"
        "https://m.example.com/article" -> "example.com"

    Args:
        url: The full URL to extract domain from

    Returns:
        Clean domain string (e.g., "example.com")
    """
    if not url:
        return url

    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()

        if not domain:
            # URL parsing failed or no netloc, return original
            return url

        # Remove port if present
        if ":" in domain:
            domain = domain.split(":")[0]

        # Remove www. prefix
        if domain.startswith("www."):
            domain = domain[4:]

        # Handle subdomains - extract base domain
        parts = domain.split(".")

        if len(parts) <= 2:
            # Already a simple domain like example.com
            return domain

        # Known two-part TLDs
        two_part_tlds = {
            "co.uk",
            "com.au",
            "co.nz",
            "com.br",
            "co.jp",
            "co.kr",
            "org.uk",
            "net.au",
            "gov.uk",
            "ac.uk",
            "edu.au",
            "org.au",
        }

        # Check if last two parts form a two-part TLD
        if len(parts) >= 3:
            potential_tld = ".".join(parts[-2:])
            if potential_tld in two_part_tlds:
                # Keep last 3 parts (domain + two-part TLD)
                domain = ".".join(parts[-3:])
            else:
                # Keep last 2 parts (domain + TLD)
                domain = ".".join(parts[-2:])

        return domain

    except Exception:
        return url  # Return original URL if parsing fails
