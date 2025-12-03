# DD-F070 - NextAuth.js Migration: Backend Component

**Feature ID**: F070
**Version**: 1.0
**Last Updated**: 2025-12-03
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Human
**Workflow**: Workflow A - Full Pipeline (contract/schema changes)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow A - Full Pipeline (9 phases)
- **Agent Responsible**: Design Architect Agent (Phase 1)
- **Contract-First Development**: OpenAPI contracts defined BEFORE implementation
- **Expected Outputs**:
  - This design document
  - Alembic migrations for schema changes
  - Updated `docs/db_datamodel.md`
  - Updated `docs/api-design.md`

**Reference Documents**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A Specification: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`
- Agent Prompts: `docs/prompts/agents/`
- Related Frontend Document: `docs/design/DD-F070-NextAuth-Migration-Frontend.md`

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

This feature replaces the current custom JWT authentication system with NextAuth.js session-based authentication using httpOnly cookies. The current implementation stores JWT tokens in localStorage, which is vulnerable to XSS attacks. This migration implements secure session management where:

1. **NextAuth.js** (frontend) generates and manages JWT tokens stored in httpOnly cookies
2. **FastAPI backend** validates these NextAuth.js tokens from cookies instead of Authorization headers
3. **Google OAuth** support is added for social login
4. **Password reset** flow is enhanced with secure, time-limited tokens

**Security Problem Being Solved**:
```javascript
// CURRENT VULNERABILITY: Any XSS attack can steal tokens
const token = localStorage.getItem('access_token');
// Attacker can exfiltrate this token
```

**Solution**: httpOnly cookies are inaccessible to JavaScript, eliminating XSS token theft.

### Feature ID
- **ID**: F070
- **Phase**: Pre-Launch Security
- **Priority**: CRITICAL (Blocking production launch)
- **Effort Estimate**: Large (3-4 days total, ~1.5 days backend)

### Dependencies
- **Depends On**: None (start immediately)
- **Blocks**:
  - Security Audit (Week 4)
  - Production Launch

### Affected Modules
- [x] Backend (Python/FastAPI)
- [ ] Frontend (Next.js/React) - See `DD-F070-NextAuth-Migration-Frontend.md`
- [x] Database (PostgreSQL)
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Frontend Design**: `docs/design/DD-F070-NextAuth-Migration-Frontend.md`
- **Original Prompt**: `docs/prompts/NEXTAUTH_MIGRATION_AGENT_PROMPT.md`
- **API Design**: `docs/api-design.md` (Authentication section)
- **Database Schema**: `docs/db_datamodel.md` (users, user_sessions tables)

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2025_12_03_1000_f070_nextauth_migration.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
This migration:
1. Adds `google_id` column to `users` table for OAuth account linking
2. Creates `password_reset_tokens` table for secure password reset flow
3. Modifies `user_sessions` table to support NextAuth.js session format

#### Migration SQL (upgrade)
```sql
-- 1. Add google_id column to users table
ALTER TABLE users ADD COLUMN google_id VARCHAR(255) NULL;
CREATE UNIQUE INDEX ix_users_google_id ON users(google_id) WHERE google_id IS NOT NULL;

