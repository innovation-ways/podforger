# Implementation Prompt: F025-Part2 - Episode Publishing Control (Backend API & Business Logic)

**For**: AI Developer Agent
**Feature**: F025-Part2 - Backend API & Business Logic
**Design Document**: `docs/design/F025-Part2-Backend-API-Business-Logic.md`
**Dependencies**: F025-Part1 MUST BE COMPLETE (database schema)
**Implementation Time Estimate**: 6-8 hours
**Test Coverage Requirement**: 85%+

---

## Prerequisites

**CRITICAL**: Before starting, verify Part 1 is complete:

```bash
# 1. Check migration applied
alembic current  # Should show f025_part1 revision

# 2. Verify database schema
psql -U postgres -d podforger -c "\d episodes" | grep is_public
psql -U postgres -d podforger -c "\d users" | grep subscription_tier

# 3. Verify models exist
grep "is_public" backend/app/models/episode.py
grep "subscription_tier" backend/app/models/user.py
```

If any checks fail, **STOP** and complete Part 1 first.

---

## TDD Workflow (MANDATORY)

**Sequence**:
1. 🔴 RED: Write service tests (they FAIL)
2. 🟢 GREEN: Implement service methods
3. 🔴 RED: Write API tests (they FAIL)
4. 🟢 GREEN: Implement API endpoints
5. ✅ VERIFY: All tests pass, coverage ≥ 85%

---

## Task 1: Service Layer (TDD)

### Step 1: Write Service Tests FIRST 🔴

File: `backend/tests/unit/services/test_episode_visibility_service.py`

**Required tests** (30+ minimum):

```python
import pytest
from app.services.episode_visibility_service import EpisodeVisibilityService
from app.models.user import User
from app.models.episode import Episode
from fastapi import HTTPException

class TestEpisodeVisibilityService:
    """Test episode visibility business logic"""

    @pytest.mark.asyncio
    async def test_pro_user_can_make_episode_public(self, db_session, pro_user, episode):
        """Pro user should be able to make episode public"""
        service = EpisodeVisibilityService(db_session)

        result = await service.toggle_episode_visibility(
            episode_id=episode.episode_id,
            user=pro_user,
            is_public=True
        )

        assert result.is_public is True

    @pytest.mark.asyncio
    async def test_free_user_blocked_from_making_episode_public(self, db_session, free_user, episode):
        """Free user should be blocked with clear error"""
        service = EpisodeVisibilityService(db_session)

        with pytest.raises(HTTPException) as exc:
            await service.toggle_episode_visibility(
                episode_id=episode.episode_id,
                user=free_user,
                is_public=True
            )

        assert exc.value.status_code == 403
        assert "Pro tier" in exc.value.detail
        assert exc.value.required_tier == "pro"  # Custom attribute

    @pytest.mark.asyncio
    async def test_free_user_can_make_episode_private(self, db_session, free_user, episode):
        """Free user CAN make episode private (downgrade)"""
        service = EpisodeVisibilityService(db_session)

        result = await service.toggle_episode_visibility(
            episode_id=episode.episode_id,
            user=free_user,
            is_public=False
        )

        assert result.is_public is False

    # ... 27+ more tests (see design doc for full list)
```

**Fixtures needed** (`conftest.py`):
```python
@pytest.fixture
async def free_user(db_session):
    user = User(
        email="free@example.com",
        hashed_password="hashed",
        subscription_tier="free"
    )
    db_session.add(user)
    await db_session.commit()
    return user

@pytest.fixture
async def pro_user(db_session):
    user = User(
        email="pro@example.com",
        hashed_password="hashed",
        subscription_tier="pro"
    )
    db_session.add(user)
    await db_session.commit()
    return user
```

### Step 2: Implement Service 🟢

