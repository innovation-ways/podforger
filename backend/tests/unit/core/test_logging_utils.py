"""Tests for logging utilities - PII masking and sanitization.

Security Reference: Section 4.1 of claudedocs/SECURITY_AUDIT_REPORT.md
These tests verify email addresses and other PII are properly masked/removed
before logging to prevent PII exposure.

TDD: Tests written first, following project conventions.
Target coverage: 95%+
"""

import pytest

from app.core.logging_utils import mask_email, mask_pii, sanitize_log_context


class TestMaskEmail:
    """Test email masking functionality."""

    def test_mask_standard_email(self):
        """Test masking a standard email address."""
        result = mask_email("john.doe@example.com")
        assert result == "jo***@***.com"
        assert "john" not in result
        assert "doe" not in result
        assert "example" not in result

    def test_mask_short_local_part(self):
        """Test masking email with short local part (1 char)."""
        result = mask_email("a@example.com")
        assert result == "a***@***.com"
        assert "@" in result

    def test_mask_two_char_local_part(self):
        """Test masking email with 2-char local part (shows first char only)."""
        result = mask_email("ab@example.com")
        # 2-char local parts show first char only for privacy
        assert result == "a***@***.com"

    def test_mask_short_domain(self):
        """Test masking email with short domain."""
        result = mask_email("test@b.co")
        assert result == "te***@***.co"
        assert "test" not in result

    def test_mask_very_short_domain(self):
        """Test masking email with very short domain (e.g., x.io)."""
        result = mask_email("user@x.io")
        assert "@" in result
        assert "***" in result
        # Should show .io TLD
        assert result.endswith(".io") or "io" in result

    def test_mask_none_input(self):
        """Test masking None returns default mask."""
        result = mask_email(None)
        assert result == "***"

    def test_mask_empty_string(self):
        """Test masking empty string returns default mask."""
        result = mask_email("")
        assert result == "***"

    def test_mask_invalid_email_no_at(self):
        """Test masking string without @ symbol returns default mask."""
        result = mask_email("invalid-email")
        assert result == "***"

    def test_mask_org_domain(self):
        """Test masking .org domain."""
        result = mask_email("admin@nonprofit.org")
        assert result == "ad***@***.org"

    def test_mask_long_email(self):
        """Test masking a long email address."""
        result = mask_email("very.long.email.address@subdomain.example.com")
        assert result.startswith("ve***@")
        assert result.endswith(".com")
        # Ensure original address is not visible
        assert "very.long" not in result
        assert "subdomain" not in result

    def test_mask_preserves_structure(self):
        """Test that masked email maintains valid structure."""
        result = mask_email("user@domain.com")
        assert "@" in result
        parts = result.split("@")
        assert len(parts) == 2
        assert "***" in parts[0]  # Local part masked
        assert "***" in parts[1]  # Domain masked

    def test_mask_international_domain(self):
        """Test masking email with international TLD."""
        result = mask_email("user@example.co.uk")
        # Shows last 4 chars of domain (o.uk from co.uk)
        assert result == "us***@***o.uk"
        assert "user" not in result
        assert "example" not in result

    def test_mask_numeric_local_part(self):
        """Test masking email with numeric local part."""
        result = mask_email("12345@example.com")
        assert result == "12***@***.com"
        assert "345" not in result


class TestMaskPii:
    """Test PII dictionary masking functionality."""

    def test_mask_email_field(self):
        """Test masking email field in dictionary."""
        data = {"user_id": 123, "email": "test@example.com"}
        result = mask_pii(data)

        assert result["user_id"] == 123
        assert result["email"] == "te***@***.com"
        assert "test" not in result["email"]

    def test_mask_password_field(self):
        """Test masking password field in dictionary."""
        data = {"user_id": 123, "password": "secret123"}
        result = mask_pii(data)

        assert result["user_id"] == 123
        assert result["password"] == "***"
        assert "secret" not in result["password"]

    def test_mask_multiple_pii_fields(self):
        """Test masking multiple PII fields in dictionary."""
        data = {
            "user_id": 123,
            "email": "user@example.com",
            "phone": "555-123-4567",
            "password": "secret",
            "action": "login",
        }
        result = mask_pii(data)

        assert result["user_id"] == 123
        assert result["action"] == "login"
        assert result["email"] == "us***@***.com"
        assert result["phone"] == "***"
        assert result["password"] == "***"

    def test_mask_admin_email_field(self):
        """Test masking admin_email field specifically."""
        data = {"admin_id": 1, "admin_email": "admin@company.com"}
        result = mask_pii(data)

        assert result["admin_id"] == 1
        assert result["admin_email"] == "ad***@***.com"
        assert "admin@company.com" not in result["admin_email"]

    def test_mask_user_email_field(self):
        """Test masking user_email field specifically."""
        data = {"user_id": 42, "user_email": "person@domain.org"}
        result = mask_pii(data)

        assert result["user_id"] == 42
        assert result["user_email"] == "pe***@***.org"

    def test_mask_preserves_non_pii_fields(self):
        """Test that non-PII fields are not modified."""
        data = {
            "user_id": "abc-123",
            "action": "create_podcast",
            "podcast_id": 456,
            "status": "active",
        }
        result = mask_pii(data)

        assert result == data

    def test_mask_does_not_modify_original(self):
        """Test that masking creates a copy and doesn't modify original."""
        data = {"email": "original@test.com", "user_id": 1}
        result = mask_pii(data)

        assert data["email"] == "original@test.com"  # Original unchanged
        assert result["email"] != data["email"]  # Result is masked

    def test_mask_empty_dict(self):
        """Test masking empty dictionary."""
        result = mask_pii({})
        assert result == {}

    def test_mask_ssn_field(self):
        """Test masking SSN field."""
        data = {"user_id": 1, "ssn": "123-45-6789"}
        result = mask_pii(data)

        assert result["ssn"] == "***"
        assert "123" not in result["ssn"]


