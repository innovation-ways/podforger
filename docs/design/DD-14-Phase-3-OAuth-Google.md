# DD-14 Phase 3: OAuth Infrastructure & Google OAuth

**Phase:** 3 of 5
**Document Version:** 1.0
**Created:** 2025-11-06
**Status:** 🟡 Planning
**Priority:** 🔵 High
**Estimated Effort:** 2 weeks
**Prerequisites:** Phase 1 (Email Delivery), Phase 2 (Rate Limiting)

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

Implement OAuth 2.0 authentication infrastructure with Google as the first provider:
- Database schema for OAuth user accounts
- FastAPI-Users OAuth integration
- Google OAuth 2.0 implementation
- Account linking by email
- OAuth-specific user workflows

### Why Google First?

- **Most Popular**: 80%+ of users have Google accounts
- **Best Documentation**: Mature OAuth 2.0 implementation
- **Reliable**: High uptime, low latency
- **Extensible**: Pattern established for other providers (Phases 4)

### User Experience Goals

```
┌─────────────────────────────────────────────────────────────┐
│                      Login Page                              │
│                                                               │
│  ┌────────────────────────────────────────────────────┐     │
│  │  Email: _________________________________           │     │
│  │  Password: ______________________________           │     │
│  │                                                      │     │
│  │          [  Login with Email  ]                     │     │
│  └────────────────────────────────────────────────────┘     │
│                                                               │
│                      - OR -                                   │
│                                                               │
│         [🔵 Sign in with Google         ]                    │
│                                                               │
└───────────────────────────────────────────────────────────────┘

User clicks "Sign in with Google"
    ↓
Redirected to Google OAuth consent screen
    ↓
User approves: email, profile access
    ↓
Redirected back to PodForger with auth code
    ↓
Backend exchanges code for tokens
    ↓
Two scenarios:
    1. New user: Create account automatically (is_verified=true)
    2. Existing email: Link to existing account (send notification email)
    ↓
User logged in with JWT token
```

---

## Current State Analysis

### Existing Authentication Infrastructure

**User Model** (`backend/app/models/user.py`):

```python
class User(Base, SQLAlchemyBaseUserTable[int]):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(1024), nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True)
    is_verified: Mapped[bool] = mapped_column(default=False)
    is_superuser: Mapped[bool] = mapped_column(default=False)
    # ... other fields
```

