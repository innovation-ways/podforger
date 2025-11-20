# DD-F025: Public/Private Episode Publishing Control - Backend Design

**Status**: Draft
**Version**: 1.0
**Last Updated**: 2025-11-20
**Feature ID**: F025
**Module**: Backend
**Related Docs**: `DD-F025-Overview.md`, `DD-F025-Database.md`, `DD-F025-Frontend.md`

---

## 1. Overview

This document specifies the backend API changes required to support public/private episode publishing control. The implementation follows Test-Driven Development (TDD) principles with 80%+ test coverage requirement.

### Goals
- Add publish/unpublish API endpoints with Pro tier validation
- Update episode access control for public episodes
- Integrate TierService for feature gate checking
- Integrate AuditService for publish/unpublish tracking
- Maintain backward compatibility with existing episode APIs
- Follow FastAPI best practices and PodForger conventions

### Non-Goals
- No guest (non-authenticated) access in F025
- No public library browse endpoints (deferred to F026)
- No engagement metrics tracking (views, likes) in F025
- No moderation queue or approval workflow

---

## 2. API Endpoint Specifications

### 2.1 Publish Episode

**Endpoint**: `POST /api/v1/episodes/{episode_id}/publish`
**Authentication**: Required (JWT)
**Authorization**: Pro tier + Episode owner
**Rate Limit**: 10 requests/minute per user

#### Request

```http
POST /api/v1/episodes/456/publish HTTP/1.1
Host: api.podforger.com
Authorization: Bearer <jwt_token>
Content-Type: application/json
```

**Path Parameters**:
- `episode_id` (integer, required): ID of episode to publish

**Body**: None

#### Response

**Success (200 OK)**:
```json
{
  "episode_id": 456,
  "is_public": true,
  "published_at": "2025-11-20T14:30:00Z",
  "message": "Episode published successfully"
}
```

**Error Responses**:

```json
// 401 Unauthorized - Not authenticated
{
  "detail": "Not authenticated"
}

// 403 Forbidden - Not episode owner
{
  "detail": "You do not have permission to publish this episode"
}

// 403 Forbidden - Free tier user
{
  "detail": "Publishing episodes requires a Pro subscription. Upgrade to Pro to publish.",
  "error_code": "TIER_RESTRICTION",
  "required_tier": "pro",
  "upgrade_url": "/pricing"
}

// 404 Not Found - Episode doesn't exist
{
  "detail": "Episode not found"
}

// 400 Bad Request - Episode not completed
{
  "detail": "Only completed episodes can be published. Current status: script_generation_complete",
  "error_code": "INVALID_STATUS"
}

// 400 Bad Request - Already published
{
  "detail": "Episode is already published",
  "error_code": "ALREADY_PUBLISHED"
}

// 429 Too Many Requests
{
  "detail": "Rate limit exceeded. Try again in 60 seconds."
}
```

#### Business Logic

1. **Authentication Check**: Verify JWT token is valid
2. **Episode Existence Check**: Verify episode exists and is active (`is_active = true`)
3. **Ownership Check**: Verify user owns the podcast containing the episode
4. **Tier Check**: Verify user has Pro tier with `can_publish_publicly = true`
5. **Status Check**: Verify episode status is `completed`
6. **Idempotency Check**: If already published, return success (no error)
7. **Update Database**: Set `is_public = true` and `published_at = CURRENT_TIMESTAMP`
8. **Audit Log**: Log `episode_published` action
9. **Return Response**: Return updated episode publishing data

---

### 2.2 Unpublish Episode

**Endpoint**: `POST /api/v1/episodes/{episode_id}/unpublish`
**Authentication**: Required (JWT)
**Authorization**: Episode owner OR Admin
**Rate Limit**: 10 requests/minute per user

#### Request

```http
POST /api/v1/episodes/456/unpublish HTTP/1.1
Host: api.podforger.com
Authorization: Bearer <jwt_token>
Content-Type: application/json
```

**Path Parameters**:
- `episode_id` (integer, required): ID of episode to unpublish

**Body**: None (optional `reason` field for future)

#### Response

**Success (200 OK)**:
```json
{
  "episode_id": 456,
  "is_public": false,
  "published_at": null,
  "message": "Episode unpublished successfully"
}
```

**Error Responses**:

```json
// 401 Unauthorized
{
  "detail": "Not authenticated"
}

// 403 Forbidden - Not owner and not admin
{
  "detail": "You do not have permission to unpublish this episode"
}

// 404 Not Found
{
  "detail": "Episode not found"
}

// 400 Bad Request - Already unpublished
{
  "detail": "Episode is already unpublished",
  "error_code": "ALREADY_UNPUBLISHED"
}
```

