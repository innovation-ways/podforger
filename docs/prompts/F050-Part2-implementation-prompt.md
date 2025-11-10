# Implementation Prompt: F050-Part2 - Backend API & Services

**Feature ID**: F050-Part2
**Design Document**: `docs/design/F050-Part2-Backend-API.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-10

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: Playlist Functionality - Part 2: Backend API & Services
**Design Document**: `docs/design/F050-Part2-Backend-API.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F050-Part2-Backend-API.md`

**Required Reading**:
- [x] Design document (every section)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `docs/api-design.md` (API standards)
- [x] `docs/design/F050-Part1-Database-Schema.md` (dependency)

**Verify Understanding**:
- What is the feature trying to achieve?
  - **Answer**: Provide REST API for playlist management (create, read, update, delete, add/remove episodes)
- What modules are affected (Backend, Frontend, Database)?
  - **Answer**: Backend only (API router, service layer, schemas)
- What are the acceptance criteria?
  - **Answer**: 7 API endpoints, Pydantic schemas, PlaylistService, 90%+ test coverage (43+ tests)
- What are the critical verification points?
  - **Answer**: Authorization checks work, cascade deletes work, position reordering works, all tests pass

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First

**Phase 1: Schema Tests First**

Before writing Pydantic schemas, write validation tests:

```python
# tests/unit/schemas/test_playlist.py
import pytest
from pydantic import ValidationError
from app.schemas.playlist import (
    PlaylistCreateRequest,
    PlaylistUpdateRequest,
    PlaylistEpisodeAddRequest
)

def test_playlist_create_request_valid():
    """Test creating request with valid data"""
    data = {
        "title": "My Playlist",
        "description": "Test description",
        "is_public": False
    }
    request = PlaylistCreateRequest(**data)
    assert request.title == "My Playlist"
    assert request.description == "Test description"
    assert request.is_public is False

def test_playlist_create_request_title_too_long():
    """Test that title length is validated"""
    data = {
        "title": "a" * 201,  # Exceeds 200 char limit
        "is_public": False
    }
    with pytest.raises(ValidationError) as exc_info:
        PlaylistCreateRequest(**data)
    assert "title" in str(exc_info.value)

def test_playlist_create_request_title_required():
    """Test that title is required"""
    data = {"is_public": False}
    with pytest.raises(ValidationError) as exc_info:
        PlaylistCreateRequest(**data)
    assert "title" in str(exc_info.value)

def test_playlist_episode_add_request_invalid_id():
    """Test that episode_id must be positive"""
    data = {"episode_id": -1}
    with pytest.raises(ValidationError) as exc_info:
        PlaylistEpisodeAddRequest(**data)
    assert "episode_id" in str(exc_info.value)
```

**Run tests - they should FAIL**:
```bash
pytest tests/unit/schemas/test_playlist.py -v
# Expected: ImportError (schemas don't exist yet)
```

---

**Phase 2: Service Tests Next**

Before implementing service methods, write tests with mocked database:

```python
# tests/unit/services/test_playlist_service.py
import pytest
from unittest.mock import AsyncMock, MagicMock
from app.services.playlist_service import PlaylistService
from app.schemas.playlist import PlaylistCreateRequest
from app.models.playlist import Playlist
from app.core.exceptions import NotFoundError, ForbiddenError, ConflictError

@pytest.mark.asyncio
async def test_create_playlist_success():
    """Test creating a playlist"""
    # Arrange
    mock_db = AsyncMock()
    service = PlaylistService(mock_db)

    data = PlaylistCreateRequest(
        title="Test Playlist",
        description="Test description",
        is_public=False
    )

    # Mock database operations
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()

    # Act
    result = await service.create_playlist(user_id=1, data=data)

    # Assert
    assert result.title == "Test Playlist"
    assert result.user_id == 1
    assert result.is_public is False
    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited_once()

@pytest.mark.asyncio
async def test_get_playlist_by_id_not_found():
    """Test getting non-existent playlist"""
    mock_db = AsyncMock()
    mock_db.get = AsyncMock(return_value=None)

    service = PlaylistService(mock_db)

    with pytest.raises(NotFoundError):
        await service.get_playlist_by_id(playlist_id=999, current_user_id=1)

