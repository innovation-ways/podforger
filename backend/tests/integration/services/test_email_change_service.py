"""
Integration tests for EmailChangeService.

Tests email change request, verification, and cancellation flows.
"""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException

from app.models.user import User
from app.models.email_change_request import EmailChangeRequest
from app.services.email_change_service import EmailChangeService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


@pytest.fixture
async def email_service(session):
    """Create EmailChangeService with mocked email service."""
    with patch(
        'app.services.email_change_service.BrevoEmailService'
    ) as MockBrevo:
        mock_brevo = AsyncMock()
        mock_brevo.send_email_change_verification = AsyncMock()
        mock_brevo.send_email_change_notification = AsyncMock()
        MockBrevo.return_value = mock_brevo

        service = EmailChangeService(session)
        service.email_service = mock_brevo
        yield service


class TestValidateEmailFormat:
    """Tests for _validate_email_format method."""

    async def test_valid_email_format(self, session):
        """Test valid email formats."""
        service = EmailChangeService(session)

        valid_emails = [
            "user@example.com",
            "user.name@example.com",
            "user+tag@example.com",
            "user@subdomain.example.com",
        ]

        for email in valid_emails:
            assert service._validate_email_format(email) is True

    async def test_invalid_email_format(self, session):
        """Test invalid email formats."""
        service = EmailChangeService(session)

        invalid_emails = [
            "invalid",
            "invalid@",
            "@example.com",
            "user@.com",
            "user@example",
        ]

        for email in invalid_emails:
            assert service._validate_email_format(email) is False


class TestRequestEmailChange:
    """Tests for request_email_change method."""

    async def test_request_email_change_success(
        self, session, test_user, email_service
    ):
        """Test successful email change request."""
        new_email = "newemail@example.com"

        request = await email_service.request_email_change(
            user=test_user,
            new_email=new_email
        )

        assert request.user_id == test_user.user_id
        assert request.old_email == test_user.email
        assert request.new_email == new_email
        assert request.status == "pending"
        assert request.verification_token is not None
        assert request.cancellation_token is not None
        assert request.expires_at > datetime.now(timezone.utc)

    async def test_request_email_change_invalid_format(
        self, session, test_user, email_service
    ):
        """Test request with invalid email format."""
        with pytest.raises(HTTPException) as exc_info:
            await email_service.request_email_change(
                user=test_user,
                new_email="invalid-email"
            )

        assert exc_info.value.status_code == 400
        assert "Invalid email format" in exc_info.value.detail

    async def test_request_email_change_same_email(
        self, session, test_user, email_service
    ):
        """Test request with same email as current."""
        with pytest.raises(HTTPException) as exc_info:
            await email_service.request_email_change(
                user=test_user,
                new_email=test_user.email
            )

        assert exc_info.value.status_code == 400
        assert "different from current" in exc_info.value.detail

    async def test_request_email_change_email_exists(
        self, session, test_user, other_user, email_service
    ):
        """Test request with email that already exists."""
        with pytest.raises(HTTPException) as exc_info:
            await email_service.request_email_change(
                user=test_user,
                new_email=other_user.email
            )

        assert exc_info.value.status_code == 400
        assert "already in use" in exc_info.value.detail

    async def test_request_email_change_cancels_pending(
        self, session, test_user, email_service
    ):
        """Test that new request cancels pending requests."""
        # First request
        first_request = await email_service.request_email_change(
            user=test_user,
            new_email="first@example.com"
        )

        # Second request
        second_request = await email_service.request_email_change(
            user=test_user,
            new_email="second@example.com"
        )

        # Refresh first request
        await session.refresh(first_request)

        assert first_request.status == "expired"
        assert second_request.status == "pending"

    async def test_request_email_change_sets_unverified(
        self, session, test_user, email_service
    ):
        """Test that request sets user as unverified."""
        test_user.is_verified = True
        await session.commit()

        await email_service.request_email_change(
            user=test_user,
            new_email="newemail@example.com"
        )

        await session.refresh(test_user)
        assert test_user.is_verified is False


