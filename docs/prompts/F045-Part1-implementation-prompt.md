# Implementation Prompt: F045-Part1 - Spotify Integration: OAuth & Database Foundation

**Feature ID**: F045-Part1
**Type**: Implementation
**Target Agent**: Developer Agent
**Prerequisites**: Design document F045-Part1-OAuth-Database.md approved

---

## Task Overview

You are implementing **Part 1 of Spotify Integration**: OAuth 2.0 authentication flow, database schema, and secure token management for Spotify for Podcasters API integration.

**What you're building**:
- 3 new database tables (`spotify_connections`, `spotify_distribution_jobs`, `spotify_webhook_events`)
- OAuth 2.0 authorization flow (connect Spotify account)
- Token encryption/decryption (Fernet symmetric encryption)
- Automatic token refresh mechanism
- 5 REST API endpoints for OAuth and connection management
- Subscription tier enforcement (only paid users can connect Spotify)

**What you're NOT building** (future parts):
- RSS feed generation (Part 2)
- Episode distribution to Spotify (Part 3)
- Frontend UI components (Part 4)

---

## TDD Requirements - MANDATORY

### Test-Driven Development Workflow

You **MUST** follow strict RED-GREEN-REFACTOR discipline for all code:

**🔴 RED Phase** - Write Failing Tests First:
```python
# Example: Write test BEFORE implementing OAuth service
def test_initiate_oauth_generates_state_token():
    """Test that OAuth initiation generates a secure state token"""
    service = SpotifyOAuthService(db_session, redis_client)

    result = await service.initiate_oauth(user_id=1, podcast_id=42)

    assert result.state is not None
    assert len(result.state) == 64  # 256-bit token in hex
    assert result.authorization_url.startswith("https://accounts.spotify.com/authorize")
    # Test FAILS - SpotifyOAuthService not implemented yet
```

**🟢 GREEN Phase** - Minimal Implementation:
```python
# Implement just enough to pass the test
class SpotifyOAuthService:
    async def initiate_oauth(self, user_id: int, podcast_id: int):
        state = secrets.token_hex(32)  # Generate 256-bit token
        auth_url = f"https://accounts.spotify.com/authorize?state={state}"
        return OAuthInitiationResult(state=state, authorization_url=auth_url)
```

**🔵 REFACTOR Phase** - Clean Up:
```python
# Add full OAuth parameters, error handling, Redis storage
class SpotifyOAuthService:
    async def initiate_oauth(self, user_id: int, podcast_id: int) -> OAuthInitiationResult:
        # Validate subscription tier
        if not await self._user_can_connect_spotify(user_id):
            raise SubscriptionRequiredException("Spotify requires paid subscription")

        # Generate secure state
        state = secrets.token_hex(32)

        # Store state in Redis with 10-minute TTL
        await self.redis.setex(
            f"spotify_oauth_state:{state}",
            600,
            json.dumps({"user_id": user_id, "podcast_id": podcast_id})
        )

        # Build full authorization URL
        auth_url = self._build_authorization_url(state)

        return OAuthInitiationResult(state=state, authorization_url=auth_url)
```

### Test Coverage Requirements

**Minimum 85% coverage** for all new code:
- Unit tests: 90%+ coverage
- Integration tests: All critical user paths
- Security tests: All security-critical code paths

**Coverage Command**:
```bash
pytest --cov=backend/app/services/spotify_oauth_service \
       --cov=backend/app/api/v1/integrations/spotify \
       --cov=backend/app/models/spotify_connection \
       --cov-report=html \
       --cov-report=term-missing \
       --cov-fail-under=85
```

---

## Implementation Steps

### Step 1: Database Schema & Migration (TDD Required)

**🔴 RED - Write Tests First**:

Create `backend/tests/unit/models/test_spotify_connection.py`:
```python
import pytest
from sqlalchemy.exc import IntegrityError
from backend.app.models.spotify_connection import SpotifyConnection

class TestSpotifyConnectionModel:
    def test_create_spotify_connection(self, db_session):
        """Should create Spotify connection with all required fields"""
        connection = SpotifyConnection(
            user_id=1,
            podcast_id=42,
            spotify_show_id="1hPX5WJY6E0RZ0JNqtq2xq",
            access_token="encrypted_access_token",
            refresh_token="encrypted_refresh_token",
            token_expires_at=datetime.utcnow() + timedelta(hours=1),
            status="active",
            scopes=["podcast:write"]
        )
        db_session.add(connection)
        db_session.commit()

        assert connection.id is not None
        assert connection.status == "active"
        # Test FAILS - SpotifyConnection model doesn't exist yet

    def test_unique_podcast_constraint(self, db_session, spotify_connection_factory):
        """Should prevent duplicate Spotify connections for same podcast"""
        # Create first connection
        connection1 = spotify_connection_factory(podcast_id=42)
        db_session.add(connection1)
        db_session.commit()

        # Try to create second connection for same podcast
        connection2 = spotify_connection_factory(podcast_id=42)
        db_session.add(connection2)

        with pytest.raises(IntegrityError):
            db_session.commit()
        # Test FAILS - unique constraint not implemented yet

    # Add 8 more model tests (10 total) - see design doc section 5.2
```