-- 2. Create password_reset_tokens table
CREATE TABLE password_reset_tokens (
    token_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    token VARCHAR(255) NOT NULL UNIQUE,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    used_at TIMESTAMP WITH TIME ZONE NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
CREATE INDEX ix_password_reset_tokens_token ON password_reset_tokens(token);
CREATE INDEX ix_password_reset_tokens_user_id ON password_reset_tokens(user_id);
CREATE INDEX ix_password_reset_tokens_expires_at ON password_reset_tokens(expires_at)
    WHERE used_at IS NULL;

-- 3. Modify user_sessions table for NextAuth.js compatibility
ALTER TABLE user_sessions ADD COLUMN session_type VARCHAR(20) NOT NULL DEFAULT 'nextauth';
ALTER TABLE user_sessions ADD COLUMN csrf_token VARCHAR(255) NULL;
ALTER TABLE user_sessions ALTER COLUMN session_token TYPE VARCHAR(500);

-- Add constraint for session_type
ALTER TABLE user_sessions ADD CONSTRAINT ck_user_sessions_type
    CHECK (session_type IN ('nextauth', 'api_key', 'legacy_jwt'));
```

#### Migration SQL (downgrade)
```sql
-- 3. Revert user_sessions changes
ALTER TABLE user_sessions DROP CONSTRAINT IF EXISTS ck_user_sessions_type;
ALTER TABLE user_sessions DROP COLUMN IF EXISTS csrf_token;
ALTER TABLE user_sessions DROP COLUMN IF EXISTS session_type;
ALTER TABLE user_sessions ALTER COLUMN session_token TYPE VARCHAR(255);

-- 2. Drop password_reset_tokens table
DROP INDEX IF EXISTS ix_password_reset_tokens_expires_at;
DROP INDEX IF EXISTS ix_password_reset_tokens_user_id;
DROP INDEX IF EXISTS ix_password_reset_tokens_token;
DROP TABLE IF EXISTS password_reset_tokens;

-- 1. Remove google_id from users
DROP INDEX IF EXISTS ix_users_google_id;
ALTER TABLE users DROP COLUMN IF EXISTS google_id;
```

#### Migration Testing Checklist
- [ ] Migration created in correct directory
- [ ] `upgrade()` function complete and tested
- [ ] `downgrade()` function complete and tested
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)
- [ ] Database state verified after migration

---

### 2.2 Schema Documentation

#### Table: `users` (Modified)

**Action**: [x] Modified Existing

**New Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| google_id | VARCHAR(255) | YES | NULL | Google OAuth user ID for account linking |

**New Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| ix_users_google_id | google_id | BTREE (Partial) | Unique lookup for Google OAuth users |

---

#### Table: `password_reset_tokens` (New)

**Action**: [x] New Table

**Schema Definition**:
```sql
CREATE TABLE password_reset_tokens (
    token_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    token VARCHAR(255) NOT NULL UNIQUE,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    used_at TIMESTAMP WITH TIME ZONE NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

**Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| token_id | SERIAL | NO | AUTO | Primary key |
| user_id | INTEGER (FK) | NO | - | User requesting password reset |
| token | VARCHAR(255) | NO | - | Secure random token (URL-safe base64) |
| expires_at | TIMESTAMP TZ | NO | - | Token expiration (1 hour from creation) |
| used_at | TIMESTAMP TZ | YES | NULL | Timestamp when token was used (single-use) |
| created_at | TIMESTAMP TZ | NO | NOW() | Token creation timestamp |

**Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| ix_password_reset_tokens_token | token | BTREE | Fast token lookup for validation |
| ix_password_reset_tokens_user_id | user_id | BTREE | Find tokens by user |
| ix_password_reset_tokens_expires_at | expires_at (partial) | BTREE | Cleanup expired tokens efficiently |

**Foreign Keys**:
| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| user_id | users(user_id) | CASCADE | CASCADE |

---

#### Table: `user_sessions` (Modified)

**Action**: [x] Modified Existing

**New Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| session_type | VARCHAR(20) | NO | 'nextauth' | Session type: nextauth, api_key, legacy_jwt |
| csrf_token | VARCHAR(255) | YES | NULL | CSRF token for additional security |

**Modified Fields**:
| Field Name | Old Type | New Type | Reason |
|------------|----------|----------|--------|
| session_token | VARCHAR(255) | VARCHAR(500) | NextAuth.js tokens can be longer |

**New Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| ck_user_sessions_type | CHECK | session_type IN ('nextauth', 'api_key', 'legacy_jwt') |

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [x] Table count in header (53 → 54 tables)
- [x] New table section (`password_reset_tokens`)
- [x] Modified table section (`users` - add google_id)
- [x] Modified table section (`user_sessions` - add session_type, csrf_token)

**Documentation Snippet** (copy into db_datamodel.md):
```markdown
#### Table: `password_reset_tokens`
- **Type**: Table
- **Description**: **[F070]** Secure password reset tokens with time-limited, single-use enforcement

**Fields**:
| Field      | Type                     | Nullable | Default | Description                              |
|------------|--------------------------|----------|---------|------------------------------------------|
| token_id   | INTEGER (PK)             | NO       | auto    | Primary key                              |
| user_id    | INTEGER (FK)             | NO       | -       | Foreign key to users                     |
| token      | VARCHAR(255)             | NO       | -       | Secure random token (unique)             |
| expires_at | TIMESTAMP WITH TIME ZONE | NO       | -       | Token expiration (1 hour from creation)  |
| used_at    | TIMESTAMP WITH TIME ZONE | YES      | NULL    | Timestamp when token was used            |
| created_at | TIMESTAMP WITH TIME ZONE | NO       | now()   | Token creation timestamp                 |

**Indexes**:
- PRIMARY KEY: `pk_password_reset_tokens` on (token_id)
- UNIQUE: `uq_password_reset_tokens_token` on (token)
- INDEX: `ix_password_reset_tokens_user_id` on (user_id)
- INDEX: `ix_password_reset_tokens_expires_at` on (expires_at) WHERE used_at IS NULL

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE

**Notes**:
- ⚠️ **F070 Feature**: Part of NextAuth.js migration for secure password reset
- ⚠️ **Single-Use**: Token becomes invalid after first use (used_at is set)
- ⚠️ **Time-Limited**: Tokens expire 1 hour after creation
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [x] Test fixtures updated to include new tables
- [x] Test data factories created for `password_reset_tokens`
- [x] Database session fixtures compatible with new schema

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoints will be added/modified

---

### 3.1 Endpoints Added/Modified

#### Endpoint 1: Google OAuth Callback

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **Backend URL** | `/api/v1/auth/oauth/google` |
| **Frontend URL** | `/api/v1/auth/oauth/google` |
| **Authentication** | None (called by NextAuth.js internally) |
| **Authorization** | Internal use only (verify request origin) |

**Request Schema**:
```json
{
  "email": "user@example.com",
  "name": "John Doe",
  "picture": "https://lh3.googleusercontent.com/...",
  "sub": "google-user-id-12345"
}
```

**Response Schema (Success - 200)**:
```json
{
  "id": 123,
  "email": "user@example.com",
  "name": "John Doe",
  "tier": "free",
  "is_verified": true
}
```

**Business Logic**:
1. Check if user exists by email
2. If not exists: Create new user with Google profile data, mark as verified
3. If exists but no google_id: Link Google account to existing user
4. If exists with google_id: Verify google_id matches, return user
5. Return user object for NextAuth.js session

---

#### Endpoint 2: Forgot Password

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **Backend URL** | `/api/v1/auth/forgot-password` |
| **Frontend URL** | `/api/v1/auth/forgot-password` |
| **Authentication** | None |
| **Authorization** | Public |

**Request Schema**:
```json
{
  "email": "user@example.com"
}
```

**Response Schema (Success - 200)**:
```json
{
  "message": "If that email exists, a password reset link was sent."
}
```

**Business Logic**:
1. Always return success message (prevent email enumeration)
2. If user exists:
   - Generate secure random token (32 bytes, URL-safe base64)
   - Store token with 1-hour expiration in `password_reset_tokens`
   - Send email with reset link
3. If user doesn't exist: Return success but don't send email

---

#### Endpoint 3: Reset Password

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **Backend URL** | `/api/v1/auth/reset-password` |
| **Frontend URL** | `/api/v1/auth/reset-password` |
| **Authentication** | None |
| **Authorization** | Public (but requires valid token) |

**Request Schema**:
```json
{
  "token": "secure-random-token",
  "new_password": "newSecurePassword123!"
}
```

**Response Schema (Success - 200)**:
```json
{
  "message": "Password reset successful"
}
```

**Response Schema (Error - 400)**:
```json
{
  "detail": "Invalid or expired reset token"
}
```

**Business Logic**:
1. Find token in database (must be unused and not expired)
2. Validate token hasn't been used (used_at IS NULL)
3. Validate token hasn't expired (expires_at > NOW())
4. Hash new password and update user
5. Mark token as used (set used_at)
6. Send confirmation email
7. Return success

---

#### Endpoint 4: NextAuth.js Session Validation (Internal)

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/auth/session` |
| **Frontend URL** | `/api/v1/auth/session` |
| **Authentication** | NextAuth.js session cookie |
| **Authorization** | Any authenticated user |

**Request**: Cookie `podforger-session` with NextAuth.js JWT

**Response Schema (Success - 200)**:
```json
{
  "user_id": 123,
  "email": "user@example.com",
  "name": "John Doe",
  "tier": "free",
  "is_verified": true,
  "role": "user"
}
```

**Response Schema (Error - 401)**:
```json
{
  "detail": "Not authenticated. No session cookie found."
}
```

**Business Logic**:
1. Extract `podforger-session` cookie from request
2. Decode and validate NextAuth.js JWT using shared secret
3. Verify token not expired
4. Fetch user from database using ID from token
5. Return user object

---

### 3.2 Modified Dependencies

#### `get_current_user` Dependency Update

**Current Implementation** (`backend/app/api/dependencies.py`):
```python
# CURRENT: Reads JWT from Authorization header
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    # Validates Bearer token from header
```

**New Implementation**:
```python
# NEW: Reads JWT from httpOnly cookie
async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db)
) -> User:
    # 1. Extract session cookie
    session_cookie = request.cookies.get("podforger-session")
    if not session_cookie:
        raise HTTPException(status_code=401, detail="Not authenticated")

    # 2. Decode NextAuth.js JWT
    payload = decode_nextauth_token(session_cookie)

    # 3. Fetch user from database
    user_id = payload.get("sub")
    user = await get_user_by_id(db, user_id)

    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return user
```

---

### 3.3 Frontend/Backend URL Alignment Verification

**URL Comparison Table**:
| Backend URL | Frontend URL | Match? |
|-------------|--------------|--------|
| /api/v1/auth/oauth/google | /api/v1/auth/oauth/google | ✅ |
| /api/v1/auth/forgot-password | /api/v1/auth/forgot-password | ✅ |
| /api/v1/auth/reset-password | /api/v1/auth/reset-password | ✅ |
| /api/v1/auth/session | /api/v1/auth/session | ✅ |

---

### 3.4 docs/api-design.md Update

**Sections to Update**:
- [x] Authentication section (update to describe cookie-based auth)
- [x] New endpoints documentation
- [x] Update existing endpoints to reflect cookie auth

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **NO** - No seed data required

### 4.1 Environment Variables

**New Environment Variables**:

| Variable Name | Required | Default | Description |
|---------------|----------|---------|-------------|
| NEXTAUTH_SECRET | Yes | - | Shared secret with NextAuth.js for JWT validation (32+ chars) |
| NEXTAUTH_URL | Yes | - | Frontend URL (e.g., https://www.podforger.com) |
| GOOGLE_CLIENT_ID | Yes | - | Google OAuth Client ID |
| GOOGLE_CLIENT_SECRET | Yes | - | Google OAuth Client Secret |

**Configuration Documentation**:
- [x] Add to `.env.example`
- [x] Document in `docs/deployment.md`
- [x] Validate in application startup

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/core/test_nextauth.py`

**Test Cases Required**:

```python
# Test 1: Valid token decoding
def test_decode_valid_nextauth_token():
    """Test decoding valid NextAuth.js token."""
    token = generate_test_token(user_id="123", expires_in=3600)
    payload = decode_nextauth_token(token)
    assert payload["sub"] == "123"

# Test 2: Expired token
def test_decode_expired_token_raises_401():
    """Test expired token raises HTTPException."""
    token = generate_test_token(user_id="123", expires_in=-3600)
    with pytest.raises(HTTPException) as exc:
        decode_nextauth_token(token)
    assert exc.value.status_code == 401
    assert "expired" in exc.value.detail.lower()

# Test 3: Invalid token
def test_decode_invalid_token_raises_401():
    """Test invalid token raises HTTPException."""
    with pytest.raises(HTTPException) as exc:
        decode_nextauth_token("invalid-token")
    assert exc.value.status_code == 401

# Test 4: Missing cookie
def test_missing_session_cookie_raises_401():
    """Test missing session cookie raises HTTPException."""
    with pytest.raises(HTTPException) as exc:
        validate_session_cookie(None)
    assert exc.value.status_code == 401
```

**Test File**: `backend/tests/unit/services/test_password_reset_service.py`

```python
# Test 1: Token generation
def test_generate_reset_token():
    """Test secure token generation."""
    token = generate_reset_token()
    assert len(token) >= 32
    assert token.isalnum() or '_' in token or '-' in token

# Test 2: Token validation - valid
async def test_validate_reset_token_valid():
    """Test valid token validation."""
    # Create token in DB
    token = await create_password_reset_token(user_id=1)
    # Validate
    result = await validate_reset_token(token.token)
    assert result.user_id == 1

# Test 3: Token validation - expired
async def test_validate_reset_token_expired():
    """Test expired token rejected."""
    token = await create_password_reset_token(user_id=1, expires_in=-3600)
    with pytest.raises(HTTPException) as exc:
        await validate_reset_token(token.token)
    assert exc.value.status_code == 400
    assert "expired" in exc.value.detail.lower()

# Test 4: Token validation - already used
async def test_validate_reset_token_already_used():
    """Test used token rejected."""
    token = await create_password_reset_token(user_id=1)
    await use_reset_token(token.token)
    with pytest.raises(HTTPException) as exc:
        await validate_reset_token(token.token)
    assert exc.value.status_code == 400
```

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/api/test_auth_nextauth.py`

**Test Cases Required**:
```python
# Test 1: Protected endpoint requires session cookie
@pytest.mark.asyncio
async def test_protected_endpoint_requires_session(client: AsyncClient):
    """Test protected endpoint rejects request without session cookie."""
    response = await client.get("/api/v1/podcasts")
    assert response.status_code == 401
    assert "Not authenticated" in response.json()["detail"]

# Test 2: Protected endpoint with valid session
@pytest.mark.asyncio
async def test_protected_endpoint_with_valid_session(
    client: AsyncClient, test_user
):
    """Test protected endpoint accepts valid session cookie."""
    token = generate_nextauth_token(user_id=str(test_user.id))
    client.cookies.set("podforger-session", token)
    response = await client.get("/api/v1/podcasts")
    assert response.status_code == 200

# Test 3: Google OAuth creates new user
@pytest.mark.asyncio
async def test_google_oauth_creates_user(client: AsyncClient):
    """Test Google OAuth creates new user."""
    response = await client.post("/api/v1/auth/oauth/google", json={
        "email": "newuser@gmail.com",
        "name": "New User",
        "sub": "google-123"
    })
    assert response.status_code == 200
    assert response.json()["email"] == "newuser@gmail.com"
    assert response.json()["is_verified"] == True

# Test 4: Password reset flow
@pytest.mark.asyncio
async def test_password_reset_flow(client: AsyncClient, test_user):
    """Test complete password reset flow."""
    # Request reset
    response = await client.post("/api/v1/auth/forgot-password", json={
        "email": test_user.email
    })
    assert response.status_code == 200

    # Get token from DB (in real test, mock email)
    token = await get_latest_reset_token(test_user.id)

    # Reset password
    response = await client.post("/api/v1/auth/reset-password", json={
        "token": token.token,
        "new_password": "NewSecurePassword123!"
    })
    assert response.status_code == 200
```

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Cookie-based (httpOnly, SameSite=lax, Secure)
- [x] **Authorization Required**: Validated via JWT in cookie
- [x] **Input Validation**: All inputs validated via Pydantic
- [x] **Output Sanitization**: No user input in HTML responses

---

### 6.1 Security Features

| Feature | Implementation |
|---------|---------------|
| **httpOnly Cookies** | Cookie inaccessible to JavaScript, immune to XSS theft |
| **SameSite=lax** | CSRF protection for cross-site requests |
| **Secure=true** | Cookie only sent over HTTPS (production) |
| **JWT Expiration** | 30-day session with automatic refresh |
| **Password Reset** | Single-use, 1-hour expiration tokens |
| **Email Enumeration Prevention** | Always return success on forgot-password |

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy ORM
- [x] **XSS Prevention**: httpOnly cookies eliminate token theft
- [x] **CSRF Prevention**: SameSite=lax cookie attribute
- [x] **Authentication**: JWT validated from cookie on all protected endpoints
- [x] **Authorization**: Role/permission checks preserved
- [x] **Secrets Management**: NEXTAUTH_SECRET in environment variables
- [x] **Rate Limiting**: Existing rate limits apply to new endpoints
- [x] **HTTPS Only**: Secure cookie flag enforced in production

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Token Validation | < 50ms | No database lookup (JWT verification only) |
| Session Lookup | < 100ms | Indexed user_id lookup |
| Password Reset | < 2s | Including email send (async) |

### 7.1 Database Performance

**Optimizations**:
- [x] JWT validation requires NO database lookup (in-memory signature verification)
- [x] User fetch by ID uses primary key (instant)
- [x] Password reset token lookup uses unique index

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create**:
- `backend/app/core/nextauth.py` - NextAuth.js token validation
- `backend/app/models/password_reset_token.py` - Password reset model
- `backend/app/services/password_reset_service.py` - Password reset logic
- `backend/app/schemas/password_reset.py` - Pydantic schemas

**Files to Modify**:
- `backend/app/api/dependencies.py` - Update `get_current_user`
- `backend/app/api/routes/auth.py` - Add new endpoints
- `backend/app/models/user.py` - Add `google_id` field
- `backend/app/main.py` - Update CORS for credentials
- `backend/app/core/config.py` - Add NEXTAUTH_SECRET setting

---

### 8.2 Key Implementation: NextAuth.js Token Validator

**File**: `backend/app/core/nextauth.py`

```python
"""NextAuth.js token validation for FastAPI backend."""
import jwt
from fastapi import HTTPException, Request
from typing import Optional

from app.core.config import settings


def decode_nextauth_token(token: str) -> dict:
    """
    Decode and validate NextAuth.js JWT token.

    NextAuth.js uses HS256 algorithm with NEXTAUTH_SECRET.

    Args:
        token: JWT token string from podforger-session cookie

    Returns:
        dict: Decoded token payload with user info

    Raises:
        HTTPException: If token is invalid or expired
    """
    try:
        payload = jwt.decode(
            token,
            settings.NEXTAUTH_SECRET,
            algorithms=["HS256"],
            options={
                "verify_signature": True,
                "verify_exp": True,
                "verify_iat": True,
            }
        )
        return payload

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=401,
            detail="Session expired. Please log in again."
        )
    except jwt.InvalidTokenError as e:
        raise HTTPException(
            status_code=401,
            detail=f"Invalid session token: {str(e)}"
        )


def get_session_cookie(request: Request) -> Optional[str]:
    """
    Extract NextAuth.js session cookie from request.

    Args:
        request: FastAPI request object

    Returns:
        Session cookie value or None
    """
    return request.cookies.get("podforger-session")


async def validate_session_cookie(
    cookie: Optional[str]
) -> dict:
    """
    Validate session cookie and return payload.

    Args:
        cookie: Session cookie value

    Returns:
        dict: Validated token payload

    Raises:
        HTTPException: If cookie missing or invalid
    """
    if not cookie:
        raise HTTPException(
            status_code=401,
            detail="Not authenticated. No session cookie found."
        )

    return decode_nextauth_token(cookie)
```

---

### 8.3 TDD Implementation Workflow

**Step 1: RED (Write Failing Tests First)**
```bash
# Run tests - should fail
pytest backend/tests/unit/core/test_nextauth.py -v
# Expected: 4 failures (functions don't exist)
```

**Step 2: GREEN (Implement to Pass)**
```bash
# Implement backend/app/core/nextauth.py
# Run tests - should pass
pytest backend/tests/unit/core/test_nextauth.py -v
# Expected: 4 passed
```

**Step 3: REFACTOR**
```bash
# Clean up code, add docstrings, optimize
# Run tests again to ensure no regression
pytest backend/tests/unit/core/test_nextauth.py -v
```

---

## 9. Rollback Plan

### Rollback Triggers
- [ ] Deployment causes authentication failures
- [ ] Database migration fails
- [ ] NextAuth.js token validation doesn't work
- [ ] CORS issues prevent cookie transmission

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Rollback Database Migration**
```bash
alembic downgrade -1
alembic current  # Verify rollback
```

**Step 3: Restore Bearer Token Auth**
- Frontend reverts to localStorage JWT
- Backend reverts to Authorization header validation

**Step 4: Verify Application**
```bash
curl http://localhost:8000/health
pytest tests/smoke/
```

---

## 10. Acceptance Criteria

### Functional Criteria
- [ ] Backend validates NextAuth.js JWT from cookie
- [ ] Google OAuth creates/links user accounts
- [ ] Password reset flow works end-to-end
- [ ] All protected endpoints work with cookie auth
- [ ] Error messages are user-friendly

### Technical Criteria
- [ ] No Authorization header required for cookie-based auth
- [ ] CORS configured for credentials
- [ ] All new endpoints return correct status codes
- [ ] Database migration is reversible

### Security Criteria
- [ ] JWT validated from httpOnly cookie only
- [ ] No JWT tokens in localStorage (frontend responsibility)
- [ ] Password reset tokens are single-use
- [ ] Password reset tokens expire after 1 hour
- [ ] Email enumeration prevented on forgot-password

---

## 11. Definition of Done

### Code Quality
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85% for new code
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation
- [ ] This design document complete
- [ ] API changes documented in `docs/api-design.md`
- [ ] DB changes documented in `docs/db_datamodel.md`
- [ ] `CLAUDE.md` updated (cookie-based auth pattern)
- [ ] Code comments added for complex logic
- [ ] Docstrings added for all public functions

### Database
- [ ] Alembic migration created and tested
- [ ] Migration rollback (`downgrade`) tested
- [ ] `docs/db_datamodel.md` updated with new schema
- [ ] Test database schema updated

### API Alignment
- [ ] Backend endpoints match frontend calls (verified)
- [ ] `docs/api-design.md` documents all endpoints
- [ ] Request/response schemas match
- [ ] OpenAPI schema validated

### Code Review
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

---

## Cross-References

### Related Documents
- **Frontend Design**: `docs/design/DD-F070-NextAuth-Migration-Frontend.md`
- **Implementation Prompt**: `docs/prompts/F070-backend-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F070-backend-review-prompt.md`
- **Agent Launch**: `docs/prompts/F070-agent-launch.md`

### Related Features
- **Depends On**: None
- **Blocks**: Security Audit, Production Launch
- **Related**: F070-Frontend (NextAuth.js frontend implementation)

### Git Branch
- **Branch Name**: `feature/F070-nextauth-migration`

---

**Document End**