#### Business Logic

1. **Authentication Check**: Verify JWT token is valid
2. **Episode Existence Check**: Verify episode exists and is active
3. **Authorization Check**: Verify user owns episode OR user is admin
4. **Idempotency Check**: If already unpublished, return success (no error)
5. **Update Database**: Set `is_public = false` and `published_at = NULL`
6. **Audit Log**: Log `episode_unpublished` action (include `admin_action` flag)
7. **Return Response**: Return updated episode publishing data

---

### 2.3 Get Episode (Updated)

**Endpoint**: `GET /api/v1/episodes/{episode_id}`
**Authentication**: Required (JWT)
**Authorization**: Episode owner OR Public episode
**Changes**: Add access control for public episodes

#### Current Behavior
- Only episode owner can access episode details

#### New Behavior (F025)
- Episode owner can always access (unchanged)
- **NEW**: Any authenticated user can access if `is_public = true`
- Free tier users blocked from private episodes (403 Forbidden)

#### Response Changes

**Success (200 OK)** - Add new fields:
```json
{
  "episode_id": 456,
  "podcast_id": 123,
  "title": "My Great Episode",
  "description": "Episode description...",
  "status": "completed",
  "audio_url": "https://storage.podforger.com/episodes/456.mp3",
  "audio_duration": 1800,
  "scheduled_date": "2025-11-20",
  "created_at": "2025-11-20T10:00:00Z",
  "updated_at": "2025-11-20T12:00:00Z",
  "is_active": true,

  // NEW fields for F025
  "is_public": true,
  "published_at": "2025-11-20T14:30:00Z",

  // Existing nested data (unchanged)
  "podcast": { ... },
  "topics": [ ... ],
  "segments": [ ... ]
}
```

#### Updated Business Logic

```python
def check_episode_access(episode: Episode, current_user: User) -> bool:
    """
    Check if user can access episode.

    Returns True if:
    - User owns the podcast containing the episode, OR
    - Episode is public (is_public = true)

    Returns False otherwise.
    """
    # Check ownership
    if episode.podcast.user_id == current_user.user_id:
        return True

    # Check if public
    if episode.is_public:
        return True

    # Not owner and not public
    return False
```

---

### 2.4 List Episodes (Updated)

**Endpoint**: `GET /api/v1/podcasts/{podcast_id}/episodes`
**Authentication**: Required (JWT)
**Authorization**: Podcast owner OR Filter to public only
**Changes**: Add `is_public` filter parameter

#### New Query Parameters

- `is_public` (boolean, optional): Filter by public/private status
  - `true`: Only public episodes
  - `false`: Only private episodes
  - Omitted: All episodes (if owner) or public only (if not owner)
- `page` (integer, default=1): Page number
- `per_page` (integer, default=20, max=50): Episodes per page
- `status` (string, optional): Filter by episode status

#### Examples

```http
# Get all episodes for a podcast (owner only)
GET /api/v1/podcasts/123/episodes

# Get only public episodes (any authenticated user)
GET /api/v1/podcasts/123/episodes?is_public=true

# Get only private episodes (owner only)
GET /api/v1/podcasts/123/episodes?is_public=false

# Get public episodes with pagination
GET /api/v1/podcasts/123/episodes?is_public=true&page=2&per_page=20

# Get completed public episodes
GET /api/v1/podcasts/123/episodes?is_public=true&status=completed
```

#### Response

```json
{
  "items": [
    {
      "episode_id": 456,
      "title": "Public Episode",
      "is_public": true,
      "published_at": "2025-11-20T14:30:00Z",
      ...
    },
    {
      "episode_id": 457,
      "title": "Private Episode",
      "is_public": false,
      "published_at": null,
      ...
    }
  ],
  "total": 42,
  "page": 1,
  "per_page": 20,
  "pages": 3
}
```

#### Updated Business Logic

