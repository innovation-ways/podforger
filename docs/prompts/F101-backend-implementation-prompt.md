# F101 Backend Implementation Prompt

**Feature**: Episode-Driven Podcast Visibility
**Component**: Backend (FastAPI)
**Design Document**: `docs/design/DD-F101-Episode-Driven-Visibility.md`

---

## Context

You are implementing F101: Episode-Driven Podcast Visibility. This feature changes how podcast visibility is managed:
- Users control only **episode** visibility (publish/unpublish)
- Podcast visibility is **automatically managed** based on its episodes
- Publishing an episode on a private podcast requires confirmation
- Unpublishing the last public episode makes the podcast private

---

## Implementation Requirements

### 1. Schema Changes

**File**: `backend/app/schemas/episode.py`

Add new request schema:
```python
class EpisodePublishRequest(BaseModel):
    """Request body for publishing an episode."""
    make_podcast_public: bool = Field(
        default=False,
        alias="makePodcastPublic",
        description="If true, also make the podcast public when publishing"
    )

    model_config = ConfigDict(populate_by_name=True)
```

Extend existing `EpisodePublishResponse`:
```python
class EpisodePublishResponse(BaseModel):
    """Response for publish/unpublish operations."""
    episode_id: int = Field(..., serialization_alias="episodeId")
    is_public: bool = Field(..., serialization_alias="isPublic")
    published_at: datetime | None = Field(None, serialization_alias="publishedAt")
    message: str

    # New fields for F101
    requires_podcast_public: bool = Field(
        default=False,
        serialization_alias="requiresPodcastPublic",
        description="True if podcast is private and confirmation needed"
    )
    podcast_visibility_changed: bool = Field(
        default=False,
        serialization_alias="podcastVisibilityChanged",
        description="True if podcast visibility was changed by this operation"
    )
    podcast_is_public: bool = Field(
        default=False,
        serialization_alias="podcastIsPublic",
        description="Current podcast public status"
    )

    model_config = ConfigDict(populate_by_name=True)
```

### 2. Service Layer Changes

**File**: `backend/app/services/episode_service.py`

Create a dataclass for results:
```python
from dataclasses import dataclass

@dataclass
class EpisodePublishResult:
    success: bool
    requires_podcast_public: bool = False
    podcast_visibility_changed: bool = False
    podcast_is_public: bool = False
    episode: Episode | None = None
    message: str = ""
```

Add new method `publish_episode_with_podcast_check()`:
- Fetch episode with podcast relationship (eager load)
- Validate ownership (episode.podcast.user_id == user_id)
- Validate tier permissions (Pro tier required)
- Validate episode status == "completed"
- Check if podcast is public:
  - If public → publish episode normally
  - If private AND `make_podcast_public=False` → return `requires_podcast_public=True`
  - If private AND `make_podcast_public=True` → set both to public
- Set `episode.is_public = True` and `episode.published_at = datetime.now(UTC)`
- Commit transaction
- Return `EpisodePublishResult`

Add new method `unpublish_episode_with_podcast_check()`:
- Fetch episode with podcast relationship
- Validate ownership or admin
- Set `episode.is_public = False` and `episode.published_at = None`
- Count remaining public episodes for this podcast (exclude current episode)
- If count == 0 AND podcast is public → set `podcast.is_public = False`
- Commit transaction
- Return result with `podcast_visibility_changed` flag

### 3. API Endpoint Changes

**File**: `backend/app/api/v1/episodes.py`

#### Modify `POST /episodes/{episode_id}/publish` (around line 1345):

```python
@router.post(
    "/{episode_id}/publish",
    response_model=EpisodePublishResponse,
    summary="Publish episode to public library"
)
async def publish_episode(
    episode_id: int,
    request: EpisodePublishRequest | None = None,  # NEW: Optional body
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
    episode_service: EpisodeService = Depends(get_episode_service),
):
    """
    Publish an episode to make it publicly visible.

    If the podcast is private, requires confirmation via makePodcastPublic=true.
    """
    make_podcast_public = request.make_podcast_public if request else False

    result = await episode_service.publish_episode_with_podcast_check(
        db=db,
        episode_id=episode_id,
        user_id=current_user.user_id,
        make_podcast_public=make_podcast_public
    )

    if result.requires_podcast_public:
        return EpisodePublishResponse(
            episode_id=episode_id,
            is_public=False,
            published_at=None,
            message="Podcast is private. Confirm to make it public.",
            requires_podcast_public=True,
            podcast_visibility_changed=False,
            podcast_is_public=False
        )

    return EpisodePublishResponse(
        episode_id=episode_id,
        is_public=True,
        published_at=result.episode.published_at,
        message=result.message,
        requires_podcast_public=False,
        podcast_visibility_changed=result.podcast_visibility_changed,
        podcast_is_public=result.podcast_is_public
    )
```