class TestVerifyEmailChange:
    """Tests for verify_email_change method."""

    async def test_verify_email_change_success(
        self, session, test_user, email_service
    ):
        """Test successful email verification."""
        new_email = "verified@example.com"

        # Create request
        request = await email_service.request_email_change(
            user=test_user,
            new_email=new_email
        )

        # Verify
        updated_user = await email_service.verify_email_change(
            token=request.verification_token
        )

        assert updated_user.email == new_email
        assert updated_user.is_verified is True

    async def test_verify_email_change_invalid_token(
        self, session, email_service
    ):
        """Test verification with invalid token."""
        with pytest.raises(HTTPException) as exc_info:
            await email_service.verify_email_change(
                token="invalid-token"
            )

        assert exc_info.value.status_code == 404
        assert "Invalid verification token" in exc_info.value.detail

    async def test_verify_email_change_already_verified(
        self, session, test_user, email_service
    ):
        """Test verification of already verified request."""
        new_email = "verified@example.com"

        request = await email_service.request_email_change(
            user=test_user,
            new_email=new_email
        )

        # First verification
        await email_service.verify_email_change(token=request.verification_token)

        # Second verification should fail
        with pytest.raises(HTTPException) as exc_info:
            await email_service.verify_email_change(
                token=request.verification_token
            )

        assert exc_info.value.status_code == 400
        assert "verified" in exc_info.value.detail

    async def test_verify_email_change_expired_token(
        self, session, test_user, email_service
    ):
        """Test verification with expired token."""
        new_email = "expired@example.com"

        request = await email_service.request_email_change(
            user=test_user,
            new_email=new_email
        )

        # Manually expire the token
        request.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
        await session.commit()

        with pytest.raises(HTTPException) as exc_info:
            await email_service.verify_email_change(
                token=request.verification_token
            )

        assert exc_info.value.status_code == 400
        assert "expired" in exc_info.value.detail


class TestCancelEmailChange:
    """Tests for cancel_email_change method."""

    async def test_cancel_email_change_success(
        self, session, test_user, email_service
    ):
        """Test successful email change cancellation."""
        # Ensure user is committed before service operations
        await session.commit()

        request = await email_service.request_email_change(
            user=test_user,
            new_email="tobecancelled@example.com"
        )

        # Refresh user to ensure session state is synchronized
        await session.refresh(test_user)

        result = await email_service.cancel_email_change(
            token=request.cancellation_token
        )

        assert result is True

        await session.refresh(request)
        assert request.status == "cancelled"

    async def test_cancel_email_change_invalid_token(
        self, session, email_service
    ):
        """Test cancellation with invalid token."""
        with pytest.raises(HTTPException) as exc_info:
            await email_service.cancel_email_change(
                token="invalid-token"
            )

        assert exc_info.value.status_code == 404
        assert "Invalid cancellation token" in exc_info.value.detail

    async def test_cancel_email_change_already_cancelled(
        self, session, test_user, email_service
    ):
        """Test cancellation of already cancelled request."""
        request = await email_service.request_email_change(
            user=test_user,
            new_email="tobecancelled@example.com"
        )

        # First cancellation
        await email_service.cancel_email_change(token=request.cancellation_token)

        # Second cancellation should fail
        with pytest.raises(HTTPException) as exc_info:
            await email_service.cancel_email_change(
                token=request.cancellation_token
            )

        assert exc_info.value.status_code == 400
        assert "already" in exc_info.value.detail

    async def test_cancel_email_change_restores_verification(
        self, session, test_user, email_service
    ):
        """Test that cancellation restores user verification status."""
        test_user.is_verified = True
        await session.commit()

        request = await email_service.request_email_change(
            user=test_user,
            new_email="tobecancelled@example.com"
        )

        # User should be unverified after request
        await session.refresh(test_user)
        assert test_user.is_verified is False

        # Cancel the request
        await email_service.cancel_email_change(
            token=request.cancellation_token
        )

        # User should be verified again
        await session.refresh(test_user)
        assert test_user.is_verified is True


class TestEmailChangeWorkflow:
    """Integration tests for complete email change workflows."""

    async def test_complete_email_change_workflow(
        self, session, test_user, email_service
    ):
        """Test complete email change workflow: request -> verify."""
        original_email = test_user.email
        new_email = "workflow@example.com"

        # Ensure user is committed before service operations
        await session.commit()

        # Step 1: Request change
        request = await email_service.request_email_change(
            user=test_user,
            new_email=new_email
        )

        assert request.status == "pending"
        assert request.old_email == original_email
        assert request.new_email == new_email

        # Step 2: Verify change
        updated_user = await email_service.verify_email_change(
            token=request.verification_token
        )

        assert updated_user.email == new_email
        assert updated_user.is_verified is True

        # Step 3: Verify request status
        await session.refresh(request)
        assert request.status == "verified"
        assert request.verified_at is not None

    async def test_email_change_cancellation_workflow(
        self, session, test_user, email_service
    ):
        """Test email change cancellation workflow."""
        original_email = test_user.email
        new_email = "cancelled@example.com"

        # Ensure user is committed before service operations
        await session.commit()

        # Step 1: Request change
        request = await email_service.request_email_change(
            user=test_user,
            new_email=new_email
        )

        # Step 2: Cancel from old email
        await email_service.cancel_email_change(
            token=request.cancellation_token
        )

        # Step 3: Verify user email unchanged
        await session.refresh(test_user)
        assert test_user.email == original_email

        # Step 4: Verify request status
        await session.refresh(request)
        assert request.status == "cancelled"
