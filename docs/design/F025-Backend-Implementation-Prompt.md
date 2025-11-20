# F025 Backend Implementation Prompt

**Feature**: Public/Private Episode Publishing Control
**Module**: Backend (FastAPI)
**Phase**: Implementation (TDD Red-Green-Refactor)
**Related Docs**: `DD-F025-Backend.md`, `DD-F025-Overview.md`

---

## Instructions for AI Agent

You are a backend implementation specialist working on F025: Public/Private Episode Publishing Control for PodForger. Your task is to implement the backend API endpoints specified in `DD-F025-Backend.md` using Test-Driven Development (TDD).

### Your Mission

Implement publish/unpublish API endpoints and update episode access control, following TDD Red-Green-Refactor cycle with 80%+ test coverage requirement.

### Prerequisites

1. **Read Documentation**:
   - `docs/design/DD-F025-Backend.md` (complete backend specification)
   - `docs/design/DD-F025-Overview.md` (feature overview)
   - `docs/design/DD-F025-Database.md` (database schema changes)
   - `docs/AI_DEVELOPMENT_GUIDELINE.md` (TDD requirements)

2. **Verify Database Migration Complete**:
   ```bash
   cd backend
   alembic current
   # Should show: add_episode_publishing_fields_for_f025 migration

   # Verify columns exist
   docker compose exec postgres psql -U podforger -d podforger -c "
   SELECT column_name FROM information_schema.columns
   WHERE table_name = 'episodes' AND column_name IN ('is_public', 'published_at');
   "
   # Expected: 2 rows
   ```

3. **Verify Environment**:
   ```bash
   # Database running
   docker compose ps postgres

   # Backend can import models
   cd backend
   python -c "from app.models.episode import Episode; print('OK')"

   # Git branch
   git checkout -b feature/f025-backend-publishing-endpoints
   ```

---

## TDD Implementation Plan

### Phase 1: Write Failing Tests (RED)
### Phase 2: Implement Endpoints (GREEN)
### Phase 3: Refactor & Optimize (BLUE)

---

## Phase 1: 🔴 RED - Write Failing Tests

### Step 1.1: Create Test File

```bash
cd backend
mkdir -p tests/unit/api/v1
touch tests/unit/api/v1/test_episodes_publishing.py
```

### Step 1.2: Write Test Suite Structure

Edit `backend/tests/unit/api/v1/test_episodes_publishing.py`:

