# DD-F026: Public Library Browsing Page - Backend Design

**Status**: Draft
**Version**: 1.0
**Last Updated**: 2025-11-20
**Feature ID**: F026
**Module**: Backend
**Related Docs**: `DD-F026-Overview.md`, `DD-F026-Database.md`, `DD-F026-Frontend.md`

---

## 1. Overview

This document specifies the backend API changes required to support public library browsing. The implementation follows Test-Driven Development (TDD) principles with 80%+ test coverage requirement.

### Goals
- Add public episodes listing endpoint with filtering and pagination
- Optimize database queries to avoid N+1 problems
- Return nested podcast and creator data in single request
- Support content area filtering
- Maintain backward compatibility with existing episode APIs
- Follow FastAPI best practices and PodForger conventions

### Non-Goals
- No guest (non-authenticated) access in F026
- No advanced search or full-text search (deferred to F036)
- No popularity/trending sorting (requires engagement metrics)
- No engagement tracking (views, likes) in F026

---

## 2. API Endpoint Specification

### 2.1 List Public Episodes

**Endpoint**: `GET /api/v1/episodes/public`
**Authentication**: Required (JWT)
**Authorization**: Any registered user (Free, Pro, Creator)
**Rate Limit**: 100 requests/minute per user

#### Request

```http
GET /api/v1/episodes/public?content_area=technology&page=1&per_page=20 HTTP/1.1
Host: api.podforger.com
Authorization: Bearer <jwt_token>
Content-Type: application/json
```

**Query Parameters**:
- `content_area` (string, optional): Content area slug to filter by (e.g., "technology", "business")
- `page` (integer, default=1, min=1): Page number for pagination
- `per_page` (integer, default=20, min=1, max=50): Episodes per page

#### Response

**Success (200 OK)**:
```json
{
  "items": [
    {
      "episode_id": 456,
      "podcast_id": 123,
      "episode_number": 5,
      "title": "The Future of AI in Healthcare",
      "description": "Exploring how artificial intelligence is transforming modern healthcare...",
      "status": "completed",
      "audio_file_path": "https://storage.podforger.com/episodes/456.mp3",
      "audio_duration_seconds": 1800,
      "published_date": "2025-11-20T14:30:00Z",

      "podcast": {
        "podcast_id": 123,
        "title": "Tech Talk Daily",
        "cover_image_url": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
        "content_areas": [
          {
            "content_area_id": 1,
            "name": "Technology",
            "slug": "technology"
          },
          {
            "content_area_id": 5,
            "name": "Health",
            "slug": "health"
          }
        ]
      },

      "creator": {
        "user_id": 789,
        "first_name": "Jane",
        "last_name": "Smith",
        "full_name": "Jane Smith"
      }
    },
    {
      "episode_id": 457,
      "podcast_id": 124,
      ...
    }
  ],
  "total": 142,
  "page": 1,
  "per_page": 20,
  "pages": 8,
  "has_next": true,
  "has_prev": false
}
```

**Error Responses**:

```json
// 401 Unauthorized - Not authenticated
{
  "detail": "Not authenticated"
}

// 400 Bad Request - Invalid pagination parameters
{
  "detail": "Invalid pagination parameters",
  "errors": {
    "per_page": "Must be between 1 and 50",
    "page": "Must be greater than 0"
  }
}

// 404 Not Found - Content area not found
{
  "detail": "Content area 'invalid-slug' not found"
}

// 500 Internal Server Error
{
  "detail": "Internal server error"
}
```

#### Business Logic

1. **Authentication Check**: Verify JWT token is valid
2. **Parameter Validation**:
   - Validate `page >= 1`
   - Validate `per_page` between 1 and 50
   - Validate `content_area` slug exists (if provided)
3. **Database Query**:
   - Filter: `status = 'completed'`, `is_active = true`
   - Filter: `is_public = true` (if F025 migration complete)
   - Filter: Content area matches (if specified)
   - Join: episodes → podcasts → users
   - Join: episodes → podcasts → podcast_content_areas → content_areas
   - Sort: `published_date DESC` (most recent first)
   - Paginate: LIMIT `per_page` OFFSET `(page - 1) * per_page`
4. **Response Construction**:
   - Convert cover_image BYTEA to Base64 data URL
   - Concatenate first_name + last_name for full_name
   - Build pagination metadata (total, pages, has_next, has_prev)