**Issues for OAuth:**
- ❌ No `oauth_provider` field
- ❌ No `oauth_id` field (provider's user ID)
- ❌ No `oauth_metadata` field (profile data, avatar URL, etc.)
- ✅ `hashed_password` can be nullable (OAuth users don't need password)
- ✅ `is_verified` field exists (OAuth users are pre-verified)

### FastAPI-Users OAuth Support

FastAPI-Users has built-in OAuth support:

```python
from fastapi_users.authentication import AuthenticationBackend
from httpx_oauth.clients.google import GoogleOAuth2

# OAuth client
google_oauth_client = GoogleOAuth2(
    client_id="your-client-id",
    client_secret="your-client-secret",
)

# OAuth router (automatic)
oauth_router = fastapi_users.get_oauth_router(
    google_oauth_client,
    auth_backend,
    secret_key=settings.SECRET_KEY,
    associate_by_email=True,  # Link accounts with same email
    is_verified_by_default=True,  # OAuth emails pre-verified
)

# Creates routes automatically:
# GET  /auth/google/authorize  - Redirect to Google
# GET  /auth/google/callback   - Handle Google callback
```

**Conclusion:** Minimal implementation needed, FastAPI-Users handles OAuth flow.

---

## Technical Requirements

### Functional Requirements

| ID | Requirement | Priority | Acceptance Criteria |
|----|-------------|----------|---------------------|
| FR-3.1 | Google OAuth 2.0 login | 🔴 Critical | Users can log in with Google account |
| FR-3.2 | Automatic account creation | 🔴 Critical | New Google users get account automatically |
| FR-3.3 | Account linking by email | 🔴 Critical | Existing email users can link Google account |
| FR-3.4 | OAuth profile data storage | 🟡 Medium | Store Google profile data (name, avatar) |
| FR-3.5 | Pre-verified email for OAuth | 🟡 Medium | OAuth users have is_verified=true |
| FR-3.6 | Password optional for OAuth users | 🟡 Medium | OAuth-only users can exist without password |
| FR-3.7 | Account linking notification | 🟢 Low | Email when Google account linked |
| FR-3.8 | Unlink OAuth provider | 🟢 Low | Users can disconnect Google account |

### Non-Functional Requirements

| ID | Requirement | Target | Measurement |
|----|-------------|--------|-------------|
| NFR-3.1 | OAuth flow latency | <2s (p95) | Time from click to logged in |
| NFR-3.2 | Google API success rate | >99% | OAuth token exchange success |
| NFR-3.3 | Account linking success | 100% | No duplicate accounts |
| NFR-3.4 | Test coverage | ≥80% | pytest-cov report |
| NFR-3.5 | Database migration safety | Zero downtime | Rollback tested |

### Security Requirements

| ID | Requirement | Implementation |
|----|-------------|----------------|
| SR-3.1 | State parameter validation | CSRF protection via state token |
| SR-3.2 | Secure token storage | Never log access tokens |
| SR-3.3 | Minimal OAuth scopes | Only request: email, profile |
| SR-3.4 | Token expiry handling | Refresh tokens not stored (use JWT after login) |
| SR-3.5 | Redirect URI validation | Whitelist exact callback URLs |

---

## Architecture Design

### System Context Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    PodForger Frontend                        │
│                                                               │
│  User clicks "Sign in with Google"                          │
└────────────────────────┬──────────────────────────────────── ┘
                         │
                         │ GET /auth/google/authorize
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                    PodForger Backend                         │
│                                                               │
│  FastAPI-Users OAuth Router                                  │
│    │                                                          │
│    │ 1. Generate state token                                │
│    │ 2. Build Google OAuth URL                              │
│    │ 3. Redirect to Google                                  │
│    └───────────────────────┐                                │
└────────────────────────────┼────────────────────────────────┘
                             │
                             │ 302 Redirect
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                    Google OAuth Server                       │
│                                                               │
│  1. Show consent screen (email, profile access)             │
│  2. User approves                                            │
│  3. Redirect to callback with auth code                     │
└────────────────────────────┬────────────────────────────────┘
                             │
                             │ GET /auth/google/callback?code=XXX&state=YYY
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                    PodForger Backend                         │
│                                                               │
│  FastAPI-Users OAuth Callback Handler                        │
│    │                                                          │
│    │ 1. Validate state token (CSRF protection)              │
│    │ 2. Exchange auth code for access token                 │
│    │ 3. Fetch user profile from Google                      │
│    │ 4. Check if user exists (by email or oauth_id)         │
│    │ 5. Create or link account                              │
│    │ 6. Generate JWT token                                  │
│    │ 7. Return JWT to frontend                              │
│    └───────────────────────┐                                │
└────────────────────────────┼────────────────────────────────┘
                             │
                             │ 200 OK + JWT token
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                    PodForger Frontend                        │
│                                                               │
│  Store JWT token, redirect to dashboard                     │
└─────────────────────────────────────────────────────────────┘
```

### Database Schema Changes

#### New Columns in `users` Table

```sql
-- OAuth provider identification
ALTER TABLE users
  ADD COLUMN oauth_provider VARCHAR(50) NULL,
  ADD COLUMN oauth_id VARCHAR(255) NULL,
  ADD COLUMN oauth_metadata JSONB NULL;

-- Make password optional (OAuth users don't need password)
ALTER TABLE users
  ALTER COLUMN hashed_password DROP NOT NULL;

-- Unique constraint: one account per provider
CREATE UNIQUE INDEX uq_users_oauth_provider_id
  ON users(oauth_provider, oauth_id)
  WHERE oauth_provider IS NOT NULL;

-- Allow lookup by provider and ID
CREATE INDEX idx_users_oauth_provider
  ON users(oauth_provider);
```

**Field Descriptions:**

| Field | Type | Purpose | Example |
|-------|------|---------|---------|
| `oauth_provider` | VARCHAR(50) | OAuth provider name | "google", "facebook", "twitter" |
| `oauth_id` | VARCHAR(255) | Provider's user ID | "102345678901234567890" |
| `oauth_metadata` | JSONB | Profile data | `{"name": "John Doe", "picture": "https://..."}` |

**Example OAuth User Record:**

```json
{
  "user_id": 42,
  "email": "john@gmail.com",
  "hashed_password": null,
  "oauth_provider": "google",
  "oauth_id": "102345678901234567890",
  "oauth_metadata": {
    "name": "John Doe",
    "given_name": "John",
    "family_name": "Doe",
    "picture": "https://lh3.googleusercontent.com/a/...",
    "locale": "en",
    "verified_email": true
  },
  "is_verified": true,
  "is_active": true
}
```

### OAuth Flow Sequence Diagram

```
User          Frontend      Backend        Google        Database
 │                │             │              │              │
 │ Click "Sign in │             │              │              │
 │  with Google"  │             │              │              │
 │────────────────>             │              │              │
 │                │             │              │              │
 │                │ GET /auth/google/authorize │              │
 │                │────────────>│              │              │
 │                │             │              │              │
 │                │             │ Generate state token         │
 │                │             │ Build OAuth URL              │
 │                │             │              │              │
 │                │  302 Redirect to Google    │              │
 │                │<────────────│              │              │
 │                │             │              │              │
 │                │ Redirect    │              │              │
 │<───────────────│             │              │              │
 │                │             │              │              │
 │   OAuth consent screen       │              │              │
 │──────────────────────────────>              │              │
 │                │             │              │              │
 │   User approves              │              │              │
 │──────────────────────────────>              │              │
 │                │             │              │              │
 │                │             │  302 Redirect to callback   │
 │<──────────────────────────────              │              │
 │                │             │              │              │
 │                │ GET /auth/google/callback?code=XXX         │
 │                │────────────>│              │              │
 │                │             │              │              │
 │                │             │ Validate state              │
 │                │             │              │              │
 │                │             │ Exchange code for token      │
 │                │             │─────────────>│              │
 │                │             │              │              │
 │                │             │<─────────────│              │
 │                │             │ Access token │              │
 │                │             │              │              │
 │                │             │ Fetch user profile           │
 │                │             │─────────────>│              │
 │                │             │              │              │
 │                │             │<─────────────│              │
 │                │             │ User data    │              │
 │                │             │              │              │
 │                │             │  Query by email or oauth_id │
 │                │             │──────────────────────────────>
 │                │             │              │              │
 │                │             │<──────────────────────────────
 │                │             │ Existing user? │              │
 │                │             │              │              │
 │                │             │  IF NEW: Create user         │
 │                │             │  IF EXISTS: Link account     │
 │                │             │──────────────────────────────>
 │                │             │              │              │
 │                │             │  Generate JWT token          │
 │                │             │              │              │
 │                │   200 OK    │              │              │
 │                │   + JWT     │              │              │
 │                │<────────────│              │              │
 │                │             │              │              │
 │  Store JWT     │             │              │              │
 │  Redirect to   │             │              │              │
 │  dashboard     │             │              │              │
 │────────────────>             │              │              │
```

---

## Implementation Plan

### Task Breakdown (TDD-Driven)

#### Task 3.1: Database Migration for OAuth Fields (2 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/unit/models/test_user_oauth_fields.py`:

```python
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User

@pytest.mark.asyncio
async def test_user_can_have_oauth_provider(test_db: AsyncSession):
    """Should allow oauth_provider field"""
    user = User(
        email="oauth@example.com",
        hashed_password=None,  # OAuth user, no password
        oauth_provider="google",
        oauth_id="102345678901234567890",
        is_verified=True,
    )

    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)

    assert user.oauth_provider == "google"
    assert user.oauth_id == "102345678901234567890"
    assert user.hashed_password is None

@pytest.mark.asyncio
async def test_oauth_provider_and_id_are_unique(test_db: AsyncSession):
    """Should enforce unique constraint on (oauth_provider, oauth_id)"""
    # Create first user
    user1 = User(
        email="user1@example.com",
        oauth_provider="google",
        oauth_id="123456",
        is_verified=True,
    )
    test_db.add(user1)
    await test_db.commit()

    # Attempt to create duplicate
    user2 = User(
        email="user2@example.com",  # Different email
        oauth_provider="google",
        oauth_id="123456",  # Same OAuth ID - should fail
        is_verified=True,
    )
    test_db.add(user2)

    with pytest.raises(IntegrityError):
        await test_db.commit()

@pytest.mark.asyncio
async def test_user_can_have_both_password_and_oauth(test_db: AsyncSession):
    """Should allow user to have both password and OAuth linked"""
    user = User(
        email="both@example.com",
        hashed_password="$2b$12$hashed_password_here",
        oauth_provider="google",
        oauth_id="789012",
        is_verified=True,
    )

    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)

    assert user.hashed_password is not None
    assert user.oauth_provider == "google"

@pytest.mark.asyncio
async def test_oauth_metadata_stores_json(test_db: AsyncSession):
    """Should store OAuth profile data as JSON"""
    user = User(
        email="metadata@example.com",
        oauth_provider="google",
        oauth_id="999000",
        oauth_metadata={
            "name": "John Doe",
            "picture": "https://example.com/avatar.jpg",
            "locale": "en",
        },
        is_verified=True,
    )

    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)

    assert user.oauth_metadata["name"] == "John Doe"
    assert user.oauth_metadata["picture"] == "https://example.com/avatar.jpg"
```

**🟢 GREEN - Create Migration:**

Create Alembic migration:

```bash
cd backend
alembic revision -m "add_oauth_fields_to_users"
```

Edit generated migration file:

```python
"""add_oauth_fields_to_users

Revision ID: abc123def456
Revises: previous_revision
Create Date: 2025-11-06 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = 'abc123def456'
down_revision = 'previous_revision'
branch_labels = None
depends_on = None

def upgrade() -> None:
    # Add OAuth fields
    op.add_column('users', sa.Column('oauth_provider', sa.String(50), nullable=True))
    op.add_column('users', sa.Column('oauth_id', sa.String(255), nullable=True))
    op.add_column('users', sa.Column('oauth_metadata', postgresql.JSONB(), nullable=True))

    # Make hashed_password nullable (OAuth users don't need password)
    op.alter_column('users', 'hashed_password',
                    existing_type=sa.String(1024),
                    nullable=True)

    # Create unique constraint on (oauth_provider, oauth_id)
    op.create_index(
        'uq_users_oauth_provider_id',
        'users',
        ['oauth_provider', 'oauth_id'],
        unique=True,
        postgresql_where=sa.text('oauth_provider IS NOT NULL')
    )

    # Create index for lookups
    op.create_index('idx_users_oauth_provider', 'users', ['oauth_provider'])

def downgrade() -> None:
    # Remove indexes
    op.drop_index('idx_users_oauth_provider', table_name='users')
    op.drop_index('uq_users_oauth_provider_id', table_name='users')

    # Make hashed_password NOT NULL again
    op.alter_column('users', 'hashed_password',
                    existing_type=sa.String(1024),
                    nullable=False)

    # Remove OAuth columns
    op.drop_column('users', 'oauth_metadata')
    op.drop_column('users', 'oauth_id')
    op.drop_column('users', 'oauth_provider')
```

**Update User Model:**

Update `backend/app/models/user.py`:

```python
from sqlalchemy import String, Boolean, Integer, TIMESTAMP, JSON
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import JSONB
from typing import Optional, Dict, Any

class User(Base, SQLAlchemyBaseUserTable[int]):
    __tablename__ = "users"

    # Existing fields
    user_id: Mapped[int] = mapped_column("user_id", Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    hashed_password: Mapped[Optional[str]] = mapped_column(
        String(1024),
        nullable=True  # ✅ Now nullable for OAuth users
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)

    # OAuth fields (NEW)
    oauth_provider: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    oauth_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    oauth_metadata: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True
    )

    # Other existing fields...
    first_name: Mapped[Optional[str]]
    last_name: Mapped[Optional[str]]
    # ... etc
```

**🔵 REFACTOR:**
- Add docstrings to new fields
- Verify migration is reversible
- Run tests to confirm

---

#### Task 3.2: Google OAuth Client Configuration (2 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/unit/auth/test_oauth_config.py`:

```python
import pytest
from app.auth.oauth import get_google_oauth_client
from app.core.config import settings

def test_google_oauth_client_initializes():
    """Should initialize Google OAuth client with credentials"""
    client = get_google_oauth_client()

    assert client.client_id == settings.GOOGLE_CLIENT_ID
    assert client.client_secret == settings.GOOGLE_CLIENT_SECRET

def test_google_oauth_client_raises_without_credentials():
    """Should raise ValueError if credentials not configured"""
    # Temporarily clear credentials
    original_id = settings.GOOGLE_CLIENT_ID
    original_secret = settings.GOOGLE_CLIENT_SECRET

    settings.GOOGLE_CLIENT_ID = None
    settings.GOOGLE_CLIENT_SECRET = None

    with pytest.raises(ValueError, match="Google OAuth not configured"):
        get_google_oauth_client()

    # Restore credentials
    settings.GOOGLE_CLIENT_ID = original_id
    settings.GOOGLE_CLIENT_SECRET = original_secret

def test_google_oauth_scopes_are_minimal():
    """Should only request minimal required scopes"""
    client = get_google_oauth_client()

    # Check scopes
    expected_scopes = ["openid", "email", "profile"]
    assert set(client.scopes) == set(expected_scopes)
```

**🟢 GREEN - Implement Google OAuth Client:**

Update `backend/app/core/config.py`:

```python
class Settings(BaseSettings):
    # Existing settings...

    # Google OAuth Configuration
    GOOGLE_CLIENT_ID: Optional[str] = None
    GOOGLE_CLIENT_SECRET: Optional[str] = None
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/auth/google/callback"

    model_config = SettingsConfigDict(
        env_file=".env.dev",
        case_sensitive=True,
    )
```

Create `backend/app/auth/oauth.py`:

```python
from httpx_oauth.clients.google import GoogleOAuth2
from typing import Optional

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_google_oauth_client: Optional[GoogleOAuth2] = None

def get_google_oauth_client() -> GoogleOAuth2:
    """
    Get Google OAuth2 client singleton.

    Returns:
        GoogleOAuth2 client instance

    Raises:
        ValueError: If Google OAuth not configured
    """
    global _google_oauth_client

    if _google_oauth_client is None:
        if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
            raise ValueError("Google OAuth not configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET.")

        _google_oauth_client = GoogleOAuth2(
            client_id=settings.GOOGLE_CLIENT_ID,
            client_secret=settings.GOOGLE_CLIENT_SECRET,
            scopes=["openid", "email", "profile"],  # Minimal scopes
        )

        logger.info("google_oauth_client_initialized")

    return _google_oauth_client
```

---

#### Task 3.3: OAuth Router Integration (4 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/integration/test_google_oauth_flow.py`:

```python
import pytest
from httpx import AsyncClient
from unittest.mock import patch, AsyncMock

@pytest.mark.asyncio
async def test_google_authorize_redirects_to_google(client: AsyncClient):
    """Should redirect to Google OAuth authorization URL"""
    response = await client.get(
        "/auth/google/authorize",
        follow_redirects=False,
    )

    assert response.status_code == 307  # Temporary redirect
    assert "accounts.google.com" in response.headers["location"]
    assert "client_id=" in response.headers["location"]
    assert "redirect_uri=" in response.headers["location"]
    assert "scope=" in response.headers["location"]

@pytest.mark.asyncio
async def test_google_callback_creates_new_user(
    client: AsyncClient,
    test_db: AsyncSession,
):
    """Should create new user on first Google OAuth login"""
    # Mock Google OAuth responses
    mock_google_profile = {
        "sub": "102345678901234567890",
        "email": "newuser@gmail.com",
        "email_verified": True,
        "name": "New User",
        "given_name": "New",
        "family_name": "User",
        "picture": "https://lh3.googleusercontent.com/a/avatar.jpg",
        "locale": "en",
    }

    with patch('app.auth.oauth.google_oauth_client') as mock_client:
        # Mock token exchange
        mock_client.get_access_token.return_value = {
            "access_token": "mock_access_token",
            "token_type": "Bearer",
        }

        # Mock profile fetch
        mock_client.get_user_info.return_value = mock_google_profile

        # Simulate OAuth callback
        response = await client.get(
            "/auth/google/callback",
            params={
                "code": "mock_auth_code",
                "state": "mock_state",
            }
        )

    assert response.status_code == 200
    data = response.json()

    # Should return JWT token
    assert "access_token" in data
    assert data["token_type"] == "bearer"

    # Verify user created in database
    from app.models.user import User
    result = await test_db.execute(
        select(User).where(User.email == "newuser@gmail.com")
    )
    user = result.scalar_one_or_none()

    assert user is not None
    assert user.oauth_provider == "google"
    assert user.oauth_id == "102345678901234567890"
    assert user.is_verified is True  # OAuth users pre-verified
    assert user.oauth_metadata["name"] == "New User"

@pytest.mark.asyncio
async def test_google_callback_links_existing_user_by_email(
    client: AsyncClient,
    test_db: AsyncSession,
):
    """Should link Google account to existing user with same email"""
    # Create existing user with password
    from app.models.user import User
    from app.auth.password import hash_password

    existing_user = User(
        email="existing@gmail.com",
        hashed_password=hash_password("SecureP@ssw0rd123"),
        first_name="Existing",
        is_active=True,
        is_verified=False,  # Not yet verified
    )
    test_db.add(existing_user)
    await test_db.commit()
    await test_db.refresh(existing_user)

    # Mock Google OAuth profile with same email
    mock_google_profile = {
        "sub": "999888777666555",
        "email": "existing@gmail.com",
        "email_verified": True,
        "name": "Existing User",
        "picture": "https://lh3.googleusercontent.com/a/avatar.jpg",
    }

    with patch('app.auth.oauth.google_oauth_client') as mock_client:
        mock_client.get_access_token.return_value = {
            "access_token": "mock_access_token",
            "token_type": "Bearer",
        }
        mock_client.get_user_info.return_value = mock_google_profile

        response = await client.get(
            "/auth/google/callback",
            params={
                "code": "mock_auth_code",
                "state": "mock_state",
            }
        )

    assert response.status_code == 200

    # Verify user updated (not new user created)
    await test_db.refresh(existing_user)

    assert existing_user.oauth_provider == "google"
    assert existing_user.oauth_id == "999888777666555"
    assert existing_user.is_verified is True  # Now verified via OAuth
    assert existing_user.hashed_password is not None  # Password still exists

@pytest.mark.asyncio
async def test_google_callback_handles_invalid_state(client: AsyncClient):
    """Should reject callback with invalid state token (CSRF protection)"""
    response = await client.get(
        "/auth/google/callback",
        params={
            "code": "mock_auth_code",
            "state": "invalid_state_token",
        }
    )

    assert response.status_code == 400
    assert "invalid state" in response.json()["detail"].lower()
```

**🟢 GREEN - Implement OAuth Router:**

Update `backend/app/auth/__init__.py`:

```python
from fastapi_users import FastAPIUsers
from fastapi_users.authentication import AuthenticationBackend, BearerTransport, JWTStrategy

from app.models.user import User
from app.auth.user_manager import get_user_manager
from app.auth.backend import auth_backend
from app.auth.oauth import get_google_oauth_client
from app.core.config import settings

# Initialize FastAPI-Users
fastapi_users = FastAPIUsers[User, int](
    get_user_manager,
    [auth_backend],
)

# Current user dependencies (existing)
current_active_user = fastapi_users.current_user(active=True)
current_verified_user = fastapi_users.current_user(active=True, verified=True)
current_superuser = fastapi_users.current_user(active=True, superuser=True)

# Google OAuth router (NEW)
google_oauth_router = fastapi_users.get_oauth_router(
    get_google_oauth_client(),
    auth_backend,
    settings.SECRET_KEY,
    associate_by_email=True,  # Link accounts with same email
    is_verified_by_default=True,  # OAuth emails are pre-verified
    redirect_url=settings.GOOGLE_REDIRECT_URI,
)
```

Update `backend/app/api/routes/auth.py`:

```python
from fastapi import APIRouter, Depends
from app.auth import (
    fastapi_users,
    auth_backend,
    google_oauth_router,  # NEW
)

router = APIRouter()

# Existing auth routes
router.include_router(
    fastapi_users.get_auth_router(auth_backend),
    prefix="/jwt",
    tags=["auth"],
)

router.include_router(
    fastapi_users.get_register_router(UserRead, UserCreate),
    prefix="",
    tags=["auth"],
)

router.include_router(
    fastapi_users.get_reset_password_router(),
    prefix="",
    tags=["auth"],
)

router.include_router(
    fastapi_users.get_verify_router(UserRead),
    prefix="",
    tags=["auth"],
)

# Google OAuth routes (NEW)
router.include_router(
    google_oauth_router,
    prefix="/google",
    tags=["auth", "oauth"],
)

# This creates:
# GET  /auth/google/authorize  - Redirect to Google
# GET  /auth/google/callback   - Handle Google callback
```

**🔵 REFACTOR:**
- Extract OAuth configuration to separate file
- Add structured logging for OAuth events
- Verify all tests pass

---

#### Task 3.4: Account Linking Notification Email (2 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/unit/services/test_email_oauth_notifications.py`:

```python
import pytest
from unittest.mock import AsyncMock
from app.services.email_service import EmailService
from app.models.user import User

@pytest.mark.asyncio
async def test_send_account_linked_notification(email_service: EmailService):
    """Should send notification when OAuth account linked"""
    user = User(
        id=1,
        email="user@example.com",
        first_name="John",
        oauth_provider="google",
        oauth_id="123456",
    )

    result = await email_service.send_account_linked_notification(
        user=user,
        provider="Google",
    )

    assert result.status == "sent"
    assert result.message_id is not None

@pytest.mark.asyncio
async def test_account_linked_email_includes_security_info(
    email_service: EmailService,
    mock_email_provider: AsyncMock,
):
    """Should include security information in account linking email"""
    user = User(
        id=1,
        email="user@example.com",
        first_name="John",
    )

    await email_service.send_account_linked_notification(user, "Google")

    # Verify email content
    call_kwargs = mock_email_provider.send.call_args[1]
    html_content = call_kwargs['html_content']

    assert "Google account has been linked" in html_content
    assert "security" in html_content.lower()
    assert "unlink" in html_content.lower()
```

**🟢 GREEN - Implement Account Linking Email:**

Create `backend/app/templates/email/account_linked.html`:

```html
{% extends "base.html" %}

{% block content %}
<h2>{{ provider }} Account Linked</h2>

<p>Hi {{ user_name }},</p>

<p>
    Your {{ provider }} account has been successfully linked to your PodForger account.
    You can now log in using either your email/password or your {{ provider }} account.
</p>

<div style="background: #f3f4f6; padding: 15px; border-radius: 6px; margin: 20px 0;">
    <p style="margin: 0;"><strong>Linked Account:</strong></p>
    <p style="margin: 5px 0 0 0;">{{ linked_email }}</p>
</div>

<p>
    <strong>Security Note:</strong> If you didn't link this account, please secure your
    account immediately by changing your password and reviewing your account settings.
</p>

<p style="text-align: center; margin-top: 30px;">
    <a href="{{ account_settings_link }}" class="button">View Account Settings</a>
</p>
{% endblock %}
```

Create `backend/app/templates/email/account_linked.txt`:

```
{{ provider }} Account Linked - PodForger

Hi {{ user_name }},

Your {{ provider }} account has been successfully linked to your PodForger account.
You can now log in using either your email/password or your {{ provider }} account.

Linked Account: {{ linked_email }}

Security Note: If you didn't link this account, please secure your account
immediately by changing your password and reviewing your account settings.

View Account Settings: {{ account_settings_link }}

---
© 2025 PodForger. All rights reserved.
```

Update `backend/app/services/email_service.py`:

```python
async def send_account_linked_notification(
    self,
    user: User,
    provider: str,
) -> EmailDeliveryResult:
    """
    Send notification when OAuth account is linked.

    Args:
        user: User who linked account
        provider: OAuth provider name (e.g., "Google", "Facebook")

    Returns:
        EmailDeliveryResult with delivery status
    """
    return await self.send_email(
        to_email=user.email,
        subject=f"{provider} Account Linked - PodForger",
        template_name="account_linked",
        template_context={
            "user_name": user.first_name or user.email.split('@')[0],
            "provider": provider,
            "linked_email": user.email,
            "account_settings_link": f"{self.frontend_url}/settings/account",
        },
    )
```

**Update User Manager to Send Notification:**

Update `backend/app/auth/user_manager.py`:

```python
from app.services.email_service import get_email_service

class UserManager(IntegerIDMixin, BaseUserManager[User, int]):
    # Existing methods...

    async def on_after_oauth_login(
        self,
        user: User,
        is_new_user: bool,
        request: Optional[Request] = None,
    ):
        """
        Called after successful OAuth login.

        Args:
            user: User who logged in
            is_new_user: True if account was just created
            request: FastAPI request object
        """
        logger.info(
            "oauth_login",
            user_id=user.id,
            oauth_provider=user.oauth_provider,
            is_new_user=is_new_user,
        )

        # Send account linking notification (only for existing users)
        if not is_new_user and user.oauth_provider:
            try:
                email_service = get_email_service()
                await email_service.send_account_linked_notification(
                    user=user,
                    provider=user.oauth_provider.capitalize(),
                )
                logger.info("account_linked_notification_sent", user_id=user.id)
            except Exception as e:
                logger.error(
                    "account_linked_notification_failed",
                    user_id=user.id,
                    error=str(e),
                )
                # Don't fail login if email fails
```

---

#### Task 3.5: OAuth User Creation Logic (3 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/unit/auth/test_oauth_user_creation.py`:

```python
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.user_manager import UserManager
from app.models.user import User

@pytest.mark.asyncio
async def test_create_oauth_user_without_password(
    test_db: AsyncSession,
    user_manager: UserManager,
):
    """Should create OAuth user without password"""
    oauth_data = {
        "sub": "102345678901234567890",
        "email": "oauth@gmail.com",
        "email_verified": True,
        "name": "OAuth User",
        "given_name": "OAuth",
        "family_name": "User",
        "picture": "https://lh3.googleusercontent.com/a/avatar.jpg",
    }

    user = await user_manager.oauth_callback(
        oauth_name="google",
        access_token="mock_token",
        account_id=oauth_data["sub"],
        account_email=oauth_data["email"],
        expires_at=None,
        refresh_token=None,
        account_data=oauth_data,
    )

    assert user.email == "oauth@gmail.com"
    assert user.oauth_provider == "google"
    assert user.oauth_id == "102345678901234567890"
    assert user.hashed_password is None  # No password
    assert user.is_verified is True  # Pre-verified
    assert user.first_name == "OAuth"
    assert user.last_name == "User"

@pytest.mark.asyncio
async def test_oauth_user_stores_profile_metadata(
    test_db: AsyncSession,
    user_manager: UserManager,
):
    """Should store OAuth profile data in oauth_metadata"""
    oauth_data = {
        "sub": "123456789",
        "email": "metadata@gmail.com",
        "name": "Meta Data",
        "picture": "https://example.com/avatar.jpg",
        "locale": "en",
    }

    user = await user_manager.oauth_callback(
        oauth_name="google",
        access_token="mock_token",
        account_id=oauth_data["sub"],
        account_email=oauth_data["email"],
        account_data=oauth_data,
    )

    assert user.oauth_metadata is not None
    assert user.oauth_metadata["name"] == "Meta Data"
    assert user.oauth_metadata["picture"] == "https://example.com/avatar.jpg"
    assert user.oauth_metadata["locale"] == "en"

@pytest.mark.asyncio
async def test_link_oauth_to_existing_user_preserves_password(
    test_db: AsyncSession,
    user_manager: UserManager,
):
    """Should link OAuth to existing user without removing password"""
    # Create existing user with password
    from app.auth.password import hash_password

    existing_user = User(
        email="existing@gmail.com",
        hashed_password=hash_password("SecureP@ssw0rd123"),
        first_name="Existing",
        is_active=True,
        is_verified=False,
    )
    test_db.add(existing_user)
    await test_db.commit()

    original_password = existing_user.hashed_password

    # Link Google account
    oauth_data = {
        "sub": "987654321",
        "email": "existing@gmail.com",
        "email_verified": True,
        "name": "Existing User",
    }

    updated_user = await user_manager.oauth_callback(
        oauth_name="google",
        access_token="mock_token",
        account_id=oauth_data["sub"],
        account_email=oauth_data["email"],
        account_data=oauth_data,
    )

    # Verify OAuth linked
    assert updated_user.oauth_provider == "google"
    assert updated_user.oauth_id == "987654321"

    # Verify password preserved
    assert updated_user.hashed_password == original_password
    assert updated_user.hashed_password is not None

    # Verify verified status updated
    assert updated_user.is_verified is True
```

**🟢 GREEN - Implement OAuth Callback Logic:**

FastAPI-Users handles most of this automatically, but we can customize the user creation:

Update `backend/app/auth/user_manager.py`:

```python
from fastapi_users import schemas
from typing import Optional, Dict, Any

class UserManager(IntegerIDMixin, BaseUserManager[User, int]):
    # Existing methods...

    async def oauth_callback(
        self,
        oauth_name: str,
        access_token: str,
        account_id: str,
        account_email: str,
        expires_at: Optional[int] = None,
        refresh_token: Optional[str] = None,
        request: Optional[Request] = None,
        *,
        associate_by_email: bool = False,
        is_verified_by_default: bool = False,
        account_data: Optional[Dict[str, Any]] = None,
    ) -> User:
        """
        Handle OAuth callback from FastAPI-Users.

        This method is called by FastAPI-Users after successful OAuth login.
        It creates a new user or links to existing user.

        Args:
            oauth_name: Provider name ("google", "facebook", etc.)
            access_token: OAuth access token
            account_id: Provider's user ID
            account_email: User's email from provider
            expires_at: Token expiration timestamp
            refresh_token: OAuth refresh token (not used, we use JWT)
            request: FastAPI request object
            associate_by_email: Whether to link by email
            is_verified_by_default: Whether OAuth users are pre-verified
            account_data: Full profile data from provider

        Returns:
            User object (created or updated)
        """
        # Check if user exists by OAuth ID
        user = await self.user_db.get_by_oauth_account(oauth_name, account_id)

        if user:
            # User already logged in with this OAuth before
            logger.info(
                "oauth_login_existing_user",
                user_id=user.id,
                oauth_provider=oauth_name,
            )
            return user

        # Check if user exists by email (account linking)
        if associate_by_email:
            user = await self.user_db.get_by_email(account_email)

            if user:
                # Link OAuth to existing account
                user.oauth_provider = oauth_name
                user.oauth_id = account_id
                user.oauth_metadata = account_data
                user.is_verified = is_verified_by_default

                await self.user_db.update(user)

                logger.info(
                    "oauth_account_linked",
                    user_id=user.id,
                    oauth_provider=oauth_name,
                )

                # Send notification email
                await self.on_after_oauth_login(user, is_new_user=False, request=request)

                return user

        # Create new OAuth user
        user_create_dict = {
            "email": account_email,
            "hashed_password": None,  # OAuth users don't need password
            "is_verified": is_verified_by_default,
            "oauth_provider": oauth_name,
            "oauth_id": account_id,
            "oauth_metadata": account_data,
        }

        # Extract name from account_data
        if account_data:
            user_create_dict["first_name"] = account_data.get("given_name")
            user_create_dict["last_name"] = account_data.get("family_name")

        user = await self.user_db.create(user_create_dict)

        logger.info(
            "oauth_user_created",
            user_id=user.id,
            oauth_provider=oauth_name,
        )

        # Send welcome email
        await self.on_after_register(user, request=request)
        await self.on_after_oauth_login(user, is_new_user=True, request=request)

        return user
```

**Update User Database Methods:**

Create `backend/app/db/user_db.py`:

```python
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi_users.db import SQLAlchemyUserDatabase

from app.models.user import User

class UserDatabase(SQLAlchemyUserDatabase):
    """Extended user database with OAuth support."""

    async def get_by_oauth_account(
        self,
        oauth_provider: str,
        oauth_id: str,
    ) -> Optional[User]:
        """
        Get user by OAuth provider and ID.

        Args:
            oauth_provider: Provider name (e.g., "google")
            oauth_id: Provider's user ID

        Returns:
            User if found, None otherwise
        """
        statement = select(User).where(
            User.oauth_provider == oauth_provider,
            User.oauth_id == oauth_id,
        )
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email address.

        Args:
            email: User email

        Returns:
            User if found, None otherwise
        """
        statement = select(User).where(User.email == email)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()
```

---

## Monitoring & Observability

### Prometheus Metrics

Create `backend/app/auth/oauth_metrics.py`:

```python
from prometheus_client import Counter, Histogram

# OAuth login metrics
oauth_login_attempts_total = Counter(
    'oauth_login_attempts_total',
    'Total OAuth login attempts',
    ['provider', 'status']  # status: success, failed
)

oauth_account_created_total = Counter(
    'oauth_account_created_total',
    'OAuth accounts created',
    ['provider']
)

oauth_account_linked_total = Counter(
    'oauth_account_linked_total',
    'OAuth accounts linked to existing users',
    ['provider']
)

oauth_authorization_duration_seconds = Histogram(
    'oauth_authorization_duration_seconds',
    'OAuth authorization flow duration',
    ['provider'],
    buckets=[0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
)

oauth_token_exchange_duration_seconds = Histogram(
    'oauth_token_exchange_duration_seconds',
    'OAuth token exchange duration',
    ['provider'],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0]
)
```

### Structured Logging

```python
# OAuth login attempt
logger.info(
    "oauth_login_started",
    provider="google",
    redirect_uri=settings.GOOGLE_REDIRECT_URI,
)

# OAuth callback received
logger.info(
    "oauth_callback_received",
    provider="google",
    has_code=True,
    has_state=True,
)

# Account created
logger.info(
    "oauth_account_created",
    user_id=user.id,
    oauth_provider="google",
    email_verified=True,
)

# Account linked
logger.info(
    "oauth_account_linked",
    user_id=user.id,
    oauth_provider="google",
    had_password=user.hashed_password is not None,
)

# OAuth error
logger.error(
    "oauth_error",
    provider="google",
    error_type="invalid_state",
    error_message=str(e),
)
```

---

## Deployment Procedure

### Step 1: Register Google OAuth App

1. **Go to Google Cloud Console**: https://console.cloud.google.com
2. **Create Project** (or select existing): "PodForger"
3. **Enable Google+ API**: APIs & Services → Enable APIs
4. **Create OAuth Consent Screen**:
   - User Type: External
   - App Name: PodForger
   - Support Email: support@podforger.com
   - Authorized Domains: podforger.com
   - Scopes: email, profile, openid

5. **Create OAuth 2.0 Credentials**:
   - Application Type: Web application
   - Name: PodForger Production
   - Authorized Redirect URIs:
     - http://localhost:8000/auth/google/callback (dev)
     - https://podforger.com/auth/google/callback (production)

6. **Copy Credentials**:
   - Client ID: `123456789-abc123def456.apps.googleusercontent.com`
   - Client Secret: `GOCSPX-xxxxxxxxxxxxxxxxxxxxxxxx`

### Step 2: Environment Variables

Add to `.env.dev`:

```env
# Google OAuth
GOOGLE_CLIENT_ID=your-client-id-here.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=GOCSPX-your-client-secret-here
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/google/callback
```

Add to `.env.production`:

```env
# Google OAuth
GOOGLE_CLIENT_ID=production-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=GOCSPX-production-secret
GOOGLE_REDIRECT_URI=https://podforger.com/auth/google/callback
```

### Step 3: Install Dependencies

```bash
pip install httpx-oauth==0.13.0 python-multipart==0.0.6
```

Update `requirements.txt`:

```
httpx-oauth==0.13.0
python-multipart==0.0.6
```

### Step 4: Run Database Migration

```bash
cd backend
alembic upgrade head

# Verify migration
alembic current
# Should show: abc123def456 (head) add_oauth_fields_to_users
```

### Step 5: Run Tests

```bash
# Unit tests
pytest backend/tests/unit/auth/test_oauth_config.py -v
pytest backend/tests/unit/models/test_user_oauth_fields.py -v

# Integration tests
pytest backend/tests/integration/test_google_oauth_flow.py -v --cov

# All tests
pytest backend/tests/ -v --cov --cov-fail-under=80
```

### Step 6: Deploy

```bash
# Rebuild backend
docker-compose up -d --build backend

# Verify OAuth routes registered
docker-compose exec backend python -c "
from app.main import app
for route in app.routes:
    if 'google' in route.path:
        print(f'{route.methods} {route.path}')
"

# Expected output:
# {'GET'} /auth/google/authorize
# {'GET'} /auth/google/callback
```

### Step 7: Manual Testing

```bash
# 1. Start backend
docker-compose up

# 2. Open browser: http://localhost:8000/auth/google/authorize

# 3. Should redirect to Google OAuth consent screen

# 4. Approve access

# 5. Should redirect back with JWT token

# 6. Verify user created in database:
docker-compose exec postgres psql -U podforger -d podforger_db -c "
SELECT user_id, email, oauth_provider, oauth_id, is_verified
FROM users
WHERE oauth_provider IS NOT NULL;
"
```

---

## Rollback Procedures

### Immediate Rollback (< 5 minutes)

```bash
# Disable OAuth routes
# Comment out in backend/app/api/routes/auth.py:
# router.include_router(google_oauth_router, ...)

# Redeploy
docker-compose up -d --build backend
```

### Database Rollback

```bash
# Rollback migration
cd backend
alembic downgrade -1

# Verify rollback
alembic current

# Check that oauth fields removed
docker-compose exec postgres psql -U podforger -d podforger_db -c "\d users"
```

### Feature Flag (Graceful)

Add to `backend/app/core/config.py`:

```python
class Settings(BaseSettings):
    # OAuth Feature Flags
    OAUTH_ENABLED: bool = True
    GOOGLE_OAUTH_ENABLED: bool = True
```

Update route registration:

```python
# Only register OAuth routes if enabled
if settings.OAUTH_ENABLED and settings.GOOGLE_OAUTH_ENABLED:
    router.include_router(google_oauth_router, prefix="/google", tags=["auth", "oauth"])
```

---

## Acceptance Criteria

### Functional Acceptance

- [ ] **AC-3.1**: User can click "Sign in with Google" and complete OAuth flow
- [ ] **AC-3.2**: New Google users get account created automatically
- [ ] **AC-3.3**: Existing users can link Google account to their email
- [ ] **AC-3.4**: OAuth users have is_verified=true automatically
- [ ] **AC-3.5**: OAuth users can log in without password
- [ ] **AC-3.6**: Account linking sends notification email
- [ ] **AC-3.7**: Google profile data stored in oauth_metadata
- [ ] **AC-3.8**: State parameter validated (CSRF protection)

### Database Acceptance

- [ ] **AC-3.9**: Users table has oauth_provider, oauth_id, oauth_metadata fields
- [ ] **AC-3.10**: Unique constraint on (oauth_provider, oauth_id) enforced
- [ ] **AC-3.11**: hashed_password is nullable
- [ ] **AC-3.12**: Migration is reversible (rollback tested)
- [ ] **AC-3.13**: No duplicate accounts created with same email

### Testing Acceptance

- [ ] **AC-3.14**: 80%+ code coverage on OAuth logic
- [ ] **AC-3.15**: Unit tests pass for OAuth client configuration
- [ ] **AC-3.16**: Integration tests pass for full OAuth flow
- [ ] **AC-3.17**: Contract tests validate Google API responses
- [ ] **AC-3.18**: Mock tests don't hit real Google API

### Observability Acceptance

- [ ] **AC-3.19**: Prometheus metrics track OAuth logins
- [ ] **AC-3.20**: Grafana dashboard shows OAuth stats
- [ ] **AC-3.21**: Structured logs include OAuth events
- [ ] **AC-3.22**: Alerts configured for OAuth failures

### Documentation Acceptance

- [ ] **AC-3.23**: API documentation includes OAuth endpoints
- [ ] **AC-3.24**: `docs/db_datamodel.md` updated with OAuth fields
- [ ] **AC-3.25**: Runbook created for OAuth troubleshooting
- [ ] **AC-3.26**: `CLAUDE.md` updated with OAuth patterns

---

## Related Documents

- **Master Plan**: `DD-14-Auth-Security-OAuth-Master.md`
- **Previous Phase**: `DD-14-Phase-2-Rate-Limiting-CORS.md`
- **Next Phase**: `DD-14-Phase-4-OAuth-Facebook-Twitter.md`
- **Database Schema**: `docs/db_datamodel.md`
- **Architecture**: `docs/architecture.md`

---

## Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2025-11-06 | Claude Code Agent | Initial Phase 3 document |

---

**Ready to implement? Start with Task 3.1!** 🚀