**🟢 GREEN - Implement Models**:

Create `backend/app/models/spotify_connection.py`:
```python
from sqlalchemy import Column, Integer, String, Text, Boolean, TIMESTAMP, ForeignKey, CheckConstraint, UniqueConstraint
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import relationship
from backend.app.models.base import Base
from datetime import datetime

class SpotifyConnection(Base):
    __tablename__ = "spotify_connections"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    podcast_id = Column(Integer, ForeignKey("podcasts.id", ondelete="CASCADE"), nullable=False)

    spotify_show_id = Column(String(255), nullable=False)
    access_token = Column(Text, nullable=False)  # Encrypted
    refresh_token = Column(Text, nullable=False)  # Encrypted
    token_expires_at = Column(TIMESTAMP(timezone=True), nullable=False)

    status = Column(String(50), nullable=False, default="active")
    scopes = Column(ARRAY(Text), nullable=False)
    spotify_user_email = Column(String(255), nullable=True)
    auto_publish = Column(Boolean, nullable=False, default=True)

    connected_at = Column(TIMESTAMP(timezone=True), nullable=False, default=datetime.utcnow)
    last_refreshed_at = Column(TIMESTAMP(timezone=True), nullable=True)
    disconnected_at = Column(TIMESTAMP(timezone=True), nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="spotify_connections")
    podcast = relationship("Podcast", back_populates="spotify_connection")

    # Constraints
    __table_args__ = (
        UniqueConstraint('podcast_id', name='unique_podcast_spotify'),
        CheckConstraint("status IN ('active', 'disconnected', 'expired', 'error')", name='valid_status'),
    )
```

Create similar models for `SpotifyDistributionJob` and `SpotifyWebhookEvent` (see design doc section 2.1).

**Create Alembic Migration**:
```bash
# Generate migration
alembic revision -m "Add Spotify integration tables (Part 1)"

# Edit migration file to match design doc section 2.4
# Test migration
alembic upgrade head
alembic downgrade -1
```

**🔵 REFACTOR - Add Indexes and Optimize**:
- Add indexes to migration (see design doc)
- Add helper methods to models (e.g., `is_token_expired()`)
- Run tests again → should all pass

---

### Step 2: Token Encryption Service (TDD Required)

**🔴 RED - Write Tests First**:

Create `backend/tests/unit/core/test_spotify_encryption.py`:
```python
from cryptography.fernet import Fernet
from backend.app.core.spotify_encryption import SpotifyTokenEncryption

class TestSpotifyTokenEncryption:
    def test_encrypt_token_returns_encrypted_string(self):
        """Should encrypt plaintext token"""
        encryption = SpotifyTokenEncryption()
        plaintext = "my_secret_access_token"

        encrypted = encryption.encrypt(plaintext)

        assert encrypted != plaintext
        assert isinstance(encrypted, str)
        # Test FAILS - SpotifyTokenEncryption doesn't exist yet

    def test_decrypt_token_returns_original(self):
        """Should decrypt encrypted token to original plaintext"""
        encryption = SpotifyTokenEncryption()
        plaintext = "my_secret_access_token"

        encrypted = encryption.encrypt(plaintext)
        decrypted = encryption.decrypt(encrypted)

        assert decrypted == plaintext
        # Test FAILS - decrypt method doesn't exist yet

    def test_encryption_uses_environment_key(self, monkeypatch):
        """Should load encryption key from environment variable"""
        test_key = Fernet.generate_key()
        monkeypatch.setenv("SPOTIFY_TOKEN_ENCRYPTION_KEY", test_key.decode())

        encryption = SpotifyTokenEncryption()

        assert encryption.key is not None
        # Test FAILS - key loading not implemented yet

    # Add 7 more encryption tests (10 total)
```

**🟢 GREEN - Implement Encryption**:

Create `backend/app/core/spotify_encryption.py`:
```python
from cryptography.fernet import Fernet
from backend.app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class SpotifyTokenEncryption:
    """Encrypts and decrypts Spotify OAuth tokens using Fernet symmetric encryption"""

    def __init__(self):
        key = settings.SPOTIFY_TOKEN_ENCRYPTION_KEY
        if not key:
            raise ValueError("SPOTIFY_TOKEN_ENCRYPTION_KEY not configured")
        self.fernet = Fernet(key.encode() if isinstance(key, str) else key)

    def encrypt(self, plaintext: str) -> str:
        """Encrypt plaintext token"""
        encrypted_bytes = self.fernet.encrypt(plaintext.encode())
        return encrypted_bytes.decode()

    def decrypt(self, encrypted: str) -> str:
        """Decrypt encrypted token"""
        decrypted_bytes = self.fernet.decrypt(encrypted.encode())
        return decrypted_bytes.decode()
```

Add to `backend/app/core/config.py`:
```python
class Settings(BaseSettings):
    # ... existing settings ...

    SPOTIFY_CLIENT_ID: str
    SPOTIFY_CLIENT_SECRET: str
    SPOTIFY_REDIRECT_URI: str
    SPOTIFY_TOKEN_ENCRYPTION_KEY: str
```

**Run tests** → should pass

---

### Step 3: OAuth Service (TDD Required)

**🔴 RED - Write Tests First**:

Create `backend/tests/unit/services/test_spotify_oauth_service.py`:
```python
import pytest
from unittest.mock import AsyncMock, MagicMock
from backend.app.services.spotify_oauth_service import SpotifyOAuthService

class TestSpotifyOAuthService:
    @pytest.mark.asyncio
    async def test_initiate_oauth_generates_state_token(self, db_session, redis_client):
        """Should generate secure state token for CSRF protection"""
        service = SpotifyOAuthService(db_session, redis_client)
        user = await create_test_user(db_session, subscription_tier="pro")
        podcast = await create_test_podcast(db_session, user_id=user.id)

        result = await service.initiate_oauth(user_id=user.id, podcast_id=podcast.id)

        assert result.state is not None
        assert len(result.state) == 64
        assert result.authorization_url.startswith("https://accounts.spotify.com/authorize")
        # Test FAILS - SpotifyOAuthService doesn't exist yet

    @pytest.mark.asyncio
    async def test_initiate_oauth_blocks_free_tier_users(self, db_session, redis_client):
        """Should reject OAuth for free tier users"""
        service = SpotifyOAuthService(db_session, redis_client)
        user = await create_test_user(db_session, subscription_tier="free")
        podcast = await create_test_podcast(db_session, user_id=user.id)

        with pytest.raises(SubscriptionRequiredException):
            await service.initiate_oauth(user_id=user.id, podcast_id=podcast.id)
        # Test FAILS - subscription check not implemented yet

    # Add 23 more OAuth service tests (25 total) - see design doc section 5.2
```

**🟢 GREEN - Implement OAuth Service**:

