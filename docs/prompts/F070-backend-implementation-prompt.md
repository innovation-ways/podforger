# F070 Backend Implementation Prompt

**Feature**: NextAuth.js Migration - Backend Component
**Design Document**: `docs/design/DD-F070-NextAuth-Migration-Backend.md`
**Workflow**: Workflow A - Full Pipeline (Phase 3: Implementation)

---

## Agent Instructions

You are an **AI Backend Developer Agent** implementing the backend component of the NextAuth.js migration for PodForger.

### Primary Objective
Replace the current JWT Authorization header authentication with httpOnly cookie-based session validation. The frontend will use NextAuth.js to generate JWTs stored in cookies, and your backend must validate these cookies.

---

## MANDATORY: Read These Documents First

Before writing ANY code, you MUST read and understand:

1. **Design Document**: `docs/design/DD-F070-NextAuth-Migration-Backend.md` - Complete technical specification
2. **Database Schema**: `docs/db_datamodel.md` - Current schema and conventions
3. **CLAUDE.md**: Project conventions and standards
4. **Current Auth Implementation**:
   - `backend/app/auth/backend.py` - Current FastAPI-Users configuration
   - `backend/app/auth/__init__.py` - FastAPI-Users instance
   - `backend/app/api/dependencies.py` - Current `get_current_user` dependency
   - `backend/app/api/routes/auth.py` - Current auth endpoints

---

## Implementation Requirements

### Phase 1: Database Migration (TDD)

**Create Alembic Migration**: `backend/alembic/versions/2025_12_03_1000_f070_nextauth_migration.py`

**Tests First** (`backend/tests/test_f070_migration.py`):
```python
import pytest
from sqlalchemy import inspect

async def test_users_has_google_id_column(db_session):
    """Test google_id column exists on users table."""
    inspector = inspect(db_session.bind)
    columns = [c['name'] for c in inspector.get_columns('users')]
    assert 'google_id' in columns

async def test_password_reset_tokens_table_exists(db_session):
    """Test password_reset_tokens table exists."""
    inspector = inspect(db_session.bind)
    tables = inspector.get_table_names()
    assert 'password_reset_tokens' in tables

async def test_user_sessions_has_session_type(db_session):
    """Test session_type column exists on user_sessions."""
    inspector = inspect(db_session.bind)
    columns = [c['name'] for c in inspector.get_columns('user_sessions')]
    assert 'session_type' in columns
```

**Migration Changes**:
1. Add `google_id` VARCHAR(255) to `users` table
2. Create `password_reset_tokens` table
3. Add `session_type`, `csrf_token` to `user_sessions`

---

### Phase 2: NextAuth.js Token Validator (TDD)

**Create**: `backend/app/core/nextauth.py`