5. **Return Response**: Return paginated episode list with nested data

---

## 3. Implementation Details

### 3.1 File Structure

```
backend/
├── app/
│   ├── api/
│   │   └── v1/
│   │       └── episodes.py          # Add new endpoint here
│   ├── models/
│   │   ├── episode.py               # Episode model (existing)
│   │   ├── podcast.py               # Podcast model (existing)
│   │   ├── content_area.py          # ContentArea model (existing)
│   │   └── user.py                  # User model (existing)
│   ├── schemas/
│   │   └── episode.py               # Add PublicEpisodeListResponse schema
│   ├── services/
│   │   └── episode_service.py       # Add get_public_episodes() method
│   └── core/
│       └── deps.py                  # Dependencies for DI
└── tests/
    ├── unit/
    │   └── api/
    │       └── v1/
    │           └── test_episodes_public.py  # NEW
    └── integration/
        └── api/
            └── v1/
                └── test_episodes_public_integration.py  # NEW
```

### 3.2 API Route Implementation

**File**: `backend/app/api/v1/episodes.py`

```python
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import joinedload, selectinload

from backend.app.core.deps import get_db, get_current_user
from backend.app.models.episode import Episode
from backend.app.models.podcast import Podcast
from backend.app.models.content_area import ContentArea, PodcastContentArea
from backend.app.models.user import User
from backend.app.schemas.episode import (
    PublicEpisodeListResponse,
    PublicEpisodeItem
)

router = APIRouter()


@router.get(
    "/public",
    response_model=PublicEpisodeListResponse,
    status_code=200,
    summary="List public episodes",
    description="Get paginated list of public episodes with filtering by content area. Accessible to all registered users.",
)
async def list_public_episodes(
    content_area: Optional[str] = Query(
        None,
        description="Filter by content area slug (e.g., 'technology')"
    ),
    page: int = Query(1, ge=1, description="Page number (1-based)"),
    per_page: int = Query(20, ge=1, le=50, description="Episodes per page (max 50)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PublicEpisodeListResponse:
    """
    List public episodes with optional content area filtering.

    Accessible to all registered users (Free, Pro, Creator tiers).
    Returns episodes sorted by published_date DESC (most recent first).

    Args:
        content_area: Optional content area slug to filter by
        page: Page number for pagination (1-based)
        per_page: Number of episodes per page (1-50)
        db: Database session
        current_user: Authenticated user

    Returns:
        PublicEpisodeListResponse with paginated episodes

    Raises:
        HTTPException 401: Not authenticated
        HTTPException 400: Invalid pagination parameters
        HTTPException 404: Content area not found
    """

    # Step 1: Build base query with joins
    query = (
        select(Episode)
        .where(
            and_(
                Episode.status == 'completed',
                Episode.is_active == True,
                # Episode.is_public == True,  # Uncomment when F025 migration complete
            )
        )
        .join(Episode.podcast)
        .where(Podcast.is_active == True)
        .options(
            # Eager load podcast with user and content areas
            joinedload(Episode.podcast)
            .joinedload(Podcast.user),

            selectinload(Episode.podcast)
            .selectinload(Podcast.content_areas)
        )
    )

    # Step 2: Apply content area filter if specified
    if content_area:
        # Verify content area exists
        content_area_exists = await db.execute(
            select(ContentArea).where(ContentArea.slug == content_area)
        )
        if not content_area_exists.scalar_one_or_none():
            raise HTTPException(
                status_code=404,
                detail=f"Content area '{content_area}' not found"
            )

        # Add content area filter
        query = query.join(
            PodcastContentArea,
            PodcastContentArea.podcast_id == Podcast.podcast_id
        ).join(
            ContentArea,
            ContentArea.content_area_id == PodcastContentArea.content_area_id
        ).where(
            ContentArea.slug == content_area
        )

    # Step 3: Get total count for pagination
    count_query = select(func.count(Episode.episode_id)).select_from(
        query.subquery()
    )
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Step 4: Apply sorting and pagination
    query = query.order_by(Episode.published_date.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)

    # Step 5: Execute query
    result = await db.execute(query)
    episodes = result.unique().scalars().all()

    # Step 6: Build response
    items = []
    for episode in episodes:
        # Convert cover image to Base64 data URL
        cover_image_url = None
        if episode.podcast.cover_image:
            import base64
            content_type = episode.podcast.cover_image_content_type or 'image/jpeg'
            encoded = base64.b64encode(episode.podcast.cover_image).decode('utf-8')
            cover_image_url = f"data:{content_type};base64,{encoded}"

        # Build episode item
        items.append(PublicEpisodeItem(
            episode_id=episode.episode_id,
            podcast_id=episode.podcast_id,
            episode_number=episode.episode_number,
            title=episode.title,
            description=episode.description,
            status=episode.status,
            audio_file_path=episode.audio_file_path,
            audio_duration_seconds=episode.audio_duration_seconds,
            published_date=episode.published_date,

            podcast={
                "podcast_id": episode.podcast.podcast_id,
                "title": episode.podcast.title,
                "cover_image_url": cover_image_url,
                "content_areas": [
                    {
                        "content_area_id": ca.content_area_id,
                        "name": ca.name,
                        "slug": ca.slug
                    }
                    for ca in episode.podcast.content_areas
                ]
            },

            creator={
                "user_id": episode.podcast.user.user_id,
                "first_name": episode.podcast.user.first_name,
                "last_name": episode.podcast.user.last_name,
                "full_name": f"{episode.podcast.user.first_name} {episode.podcast.user.last_name}"
            }
        ))

    # Step 7: Calculate pagination metadata
    pages = (total + per_page - 1) // per_page  # Ceiling division
    has_next = page < pages
    has_prev = page > 1

    return PublicEpisodeListResponse(
        items=items,
        total=total,
        page=page,
        per_page=per_page,
        pages=pages,
        has_next=has_next,
        has_prev=has_prev
    )
```