```python
def list_episodes_with_access_control(
    podcast_id: int,
    current_user: User,
    is_public: Optional[bool] = None,
    page: int = 1,
    per_page: int = 20,
    status: Optional[str] = None
) -> EpisodeListResponse:
    """
    List episodes with access control.

    If user owns podcast:
        - Return all episodes (or filtered by is_public if specified)

    If user does NOT own podcast:
        - Return only public episodes (is_public = true)
        - Ignore is_public=false filter (treat as is_public=true)
    """
    query = select(Episode).where(Episode.podcast_id == podcast_id)

    # Check ownership
    podcast = await get_podcast(podcast_id)
    is_owner = (podcast.user_id == current_user.user_id)

    if not is_owner:
        # Non-owner can only see public episodes
        query = query.where(Episode.is_public == True)
    elif is_public is not None:
        # Owner can filter by is_public
        query = query.where(Episode.is_public == is_public)

    # Apply additional filters
    if status:
        query = query.where(Episode.status == status)

    query = query.where(Episode.is_active == True)

    # Pagination
    query = query.offset((page - 1) * per_page).limit(per_page)

    # Execute and return
    ...
```

---

## 3. Service Integration

### 3.1 TierService Integration

**File**: `backend/app/services/tier_service.py` (existing, no changes)

#### Usage in Publish Endpoint

```python
from backend.app.services.tier_service import TierService

async def publish_episode(
    episode_id: int,
    current_user: User,
    db: AsyncSession,
    tier_service: TierService = Depends(get_tier_service)
):
    """Publish episode (Pro tier only)."""

    # Check tier access
    has_access = await tier_service.check_feature_access(
        user_id=current_user.user_id,
        feature="can_publish_publicly"
    )

    if not has_access:
        # Get user's tier for error message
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

    # Proceed with publishing...
```

#### TierService Methods Used

```python
class TierService:
    """Service for tier and subscription management."""

    async def get_user_tier(self, user_id: int) -> str:
        """
        Get user's current tier.

        Returns:
            "free", "pro", or "creator"
        """
        # Implementation in existing code
        ...

    async def check_feature_access(self, user_id: int, feature: str) -> bool:
        """
        Check if user has access to a feature.

        Args:
            user_id: User ID to check
            feature: Feature name (e.g., "can_publish_publicly")

        Returns:
            True if user has access, False otherwise
        """
        # Implementation in existing code
        ...

    async def get_user_tier_config(self, user_id: int) -> TierConfiguration:
        """
        Get user's tier configuration.

        Returns:
            TierConfiguration object with feature gates
        """
        # Implementation in existing code
        ...
```

---

### 3.2 AuditService Integration

**File**: `backend/app/services/audit_service.py` (existing, no changes)

#### Usage in Publish Endpoint

```python
from backend.app.services.audit_service import AuditService

async def publish_episode(
    episode_id: int,
    current_user: User,
    db: AsyncSession,
    request: Request,
    audit_service: AuditService = Depends(get_audit_service)
):
    """Publish episode with audit logging."""

    # ... validation and publishing logic ...

    # Log successful publish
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
```

#### Usage in Unpublish Endpoint

```python
async def unpublish_episode(
    episode_id: int,
    current_user: User,
    db: AsyncSession,
    request: Request,
    audit_service: AuditService = Depends(get_audit_service)
):
    """Unpublish episode with audit logging."""

    # ... validation and unpublishing logic ...

    # Determine if admin action
    is_owner = (episode.podcast.user_id == current_user.user_id)
    is_admin_action = not is_owner  # If not owner, must be admin

    # Log successful unpublish
    await audit_service.log_action(
        action_type="episode_unpublished",
        success=True,
        user_id=current_user.user_id,
        resource_type="episode",
        resource_id=episode_id,
        action_details={
            "podcast_id": episode.podcast_id,
            "episode_title": episode.title,
            "admin_action": is_admin_action,
            "reason": "User requested" if is_owner else "Admin moderation",
            "original_owner_id": episode.podcast.user_id if is_admin_action else None
        },
        ip_address=request.client.host,
        user_agent=request.headers.get("User-Agent")
    )
```

#### AuditService Methods Used

```python
class AuditService:
    """Service for audit logging."""

    async def log_action(
        self,
        action_type: str,
        success: bool,
        user_id: Optional[int] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[int] = None,
        action_details: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> int:
        """
        Log an audit entry.

        Args:
            action_type: Type of action (e.g., "episode_published")
            success: Whether action succeeded
            user_id: ID of user performing action
            resource_type: Type of resource (e.g., "episode")
            resource_id: ID of resource
            action_details: Additional JSON details
            ip_address: IP address of request
            user_agent: User agent string
            error_message: Error message if failed

        Returns:
            log_id: ID of created audit log entry
        """
        # Implementation in existing code
        ...
```

---

## 4. Implementation Details

### 4.1 File Structure