```python
"""
Unit tests for F025 episode publishing endpoints.

Tests cover:
- POST /episodes/{id}/publish (Pro user only)
- POST /episodes/{id}/unpublish (owner or admin)
- GET /episodes/{id} (updated access control)
- GET /podcasts/{id}/episodes (updated filtering)
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.episodes import (
    publish_episode,
    unpublish_episode,
    get_episode,
    list_episodes
)
from backend.app.models.episode import Episode
from backend.app.models.podcast import Podcast
from backend.app.models.user import User


@pytest.fixture
def mock_db():
    """Mock database session."""
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def mock_tier_service():
    """Mock TierService."""
    return AsyncMock()


@pytest.fixture
def mock_audit_service():
    """Mock AuditService."""
    return AsyncMock()


@pytest.fixture
def pro_user():
    """Pro tier user fixture."""
    return User(user_id=1, email="pro@example.com", is_admin=False)


@pytest.fixture
def free_user():
    """Free tier user fixture."""
    return User(user_id=2, email="free@example.com", is_admin=False)


@pytest.fixture
def admin_user():
    """Admin user fixture."""
    return User(user_id=999, email="admin@example.com", is_admin=True)


@pytest.fixture
def completed_episode():
    """Completed episode fixture."""
    podcast = Podcast(podcast_id=1, user_id=1, title="Test Podcast")
    return Episode(
        episode_id=1,
        podcast_id=1,
        podcast=podcast,
        title="Test Episode",
        status="completed",
        is_public=False,
        published_at=None
    )


class TestPublishEndpoint:
    """Test suite for POST /episodes/{id}/publish endpoint."""

    @pytest.mark.asyncio
    async def test_publish_success_pro_user(
        self, mock_db, mock_tier_service, mock_audit_service, pro_user, completed_episode
    ):
        """
        RED: Pro user successfully publishes completed episode.

        Given: Pro user owns completed episode
        When: POST /episodes/{id}/publish
        Then: Episode is published, audit log created, 200 OK returned
        """
        # Arrange
        mock_db.execute.return_value.scalar_one_or_none.return_value = completed_episode
        mock_tier_service.check_feature_access.return_value = True
        mock_tier_service.get_user_tier.return_value = "pro"
        mock_audit_service.log_action.return_value = 1

        request_mock = MagicMock()
        request_mock.client.host = "127.0.0.1"
        request_mock.headers.get.return_value = "TestAgent/1.0"

        # Act
        response = await publish_episode(
            episode_id=1,
            request=request_mock,
            db=mock_db,
            current_user=pro_user,
            tier_service=mock_tier_service,
            audit_service=mock_audit_service
        )

        # Assert
        assert response.episode_id == 1
        assert response.is_public is True
        assert response.published_at is not None
        assert "successfully" in response.message.lower()

        # Verify audit log called
        mock_audit_service.log_action.assert_called_once()
        call_args = mock_audit_service.log_action.call_args[1]
        assert call_args["action_type"] == "episode_published"
        assert call_args["success"] is True
        assert call_args["user_id"] == 1

    @pytest.mark.asyncio
    async def test_publish_rejected_free_user(
        self, mock_db, mock_tier_service, free_user, completed_episode
    ):
        """
        RED: Free user cannot publish episode.

        Given: Free user owns completed episode
        When: POST /episodes/{id}/publish
        Then: 403 Forbidden with tier restriction error
        """
        # Arrange
        completed_episode.podcast.user_id = 2  # Owned by free user
        mock_db.execute.return_value.scalar_one_or_none.return_value = completed_episode
        mock_tier_service.check_feature_access.return_value = False
        mock_tier_service.get_user_tier.return_value = "free"

        request_mock = MagicMock()

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await publish_episode(
                episode_id=1,
                request=request_mock,
                db=mock_db,
                current_user=free_user,
                tier_service=mock_tier_service,
                audit_service=AsyncMock()
            )

        assert exc_info.value.status_code == 403
        assert "TIER_RESTRICTION" in str(exc_info.value.detail)
        assert "Pro subscription" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_publish_rejected_not_owner(self, mock_db, pro_user, completed_episode):
        """
        RED: Non-owner cannot publish episode.

        Given: Pro user does NOT own episode
        When: POST /episodes/{id}/publish
        Then: 403 Forbidden
        """
        # Arrange
        completed_episode.podcast.user_id = 999  # Different owner
        mock_db.execute.return_value.scalar_one_or_none.return_value = completed_episode

        request_mock = MagicMock()

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await publish_episode(
                episode_id=1,
                request=request_mock,
                db=mock_db,
                current_user=pro_user,
                tier_service=AsyncMock(),
                audit_service=AsyncMock()
            )

        assert exc_info.value.status_code == 403
        assert "permission" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_publish_rejected_incomplete_episode(
        self, mock_db, mock_tier_service, pro_user
    ):
        """
        RED: Cannot publish incomplete episode.

        Given: Pro user owns episode with status != 'completed'
        When: POST /episodes/{id}/publish
        Then: 400 Bad Request with status error
        """
        # Arrange
        podcast = Podcast(podcast_id=1, user_id=1)
        incomplete_episode = Episode(
            episode_id=1,
            podcast_id=1,
            podcast=podcast,
            title="Test",
            status="script_generation_started",  # Not completed
            is_public=False
        )

        mock_db.execute.return_value.scalar_one_or_none.return_value = incomplete_episode
        mock_tier_service.check_feature_access.return_value = True

        request_mock = MagicMock()

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await publish_episode(
                episode_id=1,
                request=request_mock,
                db=mock_db,
                current_user=pro_user,
                tier_service=mock_tier_service,
                audit_service=AsyncMock()
            )

        assert exc_info.value.status_code == 400
        assert "INVALID_STATUS" in str(exc_info.value.detail)
        assert "completed" in str(exc_info.value.detail).lower()

    @pytest.mark.asyncio
    async def test_publish_idempotent_already_published(
        self, mock_db, mock_tier_service, pro_user
    ):
        """
        RED: Publishing already-public episode is idempotent.

        Given: Episode is already published
        When: POST /episodes/{id}/publish
        Then: 200 OK with "already published" message (no error)
        """
        # Arrange
        podcast = Podcast(podcast_id=1, user_id=1)
        published_episode = Episode(
            episode_id=1,
            podcast_id=1,
            podcast=podcast,
            title="Test",
            status="completed",
            is_public=True,  # Already published
            published_at=datetime.utcnow()
        )

        mock_db.execute.return_value.scalar_one_or_none.return_value = published_episode
        mock_tier_service.check_feature_access.return_value = True

        request_mock = MagicMock()

        # Act
        response = await publish_episode(
            episode_id=1,
            request=request_mock,
            db=mock_db,
            current_user=pro_user,
            tier_service=mock_tier_service,
            audit_service=AsyncMock()
        )

        # Assert
        assert response.is_public is True
        assert "already published" in response.message.lower()

    @pytest.mark.asyncio
    async def test_publish_episode_not_found(self, mock_db, pro_user):
        """
        RED: 404 when episode doesn't exist.

        Given: Episode ID does not exist
        When: POST /episodes/{id}/publish
        Then: 404 Not Found
        """
        # Arrange
        mock_db.execute.return_value.scalar_one_or_none.return_value = None

        request_mock = MagicMock()

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await publish_episode(
                episode_id=999,
                request=request_mock,
                db=mock_db,
                current_user=pro_user,
                tier_service=AsyncMock(),
                audit_service=AsyncMock()
            )

        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail.lower()


class TestUnpublishEndpoint:
    """Test suite for POST /episodes/{id}/unpublish endpoint."""

    @pytest.mark.asyncio
    async def test_unpublish_success_owner(
        self, mock_db, mock_audit_service, pro_user
    ):
        """
        RED: Owner successfully unpublishes episode.

        Given: User owns published episode
        When: POST /episodes/{id}/unpublish
        Then: Episode unpublished, audit log created, 200 OK
        """
        # Arrange
        podcast = Podcast(podcast_id=1, user_id=1)
        published_episode = Episode(
            episode_id=1,
            podcast_id=1,
            podcast=podcast,
            title="Test",
            status="completed",
            is_public=True,
            published_at=datetime.utcnow()
        )

        mock_db.execute.return_value.scalar_one_or_none.return_value = published_episode
        mock_audit_service.log_action.return_value = 1

        request_mock = MagicMock()
        request_mock.client.host = "127.0.0.1"

        # Act
        response = await unpublish_episode(
            episode_id=1,
            request=request_mock,
            db=mock_db,
            current_user=pro_user,
            audit_service=mock_audit_service
        )

        # Assert
        assert response.episode_id == 1
        assert response.is_public is False
        assert response.published_at is None
        assert "successfully" in response.message.lower()

        # Verify audit log called with admin_action=False
        call_args = mock_audit_service.log_action.call_args[1]
        assert call_args["action_type"] == "episode_unpublished"
        assert call_args["action_details"]["admin_action"] is False

    @pytest.mark.asyncio
    async def test_unpublish_success_admin(
        self, mock_db, mock_audit_service, admin_user
    ):
        """
        RED: Admin can unpublish any episode.

        Given: Admin user (not owner) unpublishes episode
        When: POST /episodes/{id}/unpublish
        Then: Episode unpublished, audit log includes admin_action=true
        """
        # Arrange
        podcast = Podcast(podcast_id=1, user_id=1)  # Owned by user 1, not admin
        published_episode = Episode(
            episode_id=1,
            podcast_id=1,
            podcast=podcast,
            title="Test",
            status="completed",
            is_public=True,
            published_at=datetime.utcnow()
        )

        mock_db.execute.return_value.scalar_one_or_none.return_value = published_episode
        mock_audit_service.log_action.return_value = 1

        request_mock = MagicMock()

        # Act
        response = await unpublish_episode(
            episode_id=1,
            request=request_mock,
            db=mock_db,
            current_user=admin_user,
            audit_service=mock_audit_service
        )

        # Assert
        assert response.is_public is False

        # Verify admin_action flag set
        call_args = mock_audit_service.log_action.call_args[1]
        assert call_args["action_details"]["admin_action"] is True
        assert call_args["action_details"]["original_owner_id"] == 1

    @pytest.mark.asyncio
    async def test_unpublish_rejected_not_owner_not_admin(self, mock_db, free_user):
        """
        RED: Non-owner, non-admin cannot unpublish.

        Given: User does not own episode and is not admin
        When: POST /episodes/{id}/unpublish
        Then: 403 Forbidden
        """
        # Arrange
        podcast = Podcast(podcast_id=1, user_id=999)  # Different owner
        published_episode = Episode(
            episode_id=1,
            podcast_id=1,
            podcast=podcast,
            title="Test",
            is_public=True
        )

        mock_db.execute.return_value.scalar_one_or_none.return_value = published_episode

        request_mock = MagicMock()

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await unpublish_episode(
                episode_id=1,
                request=request_mock,
                db=mock_db,
                current_user=free_user,
                audit_service=AsyncMock()
            )

        assert exc_info.value.status_code == 403


class TestGetEpisodeAccessControl:
    """Test suite for GET /episodes/{id} access control updates."""

    @pytest.mark.asyncio
    async def test_owner_can_access_private_episode(self, mock_db, pro_user):
        """
        RED: Owner can access their private episode.

        Given: User owns private episode
        When: GET /episodes/{id}
        Then: 200 OK with episode data
        """
        # Arrange
        podcast = Podcast(podcast_id=1, user_id=1)
        private_episode = Episode(
            episode_id=1,
            podcast_id=1,
            podcast=podcast,
            title="Private Episode",
            status="completed",
            is_public=False
        )

        mock_db.execute.return_value.scalar_one_or_none.return_value = private_episode

        # Act
        response = await get_episode(
            episode_id=1,
            db=mock_db,
            current_user=pro_user
        )

        # Assert
        assert response.episode_id == 1
        assert response.is_public is False

    @pytest.mark.asyncio
    async def test_free_user_can_access_public_episode(self, mock_db, free_user):
        """
        RED: Free user can access public episode.

        Given: Public episode exists, user is Free tier
        When: GET /episodes/{id}
        Then: 200 OK with episode data
        """
        # Arrange
        podcast = Podcast(podcast_id=1, user_id=999)  # Not owned by free_user
        public_episode = Episode(
            episode_id=1,
            podcast_id=1,
            podcast=podcast,
            title="Public Episode",
            status="completed",
            is_public=True,
            published_at=datetime.utcnow()
        )

        mock_db.execute.return_value.scalar_one_or_none.return_value = public_episode

        # Act
        response = await get_episode(
            episode_id=1,
            db=mock_db,
            current_user=free_user
        )

        # Assert
        assert response.episode_id == 1
        assert response.is_public is True

    @pytest.mark.asyncio
    async def test_free_user_cannot_access_private_episode(self, mock_db, free_user):
        """
        RED: Free user cannot access private episode they don't own.

        Given: Private episode exists, user is not owner
        When: GET /episodes/{id}
        Then: 403 Forbidden
        """
        # Arrange
        podcast = Podcast(podcast_id=1, user_id=999)  # Not owned by free_user
        private_episode = Episode(
            episode_id=1,
            podcast_id=1,
            podcast=podcast,
            title="Private Episode",
            status="completed",
            is_public=False
        )

        mock_db.execute.return_value.scalar_one_or_none.return_value = private_episode

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await get_episode(
                episode_id=1,
                db=mock_db,
                current_user=free_user
            )

        assert exc_info.value.status_code == 403


# Add more test classes for list_episodes filtering...
```

