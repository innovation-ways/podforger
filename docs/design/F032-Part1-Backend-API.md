# F032-Part1: Episode Bookmarking/Favorites - Backend API

**Feature ID**: F032-Part1
**Feature Name**: Episode Bookmarking/Favorites - Backend API
**Part**: 1 of 2 (Database Schema & Backend API)
**Priority**: HIGH
**Effort**: Small (1-2 days)
**Status**: Design Complete - Ready for Implementation
**Created**: 2025-11-10
**Dependencies**: None (foundational)

---

## Table of Contents

1. [Overview](#overview)
2. [Objectives](#objectives)
3. [Database Schema](#database-schema)
4. [SQLAlchemy Models](#sqlalchemy-models)
5. [Pydantic Schemas](#pydantic-schemas)
6. [Service Layer](#service-layer)
7. [API Endpoints](#api-endpoints)
8. [Security & Authorization](#security--authorization)
9. [Error Handling](#error-handling)
10. [Test Requirements](#test-requirements)
11. [Success Criteria](#success-criteria)
12. [Implementation Checklist](#implementation-checklist)

---

## Overview

### Feature Description

Allow users to bookmark/favorite episodes for easy access later, creating a personal collection of episodes they want to revisit or recommend. Part 1 focuses on the complete backend implementation including database schema, API endpoints, and business logic.

### Scope

**In Scope (Part 1)**:
- Database migration for `episode_bookmarks` table
- SQLAlchemy model (`EpisodeBookmark`)
- Pydantic schemas for request/response
- Backend service layer (`BookmarkService`)
- 4 REST API endpoints (add, remove, list, check)
- Authorization and validation
- Unit tests (85%+ coverage)
- Integration tests (API validation)

**Out of Scope (Part 1)**:
- Frontend UI components (Part 2)
- Bookmark count display (Part 2)
- Optimistic UI (Part 2)
- E2E tests (Part 2)

### User Value

Users can curate their own collection of favorite episodes without subscribing to entire podcasts. Backend API provides the foundation for all bookmark operations.

---

## Objectives

### Primary Objectives

1. **Data Integrity**: Ensure users can reliably bookmark episodes without duplicates
2. **Performance**: Fast bookmark operations (<100ms p95)
3. **Security**: Prevent unauthorized access to other users' bookmarks
4. **Scalability**: Support thousands of bookmarks per user efficiently

### Non-Functional Requirements

- **Response Time**: <100ms p95 for add/remove operations
- **Availability**: 99.9% uptime
- **Test Coverage**: 85%+ for new code
- **Security**: Authorization checks on all endpoints
- **Observability**: Structured logging for all operations

---

## Database Schema

### New Table: `episode_bookmarks`

```sql
CREATE TABLE episode_bookmarks (
    bookmark_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    episode_id INTEGER NOT NULL,
    bookmarked_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Constraints
    CONSTRAINT uq_episode_bookmarks_user_episode UNIQUE(user_id, episode_id),
    CONSTRAINT fk_episode_bookmarks_user FOREIGN KEY (user_id)
        REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_episode_bookmarks_episode FOREIGN KEY (episode_id)
        REFERENCES episodes(episode_id) ON DELETE CASCADE
);

-- Indexes
CREATE INDEX idx_episode_bookmarks_user_time
    ON episode_bookmarks(user_id, bookmarked_at DESC);

CREATE INDEX idx_episode_bookmarks_episode
    ON episode_bookmarks(episode_id);

-- Comments
COMMENT ON TABLE episode_bookmarks IS 'User bookmarks/favorites for episodes';
COMMENT ON COLUMN episode_bookmarks.bookmark_id IS 'Primary key';
COMMENT ON COLUMN episode_bookmarks.user_id IS 'User who bookmarked the episode';
COMMENT ON COLUMN episode_bookmarks.episode_id IS 'Episode that was bookmarked';
COMMENT ON COLUMN episode_bookmarks.bookmarked_at IS 'When the bookmark was created';
COMMENT ON COLUMN episode_bookmarks.created_at IS 'Record creation timestamp';
```

### Schema Design Rationale

1. **UNIQUE Constraint**: `(user_id, episode_id)` prevents duplicate bookmarks
2. **ON DELETE CASCADE**: Auto-remove bookmarks when user or episode deleted
3. **Index on (user_id, bookmarked_at DESC)**: Optimizes "list user bookmarks" query
4. **Index on episode_id**: Optimizes "check if episode is bookmarked" query
5. **TIMESTAMP WITH TIME ZONE**: Proper timezone support for global users

### Migration File

**File**: `backend/alembic/versions/YYYY_MM_DD_HHMM_f032_part1_episode_bookmarks.py`

```python
"""F032-Part1: Add episode_bookmarks table

Revision ID: f032_part1_bookmarks
Revises: <previous_revision>
Create Date: 2025-11-10

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'f032_part1_bookmarks'
down_revision = '<previous_revision>'  # Update with actual
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add episode_bookmarks table for F032-Part1"""

    # Create episode_bookmarks table
    op.create_table(
        'episode_bookmarks',
        sa.Column('bookmark_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('episode_id', sa.Integer(), nullable=False),
        sa.Column('bookmarked_at', sa.TIMESTAMP(timezone=True),
                  server_default=sa.text('now()'), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True),
                  server_default=sa.text('now()'), nullable=False),

        sa.PrimaryKeyConstraint('bookmark_id', name='pk_episode_bookmarks'),
        sa.UniqueConstraint('user_id', 'episode_id',
                           name='uq_episode_bookmarks_user_episode'),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'],
                               name='fk_episode_bookmarks_user',
                               ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['episode_id'], ['episodes.episode_id'],
                               name='fk_episode_bookmarks_episode',
                               ondelete='CASCADE'),
    )

    # Create indexes
    op.create_index(
        'idx_episode_bookmarks_user_time',
        'episode_bookmarks',
        ['user_id', sa.text('bookmarked_at DESC')],
    )

    op.create_index(
        'idx_episode_bookmarks_episode',
        'episode_bookmarks',
        ['episode_id'],
    )

    # Add comments
    op.execute("""
        COMMENT ON TABLE episode_bookmarks IS
        'User bookmarks/favorites for episodes (F032-Part1)'
    """)


def downgrade() -> None:
    """Remove episode_bookmarks table"""

    op.drop_index('idx_episode_bookmarks_episode', table_name='episode_bookmarks')
    op.drop_index('idx_episode_bookmarks_user_time', table_name='episode_bookmarks')
    op.drop_table('episode_bookmarks')
```

---

## SQLAlchemy Models

### File: `backend/app/models/episode_bookmark.py`

```python
"""
Episode Bookmark Model (F032-Part1)

SQLAlchemy model for episode bookmarks/favorites.
"""
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Column,
    Integer,
    ForeignKey,
    TIMESTAMP,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.episode import Episode


class EpisodeBookmark(Base):
    """
    User bookmarks/favorites for episodes.

    Attributes:
        bookmark_id: Primary key
        user_id: Foreign key to users table
        episode_id: Foreign key to episodes table
        bookmarked_at: When the bookmark was created
        created_at: Record creation timestamp
        user: Relationship to User model
        episode: Relationship to Episode model
    """

    __tablename__ = "episode_bookmarks"

    # Columns
    bookmark_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"),
                     nullable=False)
    episode_id = Column(Integer, ForeignKey("episodes.episode_id", ondelete="CASCADE"),
                       nullable=False)
    bookmarked_at = Column(TIMESTAMP(timezone=True),
                          server_default=func.now(),
                          nullable=False)
    created_at = Column(TIMESTAMP(timezone=True),
                       server_default=func.now(),
                       nullable=False)

    # Relationships
    user = relationship("User", back_populates="bookmarks")
    episode = relationship("Episode", back_populates="bookmarks")

    # Constraints
    __table_args__ = (
        UniqueConstraint('user_id', 'episode_id',
                        name='uq_episode_bookmarks_user_episode'),
        Index('idx_episode_bookmarks_user_time', 'user_id',
              'bookmarked_at', postgresql_using='btree'),
        Index('idx_episode_bookmarks_episode', 'episode_id'),
        {'comment': 'User bookmarks/favorites for episodes (F032-Part1)'}
    )

    def __repr__(self) -> str:
        return (
            f"<EpisodeBookmark(id={self.bookmark_id}, "
            f"user_id={self.user_id}, episode_id={self.episode_id}, "
            f"bookmarked_at={self.bookmarked_at})>"
        )
```

### Model Updates

**File: `backend/app/models/user.py`** (ADD relationship):
```python
# Add to User model
bookmarks = relationship("EpisodeBookmark", back_populates="user",
                        cascade="all, delete-orphan")
```

**File: `backend/app/models/episode.py`** (ADD relationship):
```python
# Add to Episode model
bookmarks = relationship("EpisodeBookmark", back_populates="episode",
                        cascade="all, delete-orphan")
```

---

## Pydantic Schemas

### File: `backend/app/schemas/bookmark.py`

```python
"""
Bookmark Schemas (F032-Part1)

Pydantic schemas for bookmark request/response validation.
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


# Request Schemas

class BookmarkCreateRequest(BaseModel):
    """Request schema for creating a bookmark"""

    episode_id: int = Field(
        ...,
        description="Episode ID to bookmark",
        gt=0,
        example=123
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "episode_id": 123
            }
        }
    )


# Response Schemas

class BookmarkResponse(BaseModel):
    """Response schema for a single bookmark"""

    bookmark_id: int = Field(
        ...,
        description="Bookmark ID",
        alias="bookmarkId"
    )
    user_id: int = Field(
        ...,
        description="User ID",
        alias="userId"
    )
    episode_id: int = Field(
        ...,
        description="Episode ID",
        alias="episodeId"
    )
    bookmarked_at: datetime = Field(
        ...,
        description="When the bookmark was created",
        alias="bookmarkedAt"
    )

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "bookmarkId": 456,
                "userId": 123,
                "episodeId": 789,
                "bookmarkedAt": "2025-11-10T14:30:00Z"
            }
        }
    )


class BookmarkWithEpisodeResponse(BaseModel):
    """Response schema for bookmark with episode details"""

    bookmark_id: int = Field(
        ...,
        description="Bookmark ID",
        alias="bookmarkId"
    )
    episode_id: int = Field(
        ...,
        description="Episode ID",
        alias="episodeId"
    )
    episode_title: str = Field(
        ...,
        description="Episode title",
        alias="episodeTitle"
    )
    episode_description: Optional[str] = Field(
        None,
        description="Episode description",
        alias="episodeDescription"
    )
    podcast_id: int = Field(
        ...,
        description="Podcast ID",
        alias="podcastId"
    )
    podcast_title: str = Field(
        ...,
        description="Podcast title",
        alias="podcastTitle"
    )
    audio_duration_seconds: Optional[int] = Field(
        None,
        description="Audio duration in seconds",
        alias="audioDurationSeconds"
    )
    bookmarked_at: datetime = Field(
        ...,
        description="When the bookmark was created",
        alias="bookmarkedAt"
    )

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "bookmarkId": 456,
                "episodeId": 789,
                "episodeTitle": "Episode 5: AI Breakthroughs",
                "episodeDescription": "Discussing latest AI research...",
                "podcastId": 12,
                "podcastTitle": "Tech News Daily",
                "audioDurationSeconds": 1800,
                "bookmarkedAt": "2025-11-10T14:30:00Z"
            }
        }
    )


class BookmarkListResponse(BaseModel):
    """Response schema for paginated list of bookmarks"""

    bookmarks: list[BookmarkWithEpisodeResponse] = Field(
        ...,
        description="List of bookmarks with episode details"
    )
    total: int = Field(
        ...,
        description="Total number of bookmarks"
    )
    page: int = Field(
        ...,
        description="Current page number (1-indexed)"
    )
    page_size: int = Field(
        ...,
        description="Number of items per page",
        alias="pageSize"
    )
    total_pages: int = Field(
        ...,
        description="Total number of pages",
        alias="totalPages"
    )

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "bookmarks": [
                    {
                        "bookmarkId": 456,
                        "episodeId": 789,
                        "episodeTitle": "Episode 5: AI Breakthroughs",
                        "episodeDescription": "Discussing latest AI research...",
                        "podcastId": 12,
                        "podcastTitle": "Tech News Daily",
                        "audioDurationSeconds": 1800,
                        "bookmarkedAt": "2025-11-10T14:30:00Z"
                    }
                ],
                "total": 25,
                "page": 1,
                "pageSize": 20,
                "totalPages": 2
            }
        }
    )


class BookmarkStatusResponse(BaseModel):
    """Response schema for bookmark status check"""

    is_bookmarked: bool = Field(
        ...,
        description="Whether the episode is bookmarked by the user",
        alias="isBookmarked"
    )
    bookmark_id: Optional[int] = Field(
        None,
        description="Bookmark ID if bookmarked, null otherwise",
        alias="bookmarkId"
    )

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "isBookmarked": True,
                "bookmarkId": 456
            }
        }
    )
```

---

## Service Layer

### File: `backend/app/services/bookmark_service.py`

```python
"""
Bookmark Service (F032-Part1)

Business logic for episode bookmark operations.
"""
import structlog
from typing import Optional
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.episode_bookmark import EpisodeBookmark
from app.models.episode import Episode
from app.models.podcast import Podcast
from app.schemas.bookmark import (
    BookmarkResponse,
    BookmarkWithEpisodeResponse,
    BookmarkListResponse,
    BookmarkStatusResponse,
)
from app.core.exceptions import (
    ResourceNotFoundError,
    DuplicateResourceError,
    UnauthorizedError,
)

logger = structlog.get_logger(__name__)


class BookmarkService:
    """Service for managing episode bookmarks"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_bookmark(
        self,
        user_id: int,
        episode_id: int
    ) -> BookmarkResponse:
        """
        Create a new bookmark for a user.

        Args:
            user_id: ID of the user creating the bookmark
            episode_id: ID of the episode to bookmark

        Returns:
            BookmarkResponse with created bookmark details

        Raises:
            ResourceNotFoundError: If episode doesn't exist
            DuplicateResourceError: If bookmark already exists
        """
        logger.info(
            "bookmark.create.attempt",
            user_id=user_id,
            episode_id=episode_id
        )

        # Verify episode exists
        episode_stmt = select(Episode).where(Episode.episode_id == episode_id)
        episode_result = await self.db.execute(episode_stmt)
        episode = episode_result.scalar_one_or_none()

        if not episode:
            logger.warning(
                "bookmark.create.episode_not_found",
                user_id=user_id,
                episode_id=episode_id
            )
            raise ResourceNotFoundError(
                resource_type="Episode",
                resource_id=episode_id
            )

        # Check if bookmark already exists
        existing_stmt = select(EpisodeBookmark).where(
            and_(
                EpisodeBookmark.user_id == user_id,
                EpisodeBookmark.episode_id == episode_id
            )
        )
        existing_result = await self.db.execute(existing_stmt)
        existing_bookmark = existing_result.scalar_one_or_none()

        if existing_bookmark:
            logger.info(
                "bookmark.create.already_exists",
                user_id=user_id,
                episode_id=episode_id,
                bookmark_id=existing_bookmark.bookmark_id
            )
            raise DuplicateResourceError(
                resource_type="Bookmark",
                message=f"Episode {episode_id} is already bookmarked"
            )

        # Create bookmark
        bookmark = EpisodeBookmark(
            user_id=user_id,
            episode_id=episode_id
        )

        self.db.add(bookmark)
        await self.db.commit()
        await self.db.refresh(bookmark)

        logger.info(
            "bookmark.create.success",
            user_id=user_id,
            episode_id=episode_id,
            bookmark_id=bookmark.bookmark_id
        )

        return BookmarkResponse.model_validate(bookmark)

    async def delete_bookmark(
        self,
        user_id: int,
        bookmark_id: int
    ) -> None:
        """
        Delete a bookmark.

        Args:
            user_id: ID of the user deleting the bookmark
            bookmark_id: ID of the bookmark to delete

        Raises:
            ResourceNotFoundError: If bookmark doesn't exist
            UnauthorizedError: If bookmark doesn't belong to user
        """
        logger.info(
            "bookmark.delete.attempt",
            user_id=user_id,
            bookmark_id=bookmark_id
        )

        # Find bookmark
        stmt = select(EpisodeBookmark).where(
            EpisodeBookmark.bookmark_id == bookmark_id
        )
        result = await self.db.execute(stmt)
        bookmark = result.scalar_one_or_none()

        if not bookmark:
            logger.warning(
                "bookmark.delete.not_found",
                user_id=user_id,
                bookmark_id=bookmark_id
            )
            raise ResourceNotFoundError(
                resource_type="Bookmark",
                resource_id=bookmark_id
            )

        # Check authorization
        if bookmark.user_id != user_id:
            logger.warning(
                "bookmark.delete.unauthorized",
                user_id=user_id,
                bookmark_id=bookmark_id,
                bookmark_owner_id=bookmark.user_id
            )
            raise UnauthorizedError(
                message="You don't have permission to delete this bookmark"
            )

        # Delete bookmark
        await self.db.delete(bookmark)
        await self.db.commit()

        logger.info(
            "bookmark.delete.success",
            user_id=user_id,
            bookmark_id=bookmark_id,
            episode_id=bookmark.episode_id
        )

    async def list_user_bookmarks(
        self,
        user_id: int,
        page: int = 1,
        page_size: int = 20
    ) -> BookmarkListResponse:
        """
        List all bookmarks for a user with pagination.

        Args:
            user_id: ID of the user
            page: Page number (1-indexed)
            page_size: Number of items per page (max 100)

        Returns:
            BookmarkListResponse with paginated bookmarks
        """
        logger.info(
            "bookmark.list.attempt",
            user_id=user_id,
            page=page,
            page_size=page_size
        )

        # Validate pagination params
        page = max(1, page)
        page_size = min(max(1, page_size), 100)
        offset = (page - 1) * page_size

        # Count total bookmarks
        count_stmt = select(func.count(EpisodeBookmark.bookmark_id)).where(
            EpisodeBookmark.user_id == user_id
        )
        count_result = await self.db.execute(count_stmt)
        total = count_result.scalar()

        # Fetch bookmarks with episode and podcast details
        stmt = (
            select(EpisodeBookmark)
            .where(EpisodeBookmark.user_id == user_id)
            .options(
                joinedload(EpisodeBookmark.episode).joinedload(Episode.podcast)
            )
            .order_by(EpisodeBookmark.bookmarked_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        result = await self.db.execute(stmt)
        bookmarks = result.scalars().all()

        # Transform to response schema
        bookmark_responses = []
        for bookmark in bookmarks:
            episode = bookmark.episode
            podcast = episode.podcast

            bookmark_responses.append(
                BookmarkWithEpisodeResponse(
                    bookmark_id=bookmark.bookmark_id,
                    episode_id=episode.episode_id,
                    episode_title=episode.title or f"Episode {episode.episode_number}",
                    episode_description=episode.description,
                    podcast_id=podcast.podcast_id,
                    podcast_title=podcast.title,
                    audio_duration_seconds=episode.audio_duration_seconds,
                    bookmarked_at=bookmark.bookmarked_at
                )
            )

        total_pages = (total + page_size - 1) // page_size if total > 0 else 0

        logger.info(
            "bookmark.list.success",
            user_id=user_id,
            total=total,
            page=page,
            page_size=page_size
        )

        return BookmarkListResponse(
            bookmarks=bookmark_responses,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages
        )

    async def check_bookmark_status(
        self,
        user_id: int,
        episode_id: int
    ) -> BookmarkStatusResponse:
        """
        Check if an episode is bookmarked by a user.

        Args:
            user_id: ID of the user
            episode_id: ID of the episode

        Returns:
            BookmarkStatusResponse with bookmark status
        """
        stmt = select(EpisodeBookmark).where(
            and_(
                EpisodeBookmark.user_id == user_id,
                EpisodeBookmark.episode_id == episode_id
            )
        )
        result = await self.db.execute(stmt)
        bookmark = result.scalar_one_or_none()

        return BookmarkStatusResponse(
            is_bookmarked=bookmark is not None,
            bookmark_id=bookmark.bookmark_id if bookmark else None
        )
```

---

## API Endpoints

### File: `backend/app/api/v1/bookmarks.py`

```python
"""
Bookmark API Endpoints (F032-Part1)

REST API endpoints for episode bookmarks.
"""
import structlog
from typing import Annotated

from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.services.bookmark_service import BookmarkService
from app.schemas.bookmark import (
    BookmarkCreateRequest,
    BookmarkResponse,
    BookmarkListResponse,
    BookmarkStatusResponse,
)
from app.core.exceptions import (
    ResourceNotFoundError,
    DuplicateResourceError,
    UnauthorizedError,
)

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/bookmarks", tags=["Bookmarks"])


@router.post(
    "",
    response_model=BookmarkResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create bookmark",
    description="""
    Add an episode to user's bookmarks/favorites.

    **Authorization**: Requires authentication

    **Errors**:
    - 404: Episode not found
    - 409: Episode already bookmarked
    """,
    responses={
        201: {
            "description": "Bookmark created successfully",
            "content": {
                "application/json": {
                    "example": {
                        "bookmarkId": 456,
                        "userId": 123,
                        "episodeId": 789,
                        "bookmarkedAt": "2025-11-10T14:30:00Z"
                    }
                }
            }
        },
        404: {"description": "Episode not found"},
        409: {"description": "Episode already bookmarked"}
    }
)
async def create_bookmark(
    request: BookmarkCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)]
) -> BookmarkResponse:
    """Create a bookmark for an episode"""

    service = BookmarkService(db)
    return await service.create_bookmark(
        user_id=current_user.user_id,
        episode_id=request.episode_id
    )


@router.delete(
    "/{bookmark_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete bookmark",
    description="""
    Remove a bookmark from user's favorites.

    **Authorization**: Requires authentication. Users can only delete their own bookmarks.

    **Errors**:
    - 404: Bookmark not found
    - 403: Not authorized to delete this bookmark
    """,
    responses={
        204: {"description": "Bookmark deleted successfully"},
        404: {"description": "Bookmark not found"},
        403: {"description": "Not authorized to delete this bookmark"}
    }
)
async def delete_bookmark(
    bookmark_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)]
) -> None:
    """Delete a bookmark"""

    service = BookmarkService(db)
    await service.delete_bookmark(
        user_id=current_user.user_id,
        bookmark_id=bookmark_id
    )


@router.get(
    "",
    response_model=BookmarkListResponse,
    summary="List user bookmarks",
    description="""
    Get paginated list of user's bookmarks with episode details.

    **Authorization**: Requires authentication. Users see only their own bookmarks.

    **Pagination**:
    - Default: page=1, page_size=20
    - Max page_size: 100

    **Ordering**: Most recently bookmarked first (DESC)
    """,
    responses={
        200: {
            "description": "List of bookmarks retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "bookmarks": [
                            {
                                "bookmarkId": 456,
                                "episodeId": 789,
                                "episodeTitle": "Episode 5: AI Breakthroughs",
                                "episodeDescription": "Discussing latest AI research...",
                                "podcastId": 12,
                                "podcastTitle": "Tech News Daily",
                                "audioDurationSeconds": 1800,
                                "bookmarkedAt": "2025-11-10T14:30:00Z"
                            }
                        ],
                        "total": 25,
                        "page": 1,
                        "pageSize": 20,
                        "totalPages": 2
                    }
                }
            }
        }
    }
)
async def list_bookmarks(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page")
) -> BookmarkListResponse:
    """List user's bookmarks with pagination"""

    service = BookmarkService(db)
    return await service.list_user_bookmarks(
        user_id=current_user.user_id,
        page=page,
        page_size=page_size
    )


@router.get(
    "/status/{episode_id}",
    response_model=BookmarkStatusResponse,
    summary="Check bookmark status",
    description="""
    Check if an episode is bookmarked by the current user.

    **Authorization**: Requires authentication

    **Use Case**: Frontend needs to show correct bookmark button state (filled/unfilled heart)
    """,
    responses={
        200: {
            "description": "Bookmark status retrieved successfully",
            "content": {
                "application/json": {
                    "examples": {
                        "bookmarked": {
                            "summary": "Episode is bookmarked",
                            "value": {
                                "isBookmarked": True,
                                "bookmarkId": 456
                            }
                        },
                        "not_bookmarked": {
                            "summary": "Episode is not bookmarked",
                            "value": {
                                "isBookmarked": False,
                                "bookmarkId": None
                            }
                        }
                    }
                }
            }
        }
    }
)
async def check_bookmark_status(
    episode_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)]
) -> BookmarkStatusResponse:
    """Check if episode is bookmarked"""

    service = BookmarkService(db)
    return await service.check_bookmark_status(
        user_id=current_user.user_id,
        episode_id=episode_id
    )
```

### API Registration

**File: `backend/app/api/v1/__init__.py`** (ADD):
```python
from app.api.v1.bookmarks import router as bookmarks_router

# Register router
app.include_router(bookmarks_router, prefix="/api/v1")
```

---

## Security & Authorization

### Authentication

- **All endpoints require authentication** via JWT bearer token
- Use `get_current_user` dependency to extract user from token
- No public access to bookmark endpoints

### Authorization Rules

1. **Create Bookmark**: User can bookmark any episode they can access
2. **Delete Bookmark**: User can only delete their own bookmarks
3. **List Bookmarks**: User sees only their own bookmarks
4. **Check Status**: User checks bookmark status for themselves only

### Security Considerations

1. **No Information Leakage**:
   - Users cannot see other users' bookmarks
   - Bookmark IDs are not guessable (sequential but scoped by user)

2. **SQL Injection Prevention**:
   - Use SQLAlchemy parameterized queries
   - No raw SQL with user input

3. **Rate Limiting** (Future):
   - Add rate limiting to prevent abuse (e.g., 100 bookmarks/hour)

4. **Audit Logging**:
   - Log all bookmark create/delete operations
   - Include user_id, episode_id, timestamp

---

## Error Handling

### Error Response Format

```json
{
  "detail": "Error message",
  "error_code": "RESOURCE_NOT_FOUND",
  "resource_type": "Episode",
  "resource_id": 789
}
```

### HTTP Status Codes

| Status | Use Case | Example |
|--------|----------|---------|
| 201 | Bookmark created | Successfully bookmarked episode |
| 204 | Bookmark deleted | Successfully unbookmarked episode |
| 200 | Success with body | List bookmarks, check status |
| 400 | Bad request | Invalid episode_id format |
| 401 | Unauthorized | Missing or invalid JWT token |
| 403 | Forbidden | Trying to delete another user's bookmark |
| 404 | Not found | Episode doesn't exist, bookmark not found |
| 409 | Conflict | Episode already bookmarked |
| 422 | Validation error | Pydantic validation failed |
| 500 | Server error | Database connection failed |

### Custom Exceptions

**File: `backend/app/core/exceptions.py`** (ADD if not exists):

```python
class ResourceNotFoundError(Exception):
    """Raised when a requested resource doesn't exist"""

    def __init__(self, resource_type: str, resource_id: int):
        self.resource_type = resource_type
        self.resource_id = resource_id
        super().__init__(f"{resource_type} with ID {resource_id} not found")


class DuplicateResourceError(Exception):
    """Raised when attempting to create a duplicate resource"""

    def __init__(self, resource_type: str, message: str = None):
        self.resource_type = resource_type
        self.message = message or f"{resource_type} already exists"
        super().__init__(self.message)


class UnauthorizedError(Exception):
    """Raised when user lacks permission for an action"""

    def __init__(self, message: str = "Unauthorized"):
        self.message = message
        super().__init__(message)
```

**Exception Handlers** (add to FastAPI app):

```python
@app.exception_handler(ResourceNotFoundError)
async def resource_not_found_handler(request: Request, exc: ResourceNotFoundError):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "detail": str(exc),
            "error_code": "RESOURCE_NOT_FOUND",
            "resource_type": exc.resource_type,
            "resource_id": exc.resource_id
        }
    )

@app.exception_handler(DuplicateResourceError)
async def duplicate_resource_handler(request: Request, exc: DuplicateResourceError):
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={
            "detail": exc.message,
            "error_code": "DUPLICATE_RESOURCE",
            "resource_type": exc.resource_type
        }
    )

@app.exception_handler(UnauthorizedError)
async def unauthorized_handler(request: Request, exc: UnauthorizedError):
    return JSONResponse(
        status_code=status.HTTP_403_FORBIDDEN,
        content={
            "detail": exc.message,
            "error_code": "FORBIDDEN"
        }
    )
```

---

## Test Requirements

### Unit Tests

**File: `backend/tests/unit/services/test_bookmark_service.py`**

Test coverage must include:

1. **Create Bookmark Tests** (8 tests):
   - ✅ Successfully create bookmark for valid episode
   - ✅ Return correct response schema
   - ✅ Raise ResourceNotFoundError when episode doesn't exist
   - ✅ Raise DuplicateResourceError when bookmark already exists
   - ✅ Set bookmarked_at timestamp correctly
   - ✅ Log create attempt and success
   - ✅ Commit transaction on success
   - ✅ Handle database errors gracefully

2. **Delete Bookmark Tests** (6 tests):
   - ✅ Successfully delete existing bookmark
   - ✅ Raise ResourceNotFoundError when bookmark doesn't exist
   - ✅ Raise UnauthorizedError when user doesn't own bookmark
   - ✅ Log delete attempt and success
   - ✅ Commit transaction on success
   - ✅ Handle database errors gracefully

3. **List Bookmarks Tests** (7 tests):
   - ✅ Return paginated list of bookmarks
   - ✅ Include episode and podcast details in response
   - ✅ Order by bookmarked_at DESC
   - ✅ Handle empty bookmark list
   - ✅ Respect page_size limit (max 100)
   - ✅ Calculate total_pages correctly
   - ✅ Only return bookmarks for requesting user

4. **Check Status Tests** (3 tests):
   - ✅ Return true with bookmark_id when bookmarked
   - ✅ Return false with null when not bookmarked
   - ✅ Only check status for requesting user

**Target: 24 unit tests, 90%+ coverage**

### Integration Tests

**File: `backend/tests/integration/api/test_bookmarks_api.py`**

Test coverage must include:

1. **POST /api/v1/bookmarks Tests** (6 tests):
   - ✅ Create bookmark returns 201 with correct response
   - ✅ Returns 401 when not authenticated
   - ✅ Returns 404 when episode doesn't exist
   - ✅ Returns 409 when bookmark already exists
   - ✅ Response matches BookmarkResponse schema
   - ✅ Bookmark persisted to database

2. **DELETE /api/v1/bookmarks/{bookmark_id} Tests** (5 tests):
   - ✅ Delete bookmark returns 204
   - ✅ Returns 401 when not authenticated
   - ✅ Returns 404 when bookmark doesn't exist
   - ✅ Returns 403 when bookmark belongs to another user
   - ✅ Bookmark removed from database

3. **GET /api/v1/bookmarks Tests** (7 tests):
   - ✅ List bookmarks returns 200 with correct response
   - ✅ Returns 401 when not authenticated
   - ✅ Returns empty list when no bookmarks
   - ✅ Pagination works correctly (page, page_size)
   - ✅ Returns only requesting user's bookmarks
   - ✅ Episode and podcast details included
   - ✅ Response matches BookmarkListResponse schema

4. **GET /api/v1/bookmarks/status/{episode_id} Tests** (3 tests):
   - ✅ Returns true when episode is bookmarked
   - ✅ Returns false when episode is not bookmarked
   - ✅ Returns 401 when not authenticated

**Target: 21 integration tests, 85%+ coverage**

### Test Fixtures

```python
# backend/tests/conftest.py (ADD)

@pytest.fixture
async def test_episode(test_db: AsyncSession, test_user: User) -> Episode:
    """Create a test episode"""
    podcast = Podcast(
        user_id=test_user.user_id,
        title="Test Podcast",
        language_code="en"
    )
    test_db.add(podcast)
    await test_db.commit()
    await test_db.refresh(podcast)

    episode = Episode(
        podcast_id=podcast.podcast_id,
        episode_number=1,
        title="Test Episode",
        status="completed"
    )
    test_db.add(episode)
    await test_db.commit()
    await test_db.refresh(episode)

    return episode


@pytest.fixture
async def test_bookmark(
    test_db: AsyncSession,
    test_user: User,
    test_episode: Episode
) -> EpisodeBookmark:
    """Create a test bookmark"""
    bookmark = EpisodeBookmark(
        user_id=test_user.user_id,
        episode_id=test_episode.episode_id
    )
    test_db.add(bookmark)
    await test_db.commit()
    await test_db.refresh(bookmark)

    return bookmark
```

---

## Success Criteria

### Functional Requirements

- ✅ Users can create bookmarks for episodes
- ✅ Users can delete their own bookmarks
- ✅ Users can list their bookmarks with pagination
- ✅ Users can check if an episode is bookmarked
- ✅ Duplicate bookmarks are prevented (UNIQUE constraint)
- ✅ Bookmarks are deleted when user or episode is deleted (CASCADE)

### Non-Functional Requirements

- ✅ API response time <100ms p95 for all endpoints
- ✅ Test coverage ≥85% for all new code
- ✅ All endpoints have OpenAPI documentation
- ✅ Structured logging for all operations
- ✅ Authorization checks prevent unauthorized access
- ✅ Database migration tested (upgrade + downgrade)

### Documentation Requirements

- ✅ `docs/db_datamodel.md` updated with `episode_bookmarks` table
- ✅ `docs/api-design.md` updated with 4 new endpoints
- ✅ OpenAPI docs accessible at `/docs`
- ✅ Code comments for complex logic
- ✅ Docstrings for all public functions

---

## Implementation Checklist

### Database Layer
- [ ] Create Alembic migration file
- [ ] Test migration upgrade (no errors)
- [ ] Test migration downgrade (clean rollback)
- [ ] Update `docs/db_datamodel.md` with new table
- [ ] Update table count in header (42 → 43 tables)

### Models Layer
- [ ] Create `EpisodeBookmark` model in `app/models/episode_bookmark.py`
- [ ] Add `bookmarks` relationship to `User` model
- [ ] Add `bookmarks` relationship to `Episode` model
- [ ] Test model instantiation
- [ ] Test relationships work correctly

### Schemas Layer
- [ ] Create Pydantic schemas in `app/schemas/bookmark.py`
- [ ] Test schema validation
- [ ] Test camelCase aliasing
- [ ] Test from_attributes conversion

### Service Layer
- [ ] Create `BookmarkService` in `app/services/bookmark_service.py`
- [ ] Implement `create_bookmark()` method
- [ ] Implement `delete_bookmark()` method
- [ ] Implement `list_user_bookmarks()` method
- [ ] Implement `check_bookmark_status()` method
- [ ] Add structured logging to all methods
- [ ] Write 24 unit tests (90%+ coverage)

### API Layer
- [ ] Create router in `app/api/v1/bookmarks.py`
- [ ] Implement POST `/api/v1/bookmarks` endpoint
- [ ] Implement DELETE `/api/v1/bookmarks/{bookmark_id}` endpoint
- [ ] Implement GET `/api/v1/bookmarks` endpoint
- [ ] Implement GET `/api/v1/bookmarks/status/{episode_id}` endpoint
- [ ] Add OpenAPI documentation to all endpoints
- [ ] Register router in `app/api/v1/__init__.py`
- [ ] Write 21 integration tests (85%+ coverage)

### Error Handling
- [ ] Create custom exceptions in `app/core/exceptions.py`
- [ ] Add exception handlers to FastAPI app
- [ ] Test error responses for all endpoints

### Documentation
- [ ] Update `docs/db_datamodel.md`
- [ ] Update `docs/api-design.md`
- [ ] Verify OpenAPI docs at `/docs`
- [ ] Update `CLAUDE.md` if new patterns added

### Testing
- [ ] All unit tests pass (24 tests)
- [ ] All integration tests pass (21 tests)
- [ ] Coverage report shows ≥85%
- [ ] No failing tests
- [ ] No skipped tests

### Code Quality
- [ ] Linting passes (ruff check)
- [ ] Type checking passes (mypy)
- [ ] No security issues (bandit scan)
- [ ] Code follows project conventions

---

**Document End - F032-Part1**