```
backend/
├── app/
│   ├── api/
│   │   └── v1/
│   │       └── episodes.py          # Update with new endpoints
│   ├── models/
│   │   └── episode.py               # Update with new fields
│   ├── schemas/
│   │   └── episode.py               # Update with new schemas
│   ├── services/
│   │   ├── tier_service.py          # Existing, no changes
│   │   └── audit_service.py         # Existing, no changes
│   └── core/
│       └── deps.py                  # Dependencies for DI
└── tests/
    ├── unit/
    │   └── api/
    │       └── v1/
    │           └── test_episodes_publishing.py  # NEW
    └── integration/
        └── api/
            └── v1/
                └── test_episodes_publishing_integration.py  # NEW
```

### 4.2 API Route Implementation

**File**: `backend/app/api/v1/episodes.py`

```python
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_

from backend.app.core.deps import get_db, get_current_user, get_tier_service, get_audit_service
from backend.app.models.episode import Episode
from backend.app.models.user import User
from backend.app.schemas.episode import (
    EpisodeResponse,
    EpisodeListResponse,
    EpisodePublishResponse
)
from backend.app.services.tier_service import TierService
from backend.app.services.audit_service import AuditService

router = APIRouter()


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
    """
    Unpublish a public episode.

    Requirements:
    - User must be authenticated
    - User must own the podcast OR be an admin

    Returns:
        EpisodePublishResponse with updated publishing status

    Raises:
        HTTPException 401: Not authenticated
        HTTPException 403: Insufficient permissions
        HTTPException 404: Episode not found
        HTTPException 400: Already unpublished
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

    # Step 2: Check authorization (owner or admin)
    is_owner = (episode.podcast.user_id == current_user.user_id)
    is_admin = current_user.is_admin  # Assuming User model has is_admin field

    if not (is_owner or is_admin):
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to unpublish this episode"
        )

    # Step 3: Idempotency check
    if not episode.is_public:
        return EpisodePublishResponse(
            episode_id=episode.episode_id,
            is_public=False,
            published_at=None,
            message="Episode is already unpublished"
        )

    # Step 4: Update episode
    episode.is_public = False
    episode.published_at = None
    await db.commit()
    await db.refresh(episode)

    # Step 5: Audit log
    is_admin_action = not is_owner
    await audit_service.log_action(
        action_type="episode_unpublished",
        success=True,
        user_id=current_user.user_id,
        resource_type="episode",
        resource_id=episode_id,
        action_details={
            "podcast_id": episode.podcast_id,
            "episode_title": episode.title,
            "admin_action": is_admin_action,
            "reason": "User requested" if is_owner else "Admin moderation",
            "original_owner_id": episode.podcast.user_id if is_admin_action else None
        },
        ip_address=request.client.host,
        user_agent=request.headers.get("User-Agent")
    )

    # Step 6: Return response
    return EpisodePublishResponse(
        episode_id=episode.episode_id,
        is_public=False,
        published_at=None,
        message="Episode unpublished successfully"
    )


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
    """
    Get episode details with access control.

    Access granted if:
    - User owns the podcast containing the episode, OR
    - Episode is public (is_public = true)

    Returns:
        EpisodeResponse with full episode details

    Raises:
        HTTPException 401: Not authenticated
        HTTPException 403: Insufficient permissions
        HTTPException 404: Episode not found
    """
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

    # Check access
    is_owner = (episode.podcast.user_id == current_user.user_id)
    is_public = episode.is_public

    if not (is_owner or is_public):
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to access this episode"
        )

    return EpisodeResponse.from_orm(episode)


@router.get(
    "/podcasts/{podcast_id}/episodes",
    response_model=EpisodeListResponse,
    summary="List podcast episodes",
    description="List episodes for a podcast with filtering and pagination.",
)
async def list_episodes(
    podcast_id: int,
    is_public: Optional[bool] = Query(None, description="Filter by public/private status"),
    status: Optional[str] = Query(None, description="Filter by episode status"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=50, description="Items per page"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EpisodeListResponse:
    """
    List episodes with access control and filtering.

    Access control:
    - If user owns podcast: Return all episodes (optionally filtered)
    - If user does NOT own podcast: Return only public episodes

    Returns:
        EpisodeListResponse with paginated episodes

    Raises:
        HTTPException 401: Not authenticated
        HTTPException 404: Podcast not found
    """
    # Check podcast exists
    from backend.app.models.podcast import Podcast
    stmt_podcast = select(Podcast).where(Podcast.podcast_id == podcast_id)
    result_podcast = await db.execute(stmt_podcast)
    podcast = result_podcast.scalar_one_or_none()

    if not podcast:
        raise HTTPException(status_code=404, detail="Podcast not found")

    # Build query
    stmt = select(Episode).where(
        and_(
            Episode.podcast_id == podcast_id,
            Episode.is_active == True
        )
    )

    # Check ownership for access control
    is_owner = (podcast.user_id == current_user.user_id)

    if not is_owner:
        # Non-owner can only see public episodes
        stmt = stmt.where(Episode.is_public == True)
    elif is_public is not None:
        # Owner can filter by is_public
        stmt = stmt.where(Episode.is_public == is_public)

    # Apply status filter
    if status:
        stmt = stmt.where(Episode.status == status)

    # Count total
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total_result = await db.execute(count_stmt)
    total = total_result.scalar()

    # Apply pagination
    stmt = stmt.offset((page - 1) * per_page).limit(per_page)
    stmt = stmt.order_by(Episode.created_at.desc())

    # Execute
    result = await db.execute(stmt)
    episodes = result.scalars().all()

    return EpisodeListResponse(
        items=[EpisodeResponse.from_orm(ep) for ep in episodes],
        total=total,
        page=page,
        per_page=per_page,
        pages=(total + per_page - 1) // per_page
    )
```