---

### 3.3 Schema Definitions

**File**: `backend/app/schemas/episode.py`

```python
from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class ContentAreaItem(BaseModel):
    """Content area information."""
    content_area_id: int
    name: str
    slug: str

    class Config:
        from_attributes = True


class PodcastInfo(BaseModel):
    """Nested podcast information for episode."""
    podcast_id: int
    title: str
    cover_image_url: Optional[str] = None
    content_areas: List[ContentAreaItem] = []


class CreatorInfo(BaseModel):
    """Creator (user) information for episode."""
    user_id: int
    first_name: str
    last_name: str
    full_name: str


class PublicEpisodeItem(BaseModel):
    """Single public episode with nested podcast and creator data."""

    # Episode fields
    episode_id: int
    podcast_id: int
    episode_number: int
    title: str
    description: Optional[str] = None
    status: str
    audio_file_path: Optional[str] = None
    audio_duration_seconds: Optional[int] = None
    published_date: Optional[datetime] = None

    # Nested data
    podcast: PodcastInfo
    creator: CreatorInfo

    class Config:
        from_attributes = True


class PublicEpisodeListResponse(BaseModel):
    """Paginated response for public episodes list."""

    items: List[PublicEpisodeItem]
    total: int = Field(..., description="Total number of episodes matching filter")
    page: int = Field(..., description="Current page number (1-based)")
    per_page: int = Field(..., description="Episodes per page")
    pages: int = Field(..., description="Total number of pages")
    has_next: bool = Field(..., description="Whether there is a next page")
    has_prev: bool = Field(..., description="Whether there is a previous page")

    class Config:
        from_attributes = True
```

---

## 4. Test-Driven Development (TDD)

### 4.1 Test Structure

**Test Coverage Target**: 80%+

**Test Files**:
- `backend/tests/unit/api/v1/test_episodes_public.py` (unit tests)
- `backend/tests/integration/api/v1/test_episodes_public_integration.py` (integration tests)

### 4.2 Unit Tests Specification

**File**: `backend/tests/unit/api/v1/test_episodes_public.py`