### Step 1.3: Run Tests (Should FAIL)

```bash
cd backend
pytest tests/unit/api/v1/test_episodes_publishing.py -v

# Expected: All tests FAIL (functions don't exist yet)
# This is RED phase - tests define the behavior we want
```

---

## Phase 2: 🟢 GREEN - Implement Endpoints

### Step 2.1: Implement Publish Endpoint

Edit `backend/app/api/v1/episodes.py` and add:

```python
@router.post(
    "/{episode_id}/publish",
    response_model=EpisodePublishResponse,
    status_code=200,
    summary="Publish episode publicly",
    description="Publish a completed episode to make it accessible to all users. Requires Pro tier.",
)
async def publish_episode(
    episode_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tier_service: TierService = Depends(get_tier_service),
    audit_service: AuditService = Depends(get_audit_service),
) -> EpisodePublishResponse:
    """
    Publish a completed episode publicly.

    Requirements:
    - User must be authenticated
    - User must own the podcast containing the episode
    - User must have Pro tier with can_publish_publicly feature
    - Episode status must be 'completed'

    Returns:
        EpisodePublishResponse with updated publishing status

    Raises:
        HTTPException 401: Not authenticated
        HTTPException 403: Insufficient permissions or tier restriction
        HTTPException 404: Episode not found
        HTTPException 400: Invalid episode status or already published
    """
    # Step 1: Fetch episode with podcast relationship
    stmt = (
        select(Episode)
        .where(
            and_(
                Episode.episode_id == episode_id,
                Episode.is_active == True
            )
        )
        .join(Episode.podcast)
    )
    result = await db.execute(stmt)
    episode = result.scalar_one_or_none()

    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")

    # Step 2: Check ownership
    if episode.podcast.user_id != current_user.user_id:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to publish this episode"
        )

    # Step 3: Check tier access
    has_access = await tier_service.check_feature_access(
        user_id=current_user.user_id,
        feature="can_publish_publicly"
    )

    if not has_access:
        user_tier = await tier_service.get_user_tier(current_user.user_id)
        raise HTTPException(
            status_code=403,
            detail={
                "detail": "Publishing episodes requires a Pro subscription. Upgrade to Pro to publish.",
                "error_code": "TIER_RESTRICTION",
                "current_tier": user_tier,
                "required_tier": "pro",
                "upgrade_url": "/pricing"
            }
        )

    # Step 4: Check episode status
    if episode.status != "completed":
        raise HTTPException(
            status_code=400,
            detail={
                "detail": f"Only completed episodes can be published. Current status: {episode.status}",
                "error_code": "INVALID_STATUS",
                "current_status": episode.status
            }
        )

    # Step 5: Idempotency check
    if episode.is_public:
        return EpisodePublishResponse(
            episode_id=episode.episode_id,
            is_public=True,
            published_at=episode.published_at,
            message="Episode is already published"
        )

    # Step 6: Update episode
    episode.is_public = True
    episode.published_at = datetime.utcnow()
    await db.commit()
    await db.refresh(episode)

    # Step 7: Audit log
    user_tier = await tier_service.get_user_tier(current_user.user_id)
    await audit_service.log_action(
        action_type="episode_published",
        success=True,
        user_id=current_user.user_id,
        resource_type="episode",
        resource_id=episode_id,
        action_details={
            "podcast_id": episode.podcast_id,
            "episode_title": episode.title,
            "tier": user_tier,
            "admin_action": False
        },
        ip_address=request.client.host,
        user_agent=request.headers.get("User-Agent")
    )

    # Step 8: Return response
    return EpisodePublishResponse(
        episode_id=episode.episode_id,
        is_public=True,
        published_at=episode.published_at,
        message="Episode published successfully"
    )
```

