"""
Unit tests for Brevo webhook signature verification.

Tests for the POST /api/v1/webhooks/brevo endpoint security.
Validates HMAC-SHA256 signature verification and error handling.

Usage:
    pytest backend/tests/unit/api/test_brevo_webhook_security.py -v
"""

import hashlib
import hmac
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException, Request

from app.api.v1.webhooks import handle_brevo_webhook, verify_brevo_signature


class TestVerifyBrevoSignature:
    """Test the verify_brevo_signature function."""

    def test_valid_signature_passes(self):
        """Should return True for valid HMAC-SHA256 signature."""
        secret = "test-webhook-secret"
        payload = b'{"event": "delivered", "email": "test@example.com"}'

        # Generate valid signature
        expected_signature = hmac.new(
            secret.encode("utf-8"),
            payload,
            hashlib.sha256,
        ).hexdigest()

        result = verify_brevo_signature(payload, expected_signature, secret)

        assert result is True

    def test_invalid_signature_fails(self):
        """Should return False for invalid signature."""
        secret = "test-webhook-secret"
        payload = b'{"event": "delivered", "email": "test@example.com"}'
        invalid_signature = "invalid-signature-value"

        result = verify_brevo_signature(payload, invalid_signature, secret)

        assert result is False

    def test_tampered_payload_fails(self):
        """Should return False if payload was tampered with after signing."""
        secret = "test-webhook-secret"
        original_payload = b'{"event": "delivered", "email": "test@example.com"}'
        tampered_payload = b'{"event": "delivered", "email": "attacker@evil.com"}'

        # Sign original payload
        signature = hmac.new(
            secret.encode("utf-8"),
            original_payload,
            hashlib.sha256,
        ).hexdigest()

        # Try to verify with tampered payload
        result = verify_brevo_signature(tampered_payload, signature, secret)

        assert result is False

    def test_empty_secret_skips_verification(self):
        """Should return True (skip verification) when secret is empty (dev mode)."""
        payload = b'{"event": "delivered"}'
        signature = "any-signature"

        result = verify_brevo_signature(payload, signature, secret="")

        assert result is True

    def test_none_like_empty_secret_skips_verification(self):
        """Should return True when secret is falsy (development mode)."""
        payload = b'{"event": "delivered"}'
        signature = "any-signature"

        # Empty string should skip verification
        result = verify_brevo_signature(payload, signature, secret="")
        assert result is True

    def test_missing_signature_with_secret_fails(self):
        """Should return False when signature is missing but secret is configured."""
        secret = "test-webhook-secret"
        payload = b'{"event": "delivered"}'

        result = verify_brevo_signature(payload, signature="", secret=secret)

        assert result is False

    def test_missing_signature_without_secret_passes(self):
        """Should return True when both signature and secret are empty (dev mode)."""
        payload = b'{"event": "delivered"}'

        result = verify_brevo_signature(payload, signature="", secret="")

        assert result is True

    def test_different_secrets_fail(self):
        """Should return False when signature was created with different secret."""
        secret1 = "secret-one"
        secret2 = "secret-two"
        payload = b'{"event": "delivered"}'

        # Sign with secret1
        signature = hmac.new(
            secret1.encode("utf-8"),
            payload,
            hashlib.sha256,
        ).hexdigest()

        # Verify with secret2
        result = verify_brevo_signature(payload, signature, secret2)

        assert result is False

    def test_signature_case_sensitivity(self):
        """Should handle signature case correctly (hex is lowercase)."""
        secret = "test-secret"
        payload = b'{"event": "test"}'

        # Generate correct signature (lowercase hex)
        signature = hmac.new(
            secret.encode("utf-8"),
            payload,
            hashlib.sha256,
        ).hexdigest()

        # Lowercase should pass
        assert verify_brevo_signature(payload, signature.lower(), secret) is True

        # Uppercase should fail (HMAC compare_digest is case-sensitive)
        assert verify_brevo_signature(payload, signature.upper(), secret) is False

    def test_binary_payload_handling(self):
        """Should correctly handle binary payload data."""
        secret = "test-secret"
        payload = bytes([0x00, 0x01, 0x02, 0xFF, 0xFE])

        signature = hmac.new(
            secret.encode("utf-8"),
            payload,
            hashlib.sha256,
        ).hexdigest()

        result = verify_brevo_signature(payload, signature, secret)

        assert result is True