@pytest.mark.asyncio
async def test_update_playlist_not_owner():
    """Test that non-owner cannot update playlist"""
    mock_db = AsyncMock()
    mock_playlist = MagicMock(spec=Playlist)
    mock_playlist.user_id = 1  # Owner is user 1
    mock_db.get = AsyncMock(return_value=mock_playlist)

    service = PlaylistService(mock_db)

    from app.schemas.playlist import PlaylistUpdateRequest
    data = PlaylistUpdateRequest(title="New Title")

    with pytest.raises(ForbiddenError):
        await service.update_playlist(playlist_id=1, user_id=2, data=data)  # User 2 tries to update
```

**Run tests - they should FAIL**:
```bash
pytest tests/unit/services/test_playlist_service.py -v
# Expected: ImportError (service doesn't exist yet)
```

---

**Phase 3: Integration Tests Last**

Before implementing API router, write integration tests:

```python
# tests/integration/api/test_playlists.py
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

@pytest.mark.asyncio
async def test_create_playlist_authenticated(test_user, auth_headers):
    """Test creating a playlist with authentication"""
    response = client.post(
        "/api/v1/playlists",
        json={
            "title": "My Tech News",
            "description": "Best tech episodes",
            "is_public": False
        },
        headers=auth_headers
    )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "My Tech News"
    assert data["user_id"] == test_user.user_id
    assert data["episode_count"] == 0

@pytest.mark.asyncio
async def test_create_playlist_unauthenticated():
    """Test that unauthenticated requests are rejected"""
    response = client.post(
        "/api/v1/playlists",
        json={"title": "Test", "is_public": False}
    )

    assert response.status_code == 401

@pytest.mark.asyncio
async def test_get_playlist_private_non_owner(test_playlist, test_user2, auth_headers2):
    """Test that non-owner cannot view private playlist"""
    response = client.get(
        f"/api/v1/playlists/{test_playlist.playlist_id}",
        headers=auth_headers2
    )

    assert response.status_code == 403
```

**Run tests - they should FAIL**:
```bash
pytest tests/integration/api/test_playlists.py -v
# Expected: 404 (endpoints don't exist yet)
```

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass

**Step 1: Implement Schemas**

Create `backend/app/schemas/playlist.py`:

```python
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class PlaylistCreateRequest(BaseModel):
    """Request schema for creating a new playlist."""
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=5000)
    is_public: bool = Field(default=False)

class PlaylistUpdateRequest(BaseModel):
    """Request schema for updating playlist metadata."""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=5000)
    is_public: Optional[bool] = None

class PlaylistEpisodeAddRequest(BaseModel):
    """Request schema for adding an episode to a playlist."""
    episode_id: int = Field(..., gt=0)

class EpisodeBasicInfo(BaseModel):
    """Basic episode information."""
    episode_id: int
    title: str
    podcast_id: int
    podcast_title: str
    duration_minutes: int
    published_date: str

class PlaylistEpisodeResponse(BaseModel):
    """Response schema for playlist episode association."""
    playlist_episode_id: int
    episode_id: int
    position: int
    added_at: datetime
    episode: EpisodeBasicInfo

class PlaylistResponse(BaseModel):
    """Response schema for playlist (without episodes list)."""
    playlist_id: int
    user_id: int
    title: str
    description: Optional[str]
    is_public: bool
    episode_count: int
    total_duration_minutes: int
    created_at: datetime
    updated_at: datetime

class PlaylistDetailResponse(BaseModel):
    """Response schema for playlist with full episode list."""
    playlist_id: int
    user_id: int
    title: str
    description: Optional[str]
    is_public: bool
    created_at: datetime
    updated_at: datetime
    episodes: List[PlaylistEpisodeResponse]
    episode_count: int
    total_duration_minutes: int

class PlaylistListResponse(BaseModel):
    """Response schema for paginated playlist list."""
    total: int
    items: List[PlaylistResponse]