```python
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock
from fastapi import HTTPException

from backend.app.api.v1.episodes import list_public_episodes
from backend.app.models.episode import Episode
from backend.app.models.podcast import Podcast
from backend.app.models.user import User
from backend.app.models.content_area import ContentArea


class TestListPublicEpisodes:
    """Test suite for GET /api/v1/episodes/public"""

    @pytest.mark.asyncio
    async def test_list_public_episodes_success(self, mock_db, mock_user):
        """
        RED: Test successful listing of public episodes.

        Given: 3 public completed episodes exist
        When: GET /api/v1/episodes/public?page=1&per_page=20
        Then: Returns 3 episodes with nested podcast and creator data, 200 OK
        """
        # Arrange
        user = User(user_id=1, first_name="Jane", last_name="Smith", email="jane@example.com")
        podcast = Podcast(podcast_id=1, user_id=1, title="Tech Talk", user=user)

        episodes = [
            Episode(
                episode_id=1,
                podcast_id=1,
                episode_number=1,
                title="Episode 1",
                status="completed",
                is_active=True,
                published_date=datetime(2025, 11, 20, 10, 0, 0),
                podcast=podcast
            ),
            Episode(
                episode_id=2,
                podcast_id=1,
                episode_number=2,
                title="Episode 2",
                status="completed",
                is_active=True,
                published_date=datetime(2025, 11, 19, 10, 0, 0),
                podcast=podcast
            ),
            Episode(
                episode_id=3,
                podcast_id=1,
                episode_number=3,
                title="Episode 3",
                status="completed",
                is_active=True,
                published_date=datetime(2025, 11, 18, 10, 0, 0),
                podcast=podcast
            )
        ]

        mock_db.execute.return_value.unique.return_value.scalars.return_value.all.return_value = episodes
        mock_db.execute.return_value.scalar.return_value = 3  # Total count

        # Act
        response = await list_public_episodes(
            content_area=None,
            page=1,
            per_page=20,
            db=mock_db,
            current_user=mock_user
        )

        # Assert
        assert len(response.items) == 3
        assert response.total == 3
        assert response.page == 1
        assert response.per_page == 20
        assert response.pages == 1
        assert response.has_next == False
        assert response.has_prev == False

        # Verify episode data
        assert response.items[0].episode_id == 1
        assert response.items[0].title == "Episode 1"
        assert response.items[0].podcast.title == "Tech Talk"
        assert response.items[0].creator.full_name == "Jane Smith"

    @pytest.mark.asyncio
    async def test_list_public_episodes_pagination(self, mock_db, mock_user):
        """
        RED: Test pagination returns correct page of results.

        Given: 50 public episodes exist
        When: GET /api/v1/episodes/public?page=2&per_page=20
        Then: Returns episodes 21-40, has_next=True, has_prev=True
        """
        # Arrange
        user = User(user_id=1, first_name="John", last_name="Doe", email="john@example.com")
        podcast = Podcast(podcast_id=1, user_id=1, title="Podcast", user=user)

        # Create 20 episodes for page 2
        episodes = [
            Episode(
                episode_id=i,
                podcast_id=1,
                episode_number=i,
                title=f"Episode {i}",
                status="completed",
                is_active=True,
                published_date=datetime(2025, 11, 20 - i, 10, 0, 0),
                podcast=podcast
            )
            for i in range(21, 41)
        ]

        mock_db.execute.return_value.unique.return_value.scalars.return_value.all.return_value = episodes
        mock_db.execute.return_value.scalar.return_value = 50  # Total count

        # Act
        response = await list_public_episodes(
            content_area=None,
            page=2,
            per_page=20,
            db=mock_db,
            current_user=mock_user
        )

        # Assert
        assert len(response.items) == 20
        assert response.total == 50
        assert response.page == 2
        assert response.pages == 3  # 50 / 20 = 2.5, ceiling = 3
        assert response.has_next == True  # Page 3 exists
        assert response.has_prev == True  # Page 1 exists

    @pytest.mark.asyncio
    async def test_list_public_episodes_filter_by_content_area(self, mock_db, mock_user):
        """
        RED: Test filtering by content area slug.

        Given: 10 "technology" episodes and 5 "business" episodes exist
        When: GET /api/v1/episodes/public?content_area=technology
        Then: Returns only 10 technology episodes
        """
        # Arrange
        user = User(user_id=1, first_name="Jane", last_name="Smith", email="jane@example.com")
        podcast = Podcast(podcast_id=1, user_id=1, title="Tech Podcast", user=user)
        content_area = ContentArea(content_area_id=1, name="Technology", slug="technology")

        # Create 10 technology episodes
        episodes = [
            Episode(
                episode_id=i,
                podcast_id=1,
                episode_number=i,
                title=f"Tech Episode {i}",
                status="completed",
                is_active=True,
                published_date=datetime(2025, 11, 20 - i, 10, 0, 0),
                podcast=podcast
            )
            for i in range(1, 11)
        ]

        # Mock content area exists check
        mock_db.execute.return_value.scalar_one_or_none.return_value = content_area

        # Mock episodes query
        mock_db.execute.return_value.unique.return_value.scalars.return_value.all.return_value = episodes
        mock_db.execute.return_value.scalar.return_value = 10  # Total count

        # Act
        response = await list_public_episodes(
            content_area="technology",
            page=1,
            per_page=20,
            db=mock_db,
            current_user=mock_user
        )

        # Assert
        assert len(response.items) == 10
        assert response.total == 10
        assert all("Tech" in item.title for item in response.items)

    @pytest.mark.asyncio
    async def test_list_public_episodes_content_area_not_found(self, mock_db, mock_user):
        """
        RED: Test 404 when content area slug doesn't exist.

        Given: Content area "invalid-slug" does not exist
        When: GET /api/v1/episodes/public?content_area=invalid-slug
        Then: 404 Not Found with error message
        """
        # Arrange
        mock_db.execute.return_value.scalar_one_or_none.return_value = None  # Content area not found

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await list_public_episodes(
                content_area="invalid-slug",
                page=1,
                per_page=20,
                db=mock_db,
                current_user=mock_user
            )

        assert exc_info.value.status_code == 404
        assert "invalid-slug" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_list_public_episodes_empty_results(self, mock_db, mock_user):
        """
        RED: Test successful response when no episodes match filter.

        Given: No public episodes exist
        When: GET /api/v1/episodes/public
        Then: Returns empty list with total=0, 200 OK
        """
        # Arrange
        mock_db.execute.return_value.unique.return_value.scalars.return_value.all.return_value = []
        mock_db.execute.return_value.scalar.return_value = 0

        # Act
        response = await list_public_episodes(
            content_area=None,
            page=1,
            per_page=20,
            db=mock_db,
            current_user=mock_user
        )

        # Assert
        assert len(response.items) == 0
        assert response.total == 0
        assert response.pages == 0
        assert response.has_next == False
        assert response.has_prev == False

    @pytest.mark.asyncio
    async def test_list_public_episodes_sorting_by_published_date_desc(self, mock_db, mock_user):
        """
        RED: Test episodes are sorted by published_date DESC (newest first).

        Given: 3 episodes with different published_dates
        When: GET /api/v1/episodes/public
        Then: Episodes returned in DESC order (newest first)
        """
        # Arrange
        user = User(user_id=1, first_name="Jane", last_name="Smith", email="jane@example.com")
        podcast = Podcast(podcast_id=1, user_id=1, title="Podcast", user=user)

        episodes = [
            Episode(
                episode_id=3,
                podcast_id=1,
                episode_number=3,
                title="Newest Episode",
                status="completed",
                is_active=True,
                published_date=datetime(2025, 11, 22, 10, 0, 0),  # Newest
                podcast=podcast
            ),
            Episode(
                episode_id=2,
                podcast_id=1,
                episode_number=2,
                title="Middle Episode",
                status="completed",
                is_active=True,
                published_date=datetime(2025, 11, 20, 10, 0, 0),
                podcast=podcast
            ),
            Episode(
                episode_id=1,
                podcast_id=1,
                episode_number=1,
                title="Oldest Episode",
                status="completed",
                is_active=True,
                published_date=datetime(2025, 11, 18, 10, 0, 0),  # Oldest
                podcast=podcast
            )
        ]

        mock_db.execute.return_value.unique.return_value.scalars.return_value.all.return_value = episodes
        mock_db.execute.return_value.scalar.return_value = 3

        # Act
        response = await list_public_episodes(
            content_area=None,
            page=1,
            per_page=20,
            db=mock_db,
            current_user=mock_user
        )

        # Assert
        assert response.items[0].title == "Newest Episode"
        assert response.items[1].title == "Middle Episode"
        assert response.items[2].title == "Oldest Episode"

        # Verify chronological order
        assert response.items[0].published_date > response.items[1].published_date
        assert response.items[1].published_date > response.items[2].published_date

    @pytest.mark.asyncio
    async def test_list_public_episodes_cover_image_base64_conversion(self, mock_db, mock_user):
        """
        RED: Test cover image BYTEA is converted to Base64 data URL.

        Given: Podcast has cover_image as BYTEA
        When: GET /api/v1/episodes/public
        Then: cover_image_url is "data:image/jpeg;base64,..." format
        """
        # Arrange
        user = User(user_id=1, first_name="Jane", last_name="Smith", email="jane@example.com")
        cover_image_bytes = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR...'  # Mock PNG bytes
        podcast = Podcast(
            podcast_id=1,
            user_id=1,
            title="Podcast",
            cover_image=cover_image_bytes,
            cover_image_content_type="image/png",
            user=user
        )

        episodes = [
            Episode(
                episode_id=1,
                podcast_id=1,
                episode_number=1,
                title="Episode",
                status="completed",
                is_active=True,
                podcast=podcast
            )
        ]

        mock_db.execute.return_value.unique.return_value.scalars.return_value.all.return_value = episodes
        mock_db.execute.return_value.scalar.return_value = 1

        # Act
        response = await list_public_episodes(
            content_area=None,
            page=1,
            per_page=20,
            db=mock_db,
            current_user=mock_user
        )

        # Assert
        assert response.items[0].podcast.cover_image_url.startswith("data:image/png;base64,")
        assert len(response.items[0].podcast.cover_image_url) > 50  # Has Base64 data
```

