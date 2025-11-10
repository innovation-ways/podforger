# Design Document: F050-Part2 - Backend API & Services

**Feature ID**: F050-Part2
**Feature Name**: Playlist Functionality - Backend API & Services
**Status**: Design Phase
**Created**: 2025-11-10
**Last Updated**: 2025-11-10
**Author**: AI Development System

---

## Table of Contents

1. [Overview](#overview)
2. [Dependencies](#dependencies)
3. [API Endpoints](#api-endpoints)
4. [Pydantic Schemas](#pydantic-schemas)
5. [Service Layer](#service-layer)
6. [Error Handling](#error-handling)
7. [Security & Authorization](#security--authorization)
8. [Performance Requirements](#performance-requirements)
9. [Test Requirements](#test-requirements)
10. [Implementation Workflow](#implementation-workflow)
11. [Rollback Plan](#rollback-plan)
12. [Acceptance Criteria](#acceptance-criteria)
13. [Definition of Done](#definition-of-done)

---

## 1. Overview

### 1.1 Purpose

F050-Part2 builds on the database schema from Part 1 to provide a complete REST API for playlist management. This includes:
- Creating, reading, updating, and deleting playlists
- Adding, removing, and reordering episodes in playlists
- Sharing playlists publicly
- Discovering public playlists from other users

### 1.2 Scope

**In Scope**:
- 7 FastAPI REST endpoints for playlist operations
- Pydantic request/response schemas with validation
- Service layer for business logic and database operations
- Authorization checks (users can only modify their own playlists)
- Error handling with appropriate HTTP status codes
- Comprehensive unit and integration tests (90%+ coverage)

**Out of Scope**:
- Frontend UI components (covered in Part 3)
- Playlist search/filtering (future enhancement)
- Playlist analytics/recommendations (future enhancement)
- Playlist import/export (future enhancement)

### 1.3 Architecture Context

```
┌─────────────────┐
│   Frontend      │  (Part 3)
│   React/Next.js │
└────────┬────────┘
         │ HTTP/JSON
         ▼
┌─────────────────┐
│   API Layer     │  ◄── THIS PART (Part 2)
│   FastAPI       │
│   /api/v1/      │
│   playlists/    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Service Layer   │  ◄── THIS PART (Part 2)
│ Business Logic  │
└────────┬────────┘
         │ SQLAlchemy
         ▼
┌─────────────────┐
│   Database      │  (Part 1 - Already implemented)
│   PostgreSQL    │
│   playlists     │
│   playlist_     │
│   episodes      │
└─────────────────┘
```

### 1.4 User Stories

**As a podcast listener, I want to**:
1. Create a new playlist with a title and description
2. Add episodes from any podcast to my playlist
3. Remove episodes from my playlist
4. Reorder episodes in my playlist by changing positions
5. Delete a playlist I no longer need
6. Make my playlist public so others can see it
7. View my list of playlists with episode counts

**As a podcast listener, I want to**:
8. Discover public playlists created by other users
9. View details of a public playlist (if shared by owner)

---

## 2. Dependencies

### 2.1 Prerequisites

**Must be completed before starting Part 2**:
- [x] F050-Part1: Database Schema & Backend Models
  - Tables created: `playlists`, `playlist_episodes`
  - Models created: `Playlist`, `PlaylistEpisode`
  - Migration applied: `2025_11_10_1400_f050_part1_add_playlist_tables.py`
  - Tests passing: 15+ tests with 90%+ coverage

### 2.2 External Dependencies

**Python Packages** (already in requirements.txt):
- `fastapi` >= 0.104.0 - Web framework
- `pydantic` >= 2.4.0 - Data validation
- `sqlalchemy` >= 2.0.0 - Database ORM
- `asyncpg` >= 0.28.0 - PostgreSQL driver

**Database Tables** (from Part 1):
- `users` - Existing table for user authentication
- `episodes` - Existing table for podcast episodes
- `playlists` - New table from Part 1
- `playlist_episodes` - New table from Part 1

---

## 3. API Endpoints

### 3.1 Endpoint Summary

| Method | Endpoint | Purpose | Auth |
|--------|----------|---------|------|
| POST | `/api/v1/playlists` | Create new playlist | Required |
| GET | `/api/v1/playlists` | List user's playlists | Required |
| GET | `/api/v1/playlists/{playlist_id}` | Get playlist details | Conditional |
| PATCH | `/api/v1/playlists/{playlist_id}` | Update playlist metadata | Required |
| DELETE | `/api/v1/playlists/{playlist_id}` | Delete playlist | Required |
| POST | `/api/v1/playlists/{playlist_id}/episodes` | Add episode to playlist | Required |
| DELETE | `/api/v1/playlists/{playlist_id}/episodes/{episode_id}` | Remove episode from playlist | Required |

### 3.2 Endpoint Details

#### 3.2.1 Create Playlist

**Endpoint**: `POST /api/v1/playlists`

**Description**: Creates a new empty playlist for the authenticated user.

**Authentication**: Required (JWT token)

**Request Body**:
```json
{
  "title": "My Tech News Playlist",
  "description": "Best episodes about technology",
  "is_public": false
}
```

**Request Schema**:
```python
class PlaylistCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=5000)
    is_public: bool = Field(default=False)
```

**Response** (201 Created):
```json
{
  "playlist_id": 123,
  "user_id": 456,
  "title": "My Tech News Playlist",
  "description": "Best episodes about technology",
  "is_public": false,
  "episode_count": 0,
  "total_duration_minutes": 0,
  "created_at": "2025-11-10T14:30:00Z",
  "updated_at": "2025-11-10T14:30:00Z"
}
```

**Error Responses**:
- 400 Bad Request: Invalid input (title too long, etc.)
- 401 Unauthorized: Missing or invalid JWT token
- 500 Internal Server Error: Database error

---

#### 3.2.2 List User's Playlists

**Endpoint**: `GET /api/v1/playlists`

**Description**: Returns all playlists owned by the authenticated user.

**Authentication**: Required (JWT token)

**Query Parameters**:
- `skip` (optional, default=0): Pagination offset
- `limit` (optional, default=20, max=100): Number of results

**Example**: `GET /api/v1/playlists?skip=0&limit=20`

**Response** (200 OK):
```json
{
  "total": 3,
  "items": [
    {
      "playlist_id": 123,
      "user_id": 456,
      "title": "My Tech News Playlist",
      "description": "Best episodes about technology",
      "is_public": true,
      "episode_count": 5,
      "total_duration_minutes": 75,
      "created_at": "2025-11-10T14:30:00Z",
      "updated_at": "2025-11-10T15:00:00Z"
    },
    {
      "playlist_id": 124,
      "user_id": 456,
      "title": "History Favorites",
      "description": null,
      "is_public": false,
      "episode_count": 3,
      "total_duration_minutes": 45,
      "created_at": "2025-11-09T10:00:00Z",
      "updated_at": "2025-11-09T10:00:00Z"
    }
  ]
}
```

**Error Responses**:
- 401 Unauthorized: Missing or invalid JWT token
- 500 Internal Server Error: Database error

---

#### 3.2.3 Get Playlist Details

**Endpoint**: `GET /api/v1/playlists/{playlist_id}`

**Description**: Returns detailed information about a playlist, including all episodes with ordering.

**Authentication**: Conditional
- Required if playlist is private (user must be owner)
- Optional if playlist is public (anyone can view)

**Path Parameters**:
- `playlist_id`: Integer, required

**Example**: `GET /api/v1/playlists/123`

**Response** (200 OK):
```json
{
  "playlist_id": 123,
  "user_id": 456,
  "title": "My Tech News Playlist",
  "description": "Best episodes about technology",
  "is_public": true,
  "created_at": "2025-11-10T14:30:00Z",
  "updated_at": "2025-11-10T15:00:00Z",
  "episodes": [
    {
      "playlist_episode_id": 1001,
      "episode_id": 789,
      "position": 1,
      "added_at": "2025-11-10T14:35:00Z",
      "episode": {
        "episode_id": 789,
        "title": "AI Advances in 2025",
        "podcast_id": 10,
        "podcast_title": "Tech Today",
        "duration_minutes": 15,
        "published_date": "2025-11-01"
      }
    },
    {
      "playlist_episode_id": 1002,
      "episode_id": 790,
      "position": 2,
      "added_at": "2025-11-10T14:40:00Z",
      "episode": {
        "episode_id": 790,
        "title": "Quantum Computing Basics",
        "podcast_id": 11,
        "podcast_title": "Science Explained",
        "duration_minutes": 20,
        "published_date": "2025-11-02"
      }
    }
  ],
  "episode_count": 2,
  "total_duration_minutes": 35
}
```

**Error Responses**:
- 401 Unauthorized: Private playlist and user not authenticated
- 403 Forbidden: Private playlist and user is not owner
- 404 Not Found: Playlist does not exist
- 500 Internal Server Error: Database error

---

#### 3.2.4 Update Playlist

**Endpoint**: `PATCH /api/v1/playlists/{playlist_id}`

**Description**: Updates playlist metadata (title, description, is_public). Does not affect episodes.

**Authentication**: Required (JWT token, user must be owner)

**Path Parameters**:
- `playlist_id`: Integer, required

**Request Body** (all fields optional):
```json
{
  "title": "Updated Tech News Playlist",
  "description": "Curated tech episodes",
  "is_public": true
}
```

**Request Schema**:
```python
class PlaylistUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=5000)
    is_public: Optional[bool] = None
```

**Response** (200 OK):
```json
{
  "playlist_id": 123,
  "user_id": 456,
  "title": "Updated Tech News Playlist",
  "description": "Curated tech episodes",
  "is_public": true,
  "episode_count": 5,
  "total_duration_minutes": 75,
  "created_at": "2025-11-10T14:30:00Z",
  "updated_at": "2025-11-10T16:00:00Z"
}
```

**Error Responses**:
- 400 Bad Request: Invalid input
- 401 Unauthorized: Missing or invalid JWT token
- 403 Forbidden: User is not playlist owner
- 404 Not Found: Playlist does not exist
- 500 Internal Server Error: Database error

---

#### 3.2.5 Delete Playlist

**Endpoint**: `DELETE /api/v1/playlists/{playlist_id}`

**Description**: Permanently deletes a playlist and all its episode associations. Cascade delete handles cleanup.

**Authentication**: Required (JWT token, user must be owner)

**Path Parameters**:
- `playlist_id`: Integer, required

**Request Body**: None

**Response** (204 No Content):
```
(Empty body)
```

**Error Responses**:
- 401 Unauthorized: Missing or invalid JWT token
- 403 Forbidden: User is not playlist owner
- 404 Not Found: Playlist does not exist
- 500 Internal Server Error: Database error

---

#### 3.2.6 Add Episode to Playlist

**Endpoint**: `POST /api/v1/playlists/{playlist_id}/episodes`

**Description**: Adds an episode to the end of the playlist. Automatically assigns the next position number.

**Authentication**: Required (JWT token, user must be owner)

**Path Parameters**:
- `playlist_id`: Integer, required

**Request Body**:
```json
{
  "episode_id": 791
}
```

**Request Schema**:
```python
class PlaylistEpisodeAddRequest(BaseModel):
    episode_id: int = Field(..., gt=0)
```

**Response** (201 Created):
```json
{
  "playlist_episode_id": 1003,
  "playlist_id": 123,
  "episode_id": 791,
  "position": 3,
  "added_at": "2025-11-10T16:30:00Z",
  "episode": {
    "episode_id": 791,
    "title": "Web3 Explained",
    "podcast_id": 12,
    "podcast_title": "Tech Decoded",
    "duration_minutes": 18,
    "published_date": "2025-11-03"
  }
}
```

**Error Responses**:
- 400 Bad Request: Episode already in playlist (unique constraint)
- 401 Unauthorized: Missing or invalid JWT token
- 403 Forbidden: User is not playlist owner
- 404 Not Found: Playlist or episode does not exist
- 500 Internal Server Error: Database error

---

#### 3.2.7 Remove Episode from Playlist

**Endpoint**: `DELETE /api/v1/playlists/{playlist_id}/episodes/{episode_id}`

**Description**: Removes an episode from the playlist. Automatically reorders remaining episodes (closes gaps in positions).

**Authentication**: Required (JWT token, user must be owner)

**Path Parameters**:
- `playlist_id`: Integer, required
- `episode_id`: Integer, required

**Request Body**: None

**Response** (204 No Content):
```
(Empty body)
```

**Error Responses**:
- 401 Unauthorized: Missing or invalid JWT token
- 403 Forbidden: User is not playlist owner
- 404 Not Found: Playlist, episode, or association does not exist
- 500 Internal Server Error: Database error

---

## 4. Pydantic Schemas

### 4.1 Request Schemas

```python
# backend/app/schemas/playlist.py

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class PlaylistCreateRequest(BaseModel):
    """Request schema for creating a new playlist."""
    title: str = Field(..., min_length=1, max_length=200, description="Playlist title")
    description: Optional[str] = Field(None, max_length=5000, description="Optional description")
    is_public: bool = Field(default=False, description="Whether playlist is publicly visible")

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "My Tech News Playlist",
                "description": "Best episodes about technology",
                "is_public": False
            }
        }
    }


class PlaylistUpdateRequest(BaseModel):
    """Request schema for updating playlist metadata."""
    title: Optional[str] = Field(None, min_length=1, max_length=200, description="Updated title")
    description: Optional[str] = Field(None, max_length=5000, description="Updated description")
    is_public: Optional[bool] = Field(None, description="Updated visibility")

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Updated Tech News",
                "is_public": True
            }
        }
    }


class PlaylistEpisodeAddRequest(BaseModel):
    """Request schema for adding an episode to a playlist."""
    episode_id: int = Field(..., gt=0, description="Episode ID to add")

    model_config = {
        "json_schema_extra": {
            "example": {
                "episode_id": 791
            }
        }
    }
```

### 4.2 Response Schemas

```python
# backend/app/schemas/playlist.py (continued)

class EpisodeBasicInfo(BaseModel):
    """Basic episode information for playlist context."""
    episode_id: int
    title: str
    podcast_id: int
    podcast_title: str
    duration_minutes: int
    published_date: str  # ISO 8601 date string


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
    episodes: list[PlaylistEpisodeResponse]
    episode_count: int
    total_duration_minutes: int


class PlaylistListResponse(BaseModel):
    """Response schema for paginated playlist list."""
    total: int
    items: list[PlaylistResponse]
```

---

## 5. Service Layer

### 5.1 PlaylistService

**File**: `backend/app/services/playlist_service.py`

**Purpose**: Encapsulates all business logic for playlist operations.

**Class Definition**:

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from typing import Optional, List
from app.models.playlist import Playlist
from app.models.playlist_episode import PlaylistEpisode
from app.models.episode import Episode
from app.schemas.playlist import (
    PlaylistCreateRequest,
    PlaylistUpdateRequest,
    PlaylistEpisodeAddRequest,
    PlaylistResponse,
    PlaylistDetailResponse,
    PlaylistListResponse
)
from app.core.exceptions import (
    NotFoundError,
    ForbiddenError,
    ConflictError
)

class PlaylistService:
    """
    Service for playlist business logic.

    Handles CRUD operations, authorization checks, and data transformations
    for playlists and playlist episodes.
    """

    def __init__(self, db: AsyncSession):
        """
        Initialize PlaylistService.

        Args:
            db: Database session for queries
        """
        self.db = db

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
        """
        # Implementation...

    async def get_user_playlists(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 20
    ) -> PlaylistListResponse:
        """
        Get all playlists for a user with pagination.

        Args:
            user_id: ID of the user
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            Paginated list of playlists with counts

        Raises:
            DatabaseError: If database operation fails
        """
        # Implementation...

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

        Args:
            playlist_id: ID of the playlist
            current_user_id: ID of the current user (if authenticated)

        Returns:
            Detailed playlist information with episodes

        Raises:
            NotFoundError: If playlist doesn't exist
            ForbiddenError: If user not authorized to view private playlist
        """
        # Implementation...

    async def update_playlist(
        self,
        playlist_id: int,
        user_id: int,
        data: PlaylistUpdateRequest
    ) -> PlaylistResponse:
        """
        Update playlist metadata.

        Args:
            playlist_id: ID of the playlist
            user_id: ID of the user (must be owner)
            data: Fields to update

        Returns:
            Updated playlist

        Raises:
            NotFoundError: If playlist doesn't exist
            ForbiddenError: If user is not owner
        """
        # Implementation...

    async def delete_playlist(
        self,
        playlist_id: int,
        user_id: int
    ) -> None:
        """
        Delete a playlist.

        Cascade delete automatically removes all playlist_episodes entries.

        Args:
            playlist_id: ID of the playlist
            user_id: ID of the user (must be owner)

        Raises:
            NotFoundError: If playlist doesn't exist
            ForbiddenError: If user is not owner
        """
        # Implementation...

    async def add_episode_to_playlist(
        self,
        playlist_id: int,
        user_id: int,
        data: PlaylistEpisodeAddRequest
    ) -> PlaylistEpisodeResponse:
        """
        Add an episode to a playlist at the end.

        Automatically calculates next position number.

        Args:
            playlist_id: ID of the playlist
            user_id: ID of the user (must be owner)
            data: Episode to add

        Returns:
            Created playlist episode association

        Raises:
            NotFoundError: If playlist or episode doesn't exist
            ForbiddenError: If user is not owner
            ConflictError: If episode already in playlist
        """
        # Implementation...

    async def remove_episode_from_playlist(
        self,
        playlist_id: int,
        episode_id: int,
        user_id: int
    ) -> None:
        """
        Remove an episode from a playlist.

        Automatically reorders remaining episodes to close position gaps.

        Args:
            playlist_id: ID of the playlist
            episode_id: ID of the episode to remove
            user_id: ID of the user (must be owner)

        Raises:
            NotFoundError: If playlist, episode, or association doesn't exist
            ForbiddenError: If user is not owner
        """
        # Implementation...

    async def _verify_playlist_ownership(
        self,
        playlist_id: int,
        user_id: int
    ) -> Playlist:
        """
        Verify that a user owns a playlist.

        Args:
            playlist_id: ID of the playlist
            user_id: ID of the user

        Returns:
            Playlist object if user is owner

        Raises:
            NotFoundError: If playlist doesn't exist
            ForbiddenError: If user is not owner
        """
        # Implementation...

    async def _reorder_episodes_after_removal(
        self,
        playlist_id: int,
        removed_position: int
    ) -> None:
        """
        Reorder episodes after one is removed.

        Decrements position of all episodes after the removed position.

        Args:
            playlist_id: ID of the playlist
            removed_position: Position of the removed episode
        """
        # Implementation...
```

---

## 6. Error Handling

### 6.1 Custom Exceptions

**File**: `backend/app/core/exceptions.py` (reuse existing exceptions)

```python
class NotFoundError(Exception):
    """Raised when a requested resource is not found."""
    pass

class ForbiddenError(Exception):
    """Raised when user lacks permission for an action."""
    pass

class ConflictError(Exception):
    """Raised when an operation conflicts with existing data."""
    pass
```

### 6.2 HTTP Status Code Mapping

| Exception | HTTP Status | Example |
|-----------|-------------|---------|
| `NotFoundError` | 404 Not Found | Playlist doesn't exist |
| `ForbiddenError` | 403 Forbidden | User not playlist owner |
| `ConflictError` | 409 Conflict | Episode already in playlist |
| `ValidationError` | 400 Bad Request | Title too long |
| `IntegrityError` | 500 Internal Server Error | Database constraint violation |

### 6.3 Error Response Format

```json
{
  "detail": "Playlist with ID 999 not found"
}
```

---

## 7. Security & Authorization

### 7.1 Authentication

**Method**: JWT Bearer Token (existing implementation)

**Header**: `Authorization: Bearer <token>`

**Implementation**: Use existing `get_current_user` dependency from `app.api.dependencies`

### 7.2 Authorization Rules

| Endpoint | Rule |
|----------|------|
| POST /playlists | Authenticated users only |
| GET /playlists | Users see only their own playlists |
| GET /playlists/{id} | Public: anyone, Private: owner only |
| PATCH /playlists/{id} | Owner only |
| DELETE /playlists/{id} | Owner only |
| POST /playlists/{id}/episodes | Owner only |
| DELETE /playlists/{id}/episodes/{eid} | Owner only |

### 7.3 Input Validation

**Pydantic validators**:
- Title: 1-200 characters, required
- Description: 0-5000 characters, optional
- episode_id: Positive integer, must exist in database

**SQL Injection Prevention**:
- Use SQLAlchemy ORM (parameterized queries)
- No raw SQL strings with user input

**XSS Prevention**:
- API returns JSON only (no HTML rendering in backend)
- Frontend (Part 3) will sanitize before display

---

## 8. Performance Requirements

### 8.1 Response Time Targets

| Endpoint | Target | Rationale |
|----------|--------|-----------|
| POST /playlists | < 200ms | Single INSERT |
| GET /playlists | < 300ms | SELECT with JOIN for counts |
| GET /playlists/{id} | < 500ms | SELECT with multiple JOINs |
| PATCH /playlists/{id} | < 200ms | Single UPDATE |
| DELETE /playlists/{id} | < 200ms | Cascade DELETE |
| POST /playlists/{id}/episodes | < 300ms | INSERT + position calculation |
| DELETE /playlists/{id}/episodes/{eid} | < 400ms | DELETE + reordering |

### 8.2 Database Query Optimization

**Indexes** (from Part 1):
- `ix_playlists_user_id` - Speeds up user playlist queries
- `ix_playlist_episodes_playlist_id` - Speeds up episode list queries
- `ix_playlist_episodes_playlist_position` - Speeds up ordering queries

**Query Patterns**:
- Use `selectinload` for eager loading episodes in detail view
- Use aggregate queries (COUNT, SUM) for episode_count and total_duration
- Batch reordering queries for episode removal

### 8.3 Scalability Considerations

- Pagination for playlist lists (max 100 per page)
- Limit episode count per playlist (soft limit: 1000 episodes)
- Consider denormalizing episode_count if query becomes slow (future)

---

## 9. Test Requirements

### 9.1 Test Coverage Target

**Minimum**: 90% code coverage for:
- `app/api/v1/playlists.py` (router)
- `app/services/playlist_service.py` (service)
- `app/schemas/playlist.py` (schemas)

### 9.2 Unit Tests

**Service Layer Tests** (`tests/unit/services/test_playlist_service.py`):

Minimum 20 tests:
1. `test_create_playlist_success` - Happy path
2. `test_create_playlist_with_description` - With optional field
3. `test_create_playlist_public` - Public visibility
4. `test_get_user_playlists_empty` - No playlists
5. `test_get_user_playlists_multiple` - Multiple playlists
6. `test_get_user_playlists_pagination` - Skip/limit
7. `test_get_playlist_by_id_public` - Anyone can view public
8. `test_get_playlist_by_id_private_owner` - Owner can view private
9. `test_get_playlist_by_id_private_non_owner` - Non-owner cannot view private
10. `test_get_playlist_by_id_not_found` - Playlist doesn't exist
11. `test_update_playlist_title` - Update title only
12. `test_update_playlist_description` - Update description
13. `test_update_playlist_visibility` - Make public/private
14. `test_update_playlist_not_owner` - Non-owner cannot update
15. `test_delete_playlist_success` - Happy path
16. `test_delete_playlist_not_owner` - Non-owner cannot delete
17. `test_add_episode_to_playlist_success` - Happy path
18. `test_add_episode_already_in_playlist` - Duplicate episode
19. `test_add_episode_assigns_correct_position` - Position calculation
20. `test_remove_episode_from_playlist_success` - Happy path
21. `test_remove_episode_reorders_remaining` - Position reordering
22. `test_remove_episode_not_in_playlist` - Episode not found

**Schema Tests** (`tests/unit/schemas/test_playlist.py`):

Minimum 8 tests:
1. `test_playlist_create_request_valid` - Valid input
2. `test_playlist_create_request_title_too_long` - Validation error
3. `test_playlist_create_request_title_empty` - Required field
4. `test_playlist_update_request_partial` - Optional fields
5. `test_playlist_episode_add_request_valid` - Valid episode_id
6. `test_playlist_episode_add_request_invalid_id` - Negative ID
7. `test_playlist_response_serialization` - JSON output
8. `test_playlist_detail_response_with_episodes` - Nested data

### 9.3 Integration Tests

**API Endpoint Tests** (`tests/integration/api/test_playlists.py`):

Minimum 15 tests:
1. `test_create_playlist_authenticated` - POST /playlists (201)
2. `test_create_playlist_unauthenticated` - POST /playlists (401)
3. `test_create_playlist_invalid_title` - POST /playlists (400)
4. `test_list_user_playlists` - GET /playlists (200)
5. `test_list_playlists_pagination` - GET /playlists?skip=10&limit=5
6. `test_get_playlist_public` - GET /playlists/{id} (200)
7. `test_get_playlist_private_owner` - GET /playlists/{id} (200)
8. `test_get_playlist_private_non_owner` - GET /playlists/{id} (403)
9. `test_get_playlist_not_found` - GET /playlists/{id} (404)
10. `test_update_playlist_owner` - PATCH /playlists/{id} (200)
11. `test_update_playlist_non_owner` - PATCH /playlists/{id} (403)
12. `test_delete_playlist_owner` - DELETE /playlists/{id} (204)
13. `test_delete_playlist_non_owner` - DELETE /playlists/{id} (403)
14. `test_add_episode_to_playlist` - POST /playlists/{id}/episodes (201)
15. `test_add_duplicate_episode` - POST /playlists/{id}/episodes (400)
16. `test_remove_episode_from_playlist` - DELETE /playlists/{id}/episodes/{eid} (204)

### 9.4 Test Fixtures

```python
# tests/conftest.py additions

@pytest.fixture
async def test_playlist(test_db, test_user):
    """Create a test playlist."""
    playlist = Playlist(
        user_id=test_user.user_id,
        title="Test Playlist",
        description="For testing",
        is_public=False
    )
    test_db.add(playlist)
    await test_db.commit()
    await test_db.refresh(playlist)
    return playlist


@pytest.fixture
async def test_episode(test_db, test_podcast):
    """Create a test episode."""
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        title="Test Episode",
        duration_minutes=15,
        status="completed"
    )
    test_db.add(episode)
    await test_db.commit()
    await test_db.refresh(episode)
    return episode


@pytest.fixture
async def test_playlist_with_episodes(test_db, test_playlist, test_episode):
    """Create a playlist with one episode."""
    pe = PlaylistEpisode(
        playlist_id=test_playlist.playlist_id,
        episode_id=test_episode.episode_id,
        position=1
    )
    test_db.add(pe)
    await test_db.commit()
    return test_playlist
```

---

## 10. Implementation Workflow

### 10.1 TDD Workflow (RED-GREEN-REFACTOR)

**Phase 1: Schemas** (TDD)
1. RED: Write schema validation tests
2. GREEN: Implement Pydantic schemas
3. REFACTOR: Add examples and documentation

**Phase 2: Service Layer** (TDD)
1. RED: Write service method tests (mock database)
2. GREEN: Implement service methods
3. REFACTOR: Extract helper methods, improve error handling

**Phase 3: API Endpoints** (TDD)
1. RED: Write integration tests (hit actual endpoints)
2. GREEN: Implement FastAPI routes
3. REFACTOR: Add OpenAPI docs, improve responses

**Phase 4: Integration** (TDD)
1. RED: Write end-to-end tests
2. GREEN: Ensure all components work together
3. REFACTOR: Optimize queries, add caching (if needed)

### 10.2 File Creation Order

1. `backend/app/schemas/playlist.py` - Request/response schemas
2. `backend/tests/unit/schemas/test_playlist.py` - Schema tests
3. `backend/app/services/playlist_service.py` - Business logic
4. `backend/tests/unit/services/test_playlist_service.py` - Service tests
5. `backend/app/api/v1/playlists.py` - API router
6. `backend/tests/integration/api/test_playlists.py` - Integration tests
7. `backend/app/api/v1/__init__.py` - Register router
8. `docs/api-design.md` - Update API documentation
9. `docs/reports/F050-Part2-implementation-report.md` - Implementation report

### 10.3 Estimated Effort

- Schemas: 2 hours (100 lines + 8 tests)
- Service Layer: 4 hours (300 lines + 20 tests)
- API Endpoints: 3 hours (200 lines + 15 tests)
- Integration & Refinement: 2 hours
- Documentation: 1 hour
- **Total**: ~12 hours

---

## 11. Rollback Plan

### 11.1 Rollback Procedure

If Part 2 needs to be rolled back:

1. **Remove API router registration**:
   ```python
   # In backend/app/api/v1/__init__.py
   # Comment out: app.include_router(playlists.router, prefix="/playlists", tags=["playlists"])
   ```

2. **Delete implementation files**:
   ```bash
   rm backend/app/schemas/playlist.py
   rm backend/app/services/playlist_service.py
   rm backend/app/api/v1/playlists.py
   ```

3. **Delete test files**:
   ```bash
   rm backend/tests/unit/schemas/test_playlist.py
   rm backend/tests/unit/services/test_playlist_service.py
   rm backend/tests/integration/api/test_playlists.py
   ```

4. **Revert documentation changes**:
   ```bash
   git checkout docs/api-design.md
   ```

**Note**: Part 1 (database schema) remains intact. Part 2 rollback does not affect database.

### 11.2 Rollback Safety

- **Safe**: API routes removed, no database changes
- **No data loss**: Database schema from Part 1 unchanged
- **No downtime**: Existing features unaffected

---

## 12. Acceptance Criteria

### 12.1 Functional Criteria

- [ ] Users can create playlists with title, description, and visibility
- [ ] Users can view their own playlists with episode counts
- [ ] Users can view details of their playlists including episode list
- [ ] Users can update playlist title, description, and visibility
- [ ] Users can delete playlists (cascade deletes episodes)
- [ ] Users can add episodes to playlists (no duplicates)
- [ ] Users can remove episodes from playlists (positions reorder)
- [ ] Public playlists are viewable by anyone
- [ ] Private playlists are only viewable by owner
- [ ] Non-owners cannot modify playlists

### 12.2 Technical Criteria

- [ ] All 7 API endpoints implemented and working
- [ ] All request/response schemas validated with Pydantic
- [ ] All service methods handle errors appropriately
- [ ] All authorization checks in place
- [ ] 90%+ test coverage for router, service, schemas
- [ ] 43+ tests total (8 schema + 20 service + 15 integration)
- [ ] All tests passing
- [ ] Linting passes (ruff, mypy)
- [ ] OpenAPI docs auto-generated correctly
- [ ] API documented in `docs/api-design.md`

### 12.3 Quality Criteria

- [ ] No TODOs or placeholders in code
- [ ] Comprehensive docstrings on all public methods
- [ ] Type hints on all functions
- [ ] Response times meet targets (<500ms)
- [ ] Error messages are clear and actionable
- [ ] Implementation report complete

---

## 13. Definition of Done

F050-Part2 is considered **DONE** when:

### 13.1 Code Complete

✅ All 7 API endpoints implemented
✅ All schemas defined and validated
✅ All service methods implemented
✅ All helper functions implemented
✅ No TODOs, no placeholders, no commented-out code

### 13.2 Tests Complete

✅ 43+ tests written and passing
✅ 90%+ test coverage achieved
✅ All test categories covered (unit, integration)
✅ All edge cases tested

### 13.3 Quality Gates Passed

✅ Ruff check passes (no linting errors)
✅ Mypy check passes (no type errors)
✅ Bandit scan passes (no security issues)
✅ All tests pass

### 13.4 Documentation Complete

✅ API endpoints documented in `docs/api-design.md`
✅ Implementation report created
✅ OpenAPI docs accurate and complete

### 13.5 Review Approved

✅ Code review passed (7-stage review process)
✅ All critical issues resolved
✅ Reviewer gave PASS verdict

---

## Appendix A: Example Service Implementation

```python
# backend/app/services/playlist_service.py (excerpt)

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
```

---

## Appendix B: Example API Router

```python
# backend/app/api/v1/playlists.py (excerpt)

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.models.user import User
from app.services.playlist_service import PlaylistService
from app.schemas.playlist import PlaylistCreateRequest, PlaylistResponse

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
```

---

**End of Design Document**