Create `backend/app/services/spotify_oauth_service.py`:
```python
import secrets
import httpx
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis
from backend.app.core.config import settings
from backend.app.core.spotify_encryption import SpotifyTokenEncryption
from backend.app.models.spotify_connection import SpotifyConnection
from backend.app.models.user import User
import logging

logger = logging.getLogger(__name__)

class SubscriptionRequiredException(Exception):
    pass

class SpotifyOAuthService:
    def __init__(self, db: AsyncSession, redis: Redis):
        self.db = db
        self.redis = redis
        self.encryption = SpotifyTokenEncryption()

    async def initiate_oauth(self, user_id: int, podcast_id: int) -> dict:
        """Initiate OAuth flow by generating state and authorization URL"""

        # Check subscription tier
        user = await self.db.get(User, user_id)
        if user.subscription_tier in ['free', 'trial']:
            raise SubscriptionRequiredException(
                "Spotify distribution requires a paid subscription"
            )

        # Check podcast ownership
        podcast = await self.db.get(Podcast, podcast_id)
        if podcast.user_id != user_id:
            raise PermissionError("User does not own this podcast")

        # Check for existing connection
        existing = await self.db.execute(
            select(SpotifyConnection).where(
                SpotifyConnection.podcast_id == podcast_id,
                SpotifyConnection.status == 'active'
            )
        )
        if existing.scalar_one_or_none():
            raise ValueError("Podcast already connected to Spotify")

        # Generate state token (CSRF protection)
        state = secrets.token_hex(32)

        # Store state in Redis (10-minute TTL)
        await self.redis.setex(
            f"spotify_oauth_state:{state}",
            600,
            json.dumps({"user_id": user_id, "podcast_id": podcast_id})
        )

        # Build authorization URL
        auth_url = self._build_authorization_url(state)

        logger.info(f"OAuth initiated for user {user_id}, podcast {podcast_id}")

        return {
            "state": state,
            "authorization_url": auth_url
        }

    def _build_authorization_url(self, state: str) -> str:
        """Build Spotify OAuth authorization URL"""
        params = {
            "client_id": settings.SPOTIFY_CLIENT_ID,
            "response_type": "code",
            "redirect_uri": settings.SPOTIFY_REDIRECT_URI,
            "scope": "podcast:write",
            "state": state
        }
        query_string = "&".join([f"{k}={v}" for k, v in params.items()])
        return f"https://accounts.spotify.com/authorize?{query_string}"

    async def handle_callback(self, code: str, state: str) -> SpotifyConnection:
        """Handle OAuth callback, exchange code for tokens"""

        # Validate state (CSRF protection)
        state_data = await self.redis.get(f"spotify_oauth_state:{state}")
        if not state_data:
            raise ValueError("Invalid or expired state parameter")

        state_info = json.loads(state_data)
        user_id = state_info["user_id"]
        podcast_id = state_info["podcast_id"]

        # Delete state (one-time use)
        await self.redis.delete(f"spotify_oauth_state:{state}")

        # Exchange code for tokens
        tokens = await self._exchange_code_for_tokens(code)

        # Encrypt tokens
        encrypted_access = self.encryption.encrypt(tokens["access_token"])
        encrypted_refresh = self.encryption.encrypt(tokens["refresh_token"])

        # Get Spotify show ID (requires API call with access token)
        show_id = await self._get_spotify_show_id(tokens["access_token"])

        # Create connection record
        connection = SpotifyConnection(
            user_id=user_id,
            podcast_id=podcast_id,
            spotify_show_id=show_id,
            access_token=encrypted_access,
            refresh_token=encrypted_refresh,
            token_expires_at=datetime.utcnow() + timedelta(seconds=tokens["expires_in"]),
            status="active",
            scopes=["podcast:write"],
            connected_at=datetime.utcnow()
        )

        self.db.add(connection)
        await self.db.commit()

        logger.info(f"Spotify connection created for podcast {podcast_id}")

        return connection

    async def _exchange_code_for_tokens(self, code: str) -> dict:
        """Exchange authorization code for access/refresh tokens"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://accounts.spotify.com/api/token",
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": settings.SPOTIFY_REDIRECT_URI,
                    "client_id": settings.SPOTIFY_CLIENT_ID,
                    "client_secret": settings.SPOTIFY_CLIENT_SECRET
                },
                timeout=5.0
            )
            response.raise_for_status()
            return response.json()

    # Add more methods: refresh_token(), disconnect(), get_status()
```

**Run tests** → should pass

---

### Step 4: API Endpoints (TDD Required)

**🔴 RED - Write Integration Tests First**:

Create `backend/tests/integration/test_spotify_oauth_flow.py`:
```python
import pytest
from httpx import AsyncClient

class TestSpotifyOAuthEndpoints:
    @pytest.mark.asyncio
    async def test_connect_endpoint_returns_authorization_url(self, client: AsyncClient, paid_user_token):
        """Should initiate OAuth and return authorization URL"""
        podcast = await create_test_podcast()

        response = await client.get(
            f"/api/v1/integrations/spotify/connect?podcast_id={podcast.id}",
            headers={"Authorization": f"Bearer {paid_user_token}"}
        )

        assert response.status_code == 302
        assert "accounts.spotify.com/authorize" in response.headers["Location"]
        # Test FAILS - endpoint doesn't exist yet

    @pytest.mark.asyncio
    async def test_connect_endpoint_blocks_free_users(self, client: AsyncClient, free_user_token):
        """Should reject free tier users with 403"""
        podcast = await create_test_podcast()

        response = await client.get(
            f"/api/v1/integrations/spotify/connect?podcast_id={podcast.id}",
            headers={"Authorization": f"Bearer {free_user_token}"}
        )

        assert response.status_code == 403
        assert "subscription" in response.json()["detail"].lower()
        # Test FAILS - subscription check not implemented yet

    # Add 13 more integration tests (15 total) - see design doc section 5.3
```