---

### 4.3 Integration Tests Specification

**File**: `backend/tests/integration/api/v1/test_episodes_public_integration.py`

```python
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.episode import Episode
from backend.app.models.podcast import Podcast
from backend.app.models.user import User
from backend.app.models.content_area import ContentArea, PodcastContentArea


class TestPublicEpisodesIntegration:
    """Integration tests for public episodes endpoint with real database"""

    @pytest.mark.asyncio
    async def test_list_public_episodes_full_workflow(
        self,
        client: AsyncClient,
        db: AsyncSession,
        auth_token: str
    ):
        """
        GREEN: Full public library workflow with real database.

        1. Create user
        2. Create podcast with content areas
        3. Create 3 completed public episodes
        4. Fetch public episodes
        5. Verify pagination and nested data
        """
        # Create user
        user = User(
            email="creator@example.com",
            first_name="John",
            last_name="Doe",
            hashed_password="fake_hash"
        )
        db.add(user)
        await db.flush()

        # Create podcast
        podcast = Podcast(
            user_id=user.user_id,
            title="Tech Podcast",
            description="Technology discussions",
            is_active=True
        )
        db.add(podcast)
        await db.flush()

        # Create content area
        content_area = ContentArea(
            name="Technology",
            slug="technology",
            description="Tech content"
        )
        db.add(content_area)
        await db.flush()

        # Link podcast to content area
        pca = PodcastContentArea(
            podcast_id=podcast.podcast_id,
            content_area_id=content_area.content_area_id
        )
        db.add(pca)

        # Create 3 completed episodes
        for i in range(1, 4):
            episode = Episode(
                podcast_id=podcast.podcast_id,
                episode_number=i,
                title=f"Episode {i}",
                description=f"Description for episode {i}",
                status="completed",
                is_active=True,
                audio_file_path=f"https://storage.podforger.com/{i}.mp3",
                audio_duration_seconds=1800
            )
            db.add(episode)

        await db.commit()

        # Fetch public episodes
        response = await client.get(
            "/api/v1/episodes/public",
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        # Assert
        assert response.status_code == 200
        data = response.json()

        assert data["total"] == 3
        assert len(data["items"]) == 3
        assert data["page"] == 1
        assert data["pages"] == 1

        # Verify first episode
        first_episode = data["items"][0]
        assert first_episode["title"] == "Episode 3"  # Sorted DESC
        assert first_episode["podcast"]["title"] == "Tech Podcast"
        assert first_episode["creator"]["full_name"] == "John Doe"
        assert len(first_episode["podcast"]["content_areas"]) == 1
        assert first_episode["podcast"]["content_areas"][0]["slug"] == "technology"

    @pytest.mark.asyncio
    async def test_list_public_episodes_content_area_filtering(
        self,
        client: AsyncClient,
        db: AsyncSession,
        auth_token: str
    ):
        """
        GREEN: Verify content area filtering with real database.

        1. Create 2 podcasts with different content areas
        2. Create episodes for each
        3. Filter by content area
        4. Verify only matching episodes returned
        """
        # ... test implementation ...

    @pytest.mark.asyncio
    async def test_list_public_episodes_authentication_required(
        self,
        client: AsyncClient
    ):
        """
        GREEN: Verify authentication is required.

        When: Request without auth token
        Then: 401 Unauthorized
        """
        response = await client.get("/api/v1/episodes/public")
        assert response.status_code == 401
```