---

## 5. Test-Driven Development (TDD)

### 5.1 Test Structure

**Test Coverage Target**: 80%+

**Test Files**:
- `backend/tests/unit/api/v1/test_episodes_publishing.py` (unit tests)
- `backend/tests/integration/api/v1/test_episodes_publishing_integration.py` (integration tests)

### 5.2 Unit Tests Specification

**File**: `backend/tests/unit/api/v1/test_episodes_publishing.py`

```python
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock
from fastapi import HTTPException

from backend.app.api.v1.episodes import publish_episode, unpublish_episode, get_episode
from backend.app.models.episode import Episode
from backend.app.models.podcast import Podcast
from backend.app.models.user import User


class TestPublishEndpoint:
    """Test suite for POST /episodes/{id}/publish"""

    @pytest.mark.asyncio
    async def test_publish_success_pro_user(self, mock_db, mock_tier_service, mock_audit_service):
        """
        RED: Test successful publish by Pro user with completed episode.

        Given: Pro user owns completed episode
        When: POST /episodes/{id}/publish
        Then: Episode is published, audit log created, 200 OK returned
        """
        # Arrange
        user = User(user_id=1, email="pro@example.com", is_admin=False)
        podcast = Podcast(podcast_id=1, user_id=1)
        episode = Episode(
            episode_id=1,
            podcast_id=1,
            podcast=podcast,
            title="Test Episode",
            status="completed",
            is_public=False,
            published_at=None
        )

        mock_db.execute.return_value.scalar_one_or_none.return_value = episode
        mock_tier_service.check_feature_access.return_value = True
        mock_tier_service.get_user_tier.return_value = "pro"
        mock_audit_service.log_action.return_value = 1

        # Act
        response = await publish_episode(
            episode_id=1,
            request=MagicMock(),
            db=mock_db,
            current_user=user,
            tier_service=mock_tier_service,
            audit_service=mock_audit_service
        )

        # Assert
        assert response.episode_id == 1
        assert response.is_public is True
        assert response.published_at is not None
        assert response.message == "Episode published successfully"

        # Verify audit log called
        mock_audit_service.log_action.assert_called_once_with(
            action_type="episode_published",
            success=True,
            user_id=1,
            resource_type="episode",
            resource_id=1,
            action_details={
                "podcast_id": 1,
                "episode_title": "Test Episode",
                "tier": "pro",
                "admin_action": False
            },
            ip_address=mock.ANY,
            user_agent=mock.ANY
        )

    @pytest.mark.asyncio
    async def test_publish_rejected_free_user(self, mock_db, mock_tier_service):
        """
        RED: Test publish rejected for Free user.

        Given: Free user owns completed episode
        When: POST /episodes/{id}/publish
        Then: 403 Forbidden with tier restriction error
        """
        # Arrange
        user = User(user_id=1, email="free@example.com")
        episode = Episode(episode_id=1, podcast_id=1, status="completed")

        mock_db.execute.return_value.scalar_one_or_none.return_value = episode
        mock_tier_service.check_feature_access.return_value = False
        mock_tier_service.get_user_tier.return_value = "free"

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await publish_episode(
                episode_id=1,
                request=MagicMock(),
                db=mock_db,
                current_user=user,
                tier_service=mock_tier_service,
                audit_service=MagicMock()
            )

        assert exc_info.value.status_code == 403
        assert "TIER_RESTRICTION" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_publish_rejected_not_owner(self, mock_db):
        """
        RED: Test publish rejected for non-owner.

        Given: User does not own podcast
        When: POST /episodes/{id}/publish
        Then: 403 Forbidden
        """
        # Arrange
        user = User(user_id=1)
        podcast = Podcast(podcast_id=1, user_id=999)  # Different owner
        episode = Episode(episode_id=1, podcast_id=1, podcast=podcast)

        mock_db.execute.return_value.scalar_one_or_none.return_value = episode

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await publish_episode(
                episode_id=1,
                request=MagicMock(),
                db=mock_db,
                current_user=user,
                tier_service=MagicMock(),
                audit_service=MagicMock()
            )

        assert exc_info.value.status_code == 403
        assert "permission" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_publish_rejected_incomplete_episode(self, mock_db, mock_tier_service):
        """
        RED: Test publish rejected for incomplete episode.

        Given: Pro user owns episode with status = 'script_generation_started'
        When: POST /episodes/{id}/publish
        Then: 400 Bad Request with status error
        """
        # Arrange
        user = User(user_id=1)
        podcast = Podcast(podcast_id=1, user_id=1)
        episode = Episode(
            episode_id=1,
            podcast_id=1,
            podcast=podcast,
            status="script_generation_started"  # Not completed
        )

        mock_db.execute.return_value.scalar_one_or_none.return_value = episode
        mock_tier_service.check_feature_access.return_value = True

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await publish_episode(
                episode_id=1,
                request=MagicMock(),
                db=mock_db,
                current_user=user,
                tier_service=mock_tier_service,
                audit_service=MagicMock()
            )

        assert exc_info.value.status_code == 400
        assert "INVALID_STATUS" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_publish_idempotent_already_published(self, mock_db, mock_tier_service):
        """
        RED: Test idempotency when episode already published.

        Given: Episode is already published
        When: POST /episodes/{id}/publish
        Then: 200 OK with "already published" message (no error)
        """
        # Arrange
        user = User(user_id=1)
        podcast = Podcast(podcast_id=1, user_id=1)
        episode = Episode(
            episode_id=1,
            podcast_id=1,
            podcast=podcast,
            status="completed",
            is_public=True,  # Already published
            published_at=datetime(2025, 11, 20, 10, 0, 0)
        )

        mock_db.execute.return_value.scalar_one_or_none.return_value = episode
        mock_tier_service.check_feature_access.return_value = True

        # Act
        response = await publish_episode(
            episode_id=1,
            request=MagicMock(),
            db=mock_db,
            current_user=user,
            tier_service=mock_tier_service,
            audit_service=MagicMock()
        )

        # Assert
        assert response.is_public is True
        assert "already published" in response.message.lower()

    @pytest.mark.asyncio
    async def test_publish_episode_not_found(self, mock_db):
        """
        RED: Test 404 when episode doesn't exist.

        Given: Episode ID does not exist
        When: POST /episodes/{id}/publish
        Then: 404 Not Found
        """
        # Arrange
        mock_db.execute.return_value.scalar_one_or_none.return_value = None

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await publish_episode(
                episode_id=999,
                request=MagicMock(),
                db=mock_db,
                current_user=User(user_id=1),
                tier_service=MagicMock(),
                audit_service=MagicMock()
            )

        assert exc_info.value.status_code == 404


class TestUnpublishEndpoint:
    """Test suite for POST /episodes/{id}/unpublish"""

    @pytest.mark.asyncio
    async def test_unpublish_success_owner(self, mock_db, mock_audit_service):
        """
        RED: Test successful unpublish by owner.

        Given: User owns published episode
        When: POST /episodes/{id}/unpublish
        Then: Episode unpublished, audit log created, 200 OK
        """
        # Test implementation...

    @pytest.mark.asyncio
    async def test_unpublish_success_admin(self, mock_db, mock_audit_service):
        """
        RED: Test successful unpublish by admin.

        Given: Admin user (not owner) unpublishes episode
        When: POST /episodes/{id}/unpublish
        Then: Episode unpublished, audit log includes admin_action=true
        """
        # Test implementation...

    @pytest.mark.asyncio
    async def test_unpublish_rejected_not_owner_not_admin(self, mock_db):
        """
        RED: Test unpublish rejected for non-owner, non-admin.

        Given: User does not own episode and is not admin
        When: POST /episodes/{id}/unpublish
        Then: 403 Forbidden
        """
        # Test implementation...

    @pytest.mark.asyncio
    async def test_unpublish_idempotent_already_unpublished(self, mock_db):
        """
        RED: Test idempotency when episode already unpublished.

        Given: Episode is already private (is_public = false)
        When: POST /episodes/{id}/unpublish
        Then: 200 OK with "already unpublished" message
        """
        # Test implementation...


class TestGetEpisodeAccessControl:
    """Test suite for GET /episodes/{id} access control"""

    @pytest.mark.asyncio
    async def test_get_episode_owner_private(self, mock_db):
        """
        RED: Test owner can access their private episode.

        Given: User owns private episode
        When: GET /episodes/{id}
        Then: 200 OK with episode data
        """
        # Test implementation...

    @pytest.mark.asyncio
    async def test_get_episode_free_user_public(self, mock_db):
        """
        RED: Test Free user can access public episode.

        Given: Public episode exists, user is Free tier
        When: GET /episodes/{id}
        Then: 200 OK with episode data
        """
        # Test implementation...

    @pytest.mark.asyncio
    async def test_get_episode_free_user_private_rejected(self, mock_db):
        """
        RED: Test Free user cannot access private episode.

        Given: Private episode exists, user is not owner
        When: GET /episodes/{id}
        Then: 403 Forbidden
        """
        # Test implementation...


class TestListEpisodesFiltering:
    """Test suite for GET /podcasts/{id}/episodes filtering"""

    @pytest.mark.asyncio
    async def test_list_episodes_owner_all(self, mock_db):
        """
        RED: Test owner sees all episodes (public and private).

        Given: Podcast has 5 public and 3 private episodes
        When: GET /podcasts/{id}/episodes (owner)
        Then: Returns all 8 episodes
        """
        # Test implementation...

    @pytest.mark.asyncio
    async def test_list_episodes_non_owner_public_only(self, mock_db):
        """
        RED: Test non-owner sees only public episodes.

        Given: Podcast has 5 public and 3 private episodes
        When: GET /podcasts/{id}/episodes (non-owner)
        Then: Returns only 5 public episodes
        """
        # Test implementation...

    @pytest.mark.asyncio
    async def test_list_episodes_filter_is_public(self, mock_db):
        """
        RED: Test filtering by is_public parameter.

        Given: Podcast has 5 public and 3 private episodes
        When: GET /podcasts/{id}/episodes?is_public=true (owner)
        Then: Returns only 5 public episodes
        """
        # Test implementation...
```