**🟢 GREEN - Implement API Endpoints**:

Create `backend/app/api/v1/integrations/spotify.py`:
```python
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis
from backend.app.core.database import get_db
from backend.app.core.redis import get_redis
from backend.app.services.spotify_oauth_service import SpotifyOAuthService, SubscriptionRequiredException
from backend.app.api.dependencies import get_current_user
from backend.app.models.user import User

router = APIRouter(prefix="/integrations/spotify", tags=["Spotify Integration"])

@router.get("/connect")
async def connect_spotify(
    podcast_id: int = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis)
):
    """Initiate OAuth flow to connect Spotify for Podcasters"""

    try:
        service = SpotifyOAuthService(db, redis)
        result = await service.initiate_oauth(current_user.id, podcast_id)

        # Redirect to Spotify authorization page
        return RedirectResponse(url=result["authorization_url"])

    except SubscriptionRequiredException as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "detail": str(e),
                "type": "subscription_required",
                "upgrade_url": "/settings/billing"
            }
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"detail": str(e), "type": "permission_denied"}
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"detail": str(e), "type": "already_connected"}
        )

@router.get("/callback")
async def spotify_callback(
    code: str = Query(...),
    state: str = Query(...),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis)
):
    """Handle OAuth callback from Spotify"""

    try:
        service = SpotifyOAuthService(db, redis)
        connection = await service.handle_callback(code, state)

        # Redirect to frontend success page
        return RedirectResponse(
            url=f"https://podforger.example.com/podcasts/{connection.podcast_id}/settings?spotify_connected=true"
        )

    except ValueError as e:
        # Invalid state or code
        return RedirectResponse(
            url=f"https://podforger.example.com/settings?spotify_error=invalid_state"
        )
    except Exception as e:
        logger.error(f"OAuth callback error: {e}")
        return RedirectResponse(
            url=f"https://podforger.example.com/settings?spotify_error=unknown"
        )

@router.get("/{podcast_id}/status")
async def get_spotify_status(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get Spotify connection status for a podcast"""
    service = SpotifyOAuthService(db, None)
    return await service.get_connection_status(current_user.id, podcast_id)

@router.post("/{podcast_id}/disconnect")
async def disconnect_spotify(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Disconnect Spotify for a podcast"""
    service = SpotifyOAuthService(db, None)
    return await service.disconnect(current_user.id, podcast_id)

# Add /refresh-tokens endpoint for background task (admin only)
```

**Register router in main app**:
```python
# backend/app/main.py
from backend.app.api.v1.integrations import spotify

app.include_router(spotify.router, prefix="/api/v1")
```

**Run tests** → should pass

---

### Step 5: Background Token Refresh Task (TDD Required)

**🔴 RED - Write Tests First**:

Create `backend/tests/unit/tasks/test_spotify_token_refresh.py`:
```python
class TestSpotifyTokenRefreshTask:
    @pytest.mark.asyncio
    async def test_refreshes_expiring_tokens(self, db_session):
        """Should refresh tokens expiring in next 10 minutes"""
        # Create connection with token expiring soon
        connection = await create_spotify_connection(
            token_expires_at=datetime.utcnow() + timedelta(minutes=5)
        )

        task = SpotifyTokenRefreshTask(db_session)
        result = await task.run()

        assert result["refreshed_count"] == 1
        # Verify token was refreshed
        await db_session.refresh(connection)
        assert connection.token_expires_at > datetime.utcnow() + timedelta(minutes=50)
        # Test FAILS - task doesn't exist yet
```

**🟢 GREEN - Implement Background Task**:

Create `backend/app/tasks/spotify_token_refresh.py`:
```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from backend.app.core.database import get_db_session
from backend.app.services.spotify_oauth_service import SpotifyOAuthService

async def refresh_spotify_tokens():
    """Background task to refresh expiring Spotify access tokens"""
    async with get_db_session() as db:
        service = SpotifyOAuthService(db, None)
        result = await service.refresh_expiring_tokens()
        logger.info(f"Token refresh complete: {result}")

def setup_token_refresh_task(scheduler: AsyncIOScheduler):
    """Register token refresh task with APScheduler"""
    scheduler.add_job(
        refresh_spotify_tokens,
        trigger="interval",
        minutes=5,
        id="spotify_token_refresh",
        replace_existing=True
    )
```

**Run tests** → should pass

---

## Security Checklist - MANDATORY

Before completing implementation, verify ALL security requirements:

- [ ] **Token Encryption**:
  - [ ] Access tokens encrypted with Fernet before database storage
  - [ ] Refresh tokens encrypted with Fernet before database storage
  - [ ] Encryption key loaded from environment variable (never hardcoded)
  - [ ] Tokens decrypted only when needed (minimize plaintext exposure)

- [ ] **CSRF Protection**:
  - [ ] OAuth state parameter generated with `secrets.token_hex(32)`
  - [ ] State stored in Redis with 10-minute TTL
  - [ ] State validated on callback (must match Redis)
  - [ ] State deleted after successful validation (one-time use)

- [ ] **Token Security**:
  - [ ] Tokens NEVER logged (not even in debug logs)
  - [ ] Tokens NEVER returned in API responses
  - [ ] Tokens NEVER sent to frontend
  - [ ] Refresh tokens rotated on each refresh

- [ ] **Subscription Enforcement**:
  - [ ] Free tier users blocked at `/connect` endpoint
  - [ ] Free tier users blocked at `/callback` endpoint (double-check)
  - [ ] Subscription tier checked before any OAuth operation

- [ ] **SQL Injection Prevention**:
  - [ ] All database queries use SQLAlchemy ORM (parameterized)
  - [ ] No raw SQL with user input
  - [ ] No string concatenation in queries

- [ ] **Input Validation**:
  - [ ] All API inputs validated with Pydantic schemas
  - [ ] OAuth code and state parameters validated
  - [ ] Podcast ID validated (exists and user owns it)

---

## Definition of Done - Checklist

**Implementation is complete when ALL items checked**:

### Code Complete
- [ ] 3 database models implemented (`SpotifyConnection`, `SpotifyDistributionJob`, `SpotifyWebhookEvent`)
- [ ] Alembic migration created and tested (upgrade/downgrade)
- [ ] Token encryption service implemented (`SpotifyTokenEncryption`)
- [ ] OAuth service implemented (`SpotifyOAuthService`)
- [ ] 5 API endpoints implemented (connect, callback, status, disconnect, refresh-tokens)
- [ ] Background token refresh task implemented
- [ ] Pydantic schemas for API requests/responses

### Tests Complete (85%+ Coverage)
- [ ] 10+ model unit tests written and passing
- [ ] 10+ encryption unit tests written and passing
- [ ] 25+ OAuth service unit tests written and passing
- [ ] 15+ integration tests written and passing
- [ ] 10+ security tests written and passing
- [ ] All tests passing (100% pass rate)
- [ ] Coverage report shows ≥ 85% coverage

### Code Quality
- [ ] No linting errors (`ruff check backend/`)
- [ ] No type errors (`mypy backend/`)
- [ ] No security issues (`bandit -r backend/`)
- [ ] All docstrings present (Google style)
- [ ] No TODO comments in production code

### Documentation
- [ ] docs/db_datamodel.md updated with 3 new tables
- [ ] docs/api-design.md updated with 5 new endpoints
- [ ] .env.example updated with Spotify configuration
- [ ] README updated with Spotify setup instructions
- [ ] Implementation report written

### Security
- [ ] All items in Security Checklist verified
- [ ] Tokens encrypted at rest
- [ ] CSRF protection implemented
- [ ] Subscription tier enforced
- [ ] SQL injection prevented

### Performance
- [ ] OAuth initiation < 200ms (P95)
- [ ] OAuth callback < 1.5s (P95)
- [ ] Token refresh < 500ms (P95)
- [ ] Connection status query < 50ms (P95)

---

## Common Pitfalls to Avoid

❌ **DON'T**:
- Skip TDD workflow (tests must come first!)
- Log OAuth tokens (even in debug mode)
- Hardcode encryption keys
- Skip subscription tier checks
- Use raw SQL queries
- Leave TODO comments in code
- Skip test coverage requirements
- Implement features from Part 2/3/4 (stay in scope!)

✅ **DO**:
- Write tests BEFORE implementation (RED-GREEN-REFACTOR)
- Encrypt all tokens before database storage
- Use SQLAlchemy ORM for all queries
- Validate all user inputs
- Handle errors gracefully
- Log security events (OAuth success/failure)
- Achieve 85%+ test coverage

---

## Questions? Stuck?

If you encounter issues:
1. Review design document (F045-Part1-OAuth-Database.md)
2. Check existing OAuth implementations in codebase
3. Review Spotify for Podcasters API documentation
4. Ask for clarification (don't guess!)

**Good luck! Follow TDD strictly and build high-quality, secure code.**
