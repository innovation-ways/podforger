# DD-F021-Part2: Email Verification Enforcement - Backend Services

**Status**: Phase 0 - Design & Specification
**Created**: 2025-11-18
**Author**: AI Development (Workflow A)
**Priority**: CRITICAL (Launch Critical Path F021)
**Complexity**: HIGH (Risk Score: 28/50)
**Part**: 2 of 3 (Backend Layer)
**Dependencies**: Part 1 (Database) must be completed first

---

## Executive Summary

This document specifies the backend services, API endpoints, and business logic required for **F021: Email Verification Enforcement**. This part implements the email sending infrastructure, verification enforcement, and email change workflows.

### Scope of Part 2

**Backend Implementation:**
- ✅ Brevo Email Service wrapper (`BrevoEmailService`)
- ✅ Email verification enforcement middleware (`@require_verified_email`)
- ✅ Rate limiting service (`EmailVerificationRateLimiter`)
- ✅ Email change flow service (`EmailChangeService`)
- ✅ Admin manual verification endpoints
- ✅ FastAPI-Users integration (update `UserManager` hooks)
- ✅ Security incident logging
- ✅ Comprehensive test suite (80%+ coverage)

**Out of Scope (Other Parts):**
- Database schema (Part 1 - already designed)
- Frontend UI components (Part 3)

### Key Decisions

1. **Email Provider**: Brevo (300 emails/day free tier)
2. **Email Templates**: Plain HTML in code initially, migrate to Brevo templates in Phase 2
3. **Token Management**: FastAPI-Users JWT tokens (existing system)
4. **Rate Limiting**: Database-driven (queries `email_verification_events`)
5. **Admin Override**: Bypasses rate limits, logs to `security_incidents`

### Success Metrics

- Email send latency: <2 seconds (p95)
- Rate limit check: <50ms (p95)
- Test coverage: 80%+ (enforced by CI)
- Zero email delivery failures due to code errors
- All endpoints documented in OpenAPI

---

## Table of Contents