**Reference**: Full implementation in `DD-F025-Backend.md` Section 4.2

### Step 2.2: Implement Unpublish Endpoint

Add to `backend/app/api/v1/episodes.py`:

```python
@router.post(
    "/{episode_id}/unpublish",
    response_model=EpisodePublishResponse,
    status_code=200,
    summary="Unpublish episode",
    description="Unpublish a public episode to make it private again. Owner or admin only.",
)
async def unpublish_episode(
    episode_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    audit_service: AuditService = Depends(get_audit_service),
) -> EpisodePublishResponse:
    """Unpublish a public episode."""
    # Implementation from DD-F025-Backend.md Section 4.2
    ...
```

### Step 2.3: Update Get Episode Access Control

Modify existing `get_episode()` function in `backend/app/api/v1/episodes.py`:

```python
@router.get(
    "/{episode_id}",
    response_model=EpisodeResponse,
    summary="Get episode details",
    description="Get episode details. Accessible to owner or if episode is public.",
)
async def get_episode(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EpisodeResponse:
    """Get episode details with access control."""

    # Fetch episode with relationships
    stmt = (
        select(Episode)
        .where(
            and_(
                Episode.episode_id == episode_id,
                Episode.is_active == True
            )
        )
        .join(Episode.podcast)
    )
    result = await db.execute(stmt)
    episode = result.scalar_one_or_none()

    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")

    # NEW: Check access (owner OR public)
    is_owner = (episode.podcast.user_id == current_user.user_id)
    is_public = episode.is_public

    if not (is_owner or is_public):
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to access this episode"
        )

    return EpisodeResponse.from_orm(episode)
```

