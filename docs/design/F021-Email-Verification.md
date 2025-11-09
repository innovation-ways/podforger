# F021 - Email Verification Enforcement

**Feature ID**: F021
**Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Human Developer

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Seed Data / Configuration](#4-seed-data--configuration)
5. [Test Requirements](#5-test-requirements)
6. [Security Considerations](#6-security-considerations)
7. [Performance Requirements](#7-performance-requirements)
8. [Implementation Details](#8-implementation-details)
9. [Rollback Plan](#9-rollback-plan)
10. [Acceptance Criteria](#10-acceptance-criteria)
11. [Definition of Done](#11-definition-of-done)

---

## 1. Overview

### Feature Summary
Implement and enforce email verification for all new user accounts to prevent fake accounts, ensure valid contact information, and enable secure account recovery. Currently, PodForger backend has FastAPI-Users configured, but email verification may not be enabled or enforced. This feature will ensure that:

1. New users receive verification emails immediately after registration
2. Unverified users cannot create podcasts or access premium features
3. Users can resend verification emails if needed
4. Admin users can manually verify accounts for support purposes
5. Email templates are branded and professional

This is a **critical security feature** and the first line of defense against automated account creation, disposable email abuse, and spam.

### Feature ID
- **ID**: F021
- **Phase**: Phase 1 - Foundation
- **Priority**: HIGH
- **Effort Estimate**: Small (1-2 days)

### Dependencies
- **Depends On**:
  - F020: Complete Phase 2 API Integration (MUST be complete - needs working auth system)
- **Blocks**: None directly, but improves quality for all future features
- **Related**: F022 (Rate Limiting), F023 (CAPTCHA) - all part of abuse prevention

### Affected Modules
- [x] Backend (Python/FastAPI) - Email verification configuration, SMTP setup
- [x] Frontend (Next.js/React) - Verification UI, resend functionality
- [ ] Database (PostgreSQL) - users table might already have is_verified field
- [ ] TTS Service - Not affected
- [ ] Task Queue / Worker - Not affected
- [ ] Documentation Only - Update auth flow docs

### Related Documents
- **Functional Requirements**: `docs/design/Future_Enhancements_Phase1_overview.md` (F021 section)
- **API Design**: `docs/api-design.md` (verify auth endpoints)
- **Database Schema**: `docs/db_datamodel.md` (check users table)

---

## 2. Database Changes

### Schema Changes Required
- [ ] **YES** - Database schema will be modified
- [x] **NO** - No database changes needed (verify during implementation)

**Expected State**:
The `users` table likely already has email verification fields from FastAPI-Users:
- `is_verified` (BOOLEAN) - Whether email is verified
- `verification_token` (VARCHAR) - Token for email verification
- `verification_token_expires_at` (TIMESTAMP) - Token expiry

**Action Required**: Verify these fields exist during implementation. If they don't exist, a migration will be needed.

---

### 2.1 Database Verification (Implementation Task)

**Check if migration is needed**:
```sql
-- Check users table schema
SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_name = 'users'
  AND column_name IN ('is_verified', 'email_verified');
```

**If fields don't exist**, create migration:
```python
# backend/alembic/versions/YYYY_MM_DD_HHMM_f021_add_email_verification.py

def upgrade():
    op.add_column('users', sa.Column('is_verified', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('users', sa.Column('verification_token', sa.String(length=255), nullable=True))
    op.add_column('users', sa.Column('verification_token_expires_at', sa.DateTime(), nullable=True))
    op.create_index('idx_users_verification_token', 'users', ['verification_token'])

def downgrade():
    op.drop_index('idx_users_verification_token')
    op.drop_column('users', 'verification_token_expires_at')
    op.drop_column('users', 'verification_token')
    op.drop_column('users', 'is_verified')
```

**If fields exist**: No migration needed, proceed with configuration only.

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoints will be added/modified (verification endpoints)
- [ ] **NO** - No API changes

---

### 3.1 Endpoints to Add/Modify

#### New Endpoint 1: Resend Verification Email

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **Backend URL** | `/api/v1/auth/resend-verification` |
| **Frontend URL** | `/api/v1/auth/resend-verification` |
| **Authentication** | Required (user must be logged in) |
| **Authorization** | Any authenticated user |

**Request Schema**:
```json
{
  "email": "user@example.com"
}
```

**Response Schema (Success - 200 OK)**:
```json
{
  "message": "Verification email sent. Please check your inbox."
}
```

**Response Schema (Error - 400 Bad Request)**:
```json
{
  "detail": "Email already verified"
}
```

**Status Codes**:
- `200 OK` - Email sent successfully
- `400 Bad Request` - Email already verified or invalid
- `429 Too Many Requests` - Rate limit exceeded (max 3 per hour)
- `500 Internal Server Error` - Email sending failed

**Business Logic**:
1. Verify user is not already verified
2. Check rate limit (max 3 resend requests per hour per user)
3. Generate new verification token
4. Send verification email
5. Return success message

---

#### New Endpoint 2: Verify Email

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/auth/verify-email?token={token}` |
| **Frontend URL** | `/api/v1/auth/verify-email?token={token}` |
| **Authentication** | Not required (public endpoint) |
| **Authorization** | None (token-based) |

**Request Parameters**:
- `token` (query parameter, required): Verification token from email

**Response Schema (Success - 200 OK)**:
```json
{
  "message": "Email verified successfully. You can now access all features.",
  "user": {
    "id": 123,
    "email": "user@example.com",
    "is_verified": true
  }
}
```

**Response Schema (Error - 400 Bad Request)**:
```json
{
  "detail": "Invalid or expired verification token"
}
```

**Status Codes**:
- `200 OK` - Email verified
- `400 Bad Request` - Invalid or expired token
- `404 Not Found` - Token not found

**Business Logic**:
1. Validate token format
2. Look up user by token
3. Check token expiry (24 hours)
4. Mark user as verified (`is_verified = TRUE`)
5. Clear verification token
6. Return success message

---

#### Modified Endpoint: User Registration

**Existing**: POST `/api/v1/auth/register`

**Modification**: After user creation, send verification email

**New Business Logic**:
1. Create user account (existing)
2. Generate verification token
3. Send verification email
4. Return response with message: "Account created. Please verify your email."

---

#### New Admin Endpoint: Manual Email Verification

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **Backend URL** | `/api/v1/admin/users/{user_id}/verify-email` |
| **Frontend URL** | `/api/v1/admin/users/{user_id}/verify-email` |
| **Authentication** | Required |
| **Authorization** | Admin only |

**Request Schema**: None (empty body)

**Response Schema (Success)**:
```json
{
  "message": "User email manually verified",
  "user_id": 123
}
```

**Business Logic**:
Admin can manually verify a user's email for support purposes (e.g., user didn't receive email, email service issues).

---

### 3.2 Frontend/Backend URL Alignment Verification

**Verification Checklist**:
- [ ] `/api/v1/auth/resend-verification` matches on backend and frontend
- [ ] `/api/v1/auth/verify-email` matches on backend and frontend
- [ ] `/api/v1/admin/users/{user_id}/verify-email` matches on backend and frontend

**URL Comparison Table**:
| Backend URL | Frontend URL | Match? |
|-------------|--------------|--------|
| POST /api/v1/auth/resend-verification | /api/v1/auth/resend-verification | ✅ YES |
| GET /api/v1/auth/verify-email | /api/v1/auth/verify-email | ✅ YES |
| POST /api/v1/admin/users/{id}/verify-email | /api/v1/admin/users/{id}/verify-email | ✅ YES |

---

### 3.3 docs/api-design.md Update

**Sections to Update**:
- [ ] Add `/api/v1/auth/resend-verification` endpoint
- [ ] Add `/api/v1/auth/verify-email` endpoint
- [ ] Add `/api/v1/admin/users/{user_id}/verify-email` endpoint
- [ ] Update `/api/v1/auth/register` to document email verification flow

---

## 4. Seed Data / Configuration

### Seed Data Required
- [x] **YES** - Configuration data needed
- [ ] **NO** - No seed data required

---

### 4.1 Environment Variables Required

**New Environment Variables**:

| Variable Name | Required | Default | Description |
|---------------|----------|---------|-------------|
| SMTP_HOST | Yes | - | SMTP server hostname (e.g., smtp.gmail.com) |
| SMTP_PORT | Yes | 587 | SMTP server port (587 for TLS, 465 for SSL) |
| SMTP_USERNAME | Yes | - | SMTP authentication username |
| SMTP_PASSWORD | Yes | - | SMTP authentication password |
| SMTP_FROM_EMAIL | Yes | - | Sender email address (e.g., noreply@podforger.com) |
| SMTP_FROM_NAME | No | PodForger | Sender display name |
| VERIFICATION_TOKEN_EXPIRY_HOURS | No | 24 | Verification token expiry (hours) |
| FRONTEND_URL | Yes | - | Frontend URL for verification links (e.g., https://podforger.com) |

**Example `.env` configuration**:
```bash
# Email Configuration
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM_EMAIL=noreply@podforger.com
SMTP_FROM_NAME=PodForger
VERIFICATION_TOKEN_EXPIRY_HOURS=24
FRONTEND_URL=http://localhost:3000
```

**Security Note**: NEVER commit `.env` file to git. Add to `.gitignore`.

---

### 4.2 Email Templates

**Create HTML email template**:
- **File**: `backend/app/templates/email/verification_email.html`

**Template Content**:
```html
<!DOCTYPE html>
<html>
<head>
    <style>
        body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
        .container { max-width: 600px; margin: 0 auto; padding: 20px; }
        .header { background-color: #4F46E5; color: white; padding: 20px; text-align: center; }
        .content { padding: 30px; background-color: #f9f9f9; }
        .button {
            display: inline-block;
            padding: 12px 24px;
            background-color: #4F46E5;
            color: white;
            text-decoration: none;
            border-radius: 6px;
            margin: 20px 0;
        }
        .footer { padding: 20px; text-align: center; font-size: 12px; color: #666; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎙️ Welcome to PodForger!</h1>
        </div>
        <div class="content">
            <p>Hi {{ user_name }},</p>

            <p>Thank you for creating an account with PodForger. To get started creating AI-generated podcasts, please verify your email address.</p>

            <p style="text-align: center;">
                <a href="{{ verification_url }}" class="button">Verify Email Address</a>
            </p>

            <p>Or copy and paste this link into your browser:</p>
            <p style="word-break: break-all; color: #666;">{{ verification_url }}</p>

            <p><strong>This link will expire in 24 hours.</strong></p>

            <p>If you didn't create this account, you can safely ignore this email.</p>

            <p>Happy podcasting!<br>The PodForger Team</p>
        </div>
        <div class="footer">
            <p>&copy; 2025 PodForger. All rights reserved.</p>
            <p>This is an automated email. Please do not reply.</p>
        </div>
    </div>
</body>
</html>
```

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/test_email_verification.py`

**Test Cases Required**:

#### Test Case 1: Generate Verification Token
```python
def test_generate_verification_token():
    """Test verification token generation"""
    user = User(email="test@example.com")

    token = generate_verification_token(user)

    assert token is not None
    assert len(token) == 32  # Or whatever length
    assert user.verification_token == token
    assert user.verification_token_expires_at > datetime.now()
```

#### Test Case 2: Send Verification Email
```python
async def test_send_verification_email(mock_smtp):
    """Test email sending with mocked SMTP"""
    user = User(email="test@example.com", first_name="Test")

    await send_verification_email(user)

    # Verify email was sent
    assert mock_smtp.send_called
    assert "test@example.com" in mock_smtp.recipients
    assert "Verify Email" in mock_smtp.subject
```

#### Test Case 3: Verify Email with Valid Token
```python
async def test_verify_email_with_valid_token(db_session):
    """Test email verification with valid token"""
    # Create user with verification token
    user = User(
        email="test@example.com",
        is_verified=False,
        verification_token="valid-token",
        verification_token_expires_at=datetime.now() + timedelta(hours=1)
    )
    db_session.add(user)
    await db_session.commit()

    # Verify email
    result = await verify_email("valid-token", db_session)

    assert result.is_verified == True
    assert result.verification_token is None
```

#### Test Case 4: Verify Email with Expired Token
```python
async def test_verify_email_with_expired_token(db_session):
    """Test email verification with expired token"""
    user = User(
        email="test@example.com",
        is_verified=False,
        verification_token="expired-token",
        verification_token_expires_at=datetime.now() - timedelta(hours=1)  # Expired
    )
    db_session.add(user)
    await db_session.commit()

    # Attempt to verify
    with pytest.raises(HTTPException) as exc:
        await verify_email("expired-token", db_session)

    assert exc.value.status_code == 400
    assert "expired" in exc.value.detail.lower()
```

#### Test Case 5: Block Unverified User from Creating Podcast
```python
async def test_unverified_user_cannot_create_podcast(client, unverified_user_token):
    """Test that unverified users cannot create podcasts"""
    headers = {"Authorization": f"Bearer {unverified_user_token}"}
    podcast_data = {"title": "Test Podcast", "language": "en"}

    response = await client.post("/api/v1/podcasts", json=podcast_data, headers=headers)

    assert response.status_code == 403
    assert "verify your email" in response.json()["detail"].lower()
```

#### Test Case 6: Resend Verification Email
```python
async def test_resend_verification_email(client, unverified_user_token, mock_smtp):
    """Test resending verification email"""
    headers = {"Authorization": f"Bearer {unverified_user_token}"}

    response = await client.post("/api/v1/auth/resend-verification", headers=headers)

    assert response.status_code == 200
    assert "verification email sent" in response.json()["message"].lower()
    assert mock_smtp.send_called
```

#### Test Case 7: Resend Rate Limiting
```python
async def test_resend_rate_limit(client, unverified_user_token):
    """Test resend verification has rate limit"""
    headers = {"Authorization": f"Bearer {unverified_user_token}"}

    # Send 3 requests (should succeed)
    for _ in range(3):
        response = await client.post("/api/v1/auth/resend-verification", headers=headers)
        assert response.status_code == 200

    # 4th request should fail
    response = await client.post("/api/v1/auth/resend-verification", headers=headers)
    assert response.status_code == 429  # Too Many Requests
```

**Additional Test Cases**:
- [ ] Test admin manual verification
- [ ] Test verification email template rendering
- [ ] Test already verified user attempting to verify again
- [ ] Test invalid token format
- [ ] Test token not found

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/test_email_verification_flow.py`

**Test Cases Required**:
- [ ] Test full registration → email sent → verify → access granted flow
- [ ] Test registration → never verify → access denied flow
- [ ] Test registration → resend email → verify flow
- [ ] Test admin manual verification flow

---

### 5.3 Frontend Tests

**Test File**: `frontend/tests/email-verification.test.tsx`

**Test Cases Required**:
- [ ] Test verification success page displays correctly
- [ ] Test verification error page displays correctly
- [ ] Test resend verification button works
- [ ] Test unverified user sees verification banner
- [ ] Test verified user doesn't see verification banner

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes (for resend endpoint)
- [x] **Authorization Required**: Admin only (for manual verification)
- [x] **Input Validation**: Yes (email format, token format)
- [x] **Output Sanitization**: Yes (email content)

---

### 6.1 Security Checklist

- [x] **Token Security**:
  - [ ] Verification tokens are cryptographically random (use `secrets.token_urlsafe(32)`)
  - [ ] Tokens expire after 24 hours
  - [ ] Tokens are single-use (deleted after verification)
  - [ ] Tokens are hashed in database (optional but recommended)
- [x] **Email Security**:
  - [ ] SMTP credentials stored in environment variables (not hardcoded)
  - [ ] Email sending uses TLS/SSL
  - [ ] Email content sanitized (prevent template injection)
  - [ ] Sender address configured properly (SPF/DKIM)
- [x] **Rate Limiting**:
  - [ ] Resend verification limited to 3 per hour per user
  - [ ] Verify endpoint has rate limit (prevent brute force)
- [x] **User Privacy**:
  - [ ] Verification emails don't leak user information
  - [ ] Failed verification doesn't reveal if email exists in system

---

### 6.2 Token Generation

**Secure Token Generation**:
```python
import secrets
from datetime import datetime, timedelta

def generate_verification_token() -> str:
    """Generate cryptographically secure verification token"""
    return secrets.token_urlsafe(32)  # 256 bits of randomness

def create_verification_link(token: str) -> str:
    """Create verification link with token"""
    frontend_url = os.getenv("FRONTEND_URL")
    return f"{frontend_url}/verify-email?token={token}"
```

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Email Sending Time | < 5 seconds | API response time |
| Email Delivery Time | < 60 seconds | Email receipt timestamp |
| Verification Endpoint Response | < 200ms | API response time |
| Verification Check (on protected endpoints) | < 10ms | Query time |

---

### 7.1 Email Sending Optimization

**Strategies**:
- Send email asynchronously (don't block API response)
- Use background task or queue for email sending
- Retry failed email sends (max 3 retries)
- Log email sending failures for monitoring

**Implementation**:
```python
from fastapi import BackgroundTasks

@router.post("/auth/register")
async def register(data: RegisterRequest, background_tasks: BackgroundTasks):
    # Create user
    user = create_user(data)

    # Send email in background (don't block response)
    background_tasks.add_task(send_verification_email, user)

    return {"message": "Account created. Please verify your email."}
```

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:

**New Files**:
- `backend/app/services/email_service.py` - Email sending logic
- `backend/app/templates/email/verification_email.html` - Email template
- `backend/tests/unit/test_email_verification.py` - Unit tests

**Modified Files**:
- `backend/app/api/v1/auth.py` - Add verification endpoints
- `backend/app/core/config.py` - Add email configuration
- `backend/app/dependencies.py` - Add verification check dependency
- `backend/app/api/v1/podcasts.py` - Add verification check to create endpoint

---

### 8.2 Email Service Implementation

```python
# backend/app/services/email_service.py
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from jinja2 import Template
import secrets
from datetime import datetime, timedelta

class EmailService:
    """Service for sending emails"""

    def __init__(self):
        self.smtp_host = os.getenv("SMTP_HOST")
        self.smtp_port = int(os.getenv("SMTP_PORT", 587))
        self.smtp_username = os.getenv("SMTP_USERNAME")
        self.smtp_password = os.getenv("SMTP_PASSWORD")
        self.from_email = os.getenv("SMTP_FROM_EMAIL")
        self.from_name = os.getenv("SMTP_FROM_NAME", "PodForger")

    async def send_verification_email(self, user: User) -> None:
        """
        Send email verification link to user

        Args:
            user: User object with email and verification_token
        """
        # Load template
        template_path = "app/templates/email/verification_email.html"
        with open(template_path, "r") as f:
            template = Template(f.read())

        # Generate verification URL
        frontend_url = os.getenv("FRONTEND_URL")
        verification_url = f"{frontend_url}/verify-email?token={user.verification_token}"

        # Render template
        html_content = template.render(
            user_name=user.first_name or "there",
            verification_url=verification_url
        )

        # Create message
        message = MIMEMultipart("alternative")
        message["Subject"] = "Verify your PodForger email address"
        message["From"] = f"{self.from_name} <{self.from_email}>"
        message["To"] = user.email

        # Add HTML part
        html_part = MIMEText(html_content, "html")
        message.attach(html_part)

        # Send email
        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()  # Enable TLS
                server.login(self.smtp_username, self.smtp_password)
                server.send_message(message)
        except Exception as e:
            logger.error(f"Failed to send verification email: {e}")
            raise HTTPException(
                status_code=500,
                detail="Failed to send verification email"
            )
```

---

### 8.3 Verification Endpoints

```python
# backend/app/api/v1/auth.py (additions)

@router.post("/auth/resend-verification")
async def resend_verification(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    email_service: EmailService = Depends(get_email_service)
):
    """
    Resend verification email to current user

    Rate limit: 3 per hour per user
    """
    # Check if already verified
    if current_user.is_verified:
        raise HTTPException(
            status_code=400,
            detail="Email already verified"
        )

    # Rate limit check (implement with Redis or in-memory cache)
    # ... rate limit logic ...

    # Generate new token
    current_user.verification_token = secrets.token_urlsafe(32)
    current_user.verification_token_expires_at = datetime.utcnow() + timedelta(hours=24)
    await db.commit()

    # Send email
    await email_service.send_verification_email(current_user)

    return {"message": "Verification email sent. Please check your inbox."}


@router.get("/auth/verify-email")
async def verify_email(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Verify user's email address with token

    Args:
        token: Verification token from email
    """
    # Find user by token
    result = await db.execute(
        select(User).where(User.verification_token == token)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired verification token"
        )

    # Check expiry
    if user.verification_token_expires_at < datetime.utcnow():
        raise HTTPException(
            status_code=400,
            detail="Verification token has expired. Please request a new one."
        )

    # Mark as verified
    user.is_verified = True
    user.verification_token = None
    user.verification_token_expires_at = None
    await db.commit()

    return {
        "message": "Email verified successfully. You can now access all features.",
        "user": {
            "id": user.id,
            "email": user.email,
            "is_verified": True
        }
    }
```

---

### 8.4 Verification Check Dependency

```python
# backend/app/dependencies.py (addition)

async def require_verified_email(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Dependency that requires user to have verified email

    Raises:
        HTTPException: 403 if email not verified
    """
    if not current_user.is_verified:
        raise HTTPException(
            status_code=403,
            detail="Please verify your email address before accessing this feature. "
                   "Check your inbox or request a new verification email."
        )
    return current_user
```

**Usage in protected endpoints**:
```python
# backend/app/api/v1/podcasts.py (modification)

@router.post("/podcasts")
async def create_podcast(
    data: PodcastCreateRequest,
    current_user: User = Depends(require_verified_email),  # Changed from get_current_user
    db: AsyncSession = Depends(get_db)
):
    """Create podcast - requires verified email"""
    # ... existing logic ...
```

---

### 8.5 Frontend Implementation

**Files to Create/Modify**:

**New Files**:
- `frontend/app/verify-email/page.tsx` - Email verification page
- `frontend/components/VerificationBanner.tsx` - Unverified user banner

**Modified Files**:
- `frontend/lib/api/auth.ts` - Add resend verification function
- `frontend/app/layout.tsx` - Add verification banner

**Verification Page Example**:
```typescript
// frontend/app/verify-email/page.tsx
'use client';

import { useEffect, useState } from 'react';
import { useSearchParams, useRouter } from 'next/navigation';
import { apiClient } from '@/lib/api/client';

export default function VerifyEmailPage() {
  const [status, setStatus] = useState<'loading' | 'success' | 'error'>('loading');
  const [message, setMessage] = useState('');
  const searchParams = useSearchParams();
  const router = useRouter();
  const token = searchParams.get('token');

  useEffect(() => {
    const verifyEmail = async () => {
      if (!token) {
        setStatus('error');
        setMessage('No verification token provided');
        return;
      }

      try {
        const response = await apiClient.get(`/api/v1/auth/verify-email?token=${token}`);
        setStatus('success');
        setMessage(response.message);

        // Redirect to login after 3 seconds
        setTimeout(() => router.push('/login'), 3000);
      } catch (error) {
        setStatus('error');
        setMessage(error.response?.data?.detail || 'Verification failed');
      }
    };

    verifyEmail();
  }, [token, router]);

  return (
    <div className="flex min-h-screen items-center justify-center">
      {status === 'loading' && <div>Verifying your email...</div>}
      {status === 'success' && (
        <div className="text-center">
          <h1 className="text-2xl font-bold text-green-600">✅ Email Verified!</h1>
          <p>{message}</p>
          <p className="mt-4 text-gray-600">Redirecting to login...</p>
        </div>
      )}
      {status === 'error' && (
        <div className="text-center">
          <h1 className="text-2xl font-bold text-red-600">❌ Verification Failed</h1>
          <p>{message}</p>
          <button onClick={() => router.push('/resend-verification')}>
            Request New Verification Email
          </button>
        </div>
      )}
    </div>
  );
}
```

---

## 9. Rollback Plan

### Rollback Triggers
- [ ] Email sending completely broken (SMTP failures)
- [ ] Verification tokens not working (all users locked out)
- [ ] Database migration failed (if migration was needed)
- [ ] Critical bug blocking verified users

---

### 9.1 Rollback Steps

**Step 1: Disable Email Verification Requirement**
```python
# Temporary fix: Allow unverified users (emergency only)
# backend/app/dependencies.py

async def require_verified_email(current_user: User = Depends(get_current_user)) -> User:
    # TEMPORARY: Disable verification check
    # if not current_user.is_verified:
    #     raise HTTPException(...)
    return current_user  # Allow all users
```

**Step 2: Redeploy Backend**
```bash
git revert <commit-sha>
git push origin main
```

**Step 3: Rollback Database (if migration was run)**
```bash
cd backend
alembic downgrade -1
```

**Step 4: Verify Users Can Access Features**
- Test unverified users can create podcasts
- Test auth flow works

---

## 10. Acceptance Criteria

### Functional Criteria
- [ ] New user registers → receives verification email within 60 seconds
- [ ] User clicks verification link → email verified successfully
- [ ] Verified user can create podcasts
- [ ] Unverified user attempts to create podcast → sees clear error message
- [ ] Unverified user clicks "Resend Verification" → receives new email
- [ ] Resend verification rate-limited to 3 per hour
- [ ] Expired token shows appropriate error message
- [ ] Admin can manually verify user email
- [ ] Email template is branded and professional
- [ ] Verification page (frontend) displays success/error states clearly

### Technical Criteria
- [ ] SMTP configuration works (emails actually delivered)
- [ ] Email templates render correctly (HTML)
- [ ] Verification tokens are cryptographically secure
- [ ] Tokens expire after 24 hours
- [ ] All verification endpoints properly secured
- [ ] docs/api-design.md updated with new endpoints

### Testing Criteria
- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] Test coverage ≥ 85%
- [ ] Email sending tested with mocked SMTP

---

## 11. Definition of Done

All items must be checked before feature is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85%
- [ ] No linting errors (ruff, mypy pass)
- [ ] No security vulnerabilities (bandit clean)

### Documentation ✅
- [ ] Design document complete
- [ ] API changes documented in `docs/api-design.md`
- [ ] DB changes documented in `docs/db_datamodel.md` (if migration needed)
- [ ] Environment variables documented in README
- [ ] Email template created and tested

### Database (if applicable) ✅
- [ ] Alembic migration created (if needed)
- [ ] Migration tested (upgrade + downgrade)
- [ ] `docs/db_datamodel.md` updated (if needed)

### API Alignment ✅
- [ ] Backend endpoints match frontend calls
- [ ] `docs/api-design.md` documents all new endpoints
- [ ] Request/response schemas match

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] SMTP credentials configured
- [ ] Email actually sent and received (manual test)
- [ ] Rollback procedure tested

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F021-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F021-review-prompt.md`
- **Agent Launch**: `docs/prompts/F021-agent-launch.md`

### Related Features
- **Depends On**: F020 (Complete Phase 2 API Integration)
- **Blocks**: None
- **Related**: F022 (Rate Limiting), F023 (CAPTCHA)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F021-email-verification`

---

**Document End**