#### Modify `POST /episodes/{episode_id}/unpublish` (around line 1488):

```python
@router.post(
    "/{episode_id}/unpublish",
    response_model=EpisodePublishResponse,
    summary="Unpublish episode from public library"
)
async def unpublish_episode(
    episode_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
    episode_service: EpisodeService = Depends(get_episode_service),
):
    """
    Unpublish an episode to make it private.

    If this is the last public episode, the podcast becomes private.
    """
    result = await episode_service.unpublish_episode_with_podcast_check(
        db=db,
        episode_id=episode_id,
        user_id=current_user.user_id
    )

    message = "Episode unpublished successfully"
    if result.podcast_visibility_changed:
        message = "Episode unpublished. Podcast is now private (no public episodes remaining)."

    return EpisodePublishResponse(
        episode_id=episode_id,
        is_public=False,
        published_at=None,
        message=message,
        requires_podcast_public=False,
        podcast_visibility_changed=result.podcast_visibility_changed,
        podcast_is_public=result.podcast_is_public
    )
```

### 4. Deprecate Podcast Privacy Endpoint

**File**: `backend/app/api/v1/user_podcasts.py`

Modify the PATCH privacy endpoint to return 410 Gone:

```python
@router.patch(
    "/{podcast_id}/privacy",
    status_code=410,
    summary="[DEPRECATED] Set podcast privacy"
)
async def set_podcast_privacy(
    podcast_id: int,
    privacy_update: PodcastPrivacyUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    DEPRECATED: Podcast visibility is now managed automatically.

    Use POST /episodes/{id}/publish or /unpublish instead.
    """
    raise HTTPException(
        status_code=410,
        detail={
            "error": "This endpoint is deprecated",
            "message": "Podcast visibility is now managed automatically based on episode visibility. Use POST /episodes/{id}/publish or /unpublish instead.",
            "code": "ENDPOINT_DEPRECATED"
        }
    )
```

---

## TDD Requirements

Follow RED-GREEN-REFACTOR:

### RED Phase: Write Failing Tests First

**File**: `backend/tests/unit/api/test_episode_publish_f101.py`