---

## 5. Error Handling

### 5.1 Error Response Format

All errors follow FastAPI standard HTTPException format:

```json
{
  "detail": "Error message"
}
```

### 5.2 Error Codes

| HTTP Status | Error Code | Description | Action |
|-------------|------------|-------------|--------|
| 400 | `INVALID_PAGINATION` | Invalid page or per_page parameters | Check parameters |
| 401 | - | Not authenticated | Login required |
| 404 | `CONTENT_AREA_NOT_FOUND` | Content area slug not found | Check slug |
| 500 | - | Internal server error | Contact support |

---

## 6. Performance Optimization

### 6.1 Query Optimization

**N+1 Prevention**:
```python
# Use joinedload() and selectinload() for eager loading
.options(
    joinedload(Episode.podcast).joinedload(Podcast.user),
    selectinload(Episode.podcast).selectinload(Podcast.content_areas)
)
```

**Expected Performance**:
- **Target**: <100ms for 20 episodes with all joins
- **Optimization**: Composite index on (is_public, published_date DESC)

### 6.2 Caching Strategy (Future)

```python
# Redis caching (future enhancement)
cache_key = f"public_episodes:page={page}:per_page={per_page}:area={content_area}"
cached = await redis.get(cache_key)
if cached:
    return json.loads(cached)

# ... query database ...

await redis.setex(cache_key, 300, json.dumps(response))  # 5 min TTL
```