class TestBrevoWebhookEndpoint:
    """Integration tests for the Brevo webhook endpoint."""

    @pytest.fixture
    def mock_settings(self):
        """Create mock settings with webhook secret."""
        return MagicMock(BREVO_WEBHOOK_SECRET="test-secret-key")

    @pytest.fixture
    def valid_webhook_payload(self):
        """Create a valid Brevo webhook payload."""
        return {"event": "delivered", "email": "user@example.com", "message-id": "abc123"}

    @pytest.fixture
    def generate_signature(self):
        """Helper to generate valid signatures."""

        def _generate(payload: bytes, secret: str) -> str:
            return hmac.new(
                secret.encode("utf-8"),
                payload,
                hashlib.sha256,
            ).hexdigest()

        return _generate

    @pytest.mark.asyncio
    async def test_valid_signature_returns_200(
        self, mock_settings, valid_webhook_payload, generate_signature
    ):
        """Should return 200 for valid webhook with correct signature."""
        payload_bytes = json.dumps(valid_webhook_payload).encode("utf-8")
        signature = generate_signature(payload_bytes, mock_settings.BREVO_WEBHOOK_SECRET)

        # Create mock request
        mock_request = AsyncMock(spec=Request)
        mock_request.body = AsyncMock(return_value=payload_bytes)
        mock_request.headers = {"X-Brevo-Signature": signature}

        # Create mock db session
        mock_db = AsyncMock()

        with (
            patch("app.api.v1.webhooks.settings", mock_settings),
            patch("app.api.v1.webhooks.BrevoEmailService") as mock_service_class,
        ):
            mock_service = AsyncMock()
            mock_service_class.return_value = mock_service
            mock_service.handle_webhook = AsyncMock()

            response = await handle_brevo_webhook(mock_request, mock_db)

            assert response.status_code == 200
            mock_service.handle_webhook.assert_called_once()

    @pytest.mark.asyncio
    async def test_invalid_signature_returns_401(
        self, mock_settings, valid_webhook_payload
    ):
        """Should return 401 for invalid signature."""
        payload_bytes = json.dumps(valid_webhook_payload).encode("utf-8")

        mock_request = AsyncMock(spec=Request)
        mock_request.body = AsyncMock(return_value=payload_bytes)
        mock_request.headers = {"X-Brevo-Signature": "invalid-signature"}

        mock_db = AsyncMock()

        with patch("app.api.v1.webhooks.settings", mock_settings):
            with pytest.raises(HTTPException) as exc_info:
                await handle_brevo_webhook(mock_request, mock_db)

            assert exc_info.value.status_code == 401
            assert "Invalid webhook signature" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_missing_signature_returns_401_with_secret(
        self, mock_settings, valid_webhook_payload
    ):
        """Should return 401 when signature header is missing but secret is configured."""
        payload_bytes = json.dumps(valid_webhook_payload).encode("utf-8")

        mock_request = AsyncMock(spec=Request)
        mock_request.body = AsyncMock(return_value=payload_bytes)
        mock_request.headers = {}  # No signature header

        mock_db = AsyncMock()

        with patch("app.api.v1.webhooks.settings", mock_settings):
            with pytest.raises(HTTPException) as exc_info:
                await handle_brevo_webhook(mock_request, mock_db)

            assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_no_secret_skips_verification(self, valid_webhook_payload):
        """Should skip verification when no secret is configured (dev mode)."""
        mock_settings_no_secret = MagicMock(BREVO_WEBHOOK_SECRET="")
        payload_bytes = json.dumps(valid_webhook_payload).encode("utf-8")

        mock_request = AsyncMock(spec=Request)
        mock_request.body = AsyncMock(return_value=payload_bytes)
        mock_request.headers = {}  # No signature, but should still work

        mock_db = AsyncMock()

        with (
            patch("app.api.v1.webhooks.settings", mock_settings_no_secret),
            patch("app.api.v1.webhooks.BrevoEmailService") as mock_service_class,
        ):
            mock_service = AsyncMock()
            mock_service_class.return_value = mock_service
            mock_service.handle_webhook = AsyncMock()

            response = await handle_brevo_webhook(mock_request, mock_db)

            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_invalid_json_returns_400(self, mock_settings):
        """Should return 400 for invalid JSON payload after signature verification."""
        # Invalid JSON but create valid signature for it
        invalid_json = b"not valid json {"
        signature = hmac.new(
            mock_settings.BREVO_WEBHOOK_SECRET.encode("utf-8"),
            invalid_json,
            hashlib.sha256,
        ).hexdigest()

        mock_request = AsyncMock(spec=Request)
        mock_request.body = AsyncMock(return_value=invalid_json)
        mock_request.headers = {"X-Brevo-Signature": signature}

        mock_db = AsyncMock()

        with patch("app.api.v1.webhooks.settings", mock_settings):
            with pytest.raises(HTTPException) as exc_info:
                await handle_brevo_webhook(mock_request, mock_db)

            assert exc_info.value.status_code == 400
            assert "Invalid JSON payload" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_processing_error_returns_200(
        self, mock_settings, valid_webhook_payload, generate_signature
    ):
        """Should return 200 even on processing errors to prevent webhook retries."""
        payload_bytes = json.dumps(valid_webhook_payload).encode("utf-8")
        signature = generate_signature(payload_bytes, mock_settings.BREVO_WEBHOOK_SECRET)

        mock_request = AsyncMock(spec=Request)
        mock_request.body = AsyncMock(return_value=payload_bytes)
        mock_request.headers = {"X-Brevo-Signature": signature}

        mock_db = AsyncMock()

        with (
            patch("app.api.v1.webhooks.settings", mock_settings),
            patch("app.api.v1.webhooks.BrevoEmailService") as mock_service_class,
        ):
            mock_service = AsyncMock()
            mock_service_class.return_value = mock_service
            # Simulate processing error
            mock_service.handle_webhook = AsyncMock(side_effect=Exception("Processing failed"))

            response = await handle_brevo_webhook(mock_request, mock_db)

            # Should still return 200 to prevent retries
            assert response.status_code == 200


class TestTimingAttackResistance:
    """Tests to verify timing attack resistance."""

    def test_uses_constant_time_comparison(self):
        """Verify that hmac.compare_digest is used for constant-time comparison."""
        import inspect

        source = inspect.getsource(verify_brevo_signature)

        # Verify the function uses hmac.compare_digest
        assert "compare_digest" in source, (
            "verify_brevo_signature should use hmac.compare_digest "
            "for constant-time comparison to prevent timing attacks"
        )

    def test_does_not_use_equality_operator(self):
        """Verify that simple == is not used for signature comparison."""
        import inspect

        source = inspect.getsource(verify_brevo_signature)

        # Check that the return statement uses compare_digest, not ==
        # Look for patterns like "signature == expected" or "expected == signature"
        lines = source.split("\n")
        for line in lines:
            if "return" in line and "==" in line:
                # Allow == for checking empty strings
                if "secret" in line or "signature" in line:
                    if "compare_digest" not in line:
                        pytest.fail(
                            f"Found potential timing vulnerability: {line.strip()}. "
                            "Use hmac.compare_digest instead of == for signature comparison."
                        )