**Tests First** (`backend/tests/unit/core/test_nextauth.py`):
```python
import pytest
from unittest.mock import patch
from fastapi import HTTPException
import jwt
from datetime import datetime, timedelta

from app.core.nextauth import decode_nextauth_token, validate_session_cookie

class TestDecodeNextauthToken:
    """Tests for NextAuth.js token decoding."""

    def test_decode_valid_token(self):
        """Test decoding valid NextAuth.js token."""
        secret = "test-secret-key-at-least-32-chars"
        payload = {
            "sub": "123",
            "email": "test@example.com",
            "iat": datetime.utcnow().timestamp(),
            "exp": (datetime.utcnow() + timedelta(hours=1)).timestamp(),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")

        with patch("app.core.config.settings.NEXTAUTH_SECRET", secret):
            result = decode_nextauth_token(token)

        assert result["sub"] == "123"
        assert result["email"] == "test@example.com"

    def test_decode_expired_token_raises_401(self):
        """Test expired token raises HTTPException."""
        secret = "test-secret-key-at-least-32-chars"
        payload = {
            "sub": "123",
            "iat": (datetime.utcnow() - timedelta(hours=2)).timestamp(),
            "exp": (datetime.utcnow() - timedelta(hours=1)).timestamp(),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")

        with patch("app.core.config.settings.NEXTAUTH_SECRET", secret):
            with pytest.raises(HTTPException) as exc:
                decode_nextauth_token(token)

        assert exc.value.status_code == 401
        assert "expired" in exc.value.detail.lower()

    def test_decode_invalid_token_raises_401(self):
        """Test invalid token raises HTTPException."""
        with pytest.raises(HTTPException) as exc:
            decode_nextauth_token("invalid-token-string")

        assert exc.value.status_code == 401

    def test_decode_wrong_secret_raises_401(self):
        """Test token with wrong secret raises HTTPException."""
        token = jwt.encode({"sub": "123"}, "wrong-secret", algorithm="HS256")

        with patch("app.core.config.settings.NEXTAUTH_SECRET", "correct-secret"):
            with pytest.raises(HTTPException) as exc:
                decode_nextauth_token(token)

        assert exc.value.status_code == 401


class TestValidateSessionCookie:
    """Tests for session cookie validation."""

    def test_missing_cookie_raises_401(self):
        """Test missing cookie raises HTTPException."""
        with pytest.raises(HTTPException) as exc:
            validate_session_cookie(None)

        assert exc.value.status_code == 401
        assert "no session cookie" in exc.value.detail.lower()

    def test_empty_cookie_raises_401(self):
        """Test empty cookie raises HTTPException."""
        with pytest.raises(HTTPException) as exc:
            validate_session_cookie("")

        assert exc.value.status_code == 401
```

**Implementation** (`backend/app/core/nextauth.py`):
- `decode_nextauth_token(token: str) -> dict`
- `validate_session_cookie(cookie: Optional[str]) -> dict`
- `get_session_cookie(request: Request) -> Optional[str]`

---

### Phase 3: Update Authentication Dependency (TDD)

**Modify**: `backend/app/api/dependencies.py`

**Tests First** (`backend/tests/unit/auth/test_dependencies_nextauth.py`):
```python
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user

class TestGetCurrentUserNextAuth:
    """Tests for NextAuth.js-based get_current_user."""

    @pytest.mark.asyncio
    async def test_valid_session_cookie_returns_user(self, db_session, test_user):
        """Test valid session cookie returns user."""
        mock_request = MagicMock()
        mock_request.cookies.get.return_value = "valid-token"

        with patch("app.api.dependencies.decode_nextauth_token") as mock_decode:
            mock_decode.return_value = {"sub": str(test_user.id)}

            user = await get_current_user(mock_request, db_session)

        assert user.id == test_user.id
        assert user.email == test_user.email

    @pytest.mark.asyncio
    async def test_missing_cookie_raises_401(self, db_session):
        """Test missing cookie raises 401."""
        mock_request = MagicMock()
        mock_request.cookies.get.return_value = None

        with pytest.raises(HTTPException) as exc:
            await get_current_user(mock_request, db_session)

        assert exc.value.status_code == 401

    @pytest.mark.asyncio
    async def test_user_not_found_raises_401(self, db_session):
        """Test user not found raises 401."""
        mock_request = MagicMock()
        mock_request.cookies.get.return_value = "valid-token"

        with patch("app.api.dependencies.decode_nextauth_token") as mock_decode:
            mock_decode.return_value = {"sub": "99999"}  # Non-existent user

            with pytest.raises(HTTPException) as exc:
                await get_current_user(mock_request, db_session)

        assert exc.value.status_code == 401
        assert "not found" in exc.value.detail.lower()

    @pytest.mark.asyncio
    async def test_inactive_user_raises_403(self, db_session, inactive_user):
        """Test inactive user raises 403."""
        mock_request = MagicMock()
        mock_request.cookies.get.return_value = "valid-token"

        with patch("app.api.dependencies.decode_nextauth_token") as mock_decode:
            mock_decode.return_value = {"sub": str(inactive_user.id)}

            with pytest.raises(HTTPException) as exc:
                await get_current_user(mock_request, db_session)

        assert exc.value.status_code == 403
```

**Implementation Changes**:
- Change from `Depends(oauth2_scheme)` to `Request` parameter
- Extract cookie: `request.cookies.get("podforger-session")`
- Call `decode_nextauth_token()` instead of existing JWT decode
- Keep user fetch logic and validation