```

**Run schema tests - they should PASS**:
```bash
pytest tests/unit/schemas/test_playlist.py -v
```

---

**Step 2: Implement Service Layer**

Create `backend/app/services/playlist_service.py`:

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, update
from sqlalchemy.orm import selectinload
from typing import Optional, List
from app.models.playlist import Playlist
from app.models.playlist_episode import PlaylistEpisode
from app.models.episode import Episode
from app.models.podcast import Podcast
from app.schemas.playlist import (
    PlaylistCreateRequest,
    PlaylistUpdateRequest,
    PlaylistEpisodeAddRequest,
    PlaylistResponse,
    PlaylistDetailResponse,
    PlaylistListResponse,
    PlaylistEpisodeResponse,
    EpisodeBasicInfo
)
from app.core.exceptions import NotFoundError, ForbiddenError, ConflictError

class PlaylistService:
    """Service for playlist business logic."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_playlist(
        self,
        user_id: int,
        data: PlaylistCreateRequest
    ) -> PlaylistResponse:
        """Create a new playlist for a user."""
        playlist = Playlist(
            user_id=user_id,
            title=data.title,
            description=data.description,
            is_public=data.is_public
        )

        self.db.add(playlist)
        await self.db.commit()
        await self.db.refresh(playlist)

        return PlaylistResponse(
            playlist_id=playlist.playlist_id,
            user_id=playlist.user_id,
            title=playlist.title,
            description=playlist.description,
            is_public=playlist.is_public,
            episode_count=0,
            total_duration_minutes=0,
            created_at=playlist.created_at,
            updated_at=playlist.updated_at
        )

    async def get_user_playlists(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 20
    ) -> PlaylistListResponse:
        """Get all playlists for a user with pagination."""
        # Count total
        count_query = select(func.count(Playlist.playlist_id)).where(
            Playlist.user_id == user_id
        )
        count_result = await self.db.execute(count_query)
        total = count_result.scalar()

        # Get playlists
        query = (
            select(Playlist)
            .where(Playlist.user_id == user_id)
            .order_by(Playlist.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(query)
        playlists = result.scalars().all()

        # Build responses with episode counts
        items = []
        for playlist in playlists:
            episode_count = len(playlist.playlist_episodes)
            total_duration = sum(
                pe.episode.duration_minutes
                for pe in playlist.playlist_episodes
            )
            items.append(
                PlaylistResponse(
                    playlist_id=playlist.playlist_id,
                    user_id=playlist.user_id,
                    title=playlist.title,
                    description=playlist.description,
                    is_public=playlist.is_public,
                    episode_count=episode_count,
                    total_duration_minutes=total_duration,
                    created_at=playlist.created_at,
                    updated_at=playlist.updated_at
                )
            )

        return PlaylistListResponse(total=total, items=items)

    async def get_playlist_by_id(
        self,
        playlist_id: int,
        current_user_id: Optional[int] = None
    ) -> PlaylistDetailResponse:
        """
        Get detailed playlist information including episodes.

        Authorization:
        - Public playlists: Anyone can view
        - Private playlists: Only owner can view
        """
        query = (
            select(Playlist)
            .options(selectinload(Playlist.playlist_episodes).selectinload(PlaylistEpisode.episode).selectinload(Episode.podcast))
            .where(Playlist.playlist_id == playlist_id)
        )
        result = await self.db.execute(query)
        playlist = result.scalar_one_or_none()

        if not playlist:
            raise NotFoundError(f"Playlist with ID {playlist_id} not found")

        # Authorization check
        if not playlist.is_public:
            if current_user_id is None or playlist.user_id != current_user_id:
                raise ForbiddenError("You do not have permission to view this private playlist")

        # Build episode responses
        episodes = []
        total_duration = 0
        for pe in playlist.playlist_episodes:
            episodes.append(
                PlaylistEpisodeResponse(
                    playlist_episode_id=pe.playlist_episode_id,
                    episode_id=pe.episode_id,
                    position=pe.position,
                    added_at=pe.added_at,
                    episode=EpisodeBasicInfo(
                        episode_id=pe.episode.episode_id,
                        title=pe.episode.title,
                        podcast_id=pe.episode.podcast_id,
                        podcast_title=pe.episode.podcast.title,
                        duration_minutes=pe.episode.duration_minutes,
                        published_date=pe.episode.published_date.isoformat() if pe.episode.published_date else ""
                    )
                )
            )
            total_duration += pe.episode.duration_minutes

        return PlaylistDetailResponse(
            playlist_id=playlist.playlist_id,
            user_id=playlist.user_id,
            title=playlist.title,
            description=playlist.description,
            is_public=playlist.is_public,
            created_at=playlist.created_at,
            updated_at=playlist.updated_at,
            episodes=episodes,
            episode_count=len(episodes),
            total_duration_minutes=total_duration
        )

    async def update_playlist(
        self,
        playlist_id: int,
        user_id: int,
        data: PlaylistUpdateRequest
    ) -> PlaylistResponse:
        """Update playlist metadata."""
        playlist = await self._verify_playlist_ownership(playlist_id, user_id)

        # Update fields
        if data.title is not None:
            playlist.title = data.title
        if data.description is not None:
            playlist.description = data.description
        if data.is_public is not None:
            playlist.is_public = data.is_public

        await self.db.commit()
        await self.db.refresh(playlist)

        return PlaylistResponse(
            playlist_id=playlist.playlist_id,
            user_id=playlist.user_id,
            title=playlist.title,
            description=playlist.description,
            is_public=playlist.is_public,
            episode_count=len(playlist.playlist_episodes),
            total_duration_minutes=sum(pe.episode.duration_minutes for pe in playlist.playlist_episodes),
            created_at=playlist.created_at,
            updated_at=playlist.updated_at
        )

    async def delete_playlist(self, playlist_id: int, user_id: int) -> None:
        """Delete a playlist."""
        playlist = await self._verify_playlist_ownership(playlist_id, user_id)
        await self.db.delete(playlist)
        await self.db.commit()

    async def add_episode_to_playlist(
        self,
        playlist_id: int,
        user_id: int,
        data: PlaylistEpisodeAddRequest
    ) -> PlaylistEpisodeResponse:
        """Add an episode to a playlist at the end."""
        playlist = await self._verify_playlist_ownership(playlist_id, user_id)

        # Verify episode exists
        episode = await self.db.get(Episode, data.episode_id)
        if not episode:
            raise NotFoundError(f"Episode with ID {data.episode_id} not found")

        # Check if episode already in playlist
        existing_query = select(PlaylistEpisode).where(
            and_(
                PlaylistEpisode.playlist_id == playlist_id,
                PlaylistEpisode.episode_id == data.episode_id
            )
        )
        existing_result = await self.db.execute(existing_query)
        if existing_result.scalar_one_or_none():
            raise ConflictError("Episode is already in this playlist")

        # Calculate next position
        max_position_query = select(func.max(PlaylistEpisode.position)).where(
            PlaylistEpisode.playlist_id == playlist_id
        )
        max_position_result = await self.db.execute(max_position_query)
        max_position = max_position_result.scalar() or 0
        next_position = max_position + 1

        # Create playlist episode
        playlist_episode = PlaylistEpisode(
            playlist_id=playlist_id,
            episode_id=data.episode_id,
            position=next_position
        )

        self.db.add(playlist_episode)
        await self.db.commit()
        await self.db.refresh(playlist_episode)

        # Load episode and podcast for response
        await self.db.refresh(playlist_episode, ["episode"])
        await self.db.refresh(playlist_episode.episode, ["podcast"])

        return PlaylistEpisodeResponse(
            playlist_episode_id=playlist_episode.playlist_episode_id,
            episode_id=playlist_episode.episode_id,
            position=playlist_episode.position,
            added_at=playlist_episode.added_at,
            episode=EpisodeBasicInfo(
                episode_id=episode.episode_id,
                title=episode.title,
                podcast_id=episode.podcast_id,
                podcast_title=episode.podcast.title,
                duration_minutes=episode.duration_minutes,
                published_date=episode.published_date.isoformat() if episode.published_date else ""
            )
        )

    async def remove_episode_from_playlist(
        self,
        playlist_id: int,
        episode_id: int,
        user_id: int
    ) -> None:
        """Remove an episode from a playlist."""
        await self._verify_playlist_ownership(playlist_id, user_id)

        # Find playlist episode
        query = select(PlaylistEpisode).where(
            and_(
                PlaylistEpisode.playlist_id == playlist_id,
                PlaylistEpisode.episode_id == episode_id
            )
        )
        result = await self.db.execute(query)
        playlist_episode = result.scalar_one_or_none()

        if not playlist_episode:
            raise NotFoundError("Episode not found in playlist")

        removed_position = playlist_episode.position

        # Delete playlist episode
        await self.db.delete(playlist_episode)
        await self.db.commit()

        # Reorder remaining episodes
        await self._reorder_episodes_after_removal(playlist_id, removed_position)

    async def _verify_playlist_ownership(
        self,
        playlist_id: int,
        user_id: int
    ) -> Playlist:
        """Verify that a user owns a playlist."""
        playlist = await self.db.get(Playlist, playlist_id)

        if not playlist:
            raise NotFoundError(f"Playlist with ID {playlist_id} not found")

        if playlist.user_id != user_id:
            raise ForbiddenError("You do not have permission to modify this playlist")

        return playlist

    async def _reorder_episodes_after_removal(
        self,
        playlist_id: int,
        removed_position: int
    ) -> None:
        """Reorder episodes after one is removed."""
        update_query = (
            update(PlaylistEpisode)
            .where(
                and_(
                    PlaylistEpisode.playlist_id == playlist_id,
                    PlaylistEpisode.position > removed_position
                )
            )
            .values(position=PlaylistEpisode.position - 1)
        )
        await self.db.execute(update_query)
        await self.db.commit()
```