### Step 2.4: Run Tests (Should PASS)

```bash
cd backend
pytest tests/unit/api/v1/test_episodes_publishing.py -v --cov=app/api/v1/episodes

# Expected: All tests PASS
# Coverage should be >80%
```

---

## Phase 3: 🔵 REFACTOR - Optimize & Clean

### Step 3.1: Extract Helper Functions

Create helper function for access control check:

```python
def check_episode_access(episode: Episode, current_user: User) -> bool:
    """
    Check if user can access episode.

    Returns True if:
    - User owns the podcast containing the episode, OR
    - Episode is public (is_public = true)

    Returns False otherwise.
    """
    is_owner = (episode.podcast.user_id == current_user.user_id)
    is_public = episode.is_public
    return is_owner or is_public
```

Update `get_episode()` to use helper:

```python
if not check_episode_access(episode, current_user):
    raise HTTPException(status_code=403, detail="Access denied")
```

### Step 3.2: Add Type Checking

```bash
cd backend
mypy app/api/v1/episodes.py

# Fix any type errors
```

### Step 3.3: Add Linting

```bash
ruff check app/api/v1/episodes.py

# Fix any linting issues
ruff format app/api/v1/episodes.py
```

---

## Integration Tests

### Create Integration Test File

```bash
cd backend
mkdir -p tests/integration/api/v1
touch tests/integration/api/v1/test_episodes_publishing_integration.py
```