File: `backend/app/services/episode_visibility_service.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status
from app.models.episode import Episode
from app.models.user import User
from typing import Optional, List, Literal
import structlog

logger = structlog.get_logger()

class EpisodeVisibilityService:
    """Service for managing episode visibility"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def toggle_episode_visibility(
        self,
        episode_id: int,
        user: User,
        is_public: bool
    ) -> Episode:
        """Toggle episode visibility with permission checks"""

        # 1. Get episode
        episode = await self._get_episode_or_404(episode_id)

        # 2. Check ownership
        await self._check_ownership(episode, user)

        # 3. Check subscription tier (only when making public)
        if is_public and not await self.can_make_episode_public(user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Upgrading to Pro tier is required to publish episodes publicly",
                headers={
                    "X-Required-Tier": "pro",
                    "X-Current-Tier": user.subscription_tier,
                    "X-Upgrade-URL": "/billing/upgrade"
                }
            )

        # 4. Update visibility
        episode.is_public = is_public
        await self.db.commit()
        await self.db.refresh(episode)

        # 5. Log change
        logger.info(
            "episode_visibility_changed",
            episode_id=episode_id,
            user_id=user.user_id,
            is_public=is_public,
            user_tier=user.subscription_tier
        )

        return episode

    async def can_make_episode_public(self, user: User) -> bool:
        """Check if user can make episodes public"""
        return user.is_pro  # Uses model property from Part 1

    async def _get_episode_or_404(self, episode_id: int) -> Episode:
        """Get episode or raise 404"""
        result = await self.db.execute(
            select(Episode)
            .where(Episode.episode_id == episode_id)
        )
        episode = result.scalar_one_or_none()

        if not episode:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Episode not found"
            )

        return episode

    async def _check_ownership(self, episode: Episode, user: User) -> None:
        """Verify user owns podcast containing episode"""
        # Eager load podcast relationship
        await self.db.refresh(episode, ['podcast'])

        if episode.podcast.user_id != user.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to modify this episode"
            )

    async def get_episode_with_ownership_check(
        self,
        episode_id: int,
        user: Optional[User]
    ) -> Episode:
        """Get episode with privacy check"""
        episode = await self._get_episode_or_404(episode_id)
        await self.db.refresh(episode, ['podcast'])

        # Public episodes: anyone can view
        if episode.is_public:
            return episode

        # Private episodes: only owner can view
        if not user or episode.podcast.user_id != user.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This episode is private and only visible to the owner"
            )

        return episode

    async def get_public_episodes(
        self,
        page: int = 1,
        page_size: int = 20
    ) -> List[Episode]:
        """Get all public episodes for community library"""
        offset = (page - 1) * page_size

        result = await self.db.execute(
            select(Episode)
            .where(Episode.is_public == True)
            .order_by(Episode.published_date.desc())
            .limit(page_size)
            .offset(offset)
        )

        return list(result.scalars().all())

    async def get_user_episodes_by_visibility(
        self,
        user: User,
        visibility: Optional[Literal["public", "private"]] = None,
        page: int = 1,
        page_size: int = 20
    ) -> List[Episode]:
        """Get user's episodes filtered by visibility"""
        offset = (page - 1) * page_size

        query = select(Episode).join(Episode.podcast).where(
            Episode.podcast.user_id == user.user_id
        )

        if visibility == "public":
            query = query.where(Episode.is_public == True)
        elif visibility == "private":
            query = query.where(Episode.is_public == False)

        query = query.order_by(Episode.published_date.desc()).limit(page_size).offset(offset)

        result = await self.db.execute(query)
        return list(result.scalars().all())
```

### Step 3: Run Service Tests ✅

```bash
pytest backend/tests/unit/services/test_episode_visibility_service.py -v
```

---

## Task 2: API Layer (TDD)

### Step 1: Write API Tests FIRST 🔴

File: `backend/tests/integration/test_episode_visibility_api.py`

```python
import pytest
from httpx import AsyncClient

class TestVisibilityToggleEndpoint:
    """Test PATCH /episodes/{id}/visibility"""

    @pytest.mark.asyncio
    async def test_pro_user_can_toggle_to_public(self, client: AsyncClient, pro_user_token, episode_id):
        """Pro user should be able to make episode public"""
        response = await client.patch(
            f"/api/v1/episodes/{episode_id}/visibility",
            json={"is_public": True},
            headers={"Authorization": f"Bearer {pro_user_token}"}
        )

        assert response.status_code == 200
        assert response.json()["is_public"] is True
        assert response.json()["visibility_status"] == "Public"

    @pytest.mark.asyncio
    async def test_free_user_gets_403_with_upgrade_info(self, client: AsyncClient, free_user_token, episode_id):
        """Free user should get clear error with upgrade path"""
        response = await client.patch(
            f"/api/v1/episodes/{episode_id}/visibility",
            json={"is_public": True},
            headers={"Authorization": f"Bearer {free_user_token}"}
        )

        assert response.status_code == 403
        data = response.json()
        assert "Pro tier" in data["detail"]
        assert data.get("required_tier") == "pro"
        assert data.get("current_tier") == "free"
        assert "/billing/upgrade" in data.get("upgrade_url", "")

    # ... 23+ more API tests
```

### Step 2: Implement API Endpoints 🟢

File: `backend/app/api/v1/episode_visibility.py`