### 5.3 Integration Tests Specification

**File**: `backend/tests/integration/api/v1/test_episodes_publishing_integration.py`

```python
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.episode import Episode
from backend.app.models.podcast import Podcast
from backend.app.models.user import User
from backend.app.models.billing import TierConfiguration, Subscription


class TestPublishIntegration:
    """Integration tests for publish endpoint with real database"""

    @pytest.mark.asyncio
    async def test_publish_full_workflow(
        self,
        client: AsyncClient,
        db: AsyncSession,
        pro_user_token: str
    ):
        """
        GREEN: Full publish workflow with real database.

        1. Create Pro user with subscription
        2. Create podcast owned by user
        3. Create completed episode
        4. Publish episode
        5. Verify episode is public
        6. Verify audit log created
        """
        # Test implementation with real DB...

    @pytest.mark.asyncio
    async def test_tier_service_integration(
        self,
        client: AsyncClient,
        db: AsyncSession,
        free_user_token: str
    ):
        """
        GREEN: Verify TierService integration rejects Free user.

        1. Create Free user (no subscription)
        2. Create completed episode owned by Free user
        3. Attempt to publish
        4. Verify 403 Forbidden with tier restriction
        """
        # Test implementation...

    @pytest.mark.asyncio
    async def test_audit_service_integration(
        self,
        client: AsyncClient,
        db: AsyncSession,
        pro_user_token: str
    ):
        """
        GREEN: Verify AuditService creates correct log entries.

        1. Publish episode
        2. Query audit_logs table
        3. Verify log entry has correct action_type, details, user_id
        """
        # Test implementation...
```