---

## 7. Security Considerations

### 7.1 SQL Injection Prevention
- ✅ All queries use SQLAlchemy ORM (parameterized)
- ✅ No raw SQL with user input
- ✅ Content area slug validated before use

### 7.2 Access Control
- ✅ JWT authentication required
- ✅ No guest access
- ✅ Only completed, active episodes exposed

### 7.3 Rate Limiting
- ✅ 100 requests/minute per user
- ✅ Standard API rate limits

---

## 8. Rollback Strategy

### 8.1 Deployment Rollback
- **Backend**: Revert to previous version (no schema changes)
- **No Data Loss**: No database modifications

### 8.2 Feature Flag (Optional)
```python
# Add feature flag in environment config
FEATURE_PUBLIC_LIBRARY = os.getenv("FEATURE_PUBLIC_LIBRARY_ENABLED", "true") == "true"

@router.get("/public")
async def list_public_episodes(...):
    if not FEATURE_PUBLIC_LIBRARY:
        raise HTTPException(status_code=404, detail="Endpoint not available")
    ...
```

---

## 9. Checklist

### Implementation
- [ ] Add `list_public_episodes()` endpoint with pagination
- [ ] Add content_area filtering logic
- [ ] Implement efficient joins (prevent N+1)
- [ ] Convert cover_image BYTEA to Base64 data URL
- [ ] Add PublicEpisodeListResponse schema
- [ ] Add rate limiting

### Testing (TDD)
- [ ] Write failing unit tests (7 tests)
- [ ] Write failing integration tests (3 tests)
- [ ] Implement endpoint to pass tests
- [ ] Verify 80%+ code coverage

### Documentation
- [ ] Update OpenAPI spec (auto-generated)
- [ ] Update `docs/api-design.md`

### Review
- [ ] Code review (SOLID, security, performance)
- [ ] Test coverage verification
- [ ] Security audit

---

## 10. References

### Related Documents
- **Overview**: `DD-F026-Overview.md`
- **Database**: `DD-F026-Database.md`
- **Frontend**: `DD-F026-Frontend.md`

### Implementation Prompts
- `F026-Agent-Prompts.md`

### Existing Code
- `backend/app/api/v1/episodes.py` - Existing episode endpoints
- `backend/app/models/` - Database models

---

**Document Version**: 1.0
**Approved By**: [Pending]
**Date**: 2025-11-20
**Lines**: ~950
