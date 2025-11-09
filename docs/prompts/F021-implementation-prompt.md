# Implementation Prompt: F021 - Email Verification Enforcement

**Feature ID**: F021
**Design Document**: `docs/design/F021-Email-Verification.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: Email Verification Enforcement
**Design Document**: `docs/design/F021-Email-Verification.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F021-Email-Verification.md`

**Required Reading**:
- [x] Design document (every section)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `docs/db_datamodel.md` (check if FastAPI-Users already has is_verified field)
- [x] `docs/api-design.md` (for new endpoints)

**Verify Understanding**:
- What is the feature trying to achieve?
- What modules are affected (Backend, Frontend, Database)?
- What are the acceptance criteria?
- What are the critical verification points?

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First
```python
# Example: Write test BEFORE implementation
def test_send_verification_email_to_new_user():
    """Test verification email is sent on registration"""
    user = User(
        email="test@example.com",
        first_name="Test",
        is_verified=False,
        verification_token="secure_token_123"
    )

    email_service = EmailService()
    result = await email_service.send_verification_email(user)

    assert result.success is True
    assert "verification_token=secure_token_123" in result.email_body
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (proves you're testing something)
- Run test: `pytest tests/test_email_verification.py -v`
- Verify test fails with expected error

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass
```python
# Minimal implementation to make test pass
class EmailService:
    async def send_verification_email(self, user: User) -> EmailResult:
        # Generate verification URL
        verification_url = f"{settings.FRONTEND_URL}/verify-email?token={user.verification_token}"

        # Send email (minimal implementation)
        await send_smtp_email(
            to=user.email,
            subject="Verify your email",
            html_content=f"Click here: {verification_url}"
        )

        return EmailResult(success=True, email_body=verification_url)
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `pytest tests/test_email_verification.py -v`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Improve Code Quality
```python
# Refactored implementation with templates, error handling
class EmailService:
    """Service for sending transactional emails"""

    async def send_verification_email(self, user: User) -> EmailResult:
        """
        Send email verification link to user

        Args:
            user: User object with email and verification_token

        Returns:
            EmailResult with success status

        Raises:
            SMTPError: If email delivery fails
        """
        try:
            # Load HTML template
            template_path = Path("app/templates/email/verification_email.html")
            template = Template(template_path.read_text())

            # Generate verification URL with security
            verification_url = self._generate_verification_url(user.verification_token)

            # Render template
            html_content = template.render(
                user_name=user.first_name or "there",
                verification_url=verification_url,
                expiry_hours=settings.VERIFICATION_TOKEN_EXPIRY_HOURS
            )

            # Send via SMTP
            await self._send_smtp(
                to=user.email,
                subject="Verify your PodForger account",
                html_content=html_content
            )

            logger.info(f"Verification email sent to {user.email}")
            return EmailResult(success=True, email_body=html_content)

        except Exception as e:
            logger.error(f"Failed to send verification email: {e}")
            raise SMTPError(f"Email delivery failed: {e}")
```

**Rules**:
- Improve structure, naming, error handling
- Tests must STILL pass after refactoring
- Extract functions, reduce duplication
- Add documentation

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️

**IMPORTANT**: Before creating migration, check if FastAPI-Users already provides these fields:

**REQUIRED ACTIONS**:
- [x] **Step 1**: Inspect current `users` table schema
  ```bash
  # Connect to database
  psql -d podforger

  # Describe users table
  \d users

  # Check for is_verified, verification_token, verification_token_expires_at
  SELECT column_name, data_type, is_nullable
  FROM information_schema.columns
  WHERE table_name = 'users'
  AND column_name IN ('is_verified', 'verification_token', 'verification_token_expires_at');
  ```

- [x] **Step 2**: Based on inspection results:
  - **If fields exist**: NO migration needed, skip to Step 3
  - **If fields missing**: Create Alembic migration
    - File name: `2025_11_09_HHMM_f021_add_email_verification_fields.py`
    - Add: `is_verified BOOLEAN DEFAULT FALSE`
    - Add: `verification_token VARCHAR(255) UNIQUE`
    - Add: `verification_token_expires_at TIMESTAMP`
    - Complete `upgrade()` function
    - Complete `downgrade()` function (for rollback)

- [x] **Step 3**: Test migration (if created)
  ```bash
  alembic upgrade head
  alembic current
  alembic downgrade -1
  alembic current
  alembic upgrade head
  ```

- [x] **Step 4**: Update `docs/db_datamodel.md`
  - Only if new fields added
  - Document new columns with types, nullability
  - Update users table section

- [x] **Step 5**: Update test database
  - Modify `backend/tests/conftest.py` if needed
  - Verify tests run against updated schema

**VERIFICATION**:
```bash
# Verify database schema
psql -d podforger -c "\d users"

# Verify docs updated (only if migration created)
git diff docs/db_datamodel.md
```

---

#### 3.2 API Endpoint Alignment Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Document endpoints in `docs/api-design.md` BEFORE coding
  - POST `/api/v1/auth/resend-verification`
  - GET `/api/v1/auth/verify-email?token={token}`
  - POST `/api/v1/admin/users/{user_id}/verify-email`

- [x] Ensure Backend URL exactly matches Frontend URL
  - Backend: `/api/v1/auth/verify-email?token={token}`
  - Frontend: `/api/v1/auth/verify-email?token=${token}` (MUST MATCH)

- [x] Document request/response schemas
- [x] Document authentication requirements
- [x] Add examples of requests/responses

**VERIFICATION**:
```bash
# Search backend endpoints
rg "@router\.(get|post)" backend/app/api/ | grep -i verif

# Search frontend API calls
rg "(fetch|axios)" frontend/ | grep -i verif

# Compare URLs manually - ensure exact match
```

---

#### 3.3 SMTP Configuration Checklist ⚠️ **CRITICAL FOR F021**

**REQUIRED ACTIONS**:
- [x] Add SMTP settings to `backend/app/core/config.py`
  ```python
  SMTP_HOST: str = "smtp.gmail.com"
  SMTP_PORT: int = 587
  SMTP_USERNAME: str
  SMTP_PASSWORD: str
  SMTP_FROM_EMAIL: str = "noreply@podforger.com"
  SMTP_FROM_NAME: str = "PodForger"
  VERIFICATION_TOKEN_EXPIRY_HOURS: int = 24
  FRONTEND_URL: str = "http://localhost:3000"
  ```

- [x] Document required environment variables in `.env.example`
  ```
  SMTP_HOST=smtp.gmail.com
  SMTP_PORT=587
  SMTP_USERNAME=your-email@gmail.com
  SMTP_PASSWORD=your-app-password
  SMTP_FROM_EMAIL=noreply@podforger.com
  SMTP_FROM_NAME=PodForger
  VERIFICATION_TOKEN_EXPIRY_HOURS=24
  FRONTEND_URL=http://localhost:3000
  ```

- [x] **MANUAL TEST REQUIRED**: Actually send a test email
  ```bash
  # Create test script: backend/scripts/test_smtp.py
  python backend/scripts/test_smtp.py

  # Check your inbox for test email
  # Verify email is received and formatted correctly
  ```

- [x] **Auto-FAIL if**:
  - SMTP credentials hardcoded (must use environment variables)
  - Email not actually received in manual test
  - Email contains broken verification link

**VERIFICATION**:
```bash
# Verify no hardcoded credentials
rg "password.*=.*['\"]" backend/app/ --iglob "!*.md"

# Verify environment variables used
rg "settings\.SMTP" backend/app/

# Manual verification: Check inbox for test email
```

---

#### 3.4 Email Template Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Create HTML email template: `backend/app/templates/email/verification_email.html`
- [x] Template must be responsive (mobile-friendly)
- [x] Template must include:
  - User's first name (personalization)
  - Clear call-to-action button
  - Verification link (as backup to button)
  - Token expiry time (24 hours)
  - PodForger branding
  - Unsubscribe/help footer

**Example Template Structure**:
```html
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Verify Your Email</title>
</head>
<body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
    <h1>Welcome to PodForger, {{ user_name }}!</h1>
    <p>Please verify your email address to start creating AI-powered podcasts.</p>

    <a href="{{ verification_url }}" style="background: #007bff; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px; display: inline-block;">
        Verify Email Address
    </a>

    <p>Or copy this link: <a href="{{ verification_url }}">{{ verification_url }}</a></p>

    <p><small>This link expires in {{ expiry_hours }} hours.</small></p>

    <hr>
    <p><small>If you didn't create a PodForger account, please ignore this email.</small></p>
</body>
</html>
```

**VERIFICATION**:
```bash
# Verify template exists
ls backend/app/templates/email/verification_email.html

# Manual verification: Check email rendering in inbox
```

---

#### 3.5 Secure Token Generation Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Use cryptographically secure random token generation
  ```python
  import secrets

  def generate_verification_token() -> str:
      """Generate cryptographically secure verification token"""
      return secrets.token_urlsafe(32)  # 256 bits of entropy
  ```

- [x] Set token expiry (24 hours from creation)
  ```python
  from datetime import datetime, timedelta

  user.verification_token = generate_verification_token()
  user.verification_token_expires_at = datetime.utcnow() + timedelta(hours=24)
  ```

- [x] **Auto-FAIL if**:
  - Weak token generation (e.g., `random.randint()`)
  - Token stored in plaintext without expiry
  - Token not unique (missing database constraint)

**VERIFICATION**:
```bash
# Verify secure token generation
rg "secrets\.token" backend/app/

# Verify expiry logic
rg "verification_token_expires_at" backend/app/
```

---

#### 3.6 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Achieve ≥ 85% test coverage
- [x] Test happy path:
  - User registers → verification email sent
  - User clicks link → email verified
  - Verified user creates podcast → success

- [x] Test error cases:
  - Invalid token → 400 error
  - Expired token → 400 error
  - Already verified → idempotent (no error)
  - Resend too many times → 429 rate limit error
  - Unverified user creates podcast → 403 error

- [x] Test edge cases:
  - Token with special characters
  - Token expiry exactly at 24 hours
  - Email delivery failure → exception raised

**VERIFICATION**:
```bash
# Run tests with coverage
pytest --cov=backend/app/services/email_service --cov-report=term-missing
pytest --cov=backend/app/api/v1/auth --cov-report=term-missing

# Must be ≥ 85%
```

---

#### 3.7 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Rate limiting on resend endpoint (3 per hour)
  ```python
  from slowapi import Limiter

  @router.post("/auth/resend-verification")
  @limiter.limit("3/hour")
  async def resend_verification():
      # Implementation
  ```

- [x] Verify tokens are cryptographically secure (secrets.token_urlsafe)
- [x] Verify SMTP credentials from environment (not hardcoded)
- [x] Verify verification check on protected endpoints:
  ```python
  @router.post("/podcasts")
  async def create_podcast(
      user: User = Depends(get_current_user)
  ):
      if not user.is_verified:
          raise HTTPException(403, "Email verification required")
      # ... podcast creation
  ```

- [x] Run security scan: `bandit -r backend/app/`

**VERIFICATION**:
```bash
# Run Bandit
bandit -r backend/app/ -ll

# Check rate limiting
rg "@limiter\.limit" backend/app/api/

# Check verification enforcement
rg "is_verified" backend/app/api/
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Database Inspection (CRITICAL FIRST STEP)
```bash
# Check if FastAPI-Users already has verification fields
psql -d podforger -c "\d users"

# If fields exist: Skip migration
# If fields missing: Create migration
```

#### Step 2: Create Feature Branch
```bash
git checkout -b feature/F021-email-verification
```

#### Step 3: Update Configuration
- Add SMTP settings to `backend/app/core/config.py`
- Update `.env.example` with SMTP variables
- Document in `docs/api-design.md`

#### Step 4: Write Tests (RED Phase)
- Create test file: `backend/tests/unit/services/test_email_service.py`
- Create test file: `backend/tests/unit/api/test_auth_verification.py`
- Write comprehensive test cases (see design doc Section 5)
- Run tests: `pytest -v`
- Verify tests FAIL

#### Step 5: Implement Email Service (GREEN Phase)
- Create `backend/app/services/email_service.py`
- Create email template: `backend/app/templates/email/verification_email.html`
- Implement token generation
- Implement email sending
- Run tests: `pytest -v`
- Verify tests PASS

#### Step 6: Implement API Endpoints (GREEN Phase)
- Update `backend/app/api/v1/auth.py`:
  - POST `/auth/resend-verification`
  - GET `/auth/verify-email`
- Create `backend/app/api/v1/admin/users.py`:
  - POST `/admin/users/{user_id}/verify-email`
- Add verification check to protected endpoints
- Run tests: `pytest -v`
- Verify tests PASS

#### Step 7: Implement Frontend (GREEN Phase)
- Create verification page: `frontend/app/verify-email/page.tsx`
- Add "Resend verification" to login page
- Show verification banner for unverified users
- Add email verification to registration flow
- Test frontend manually

#### Step 8: Manual SMTP Test (CRITICAL)
```bash
# Create test script
python backend/scripts/test_smtp.py

# Check inbox for email
# Verify link works
# Verify email formatting is correct
```

#### Step 9: Refactor (BLUE Phase)
- Improve code structure
- Add error handling
- Add documentation (docstrings)
- Run tests again: `pytest -v`
- Verify tests still PASS

#### Step 10: Verify Coverage
```bash
pytest --cov=backend --cov-report=term-missing
# Must show ≥ 85% coverage
```

#### Step 11: Run Linting & Type Checking
```bash
ruff check backend/
mypy backend/
```

#### Step 12: Run Security Scan
```bash
bandit -r backend/app/
# Must show no HIGH or CRITICAL issues
```

#### Step 13: Update Documentation
- [x] Update `docs/db_datamodel.md` (if migration created)
- [x] Update `docs/api-design.md` (new endpoints)
- [x] Update `.env.example` (SMTP variables)

#### Step 14: Commit Code
```bash
git add .
git commit -m "Implement F021: Email Verification Enforcement

- Add email verification service with SMTP integration
- Add verification API endpoints (resend, verify, admin)
- Add HTML email template with responsive design
- Add verification enforcement on podcast creation
- Add rate limiting (3/hour) on resend endpoint
- Add frontend verification page
- Add tests with 85%+ coverage
- Update API documentation
- Add SMTP configuration to settings"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for I/O operations (SMTP, database)
- **Error handling**: Use try/except, raise specific exceptions (SMTPError, HTTPException)
- **Logging**: Use structlog for all logging
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: Google-style docstrings for all public functions

**Example EmailService**:
```python
from datetime import datetime, timedelta
import secrets
from pathlib import Path
from jinja2 import Template
import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import structlog

from app.core.config import settings
from app.models.user import User

logger = structlog.get_logger()


class EmailService:
    """Service for sending transactional emails via SMTP"""

    def __init__(self):
        self.smtp_host = settings.SMTP_HOST
        self.smtp_port = settings.SMTP_PORT
        self.smtp_username = settings.SMTP_USERNAME
        self.smtp_password = settings.SMTP_PASSWORD
        self.from_email = settings.SMTP_FROM_EMAIL
        self.from_name = settings.SMTP_FROM_NAME

    async def send_verification_email(self, user: User) -> bool:
        """
        Send email verification link to user

        Args:
            user: User object with email and verification_token

        Returns:
            True if email sent successfully, False otherwise

        Raises:
            SMTPError: If email delivery fails
        """
        try:
            # Generate verification URL
            verification_url = self._generate_verification_url(user.verification_token)

            # Load and render template
            html_content = self._render_template(
                "verification_email.html",
                user_name=user.first_name or "there",
                verification_url=verification_url,
                expiry_hours=settings.VERIFICATION_TOKEN_EXPIRY_HOURS
            )

            # Send email
            await self._send_smtp(
                to_email=user.email,
                subject="Verify your PodForger account",
                html_content=html_content
            )

            logger.info("verification_email_sent", user_email=user.email)
            return True

        except Exception as e:
            logger.error("verification_email_failed", user_email=user.email, error=str(e))
            raise SMTPError(f"Failed to send verification email: {e}")

    def _generate_verification_url(self, token: str) -> str:
        """Generate verification URL with token"""
        return f"{settings.FRONTEND_URL}/verify-email?token={token}"

    def _render_template(self, template_name: str, **context) -> str:
        """Load and render Jinja2 email template"""
        template_path = Path(__file__).parent.parent / "templates" / "email" / template_name
        template = Template(template_path.read_text())
        return template.render(**context)

    async def _send_smtp(self, to_email: str, subject: str, html_content: str) -> None:
        """Send email via SMTP"""
        message = MIMEMultipart("alternative")
        message["From"] = f"{self.from_name} <{self.from_email}>"
        message["To"] = to_email
        message["Subject"] = subject

        html_part = MIMEText(html_content, "html")
        message.attach(html_part)

        await aiosmtplib.send(
            message,
            hostname=self.smtp_host,
            port=self.smtp_port,
            username=self.smtp_username,
            password=self.smtp_password,
            start_tls=True
        )


def generate_verification_token() -> str:
    """
    Generate cryptographically secure verification token

    Returns:
        URL-safe token with 256 bits of entropy
    """
    return secrets.token_urlsafe(32)


def set_verification_token(user: User) -> None:
    """
    Set verification token and expiry on user

    Args:
        user: User object to update (modified in place)
    """
    user.verification_token = generate_verification_token()
    user.verification_token_expires_at = datetime.utcnow() + timedelta(
        hours=settings.VERIFICATION_TOKEN_EXPIRY_HOURS
    )


class SMTPError(Exception):
    """Raised when SMTP email delivery fails"""
    pass
```

#### TypeScript/Frontend Standards
- **Type safety**: Define interfaces for all data structures
- **Async/await**: Use async functions for API calls
- **Error handling**: Use try/catch, show user-friendly errors
- **Component structure**: Functional components with hooks
- **Naming**: camelCase for functions/variables, PascalCase for components

**Example Verification Page**:
```typescript
'use client';

import { useEffect, useState } from 'react';
import { useSearchParams, useRouter } from 'next/navigation';

interface VerificationResult {
  success: boolean;
  message: string;
}

export default function VerifyEmailPage() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const [result, setResult] = useState<VerificationResult | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const verifyEmail = async () => {
      const token = searchParams.get('token');

      if (!token) {
        setResult({
          success: false,
          message: 'Invalid verification link'
        });
        setLoading(false);
        return;
      }

      try {
        const response = await fetch(
          `/api/v1/auth/verify-email?token=${token}`,
          { method: 'GET' }
        );

        if (response.ok) {
          setResult({
            success: true,
            message: 'Email verified successfully! Redirecting to dashboard...'
          });

          // Redirect after 2 seconds
          setTimeout(() => router.push('/dashboard'), 2000);
        } else {
          const error = await response.json();
          setResult({
            success: false,
            message: error.detail || 'Verification failed'
          });
        }
      } catch (error) {
        setResult({
          success: false,
          message: 'Network error. Please try again.'
        });
      } finally {
        setLoading(false);
      }
    };

    verifyEmail();
  }, [searchParams, router]);

  if (loading) {
    return <div>Verifying your email...</div>;
  }

  return (
    <div className={result?.success ? 'success' : 'error'}>
      <h1>{result?.success ? '✅ Success!' : '❌ Error'}</h1>
      <p>{result?.message}</p>
      {!result?.success && (
        <a href="/resend-verification">Resend verification email</a>
      )}
    </div>
  );
}
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Hardcode SMTP credentials (must use environment variables)
- Skip manual email test (must verify email actually received)
- Use weak token generation (use secrets.token_urlsafe)
- Store tokens without expiry
- Skip verification check on protected endpoints
- Send emails without rate limiting
- Use synchronous SMTP (must use async aiosmtplib)
- Leave email template unresponsive (must work on mobile)

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F021-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
- What was implemented (summary)
- Database migration status (created or not needed)
- SMTP configuration added
- Email template created
- API endpoints added (3 endpoints)
- Frontend verification page created
- Manual email test results (email received? link worked?)
- Test coverage achieved
- Any decisions made during implementation
- Any blockers or challenges encountered
- Deviations from design document (if any)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - Email service implementation
   - API endpoints (resend, verify, admin)
   - Frontend verification page
   - Email HTML template
   - Database migration (if needed)
   - Configuration updates

