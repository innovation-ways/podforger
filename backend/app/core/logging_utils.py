"""Logging utilities for PII protection.

This module provides utilities for safely logging data that may contain
personally identifiable information (PII). The primary use case is masking
email addresses and other sensitive data before logging.

Security Reference: Section 4.1 of claudedocs/SECURITY_AUDIT_REPORT.md
"""

from __future__ import annotations


def mask_email(email: str | None) -> str:
    """
    Mask an email address for safe logging.

    Shows first 2 characters of local part and last 4 characters of domain
    (typically the TLD like .com), with middle sections replaced by ***.

    Args:
        email: Email address to mask, or None

    Returns:
        Masked email string, or "***" if input is invalid

    Examples:
        >>> mask_email("john.doe@example.com")
        'jo***@***.com'
        >>> mask_email("a@b.co")
        'a***@***.co'
        >>> mask_email("ab@x.org")
        'ab***@***.org'
        >>> mask_email(None)
        '***'
        >>> mask_email("invalid")
        '***'
    """
    if not email or "@" not in email:
        return "***"

    try:
        local, domain = email.rsplit("@", 1)
    except ValueError:
        return "***"

    # Mask local part: show first 2 chars (or 1 if short)
    if len(local) > 2:
        masked_local = local[:2] + "***"
    elif len(local) >= 1:
        masked_local = local[0] + "***"
    else:
        masked_local = "***"

    # Mask domain: show last 4 chars (usually includes .com, .org, etc.)
    if len(domain) > 4:
        masked_domain = "***" + domain[-4:]
    else:
        # For short domains like b.co, just show the TLD part
        if "." in domain:
            tld = domain.split(".")[-1]
            masked_domain = "***." + tld
        else:
            masked_domain = "***"

    return f"{masked_local}@{masked_domain}"


def mask_pii(data: dict) -> dict:
    """
    Mask PII fields in a dictionary for safe logging.

    Creates a copy of the input dictionary with sensitive fields masked.
    Currently handles: email, phone, ssn, password.

    Args:
        data: Dictionary potentially containing PII fields

    Returns:
        Copy of dictionary with PII fields masked

    Examples:
        >>> mask_pii({"user_id": 123, "email": "test@example.com"})
        {'user_id': 123, 'email': 'te***@***.com'}
        >>> mask_pii({"password": "secret123"})
        {'password': '***'}
    """
    pii_fields = {"email", "phone", "ssn", "password", "admin_email", "user_email"}
    masked = data.copy()

    for key in pii_fields:
        if key in masked:
            if "email" in key.lower():
                masked[key] = mask_email(masked[key])
            else:
                masked[key] = "***"

    return masked


def sanitize_log_context(**kwargs: object) -> dict:
    """
    Sanitize keyword arguments for logging by removing PII.

    This is a convenience function for use with structlog. Instead of
    including email addresses in logs, this function removes them entirely.

    GDPR-preferred approach: Don't log PII at all. User IDs are sufficient
    for debugging and can be used to look up user details when needed.

    Args:
        **kwargs: Log context keyword arguments

    Returns:
        Dictionary with PII fields removed

    Examples:
        >>> sanitize_log_context(user_id="abc123", email="test@example.com")
        {'user_id': 'abc123'}
        >>> sanitize_log_context(admin_id=1, admin_email="admin@test.com", action="login")
        {'admin_id': 1, 'action': 'login'}
    """
    pii_fields = {"email", "phone", "ssn", "password", "admin_email", "user_email"}
    return {k: v for k, v in kwargs.items() if k not in pii_fields}