```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.episode_visibility import (
    EpisodeVisibilityRequest,
    EpisodeVisibilityResponse
)
from app.services.episode_visibility_service import EpisodeVisibilityService

router = APIRouter(prefix="/episodes", tags=["episodes"])

@router.patch(
    "/{episode_id}/visibility",
    response_model=EpisodeVisibilityResponse,
    status_code=status.HTTP_200_OK
)
async def toggle_episode_visibility(
    episode_id: int,
    request: EpisodeVisibilityRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Toggle episode visibility (public/private) - Pro tier required for public"""
    service = EpisodeVisibilityService(db)

    episode = await service.toggle_episode_visibility(
        episode_id=episode_id,
        user=current_user,
        is_public=request.is_public
    )

    return EpisodeVisibilityResponse(
        episode_id=episode.episode_id,
        title=episode.title,
        is_public=episode.is_public,
        visibility_status=episode.visibility_status,
        updated_at=episode.updated_at
    )
```

**Update existing routers** (`backend/app/api/v1/episodes.py`):

```python
# Add visibility parameter to GET /episodes
@router.get("/", response_model=List[EpisodeResponse])
async def list_episodes(
    visibility: Optional[Literal["public", "private"]] = None,
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = EpisodeVisibilityService(db)
    episodes = await service.get_user_episodes_by_visibility(
        user=current_user,
        visibility=visibility,
        page=page,
        page_size=page_size
    )
    return episodes
```

### Step 3: Run API Tests ✅

```bash
pytest backend/tests/integration/test_episode_visibility_api.py -v
```

---

## Task 3: Schemas

File: `backend/app/schemas/episode_visibility.py`

```python
from pydantic import BaseModel, Field
from datetime import datetime

class EpisodeVisibilityRequest(BaseModel):
    """Request to change episode visibility"""
    is_public: bool = Field(..., description="Whether episode should be public")

class EpisodeVisibilityResponse(BaseModel):
    """Response after changing visibility"""
    episode_id: int
    title: str
    is_public: bool
    visibility_status: str
    updated_at: datetime

    model_config = {"from_attributes": True}
```

---

## Task 4: Documentation

Update `docs/api-design.md`:

```markdown
### PATCH /api/v1/episodes/{id}/visibility

Toggle episode visibility.

**Auth**: Required (Pro tier for public)

**Request**:
```json
{"is_public": true}
```

**Response** (200):
```json
{
  "episode_id": 123,
  "title": "Episode Title",
  "is_public": true,
  "visibility_status": "Public",
  "updated_at": "2025-11-09T10:30:00Z"
}
```

**Errors**:
- 403: Subscription tier required or permission denied
- 404: Episode not found
```

---

## Verification

### Run All Tests

```bash
# Service tests
pytest backend/tests/unit/services/test_episode_visibility_service.py -v

# API tests
pytest backend/tests/integration/test_episode_visibility_api.py -v

# Coverage
pytest --cov=backend/app/services/episode_visibility_service --cov-report=term-missing
pytest --cov=backend/app/api/v1/episode_visibility --cov-report=term-missing

# Total coverage should be ≥ 85%
```

### Lint & Type Check

```bash
ruff check backend/app/services/episode_visibility_service.py
ruff check backend/app/api/v1/episode_visibility.py
mypy backend/app/services/episode_visibility_service.py
```

---

## Deliverables

1. ✅ EpisodeVisibilityService implemented
2. ✅ API endpoints implemented
3. ✅ Schemas defined
4. ✅ 30+ service tests passing
5. ✅ 25+ API tests passing
6. ✅ Test coverage ≥ 85%
7. ✅ docs/api-design.md updated
8. ✅ Implementation report generated

---

## Common Pitfalls

### ❌ Pitfall 1: Missing Pro Tier Check

**Wrong**:
```python
# Always allows making public
episode.is_public = is_public
```

**Right**:
```python
if is_public and not user.is_pro:
    raise HTTPException(403, "Pro tier required")
episode.is_public = is_public
```

### ❌ Pitfall 2: Leaking Private Episode Existence

**Wrong**:
```python
if episode.is_public:
    return episode
else:
    raise HTTPException(403, "Episode is private")  # Leaks existence
```

**Right**:
```python
if episode.is_public or user.owns_podcast:
    return episode
raise HTTPException(404, "Episode not found")  # Generic message
```

### ❌ Pitfall 3: Allowing Free Users to Downgrade

**Correct**: Free users CAN make episodes private (downgrade is allowed, only upgrade restricted).

---

**Start implementing! Follow TDD strictly.** 🚀