class TestSanitizeLogContext:
    """Test log context sanitization (GDPR-preferred approach: remove PII entirely)."""

    def test_sanitize_removes_email(self):
        """Test that email is removed from log context."""
        result = sanitize_log_context(user_id="abc123", email="test@example.com")

        assert "user_id" in result
        assert result["user_id"] == "abc123"
        assert "email" not in result

    def test_sanitize_removes_admin_email(self):
        """Test that admin_email is removed from log context."""
        result = sanitize_log_context(admin_id=1, admin_email="admin@test.com", action="login")

        assert result == {"admin_id": 1, "action": "login"}
        assert "admin_email" not in result

    def test_sanitize_removes_multiple_pii_fields(self):
        """Test that multiple PII fields are removed."""
        result = sanitize_log_context(
            user_id=123,
            email="user@test.com",
            password="secret",
            phone="555-1234",
            action="update",
        )

        assert result == {"user_id": 123, "action": "update"}
        assert "email" not in result
        assert "password" not in result
        assert "phone" not in result

    def test_sanitize_preserves_safe_fields(self):
        """Test that non-PII fields are preserved."""
        result = sanitize_log_context(
            user_id="user-123",
            task_id=456,
            action="create",
            status="success",
            duration_ms=150,
        )

        assert result == {
            "user_id": "user-123",
            "task_id": 456,
            "action": "create",
            "status": "success",
            "duration_ms": 150,
        }

    def test_sanitize_empty_input(self):
        """Test sanitizing with no arguments."""
        result = sanitize_log_context()
        assert result == {}

    def test_sanitize_only_pii_input(self):
        """Test sanitizing when all fields are PII."""
        result = sanitize_log_context(email="a@b.com", phone="123", password="secret")
        assert result == {}

    def test_sanitize_removes_user_email(self):
        """Test that user_email variant is also removed."""
        result = sanitize_log_context(user_id=1, user_email="person@test.com")

        assert result == {"user_id": 1}
        assert "user_email" not in result


class TestEdgeCases:
    """Test edge cases and unusual inputs."""

    def test_mask_email_with_plus_sign(self):
        """Test masking email with plus sign (Gmail style)."""
        result = mask_email("user+tag@example.com")
        assert result.startswith("us***")
        assert "@" in result
        assert result.endswith(".com")

    def test_mask_email_with_dots_in_local(self):
        """Test masking email with dots in local part."""
        result = mask_email("first.last@example.com")
        assert result == "fi***@***.com"

    def test_mask_email_with_subdomain(self):
        """Test masking email with subdomain."""
        result = mask_email("user@mail.example.com")
        # Should show last 4 chars which includes .com
        assert "@" in result
        assert ".com" in result

    def test_mask_pii_with_none_email(self):
        """Test mask_pii when email value is None."""
        data = {"user_id": 1, "email": None}
        result = mask_pii(data)

        assert result["user_id"] == 1
        assert result["email"] == "***"

    def test_sanitize_with_mixed_types(self):
        """Test sanitize_log_context with various value types."""
        result = sanitize_log_context(
            user_id=123,
            is_active=True,
            tags=["a", "b"],
            metadata={"key": "value"},
        )

        assert result["user_id"] == 123
        assert result["is_active"] is True
        assert result["tags"] == ["a", "b"]
        assert result["metadata"] == {"key": "value"}
