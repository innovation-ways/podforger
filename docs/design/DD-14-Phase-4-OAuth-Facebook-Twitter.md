# DD-14 Phase 4: Facebook & Twitter OAuth Integration

**Phase:** 4 of 5
**Document Version:** 1.0
**Created:** 2025-11-06
**Status:** 🟡 Planning
**Priority:** 🔵 Medium
**Estimated Effort:** 1 week
**Prerequisites:** Phase 3 (OAuth Infrastructure & Google)

---

## Table of Contents

1. [Overview](#overview)
2. [Current State Analysis](#current-state-analysis)
3. [Technical Requirements](#technical-requirements)
4. [Architecture Design](#architecture-design)
5. [Implementation Plan](#implementation-plan)
6. [TDD Workflow](#tdd-workflow)
7. [Testing Strategy](#testing-strategy)
8. [Multi-Provider Account Management](#multi-provider-account-management)
9. [Monitoring & Observability](#monitoring--observability)
10. [Deployment Procedure](#deployment-procedure)
11. [Rollback Procedures](#rollback-procedures)
12. [Acceptance Criteria](#acceptance-criteria)

---

## Overview

### Purpose

Extend OAuth infrastructure to support Facebook and Twitter authentication:
- Facebook OAuth 2.0 implementation
- Twitter OAuth 2.0 implementation (not OAuth 1.0a)
- Multi-provider account management
- Provider unlinking functionality

### Why Facebook and Twitter?

**Facebook:**
- 2.9 billion monthly active users (2024)
- Second most popular OAuth provider
- Broad demographic reach

**Twitter (X):**
- 600 million monthly active users (2024)
- Popular among tech-savvy users, journalists, content creators
- OAuth 2.0 with PKCE (modern, secure)

### Architecture Benefit

Phase 3 established OAuth infrastructure, so adding new providers is straightforward:
- Database schema supports multiple providers ✅
- FastAPI-Users OAuth router pattern ✅
- Account linking logic ✅
- Email notifications ✅

**This phase is primarily configuration + testing.**

---

## Current State Analysis

### Existing OAuth Infrastructure (from Phase 3)

**User Model** (`backend/app/models/user.py`):

```python
class User(Base):
    # OAuth fields (already added in Phase 3)
    oauth_provider: Mapped[Optional[str]]  # ✅ Can store "facebook", "twitter"
    oauth_id: Mapped[Optional[str]]        # ✅ Can store provider IDs
    oauth_metadata: Mapped[Optional[Dict]] # ✅ Can store profile data
```

**OAuth Router Pattern** (`backend/app/auth/__init__.py`):

```python
# Google OAuth (Phase 3)
google_oauth_router = fastapi_users.get_oauth_router(
    get_google_oauth_client(),
    auth_backend,
    settings.SECRET_KEY,
    associate_by_email=True,
    is_verified_by_default=True,
)

# Facebook OAuth (Phase 4) - Same pattern
# Twitter OAuth (Phase 4) - Same pattern
```

**Conclusion:** Infrastructure is ready. Only need to:
1. Configure Facebook OAuth client
2. Configure Twitter OAuth client
3. Register routes
4. Add tests

---

## Technical Requirements

### Functional Requirements

| ID | Requirement | Priority | Acceptance Criteria |
|----|-------------|----------|---------------------|
| FR-4.1 | Facebook OAuth login | 🔴 Critical | Users can log in with Facebook account |
| FR-4.2 | Twitter OAuth login | 🔴 Critical | Users can log in with Twitter/X account |
| FR-4.3 | Multi-provider account linking | 🟡 Medium | User can link both Google + Facebook + Twitter |
| FR-4.4 | Provider unlinking | 🟡 Medium | User can disconnect OAuth providers |
| FR-4.5 | Account management UI/API | 🟡 Medium | View all linked providers in settings |
| FR-4.6 | Prevent orphaned accounts | 🔴 Critical | Can't unlink all auth methods (must keep one) |

### Non-Functional Requirements

| ID | Requirement | Target | Measurement |
|----|-------------|--------|-------------|
| NFR-4.1 | Facebook OAuth latency | <2s (p95) | OAuth flow duration |
| NFR-4.2 | Twitter OAuth latency | <2s (p95) | OAuth flow duration |
| NFR-4.3 | Provider API success rate | >99% | OAuth success rate |
| NFR-4.4 | Test coverage | ≥80% | pytest-cov report |

### Security Requirements

| ID | Requirement | Implementation |
|----|-------------|----------------|
| SR-4.1 | Minimal OAuth scopes | Facebook: email, public_profile; Twitter: tweet.read, users.read |
| SR-4.2 | State parameter validation | CSRF protection for all providers |
| SR-4.3 | Secure unlink validation | Require password or keep one auth method |
| SR-4.4 | Provider token security | Never log access tokens |

---

## Architecture Design

### Multi-Provider User Example

```json
{
  "user_id": 42,
  "email": "john@example.com",
  "hashed_password": "$2b$12$...",

  // Primary OAuth provider (most recent)
  "oauth_provider": "google",
  "oauth_id": "102345678901234567890",
  "oauth_metadata": {
    "name": "John Doe",
    "picture": "https://lh3.googleusercontent.com/..."
  },

  // Linked providers (new table: user_oauth_accounts)
  "oauth_accounts": [
    {
      "provider": "google",
      "provider_user_id": "102345678901234567890",
      "linked_at": "2025-11-01T10:00:00Z"
    },
    {
      "provider": "facebook",
      "provider_user_id": "123456789012345",
      "linked_at": "2025-11-05T14:30:00Z"
    },
    {
      "provider": "twitter",
      "provider_user_id": "987654321",
      "linked_at": "2025-11-06T09:15:00Z"
    }
  ]
}
```

### New Database Table: `user_oauth_accounts`

**Purpose:** Track all OAuth providers linked to a user (not just primary).

**Schema:**

```sql
CREATE TABLE user_oauth_accounts (
    oauth_account_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    oauth_provider VARCHAR(50) NOT NULL,
    oauth_id VARCHAR(255) NOT NULL,
    oauth_metadata JSONB,
    linked_at TIMESTAMP NOT NULL DEFAULT NOW(),
    last_used_at TIMESTAMP,

    UNIQUE(oauth_provider, oauth_id)
);

CREATE INDEX idx_user_oauth_accounts_user_id ON user_oauth_accounts(user_id);
CREATE INDEX idx_user_oauth_accounts_provider ON user_oauth_accounts(oauth_provider);
```

**Rationale:**
- User model `oauth_provider` field stores primary provider
- `user_oauth_accounts` table stores ALL linked providers
- Enables features like "Show all linked accounts", "Unlink provider"

---

## Implementation Plan

### Task Breakdown (TDD-Driven)

#### Task 4.1: Database Schema for Multi-Provider Support (2 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/unit/models/test_user_oauth_accounts.py`:

```python
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.models.user_oauth_account import UserOAuthAccount

@pytest.mark.asyncio
async def test_user_can_have_multiple_oauth_accounts(test_db: AsyncSession):
    """Should allow user to link multiple OAuth providers"""
    user = User(
        email="multi@example.com",
        oauth_provider="google",
        oauth_id="google-123",
        is_verified=True,
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)

    # Link Google
    google_account = UserOAuthAccount(
        user_id=user.user_id,
        oauth_provider="google",
        oauth_id="google-123",
    )
    test_db.add(google_account)

    # Link Facebook
    facebook_account = UserOAuthAccount(
        user_id=user.user_id,
        oauth_provider="facebook",
        oauth_id="facebook-456",
    )
    test_db.add(facebook_account)

    # Link Twitter
    twitter_account = UserOAuthAccount(
        user_id=user.user_id,
        oauth_provider="twitter",
        oauth_id="twitter-789",
    )
    test_db.add(twitter_account)

    await test_db.commit()

    # Verify all accounts linked
    from sqlalchemy import select
    result = await test_db.execute(
        select(UserOAuthAccount).where(UserOAuthAccount.user_id == user.user_id)
    )
    accounts = result.scalars().all()

    assert len(accounts) == 3
    providers = {acc.oauth_provider for acc in accounts}
    assert providers == {"google", "facebook", "twitter"}

@pytest.mark.asyncio
async def test_oauth_account_cascade_deletes_with_user(test_db: AsyncSession):
    """Should delete OAuth accounts when user is deleted"""
    user = User(email="delete@example.com", is_verified=True)
    test_db.add(user)
    await test_db.commit()

    account = UserOAuthAccount(
        user_id=user.user_id,
        oauth_provider="google",
        oauth_id="google-123",
    )
    test_db.add(account)
    await test_db.commit()

    # Delete user
    await test_db.delete(user)
    await test_db.commit()

    # OAuth account should be deleted (CASCADE)
    from sqlalchemy import select
    result = await test_db.execute(
        select(UserOAuthAccount).where(UserOAuthAccount.user_id == user.user_id)
    )
    accounts = result.scalars().all()

    assert len(accounts) == 0
```

**🟢 GREEN - Create Migration:**

```bash
alembic revision -m "add_user_oauth_accounts_table"
```

Edit migration:

```python
"""add_user_oauth_accounts_table

Revision ID: def456ghi789
Revises: abc123def456
Create Date: 2025-11-06 11:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = 'def456ghi789'
down_revision = 'abc123def456'  # Phase 3 migration
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        'user_oauth_accounts',
        sa.Column('oauth_account_id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('oauth_provider', sa.String(50), nullable=False),
        sa.Column('oauth_id', sa.String(255), nullable=False),
        sa.Column('oauth_metadata', postgresql.JSONB(), nullable=True),
        sa.Column('linked_at', sa.TIMESTAMP(), server_default=sa.func.now(), nullable=False),
        sa.Column('last_used_at', sa.TIMESTAMP(), nullable=True),

        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.UniqueConstraint('oauth_provider', 'oauth_id', name='uq_oauth_provider_id'),
    )

    op.create_index('idx_user_oauth_accounts_user_id', 'user_oauth_accounts', ['user_id'])
    op.create_index('idx_user_oauth_accounts_provider', 'user_oauth_accounts', ['oauth_provider'])

def downgrade() -> None:
    op.drop_index('idx_user_oauth_accounts_provider', table_name='user_oauth_accounts')
    op.drop_index('idx_user_oauth_accounts_user_id', table_name='user_oauth_accounts')
    op.drop_table('user_oauth_accounts')
```

**Create Model:**

Create `backend/app/models/user_oauth_account.py`:

```python
from sqlalchemy import Integer, String, TIMESTAMP, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB
from typing import Optional, Dict, Any
from datetime import datetime

from app.core.database import Base

class UserOAuthAccount(Base):
    """
    OAuth accounts linked to users.

    Allows users to link multiple OAuth providers (Google, Facebook, Twitter)
    to a single PodForger account.
    """
    __tablename__ = "user_oauth_accounts"

    oauth_account_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
    )
    oauth_provider: Mapped[str] = mapped_column(String(50), nullable=False)
    oauth_id: Mapped[str] = mapped_column(String(255), nullable=False)
    oauth_metadata: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    linked_at: Mapped[datetime] = mapped_column(
        TIMESTAMP,
        server_default=func.now(),
        nullable=False,
    )
    last_used_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)

    # Relationship to User
    user: Mapped["User"] = relationship("User", back_populates="oauth_accounts")
```

Update `backend/app/models/user.py`:

```python
class User(Base, SQLAlchemyBaseUserTable[int]):
    # Existing fields...

    # Relationship to OAuth accounts
    oauth_accounts: Mapped[list["UserOAuthAccount"]] = relationship(
        "UserOAuthAccount",
        back_populates="user",
        cascade="all, delete-orphan",
    )
```

---

#### Task 4.2: Facebook OAuth Client (2 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/integration/test_facebook_oauth.py`:

```python
import pytest
from httpx import AsyncClient
from unittest.mock import patch

@pytest.mark.asyncio
async def test_facebook_authorize_redirects(client: AsyncClient):
    """Should redirect to Facebook OAuth"""
    response = await client.get("/auth/facebook/authorize", follow_redirects=False)

    assert response.status_code == 307
    assert "facebook.com" in response.headers["location"]
    assert "client_id=" in response.headers["location"]

@pytest.mark.asyncio
async def test_facebook_callback_creates_user(client: AsyncClient, test_db):
    """Should create user from Facebook OAuth"""
    mock_facebook_profile = {
        "id": "123456789012345",
        "email": "facebook@example.com",
        "name": "Facebook User",
        "first_name": "Facebook",
        "last_name": "User",
        "picture": {
            "data": {
                "url": "https://platform-lookaside.fbsbx.com/platform/profilepic/?..."
            }
        }
    }

    with patch('app.auth.oauth.facebook_oauth_client') as mock_client:
        mock_client.get_access_token.return_value = {
            "access_token": "mock_fb_token",
            "token_type": "Bearer",
        }
        mock_client.get_user_info.return_value = mock_facebook_profile

        response = await client.get(
            "/auth/facebook/callback",
            params={"code": "mock_code", "state": "mock_state"}
        )

    assert response.status_code == 200

    # Verify user created
    from app.models.user import User
    from sqlalchemy import select
    result = await test_db.execute(
        select(User).where(User.email == "facebook@example.com")
    )
    user = result.scalar_one_or_none()

    assert user is not None
    assert user.oauth_provider == "facebook"
    assert user.oauth_id == "123456789012345"
```

**🟢 GREEN - Implement Facebook OAuth:**

Update `backend/app/core/config.py`:

```python
class Settings(BaseSettings):
    # Existing...

    # Facebook OAuth
    FACEBOOK_CLIENT_ID: Optional[str] = None
    FACEBOOK_CLIENT_SECRET: Optional[str] = None
    FACEBOOK_REDIRECT_URI: str = "http://localhost:8000/auth/facebook/callback"
```

Update `backend/app/auth/oauth.py`:

```python
from httpx_oauth.clients.facebook import FacebookOAuth2

_facebook_oauth_client: Optional[FacebookOAuth2] = None

def get_facebook_oauth_client() -> FacebookOAuth2:
    """
    Get Facebook OAuth2 client singleton.

    Returns:
        FacebookOAuth2 client instance

    Raises:
        ValueError: If Facebook OAuth not configured
    """
    global _facebook_oauth_client

    if _facebook_oauth_client is None:
        if not settings.FACEBOOK_CLIENT_ID or not settings.FACEBOOK_CLIENT_SECRET:
            raise ValueError("Facebook OAuth not configured")

        _facebook_oauth_client = FacebookOAuth2(
            client_id=settings.FACEBOOK_CLIENT_ID,
            client_secret=settings.FACEBOOK_CLIENT_SECRET,
            scopes=["email", "public_profile"],  # Minimal scopes
        )

        logger.info("facebook_oauth_client_initialized")

    return _facebook_oauth_client
```

Update `backend/app/auth/__init__.py`:

```python
from app.auth.oauth import get_google_oauth_client, get_facebook_oauth_client

# Facebook OAuth router (NEW)
facebook_oauth_router = fastapi_users.get_oauth_router(
    get_facebook_oauth_client(),
    auth_backend,
    settings.SECRET_KEY,
    associate_by_email=True,
    is_verified_by_default=True,
    redirect_url=settings.FACEBOOK_REDIRECT_URI,
)
```

Update `backend/app/api/routes/auth.py`:

```python
from app.auth import google_oauth_router, facebook_oauth_router

# Facebook OAuth routes (NEW)
router.include_router(
    facebook_oauth_router,
    prefix="/facebook",
    tags=["auth", "oauth"],
)

# Creates:
# GET /auth/facebook/authorize
# GET /auth/facebook/callback
```

---

#### Task 4.3: Twitter OAuth Client (2 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/integration/test_twitter_oauth.py`:

```python
import pytest
from httpx import AsyncClient
from unittest.mock import patch

@pytest.mark.asyncio
async def test_twitter_authorize_redirects(client: AsyncClient):
    """Should redirect to Twitter OAuth 2.0"""
    response = await client.get("/auth/twitter/authorize", follow_redirects=False)

    assert response.status_code == 307
    assert "twitter.com" in response.headers["location"] or "x.com" in response.headers["location"]
    assert "client_id=" in response.headers["location"]

@pytest.mark.asyncio
async def test_twitter_callback_creates_user(client: AsyncClient, test_db):
    """Should create user from Twitter OAuth 2.0"""
    mock_twitter_profile = {
        "data": {
            "id": "987654321",
            "username": "twitteruser",
            "name": "Twitter User",
            "profile_image_url": "https://pbs.twimg.com/profile_images/..."
        }
    }

    # Note: Twitter OAuth 2.0 doesn't provide email by default
    # Need to request separately or use workaround

    with patch('app.auth.oauth.twitter_oauth_client') as mock_client:
        mock_client.get_access_token.return_value = {
            "access_token": "mock_twitter_token",
            "token_type": "Bearer",
        }
        mock_client.get_user_info.return_value = mock_twitter_profile

        response = await client.get(
            "/auth/twitter/callback",
            params={"code": "mock_code", "state": "mock_state"}
        )

    assert response.status_code == 200
```

**🟢 GREEN - Implement Twitter OAuth:**

Update `backend/app/core/config.py`:

```python
class Settings(BaseSettings):
    # Existing...

    # Twitter OAuth 2.0
    TWITTER_CLIENT_ID: Optional[str] = None
    TWITTER_CLIENT_SECRET: Optional[str] = None
    TWITTER_REDIRECT_URI: str = "http://localhost:8000/auth/twitter/callback"
```

**Note:** Twitter OAuth requires custom client implementation (httpx-oauth doesn't have built-in Twitter OAuth 2.0).

Create `backend/app/auth/twitter_oauth_client.py`:

```python
from httpx_oauth.oauth2 import BaseOAuth2
from typing import Dict, Any, Optional

class TwitterOAuth2(BaseOAuth2[Dict[str, Any]]):
    """
    Twitter OAuth 2.0 client with PKCE.

    Twitter/X uses OAuth 2.0 with PKCE (Proof Key for Code Exchange)
    for security. This is different from Twitter OAuth 1.0a (legacy).
    """

    display_name = "Twitter"
    base_authorize_endpoint = "https://twitter.com/i/oauth2/authorize"
    base_access_token_endpoint = "https://api.twitter.com/2/oauth2/token"
    base_refresh_token_endpoint = "https://api.twitter.com/2/oauth2/token"
    revoke_token_endpoint = "https://api.twitter.com/2/oauth2/revoke"

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        scopes: Optional[list[str]] = None,
        name: str = "twitter",
    ):
        """
        Initialize Twitter OAuth 2.0 client.

        Args:
            client_id: Twitter OAuth 2.0 Client ID
            client_secret: Twitter OAuth 2.0 Client Secret
            scopes: OAuth scopes (default: ["tweet.read", "users.read"])
            name: OAuth provider name
        """
        if scopes is None:
            scopes = ["tweet.read", "users.read", "offline.access"]

        super().__init__(
            client_id=client_id,
            client_secret=client_secret,
            authorize_endpoint=self.base_authorize_endpoint,
            access_token_endpoint=self.base_access_token_endpoint,
            refresh_token_endpoint=self.base_refresh_token_endpoint,
            revoke_token_endpoint=self.revoke_token_endpoint,
            name=name,
            base_scopes=scopes,
        )

    async def get_id_email(self, token: str) -> tuple[str, Optional[str]]:
        """
        Get user ID and email from Twitter API.

        Note: Twitter OAuth 2.0 requires separate permission for email.
        Email might not be available unless requested explicitly.

        Args:
            token: Access token

        Returns:
            Tuple of (user_id, email)
        """
        async with self.get_httpx_client() as client:
            response = await client.get(
                "https://api.twitter.com/2/users/me",
                params={"user.fields": "id,username"},
                headers={"Authorization": f"Bearer {token}"},
            )
            response.raise_for_status()
            data = response.json()

        user_id = data["data"]["id"]

        # Twitter doesn't provide email via OAuth 2.0 by default
        # Use username@twitter.com as fallback (user can update later)
        username = data["data"].get("username", user_id)
        email = f"{username}@twitter-oauth.podforger.com"

        return user_id, email
```

Update `backend/app/auth/oauth.py`:

```python
from app.auth.twitter_oauth_client import TwitterOAuth2

_twitter_oauth_client: Optional[TwitterOAuth2] = None

def get_twitter_oauth_client() -> TwitterOAuth2:
    """
    Get Twitter OAuth2 client singleton.

    Returns:
        TwitterOAuth2 client instance

    Raises:
        ValueError: If Twitter OAuth not configured
    """
    global _twitter_oauth_client

    if _twitter_oauth_client is None:
        if not settings.TWITTER_CLIENT_ID or not settings.TWITTER_CLIENT_SECRET:
            raise ValueError("Twitter OAuth not configured")

        _twitter_oauth_client = TwitterOAuth2(
            client_id=settings.TWITTER_CLIENT_ID,
            client_secret=settings.TWITTER_CLIENT_SECRET,
            scopes=["tweet.read", "users.read", "offline.access"],
        )

        logger.info("twitter_oauth_client_initialized")

    return _twitter_oauth_client
```

Update `backend/app/auth/__init__.py`:

```python
from app.auth.oauth import (
    get_google_oauth_client,
    get_facebook_oauth_client,
    get_twitter_oauth_client,
)

# Twitter OAuth router (NEW)
twitter_oauth_router = fastapi_users.get_oauth_router(
    get_twitter_oauth_client(),
    auth_backend,
    settings.SECRET_KEY,
    associate_by_email=True,
    is_verified_by_default=True,
    redirect_url=settings.TWITTER_REDIRECT_URI,
)
```

Update `backend/app/api/routes/auth.py`:

```python
from app.auth import google_oauth_router, facebook_oauth_router, twitter_oauth_router

# Twitter OAuth routes (NEW)
router.include_router(
    twitter_oauth_router,
    prefix="/twitter",
    tags=["auth", "oauth"],
)

# Creates:
# GET /auth/twitter/authorize
# GET /auth/twitter/callback
```

---

#### Task 4.4: Multi-Provider Account Management API (3 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/integration/test_account_management.py`:

```python
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_list_linked_oauth_providers(
    authenticated_client: AsyncClient,
    test_user: User,
):
    """Should return list of all linked OAuth providers"""
    response = await authenticated_client.get("/users/me/oauth-accounts")

    assert response.status_code == 200
    data = response.json()

    assert isinstance(data, list)
    # User might have password + multiple OAuth
    assert any(acc["provider"] == "google" for acc in data)

@pytest.mark.asyncio
async def test_unlink_oauth_provider(
    authenticated_client: AsyncClient,
    test_user: User,
):
    """Should allow unlinking OAuth provider if other auth methods exist"""
    # Ensure user has password
    from app.auth.password import hash_password
    test_user.hashed_password = hash_password("SecureP@ssw0rd123")

    response = await authenticated_client.delete("/users/me/oauth-accounts/google")

    assert response.status_code == 200

    # Verify OAuth provider removed
    response = await authenticated_client.get("/users/me/oauth-accounts")
    accounts = response.json()

    assert not any(acc["provider"] == "google" for acc in accounts)

@pytest.mark.asyncio
async def test_cannot_unlink_last_auth_method(
    authenticated_client: AsyncClient,
    test_user: User,
):
    """Should prevent unlinking OAuth if it's the only auth method"""
    # User has only OAuth, no password
    test_user.hashed_password = None
    test_user.oauth_provider = "google"

    response = await authenticated_client.delete("/users/me/oauth-accounts/google")

    assert response.status_code == 400
    assert "at least one authentication method" in response.json()["detail"].lower()
```

**🟢 GREEN - Implement Account Management API:**

Create `backend/app/api/routes/user_accounts.py`:

```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.auth import current_active_user
from app.models.user import User
from app.models.user_oauth_account import UserOAuthAccount
from app.core.database import get_db
from app.schemas.user_account import OAuthAccountRead
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()

@router.get("/me/oauth-accounts", response_model=list[OAuthAccountRead])
async def list_oauth_accounts(
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    List all OAuth providers linked to current user.

    Returns:
        List of OAuth account records
    """
    result = await db.execute(
        select(UserOAuthAccount).where(UserOAuthAccount.user_id == user.user_id)
    )
    accounts = result.scalars().all()

    return [
        OAuthAccountRead(
            provider=acc.oauth_provider,
            provider_user_id=acc.oauth_id,
            linked_at=acc.linked_at,
            last_used_at=acc.last_used_at,
        )
        for acc in accounts
    ]

@router.delete("/me/oauth-accounts/{provider}")
async def unlink_oauth_provider(
    provider: str,
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Unlink OAuth provider from current user.

    Args:
        provider: OAuth provider name (google, facebook, twitter)

    Returns:
        Success message

    Raises:
        400: If provider is user's only authentication method
        404: If provider not linked to user
    """
    # Check if user has other auth methods
    result = await db.execute(
        select(UserOAuthAccount).where(UserOAuthAccount.user_id == user.user_id)
    )
    linked_accounts = result.scalars().all()

    has_password = user.hashed_password is not None
    oauth_count = len(linked_accounts)

    # Prevent unlinking if it's the only auth method
    if not has_password and oauth_count == 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot unlink last authentication method. Set a password first.",
        )

    # Find and delete the OAuth account
    result = await db.execute(
        delete(UserOAuthAccount).where(
            UserOAuthAccount.user_id == user.user_id,
            UserOAuthAccount.oauth_provider == provider,
        ).returning(UserOAuthAccount.oauth_account_id)
    )
    deleted_id = result.scalar_one_or_none()

    if deleted_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{provider.capitalize()} account not linked to this user",
        )

    # If unlinking primary provider, update user model
    if user.oauth_provider == provider:
        # Find another OAuth provider or set to None
        remaining = await db.execute(
            select(UserOAuthAccount).where(UserOAuthAccount.user_id == user.user_id)
        )
        remaining_accounts = remaining.scalars().all()

        if remaining_accounts:
            # Set another provider as primary
            user.oauth_provider = remaining_accounts[0].oauth_provider
            user.oauth_id = remaining_accounts[0].oauth_id
        else:
            # No more OAuth accounts
            user.oauth_provider = None
            user.oauth_id = None
            user.oauth_metadata = None

    await db.commit()

    logger.info(
        "oauth_account_unlinked",
        user_id=user.user_id,
        provider=provider,
    )

    return {"message": f"{provider.capitalize()} account unlinked successfully"}
```

Create `backend/app/schemas/user_account.py`:

```python
from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class OAuthAccountRead(BaseModel):
    """OAuth account read schema."""
    provider: str
    provider_user_id: str
    linked_at: datetime
    last_used_at: Optional[datetime] = None

    model_config = {"from_attributes": True}
```

Register router in `backend/app/api/v1/__init__.py`:

```python
from app.api.routes import user_accounts

router.include_router(
    user_accounts.router,
    prefix="/users",
    tags=["user-accounts"],
)
```

---

## Multi-Provider Account Management

### User Experience Flow

```
Settings Page → Account Tab

  Your Authentication Methods:

  ✅ Email/Password
     email: john@example.com
     [Change Password]

  ✅ Google (linked Nov 1, 2025)
     email: john@gmail.com
     [Disconnect]

  ✅ Facebook (linked Nov 5, 2025)
     email: john@facebook.com
     [Disconnect]

  ✅ Twitter (linked Nov 6, 2025)
     username: @johndoe
     [Disconnect]

  Available Providers:
  [ Link Microsoft Account ]
  [ Link GitHub Account ]
```

### Security Considerations

**Orphaned Account Prevention:**
- User must have at least 1 auth method (password OR OAuth)
- Cannot unlink last OAuth if no password set
- Prompt to set password before unlinking last OAuth

**Account Takeover Prevention:**
- Email notification sent when OAuth provider linked
- Email notification sent when OAuth provider unlinked
- Require password confirmation for sensitive operations

---

## Monitoring & Observability

### Metrics

```python
# Facebook OAuth metrics
oauth_login_attempts_total{provider="facebook", status="success|failed"}
oauth_account_created_total{provider="facebook"}

# Twitter OAuth metrics
oauth_login_attempts_total{provider="twitter", status="success|failed"}
oauth_account_created_total{provider="twitter"}

# Multi-provider metrics
oauth_accounts_per_user_gauge{user_id="123"}  # How many providers linked
oauth_account_unlinked_total{provider="google|facebook|twitter"}
```

### Structured Logging

```python
# Facebook login
logger.info("oauth_login_started", provider="facebook")

# Twitter login
logger.info("oauth_login_started", provider="twitter")

# Account unlinked
logger.info(
    "oauth_account_unlinked",
    user_id=user.id,
    provider="facebook",
    remaining_providers=["google", "twitter"],
)
```

---

## Deployment Procedure

### Step 1: Register OAuth Apps

**Facebook:**
1. Go to https://developers.facebook.com
2. Create App → Consumer
3. Add Facebook Login product
4. Configure OAuth Redirect URIs:
   - http://localhost:8000/auth/facebook/callback (dev)
   - https://podforger.com/auth/facebook/callback (prod)
5. Copy App ID and App Secret

**Twitter:**
1. Go to https://developer.twitter.com/en/portal/projects-and-apps
2. Create Project & App
3. Enable OAuth 2.0
4. Set Redirect URI:
   - http://localhost:8000/auth/twitter/callback (dev)
   - https://podforger.com/auth/twitter/callback (prod)
5. Copy Client ID and Client Secret

### Step 2: Environment Variables

Add to `.env.dev`:

```env
# Facebook OAuth
FACEBOOK_CLIENT_ID=your-facebook-app-id
FACEBOOK_CLIENT_SECRET=your-facebook-app-secret
FACEBOOK_REDIRECT_URI=http://localhost:8000/auth/facebook/callback

# Twitter OAuth 2.0
TWITTER_CLIENT_ID=your-twitter-client-id
TWITTER_CLIENT_SECRET=your-twitter-client-secret
TWITTER_REDIRECT_URI=http://localhost:8000/auth/twitter/callback
```

### Step 3: Install Dependencies

```bash
pip install httpx-oauth==0.13.0
```

### Step 4: Run Migration

```bash
alembic upgrade head
```

### Step 5: Deploy

```bash
docker-compose up -d --build backend
```

### Step 6: Verify

```bash
# Check OAuth routes
curl http://localhost:8000/docs

# Should see:
# GET /auth/facebook/authorize
# GET /auth/facebook/callback
# GET /auth/twitter/authorize
# GET /auth/twitter/callback
# GET /users/me/oauth-accounts
# DELETE /users/me/oauth-accounts/{provider}
```

---

## Rollback Procedures

```bash
# Rollback migration
alembic downgrade -1

# Disable OAuth routes
# Set in .env:
FACEBOOK_OAUTH_ENABLED=false
TWITTER_OAUTH_ENABLED=false

# Redeploy
docker-compose up -d --build backend
```

---

## Acceptance Criteria

### Functional Acceptance

- [ ] **AC-4.1**: User can log in with Facebook OAuth
- [ ] **AC-4.2**: User can log in with Twitter OAuth
- [ ] **AC-4.3**: User can link multiple OAuth providers
- [ ] **AC-4.4**: User can view all linked providers
- [ ] **AC-4.5**: User can unlink OAuth providers
- [ ] **AC-4.6**: Cannot unlink last auth method without password

### Testing Acceptance

- [ ] **AC-4.7**: 80%+ code coverage on OAuth logic
- [ ] **AC-4.8**: Integration tests pass for Facebook/Twitter
- [ ] **AC-4.9**: Account management API tests pass

### Documentation Acceptance

- [ ] **AC-4.10**: API docs updated with new endpoints
- [ ] **AC-4.11**: Database schema docs updated

---

## Related Documents

- **Master Plan**: `DD-14-Auth-Security-OAuth-Master.md`
- **Previous Phase**: `DD-14-Phase-3-OAuth-Google.md`
- **Next Phase**: `DD-14-Phase-5-Production-Deployment.md`

---

**Ready to implement? Start with Task 4.1!** 🚀