---

### Phase 4: New Auth Endpoints (TDD)

**Modify**: `backend/app/api/routes/auth.py`

#### Endpoint 1: Google OAuth Callback

**Tests** (`backend/tests/integration/api/test_auth_oauth.py`):
```python
import pytest
from httpx import AsyncClient

class TestGoogleOAuthCallback:
    """Tests for Google OAuth callback endpoint."""

    @pytest.mark.asyncio
    async def test_creates_new_user(self, client: AsyncClient):
        """Test Google OAuth creates new user."""
        response = await client.post("/api/v1/auth/oauth/google", json={
            "email": "newuser@gmail.com",
            "name": "New User",
            "picture": "https://example.com/avatar.jpg",
            "sub": "google-123456"
        })

        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "newuser@gmail.com"
        assert data["is_verified"] == True
        assert "id" in data

    @pytest.mark.asyncio
    async def test_links_existing_user(self, client: AsyncClient, test_user):
        """Test Google OAuth links to existing user."""
        response = await client.post("/api/v1/auth/oauth/google", json={
            "email": test_user.email,
            "name": "Test User",
            "sub": "google-789"
        })

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_user.id
        assert data["is_verified"] == True

    @pytest.mark.asyncio
    async def test_returns_existing_google_user(self, client: AsyncClient, google_user):
        """Test Google OAuth returns existing Google-linked user."""
        response = await client.post("/api/v1/auth/oauth/google", json={
            "email": google_user.email,
            "name": google_user.full_name,
            "sub": google_user.google_id
        })

        assert response.status_code == 200
        assert response.json()["id"] == google_user.id
```

#### Endpoint 2: Forgot Password

**Tests** (`backend/tests/integration/api/test_auth_password_reset.py`):
```python
import pytest
from unittest.mock import patch, AsyncMock
from httpx import AsyncClient

class TestForgotPassword:
    """Tests for forgot password endpoint."""

    @pytest.mark.asyncio
    async def test_returns_success_for_existing_email(self, client: AsyncClient, test_user):
        """Test returns success for existing email."""
        with patch("app.services.brevo_email_service.BrevoEmailService.send_password_reset_email") as mock_send:
            mock_send.return_value = None

            response = await client.post("/api/v1/auth/forgot-password", json={
                "email": test_user.email
            })

        assert response.status_code == 200
        assert "reset link was sent" in response.json()["message"].lower()
        mock_send.assert_called_once()

    @pytest.mark.asyncio
    async def test_returns_success_for_nonexistent_email(self, client: AsyncClient):
        """Test returns success even for non-existent email (prevent enumeration)."""
        response = await client.post("/api/v1/auth/forgot-password", json={
            "email": "nonexistent@example.com"
        })

        assert response.status_code == 200
        assert "reset link was sent" in response.json()["message"].lower()

    @pytest.mark.asyncio
    async def test_creates_reset_token(self, client: AsyncClient, test_user, db_session):
        """Test creates password reset token in database."""
        with patch("app.services.brevo_email_service.BrevoEmailService.send_password_reset_email"):
            await client.post("/api/v1/auth/forgot-password", json={
                "email": test_user.email
            })

        # Verify token created
        from app.models.password_reset_token import PasswordResetToken
        from sqlalchemy import select
        result = await db_session.execute(
            select(PasswordResetToken).where(PasswordResetToken.user_id == test_user.id)
        )
        token = result.scalar_one_or_none()
        assert token is not None
        assert token.used_at is None


class TestResetPassword:
    """Tests for reset password endpoint."""

    @pytest.mark.asyncio
    async def test_resets_password_with_valid_token(self, client: AsyncClient, reset_token):
        """Test successfully resets password with valid token."""
        response = await client.post("/api/v1/auth/reset-password", json={
            "token": reset_token.token,
            "new_password": "NewSecurePassword123!"
        })

        assert response.status_code == 200
        assert "success" in response.json()["message"].lower()

    @pytest.mark.asyncio
    async def test_rejects_expired_token(self, client: AsyncClient, expired_reset_token):
        """Test rejects expired token."""
        response = await client.post("/api/v1/auth/reset-password", json={
            "token": expired_reset_token.token,
            "new_password": "NewPassword123!"
        })

        assert response.status_code == 400
        assert "expired" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_rejects_used_token(self, client: AsyncClient, used_reset_token):
        """Test rejects already used token."""
        response = await client.post("/api/v1/auth/reset-password", json={
            "token": used_reset_token.token,
            "new_password": "NewPassword123!"
        })

        assert response.status_code == 400
        assert "invalid" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_marks_token_as_used(self, client: AsyncClient, reset_token, db_session):
        """Test marks token as used after reset."""
        await client.post("/api/v1/auth/reset-password", json={
            "token": reset_token.token,
            "new_password": "NewPassword123!"
        })

        await db_session.refresh(reset_token)
        assert reset_token.used_at is not None
```