**Run service tests - they should PASS**:
```bash
pytest tests/unit/services/test_playlist_service.py -v
```

---

**Step 3: Implement API Router**

Create `backend/app/api/v1/playlists.py`:

```python
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from app.core.database import get_db
from app.api.dependencies import get_current_user, get_optional_current_user
from app.models.user import User
from app.services.playlist_service import PlaylistService
from app.schemas.playlist import (
    PlaylistCreateRequest,
    PlaylistUpdateRequest,
    PlaylistEpisodeAddRequest,
    PlaylistResponse,
    PlaylistDetailResponse,
    PlaylistListResponse,
    PlaylistEpisodeResponse
)
from app.core.exceptions import NotFoundError, ForbiddenError, ConflictError

router = APIRouter()

@router.post("/", status_code=status.HTTP_201_CREATED, response_model=PlaylistResponse)
async def create_playlist(
    data: PlaylistCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new playlist for the authenticated user."""
    service = PlaylistService(db)
    return await service.create_playlist(current_user.user_id, data)


@router.get("/", response_model=PlaylistListResponse)
async def list_user_playlists(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all playlists for the authenticated user."""
    service = PlaylistService(db)
    return await service.get_user_playlists(current_user.user_id, skip, limit)


@router.get("/{playlist_id}", response_model=PlaylistDetailResponse)
async def get_playlist(
    playlist_id: int,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get detailed playlist information including episodes.

    Public playlists can be viewed by anyone.
    Private playlists require authentication and ownership.
    """
    service = PlaylistService(db)
    current_user_id = current_user.user_id if current_user else None

    try:
        return await service.get_playlist_by_id(playlist_id, current_user_id)
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ForbiddenError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.patch("/{playlist_id}", response_model=PlaylistResponse)
async def update_playlist(
    playlist_id: int,
    data: PlaylistUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update playlist metadata (title, description, visibility)."""
    service = PlaylistService(db)

    try:
        return await service.update_playlist(playlist_id, current_user.user_id, data)
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ForbiddenError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.delete("/{playlist_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_playlist(
    playlist_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a playlist (and all its episode associations)."""
    service = PlaylistService(db)

    try:
        await service.delete_playlist(playlist_id, current_user.user_id)
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ForbiddenError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.post("/{playlist_id}/episodes", status_code=status.HTTP_201_CREATED, response_model=PlaylistEpisodeResponse)
async def add_episode_to_playlist(
    playlist_id: int,
    data: PlaylistEpisodeAddRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Add an episode to the playlist."""
    service = PlaylistService(db)

    try:
        return await service.add_episode_to_playlist(playlist_id, current_user.user_id, data)
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ForbiddenError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ConflictError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.delete("/{playlist_id}/episodes/{episode_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_episode_from_playlist(
    playlist_id: int,
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Remove an episode from the playlist."""
    service = PlaylistService(db)

    try:
        await service.remove_episode_from_playlist(playlist_id, episode_id, current_user.user_id)
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ForbiddenError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
```

