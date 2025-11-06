# DD-14 Phase 1: Email Delivery Integration

**Phase:** 1 of 5
**Document Version:** 1.0
**Created:** 2025-11-06
**Status:** 🟡 Planning
**Priority:** 🔴 Critical
**Estimated Effort:** 1-2 weeks
**Prerequisites:** None (Foundation phase)

---

## Table of Contents

1. [Overview](#overview)
2. [Current State Analysis](#current-state-analysis)
3. [Technical Requirements](#technical-requirements)
4. [Architecture Design](#architecture-design)
5. [Implementation Plan](#implementation-plan)
6. [TDD Workflow](#tdd-workflow)
7. [Testing Strategy](#testing-strategy)
8. [Monitoring & Observability](#monitoring--observability)
9. [Deployment Procedure](#deployment-procedure)
10. [Rollback Procedures](#rollback-procedures)
11. [Acceptance Criteria](#acceptance-criteria)

---

## Overview

### Purpose

Implement production-ready email delivery infrastructure to enable:
- Password reset email delivery
- Email verification for new user registrations
- Welcome emails for new users
- Foundation for future notification features

### Current Problem

The authentication system has incomplete email workflows:
- `user_manager.py` has TODO comments for email sending
- Password reset tokens are generated but never delivered
- Email verification tokens are generated but never sent
- Users cannot recover forgotten passwords

### Solution Approach

Integrate professional email delivery service (SendGrid or AWS SES) with:
- Robust email service layer
- HTML email templates using Jinja2
- Retry logic and error handling
- Delivery tracking and monitoring
- Comprehensive test coverage (80%+)

---

## Current State Analysis

### Existing Infrastructure

**Location:** `backend/app/auth/user_manager.py`

```python
class UserManager(IntegerIDMixin, BaseUserManager[User, int]):
    reset_password_token_secret = settings.SECRET_KEY
    verification_token_secret = settings.SECRET_KEY

    async def on_after_forgot_password(
        self, user: User, token: str, request: Optional[Request] = None
    ):
        # TODO: Send email with reset token
        logger.info("password_reset_requested", user_id=user.id)

    async def on_after_request_verify(
        self, user: User, token: str, request: Optional[Request] = None
    ):
        # TODO: Send email with verification token
        logger.info("email_verification_requested", user_id=user.id)

    async def on_after_register(
        self, user: User, request: Optional[Request] = None
    ):
        logger.info("user_registered", user_id=user.id, email=user.email)
```

**Gaps:**
- ❌ No email delivery mechanism
- ❌ No email templates
- ❌ No retry logic for failed sends
- ❌ No delivery tracking
- ✅ Token generation works (FastAPI-Users handles this)

### Database Schema (No Changes Required)

The `users` table already has necessary fields:
- `email` - VARCHAR(255), UNIQUE, NOT NULL
- `verification_token` - VARCHAR(255), NULLABLE
- `reset_token` - VARCHAR(255), NULLABLE
- `reset_token_exp` - TIMESTAMP, NULLABLE
- `is_verified` - BOOLEAN, DEFAULT FALSE

**Conclusion:** No database migration needed for Phase 1.

---

## Technical Requirements

### Functional Requirements

| ID | Requirement | Priority | Acceptance Criteria |
|----|-------------|----------|---------------------|
| FR-1.1 | Send password reset emails | 🔴 Critical | Email delivered within 30 seconds, contains valid reset link |
| FR-1.2 | Send email verification emails | 🔴 Critical | Email delivered within 30 seconds, contains valid verification link |
| FR-1.3 | Send welcome emails to new users | 🟡 Medium | Email delivered within 60 seconds, professional branding |
| FR-1.4 | Retry failed email deliveries | 🟡 Medium | 3 retry attempts with exponential backoff |
| FR-1.5 | Track email delivery status | 🟢 Low | Log success/failure in audit logs |
| FR-1.6 | Support HTML and plain text | 🟡 Medium | Both formats available for email clients |

### Non-Functional Requirements

| ID | Requirement | Target | Measurement |
|----|-------------|--------|-------------|
| NFR-1.1 | Email delivery latency | <30s (p95) | Prometheus histogram |
| NFR-1.2 | Email delivery success rate | >99% | Prometheus counter |
| NFR-1.3 | Template rendering performance | <100ms | Timed in tests |
| NFR-1.4 | Test coverage | ≥80% | pytest-cov report |
| NFR-1.5 | Concurrent email sending | 100 emails/minute | Load testing |

### Security Requirements

| ID | Requirement | Implementation |
|----|-------------|----------------|
| SR-1.1 | Secure API key storage | Environment variables only, never in code |
| SR-1.2 | No sensitive data in logs | Mask email addresses (show first 3 chars only) |
| SR-1.3 | Token security in emails | Use HTTPS URLs only, tokens in query params (FastAPI-Users standard) |
| SR-1.4 | Rate limiting on email sends | Max 5 emails per user per hour (prevent abuse) |
| SR-1.5 | Email content sanitization | Escape all user-provided content in templates |

---

## Architecture Design

### System Context Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                       PodForge Backend                       │
│                                                               │
│  ┌──────────────┐         ┌─────────────────┐               │
│  │              │         │                 │               │
│  │ Auth Routes  │────────▶│  User Manager   │               │
│  │              │         │                 │               │
│  └──────────────┘         └────────┬────────┘               │
│                                     │                        │
│                                     │ on_after_forgot_password
│                                     │ on_after_request_verify │
│                                     │ on_after_register       │
│                                     ▼                        │
│                          ┌─────────────────┐                │
│                          │                 │                │
│                          │  Email Service  │                │
│                          │                 │                │
│                          └────────┬────────┘                │
│                                   │                         │
└───────────────────────────────────┼─────────────────────────┘
                                    │
                                    │ HTTPS/TLS
                                    ▼
                    ┌───────────────────────────┐
                    │   SendGrid / AWS SES      │
                    │   (Email Delivery API)    │
                    └───────────────────────────┘
```

### Component Design

#### 1. Email Service (`backend/app/services/email_service.py`)

**Responsibilities:**
- Abstract email delivery provider (SendGrid, AWS SES, or future providers)
- Template rendering with Jinja2
- Retry logic with exponential backoff
- Delivery tracking and logging
- Error handling and fallback

**Interface:**

```python
class EmailService:
    """
    Email delivery service with provider abstraction.

    Supports SendGrid and AWS SES backends with automatic
    retry logic, delivery tracking, and comprehensive error handling.
    """

    async def send_email(
        self,
        to_email: str,
        subject: str,
        template_name: str,
        template_context: dict,
        *,
        retry_count: int = 3,
        timeout: int = 30,
    ) -> EmailDeliveryResult:
        """
        Send email using configured provider.

        Args:
            to_email: Recipient email address
            subject: Email subject line
            template_name: Template filename (without extension)
            template_context: Variables for template rendering
            retry_count: Number of retry attempts (default: 3)
            timeout: Request timeout in seconds (default: 30)

        Returns:
            EmailDeliveryResult with status, message_id, and metadata

        Raises:
            EmailDeliveryError: If delivery fails after all retries
            EmailTemplateError: If template rendering fails
            EmailValidationError: If email address is invalid

        Example:
            >>> result = await email_service.send_email(
            ...     to_email="user@example.com",
            ...     subject="Reset Your Password",
            ...     template_name="password_reset",
            ...     template_context={
            ...         "user_name": "John Doe",
            ...         "reset_link": "https://example.com/reset?token=abc123",
            ...         "expiry_hours": 24,
            ...     }
            ... )
            >>> print(result.status)
            "delivered"
        """

    async def send_password_reset_email(
        self,
        user: User,
        reset_token: str,
        expiry_hours: int = 24,
    ) -> EmailDeliveryResult:
        """Send password reset email with reset link."""

    async def send_verification_email(
        self,
        user: User,
        verification_token: str,
    ) -> EmailDeliveryResult:
        """Send email verification link."""

    async def send_welcome_email(
        self,
        user: User,
    ) -> EmailDeliveryResult:
        """Send welcome email to newly registered user."""
```

#### 2. Email Provider Interface

**Abstract Base Class:**

```python
from abc import ABC, abstractmethod

class EmailProvider(ABC):
    """Abstract base class for email delivery providers."""

    @abstractmethod
    async def send(
        self,
        to_email: str,
        from_email: str,
        subject: str,
        html_content: str,
        text_content: str,
        **kwargs,
    ) -> dict:
        """
        Send email via provider API.

        Returns:
            Dict with keys: message_id, status, provider_metadata
        """
        pass

    @abstractmethod
    async def verify_configuration(self) -> bool:
        """Verify provider API credentials and configuration."""
        pass
```

#### 3. Provider Implementations

**SendGrid Provider:**

```python
class SendGridProvider(EmailProvider):
    """SendGrid email delivery provider."""

    def __init__(self, api_key: str, from_email: str):
        self.api_key = api_key
        self.from_email = from_email
        self.client = SendGridAPIClient(api_key)

    async def send(
        self,
        to_email: str,
        from_email: str,
        subject: str,
        html_content: str,
        text_content: str,
        **kwargs,
    ) -> dict:
        """Send via SendGrid API v3."""
        # Implementation details in code section
```

**AWS SES Provider:**

```python
class AWSProvider(EmailProvider):
    """AWS SES email delivery provider."""

    def __init__(
        self,
        aws_access_key_id: str,
        aws_secret_access_key: str,
        aws_region: str,
        from_email: str,
    ):
        self.client = boto3.client(
            'ses',
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
            region_name=aws_region,
        )
        self.from_email = from_email

    async def send(
        self,
        to_email: str,
        from_email: str,
        subject: str,
        html_content: str,
        text_content: str,
        **kwargs,
    ) -> dict:
        """Send via AWS SES API."""
        # Implementation details in code section
```

#### 4. Email Templates (`backend/app/templates/email/`)

**Template Structure:**

```
backend/app/templates/email/
├── base.html                    # Base template with header/footer
├── password_reset.html          # Password reset email
├── password_reset.txt           # Plain text version
├── email_verification.html      # Email verification email
├── email_verification.txt       # Plain text version
├── welcome.html                 # Welcome email for new users
├── welcome.txt                  # Plain text version
└── components/
    ├── header.html              # Email header component
    ├── footer.html              # Email footer component
    └── button.html              # CTA button component
```

**Base Template Example:**

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ subject }}</title>
    <style>
        /* Inline styles for email client compatibility */
        body {
            font-family: Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 600px;
            margin: 0 auto;
            padding: 20px;
        }
        .header {
            background: #4F46E5;
            color: white;
            padding: 20px;
            text-align: center;
        }
        .content {
            padding: 30px;
            background: #f9fafb;
        }
        .button {
            display: inline-block;
            padding: 12px 24px;
            background: #4F46E5;
            color: white;
            text-decoration: none;
            border-radius: 6px;
            margin: 20px 0;
        }
        .footer {
            padding: 20px;
            text-align: center;
            color: #6b7280;
            font-size: 14px;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🎙️ PodForger</h1>
    </div>

    <div class="content">
        {% block content %}{% endblock %}
    </div>

    <div class="footer">
        <p>© 2025 PodForger. All rights reserved.</p>
        <p>
            You're receiving this email because you have a PodForger account.
            If you didn't request this, please ignore this email.
        </p>
    </div>
</body>
</html>
```

---

## Implementation Plan

### Task Breakdown (TDD-Driven)

#### Task 1.1: Email Provider Interface (2 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/unit/services/test_email_provider.py`:

```python
import pytest
from app.services.email.provider import EmailProvider

class MockEmailProvider(EmailProvider):
    """Mock provider for testing abstract interface."""

    async def send(self, to_email, from_email, subject, html_content, text_content, **kwargs):
        return {"message_id": "test-123", "status": "sent"}

    async def verify_configuration(self):
        return True

@pytest.mark.asyncio
async def test_email_provider_interface_requires_send_method():
    """Should enforce send method implementation"""
    # Attempt to instantiate without implementing send
    with pytest.raises(TypeError):
        class InvalidProvider(EmailProvider):
            async def verify_configuration(self):
                return True

        InvalidProvider()

@pytest.mark.asyncio
async def test_email_provider_send_returns_message_id():
    """Should return message_id after sending"""
    provider = MockEmailProvider()
    result = await provider.send(
        to_email="test@example.com",
        from_email="noreply@podforger.com",
        subject="Test",
        html_content="<p>Test</p>",
        text_content="Test",
    )

    assert "message_id" in result
    assert result["status"] == "sent"
```

**🟢 GREEN - Implement Interface:**

Create `backend/app/services/email/provider.py`:

```python
from abc import ABC, abstractmethod
from typing import Dict, Any

class EmailProvider(ABC):
    """Abstract base class for email delivery providers."""

    @abstractmethod
    async def send(
        self,
        to_email: str,
        from_email: str,
        subject: str,
        html_content: str,
        text_content: str,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        Send email via provider API.

        Returns:
            Dict with keys: message_id, status, provider_metadata
        """
        pass

    @abstractmethod
    async def verify_configuration(self) -> bool:
        """Verify provider API credentials and configuration."""
        pass
```

**🔵 REFACTOR:**
- Add type hints
- Add docstrings
- Verify tests still pass

---

#### Task 1.2: SendGrid Provider Implementation (4 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/unit/services/test_sendgrid_provider.py`:

```python
import pytest
from unittest.mock import AsyncMock, patch
from app.services.email.sendgrid_provider import SendGridProvider
from app.services.email.exceptions import EmailDeliveryError

@pytest.mark.asyncio
async def test_sendgrid_provider_sends_email_successfully():
    """Should send email via SendGrid API and return message_id"""
    provider = SendGridProvider(
        api_key="test-api-key",
        from_email="noreply@podforger.com"
    )

    # Mock SendGrid API client
    with patch.object(provider.client, 'send') as mock_send:
        mock_send.return_value.status_code = 202
        mock_send.return_value.headers = {'X-Message-Id': 'sg-msg-123'}

        result = await provider.send(
            to_email="user@example.com",
            from_email="noreply@podforger.com",
            subject="Test Email",
            html_content="<p>Test content</p>",
            text_content="Test content",
        )

        assert result["status"] == "sent"
        assert result["message_id"] == "sg-msg-123"
        assert result["provider"] == "sendgrid"
        mock_send.assert_called_once()

@pytest.mark.asyncio
async def test_sendgrid_provider_handles_api_error():
    """Should raise EmailDeliveryError on API failure"""
    provider = SendGridProvider(
        api_key="invalid-key",
        from_email="noreply@podforger.com"
    )

    with patch.object(provider.client, 'send') as mock_send:
        mock_send.side_effect = Exception("API Error: Unauthorized")

        with pytest.raises(EmailDeliveryError) as exc_info:
            await provider.send(
                to_email="user@example.com",
                from_email="noreply@podforger.com",
                subject="Test",
                html_content="<p>Test</p>",
                text_content="Test",
            )

        assert "SendGrid API error" in str(exc_info.value)

@pytest.mark.asyncio
async def test_sendgrid_provider_validates_email_format():
    """Should validate email address format before sending"""
    provider = SendGridProvider(
        api_key="test-key",
        from_email="noreply@podforger.com"
    )

    with pytest.raises(EmailDeliveryError, match="Invalid email"):
        await provider.send(
            to_email="not-an-email",
            from_email="noreply@podforger.com",
            subject="Test",
            html_content="<p>Test</p>",
            text_content="Test",
        )
```

**🟢 GREEN - Implement SendGrid Provider:**

Create `backend/app/services/email/sendgrid_provider.py`:

```python
import re
from typing import Dict, Any
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To, Content

from app.services.email.provider import EmailProvider
from app.services.email.exceptions import EmailDeliveryError

class SendGridProvider(EmailProvider):
    """SendGrid email delivery provider using API v3."""

    EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')

    def __init__(self, api_key: str, from_email: str):
        """
        Initialize SendGrid provider.

        Args:
            api_key: SendGrid API key
            from_email: Default sender email address
        """
        self.api_key = api_key
        self.from_email = from_email
        self.client = SendGridAPIClient(api_key)

    def _validate_email(self, email: str) -> None:
        """Validate email address format."""
        if not self.EMAIL_REGEX.match(email):
            raise EmailDeliveryError(f"Invalid email format: {email}")

    async def send(
        self,
        to_email: str,
        from_email: str,
        subject: str,
        html_content: str,
        text_content: str,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        Send email via SendGrid API.

        Returns:
            Dict with message_id, status, and provider metadata

        Raises:
            EmailDeliveryError: If sending fails
        """
        try:
            # Validate email addresses
            self._validate_email(to_email)
            self._validate_email(from_email)

            # Construct email
            message = Mail(
                from_email=Email(from_email),
                to_emails=To(to_email),
                subject=subject,
                plain_text_content=Content("text/plain", text_content),
                html_content=Content("text/html", html_content),
            )

            # Send via API
            response = self.client.send(message)

            # Extract message ID from headers
            message_id = response.headers.get('X-Message-Id', 'unknown')

            return {
                "message_id": message_id,
                "status": "sent" if response.status_code == 202 else "failed",
                "provider": "sendgrid",
                "status_code": response.status_code,
            }

        except Exception as e:
            raise EmailDeliveryError(f"SendGrid API error: {str(e)}") from e

    async def verify_configuration(self) -> bool:
        """Verify SendGrid API credentials."""
        try:
            # Test API key by fetching sender verification status
            response = self.client.client.verified_senders.get()
            return response.status_code == 200
        except Exception:
            return False
```

**🔵 REFACTOR:**
- Extract email validation to utility function
- Add logging for debugging
- Verify all tests pass

---

#### Task 1.3: AWS SES Provider Implementation (4 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/unit/services/test_aws_ses_provider.py`:

```python
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from botocore.exceptions import ClientError
from app.services.email.aws_ses_provider import AWSProvider
from app.services.email.exceptions import EmailDeliveryError

@pytest.mark.asyncio
async def test_aws_ses_provider_sends_email_successfully():
    """Should send email via AWS SES and return message_id"""
    provider = AWSProvider(
        aws_access_key_id="test-access-key",
        aws_secret_access_key="test-secret-key",
        aws_region="us-east-1",
        from_email="noreply@podforger.com"
    )

    mock_response = {
        'MessageId': 'ses-msg-123',
        'ResponseMetadata': {'HTTPStatusCode': 200}
    }

    with patch.object(provider.client, 'send_email', return_value=mock_response):
        result = await provider.send(
            to_email="user@example.com",
            from_email="noreply@podforger.com",
            subject="Test Email",
            html_content="<p>Test content</p>",
            text_content="Test content",
        )

        assert result["status"] == "sent"
        assert result["message_id"] == "ses-msg-123"
        assert result["provider"] == "aws_ses"

@pytest.mark.asyncio
async def test_aws_ses_provider_handles_throttling():
    """Should raise EmailDeliveryError on throttling"""
    provider = AWSProvider(
        aws_access_key_id="test-key",
        aws_secret_access_key="test-secret",
        aws_region="us-east-1",
        from_email="noreply@podforger.com"
    )

    error = ClientError(
        {'Error': {'Code': 'Throttling', 'Message': 'Rate exceeded'}},
        'SendEmail'
    )

    with patch.object(provider.client, 'send_email', side_effect=error):
        with pytest.raises(EmailDeliveryError, match="Rate exceeded"):
            await provider.send(
                to_email="user@example.com",
                from_email="noreply@podforger.com",
                subject="Test",
                html_content="<p>Test</p>",
                text_content="Test",
            )
```

**🟢 GREEN - Implement AWS SES Provider:**

Create `backend/app/services/email/aws_ses_provider.py`:

```python
import boto3
from botocore.exceptions import ClientError
from typing import Dict, Any

from app.services.email.provider import EmailProvider
from app.services.email.exceptions import EmailDeliveryError

class AWSProvider(EmailProvider):
    """AWS SES email delivery provider."""

    def __init__(
        self,
        aws_access_key_id: str,
        aws_secret_access_key: str,
        aws_region: str,
        from_email: str,
    ):
        """
        Initialize AWS SES provider.

        Args:
            aws_access_key_id: AWS access key
            aws_secret_access_key: AWS secret key
            aws_region: AWS region (e.g., 'us-east-1')
            from_email: Default sender email address
        """
        self.client = boto3.client(
            'ses',
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
            region_name=aws_region,
        )
        self.from_email = from_email
        self.region = aws_region

    async def send(
        self,
        to_email: str,
        from_email: str,
        subject: str,
        html_content: str,
        text_content: str,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        Send email via AWS SES API.

        Returns:
            Dict with message_id, status, and provider metadata

        Raises:
            EmailDeliveryError: If sending fails
        """
        try:
            response = self.client.send_email(
                Source=from_email,
                Destination={'ToAddresses': [to_email]},
                Message={
                    'Subject': {'Data': subject, 'Charset': 'UTF-8'},
                    'Body': {
                        'Text': {'Data': text_content, 'Charset': 'UTF-8'},
                        'Html': {'Data': html_content, 'Charset': 'UTF-8'},
                    }
                }
            )

            return {
                "message_id": response['MessageId'],
                "status": "sent",
                "provider": "aws_ses",
                "region": self.region,
            }

        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            raise EmailDeliveryError(
                f"AWS SES error [{error_code}]: {error_message}"
            ) from e
        except Exception as e:
            raise EmailDeliveryError(f"AWS SES unexpected error: {str(e)}") from e

    async def verify_configuration(self) -> bool:
        """Verify AWS SES configuration."""
        try:
            # Test credentials by getting send quota
            self.client.get_send_quota()
            return True
        except Exception:
            return False
```

---

#### Task 1.4: Email Service with Template Rendering (6 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/unit/services/test_email_service.py`:

```python
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.email_service import EmailService
from app.models.user import User
from app.services.email.exceptions import EmailTemplateError

@pytest.fixture
def mock_email_provider():
    """Mock email provider for testing."""
    provider = AsyncMock()
    provider.send.return_value = {
        "message_id": "test-msg-123",
        "status": "sent",
        "provider": "test",
    }
    return provider

@pytest.fixture
def email_service(mock_email_provider):
    """Email service with mock provider."""
    service = EmailService(
        provider=mock_email_provider,
        from_email="noreply@podforger.com",
        frontend_url="http://localhost:3000",
    )
    return service

@pytest.mark.asyncio
async def test_send_password_reset_email(email_service, mock_email_provider):
    """Should render template and send password reset email"""
    user = User(
        id=1,
        email="user@example.com",
        first_name="John",
        last_name="Doe",
    )

    result = await email_service.send_password_reset_email(
        user=user,
        reset_token="abc123xyz",
        expiry_hours=24,
    )

    assert result.status == "sent"
    assert result.message_id == "test-msg-123"

    # Verify provider.send was called with correct arguments
    mock_email_provider.send.assert_called_once()
    call_kwargs = mock_email_provider.send.call_args[1]

    assert call_kwargs['to_email'] == "user@example.com"
    assert call_kwargs['subject'] == "Reset Your Password - PodForger"
    assert "abc123xyz" in call_kwargs['html_content']
    assert "John" in call_kwargs['html_content']

@pytest.mark.asyncio
async def test_send_email_with_invalid_template(email_service):
    """Should raise EmailTemplateError for non-existent template"""
    with pytest.raises(EmailTemplateError, match="Template not found"):
        await email_service.send_email(
            to_email="user@example.com",
            subject="Test",
            template_name="non_existent_template",
            template_context={},
        )

@pytest.mark.asyncio
async def test_send_email_retries_on_failure(email_service, mock_email_provider):
    """Should retry failed email deliveries with exponential backoff"""
    # First two attempts fail, third succeeds
    mock_email_provider.send.side_effect = [
        Exception("Network error"),
        Exception("Network error"),
        {"message_id": "msg-123", "status": "sent", "provider": "test"},
    ]

    result = await email_service.send_email(
        to_email="user@example.com",
        subject="Test",
        template_name="welcome",
        template_context={"user_name": "John"},
        retry_count=3,
    )

    assert result.status == "sent"
    assert mock_email_provider.send.call_count == 3

@pytest.mark.asyncio
async def test_send_email_masks_email_in_logs(email_service, caplog):
    """Should mask email addresses in log output"""
    user = User(id=1, email="sensitive@example.com", first_name="John")

    await email_service.send_welcome_email(user)

    # Email should be masked as "sen***@example.com" in logs
    assert "sensitive@example.com" not in caplog.text
    assert "sen***@" in caplog.text or "user_id=1" in caplog.text
```

**🟢 GREEN - Implement Email Service:**

Create `backend/app/services/email_service.py`:

```python
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any
from jinja2 import Environment, FileSystemLoader, TemplateNotFound
from pydantic import BaseModel

from app.services.email.provider import EmailProvider
from app.services.email.exceptions import EmailDeliveryError, EmailTemplateError
from app.models.user import User
from app.core.logging import get_logger

logger = get_logger(__name__)

class EmailDeliveryResult(BaseModel):
    """Result of email delivery attempt."""
    status: str  # 'sent', 'failed'
    message_id: str
    provider: str
    attempts: int = 1
    error: Optional[str] = None

class EmailService:
    """
    Email delivery service with template rendering and retry logic.

    Abstracts email provider and provides high-level methods for
    sending password reset, verification, and welcome emails.
    """

    def __init__(
        self,
        provider: EmailProvider,
        from_email: str,
        frontend_url: str,
        template_dir: Optional[Path] = None,
    ):
        """
        Initialize email service.

        Args:
            provider: Email delivery provider (SendGrid, AWS SES, etc.)
            from_email: Default sender email address
            frontend_url: Base URL for frontend (for links in emails)
            template_dir: Path to email templates (defaults to app/templates/email)
        """
        self.provider = provider
        self.from_email = from_email
        self.frontend_url = frontend_url.rstrip('/')

        # Initialize Jinja2 template engine
        if template_dir is None:
            template_dir = Path(__file__).parent.parent / "templates" / "email"

        self.template_env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=True,
        )

    def _mask_email(self, email: str) -> str:
        """Mask email address for logging (show first 3 chars only)."""
        if '@' not in email:
            return "***"
        local, domain = email.split('@', 1)
        masked_local = local[:3] + '***' if len(local) > 3 else '***'
        return f"{masked_local}@{domain}"

    def _render_template(self, template_name: str, context: Dict[str, Any]) -> tuple[str, str]:
        """
        Render HTML and text email templates.

        Returns:
            Tuple of (html_content, text_content)

        Raises:
            EmailTemplateError: If template not found or rendering fails
        """
        try:
            # Render HTML version
            html_template = self.template_env.get_template(f"{template_name}.html")
            html_content = html_template.render(**context)

            # Render plain text version
            text_template = self.template_env.get_template(f"{template_name}.txt")
            text_content = text_template.render(**context)

            return html_content, text_content

        except TemplateNotFound as e:
            raise EmailTemplateError(f"Template not found: {template_name}") from e
        except Exception as e:
            raise EmailTemplateError(f"Template rendering error: {str(e)}") from e

    async def send_email(
        self,
        to_email: str,
        subject: str,
        template_name: str,
        template_context: Dict[str, Any],
        *,
        retry_count: int = 3,
        timeout: int = 30,
    ) -> EmailDeliveryResult:
        """
        Send email using configured provider.

        Implements retry logic with exponential backoff.
        """
        masked_email = self._mask_email(to_email)
        logger.info(
            "email_send_requested",
            to_email=masked_email,
            template=template_name,
        )

        # Render templates
        try:
            html_content, text_content = self._render_template(
                template_name, template_context
            )
        except EmailTemplateError as e:
            logger.error("email_template_error", error=str(e), template=template_name)
            raise

        # Retry loop with exponential backoff
        last_error = None
        for attempt in range(1, retry_count + 1):
            try:
                result = await self.provider.send(
                    to_email=to_email,
                    from_email=self.from_email,
                    subject=subject,
                    html_content=html_content,
                    text_content=text_content,
                )

                logger.info(
                    "email_sent_successfully",
                    to_email=masked_email,
                    message_id=result["message_id"],
                    provider=result["provider"],
                    attempts=attempt,
                )

                return EmailDeliveryResult(
                    status="sent",
                    message_id=result["message_id"],
                    provider=result["provider"],
                    attempts=attempt,
                )

            except Exception as e:
                last_error = e
                logger.warning(
                    "email_send_attempt_failed",
                    to_email=masked_email,
                    attempt=attempt,
                    max_attempts=retry_count,
                    error=str(e),
                )

                # Wait before retry (exponential backoff: 1s, 2s, 4s)
                if attempt < retry_count:
                    await asyncio.sleep(2 ** (attempt - 1))

        # All retries failed
        logger.error(
            "email_send_failed",
            to_email=masked_email,
            attempts=retry_count,
            error=str(last_error),
        )

        return EmailDeliveryResult(
            status="failed",
            message_id="",
            provider=self.provider.__class__.__name__,
            attempts=retry_count,
            error=str(last_error),
        )

    async def send_password_reset_email(
        self,
        user: User,
        reset_token: str,
        expiry_hours: int = 24,
    ) -> EmailDeliveryResult:
        """
        Send password reset email with reset link.

        Args:
            user: User requesting password reset
            reset_token: Password reset token from FastAPI-Users
            expiry_hours: Token expiry time in hours

        Returns:
            EmailDeliveryResult with delivery status
        """
        reset_link = f"{self.frontend_url}/reset-password?token={reset_token}"

        return await self.send_email(
            to_email=user.email,
            subject="Reset Your Password - PodForger",
            template_name="password_reset",
            template_context={
                "user_name": user.first_name or user.email.split('@')[0],
                "reset_link": reset_link,
                "expiry_hours": expiry_hours,
            },
        )

    async def send_verification_email(
        self,
        user: User,
        verification_token: str,
    ) -> EmailDeliveryResult:
        """
        Send email verification link.

        Args:
            user: User to verify
            verification_token: Verification token from FastAPI-Users

        Returns:
            EmailDeliveryResult with delivery status
        """
        verification_link = f"{self.frontend_url}/verify-email?token={verification_token}"

        return await self.send_email(
            to_email=user.email,
            subject="Verify Your Email - PodForger",
            template_name="email_verification",
            template_context={
                "user_name": user.first_name or user.email.split('@')[0],
                "verification_link": verification_link,
            },
        )

    async def send_welcome_email(
        self,
        user: User,
    ) -> EmailDeliveryResult:
        """
        Send welcome email to newly registered user.

        Args:
            user: Newly registered user

        Returns:
            EmailDeliveryResult with delivery status
        """
        return await self.send_email(
            to_email=user.email,
            subject="Welcome to PodForger! 🎙️",
            template_name="welcome",
            template_context={
                "user_name": user.first_name or user.email.split('@')[0],
                "dashboard_link": f"{self.frontend_url}/dashboard",
            },
        )
```

---

#### Task 1.5: Email Templates Creation (3 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/unit/templates/test_email_templates.py`:

```python
import pytest
from jinja2 import Environment, FileSystemLoader
from pathlib import Path

@pytest.fixture
def template_env():
    """Jinja2 environment for email templates."""
    template_dir = Path(__file__).parent.parent.parent / "app" / "templates" / "email"
    return Environment(loader=FileSystemLoader(str(template_dir)))

def test_password_reset_template_exists(template_env):
    """Should have password_reset.html template"""
    template = template_env.get_template("password_reset.html")
    assert template is not None

def test_password_reset_template_renders_correctly(template_env):
    """Should render password reset email with all variables"""
    template = template_env.get_template("password_reset.html")

    rendered = template.render(
        user_name="John Doe",
        reset_link="https://example.com/reset?token=abc123",
        expiry_hours=24,
    )

    assert "John Doe" in rendered
    assert "https://example.com/reset?token=abc123" in rendered
    assert "24" in rendered or "24 hours" in rendered

def test_email_verification_template_exists(template_env):
    """Should have email_verification.html template"""
    template = template_env.get_template("email_verification.html")
    assert template is not None

def test_welcome_template_exists(template_env):
    """Should have welcome.html template"""
    template = template_env.get_template("welcome.html")
    assert template is not None

def test_all_templates_have_plain_text_versions(template_env):
    """Should have .txt versions for all .html templates"""
    templates = ["password_reset", "email_verification", "welcome"]

    for template_name in templates:
        html_template = template_env.get_template(f"{template_name}.html")
        txt_template = template_env.get_template(f"{template_name}.txt")

        assert html_template is not None
        assert txt_template is not None
```

**🟢 GREEN - Create Email Templates:**

Create `backend/app/templates/email/password_reset.html`:

```html
{% extends "base.html" %}

{% block content %}
<h2>Reset Your Password</h2>

<p>Hi {{ user_name }},</p>

<p>
    We received a request to reset your password for your PodForger account.
    Click the button below to create a new password:
</p>

<p style="text-align: center;">
    <a href="{{ reset_link }}" class="button">Reset Password</a>
</p>

<p>
    This link will expire in <strong>{{ expiry_hours }} hours</strong>.
    If you didn't request a password reset, you can safely ignore this email.
</p>

<p style="color: #6b7280; font-size: 14px; margin-top: 30px;">
    If the button doesn't work, copy and paste this link into your browser:<br>
    <a href="{{ reset_link }}" style="color: #4F46E5;">{{ reset_link }}</a>
</p>
{% endblock %}
```

Create `backend/app/templates/email/password_reset.txt`:

```
Reset Your Password - PodForger

Hi {{ user_name }},

We received a request to reset your password for your PodForger account.

Click the link below to create a new password:
{{ reset_link }}

This link will expire in {{ expiry_hours }} hours.

If you didn't request a password reset, you can safely ignore this email.

---
© 2025 PodForger. All rights reserved.
```

Create `backend/app/templates/email/email_verification.html`:

```html
{% extends "base.html" %}

{% block content %}
<h2>Verify Your Email Address</h2>

<p>Hi {{ user_name }},</p>

<p>
    Thanks for signing up for PodForger! To complete your registration,
    please verify your email address by clicking the button below:
</p>

<p style="text-align: center;">
    <a href="{{ verification_link }}" class="button">Verify Email Address</a>
</p>

<p>
    Once verified, you'll have full access to create AI-powered podcasts from news feeds.
</p>

<p style="color: #6b7280; font-size: 14px; margin-top: 30px;">
    If the button doesn't work, copy and paste this link into your browser:<br>
    <a href="{{ verification_link }}" style="color: #4F46E5;">{{ verification_link }}</a>
</p>
{% endblock %}
```

Create `backend/app/templates/email/email_verification.txt`:

```
Verify Your Email Address - PodForger

Hi {{ user_name }},

Thanks for signing up for PodForger! To complete your registration,
please verify your email address by clicking the link below:

{{ verification_link }}

Once verified, you'll have full access to create AI-powered podcasts from news feeds.

---
© 2025 PodForger. All rights reserved.
```

Create `backend/app/templates/email/welcome.html`:

```html
{% extends "base.html" %}

{% block content %}
<h2>Welcome to PodForger! 🎙️</h2>

<p>Hi {{ user_name }},</p>

<p>
    Your account is now active! You're ready to start creating AI-powered
    news podcasts from your favorite RSS feeds.
</p>

<h3>What's Next?</h3>

<ul style="line-height: 1.8;">
    <li><strong>Create Your First Podcast</strong> - Set up a podcast with custom casters and voices</li>
    <li><strong>Add RSS Feeds</strong> - Connect your favorite news sources</li>
    <li><strong>Generate Episodes</strong> - Let AI create engaging podcast content automatically</li>
</ul>

<p style="text-align: center; margin-top: 30px;">
    <a href="{{ dashboard_link }}" class="button">Go to Dashboard</a>
</p>

<p>
    Need help getting started? Check out our documentation or reach out to support.
</p>

<p>Happy podcasting!</p>
<p><strong>The PodForger Team</strong></p>
{% endblock %}
```

Create `backend/app/templates/email/welcome.txt`:

```
Welcome to PodForger! 🎙️

Hi {{ user_name }},

Your account is now active! You're ready to start creating AI-powered
news podcasts from your favorite RSS feeds.

What's Next?

• Create Your First Podcast - Set up a podcast with custom casters and voices
• Add RSS Feeds - Connect your favorite news sources
• Generate Episodes - Let AI create engaging podcast content automatically

Go to your dashboard: {{ dashboard_link }}

Need help getting started? Check out our documentation or reach out to support.

Happy podcasting!
The PodForger Team

---
© 2025 PodForger. All rights reserved.
```

---

#### Task 1.6: Integrate Email Service with User Manager (2 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/integration/test_auth_email_integration.py`:

```python
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from unittest.mock import AsyncMock, patch

from app.models.user import User

@pytest.mark.asyncio
async def test_password_reset_sends_email(
    client: AsyncClient,
    test_db: AsyncSession,
    mock_email_service: AsyncMock,
):
    """Should send password reset email when user requests reset"""
    # Create test user
    user = User(
        email="test@example.com",
        hashed_password="hashed_pw",
        first_name="Test",
        is_active=True,
        is_verified=True,
    )
    test_db.add(user)
    await test_db.commit()

    # Request password reset
    with patch('app.auth.user_manager.get_email_service', return_value=mock_email_service):
        response = await client.post(
            "/auth/forgot-password",
            json={"email": "test@example.com"}
        )

    assert response.status_code == 202
    mock_email_service.send_password_reset_email.assert_called_once()

@pytest.mark.asyncio
async def test_registration_sends_verification_and_welcome_emails(
    client: AsyncClient,
    mock_email_service: AsyncMock,
):
    """Should send verification and welcome emails on registration"""
    with patch('app.auth.user_manager.get_email_service', return_value=mock_email_service):
        response = await client.post(
            "/auth/register",
            json={
                "email": "newuser@example.com",
                "password": "SecureP@ssw0rd123!",
                "first_name": "New",
                "last_name": "User",
            }
        )

    assert response.status_code == 201
    mock_email_service.send_verification_email.assert_called_once()
    mock_email_service.send_welcome_email.assert_called_once()
```

**🟢 GREEN - Update User Manager:**

Update `backend/app/auth/user_manager.py`:

```python
from typing import Optional
from fastapi import Request, Response
from fastapi_users import BaseUserManager, IntegerIDMixin

from app.models.user import User
from app.core.config import settings
from app.core.logging import get_logger
from app.services.email_service import get_email_service

logger = get_logger(__name__)

class UserManager(IntegerIDMixin, BaseUserManager[User, int]):
    """User manager with email delivery integration."""

    reset_password_token_secret = settings.SECRET_KEY
    verification_token_secret = settings.SECRET_KEY

    async def on_after_register(
        self, user: User, request: Optional[Request] = None
    ):
        """Send welcome email after user registration."""
        logger.info("user_registered", user_id=user.id, email=user.email)

        try:
            email_service = get_email_service()
            await email_service.send_welcome_email(user)
            logger.info("welcome_email_sent", user_id=user.id)
        except Exception as e:
            logger.error(
                "welcome_email_failed",
                user_id=user.id,
                error=str(e),
            )
            # Don't fail registration if email fails

    async def on_after_forgot_password(
        self, user: User, token: str, request: Optional[Request] = None
    ):
        """Send password reset email with token."""
        logger.info("password_reset_requested", user_id=user.id)

        try:
            email_service = get_email_service()
            await email_service.send_password_reset_email(
                user=user,
                reset_token=token,
                expiry_hours=24,
            )
            logger.info("password_reset_email_sent", user_id=user.id)
        except Exception as e:
            logger.error(
                "password_reset_email_failed",
                user_id=user.id,
                error=str(e),
            )
            raise  # Fail password reset if email cannot be sent

    async def on_after_request_verify(
        self, user: User, token: str, request: Optional[Request] = None
    ):
        """Send email verification link."""
        logger.info("email_verification_requested", user_id=user.id)

        try:
            email_service = get_email_service()
            await email_service.send_verification_email(
                user=user,
                verification_token=token,
            )
            logger.info("verification_email_sent", user_id=user.id)
        except Exception as e:
            logger.error(
                "verification_email_failed",
                user_id=user.id,
                error=str(e),
            )
            # Don't fail verification request if email fails
```

---

#### Task 1.7: Configuration and Dependency Injection (2 hours)

**🟢 GREEN - Implement Configuration:**

Update `backend/app/core/config.py`:

```python
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal, Optional

class Settings(BaseSettings):
    """Application settings with environment variable support."""

    # Existing settings...
    SECRET_KEY: str
    DATABASE_URL: str

    # Email Configuration
    EMAIL_PROVIDER: Literal["sendgrid", "aws_ses"] = "sendgrid"
    EMAIL_FROM_ADDRESS: str = "noreply@podforger.com"
    EMAIL_FROM_NAME: str = "PodForger"

    # SendGrid Configuration
    SENDGRID_API_KEY: Optional[str] = None

    # AWS SES Configuration
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_REGION: str = "us-east-1"

    # Frontend URL (for email links)
    FRONTEND_URL: str = "http://localhost:3000"

    model_config = SettingsConfigDict(
        env_file=".env.dev",
        case_sensitive=True,
    )

settings = Settings()
```

Create `backend/app/services/email_service.py` (dependency injection):

```python
from functools import lru_cache
from typing import Optional

from app.core.config import settings
from app.services.email.provider import EmailProvider
from app.services.email.sendgrid_provider import SendGridProvider
from app.services.email.aws_ses_provider import AWSProvider

_email_service_instance: Optional['EmailService'] = None

def get_email_provider() -> EmailProvider:
    """
    Get configured email provider based on settings.

    Returns:
        EmailProvider instance (SendGrid or AWS SES)

    Raises:
        ValueError: If provider not configured
    """
    if settings.EMAIL_PROVIDER == "sendgrid":
        if not settings.SENDGRID_API_KEY:
            raise ValueError("SENDGRID_API_KEY not configured")

        return SendGridProvider(
            api_key=settings.SENDGRID_API_KEY,
            from_email=settings.EMAIL_FROM_ADDRESS,
        )

    elif settings.EMAIL_PROVIDER == "aws_ses":
        if not settings.AWS_ACCESS_KEY_ID or not settings.AWS_SECRET_ACCESS_KEY:
            raise ValueError("AWS credentials not configured")

        return AWSProvider(
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            aws_region=settings.AWS_REGION,
            from_email=settings.EMAIL_FROM_ADDRESS,
        )

    else:
        raise ValueError(f"Unknown email provider: {settings.EMAIL_PROVIDER}")

@lru_cache()
def get_email_service() -> 'EmailService':
    """
    Get singleton EmailService instance.

    Uses lru_cache to ensure single instance throughout application lifecycle.
    """
    global _email_service_instance

    if _email_service_instance is None:
        provider = get_email_provider()
        _email_service_instance = EmailService(
            provider=provider,
            from_email=settings.EMAIL_FROM_ADDRESS,
            frontend_url=settings.FRONTEND_URL,
        )

    return _email_service_instance
```

---

#### Task 1.8: Exception Classes (1 hour)

Create `backend/app/services/email/exceptions.py`:

```python
class EmailError(Exception):
    """Base exception for email-related errors."""
    pass

class EmailDeliveryError(EmailError):
    """Exception raised when email delivery fails."""
    pass

class EmailTemplateError(EmailError):
    """Exception raised when template rendering fails."""
    pass

class EmailValidationError(EmailError):
    """Exception raised when email validation fails."""
    pass
```

---

## Monitoring & Observability

### Metrics (Prometheus)

Add to `backend/app/services/email/metrics.py`:

```python
from prometheus_client import Counter, Histogram, Gauge

# Email delivery metrics
email_sent_total = Counter(
    'email_sent_total',
    'Total emails sent',
    ['status', 'template', 'provider']
)

email_delivery_duration_seconds = Histogram(
    'email_delivery_duration_seconds',
    'Email delivery duration',
    ['provider', 'template'],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
)

email_retries_total = Counter(
    'email_retries_total',
    'Email delivery retries',
    ['template', 'attempt']
)

email_template_render_duration_seconds = Histogram(
    'email_template_render_duration_seconds',
    'Template rendering duration',
    ['template'],
    buckets=[0.01, 0.05, 0.1, 0.2, 0.5]
)
```

### Structured Logging

All email operations log structured events:

```python
# Success
logger.info(
    "email_sent_successfully",
    to_email="use***@example.com",
    message_id="msg-123",
    provider="sendgrid",
    template="password_reset",
    duration_ms=1234,
)

# Failure
logger.error(
    "email_send_failed",
    to_email="use***@example.com",
    attempts=3,
    error="API error: Throttling",
    template="password_reset",
)
```

---

## Deployment Procedure

### Step 1: Environment Variables

Add to `.env.dev` or `.env.production`:

```env
# Email Configuration
EMAIL_PROVIDER=sendgrid
EMAIL_FROM_ADDRESS=noreply@podforger.com
EMAIL_FROM_NAME=PodForger
FRONTEND_URL=https://podforger.com

# SendGrid (if using SendGrid)
SENDGRID_API_KEY=SG.xxxxxxxxxxxxxxxxxxxxx

# AWS SES (if using AWS SES)
AWS_ACCESS_KEY_ID=AKIAxxxxxxxxxxxxx
AWS_SECRET_ACCESS_KEY=xxxxxxxxxxxxxxxxxxxxxx
AWS_REGION=us-east-1
```

### Step 2: Install Dependencies

```bash
pip install sendgrid==6.11.0 boto3==1.34.0 jinja2==3.1.3
```

### Step 3: Verify Email Domain

**For SendGrid:**
1. Add sender verification in SendGrid dashboard
2. Configure SPF and DKIM DNS records
3. Test with `send_test_email.py` script

**For AWS SES:**
1. Verify email address or domain in AWS Console
2. Configure DNS records (SPF, DKIM, DMARC)
3. Request production access (initially in sandbox mode)

### Step 4: Run Tests

```bash
pytest backend/tests/unit/services/test_email_service.py -v --cov
pytest backend/tests/integration/test_auth_email_integration.py -v
```

### Step 5: Deploy

```bash
# Docker Compose
docker-compose down
docker-compose up -d --build

# Verify email service initialization
docker-compose logs backend | grep "email_service"
```

---

## Rollback Procedures

### Immediate Rollback (< 5 minutes)

```bash
# 1. Disable email sending in user_manager.py
git revert <commit-hash>

# 2. Redeploy
docker-compose up -d --build

# 3. Verify TODO comments are back
docker-compose exec backend grep -n "TODO" app/auth/user_manager.py
```

### Graceful Degradation

If email service is failing but you want to keep new code:

```python
# Add to user_manager.py
async def on_after_forgot_password(self, user, token, request):
    try:
        email_service = get_email_service()
        await email_service.send_password_reset_email(user, token)
    except Exception as e:
        logger.error("email_failed_falling_back_to_logs", error=str(e))
        logger.info(f"MANUAL_INTERVENTION_REQUIRED: User {user.id} password reset token: {token}")
        # Admin can manually send reset link
```

---

## Acceptance Criteria

### Functional Acceptance

- [ ] **AC-1.1**: Password reset email delivered within 30 seconds (p95)
- [ ] **AC-1.2**: Email verification email delivered within 30 seconds (p95)
- [ ] **AC-1.3**: Welcome email delivered within 60 seconds (p95)
- [ ] **AC-1.4**: HTML and plain text versions render correctly
- [ ] **AC-1.5**: Email links work (reset, verification, dashboard)
- [ ] **AC-1.6**: Failed deliveries retry 3 times with exponential backoff
- [ ] **AC-1.7**: Email addresses masked in logs (no PII leakage)

### Testing Acceptance

- [ ] **AC-1.8**: 80%+ code coverage on email service
- [ ] **AC-1.9**: Unit tests pass for all providers (SendGrid, AWS SES)
- [ ] **AC-1.10**: Integration tests pass for auth email flows
- [ ] **AC-1.11**: Template rendering tests pass
- [ ] **AC-1.12**: Contract tests pass against SendGrid/SES APIs

### Observability Acceptance

- [ ] **AC-1.13**: Prometheus metrics expose email delivery stats
- [ ] **AC-1.14**: Grafana dashboard shows email delivery rate
- [ ] **AC-1.15**: Alerts configured for email delivery failures >5%
- [ ] **AC-1.16**: Structured logs include correlation IDs

### Documentation Acceptance

- [ ] **AC-1.17**: API documentation updated with email flow diagrams
- [ ] **AC-1.18**: Runbook created for email delivery issues
- [ ] **AC-1.19**: `CLAUDE.md` updated with email service patterns
- [ ] **AC-1.20**: `.env.template` includes email configuration

---

## Related Documents

- **Master Plan**: `DD-14-Auth-Security-OAuth-Master.md`
- **Next Phase**: `DD-14-Phase-2-Rate-Limiting-CORS.md`
- **Database Schema**: `docs/db_datamodel.md`
- **Observability**: `docs/design/DD-13-Observability-Logging-System.md`

---

## Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2025-11-06 | Claude Code Agent | Initial Phase 1 document |

---

**Ready to implement? Start with Task 1.1!** 🚀