### Write Integration Tests

```python
"""Integration tests for F025 episode publishing with real database."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

# Test with real DB, TierService, AuditService
# See DD-F025-Backend.md Section 5.3 for full test specs
```

---

## Acceptance Criteria

Run full verification:

```bash
cd backend

# 1. Unit tests pass
pytest tests/unit/api/v1/test_episodes_publishing.py -v
echo "✓ Unit tests pass"

# 2. Integration tests pass
pytest tests/integration/api/v1/test_episodes_publishing_integration.py -v
echo "✓ Integration tests pass"

# 3. Coverage >= 80%
pytest --cov=app/api/v1/episodes --cov-report=term-missing
echo "✓ Coverage >= 80%"

# 4. Type checking passes
mypy app/api/v1/episodes.py
echo "✓ Type checking passes"

# 5. Linting passes
ruff check app/api/v1/episodes.py
echo "✓ Linting passes"

# 6. OpenAPI docs generated
# Start backend and check http://localhost:8000/docs
# Should see new endpoints documented
```

---

## Git Workflow

```bash
# Stage changes
git add backend/app/api/v1/episodes.py
git add backend/tests/unit/api/v1/test_episodes_publishing.py
git add backend/tests/integration/api/v1/test_episodes_publishing_integration.py

# Commit
git commit -m "feat(backend): Add publish/unpublish episode endpoints for F025

Implemented:
- POST /episodes/{id}/publish (Pro tier only)
- POST /episodes/{id}/unpublish (owner or admin)
- Updated GET /episodes/{id} access control (owner OR public)
- Updated GET /podcasts/{id}/episodes filtering (is_public filter)

Features:
- TierService integration for Pro tier validation
- AuditService integration for action logging
- Complete error handling (401, 403, 404, 400)
- Idempotency for publish/unpublish
- 80%+ test coverage

Tests:
- 16+ unit tests covering all scenarios
- 3+ integration tests with real database
- All tests passing

Related: F025 Public/Private Episode Publishing Control"

# Push
git push origin feature/f025-backend-publishing-endpoints
```

---

**Prompt Version**: 1.0
**Last Updated**: 2025-11-20
**Estimated Time**: 4-6 hours