**Register router in** `backend/app/api/v1/__init__.py`:

```python
from app.api.v1 import playlists

app.include_router(playlists.router, prefix="/playlists", tags=["playlists"])
```

**Run integration tests - they should PASS**:
```bash
pytest tests/integration/api/test_playlists.py -v
```

---

#### 🔵 REFACTOR Phase: Improve Code Quality

After tests pass, refactor for quality:

**Add comprehensive docstrings**:
```python
class PlaylistService:
    """
    Service for playlist business logic.

    Handles CRUD operations, authorization checks, and data transformations
    for playlists and playlist episodes.

    This service enforces business rules:
    - Users can only modify their own playlists
    - Public playlists are viewable by anyone
    - Private playlists are only viewable by owner
    - Episodes cannot be duplicated in a playlist
    - Episodes are automatically reordered when one is removed

    Example:
        >>> service = PlaylistService(db_session)
        >>> playlist = await service.create_playlist(user_id=1, data=request_data)
        >>> await service.add_episode_to_playlist(playlist.playlist_id, user_id=1, episode_data)
    """
```

**Extract helper methods** (if beneficial):
```python
async def _calculate_playlist_stats(self, playlist: Playlist) -> tuple[int, int]:
    """
    Calculate episode count and total duration for a playlist.

    Args:
        playlist: Playlist model with loaded playlist_episodes

    Returns:
        Tuple of (episode_count, total_duration_minutes)
    """
    episode_count = len(playlist.playlist_episodes)
    total_duration = sum(pe.episode.duration_minutes for pe in playlist.playlist_episodes)
    return episode_count, total_duration
```