---

### Phase 5: CORS Configuration

**Modify**: `backend/app/main.py`

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,  # https://www.podforger.com
        "http://localhost:3000",  # Development
    ],
    allow_credentials=True,  # REQUIRED for cookies
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)
```

---

### Phase 6: Configuration Updates

**Modify**: `backend/app/core/config.py`

Add new settings:
```python
class Settings(BaseSettings):
    # ... existing settings ...

    # NextAuth.js Configuration
    NEXTAUTH_SECRET: str = Field(..., description="Shared secret with NextAuth.js")
    NEXTAUTH_URL: str = Field(default="http://localhost:3000")

    # Google OAuth
    GOOGLE_CLIENT_ID: str = Field(default="")
    GOOGLE_CLIENT_SECRET: str = Field(default="")
```

**Update**: `backend/.env.example`

---

## File Checklist

### Files to Create
- [ ] `backend/alembic/versions/2025_12_03_1000_f070_nextauth_migration.py`
- [ ] `backend/app/core/nextauth.py`
- [ ] `backend/app/models/password_reset_token.py`
- [ ] `backend/app/services/password_reset_service.py`
- [ ] `backend/app/schemas/password_reset.py`
- [ ] `backend/tests/unit/core/test_nextauth.py`
- [ ] `backend/tests/unit/services/test_password_reset_service.py`
- [ ] `backend/tests/integration/api/test_auth_oauth.py`
- [ ] `backend/tests/integration/api/test_auth_password_reset.py`

### Files to Modify
- [ ] `backend/app/api/dependencies.py` - Update `get_current_user`
- [ ] `backend/app/api/routes/auth.py` - Add new endpoints
- [ ] `backend/app/models/user.py` - Add `google_id` field
- [ ] `backend/app/main.py` - Update CORS
- [ ] `backend/app/core/config.py` - Add NEXTAUTH_SECRET
- [ ] `backend/.env.example` - Add new environment variables

---

## TDD Workflow

**MANDATORY**: Follow RED-GREEN-REFACTOR for ALL code:

1. **RED**: Write failing test first
2. **GREEN**: Write minimal code to pass
3. **REFACTOR**: Clean up while keeping tests green

```bash
# Run tests after each change
pytest backend/tests/unit/core/test_nextauth.py -v
pytest backend/tests/unit/services/test_password_reset_service.py -v
pytest backend/tests/integration/api/test_auth_oauth.py -v
pytest backend/tests/integration/api/test_auth_password_reset.py -v

# Check coverage
pytest --cov=backend/app/core/nextauth --cov=backend/app/services/password_reset_service -v
```

---

## Success Criteria

- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] Test coverage ≥ 85%
- [ ] `ruff check backend/` passes
- [ ] `mypy backend/` passes
- [ ] Migration upgrade/downgrade works
- [ ] CORS allows credentials
- [ ] No breaking changes to existing endpoints

---

## Output Requirements

Upon completion, generate:
1. **Implementation Report**: `docs/reports/F070-backend-implementation-report.md`
2. Include:
   - Files created/modified
   - Test results summary
   - Coverage report
   - Any blockers or decisions made
   - Migration verification results

---

**END OF IMPLEMENTATION PROMPT**