---

## 6. Error Handling

### 6.1 Error Response Format

All errors follow FastAPI standard HTTPException format:

```json
{
  "detail": "Error message" // Can be string or object
}
```

### 6.2 Error Codes

| HTTP Status | Error Code | Description | Action |
|-------------|------------|-------------|--------|
| 400 | `INVALID_STATUS` | Episode status not `completed` | Complete episode first |
| 400 | `ALREADY_PUBLISHED` | Episode already public | Idempotent, return success |
| 400 | `ALREADY_UNPUBLISHED` | Episode already private | Idempotent, return success |
| 401 | - | Not authenticated | Login required |
| 403 | `TIER_RESTRICTION` | Free tier user | Upgrade to Pro |
| 403 | - | Not owner/admin | Permission denied |
| 404 | - | Episode not found | Check episode ID |
| 429 | - | Rate limit exceeded | Wait and retry |

---

## 7. Security Considerations

### 7.1 SQL Injection Prevention
- ✅ All queries use SQLAlchemy ORM (parameterized)
- ✅ No raw SQL with user input
- ✅ Episode ID validated as integer

### 7.2 Access Control
- ✅ JWT authentication required for all endpoints
- ✅ Ownership verification before publish/unpublish
- ✅ Tier verification before publish
- ✅ Admin check for unpublish