```python
import pytest
from datetime import datetime, UTC
from unittest.mock import AsyncMock, MagicMock, patch
from httpx import AsyncClient

from backend.app.schemas.episode import EpisodePublishResponse


class TestPublishEpisodeF101:
    """Unit tests for F101 episode publish with podcast visibility."""

    @pytest.fixture
    def mock_episode_service(self):
        return AsyncMock()

    async def test_publish_on_public_podcast_succeeds(
        self, async_client: AsyncClient, mock_episode_service
    ):
        """Publishing on already-public podcast succeeds without prompt."""
        # Arrange
        mock_episode_service.publish_episode_with_podcast_check.return_value = EpisodePublishResult(
            success=True,
            requires_podcast_public=False,
            podcast_visibility_changed=False,
            podcast_is_public=True,
            episode=MagicMock(published_at=datetime.now(UTC)),
            message="Episode published successfully"
        )

        # Act
        response = await async_client.post("/api/v1/episodes/1/publish")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["isPublic"] == True
        assert data["requiresPodcastPublic"] == False
        assert data["podcastIsPublic"] == True

    async def test_publish_on_private_podcast_no_confirm_returns_requires(
        self, async_client: AsyncClient, mock_episode_service
    ):
        """Publishing on private podcast without confirm returns requires_podcast_public."""
        # Arrange
        mock_episode_service.publish_episode_with_podcast_check.return_value = EpisodePublishResult(
            success=False,
            requires_podcast_public=True,
            podcast_is_public=False
        )

        # Act
        response = await async_client.post("/api/v1/episodes/1/publish")

        # Assert
        assert response.status_code == 200  # Not an error, just needs confirmation
        data = response.json()
        assert data["isPublic"] == False
        assert data["requiresPodcastPublic"] == True
        assert data["podcastIsPublic"] == False

    async def test_publish_on_private_podcast_with_confirm_succeeds(
        self, async_client: AsyncClient, mock_episode_service
    ):
        """Publishing with makePodcastPublic=true makes both public."""
        # Arrange
        mock_episode_service.publish_episode_with_podcast_check.return_value = EpisodePublishResult(
            success=True,
            requires_podcast_public=False,
            podcast_visibility_changed=True,
            podcast_is_public=True,
            episode=MagicMock(published_at=datetime.now(UTC)),
            message="Episode and podcast published"
        )

        # Act
        response = await async_client.post(
            "/api/v1/episodes/1/publish",
            json={"makePodcastPublic": True}
        )

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["isPublic"] == True
        assert data["podcastVisibilityChanged"] == True
        assert data["podcastIsPublic"] == True


class TestUnpublishEpisodeF101:
    """Unit tests for F101 episode unpublish with podcast visibility."""

    async def test_unpublish_last_episode_makes_podcast_private(
        self, async_client: AsyncClient, mock_episode_service
    ):
        """Unpublishing the last public episode makes podcast private."""
        # Arrange
        mock_episode_service.unpublish_episode_with_podcast_check.return_value = EpisodeUnpublishResult(
            success=True,
            podcast_visibility_changed=True,
            podcast_is_public=False,
            episode=MagicMock()
        )

        # Act
        response = await async_client.post("/api/v1/episodes/1/unpublish")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["isPublic"] == False
        assert data["podcastVisibilityChanged"] == True
        assert data["podcastIsPublic"] == False

    async def test_unpublish_with_others_remaining_keeps_podcast_public(
        self, async_client: AsyncClient, mock_episode_service
    ):
        """Unpublishing when other public episodes exist keeps podcast public."""
        # Arrange
        mock_episode_service.unpublish_episode_with_podcast_check.return_value = EpisodeUnpublishResult(
            success=True,
            podcast_visibility_changed=False,
            podcast_is_public=True,
            episode=MagicMock()
        )

        # Act
        response = await async_client.post("/api/v1/episodes/1/unpublish")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["podcastVisibilityChanged"] == False
        assert data["podcastIsPublic"] == True


class TestPodcastPrivacyEndpointDeprecated:
    """Test that podcast privacy endpoint is deprecated."""

    async def test_patch_privacy_returns_410_gone(
        self, async_client: AsyncClient
    ):
        """PATCH /users/me/podcasts/{id}/privacy returns 410 Gone."""
        # Act
        response = await async_client.patch(
            "/api/v1/users/me/podcasts/1/privacy",
            json={"isPublic": True}
        )

        # Assert
        assert response.status_code == 410
        data = response.json()
        assert "deprecated" in data["detail"]["error"].lower()
```

**File**: `backend/tests/unit/services/test_episode_service_f101.py`

```python
import pytest
from datetime import datetime, UTC
from unittest.mock import AsyncMock, MagicMock

from backend.app.services.episode_service import EpisodeService


class TestEpisodeServiceF101:
    """Unit tests for episode service F101 methods."""

    @pytest.fixture
    def episode_service(self):
        return EpisodeService()

    @pytest.fixture
    def mock_db(self):
        return AsyncMock()

    async def test_publish_episode_with_podcast_check_public_podcast(
        self, episode_service, mock_db
    ):
        """Service publishes episode when podcast is already public."""
        # Setup mock episode with public podcast
        mock_episode = MagicMock()
        mock_episode.podcast.is_public = True
        mock_episode.podcast.user_id = "user-123"
        mock_episode.status = "completed"
        mock_episode.is_public = False

        # Test implementation...

    async def test_publish_episode_with_podcast_check_private_no_flag(
        self, episode_service, mock_db
    ):
        """Service returns requires_podcast_public when podcast is private."""
        # Setup mock episode with private podcast
        mock_episode = MagicMock()
        mock_episode.podcast.is_public = False
        mock_episode.podcast.user_id = "user-123"
        mock_episode.status = "completed"

        # Test should return requires_podcast_public=True

    async def test_unpublish_episode_with_podcast_check_last_episode(
        self, episode_service, mock_db
    ):
        """Service makes podcast private when unpublishing last episode."""
        # Setup mock with count=0 remaining public episodes
        # Test should set podcast.is_public = False

    async def test_unpublish_episode_with_podcast_check_others_remain(
        self, episode_service, mock_db
    ):
        """Service keeps podcast public when other episodes remain."""
        # Setup mock with count>0 remaining public episodes
        # Test should keep podcast.is_public = True
```