**Run tests again - they must STILL PASS**:
```bash
pytest tests/unit/services/test_playlist_service.py -v
pytest tests/integration/api/test_playlists.py -v
```

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️

**NOT APPLICABLE FOR PART 2** - No database changes (schema from Part 1).

---

#### 3.2 API Endpoint Alignment Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Document endpoints in `docs/api-design.md` BEFORE coding
- [ ] All 7 endpoints follow REST conventions (POST for create, GET for read, PATCH for update, DELETE for delete)
- [ ] URL paths use correct HTTP methods and resource naming
  - POST `/api/v1/playlists` - Create playlist
  - GET `/api/v1/playlists` - List playlists
  - GET `/api/v1/playlists/{playlist_id}` - Get playlist
  - PATCH `/api/v1/playlists/{playlist_id}` - Update playlist
  - DELETE `/api/v1/playlists/{playlist_id}` - Delete playlist
  - POST `/api/v1/playlists/{playlist_id}/episodes` - Add episode
  - DELETE `/api/v1/playlists/{playlist_id}/episodes/{episode_id}` - Remove episode
- [ ] Request/response schemas documented with examples
- [ ] Authentication requirements documented (JWT required or optional)
- [ ] Error responses documented (400, 401, 403, 404, 409, 500)

**VERIFICATION**:
```bash
# Verify all endpoints exist
pytest tests/integration/api/test_playlists.py -v

# Check OpenAPI docs
# Start server: uvicorn app.main:app --reload
# Visit: http://localhost:8000/docs
# Verify all 7 endpoints visible with correct schemas
```

---

#### 3.3 Seed Data Checklist ⚠️

**NOT APPLICABLE FOR PART 2** - No seed data required.

---

#### 3.4 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Achieve ≥ 90% test coverage
- [ ] Test happy path (valid input, expected output)
- [ ] Test error cases (invalid input, exceptions, authorization failures)
- [ ] Test edge cases (empty playlists, duplicate episodes, position reordering)
- [ ] Test authentication (401 for missing token, 403 for wrong user)
- [ ] Test authorization (non-owners cannot modify playlists)
- [ ] No skipped tests (unless explicitly justified)

**Test Count Requirements**:
- Schema tests: 8+ tests
- Service tests: 20+ tests
- Integration tests: 15+ tests
- **Total**: 43+ tests

**VERIFICATION**:
```bash
# Run tests with coverage
pytest tests/unit/schemas/test_playlist.py \
  tests/unit/services/test_playlist_service.py \
  tests/integration/api/test_playlists.py \
  --cov=app.schemas.playlist \
  --cov=app.services.playlist_service \
  --cov=app.api.v1.playlists \
  --cov-report=term-missing \
  --cov-report=html

# Check coverage percentage
# Must be ≥ 90% for all three modules
```

---

#### 3.5 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Use parameterized queries (SQLAlchemy ORM handles this automatically)
- [ ] Validate all input (Pydantic schemas)
- [ ] Authentication checks (JWT required for most endpoints)
- [ ] Authorization checks (verify playlist ownership)
- [ ] No SQL injection possible (using ORM, not raw SQL)
- [ ] No XSS possible (API returns JSON only, no HTML)
- [ ] No hardcoded secrets (use environment variables)
- [ ] Rate limiting (future enhancement, document in comments)