2. **Documentation Updates**:
   - Updated `docs/db_datamodel.md` (if migration created)
   - Updated `docs/api-design.md` (3 new endpoints)
   - Updated `.env.example` (SMTP variables)

3. **Manual Test Results**:
   - Screenshot of verification email received
   - Confirmation that verification link works
   - Confirmation that unverified users are blocked

4. **Implementation Report**:
   - File: `docs/reports/F021-implementation-report.md`
   - Documents what was built and decisions made

5. **Verification Results**:
   - Test results: `pytest --cov` output
   - Linting results: `ruff check` output
   - Security scan: `bandit` output
   - Manual SMTP test results

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate)
✅ **Test coverage ≥ 85%**
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean)
✅ **Email actually received** (manual test passed)
✅ **Verification link works** (manual test passed)
✅ **Unverified users blocked** from creating podcasts
✅ **Rate limiting works** (3 resends per hour)
✅ **SMTP credentials from environment** (not hardcoded)
✅ **API endpoints documented** in docs/api-design.md
✅ **Implementation report complete**

---

### 10. If You Get Stuck

If you encounter blockers:

1. **SMTP Connection Issues**:
   - Verify SMTP credentials are correct
   - Check if Gmail "App Passwords" required
   - Test with telnet: `telnet smtp.gmail.com 587`
   - Check firewall/network restrictions

2. **Email Not Received**:
   - Check spam folder
   - Verify FROM email is not blacklisted
   - Check SMTP logs for errors
   - Try different email provider (SendGrid, Mailgun)

3. **Token Issues**:
   - Verify token is URL-safe
   - Check token uniqueness constraint
   - Verify expiry logic is correct

4. **Document the blocker** in implementation report
5. **Describe what you tried** to resolve it
6. **Ask specific questions** about the blocker
7. **Do not leave broken code** - ensure tests pass for what IS implemented
8. **Mark incomplete parts clearly** in the report

---

## Summary

**Your Task**: Implement F021 Email Verification following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Check database first (migration may not be needed)
- ✅ SMTP configuration via environment variables
- ✅ Manual email test (email must be received)
- ✅ Secure token generation (secrets.token_urlsafe)
- ✅ Rate limiting (3 resends per hour)
- ✅ Verification enforcement on protected endpoints
- ✅ Tests before code (TDD)
- ✅ 85%+ test coverage
- ✅ HTML email template (responsive)
- ✅ API documentation
- ✅ Implementation report

**Success = Email received + Verification works + All tests pass + All checklists complete**

Good luck! 🚀

---

**Prompt End**