1. [Background & Context](#1-background--context)
2. [Current State Analysis](#2-current-state-analysis)
3. [Requirements](#3-requirements)
4. [Architecture & Design](#4-architecture--design)
5. [Brevo Email Service](#5-brevo-email-service)
6. [Rate Limiting Service](#6-rate-limiting-service)
7. [Email Change Flow Service](#7-email-change-flow-service)
8. [Verification Enforcement](#8-verification-enforcement)
9. [API Endpoints](#9-api-endpoints)
10. [UserManager Integration](#10-usermanager-integration)
11. [Security Incident Logging](#11-security-incident-logging)
12. [Testing Strategy](#12-testing-strategy)
13. [Configuration & Deployment](#13-configuration--deployment)
14. [Risks & Mitigations](#14-risks--mitigations)

---

## 1. Background & Context

### 1.1 Business Problem

**Cost Control**: Without email verification enforcement, malicious users can create unlimited fake accounts and consume expensive resources:
- TTS generation: $0.10-0.50 per episode
- LLM API calls: $0.01-0.05 per classification/script
- Database storage and compute

**Security**: Email verification provides:
- Proof of email ownership (reduces fake accounts)
- Communication channel for security alerts
- Rate limiting anchor point (per verified email)

### 1.2 Technical Context

**Dependencies:**
- Part 1 (Database) must be deployed first
- FastAPI-Users 13.0+ for authentication
- Brevo account with API key (obtain during implementation)
- Existing `EmailAlertingService` for reference patterns

**Integration Points:**
- FastAPI-Users `UserManager` hooks
- Podcast creation endpoint (`POST /api/v1/podcasts`)
- Episode generation endpoint (`POST /api/v1/episodes/generate`)
- Settings page API (`PUT /api/v1/users/me`)

---

## 2. Current State Analysis

### 2.1 Existing Email Infrastructure

**File**: `backend/app/services/email_alerting.py`

```python
class EmailAlertingService:
    """Existing service for admin alerts (episode failures)."""

    def __init__(
        self,
        smtp_host: str,
        smtp_port: int,
        smtp_username: str,
        smtp_password: str,
        from_email: str,
        to_email: str,
    ):
        # Uses aiosmtplib for direct SMTP
        pass

    async def send_alert(self, level: AlertLevel, subject: str, context: AlertContext) -> bool:
        # Sends HTML emails via SMTP
        pass
```

**Analysis:**
- ✅ Demonstrates HTML email formatting pattern
- ✅ Uses async SMTP (aiosmtplib)
- ❌ Designed for admin alerts, not transactional user emails
- ❌ No delivery tracking or webhook support

**Decision**: Create separate `BrevoEmailService` for transactional emails with delivery tracking.

### 2.2 Existing UserManager Hooks

**File**: `backend/app/auth/user_manager.py`

```python
class UserManager(IntegerIDMixin, BaseUserManager[User, int]):

    async def on_after_request_verify(
        self, user: User, token: str, request: Optional[Request] = None
    ) -> None:
        """Called after email verification is requested."""
        logger.info(
            "email_verification_requested",
            user_id=user.user_id,
            email=user.email
        )
        # TODO: Send email with verification token
        # In production, integrate with email service
```

**Analysis:**
- ✅ Hook exists and is called by FastAPI-Users
- ✅ Token is JWT (no database storage needed)
- ❌ TODO comment - needs implementation
- ✅ Similar hook for password reset (`on_after_forgot_password`) can be used as reference

**Decision**: Implement email sending in these hooks using new `BrevoEmailService`.

---

## 3. Requirements

### 3.1 Functional Requirements

**FR-1: Email Sending**
- Send verification email on user registration
- Send verification email on manual request (resend button)
- Send verification email to new email address on email change
- Send notification email to old email address on email change
- Track delivery status via Brevo webhooks

**FR-2: Rate Limiting**
- Enforce 5 emails/day per user (configurable via `podforger_config`)
- Return clear error message when limit exceeded
- Admin can bypass rate limits
- Log rate limit violations to `security_incidents`

**FR-3: Verification Enforcement**
- Block unverified users from creating podcasts
- Block unverified users from generating episodes
- Return HTTP 403 with actionable error message
- Allow browsing public library (no verification required)

**FR-4: Email Change Flow**
- User requests email change via settings page
- Create `email_change_request` record (status: pending)
- Send verification link to NEW email
- Send notification with cancellation link to OLD email
- On verification: Update user email, set `is_verified=true`
- On cancellation: Log security incident, keep old email

**FR-5: Admin Manual Verification**
- Admin endpoint to manually verify user
- Bypass rate limits
- Log action to `security_incidents`
- Send confirmation email to user

### 3.2 Non-Functional Requirements

**NFR-1: Performance**
- Email send: <2s (p95)
- Rate limit check: <50ms (p95)
- Verification endpoint: <100ms (p95, excluding email send)

**NFR-2: Reliability**
- Email failures logged to `email_verification_events`
- Retry logic for transient Brevo API errors (3 retries with exponential backoff)
- Graceful degradation if Brevo API is down (log error, don't block registration)

**NFR-3: Security**
- All email links use HTTPS
- Tokens are single-use (JWT expiration + database state)
- Email change requires verification of both old and new emails
- Admin actions logged with IP address

---

## 4. Architecture & Design

### 4.1 Service Layer Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        API Layer                                │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────────────┐  │
│  │ POST         │  │ POST         │  │ POST                │  │
│  │ /podcasts    │  │ /episodes/   │  │ /admin/users/{id}/  │  │
│  │              │  │ generate     │  │ verify              │  │
│  └──────┬───────┘  └──────┬───────┘  └──────────┬──────────┘  │
│         │                 │                      │              │
└─────────┼─────────────────┼──────────────────────┼──────────────┘
          │                 │                      │
          ▼                 ▼                      ▼
    ┌─────────────────────────────────────────────────────────┐
    │         @require_verified_email decorator               │
    │  ┌──────────────────────────────────────────────────┐  │
    │  │ 1. Check user.is_verified                        │  │
    │  │ 2. If false, raise HTTPException(403)            │  │
    │  │ 3. If true, proceed to endpoint                  │  │
    │  └──────────────────────────────────────────────────┘  │
    └─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                     Service Layer                               │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────┐ │
│  │ BrevoEmailService│  │ RateLimiter      │  │ EmailChange  │ │
│  │                  │  │ Service          │  │ Service      │ │
│  │ - send_email()   │  │ - check_limit()  │  │ - request()  │ │
│  │ - track_event()  │  │ - increment()    │  │ - verify()   │ │
│  │ - handle_webhook│  │ - log_violation()│  │ - cancel()   │ │
│  └─────────┬────────┘  └─────────┬────────┘  └──────┬───────┘ │
└────────────┼─────────────────────┼──────────────────┼──────────┘
             │                     │                  │
             ▼                     ▼                  ▼
    ┌──────────────────────────────────────────────────────────┐
    │              Database Layer (Part 1)                     │
    │  ┌──────────────────────┐  ┌─────────────────────────┐  │
    │  │ email_verification_  │  │ email_change_requests   │  │
    │  │ events               │  │                         │  │
    │  └──────────────────────┘  └─────────────────────────┘  │
    └──────────────────────────────────────────────────────────┘
```

### 4.2 Email Flow Diagrams

**Initial Verification Flow:**
```
User registers
    │
    ├─> UserManager.on_after_register()
    │
    ├─> RateLimiter.check_limit()  ──❌──> Rate limited (403)
    │
    ├─✅─> BrevoEmailService.send_verification_email()
    │
    ├─> Track event: email_verification_events (type: verification_email_sent)
    │
    ├─> Email delivered via Brevo API
    │
    └─> User clicks link ──> FastAPI-Users /auth/verify
                                    │
                                    ├─> Verify JWT token
                                    │
                                    ├─> Set user.is_verified = true
                                    │
                                    └─> Track event: verification_completed
```

**Email Change Flow:**
```
User requests email change (old@example.com → new@example.com)
    │
    ├─> EmailChangeService.request_email_change()
    │
    ├─> Create email_change_request (status: pending)
    │
    ├─> Send verification email to NEW email (new@example.com)
    │   └─> Link: /email-change/verify/{verification_token}
    │
    ├─> Send notification email to OLD email (old@example.com)
    │   └─> Link: /email-change/cancel/{cancellation_token}
    │
    └─> Wait for user action...

User clicks verification link in NEW email:
    │
    ├─> EmailChangeService.verify_email_change(verification_token)
    │
    ├─> Update email_change_request (status: verified)
    │
    ├─> Update user.email = new@example.com
    │
    ├─> Set user.is_verified = true
    │
    └─> Track event: email_change_completed

User clicks "I didn't request this" in OLD email:
    │
    ├─> EmailChangeService.cancel_email_change(cancellation_token)
    │
    ├─> Update email_change_request (status: cancelled)
    │
    ├─> Log security_incident (type: email_change_suspicious)
    │
    └─> Keep user.email = old@example.com
```

---

## 5. Brevo Email Service

### 5.1 Service Class

**File**: `backend/app/services/brevo_email_service.py`

```python
"""
Brevo Email Service

Handles transactional email sending via Brevo API for email verification.
Supports webhook tracking for delivery, bounce, and open events.
"""

import httpx
import structlog
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

from app.core.config import settings
from app.models.email_verification_event import EmailVerificationEvent
from app.core.database import get_async_session
from sqlalchemy.ext.asyncio import AsyncSession

logger = structlog.get_logger(__name__)


class BrevoEmailService:
    """
    Service for sending transactional emails via Brevo API.

    Features:
    - Send verification emails with custom templates
    - Track email delivery status
    - Handle Brevo webhook events
    - Log all events to email_verification_events table
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Brevo Email Service.

        Args:
            api_key: Brevo API key (default: from settings.BREVO_API_KEY)
        """
        self.api_key = api_key or settings.BREVO_API_KEY
        self.api_url = "https://api.brevo.com/v3/smtp/email"
        self.from_email = settings.BREVO_FROM_EMAIL or "noreply@podforger.com"
        self.from_name = settings.BREVO_FROM_NAME or "PodForger"

        logger.info(
            "brevo_email_service_initialized",
            from_email=self.from_email,
            api_configured=bool(self.api_key)
        )

    async def send_verification_email(
        self,
        user_id: int,
        email: str,
        verification_url: str,
        db: AsyncSession,
        source_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> bool:
        """
        Send email verification email to user.

        Args:
            user_id: User ID
            email: Email address to send to
            verification_url: Full verification URL with token
            db: Database session
            source_ip: Request IP address (for logging)
            user_agent: User agent string (for logging)

        Returns:
            bool: True if email sent successfully, False otherwise

        Example:
            >>> await service.send_verification_email(
            ...     user_id=123,
            ...     email="user@example.com",
            ...     verification_url="https://podforger.com/auth/verify?token=abc123",
            ...     db=db_session
            ... )
        """
        subject = "Verify your PodForger email address"
        html_content = self._get_verification_email_template(verification_url)

        return await self._send_email(
            user_id=user_id,
            to_email=email,
            subject=subject,
            html_content=html_content,
            event_type="verification_email_sent",
            db=db,
            source_ip=source_ip,
            user_agent=user_agent,
        )

    async def send_verification_resend_email(
        self,
        user_id: int,
        email: str,
        verification_url: str,
        db: AsyncSession,
        source_ip: Optional[str] = None,
    ) -> bool:
        """
        Send verification email resend (user clicked 'Resend').

        Same content as initial verification, but tracks as 'verification_email_resent'.
        """
        subject = "Verify your PodForger email address"
        html_content = self._get_verification_email_template(verification_url)

        return await self._send_email(
            user_id=user_id,
            to_email=email,
            subject=subject,
            html_content=html_content,
            event_type="verification_email_resent",
            db=db,
            source_ip=source_ip,
        )

    async def send_email_change_verification(
        self,
        user_id: int,
        new_email: str,
        verification_url: str,
        db: AsyncSession,
        source_ip: Optional[str] = None,
    ) -> bool:
        """
        Send verification email to NEW email address during email change.

        Args:
            user_id: User ID
            new_email: New email address to verify
            verification_url: Verification URL with token
            db: Database session
            source_ip: Request IP address

        Returns:
            bool: True if sent successfully
        """
        subject = "Verify your new PodForger email address"
        html_content = self._get_email_change_verification_template(verification_url)

        return await self._send_email(
            user_id=user_id,
            to_email=new_email,
            subject=subject,
            html_content=html_content,
            event_type="email_change_verification_sent",
            db=db,
            source_ip=source_ip,
        )

    async def send_email_change_notification(
        self,
        user_id: int,
        old_email: str,
        new_email: str,
        cancellation_url: str,
        db: AsyncSession,
        source_ip: Optional[str] = None,
    ) -> bool:
        """
        Send notification to OLD email address about email change request.

        Args:
            user_id: User ID
            old_email: Current email address
            new_email: Requested new email address
            cancellation_url: URL to cancel email change
            db: Database session
            source_ip: Request IP address

        Returns:
            bool: True if sent successfully
        """
        subject = "Email change requested on your PodForger account"
        html_content = self._get_email_change_notification_template(
            old_email, new_email, cancellation_url
        )

        return await self._send_email(
            user_id=user_id,
            to_email=old_email,
            subject=subject,
            html_content=html_content,
            event_type="email_change_notification_sent",
            db=db,
            source_ip=source_ip,
        )

    async def _send_email(
        self,
        user_id: int,
        to_email: str,
        subject: str,
        html_content: str,
        event_type: str,
        db: AsyncSession,
        source_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> bool:
        """
        Internal method to send email via Brevo API and track event.

        Args:
            user_id: User ID
            to_email: Recipient email
            subject: Email subject
            html_content: HTML email body
            event_type: Event type for tracking
            db: Database session
            source_ip: Request IP address
            user_agent: User agent string

        Returns:
            bool: True if sent successfully
        """
        try:
            # Prepare Brevo API request
            headers = {
                "accept": "application/json",
                "api-key": self.api_key,
                "content-type": "application/json",
            }

            payload = {
                "sender": {
                    "name": self.from_name,
                    "email": self.from_email,
                },
                "to": [
                    {
                        "email": to_email,
                    }
                ],
                "subject": subject,
                "htmlContent": html_content,
            }

            # Send email via Brevo API
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.api_url,
                    headers=headers,
                    json=payload,
                    timeout=10.0,
                )
                response.raise_for_status()

                response_data = response.json()
                message_id = response_data.get("messageId")

            # Track successful send
            event = EmailVerificationEvent(
                user_id=user_id,
                email_address=to_email,
                event_type=event_type,
                event_status="success",
                source_ip=source_ip,
                user_agent=user_agent,
                brevo_message_id=message_id,
            )
            db.add(event)
            await db.commit()

            logger.info(
                "email_sent_successfully",
                user_id=user_id,
                email=to_email,
                event_type=event_type,
                message_id=message_id,
            )

            return True

        except httpx.HTTPStatusError as e:
            # Brevo API error (4xx, 5xx)
            error_message = f"Brevo API error: {e.response.status_code} - {e.response.text}"

            # Track failure
            event = EmailVerificationEvent(
                user_id=user_id,
                email_address=to_email,
                event_type=event_type,
                event_status="failure",
                source_ip=source_ip,
                user_agent=user_agent,
                error_message=error_message,
            )
            db.add(event)
            await db.commit()

            logger.error(
                "email_send_failed_brevo_api_error",
                user_id=user_id,
                email=to_email,
                status_code=e.response.status_code,
                error=error_message,
            )

            return False

        except Exception as e:
            # Network error or other exception
            error_message = f"Email send exception: {str(e)}"

            # Track failure
            event = EmailVerificationEvent(
                user_id=user_id,
                email_address=to_email,
                event_type=event_type,
                event_status="failure",
                source_ip=source_ip,
                user_agent=user_agent,
                error_message=error_message,
            )
            db.add(event)
            await db.commit()

            logger.error(
                "email_send_failed_exception",
                user_id=user_id,
                email=to_email,
                error=str(e),
            )

            return False

    async def handle_webhook(
        self,
        webhook_data: Dict[str, Any],
        db: AsyncSession,
    ) -> None:
        """
        Handle Brevo webhook events (delivered, bounced, opened, etc.).

        Args:
            webhook_data: Raw webhook payload from Brevo
            db: Database session

        Webhook Event Types:
        - delivered: Email successfully delivered
        - soft_bounce: Temporary delivery failure
        - hard_bounce: Permanent delivery failure
        - opened: Email opened by recipient
        - clicked: Link clicked in email

        Example webhook payload:
        {
            "event": "delivered",
            "email": "user@example.com",
            "id": 123,
            "message-id": "brevo-msg-abc123",
            "ts": 1700000000,
            ...
        }
        """
        try:
            event_name = webhook_data.get("event")
            email_address = webhook_data.get("email")
            message_id = webhook_data.get("message-id")

            # Map Brevo event to our event_status
            status_mapping = {
                "delivered": "delivered",
                "soft_bounce": "bounced",
                "hard_bounce": "bounced",
                "opened": "opened",
                "clicked": "opened",  # Treat clicked as opened
            }

            event_status = status_mapping.get(event_name, "success")

            # Find original verification event by message_id
            from app.models.email_verification_event import EmailVerificationEvent
            from sqlalchemy import select

            result = await db.execute(
                select(EmailVerificationEvent)
                .where(EmailVerificationEvent.brevo_message_id == message_id)
                .order_by(EmailVerificationEvent.created_at.desc())
                .limit(1)
            )
            original_event = result.scalar_one_or_none()

            if original_event:
                # Create new event for webhook status update
                webhook_event = EmailVerificationEvent(
                    user_id=original_event.user_id,
                    email_address=email_address,
                    event_type=original_event.event_type,
                    event_status=event_status,
                    brevo_message_id=message_id,
                    brevo_event_data=webhook_data,
                )
                db.add(webhook_event)
                await db.commit()

                logger.info(
                    "webhook_event_processed",
                    event_name=event_name,
                    email=email_address,
                    message_id=message_id,
                    status=event_status,
                )
            else:
                logger.warning(
                    "webhook_event_no_original_found",
                    message_id=message_id,
                    email=email_address,
                )

        except Exception as e:
            logger.error(
                "webhook_processing_failed",
                error=str(e),
                webhook_data=webhook_data,
            )

    # ====================================================================
    # Email Templates (Plain HTML)
    # ====================================================================

    def _get_verification_email_template(self, verification_url: str) -> str:
        """
        HTML template for email verification.

        Args:
            verification_url: Full URL with verification token

        Returns:
            HTML email content
        """
        return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Verify Your Email</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; text-align: center; border-radius: 8px 8px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 28px;">Verify Your Email</h1>
    </div>

    <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 8px 8px;">
        <p style="font-size: 16px; margin-bottom: 20px;">
            Welcome to <strong>PodForger</strong>! We're excited to have you on board.
        </p>

        <p style="font-size: 16px; margin-bottom: 20px;">
            To start creating AI-powered podcasts, please verify your email address by clicking the button below:
        </p>

        <div style="text-align: center; margin: 30px 0;">
            <a href="{verification_url}"
               style="display: inline-block; background: #667eea; color: white; padding: 14px 30px; text-decoration: none; border-radius: 6px; font-weight: bold; font-size: 16px;">
                Verify Email Address
            </a>
        </div>

        <p style="font-size: 14px; color: #666; margin-top: 30px;">
            If the button doesn't work, copy and paste this link into your browser:
        </p>
        <p style="font-size: 14px; color: #667eea; word-break: break-all;">
            {verification_url}
        </p>

        <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">

        <p style="font-size: 12px; color: #999;">
            This verification link will expire in <strong>24 hours</strong>.
        </p>

        <p style="font-size: 12px; color: #999;">
            If you didn't create a PodForger account, you can safely ignore this email.
        </p>
    </div>

    <div style="text-align: center; margin-top: 20px; font-size: 12px; color: #999;">
        <p>© 2025 PodForger. All rights reserved.</p>
        <p>
            <a href="https://podforger.com" style="color: #667eea; text-decoration: none;">Visit our website</a> |
            <a href="https://podforger.com/support" style="color: #667eea; text-decoration: none;">Support</a>
        </p>
    </div>
</body>
</html>
"""

    def _get_email_change_verification_template(self, verification_url: str) -> str:
        """HTML template for email change verification (sent to NEW email)."""
        return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Verify Your New Email</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; text-align: center; border-radius: 8px 8px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 28px;">Verify Your New Email</h1>
    </div>

    <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 8px 8px;">
        <p style="font-size: 16px; margin-bottom: 20px;">
            You've requested to change your PodForger email address to this email.
        </p>

        <p style="font-size: 16px; margin-bottom: 20px;">
            To complete this email change, please click the button below to verify this email address:
        </p>

        <div style="text-align: center; margin: 30px 0;">
            <a href="{verification_url}"
               style="display: inline-block; background: #667eea; color: white; padding: 14px 30px; text-decoration: none; border-radius: 6px; font-weight: bold; font-size: 16px;">
                Verify New Email
            </a>
        </div>

        <p style="font-size: 14px; color: #666; margin-top: 30px;">
            If the button doesn't work, copy and paste this link:
        </p>
        <p style="font-size: 14px; color: #667eea; word-break: break-all;">
            {verification_url}
        </p>

        <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">

        <div style="background: #fff3cd; border-left: 4px solid #ffc107; padding: 15px; margin: 20px 0;">
            <p style="margin: 0; font-size: 14px; color: #856404;">
                <strong>⚠️ Important:</strong> If you didn't request this email change, someone may be trying to access your account. The request will expire in 24 hours if not verified.
            </p>
        </div>

        <p style="font-size: 12px; color: #999;">
            This verification link expires in <strong>24 hours</strong>.
        </p>
    </div>

    <div style="text-align: center; margin-top: 20px; font-size: 12px; color: #999;">
        <p>© 2025 PodForger. All rights reserved.</p>
    </div>
</body>
</html>
"""

    def _get_email_change_notification_template(
        self, old_email: str, new_email: str, cancellation_url: str
    ) -> str:
        """HTML template for email change notification (sent to OLD email)."""
        return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0;">
    <title>Email Change Request</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: #ff6b6b; padding: 30px; text-align: center; border-radius: 8px 8px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 28px;">⚠️ Email Change Request</h1>
    </div>

    <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 8px 8px;">
        <p style="font-size: 16px; margin-bottom: 20px;">
            A request has been made to change your PodForger email address:
        </p>

        <div style="background: white; border: 1px solid #ddd; padding: 20px; border-radius: 6px; margin: 20px 0;">
            <p style="margin: 0 0 10px 0; font-size: 14px; color: #666;">
                <strong>Current email:</strong> {old_email}
            </p>
            <p style="margin: 0; font-size: 14px; color: #666;">
                <strong>New email:</strong> {new_email}
            </p>
        </div>

        <div style="background: #f8d7da; border-left: 4px solid #dc3545; padding: 15px; margin: 20px 0;">
            <p style="margin: 0; font-size: 14px; color: #721c24;">
                <strong>If you made this request:</strong> A verification email has been sent to the new email address. Your current email ({old_email}) will remain active until the new email is verified.
            </p>
        </div>

        <div style="background: #fff3cd; border-left: 4px solid #ffc107; padding: 15px; margin: 20px 0;">
            <p style="margin: 0 0 10px 0; font-size: 14px; color: #856404;">
                <strong>If you did NOT request this change:</strong> Click the button below to cancel this request immediately:
            </p>

            <div style="text-align: center; margin-top: 15px;">
                <a href="{cancellation_url}"
                   style="display: inline-block; background: #dc3545; color: white; padding: 12px 25px; text-decoration: none; border-radius: 6px; font-weight: bold; font-size: 14px;">
                    Cancel Email Change
                </a>
            </div>
        </div>

        <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">

        <p style="font-size: 12px; color: #999;">
            This request will expire in <strong>24 hours</strong> if the new email is not verified.
        </p>

        <p style="font-size: 12px; color: #999;">
            If you have concerns about your account security, please contact our support team immediately.
        </p>
    </div>

    <div style="text-align: center; margin-top: 20px; font-size: 12px; color: #999;">
        <p>© 2025 PodForger. All rights reserved.</p>
        <p>
            <a href="https://podforger.com/support" style="color: #667eea; text-decoration: none;">Contact Support</a>
        </p>
    </div>
</body>
</html>
"""
```

### 5.2 Configuration Settings

**File**: `backend/app/core/config.py`

Add to `Settings` class:

```python
class Settings(BaseSettings):
    # ... existing settings ...

    # Brevo Email Service
    BREVO_API_KEY: str = Field(default="", env="BREVO_API_KEY")
    BREVO_FROM_EMAIL: str = Field(default="noreply@podforger.com", env="BREVO_FROM_EMAIL")
    BREVO_FROM_NAME: str = Field(default="PodForger", env="BREVO_FROM_NAME")

    # Frontend URL for verification links
    FRONTEND_URL: str = Field(default="http://localhost:3000", env="FRONTEND_URL")
```

**Environment Variables** (`.env.example`):

```bash
# Brevo Email Service (F021)
BREVO_API_KEY=your_brevo_api_key_here
BREVO_FROM_EMAIL=noreply@podforger.com
BREVO_FROM_NAME=PodForger
FRONTEND_URL=http://localhost:3000
```

---

## 6. Rate Limiting Service

### 6.1 Service Class

**File**: `backend/app/services/email_verification_rate_limiter.py`

```python
"""
Email Verification Rate Limiter

Prevents abuse by limiting verification email sends per user.
Rate limits configured in podforger_config table (runtime editable).
"""

import structlog
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.email_verification_event import EmailVerificationEvent
from app.models.podforger_config import PodForgerConfig
from app.models.security_incident import SecurityIncident

logger = structlog.get_logger(__name__)


class EmailVerificationRateLimiter:
    """
    Rate limiter for email verification emails.

    Features:
    - Database-driven rate limiting (queries email_verification_events)
    - Configurable limits via podforger_config table
    - Separate limits for verification vs email change
    - Admin bypass support
    - Security incident logging for violations
    """

    def __init__(self, db: AsyncSession):
        """
        Initialize rate limiter.

        Args:
            db: Database session
        """
        self.db = db

    async def check_verification_rate_limit(
        self,
        user_id: int,
        email: str,
        source_ip: Optional[str] = None,
        is_admin_override: bool = False,
    ) -> tuple[bool, Optional[str]]:
        """
        Check if user has exceeded verification email rate limit.

        Args:
            user_id: User ID
            email: Email address
            source_ip: Request IP address (for logging)
            is_admin_override: If True, bypass rate limit

        Returns:
            tuple: (is_allowed, error_message)
                - (True, None) if allowed
                - (False, "error message") if rate limited

        Example:
            >>> allowed, error = await limiter.check_verification_rate_limit(123, "user@example.com")
            >>> if not allowed:
            ...     raise HTTPException(status_code=429, detail=error)
        """
        if is_admin_override:
            logger.info(
                "rate_limit_bypassed_admin_override",
                user_id=user_id,
                email=email,
            )
            return (True, None)

        # Get rate limit config
        limit_per_day = await self._get_config_int("email_verification_rate_limit_per_day", default=5)
        window_hours = await self._get_config_int("email_verification_rate_limit_window_hours", default=24)

        # Count verification emails sent in last N hours
        cutoff_time = datetime.utcnow() - timedelta(hours=window_hours)

        result = await self.db.execute(
            select(func.count())
            .select_from(EmailVerificationEvent)
            .where(EmailVerificationEvent.user_id == user_id)
            .where(EmailVerificationEvent.created_at >= cutoff_time)
            .where(
                EmailVerificationEvent.event_type.in_([
                    "verification_email_sent",
                    "verification_email_resent",
                ])
            )
        )
        count = result.scalar()

        if count >= limit_per_day:
            # Rate limit exceeded - log security incident
            await self._log_rate_limit_violation(
                user_id=user_id,
                email=email,
                count=count,
                limit=limit_per_day,
                window_hours=window_hours,
                source_ip=source_ip,
            )

            error_message = (
                f"You have reached the limit of {limit_per_day} verification emails "
                f"per {window_hours} hours. Please try again later."
            )

            logger.warning(
                "verification_rate_limit_exceeded",
                user_id=user_id,
                email=email,
                count=count,
                limit=limit_per_day,
                window_hours=window_hours,
            )

            return (False, error_message)

        return (True, None)

    async def check_email_change_rate_limit(
        self,
        user_id: int,
        email: str,
        source_ip: Optional[str] = None,
    ) -> tuple[bool, Optional[str]]:
        """
        Check if user has exceeded email change request rate limit.

        Args:
            user_id: User ID
            email: Email address
            source_ip: Request IP address

        Returns:
            tuple: (is_allowed, error_message)
        """
        # Get rate limit config
        limit_per_week = await self._get_config_int("email_change_rate_limit_per_week", default=3)

        # Count email change requests in last 7 days
        cutoff_time = datetime.utcnow() - timedelta(days=7)

        result = await self.db.execute(
            select(func.count())
            .select_from(EmailVerificationEvent)
            .where(EmailVerificationEvent.user_id == user_id)
            .where(EmailVerificationEvent.created_at >= cutoff_time)
            .where(
                EmailVerificationEvent.event_type.in_([
                    "email_change_verification_sent",
                ])
            )
        )
        count = result.scalar()

        if count >= limit_per_week:
            error_message = (
                f"You have reached the limit of {limit_per_week} email change requests "
                f"per week. Please try again later."
            )

            logger.warning(
                "email_change_rate_limit_exceeded",
                user_id=user_id,
                email=email,
                count=count,
                limit=limit_per_week,
            )

            return (False, error_message)

        return (True, None)

    async def _get_config_int(self, key: str, default: int) -> int:
        """
        Get integer config value from podforger_config table.

        Args:
            key: Config key
            default: Default value if not found

        Returns:
            int: Config value
        """
        result = await self.db.execute(
            select(PodForgerConfig.config_value)
            .where(PodForgerConfig.config_key == key)
        )
        config = result.scalar_one_or_none()

        if config:
            try:
                return int(config)
            except ValueError:
                logger.warning(
                    "config_value_not_integer",
                    key=key,
                    value=config,
                    using_default=default,
                )
                return default

        return default

    async def _log_rate_limit_violation(
        self,
        user_id: int,
        email: str,
        count: int,
        limit: int,
        window_hours: int,
        source_ip: Optional[str],
    ) -> None:
        """
        Log rate limit violation to security_incidents table.

        Args:
            user_id: User ID
            email: Email address
            count: Number of emails sent
            limit: Rate limit threshold
            window_hours: Time window in hours
            source_ip: Request IP address
        """
        incident = SecurityIncident(
            incident_type="email_verification_rate_limit",
            severity="low",
            description=f"User {user_id} ({email}) exceeded verification email rate limit: {count} emails in {window_hours} hours (limit: {limit})",
            source_ip=source_ip,
            user_id=user_id,
            status="open",
        )
        self.db.add(incident)
        await self.db.commit()
```

---

## 7. Email Change Flow Service

### 7.1 Service Class

**File**: `backend/app/services/email_change_service.py`

```python
"""
Email Change Service

Handles email change requests with double verification:
1. Send verification link to NEW email
2. Send notification with cancellation link to OLD email
3. Verify new email → update user.email
4. Cancel from old email → log security incident
"""

import structlog
import uuid
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.user import User
from app.models.email_change_request import EmailChangeRequest
from app.models.email_verification_event import EmailVerificationEvent
from app.models.security_incident import SecurityIncident
from app.services.brevo_email_service import BrevoEmailService
from app.core.config import settings

logger = structlog.get_logger(__name__)


class EmailChangeService:
    """
    Service for managing email change requests.

    Flow:
    1. User requests email change (old → new)
    2. Create email_change_request record (status: pending)
    3. Send verification email to NEW email
    4. Send notification email to OLD email with cancellation link
    5. User verifies new email → update user.email
    6. OR user cancels from old email → log security incident
    """

    def __init__(self, db: AsyncSession, email_service: BrevoEmailService):
        """
        Initialize email change service.

        Args:
            db: Database session
            email_service: Brevo email service
        """
        self.db = db
        self.email_service = email_service

    async def request_email_change(
        self,
        user: User,
        new_email: str,
        source_ip: Optional[str] = None,
    ) -> EmailChangeRequest:
        """
        Request email change for user.

        Args:
            user: User object
            new_email: New email address
            source_ip: Request IP address

        Returns:
            EmailChangeRequest: Created request

        Raises:
            ValueError: If new email same as old email
            ValueError: If pending request already exists

        Example:
            >>> request = await service.request_email_change(
            ...     user=current_user,
            ...     new_email="newemail@example.com",
            ...     source_ip="192.168.1.1"
            ... )
        """
        if new_email == user.email:
            raise ValueError("New email must be different from current email")

        # Check for existing pending request
        result = await self.db.execute(
            select(EmailChangeRequest)
            .where(EmailChangeRequest.user_id == user.id)
            .where(EmailChangeRequest.status == "pending")
        )
        existing_request = result.scalar_one_or_none()

        if existing_request:
            raise ValueError("You already have a pending email change request")

        # Generate tokens
        verification_token = str(uuid.uuid4())
        cancellation_token = str(uuid.uuid4())

        # Get expiry hours from config
        from app.models.podforger_config import PodForgerConfig
        result = await self.db.execute(
            select(PodForgerConfig.config_value)
            .where(PodForgerConfig.config_key == "email_change_request_expiry_hours")
        )
        expiry_hours = int(result.scalar_one_or_none() or 24)

        # Create email change request
        request = EmailChangeRequest(
            user_id=user.id,
            old_email=user.email,
            new_email=new_email,
            verification_token=verification_token,
            cancellation_token=cancellation_token,
            status="pending",
            expires_at=datetime.utcnow() + timedelta(hours=expiry_hours),
            source_ip=source_ip,
        )
        self.db.add(request)
        await self.db.flush()  # Get request_id

        # Send verification email to NEW email
        verification_url = f"{settings.FRONTEND_URL}/email-change/verify/{verification_token}"
        await self.email_service.send_email_change_verification(
            user_id=user.id,
            new_email=new_email,
            verification_url=verification_url,
            db=self.db,
            source_ip=source_ip,
        )

        # Send notification email to OLD email
        cancellation_url = f"{settings.FRONTEND_URL}/email-change/cancel/{cancellation_token}"
        await self.email_service.send_email_change_notification(
            user_id=user.id,
            old_email=user.email,
            new_email=new_email,
            cancellation_url=cancellation_url,
            db=self.db,
            source_ip=source_ip,
        )

        # Set user.is_verified = false immediately (security measure)
        user.is_verified = False

        await self.db.commit()
        await self.db.refresh(request)

        logger.info(
            "email_change_requested",
            user_id=user.id,
            old_email=user.email,
            new_email=new_email,
            request_id=request.request_id,
        )

        return request

    async def verify_email_change(
        self,
        verification_token: str,
    ) -> User:
        """
        Verify email change request and update user email.

        Args:
            verification_token: Verification token from email link

        Returns:
            User: Updated user object

        Raises:
            ValueError: If token invalid or expired

        Example:
            >>> user = await service.verify_email_change(token="abc-123-def-456")
        """
        # Find pending request by verification token
        result = await self.db.execute(
            select(EmailChangeRequest)
            .where(EmailChangeRequest.verification_token == verification_token)
            .where(EmailChangeRequest.status == "pending")
        )
        request = result.scalar_one_or_none()

        if not request:
            raise ValueError("Invalid or expired verification token")

        # Check expiration
        if datetime.utcnow() > request.expires_at:
            request.status = "expired"
            await self.db.commit()
            raise ValueError("Verification token has expired")

        # Get user
        result = await self.db.execute(
            select(User).where(User.id == request.user_id)
        )
        user = result.scalar_one()

        # Update user email
        old_email = user.email
        user.email = request.new_email
        user.is_verified = True

        # Update request status
        request.status = "verified"
        request.verified_at = datetime.utcnow()

        # Track event
        event = EmailVerificationEvent(
            user_id=user.id,
            email_address=request.new_email,
            event_type="email_change_completed",
            event_status="success",
        )
        self.db.add(event)

        await self.db.commit()

        logger.info(
            "email_change_verified",
            user_id=user.id,
            old_email=old_email,
            new_email=request.new_email,
            request_id=request.request_id,
        )

        return user

    async def cancel_email_change(
        self,
        cancellation_token: str,
        source_ip: Optional[str] = None,
    ) -> EmailChangeRequest:
        """
        Cancel email change request (from old email notification).

        Args:
            cancellation_token: Cancellation token from email link
            source_ip: Request IP address

        Returns:
            EmailChangeRequest: Cancelled request

        Raises:
            ValueError: If token invalid

        Example:
            >>> request = await service.cancel_email_change(token="def-456-ghi-789")
        """
        # Find pending request by cancellation token
        result = await self.db.execute(
            select(EmailChangeRequest)
            .where(EmailChangeRequest.cancellation_token == cancellation_token)
            .where(EmailChangeRequest.status == "pending")
        )
        request = result.scalar_one_or_none()

        if not request:
            raise ValueError("Invalid cancellation token")

        # Get user
        result = await self.db.execute(
            select(User).where(User.id == request.user_id)
        )
        user = result.scalar_one()

        # Update request status
        request.status = "cancelled"
        request.cancelled_at = datetime.utcnow()

        # Restore is_verified to true (was set to false on request)
        user.is_verified = True

        # Log security incident (potential account takeover attempt)
        incident = SecurityIncident(
            incident_type="email_change_cancelled",
            severity="medium",
            description=f"Email change cancelled from old email: {request.old_email} → {request.new_email}",
            source_ip=source_ip,
            user_id=user.id,
            status="open",
        )
        self.db.add(incident)

        # Track event
        event = EmailVerificationEvent(
            user_id=user.id,
            email_address=request.old_email,
            event_type="email_change_cancelled",
            event_status="success",
            source_ip=source_ip,
        )
        self.db.add(event)

        await self.db.commit()

        logger.warning(
            "email_change_cancelled",
            user_id=user.id,
            old_email=request.old_email,
            new_email=request.new_email,
            request_id=request.request_id,
            source_ip=source_ip,
        )

        return request
```

---

## 8. Verification Enforcement

### 8.1 Decorator for Endpoint Protection

**File**: `backend/app/api/dependencies.py`

```python
"""
API Dependencies

Includes verification enforcement decorator.
"""

from fastapi import HTTPException, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.core.database import get_async_session
from app.auth.dependencies import get_current_active_user


def require_verified_email(
    current_user: User = Depends(get_current_active_user),
) -> User:
    """
    Dependency that requires user email to be verified.

    Raises:
        HTTPException 403: If user email is not verified

    Usage:
        @router.post("/podcasts")
        async def create_podcast(
            user: User = Depends(require_verified_email),
        ):
            # Only verified users reach this point
            pass

    Example Error Response:
        {
            "detail": {
                "error": "email_not_verified",
                "message": "Please verify your email address before creating podcasts",
                "action": "resend_verification"
            }
        }
    """
    if not current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "email_not_verified",
                "message": "Please verify your email address before creating content",
                "action": "resend_verification",
                "user_email": current_user.email,
            },
        )

    return current_user
```

### 8.2 Apply to Protected Endpoints

**File**: `backend/app/api/v1/podcasts.py`

Update podcast creation endpoint:

```python
@router.post("/", response_model=PodcastResponse, status_code=status.HTTP_201_CREATED)
async def create_podcast(
    podcast_data: PodcastCreateRequest,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_verified_email),  # ✅ ADDED
):
    """
    Create a new podcast (REQUIRES VERIFIED EMAIL).

    Args:
        podcast_data: Podcast creation data
        db: Database session
        current_user: Current authenticated AND VERIFIED user

    Returns:
        PodcastResponse: Created podcast

    Raises:
        HTTPException 403: If email not verified
    """
    # ... existing implementation ...
```

**File**: `backend/app/api/v1/episodes.py`

Update episode generation endpoint:

```python
@router.post("/generate", status_code=status.HTTP_202_ACCEPTED)
async def generate_episode(
    request: EpisodeGenerateRequest,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_verified_email),  # ✅ ADDED
):
    """
    Generate a new episode (REQUIRES VERIFIED EMAIL).

    Args:
        request: Episode generation parameters
        db: Database session
        current_user: Current authenticated AND VERIFIED user

    Returns:
        EpisodeGenerateResponse: Episode ID and status

    Raises:
        HTTPException 403: If email not verified
    """
    # ... existing implementation ...
```

---

## 9. API Endpoints

### 9.1 Resend Verification Email

**File**: `backend/app/api/v1/auth.py`

```python
from app.services.brevo_email_service import BrevoEmailService
from app.services.email_verification_rate_limiter import EmailVerificationRateLimiter

@router.post("/resend-verification", status_code=status.HTTP_200_OK)
async def resend_verification_email(
    request: Request,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_active_user),
):
    """
    Resend email verification email.

    Rate limited: 5 emails per 24 hours (configurable).

    Returns:
        {"message": "Verification email sent"}

    Raises:
        HTTPException 429: If rate limit exceeded
        HTTPException 400: If email already verified
    """
    if current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already verified"
        )

    # Check rate limit
    rate_limiter = EmailVerificationRateLimiter(db)
    allowed, error_message = await rate_limiter.check_verification_rate_limit(
        user_id=current_user.id,
        email=current_user.email,
        source_ip=request.client.host,
    )

    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=error_message
        )

    # Generate verification token
    from app.auth.user_manager import get_user_manager
    user_manager = await anext(get_user_manager())
    token = await user_manager.request_verify(current_user, request=request)

    # Send email
    email_service = BrevoEmailService()
    verification_url = f"{settings.FRONTEND_URL}/auth/verify?token={token}"

    await email_service.send_verification_resend_email(
        user_id=current_user.id,
        email=current_user.email,
        verification_url=verification_url,
        db=db,
        source_ip=request.client.host,
    )

    return {"message": "Verification email sent"}
```

### 9.2 Email Change Request

**File**: `backend/app/api/v1/users.py`

```python
from app.services.email_change_service import EmailChangeService
from app.services.email_verification_rate_limiter import EmailVerificationRateLimiter

@router.post("/me/change-email", status_code=status.HTTP_200_OK)
async def request_email_change(
    request: Request,
    new_email: str,
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_active_user),
):
    """
    Request email change.

    Sends:
    - Verification email to NEW email
    - Notification email to OLD email (with cancellation link)

    User's is_verified set to false immediately.

    Returns:
        {"message": "Email change requested. Please check both emails."}

    Raises:
        HTTPException 429: If rate limit exceeded
        HTTPException 400: If new email same as current
    """
    # Check rate limit
    rate_limiter = EmailVerificationRateLimiter(db)
    allowed, error_message = await rate_limiter.check_email_change_rate_limit(
        user_id=current_user.id,
        email=current_user.email,
        source_ip=request.client.host,
    )

    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=error_message
        )

    # Request email change
    email_service = BrevoEmailService()
    email_change_service = EmailChangeService(db, email_service)

    try:
        await email_change_service.request_email_change(
            user=current_user,
            new_email=new_email,
            source_ip=request.client.host,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    return {
        "message": "Email change requested. Please check both your old and new email addresses."
    }


@router.get("/email-change/verify/{token}", status_code=status.HTTP_200_OK)
async def verify_email_change(
    token: str,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Verify email change (public endpoint - no auth required).

    Args:
        token: Verification token from email link

    Returns:
        {"message": "Email verified successfully"}

    Raises:
        HTTPException 400: If token invalid or expired
    """
    email_service = BrevoEmailService()
    email_change_service = EmailChangeService(db, email_service)

    try:
        user = await email_change_service.verify_email_change(token)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    return {
        "message": "Email verified successfully",
        "email": user.email
    }


@router.get("/email-change/cancel/{token}", status_code=status.HTTP_200_OK)
async def cancel_email_change(
    token: str,
    request: Request,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Cancel email change request (public endpoint).

    Args:
        token: Cancellation token from old email notification

    Returns:
        {"message": "Email change cancelled"}

    Raises:
        HTTPException 400: If token invalid
    """
    email_service = BrevoEmailService()
    email_change_service = EmailChangeService(db, email_service)

    try:
        await email_change_service.cancel_email_change(
            cancellation_token=token,
            source_ip=request.client.host,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    return {"message": "Email change cancelled successfully"}
```

### 9.3 Admin Manual Verification

**File**: `backend/app/api/v1/admin/users.py`

```python
from app.models.security_incident import SecurityIncident
from app.models.email_verification_event import EmailVerificationEvent

@router.post("/{user_id}/verify", status_code=status.HTTP_200_OK)
async def manually_verify_user(
    user_id: int,
    request: Request,
    db: AsyncSession = Depends(get_async_session),
    current_admin: User = Depends(require_admin),  # Existing admin dependency
):
    """
    Manually verify user email (ADMIN ONLY).

    Bypasses rate limits. Logs action to security_incidents.

    Args:
        user_id: User ID to verify
        request: HTTP request
        current_admin: Current admin user

    Returns:
        {"message": "User verified successfully"}

    Raises:
        HTTPException 404: If user not found
    """
    # Get user
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    # Set is_verified to true
    user.is_verified = True

    # Log security incident (admin action)
    incident = SecurityIncident(
        incident_type="admin_manual_verification",
        severity="low",
        description=f"Admin {current_admin.id} ({current_admin.email}) manually verified user {user.id} ({user.email})",
        source_ip=request.client.host,
        user_id=user.id,
        status="closed",
        resolved_by=current_admin.id,
        resolution_notes=f"Manually verified by admin",
    )
    db.add(incident)

    # Track event
    event = EmailVerificationEvent(
        user_id=user.id,
        email_address=user.email,
        event_type="verification_completed",
        event_status="success",
        source_ip=request.client.host,
    )
    db.add(event)

    await db.commit()

    logger.info(
        "admin_manual_verification",
        admin_id=current_admin.id,
        user_id=user.id,
        user_email=user.email,
    )

    return {
        "message": f"User {user.email} verified successfully",
        "user_id": user.id
    }
```

### 9.4 Brevo Webhook Handler

**File**: `backend/app/api/v1/webhooks.py`

```python
from fastapi import APIRouter, Request, Response, status
from app.services.brevo_email_service import BrevoEmailService

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


@router.post("/brevo", status_code=status.HTTP_200_OK)
async def handle_brevo_webhook(
    request: Request,
    db: AsyncSession = Depends(get_async_session),
):
    """
    Handle Brevo webhook events (delivery, bounce, open, etc.).

    Brevo sends webhooks for:
    - delivered: Email successfully delivered
    - soft_bounce / hard_bounce: Delivery failed
    - opened: Email opened by recipient
    - clicked: Link clicked in email

    Webhook payload example:
    {
        "event": "delivered",
        "email": "user@example.com",
        "id": 123,
        "message-id": "brevo-msg-abc123",
        "ts": 1700000000
    }

    Returns:
        200 OK (always, to prevent retries)
    """
    try:
        webhook_data = await request.json()

        email_service = BrevoEmailService()
        await email_service.handle_webhook(webhook_data, db)

        return {"status": "processed"}

    except Exception as e:
        logger.error(
            "brevo_webhook_processing_failed",
            error=str(e),
        )
        # Still return 200 to prevent Brevo from retrying
        return {"status": "error", "message": str(e)}
```

---

## 10. UserManager Integration

Update existing `UserManager` hooks to send emails.

**File**: `backend/app/auth/user_manager.py`

```python
from app.services.brevo_email_service import BrevoEmailService
from app.core.config import settings

class UserManager(IntegerIDMixin, BaseUserManager[User, int]):

    async def on_after_request_verify(
        self, user: User, token: str, request: Optional[Request] = None
    ) -> None:
        """
        Called after email verification is requested.

        Sends verification email via Brevo.
        """
        logger.info(
            "email_verification_requested",
            user_id=user.user_id,
            email=user.email
        )

        # Send verification email
        email_service = BrevoEmailService()
        verification_url = f"{settings.FRONTEND_URL}/auth/verify?token={token}"

        # Get database session
        from app.core.database import get_async_session
        db = await anext(get_async_session())

        await email_service.send_verification_email(
            user_id=user.id,
            email=user.email,
            verification_url=verification_url,
            db=db,
            source_ip=request.client.host if request else None,
            user_agent=request.headers.get("User-Agent") if request else None,
        )
```

---

## 11. Security Incident Logging

All security-relevant events logged to `security_incidents` table:

| Incident Type | Severity | Description |
|---------------|----------|-------------|
| `email_verification_rate_limit` | low | User exceeded verification email rate limit |
| `email_change_cancelled` | medium | Email change cancelled from old email (potential takeover attempt) |
| `admin_manual_verification` | low | Admin manually verified user |
| `suspicious_verification_pattern` | high | 10+ failed verifications in 1 hour |

---

## 12. Testing Strategy

### 12.1 Unit Tests (80%+ Coverage Required)

**File**: `backend/tests/unit/services/test_brevo_email_service.py`

```python
import pytest
from unittest.mock import AsyncMock, patch
from app.services.brevo_email_service import BrevoEmailService

@pytest.mark.asyncio
async def test_send_verification_email_success(db_session, user_factory):
    """Test successful verification email send."""
    user = await user_factory()

    with patch("httpx.AsyncClient.post") as mock_post:
        mock_post.return_value.json.return_value = {"messageId": "brevo-123"}
        mock_post.return_value.raise_for_status = lambda: None

        service = BrevoEmailService(api_key="test-key")
        result = await service.send_verification_email(
            user_id=user.id,
            email=user.email,
            verification_url="https://example.com/verify?token=abc",
            db=db_session,
        )

        assert result is True
        mock_post.assert_called_once()

@pytest.mark.asyncio
async def test_send_verification_email_brevo_api_error(db_session, user_factory):
    """Test email send failure due to Brevo API error."""
    user = await user_factory()

    with patch("httpx.AsyncClient.post") as mock_post:
        mock_post.return_value.raise_for_status.side_effect = httpx.HTTPStatusError(
            "API error", request=None, response=AsyncMock(status_code=400, text="Bad request")
        )

        service = BrevoEmailService(api_key="test-key")
        result = await service.send_verification_email(
            user_id=user.id,
            email=user.email,
            verification_url="https://example.com/verify?token=abc",
            db=db_session,
        )

        assert result is False

        # Verify failure event logged
        from app.models.email_verification_event import EmailVerificationEvent
        result = await db_session.execute(
            select(EmailVerificationEvent).where(EmailVerificationEvent.user_id == user.id)
        )
        event = result.scalar_one()
        assert event.event_status == "failure"
```

**File**: `backend/tests/unit/services/test_email_verification_rate_limiter.py`

```python
@pytest.mark.asyncio
async def test_rate_limit_exceeded(db_session, user_factory):
    """Test rate limit enforcement."""
    user = await user_factory()

    # Create 5 verification events (default limit)
    for i in range(5):
        event = EmailVerificationEvent(
            user_id=user.id,
            email_address=user.email,
            event_type="verification_email_sent",
            event_status="success",
        )
        db_session.add(event)
    await db_session.commit()

    # Check rate limit
    limiter = EmailVerificationRateLimiter(db_session)
    allowed, error = await limiter.check_verification_rate_limit(
        user_id=user.id,
        email=user.email,
    )

    assert allowed is False
    assert "limit of 5" in error

@pytest.mark.asyncio
async def test_admin_override_bypasses_rate_limit(db_session, user_factory):
    """Test admin override bypasses rate limit."""
    user = await user_factory()

    # Create 10 verification events (well over limit)
    for i in range(10):
        event = EmailVerificationEvent(
            user_id=user.id,
            email_address=user.email,
            event_type="verification_email_sent",
            event_status="success",
        )
        db_session.add(event)
    await db_session.commit()

    # Check with admin override
    limiter = EmailVerificationRateLimiter(db_session)
    allowed, error = await limiter.check_verification_rate_limit(
        user_id=user.id,
        email=user.email,
        is_admin_override=True,
    )

    assert allowed is True
    assert error is None
```

### 12.2 Integration Tests

**File**: `backend/tests/integration/api/test_email_verification_endpoints.py`

```python
@pytest.mark.asyncio
async def test_resend_verification_email_success(async_client, user_factory):
    """Test resend verification email endpoint."""
    user = await user_factory(is_verified=False)

    with patch.object(BrevoEmailService, "send_verification_resend_email", return_value=True):
        response = await async_client.post(
            "/api/v1/auth/resend-verification",
            headers={"Authorization": f"Bearer {user.token}"},
        )

        assert response.status_code == 200
        assert "Verification email sent" in response.json()["message"]

@pytest.mark.asyncio
async def test_create_podcast_requires_verified_email(async_client, user_factory):
    """Test that unverified users cannot create podcasts."""
    user = await user_factory(is_verified=False)

    response = await async_client.post(
        "/api/v1/podcasts",
        json={"title": "Test Podcast", ...},
        headers={"Authorization": f"Bearer {user.token}"},
    )

    assert response.status_code == 403
    assert response.json()["detail"]["error"] == "email_not_verified"
```

---

## 13. Configuration & Deployment

### 13.1 Environment Variables

```bash
# Brevo Email Service
BREVO_API_KEY=your_brevo_api_key_here
BREVO_FROM_EMAIL=noreply@podforger.com
BREVO_FROM_NAME=PodForger

# Frontend URL (for verification links)
FRONTEND_URL=https://podforger.com
```

### 13.2 Deployment Checklist

- [ ] Obtain Brevo API key from https://app.brevo.com/
- [ ] Configure BREVO_API_KEY in `.env` (production)
- [ ] Set FRONTEND_URL to production domain
- [ ] Configure Brevo webhook URL: `https://podforger.com/api/v1/webhooks/brevo`
- [ ] Test email delivery in staging environment
- [ ] Verify rate limits work as expected
- [ ] Test admin manual verification flow

---

## 14. Risks & Mitigations

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| **Brevo API downtime** | MEDIUM | HIGH | Graceful degradation: log error, allow registration, retry email send |
| **Email deliverability issues** | MEDIUM | MEDIUM | Monitor bounce/open rates via Brevo dashboard, implement retry logic |
| **Rate limit too strict** | LOW | MEDIUM | Configurable via `podforger_config`, admin can adjust without deployment |
| **Users lose access during email change** | LOW | HIGH | Keep old email active until new email verified, send notification to old email |

---

**Document Version**: 1.0
**Last Updated**: 2025-11-18
**Dependencies**: Part 1 (Database) must be completed first
**Next Steps**: Proceed to Part 3 (Frontend UI) after backend approval