**Security Patterns**:
```python
# GOOD: Authorization check before modification
async def update_playlist(...):
    playlist = await self._verify_playlist_ownership(playlist_id, user_id)
    # Proceed with update

# GOOD: Parameterized query via ORM
query = select(Playlist).where(Playlist.playlist_id == playlist_id)

# BAD: String interpolation (NEVER DO THIS)
query = f"SELECT * FROM playlists WHERE playlist_id = {playlist_id}"
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Feature Branch Already Created
```bash
# Verify you're on the correct branch
git branch --show-current
# Should show: claude/f050-playlist-documentation-011CUyt3RFfcF7AZdnoxkn1M
```

#### Step 2: Write Schema Tests (RED Phase)
```bash
mkdir -p backend/tests/unit/schemas
touch backend/tests/unit/schemas/test_playlist.py

# Write 8+ tests
pytest tests/unit/schemas/test_playlist.py -v
# Should FAIL (schemas don't exist)
```

#### Step 3: Implement Schemas (GREEN Phase)
```bash
touch backend/app/schemas/playlist.py

# Write Pydantic schemas
pytest tests/unit/schemas/test_playlist.py -v
# Should PASS
```

#### Step 4: Write Service Tests (RED Phase)
```bash
mkdir -p backend/tests/unit/services
touch backend/tests/unit/services/test_playlist_service.py

# Write 20+ tests
pytest tests/unit/services/test_playlist_service.py -v
# Should FAIL (service doesn't exist)
```

#### Step 5: Implement Service (GREEN Phase)
```bash
mkdir -p backend/app/services
touch backend/app/services/playlist_service.py

# Write PlaylistService class
pytest tests/unit/services/test_playlist_service.py -v
# Should PASS
```

#### Step 6: Write Integration Tests (RED Phase)
```bash
mkdir -p backend/tests/integration/api
touch backend/tests/integration/api/test_playlists.py

# Write 15+ tests
pytest tests/integration/api/test_playlists.py -v
# Should FAIL (router doesn't exist)
```

#### Step 7: Implement API Router (GREEN Phase)
```bash
touch backend/app/api/v1/playlists.py

# Write FastAPI router
# Register router in __init__.py
pytest tests/integration/api/test_playlists.py -v
# Should PASS
```

#### Step 8: Refactor (BLUE Phase)
```bash
# Add docstrings, extract helper methods, improve error messages
# Run tests again - must STILL PASS
pytest tests/unit/schemas/test_playlist.py \
  tests/unit/services/test_playlist_service.py \
  tests/integration/api/test_playlists.py -v
```

#### Step 9: Verify Coverage
```bash
pytest tests/unit/schemas/test_playlist.py \
  tests/unit/services/test_playlist_service.py \
  tests/integration/api/test_playlists.py \
  --cov=app.schemas.playlist \
  --cov=app.services.playlist_service \
  --cov=app.api.v1.playlists \
  --cov-report=term-missing

# Must show ≥ 90% coverage
```

#### Step 10: Run Linting & Type Checking
```bash
ruff check backend/app/schemas/playlist.py
ruff check backend/app/services/playlist_service.py
ruff check backend/app/api/v1/playlists.py

mypy backend/app/schemas/playlist.py
mypy backend/app/services/playlist_service.py
mypy backend/app/api/v1/playlists.py
```

#### Step 11: Run Security Scan
```bash
bandit -r backend/app/schemas/playlist.py \
  backend/app/services/playlist_service.py \
  backend/app/api/v1/playlists.py
# Must show no HIGH or CRITICAL issues
```

#### Step 12: Update Documentation
```bash
# Update docs/api-design.md
# Add section for Playlist Management endpoints
# Document all 7 endpoints with request/response examples

# Verify changes
git diff docs/api-design.md
```

#### Step 13: Commit Code
```bash
git add backend/app/schemas/playlist.py
git add backend/app/services/playlist_service.py
git add backend/app/api/v1/playlists.py
git add backend/app/api/v1/__init__.py
git add backend/tests/unit/schemas/test_playlist.py
git add backend/tests/unit/services/test_playlist_service.py
git add backend/tests/integration/api/test_playlists.py
git add docs/api-design.md

git commit -m "Implement F050-Part2: Backend API & Services

- Add Pydantic schemas for playlists (request/response)
- Add PlaylistService with full CRUD operations
- Add 7 FastAPI endpoints for playlist management
- Add authorization checks (owner-only modifications)
- Add position reordering on episode removal
- Add 43+ tests with 90%+ coverage (8 schema + 20 service + 15 integration)
- Update API documentation

