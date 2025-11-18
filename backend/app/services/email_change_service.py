"""
Email change service for managing user email address changes.

This module provides functionality for requesting and verifying email address changes,
including rate limiting, token generation, and email notifications.
"""

import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import structlog
from fastapi import HTTPException, status
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.email_change_request import EmailChangeRequest
from app.models.email_verification_event import EmailVerificationEvent
from app.models.security_incident import SecurityIncident
from app.models.user import User
from app.services.brevo_email_service import BrevoEmailService
from app.services.email_verification_rate_limiter import EmailVerificationRateLimiter

logger = structlog.get_logger()


class EmailChangeService:
    """Service for managing email change requests and verification."""

    def __init__(self, db: AsyncSession):
        """
        Initialize the email change service.

        Args:
            db: Database session for database operations
        """
        self.db = db
        self.rate_limiter = EmailVerificationRateLimiter(db)
        self.email_service = BrevoEmailService(db)

    def _validate_email_format(self, email: str) -> bool:
        """
        Validate email format using regex.

        Args:
            email: Email address to validate

        Returns:
            bool: True if valid format, False otherwise
        """
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None

    async def request_email_change(
        self, user: User, new_email: str
    ) -> EmailChangeRequest:
        """
        Request an email address change for a user.

        Args:
            user: User requesting the email change
            new_email: New email address to change to

        Returns:
            EmailChangeRequest: The created email change request

        Raises:
            HTTPException: If validation fails or rate limit exceeded
        """
        # Validate new email format
        if not self._validate_email_format(new_email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid email format",
            )

        # Check if new email is the same as current
        if user.email.lower() == new_email.lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New email must be different from current email",
            )

        # Check if new email already exists
        query = select(User).where(
            func.lower(User.email) == func.lower(new_email)
        )
        result = await self.db.execute(query)
        existing_user = result.scalar_one_or_none()
        if existing_user:
            # Log security incident for attempted email takeover
            incident = SecurityIncident(
                incident_type="email_change_to_existing",
                severity="high",
                user_id=user.user_id,
                ip_address=None,  # Would be set by API endpoint
                user_agent=None,  # Would be set by API endpoint
                details={
                    "attempted_email": new_email,
                    "existing_user_id": existing_user.user_id,
                },
                action_taken="Email change request denied",
            )
            self.db.add(incident)
            await self.db.commit()

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email address already in use",
            )

        # Check rate limit
        if not await self.rate_limiter.check_email_change_rate_limit(user.user_id):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Email change rate limit exceeded. Please try again later.",
            )

        # Cancel any existing pending requests
        query = select(EmailChangeRequest).where(
            and_(
                EmailChangeRequest.user_id == user.user_id,
                EmailChangeRequest.status == "pending",
            )
        )
        result = await self.db.execute(query)
        existing_requests = result.scalars().all()
        for request in existing_requests:
            request.status = "expired"
            request.updated_at = datetime.now(timezone.utc)

        # Generate tokens
        verification_token = str(uuid.uuid4())
        cancellation_token = str(uuid.uuid4())

        # Create email change request
        email_request = EmailChangeRequest(
            user_id=user.user_id,
            old_email=user.email,
            new_email=new_email,
            verification_token=verification_token,
            cancellation_token=cancellation_token,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
            status="pending",
        )
        self.db.add(email_request)

        # Set user as unverified
        user.is_verified = False
        user.updated_at = datetime.now(timezone.utc)

        # Commit changes
        await self.db.commit()
        await self.db.refresh(email_request)

        # Send verification email to new address
        try:
            await self.email_service.send_email_change_verification(
                user_id=user.user_id,
                new_email=new_email,
                verification_token=verification_token,
            )
        except Exception as e:
            logger.error(
                "email_change_verification_send_failed",
                user_id=user.user_id,
                new_email=new_email,
                error=str(e),
            )

        # Send notification email to old address
        try:
            await self.email_service.send_email_change_notification(
                user_id=user.user_id,
                old_email=user.email,
                new_email=new_email,
                cancellation_token=cancellation_token,
            )
        except Exception as e:
            logger.error(
                "email_change_notification_send_failed",
                user_id=user.user_id,
                old_email=user.email,
                error=str(e),
            )

        logger.info(
            "email_change_requested",
            user_id=user.user_id,
            old_email=user.email,
            new_email=new_email,
            request_id=email_request.request_id,
        )

        return email_request

    async def verify_email_change(self, token: str) -> User:
        """
        Verify an email change using the verification token.

        Args:
            token: Verification token from the email

        Returns:
            User: Updated user object with new email

        Raises:
            HTTPException: If token is invalid or expired
        """
        # Find email change request by token
        query = select(EmailChangeRequest).where(
            EmailChangeRequest.verification_token == token
        )
        result = await self.db.execute(query)
        email_request = result.scalar_one_or_none()

        if not email_request:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invalid verification token",
            )

        # Check if request is still pending
        if email_request.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Email change request is {email_request.status}",
            )

        # Check if request is expired
        if email_request.expires_at < datetime.now(timezone.utc):
            email_request.status = "expired"
            email_request.updated_at = datetime.now(timezone.utc)
            await self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Verification token has expired",
            )

        # Get the user
        query = select(User).where(User.user_id == email_request.user_id)
        result = await self.db.execute(query)
        user = result.scalar_one_or_none()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        # Update user email and verification status
        user.email = email_request.new_email
        user.is_verified = True
        user.updated_at = datetime.now(timezone.utc)

        # Update request status
        email_request.status = "verified"
        email_request.verified_at = datetime.now(timezone.utc)
        email_request.updated_at = datetime.now(timezone.utc)

        # Log email verification event
        verification_event = EmailVerificationEvent(
            user_id=user.user_id,
            email=email_request.new_email,
            event_type="email_change_verified",
            ip_address=None,  # Would be set by API endpoint
            user_agent=None,  # Would be set by API endpoint
            metadata={
                "old_email": email_request.old_email,
                "request_id": email_request.request_id,
            },
        )
        self.db.add(verification_event)

        # Commit changes
        await self.db.commit()
        await self.db.refresh(user)

        logger.info(
            "email_change_verified",
            user_id=user.user_id,
            old_email=email_request.old_email,
            new_email=email_request.new_email,
            request_id=email_request.request_id,
        )

        return user

    async def cancel_email_change(self, token: str) -> bool:
        """
        Cancel an email change using the cancellation token.

        Args:
            token: Cancellation token from the notification email

        Returns:
            bool: True if successfully cancelled

        Raises:
            HTTPException: If token is invalid
        """
        # Find email change request by cancellation token
        query = select(EmailChangeRequest).where(
            EmailChangeRequest.cancellation_token == token
        )
        result = await self.db.execute(query)
        email_request = result.scalar_one_or_none()

        if not email_request:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invalid cancellation token",
            )

        # Check if request is still pending
        if email_request.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Email change request is already {email_request.status}",
            )

        # Get the user
        query = select(User).where(User.user_id == email_request.user_id)
        result = await self.db.execute(query)
        user = result.scalar_one_or_none()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        # Update request status
        email_request.status = "cancelled"
        email_request.updated_at = datetime.now(timezone.utc)

        # Restore user verification status
        user.is_verified = True
        user.updated_at = datetime.now(timezone.utc)

        # Log security incident
        incident = SecurityIncident(
            incident_type="email_change_cancelled",
            severity="low",
            user_id=user.user_id,
            ip_address=None,  # Would be set by API endpoint
            user_agent=None,  # Would be set by API endpoint
            details={
                "old_email": email_request.old_email,
                "attempted_new_email": email_request.new_email,
                "request_id": email_request.request_id,
            },
            action_taken="Email change cancelled by user",
        )
        self.db.add(incident)

        # Commit changes
        await self.db.commit()

        logger.info(
            "email_change_cancelled",
            user_id=user.user_id,
            old_email=email_request.old_email,
            attempted_new_email=email_request.new_email,
            request_id=email_request.request_id,
        )

        return True