**File**: `backend/tests/integration/api/test_episode_publish_f101.py`

```python
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models import Podcast, Episode, User


class TestEpisodePublishF101Integration:
    """Integration tests for F101 with real database."""

    @pytest.fixture
    async def pro_user_with_private_podcast(
        self, db: AsyncSession, pro_user: User
    ):
        """Create a Pro user with a private podcast and completed episode."""
        podcast = Podcast(
            user_id=pro_user.user_id,
            title="Test Podcast",
            is_public=False
        )
        db.add(podcast)
        await db.flush()

        episode = Episode(
            podcast_id=podcast.podcast_id,
            title="Test Episode",
            status="completed",
            is_public=False
        )
        db.add(episode)
        await db.commit()

        return pro_user, podcast, episode

    async def test_full_publish_flow_private_podcast(
        self,
        async_client: AsyncClient,
        pro_user_with_private_podcast
    ):
        """Full flow: publish on private → confirm → both public."""
        user, podcast, episode = pro_user_with_private_podcast

        # Step 1: Try to publish without confirmation
        response1 = await async_client.post(
            f"/api/v1/episodes/{episode.episode_id}/publish"
        )
        assert response1.status_code == 200
        assert response1.json()["requiresPodcastPublic"] == True

        # Step 2: Confirm with makePodcastPublic
        response2 = await async_client.post(
            f"/api/v1/episodes/{episode.episode_id}/publish",
            json={"makePodcastPublic": True}
        )
        assert response2.status_code == 200
        data = response2.json()
        assert data["isPublic"] == True
        assert data["podcastVisibilityChanged"] == True
        assert data["podcastIsPublic"] == True

    async def test_full_unpublish_flow_last_episode(
        self,
        async_client: AsyncClient,
        db: AsyncSession,
        pro_user: User
    ):
        """Full flow: unpublish last → podcast becomes private."""
        # Create public podcast with one public episode
        podcast = Podcast(
            user_id=pro_user.user_id,
            title="Test Podcast",
            is_public=True
        )
        db.add(podcast)
        await db.flush()

        episode = Episode(
            podcast_id=podcast.podcast_id,
            title="Test Episode",
            status="completed",
            is_public=True,
            published_at=datetime.now(UTC)
        )
        db.add(episode)
        await db.commit()

        # Unpublish the only public episode
        response = await async_client.post(
            f"/api/v1/episodes/{episode.episode_id}/unpublish"
        )
        assert response.status_code == 200
        data = response.json()
        assert data["isPublic"] == False
        assert data["podcastVisibilityChanged"] == True
        assert data["podcastIsPublic"] == False

        # Verify podcast is now private in DB
        await db.refresh(podcast)
        assert podcast.is_public == False
```

### GREEN Phase

Implement the minimum code to make tests pass.

### REFACTOR Phase

Clean up code, ensure proper error handling, add logging.

---

## Verification Checklist

Before marking implementation complete:

- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] Test coverage ≥ 85% for new code
- [ ] No linting errors (`ruff check backend/`)
- [ ] No type errors (`mypy backend/`)
- [ ] OpenAPI docs updated (auto-generated)
- [ ] Audit logging for visibility changes
- [ ] Error handling for edge cases
- [ ] Service layer properly separates concerns
- [ ] Transaction safety (atomic operations)

---

## Files to Create/Modify

### Create
- `backend/tests/unit/api/test_episode_publish_f101.py`
- `backend/tests/unit/services/test_episode_service_f101.py`
- `backend/tests/integration/api/test_episode_publish_f101.py`

### Modify
- `backend/app/schemas/episode.py` (add request schema, extend response)
- `backend/app/services/episode_service.py` (add new methods)
- `backend/app/api/v1/episodes.py` (modify publish/unpublish endpoints)
- `backend/app/api/v1/user_podcasts.py` (deprecate privacy endpoint)

---

## Implementation Notes

1. **Atomic Transactions**: Ensure podcast and episode visibility changes happen in the same transaction
2. **Eager Loading**: Use `selectinload(Episode.podcast)` to avoid N+1 queries
3. **Count Query**: Use `select(func.count(...))` for counting remaining public episodes
4. **Audit Logging**: Log both episode and podcast visibility changes
5. **Backward Compatibility**: Response includes all original fields plus new ones

---

**Document End**