Endpoints:
- POST /api/v1/playlists - Create playlist
- GET /api/v1/playlists - List user playlists
- GET /api/v1/playlists/{id} - Get playlist details
- PATCH /api/v1/playlists/{id} - Update playlist
- DELETE /api/v1/playlists/{id} - Delete playlist
- POST /api/v1/playlists/{id}/episodes - Add episode
- DELETE /api/v1/playlists/{id}/episodes/{eid} - Remove episode

Test Coverage: 90%+
TDD: RED-GREEN-REFACTOR cycle followed"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for all I/O operations
- **Error handling**: Raise specific exceptions, catch at API layer
- **Logging**: Use structlog for all logging (service layer)
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: Google-style docstrings for all public functions

**Example**:
```python
async def create_playlist(
    self,
    user_id: int,
    data: PlaylistCreateRequest
) -> PlaylistResponse:
    """
    Create a new playlist for a user.

    Args:
        user_id: ID of the user creating the playlist
        data: Playlist creation data

    Returns:
        Created playlist with metadata

    Raises:
        DatabaseError: If database operation fails

    Example:
        >>> service = PlaylistService(db)
        >>> data = PlaylistCreateRequest(title="My Playlist", is_public=False)
        >>> playlist = await service.create_playlist(user_id=1, data=data)
        >>> print(playlist.playlist_id)
        123
    """
    # Implementation...
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Hardcode values that should be config
- Use string interpolation for SQL queries (use ORM)
- Skip authorization checks
- Create endpoints without documenting in `docs/api-design.md`
- Return different response schemas than documented
- Use HTTP methods incorrectly (e.g., GET for mutations)

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F050-Part2-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
- What was implemented (7 endpoints, service, schemas)
- Files created/modified (list all files)
- API endpoints added (with URLs and methods)
- Test coverage achieved (must be ≥ 90%)
- Any decisions made during implementation
- Any blockers or challenges encountered
- Deviations from design document (if any)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - `backend/app/schemas/playlist.py` - Request/response schemas
   - `backend/app/services/playlist_service.py` - Business logic
   - `backend/app/api/v1/playlists.py` - API router (7 endpoints)
   - `backend/app/api/v1/__init__.py` - Updated with router registration
   - `backend/tests/unit/schemas/test_playlist.py` - 8+ tests
   - `backend/tests/unit/services/test_playlist_service.py` - 20+ tests
   - `backend/tests/integration/api/test_playlists.py` - 15+ tests

2. **Documentation Updates**:
   - Updated `docs/api-design.md` (new Playlist Management section)

3. **Implementation Report**:
   - File: `docs/reports/F050-Part2-implementation-report.md`
   - Documents what was built and decisions made

4. **Verification Results**:
   - Test results: `pytest --cov` output showing ≥ 90%
   - Linting results: `ruff check` output (clean)
   - Type checking: `mypy` output (clean)
   - Security scan: `bandit` output (clean)

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (43+ tests, 100% pass rate)
✅ **Test coverage ≥ 90%** for schemas, service, router
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean)
✅ **All 7 endpoints working** (integration tests pass)
✅ **Authorization checks working** (403 for non-owners)
✅ **Position reordering working** (tests verify)
✅ **API documentation updated** (docs/api-design.md)
✅ **Implementation report complete**

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report
2. **Describe what you tried** to resolve it
3. **Ask specific questions** about the blocker
4. **Do not leave broken code** - ensure tests pass for what IS implemented
5. **Mark incomplete parts clearly** in the report

**Common Issues**:
- Integration tests fail: Check authentication fixtures, verify JWT token valid
- Service tests fail: Check mocks are configured correctly
- Authorization fails: Verify `get_current_user` dependency works
- Position reordering fails: Check UPDATE query logic, verify positions sequential

---

## Summary

**Your Task**: Implement F050-Part2 (Backend API & Services) following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Tests before code (TDD)
- ✅ 90%+ test coverage (43+ tests)
- ✅ 7 API endpoints
- ✅ Pydantic schemas with validation
- ✅ PlaylistService with business logic
- ✅ Authorization checks (owner-only modifications)
- ✅ API documentation
- ✅ Implementation report

**Deliverables**:
- 3 implementation files (schemas, service, router)
- 3 test files (43+ tests total)
- 1 documentation update (api-design.md)
- 1 implementation report

**Success = All tests pass + 90%+ coverage + All endpoints working + Authorization checks working + Docs updated**

Good luck! 🚀

---

**Prompt End**