### 7.3 Rate Limiting
- ✅ 10 requests/minute for publish/unpublish (prevent abuse)
- ✅ Standard rate limits for get/list endpoints

### 7.4 Audit Trail
- ✅ All publish/unpublish actions logged
- ✅ Admin actions tracked separately
- ✅ IP address and user agent recorded

---

## 8. Performance Considerations

### 8.1 Database Queries
- ✅ Use joins to fetch podcast relationship (avoid N+1)
- ✅ Use partial indexes for public episode queries
- ✅ Pagination for list endpoints (max 50 per page)

### 8.2 Expected Performance
- **Publish/Unpublish**: <100ms (single row update + audit log)
- **Get Episode**: <50ms (single row with joins)
- **List Episodes**: <100ms (paginated query with index)

### 8.3 Caching (Future)
- Consider caching public episode list (F026)
- No caching needed for F025 (mutation-heavy)

---

## 9. Rollback Strategy

### 9.1 Deployment Rollback
- **Database**: Revert migration (loses publishing data)
- **Backend**: Redeploy previous version
- **Frontend**: Redeploy previous version (backwards compatible)

### 9.2 Feature Flag (Future)
- Add `FEATURE_PUBLIC_PUBLISHING_ENABLED` env var
- Disable endpoints if flag is false
- Allows quick rollback without code deployment

---

## 10. Documentation

### 10.1 OpenAPI Documentation
- FastAPI auto-generates OpenAPI spec at `/docs`
- Endpoint descriptions, parameters, responses documented in code
- Example requests/responses in docstrings

### 10.2 Internal Documentation
- Update `docs/api-design.md` with new endpoints
- Update `docs/TESTING_STRATEGY.md` with test examples

---

## 11. Checklist

### Implementation
- [ ] Add `publish_episode()` endpoint with tier + ownership checks
- [ ] Add `unpublish_episode()` endpoint with owner/admin checks
- [ ] Update `get_episode()` with public access control
- [ ] Update `list_episodes()` with is_public filtering
- [ ] Integrate TierService for feature gate checking
- [ ] Integrate AuditService for action logging
- [ ] Add rate limiting to publish/unpublish endpoints

### Testing (TDD)
- [ ] Write failing unit tests for publish endpoint (6 tests)
- [ ] Write failing unit tests for unpublish endpoint (4 tests)
- [ ] Write failing unit tests for access control (3 tests)
- [ ] Write failing unit tests for filtering (3 tests)
- [ ] Implement endpoints to pass tests
- [ ] Write integration tests with real database (3 tests)
- [ ] Verify 80%+ code coverage

### Documentation
- [ ] Update OpenAPI spec (auto-generated)
- [ ] Update `docs/api-design.md`
- [ ] Update `docs/TESTING_STRATEGY.md`

### Review
- [ ] Code review (SOLID principles, security, performance)
- [ ] Test coverage verification
- [ ] Integration testing
- [ ] Security audit

---

## 12. References

### Related Documents
- **Overview**: `DD-F025-Overview.md`
- **Database**: `DD-F025-Database.md`
- **Frontend**: `DD-F025-Frontend.md`

### Implementation Prompts
- `F025-Backend-Implementation-Prompt.md`
- `F025-Backend-Code-Review-Prompt.md`
- `F025-Backend-Code-Fix-Prompt.md`

### Existing Code
- `backend/app/services/tier_service.py` - Tier checking
- `backend/app/services/audit_service.py` - Audit logging
- `backend/app/api/v1/episodes.py` - Existing episode endpoints

---

**Document Version**: 1.0
**Approved By**: [Pending]
**Date**: 2025-11-20
