# DD-F005 Phase 2 Step 3: Episodes CRUD - Backend Implementation

**Document ID**: `DD-F005-Admin-Phase2-Step3-Episodes-CRUD-Backend`
**Phase**: 2 - Content Management
**Module**: Episodes CRUD (DEV03)
**Component**: Backend (FastAPI)
**Developer**: DEV03
**Created**: 2025-11-07
**Last Updated**: 2025-11-07

---

## Table of Contents

1. [Overview](#overview)
2. [Episode State Machine](#episode-state-machine)
3. [Database Schema](#database-schema)
4. [Pydantic Schemas](#pydantic-schemas)
5. [API Endpoints](#api-endpoints)
6. [Service Layer](#service-layer)
7. [State Transition Logic](#state-transition-logic)
8. [Retry Mechanism](#retry-mechanism)
9. [Audit Logging](#audit-logging)
10. [Error Handling](#error-handling)
11. [TDD Plan](#tdd-plan)
12. [Testing Strategy](#testing-strategy)
13. [Integration](#integration)
14. [Success Criteria](#success-criteria)

---

## Overview

### Purpose

Backend API implementation for Episodes CRUD operations within the PodForger admin panel. This module provides comprehensive episode lifecycle management including:

- Episode creation and metadata management
- State machine-driven workflow tracking (11 states)
- Manual state transitions with reason logging
- Retry logic for failed episodes
- Bulk operations for efficient batch processing
- Complete audit trail for compliance and debugging

### Scope

**In Scope**:
- ✅ 7 RESTful API endpoints for episode management
- ✅ Episode state machine with 11 states and transition validation
- ✅ Manual state transitions with reason tracking
- ✅ Retry mechanism for failed episodes (reset to pending)
- ✅ Single and bulk delete operations
- ✅ Bulk state update operations
- ✅ Comprehensive audit logging for all operations
- ✅ Pydantic validation for all requests/responses
- ✅ Authorization via `require_admin` dependency
- ✅ Structured logging with contextual information
- ✅ 25 unit tests with 80%+ coverage

**Out of Scope**:
- ❌ Episode generation logic (separate service)
- ❌ Audio processing and concatenation
- ❌ RSS article classification
- ❌ Topic generation
- ❌ Script writing
- ❌ Frontend components (see Phase 2 Step 4)
- ❌ Real-time status updates via WebSocket
- ❌ Episode scheduling (handled by scheduler service)

### Goals

1. **State Management**: Implement robust state machine with validation
2. **Manual Control**: Enable admin manual intervention at any workflow stage
3. **Error Recovery**: Provide retry mechanism for failed episodes
4. **Audit Compliance**: Log all operations with user attribution
5. **Bulk Efficiency**: Support batch operations for operational efficiency
6. **Data Integrity**: Ensure valid state transitions and referential integrity
7. **Observability**: Structured logging for debugging and monitoring

### Architecture Context

```
┌─────────────────────────────────────────────────────────┐
│                    Admin Frontend                       │
│              (React-Admin Components)                   │
└────────────────────┬────────────────────────────────────┘
                     │ HTTP/REST
                     ▼
┌─────────────────────────────────────────────────────────┐
│                FastAPI Backend                          │
│  ┌──────────────────────────────────────────────────┐  │
│  │  Episodes Router (/admin/episodes)               │  │
│  │  - require_admin authentication                  │  │
│  │  - Pydantic request validation                   │  │
│  │  - State machine enforcement                     │  │
│  └───────────┬──────────────────────────────────────┘  │
│              │                                          │
│  ┌───────────▼──────────────────────────────────────┐  │
│  │  EpisodeService (business logic)                 │  │
│  │  - State transition validation                   │  │
│  │  - Retry logic                                   │  │
│  │  - Bulk operations                               │  │
│  └───────────┬──────────────────────────────────────┘  │
│              │                                          │
│  ┌───────────▼──────────────────────────────────────┐  │
│  │  Database (SQLAlchemy ORM)                       │  │
│  │  - episodes table                                │  │
│  │  - audit_logs table                              │  │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

---

## Episode State Machine

### State Diagram

```
                    ┌──────────┐
                    │ pending  │ ◄────────────┐ (retry)
                    └────┬─────┘              │
                         │                    │
                         ▼                    │
              ┌──────────────────┐            │
              │generating_content│            │
              └────┬─────────────┘            │
                   │                          │
                   ▼                          │
           ┌──────────────────┐               │
           │generating_topics │               │
           └────┬─────────────┘               │
                │                             │
                ▼                             │
        ┌───────────────┐                     │
        │writing_script │                     │
        └───────┬───────┘                     │
                │                             │
                ▼                             │
       ┌────────────────┐                     │
       │generating_audio│                     │
       └───────┬────────┘                     │
               │                              │
               ▼                              │
      ┌─────────────────┐                     │
      │processing_audio │                     │
      └───────┬─────────┘                     │
              │                               │
              ▼                               │
    ┌────────────────────┐                    │
    │concatenating_audio │                    │
    └──────┬─────────────┘                    │
           │                                  │
           ▼                                  │
      ┌──────────┐                            │
      │completed │                            │
      └──────────┘                            │
                                              │
         ┌────────┐                           │
         │ failed │ ──────────────────────────┘
         └────────┘

    Manual transitions allowed:
    - Any state → cancelled
    - Any state → failed
    - pending → any state (admin override)
    - completed → archived
```

### State Definitions

| State | Description | Next Valid States | Can Retry? |
|-------|-------------|-------------------|------------|
| `pending` | Episode created, awaiting processing | All states (admin override) | ❌ No |
| `generating_content` | Fetching RSS articles | `generating_topics`, `failed`, `cancelled` | ❌ No |
| `generating_topics` | LLM extracting topics | `writing_script`, `failed`, `cancelled` | ❌ No |
| `writing_script` | LLM generating scripts | `generating_audio`, `failed`, `cancelled` | ❌ No |
| `generating_audio` | TTS synthesis | `processing_audio`, `failed`, `cancelled` | ❌ No |
| `processing_audio` | Audio normalization | `concatenating_audio`, `failed`, `cancelled` | ❌ No |
| `concatenating_audio` | Final audio assembly | `completed`, `failed`, `cancelled` | ❌ No |
| `completed` | Episode ready | `archived` | ❌ No |
| `failed` | Error occurred | `pending` (via retry) | ✅ Yes |
| `cancelled` | Admin cancelled | None | ❌ No |
| `archived` | Soft deleted | None | ❌ No |

### State Transition Rules

1. **Sequential Progression**: Normal workflow follows linear progression (pending → ... → completed)
2. **Admin Override**: Admin can manually transition `pending` to ANY state (skip steps if needed)
3. **Error States**: Any state can transition to `failed` or `cancelled`
4. **Retry Logic**: Only `failed` state can retry to `pending`
5. **Archival**: Only `completed` episodes can be archived
6. **Immutable End States**: `cancelled` and `archived` are terminal (no further transitions)

### Transition Validation

```python
# Valid state transitions mapping
VALID_TRANSITIONS = {
    "pending": ["generating_content", "generating_topics", "writing_script",
                "generating_audio", "processing_audio", "concatenating_audio",
                "completed", "failed", "cancelled"],  # Admin can skip steps
    "generating_content": ["generating_topics", "failed", "cancelled"],
    "generating_topics": ["writing_script", "failed", "cancelled"],
    "writing_script": ["generating_audio", "failed", "cancelled"],
    "generating_audio": ["processing_audio", "failed", "cancelled"],
    "processing_audio": ["concatenating_audio", "failed", "cancelled"],
    "concatenating_audio": ["completed", "failed", "cancelled"],
    "completed": ["archived"],
    "failed": ["pending"],  # Via retry only
    "cancelled": [],  # Terminal state
    "archived": []   # Terminal state
}
```

---

## Database Schema

### Episodes Table

```sql
CREATE TABLE episodes (
    id SERIAL PRIMARY KEY,
    podcast_id INTEGER NOT NULL REFERENCES podcasts(id) ON DELETE CASCADE,
    episode_date DATE NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    error_message TEXT,
    audio_file_path VARCHAR(500),
    duration_seconds INTEGER,
    file_size_bytes BIGINT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT check_status CHECK (status IN (
        'pending', 'generating_content', 'generating_topics',
        'writing_script', 'generating_audio', 'processing_audio',
        'concatenating_audio', 'completed', 'failed', 'cancelled', 'archived'
    )),

    UNIQUE (podcast_id, episode_date)
);

CREATE INDEX idx_episodes_podcast_id ON episodes(podcast_id);
CREATE INDEX idx_episodes_status ON episodes(status);
CREATE INDEX idx_episodes_episode_date ON episodes(episode_date);
```

### Related Tables

- **`podcasts`**: Parent podcast configuration
- **`episode_segments`**: Individual audio segments (intro, news, topics, outro)
- **`episode_topics`**: Topics assigned to episode
- **`audit_logs`**: Operation audit trail

---

## Pydantic Schemas

### File: `backend/app/schemas/admin/episodes.py`

```python
"""
Pydantic schemas for Episodes CRUD API.

All request/response schemas with validation rules for the Episodes
admin endpoints. Enforces data integrity at API boundary.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator, ConfigDict
import re


class EpisodeCreateRequest(BaseModel):
    """Request schema for creating new episode"""

    podcast_id: int = Field(
        ...,
        description="Podcast ID to create episode for",
        gt=0,
        example=123
    )
    episode_date: str = Field(
        ...,
        description="Episode date in YYYY-MM-DD format",
        pattern=r"^\d{4}-\d{2}-\d{2}$",
        example="2025-11-07"
    )
    status: str = Field(
        default="pending",
        description="Initial episode status",
        pattern="^(pending|generating_content)$"
    )

    @field_validator('episode_date')
    @classmethod
    def validate_date_format(cls, v: str) -> str:
        """Validate date is in correct format and is valid date"""
        from datetime import datetime
        try:
            datetime.strptime(v, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Invalid date format or date value")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "podcast_id": 123,
                "episode_date": "2025-11-07",
                "status": "pending"
            }
        }
    )


class EpisodeUpdateRequest(BaseModel):
    """Request schema for updating episode metadata"""

    episode_date: Optional[str] = Field(
        None,
        description="New episode date in YYYY-MM-DD format",
        pattern=r"^\d{4}-\d{2}-\d{2}$"
    )
    status: Optional[str] = Field(
        None,
        description="New status (use state transition endpoint for workflow changes)"
    )
    error_message: Optional[str] = Field(
        None,
        description="Error message (system use only)",
        max_length=1000
    )

    @field_validator('episode_date')
    @classmethod
    def validate_date_format(cls, v: Optional[str]) -> Optional[str]:
        """Validate date format if provided"""
        if v is not None:
            from datetime import datetime
            try:
                datetime.strptime(v, "%Y-%m-%d")
            except ValueError:
                raise ValueError("Invalid date format or date value")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "episode_date": "2025-11-08"
            }
        }
    )


class StateTransitionRequest(BaseModel):
    """Request schema for manual state transitions"""

    new_state: str = Field(
        ...,
        description="Target state to transition to",
        pattern="^(pending|generating_content|generating_topics|writing_script|"
                "generating_audio|processing_audio|concatenating_audio|"
                "completed|failed|cancelled|archived)$"
    )
    reason: Optional[str] = Field(
        None,
        description="Reason for manual state transition",
        max_length=500,
        example="Manually restarting due to infrastructure issue"
    )

    @field_validator('new_state')
    @classmethod
    def validate_state(cls, v: str) -> str:
        """Validate state is in allowed list"""
        valid_states = [
            'pending', 'generating_content', 'generating_topics',
            'writing_script', 'generating_audio', 'processing_audio',
            'concatenating_audio', 'completed', 'failed', 'cancelled', 'archived'
        ]
        if v not in valid_states:
            raise ValueError(f"Invalid state. Must be one of: {', '.join(valid_states)}")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "new_state": "pending",
                "reason": "Manually resetting after infrastructure upgrade"
            }
        }
    )


class BulkStateUpdateRequest(BaseModel):
    """Request schema for bulk state updates"""

    episode_ids: List[int] = Field(
        ...,
        description="List of episode IDs to update",
        min_length=1,
        max_length=100,
        example=[1, 2, 3, 4, 5]
    )
    new_state: str = Field(
        ...,
        description="Target state for all episodes",
        pattern="^(cancelled|archived|pending|failed)$"
    )
    reason: Optional[str] = Field(
        None,
        description="Reason for bulk state change",
        max_length=500,
        example="Archiving old episodes after content review"
    )

    @field_validator('episode_ids')
    @classmethod
    def validate_episode_ids(cls, v: List[int]) -> List[int]:
        """Validate all IDs are positive integers"""
        if not all(id > 0 for id in v):
            raise ValueError("All episode IDs must be positive integers")
        if len(v) != len(set(v)):
            raise ValueError("Episode IDs must be unique")
        return v

    @field_validator('new_state')
    @classmethod
    def validate_bulk_state(cls, v: str) -> str:
        """Validate state is allowed for bulk operations"""
        # Bulk operations limited to safe states
        allowed_bulk_states = ['cancelled', 'archived', 'pending', 'failed']
        if v not in allowed_bulk_states:
            raise ValueError(
                f"Bulk updates only allowed for: {', '.join(allowed_bulk_states)}"
            )
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "episode_ids": [10, 11, 12],
                "new_state": "archived",
                "reason": "Archiving episodes from old podcast version"
            }
        }
    )


class BulkDeleteRequest(BaseModel):
    """Request schema for bulk delete operations"""

    episode_ids: List[int] = Field(
        ...,
        description="List of episode IDs to delete",
        min_length=1,
        max_length=100
    )

    @field_validator('episode_ids')
    @classmethod
    def validate_episode_ids(cls, v: List[int]) -> List[int]:
        """Validate all IDs are positive and unique"""
        if not all(id > 0 for id in v):
            raise ValueError("All episode IDs must be positive integers")
        if len(v) != len(set(v)):
            raise ValueError("Episode IDs must be unique")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "episode_ids": [5, 6, 7]
            }
        }
    )


class EpisodeResponse(BaseModel):
    """Response schema for episode data"""

    id: int = Field(..., description="Episode ID")
    podcast_id: int = Field(..., description="Parent podcast ID")
    episode_date: str = Field(..., description="Episode date (YYYY-MM-DD)")
    status: str = Field(..., description="Current episode status")
    error_message: Optional[str] = Field(None, description="Error details if failed")
    audio_file_path: Optional[str] = Field(None, description="Path to final audio file")
    duration_seconds: Optional[int] = Field(None, description="Audio duration in seconds")
    file_size_bytes: Optional[int] = Field(None, description="Audio file size in bytes")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 456,
                "podcast_id": 123,
                "episode_date": "2025-11-07",
                "status": "completed",
                "error_message": None,
                "audio_file_path": "/storage/episodes/456/final.mp3",
                "duration_seconds": 900,
                "file_size_bytes": 14500000,
                "created_at": "2025-11-07T08:00:00Z",
                "updated_at": "2025-11-07T09:30:00Z"
            }
        }
    )


class EpisodeListResponse(BaseModel):
    """Response schema for episode list with pagination"""

    data: List[EpisodeResponse] = Field(..., description="List of episodes")
    total: int = Field(..., description="Total episode count")
    page: int = Field(..., description="Current page number (0-indexed)")
    page_size: int = Field(..., description="Items per page")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "data": [],  # List of EpisodeResponse objects
                "total": 150,
                "page": 0,
                "page_size": 25
            }
        }
    )


class BulkOperationResponse(BaseModel):
    """Response schema for bulk operations"""

    success: bool = Field(..., description="Operation success status")
    affected_count: int = Field(..., description="Number of episodes affected")
    episode_ids: List[int] = Field(..., description="IDs of affected episodes")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "affected_count": 5,
                "episode_ids": [10, 11, 12, 13, 14]
            }
        }
    )


class StateTransitionResponse(BaseModel):
    """Response schema for state transition operations"""

    episode: EpisodeResponse = Field(..., description="Updated episode data")
    previous_state: str = Field(..., description="State before transition")
    transition_reason: Optional[str] = Field(None, description="Reason for transition")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "episode": {},  # EpisodeResponse object
                "previous_state": "failed",
                "transition_reason": "Manually retrying after LLM service restoration"
            }
        }
    )
```

---

## API Endpoints

### File: `backend/app/api/v1/admin/episodes.py`

```python
"""
Episodes CRUD API endpoints for admin panel.

Provides RESTful API for episode management with state machine enforcement,
manual transitions, retry logic, and bulk operations.

All endpoints require admin authentication via require_admin dependency.
All operations are logged to audit_logs table.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, update, func, and_, or_
from sqlalchemy.orm import selectinload
from typing import List, Optional
from datetime import datetime
import structlog

from app.core.database import get_db
from app.core.auth import require_admin
from app.models.user import User
from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.audit_log import AuditLog
from app.schemas.admin.episodes import (
    EpisodeCreateRequest,
    EpisodeUpdateRequest,
    StateTransitionRequest,
    BulkStateUpdateRequest,
    BulkDeleteRequest,
    EpisodeResponse,
    EpisodeListResponse,
    BulkOperationResponse,
    StateTransitionResponse,
)
from app.services.episode_state_service import EpisodeStateService

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/admin/episodes", tags=["admin-episodes"])


# ========================================================================
# 1. CREATE EPISODE
# ========================================================================

@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=EpisodeResponse,
    summary="Create new episode",
    description="""
    Create a new episode for specified podcast and date.

    **Initial State**:
    - Defaults to 'pending' (awaiting processing)
    - Can specify 'generating_content' to start immediately

    **Validation**:
    - Podcast must exist
    - Date must be valid YYYY-MM-DD format
    - Unique constraint on (podcast_id, episode_date)

    **Audit**: Creates audit log entry with episode_id
    """
)
async def create_episode(
    request: EpisodeCreateRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> EpisodeResponse:
    """Create new episode for podcast"""

    # Validate podcast exists
    stmt = select(Podcast).where(Podcast.id == request.podcast_id)
    result = await session.execute(stmt)
    podcast = result.scalar_one_or_none()

    if not podcast:
        logger.warning(
            "episode_create_failed_podcast_not_found",
            podcast_id=request.podcast_id,
            admin_id=admin.id
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Podcast with ID {request.podcast_id} not found"
        )

    # Check for duplicate (podcast_id, episode_date)
    stmt = select(Episode).where(
        and_(
            Episode.podcast_id == request.podcast_id,
            Episode.episode_date == request.episode_date
        )
    )
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing:
        logger.warning(
            "episode_create_failed_duplicate",
            podcast_id=request.podcast_id,
            episode_date=request.episode_date,
            existing_episode_id=existing.id,
            admin_id=admin.id
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Episode already exists for podcast {request.podcast_id} on {request.episode_date}"
        )

    # Create episode
    episode = Episode(
        podcast_id=request.podcast_id,
        episode_date=request.episode_date,
        status=request.status
    )

    session.add(episode)
    await session.flush()  # Get ID before commit

    # Audit log
    audit_log = AuditLog(
        user_id=admin.id,
        action_type="create_episode",
        resource_type="episode",
        resource_id=episode.id,
        details={
            "podcast_id": request.podcast_id,
            "episode_date": request.episode_date,
            "initial_status": request.status
        }
    )
    session.add(audit_log)

    await session.commit()
    await session.refresh(episode)

    logger.info(
        "episode_created",
        episode_id=episode.id,
        podcast_id=request.podcast_id,
        episode_date=request.episode_date,
        status=request.status,
        admin_id=admin.id
    )

    return EpisodeResponse.model_validate(episode)


# ========================================================================
# 2. LIST EPISODES (with filters and pagination)
# ========================================================================

@router.get(
    "",
    response_model=EpisodeListResponse,
    summary="List episodes with filters",
    description="""
    Retrieve paginated list of episodes with optional filters.

    **Filters**:
    - podcast_id: Filter by podcast
    - status: Filter by episode status
    - date_from/date_to: Filter by date range

    **Pagination**:
    - page: Zero-indexed page number (default: 0)
    - page_size: Items per page (default: 25, max: 100)

    **Sorting**: By episode_date DESC (newest first)
    """
)
async def list_episodes(
    podcast_id: Optional[int] = Query(None, description="Filter by podcast ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    date_from: Optional[str] = Query(None, description="Filter from date (YYYY-MM-DD)"),
    date_to: Optional[str] = Query(None, description="Filter to date (YYYY-MM-DD)"),
    page: int = Query(0, ge=0, description="Page number (0-indexed)"),
    page_size: int = Query(25, ge=1, le=100, description="Items per page"),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> EpisodeListResponse:
    """List episodes with filters and pagination"""

    # Build query
    stmt = select(Episode)

    # Apply filters
    if podcast_id is not None:
        stmt = stmt.where(Episode.podcast_id == podcast_id)

    if status is not None:
        stmt = stmt.where(Episode.status == status)

    if date_from is not None:
        stmt = stmt.where(Episode.episode_date >= date_from)

    if date_to is not None:
        stmt = stmt.where(Episode.episode_date <= date_to)

    # Get total count
    count_stmt = select(func.count()).select_from(stmt.subquery())
    count_result = await session.execute(count_stmt)
    total = count_result.scalar()

    # Apply sorting and pagination
    stmt = stmt.order_by(Episode.episode_date.desc())
    stmt = stmt.offset(page * page_size).limit(page_size)

    # Execute query
    result = await session.execute(stmt)
    episodes = result.scalars().all()

    logger.info(
        "episodes_listed",
        podcast_id=podcast_id,
        status=status,
        page=page,
        page_size=page_size,
        total=total,
        returned=len(episodes),
        admin_id=admin.id
    )

    return EpisodeListResponse(
        data=[EpisodeResponse.model_validate(ep) for ep in episodes],
        total=total,
        page=page,
        page_size=page_size
    )


# ========================================================================
# 3. GET EPISODE BY ID
# ========================================================================

@router.get(
    "/{episode_id}",
    response_model=EpisodeResponse,
    summary="Get episode details",
    description="Retrieve detailed information for specific episode by ID"
)
async def get_episode(
    episode_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> EpisodeResponse:
    """Get episode by ID"""

    stmt = select(Episode).where(Episode.id == episode_id)
    result = await session.execute(stmt)
    episode = result.scalar_one_or_none()

    if not episode:
        logger.warning(
            "episode_not_found",
            episode_id=episode_id,
            admin_id=admin.id
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Episode with ID {episode_id} not found"
        )

    logger.info(
        "episode_retrieved",
        episode_id=episode_id,
        status=episode.status,
        admin_id=admin.id
    )

    return EpisodeResponse.model_validate(episode)


# ========================================================================
# 4. UPDATE EPISODE
# ========================================================================

@router.put(
    "/{episode_id}",
    response_model=EpisodeResponse,
    summary="Update episode metadata",
    description="""
    Update episode metadata (date, status, error message).

    **Note**: For state transitions in workflow, use the state transition
    endpoint instead for proper validation and audit logging.

    **Audit**: Creates audit log entry with changed fields
    """
)
async def update_episode(
    episode_id: int,
    request: EpisodeUpdateRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> EpisodeResponse:
    """Update episode metadata"""

    # Get existing episode
    stmt = select(Episode).where(Episode.id == episode_id)
    result = await session.execute(stmt)
    episode = result.scalar_one_or_none()

    if not episode:
        logger.warning(
            "episode_update_failed_not_found",
            episode_id=episode_id,
            admin_id=admin.id
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Episode with ID {episode_id} not found"
        )

    # Track changes for audit log
    changes = {}

    # Update fields if provided
    if request.episode_date is not None:
        changes["episode_date"] = {
            "old": episode.episode_date,
            "new": request.episode_date
        }
        episode.episode_date = request.episode_date

    if request.status is not None:
        changes["status"] = {
            "old": episode.status,
            "new": request.status
        }
        episode.status = request.status

    if request.error_message is not None:
        changes["error_message"] = {
            "old": episode.error_message,
            "new": request.error_message
        }
        episode.error_message = request.error_message

    episode.updated_at = datetime.utcnow()

    # Audit log
    audit_log = AuditLog(
        user_id=admin.id,
        action_type="update_episode",
        resource_type="episode",
        resource_id=episode.id,
        details={"changes": changes}
    )
    session.add(audit_log)

    await session.commit()
    await session.refresh(episode)

    logger.info(
        "episode_updated",
        episode_id=episode_id,
        changes=list(changes.keys()),
        admin_id=admin.id
    )

    return EpisodeResponse.model_validate(episode)


# ========================================================================
# 5. MANUAL STATE TRANSITION
# ========================================================================

@router.put(
    "/{episode_id}/state",
    response_model=StateTransitionResponse,
    summary="Manual state transition",
    description="""
    Manually transition episode to new state with reason tracking.

    **State Machine Rules**:
    - pending: Can transition to any state (admin override)
    - failed: Can only transition to pending (via retry)
    - completed: Can only transition to archived
    - cancelled/archived: Terminal states (no transitions)

    **Validation**: Enforces valid state transitions

    **Audit**: Logs old state, new state, and reason
    """
)
async def transition_state(
    episode_id: int,
    request: StateTransitionRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> StateTransitionResponse:
    """Manually transition episode state with validation"""

    # Get episode
    stmt = select(Episode).where(Episode.id == episode_id)
    result = await session.execute(stmt)
    episode = result.scalar_one_or_none()

    if not episode:
        logger.warning(
            "state_transition_failed_not_found",
            episode_id=episode_id,
            admin_id=admin.id
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Episode with ID {episode_id} not found"
        )

    old_state = episode.status

    # Validate transition using service
    try:
        EpisodeStateService.validate_transition(old_state, request.new_state)
    except ValueError as e:
        logger.warning(
            "state_transition_invalid",
            episode_id=episode_id,
            old_state=old_state,
            new_state=request.new_state,
            error=str(e),
            admin_id=admin.id
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    # Perform transition
    episode.status = request.new_state
    episode.updated_at = datetime.utcnow()

    # Clear error message if transitioning away from failed
    if old_state == "failed" and request.new_state != "failed":
        episode.error_message = None

    # Audit log with detailed transition info
    audit_log = AuditLog(
        user_id=admin.id,
        action_type="episode_state_transition",
        resource_type="episode",
        resource_id=episode.id,
        details={
            "old_state": old_state,
            "new_state": request.new_state,
            "reason": request.reason,
            "manual_transition": True
        }
    )
    session.add(audit_log)

    await session.commit()
    await session.refresh(episode)

    logger.info(
        "episode_state_transitioned",
        episode_id=episode_id,
        old_state=old_state,
        new_state=request.new_state,
        reason=request.reason,
        admin_id=admin.id
    )

    return StateTransitionResponse(
        episode=EpisodeResponse.model_validate(episode),
        previous_state=old_state,
        transition_reason=request.reason
    )


# ========================================================================
# 6. RETRY FAILED EPISODE
# ========================================================================

@router.post(
    "/{episode_id}/retry",
    response_model=StateTransitionResponse,
    summary="Retry failed episode",
    description="""
    Retry failed episode by resetting to pending state.

    **Requirements**:
    - Episode must be in 'failed' status
    - Clears error_message
    - Resets to 'pending' for reprocessing

    **Side Effects**:
    - May trigger episode generation workflow (if auto-processing enabled)
    - Can be enqueued to task queue for background processing

    **Audit**: Logs retry action with previous error details
    """
)
async def retry_episode(
    episode_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> StateTransitionResponse:
    """Retry failed episode generation"""

    # Get episode
    stmt = select(Episode).where(Episode.id == episode_id)
    result = await session.execute(stmt)
    episode = result.scalar_one_or_none()

    if not episode:
        logger.warning(
            "retry_failed_not_found",
            episode_id=episode_id,
            admin_id=admin.id
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Episode with ID {episode_id} not found"
        )

    # Validate current state
    if episode.status != "failed":
        logger.warning(
            "retry_invalid_state",
            episode_id=episode_id,
            current_status=episode.status,
            admin_id=admin.id
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only failed episodes can be retried (current status: {episode.status})"
        )

    old_state = episode.status
    old_error = episode.error_message

    # Reset to pending
    episode.status = "pending"
    episode.error_message = None
    episode.updated_at = datetime.utcnow()

    # Audit log
    audit_log = AuditLog(
        user_id=admin.id,
        action_type="episode_retry",
        resource_type="episode",
        resource_id=episode.id,
        details={
            "old_state": old_state,
            "new_state": "pending",
            "previous_error": old_error,
            "retry_action": True
        }
    )
    session.add(audit_log)

    await session.commit()
    await session.refresh(episode)

    # TODO: Enqueue to task queue for reprocessing
    # await task_queue.enqueue("episode_generation", episode_id=episode.id)

    logger.info(
        "episode_retried",
        episode_id=episode_id,
        previous_error=old_error,
        admin_id=admin.id
    )

    return StateTransitionResponse(
        episode=EpisodeResponse.model_validate(episode),
        previous_state=old_state,
        transition_reason="Admin-initiated retry from failed state"
    )


# ========================================================================
# 7. DELETE EPISODE
# ========================================================================

@router.delete(
    "/{episode_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete episode",
    description="""
    Delete episode by ID (hard delete).

    **Cascade Effects**:
    - Deletes associated episode_segments
    - Deletes associated episode_topics
    - Audio files NOT automatically deleted (manual cleanup required)

    **Warning**: This is a hard delete. Consider using state transition
    to 'archived' for soft delete instead.

    **Audit**: Creates audit log entry with episode details
    """
)
async def delete_episode(
    episode_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> None:
    """Delete episode by ID"""

    # Get episode for audit log before deletion
    stmt = select(Episode).where(Episode.id == episode_id)
    result = await session.execute(stmt)
    episode = result.scalar_one_or_none()

    if not episode:
        logger.warning(
            "delete_failed_not_found",
            episode_id=episode_id,
            admin_id=admin.id
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Episode with ID {episode_id} not found"
        )

    # Capture details for audit log
    episode_details = {
        "podcast_id": episode.podcast_id,
        "episode_date": episode.episode_date,
        "status": episode.status,
        "audio_file_path": episode.audio_file_path
    }

    # Delete episode (cascade deletes segments and topics)
    await session.delete(episode)

    # Audit log
    audit_log = AuditLog(
        user_id=admin.id,
        action_type="delete_episode",
        resource_type="episode",
        resource_id=episode_id,
        details=episode_details
    )
    session.add(audit_log)

    await session.commit()

    logger.info(
        "episode_deleted",
        episode_id=episode_id,
        podcast_id=episode_details["podcast_id"],
        admin_id=admin.id
    )


# ========================================================================
# 8. BULK DELETE EPISODES
# ========================================================================

@router.post(
    "/bulk-delete",
    response_model=BulkOperationResponse,
    summary="Bulk delete episodes",
    description="""
    Delete multiple episodes in single operation.

    **Limits**: Maximum 100 episodes per request

    **Validation**:
    - All episode IDs must exist
    - Fails if any episode not found

    **Audit**: Creates separate audit log entry for each deleted episode
    """
)
async def bulk_delete_episodes(
    request: BulkDeleteRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> BulkOperationResponse:
    """Bulk delete multiple episodes"""

    episode_ids = request.episode_ids

    # Verify all episodes exist
    stmt = select(Episode.id).where(Episode.id.in_(episode_ids))
    result = await session.execute(stmt)
    existing_ids = {row[0] for row in result.all()}

    missing_ids = set(episode_ids) - existing_ids
    if missing_ids:
        logger.warning(
            "bulk_delete_failed_missing_episodes",
            missing_ids=list(missing_ids),
            admin_id=admin.id
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Episodes not found: {list(missing_ids)}"
        )

    # Delete episodes
    delete_stmt = delete(Episode).where(Episode.id.in_(episode_ids))
    result = await session.execute(delete_stmt)
    deleted_count = result.rowcount

    # Create audit log for each deletion
    for episode_id in episode_ids:
        audit_log = AuditLog(
            user_id=admin.id,
            action_type="bulk_delete_episode",
            resource_type="episode",
            resource_id=episode_id,
            details={"bulk_operation": True, "total_deleted": deleted_count}
        )
        session.add(audit_log)

    await session.commit()

    logger.info(
        "episodes_bulk_deleted",
        count=deleted_count,
        episode_ids=episode_ids,
        admin_id=admin.id
    )

    return BulkOperationResponse(
        success=True,
        affected_count=deleted_count,
        episode_ids=episode_ids
    )


# ========================================================================
# 9. BULK STATE UPDATE
# ========================================================================

@router.post(
    "/bulk-state",
    response_model=BulkOperationResponse,
    summary="Bulk update episode states",
    description="""
    Update state for multiple episodes in single operation.

    **Allowed States**:
    - cancelled (safe for bulk)
    - archived (safe for bulk)
    - pending (reset operations)
    - failed (mark as failed)

    **Validation**:
    - All episodes must exist
    - State must be in allowed list for bulk operations

    **Audit**: Creates audit log entry for each updated episode with reason
    """
)
async def bulk_state_update(
    request: BulkStateUpdateRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> BulkOperationResponse:
    """Bulk update episode states"""

    episode_ids = request.episode_ids

    # Verify all episodes exist
    stmt = select(Episode.id).where(Episode.id.in_(episode_ids))
    result = await session.execute(stmt)
    existing_ids = {row[0] for row in result.all()}

    missing_ids = set(episode_ids) - existing_ids
    if missing_ids:
        logger.warning(
            "bulk_state_update_failed_missing_episodes",
            missing_ids=list(missing_ids),
            admin_id=admin.id
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Episodes not found: {list(missing_ids)}"
        )

    # Update states
    update_stmt = (
        update(Episode)
        .where(Episode.id.in_(episode_ids))
        .values(status=request.new_state, updated_at=datetime.utcnow())
    )
    result = await session.execute(update_stmt)
    updated_count = result.rowcount

    # Create audit logs
    for episode_id in episode_ids:
        audit_log = AuditLog(
            user_id=admin.id,
            action_type="bulk_state_update",
            resource_type="episode",
            resource_id=episode_id,
            details={
                "new_state": request.new_state,
                "reason": request.reason,
                "bulk_operation": True,
                "total_updated": updated_count
            }
        )
        session.add(audit_log)

    await session.commit()

    logger.info(
        "episodes_bulk_state_updated",
        count=updated_count,
        new_state=request.new_state,
        reason=request.reason,
        episode_ids=episode_ids,
        admin_id=admin.id
    )

    return BulkOperationResponse(
        success=True,
        affected_count=updated_count,
        episode_ids=episode_ids
    )
```

---

## Service Layer

### File: `backend/app/services/episode_state_service.py`

```python
"""
Episode State Machine Service.

Provides state transition validation logic and state machine enforcement.
Separates business logic from API layer for better testability.
"""

from typing import Dict, List, Set


class EpisodeStateService:
    """Service for episode state machine logic"""

    # Valid state transitions mapping
    VALID_TRANSITIONS: Dict[str, List[str]] = {
        "pending": [
            # Admin can skip steps for manual override
            "generating_content", "generating_topics", "writing_script",
            "generating_audio", "processing_audio", "concatenating_audio",
            "completed", "failed", "cancelled"
        ],
        "generating_content": ["generating_topics", "failed", "cancelled"],
        "generating_topics": ["writing_script", "failed", "cancelled"],
        "writing_script": ["generating_audio", "failed", "cancelled"],
        "generating_audio": ["processing_audio", "failed", "cancelled"],
        "processing_audio": ["concatenating_audio", "failed", "cancelled"],
        "concatenating_audio": ["completed", "failed", "cancelled"],
        "completed": ["archived"],
        "failed": ["pending"],  # Via retry only
        "cancelled": [],  # Terminal state
        "archived": []   # Terminal state
    }

    # All valid episode states
    VALID_STATES: Set[str] = {
        "pending", "generating_content", "generating_topics",
        "writing_script", "generating_audio", "processing_audio",
        "concatenating_audio", "completed", "failed", "cancelled", "archived"
    }

    # States allowed for bulk operations (safe to batch update)
    BULK_SAFE_STATES: Set[str] = {"cancelled", "archived", "pending", "failed"}

    # Terminal states (no further transitions)
    TERMINAL_STATES: Set[str] = {"cancelled", "archived"}

    @classmethod
    def validate_transition(cls, current_state: str, new_state: str) -> None:
        """
        Validate state transition is allowed.

        Args:
            current_state: Current episode state
            new_state: Target state to transition to

        Raises:
            ValueError: If transition is invalid
        """
        # Validate states exist
        if current_state not in cls.VALID_STATES:
            raise ValueError(f"Invalid current state: {current_state}")

        if new_state not in cls.VALID_STATES:
            raise ValueError(f"Invalid target state: {new_state}")

        # Check if transition allowed
        allowed_transitions = cls.VALID_TRANSITIONS.get(current_state, [])

        if new_state not in allowed_transitions:
            raise ValueError(
                f"Invalid transition from '{current_state}' to '{new_state}'. "
                f"Allowed transitions: {', '.join(allowed_transitions) if allowed_transitions else 'none'}"
            )

    @classmethod
    def is_terminal_state(cls, state: str) -> bool:
        """Check if state is terminal (no further transitions)"""
        return state in cls.TERMINAL_STATES

    @classmethod
    def is_bulk_safe_state(cls, state: str) -> bool:
        """Check if state is safe for bulk operations"""
        return state in cls.BULK_SAFE_STATES

    @classmethod
    def get_next_states(cls, current_state: str) -> List[str]:
        """Get list of valid next states from current state"""
        if current_state not in cls.VALID_STATES:
            raise ValueError(f"Invalid state: {current_state}")
        return cls.VALID_TRANSITIONS.get(current_state, [])

    @classmethod
    def is_retryable(cls, state: str) -> bool:
        """Check if episode in this state can be retried"""
        return state == "failed"
```

---

## State Transition Logic

### Transition Validation Flow

```python
# Pseudocode for state transition validation

def validate_and_transition(episode, new_state, reason):
    """
    Validate and execute state transition

    Steps:
    1. Check episode exists
    2. Validate new_state is in VALID_STATES
    3. Check current_state -> new_state is allowed
    4. Execute transition
    5. Log audit entry with reason
    6. Clear error_message if leaving failed state
    """

    # Step 1: Get episode
    episode = get_episode(episode_id)
    if not episode:
        raise NotFoundError()

    current_state = episode.status

    # Step 2: Validate new state
    if new_state not in VALID_STATES:
        raise ValidationError(f"Invalid state: {new_state}")

    # Step 3: Check transition is allowed
    allowed = VALID_TRANSITIONS[current_state]
    if new_state not in allowed:
        raise ValidationError(
            f"Cannot transition from {current_state} to {new_state}"
        )

    # Step 4: Execute transition
    episode.status = new_state
    episode.updated_at = now()

    # Clear error if leaving failed state
    if current_state == "failed" and new_state != "failed":
        episode.error_message = None

    # Step 5: Audit log
    create_audit_log(
        user_id=admin.id,
        action="state_transition",
        resource_id=episode.id,
        details={
            "old_state": current_state,
            "new_state": new_state,
            "reason": reason
        }
    )

    save(episode)
    return episode
```

### State Machine Enforcement

**Key Rules**:

1. **Sequential Progression**: Normal workflow follows linear path
2. **Admin Override**: Admin can skip steps from `pending` state only
3. **Terminal States**: `cancelled` and `archived` cannot transition further
4. **Retry Logic**: Only `failed` → `pending` allowed for retry
5. **Error Handling**: Any state can transition to `failed` or `cancelled`

---

## Retry Mechanism

### Retry Logic

```python
def retry_failed_episode(episode_id, admin):
    """
    Retry failed episode

    Requirements:
    - Episode must be in 'failed' status
    - Resets to 'pending'
    - Clears error_message
    - Optionally enqueues to task queue

    Returns updated episode
    """

    # Get episode
    episode = get_episode(episode_id)
    if not episode:
        raise NotFoundError()

    # Validate current state
    if episode.status != "failed":
        raise ValidationError(
            f"Only failed episodes can be retried (current: {episode.status})"
        )

    # Capture old state for audit
    old_state = episode.status
    old_error = episode.error_message

    # Reset to pending
    episode.status = "pending"
    episode.error_message = None
    episode.updated_at = now()

    # Audit log
    create_audit_log(
        user_id=admin.id,
        action="episode_retry",
        resource_id=episode.id,
        details={
            "old_state": old_state,
            "previous_error": old_error,
            "retry_action": True
        }
    )

    # Optional: Enqueue to task queue
    # task_queue.enqueue("episode_generation", episode_id=episode.id)

    save(episode)
    return episode
```

### Retry Best Practices

1. **Idempotency**: Retry operations should be safe to execute multiple times
2. **Error Logging**: Capture previous error before clearing for debugging
3. **State Reset**: Clear error_message when retrying
4. **Audit Trail**: Log retry action with previous error context
5. **Task Queue**: Consider automatic re-enqueuing for background processing

---

## Audit Logging

### Audit Log Schema

```python
class AuditLog:
    id: int
    user_id: int  # Admin who performed action
    action_type: str  # e.g., "create_episode", "episode_state_transition"
    resource_type: str  # "episode"
    resource_id: int  # Episode ID
    details: dict  # JSON with operation-specific details
    created_at: datetime
```

### Logged Operations

| Operation | action_type | details |
|-----------|-------------|---------|
| Create Episode | `create_episode` | `{"podcast_id": 123, "episode_date": "2025-11-07", "initial_status": "pending"}` |
| Update Episode | `update_episode` | `{"changes": {"episode_date": {"old": "...", "new": "..."}}}` |
| State Transition | `episode_state_transition` | `{"old_state": "...", "new_state": "...", "reason": "...", "manual_transition": true}` |
| Retry Episode | `episode_retry` | `{"old_state": "failed", "previous_error": "...", "retry_action": true}` |
| Delete Episode | `delete_episode` | `{"podcast_id": 123, "status": "...", "audio_file_path": "..."}` |
| Bulk Delete | `bulk_delete_episode` | `{"bulk_operation": true, "total_deleted": 5}` |
| Bulk State Update | `bulk_state_update` | `{"new_state": "...", "reason": "...", "bulk_operation": true, "total_updated": 5}` |

### Audit Log Example

```python
# State transition audit log
{
    "user_id": 42,
    "action_type": "episode_state_transition",
    "resource_type": "episode",
    "resource_id": 456,
    "details": {
        "old_state": "failed",
        "new_state": "pending",
        "reason": "Manually retrying after LLM service restoration",
        "manual_transition": True
    },
    "created_at": "2025-11-07T10:30:00Z"
}
```

---

## Error Handling

### HTTP Status Codes

| Status Code | Scenario | Response |
|-------------|----------|----------|
| 200 OK | Successful GET, PUT | Episode data |
| 201 Created | Successful POST | Created episode data |
| 204 No Content | Successful DELETE | Empty response |
| 400 Bad Request | Invalid request data, invalid state transition | Error message |
| 401 Unauthorized | Missing or invalid auth token | Error message |
| 403 Forbidden | Non-admin user | Error message |
| 404 Not Found | Episode not found | Error message |
| 409 Conflict | Duplicate episode (podcast_id, episode_date) | Error message |
| 422 Unprocessable Entity | Pydantic validation error | Validation details |
| 500 Internal Server Error | Unexpected server error | Generic error |

### Error Response Format

```python
{
    "detail": "Episode with ID 999 not found"
}

# Or for validation errors:
{
    "detail": [
        {
            "loc": ["body", "episode_date"],
            "msg": "Invalid date format or date value",
            "type": "value_error"
        }
    ]
}
```

### Error Logging

All errors logged with structured logging:

```python
logger.error(
    "episode_creation_failed",
    podcast_id=request.podcast_id,
    episode_date=request.episode_date,
    error=str(e),
    admin_id=admin.id,
    exc_info=True
)
```

---

## TDD Plan

### Test File: `backend/tests/unit/api/admin/test_episodes.py`

### Test Count: 25 unit tests (80%+ coverage)

---

### Category 1: CREATE EPISODE (5 tests)

#### Test 1.1: Should create episode with valid data
```python
@pytest.mark.asyncio
async def test_create_episode_success(test_db, admin_user, sample_podcast):
    """Should create episode with valid data and return 201"""
    request_data = {
        "podcast_id": sample_podcast.id,
        "episode_date": "2025-11-07",
        "status": "pending"
    }

    response = await client.post(
        "/admin/episodes",
        json=request_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 201
    data = response.json()
    assert data["podcast_id"] == sample_podcast.id
    assert data["episode_date"] == "2025-11-07"
    assert data["status"] == "pending"
    assert "id" in data

    # Verify audit log created
    audit_log = await test_db.execute(
        select(AuditLog).where(
            AuditLog.action_type == "create_episode",
            AuditLog.resource_id == data["id"]
        )
    )
    assert audit_log.scalar_one_or_none() is not None
```

#### Test 1.2: Should reject invalid podcast_id (404)
```python
@pytest.mark.asyncio
async def test_create_episode_invalid_podcast(test_db, admin_user):
    """Should return 404 when podcast doesn't exist"""
    request_data = {
        "podcast_id": 99999,
        "episode_date": "2025-11-07",
        "status": "pending"
    }

    response = await client.post(
        "/admin/episodes",
        json=request_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()
```

#### Test 1.3: Should reject invalid date format (422)
```python
@pytest.mark.asyncio
async def test_create_episode_invalid_date_format(test_db, admin_user, sample_podcast):
    """Should return 422 for invalid date format"""
    request_data = {
        "podcast_id": sample_podcast.id,
        "episode_date": "11-07-2025",  # Wrong format
        "status": "pending"
    }

    response = await client.post(
        "/admin/episodes",
        json=request_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 422
    assert "date" in str(response.json()).lower()
```

#### Test 1.4: Should reject duplicate episode (409)
```python
@pytest.mark.asyncio
async def test_create_episode_duplicate(test_db, admin_user, sample_podcast, sample_episode):
    """Should return 409 when episode already exists for podcast+date"""
    request_data = {
        "podcast_id": sample_episode.podcast_id,
        "episode_date": sample_episode.episode_date,
        "status": "pending"
    }

    response = await client.post(
        "/admin/episodes",
        json=request_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 409
    assert "already exists" in response.json()["detail"].lower()
```

#### Test 1.5: Should require admin permission (403)
```python
@pytest.mark.asyncio
async def test_create_episode_requires_admin(test_db, regular_user, sample_podcast):
    """Should return 403 when non-admin tries to create episode"""
    request_data = {
        "podcast_id": sample_podcast.id,
        "episode_date": "2025-11-07",
        "status": "pending"
    }

    response = await client.post(
        "/admin/episodes",
        json=request_data,
        headers={"Authorization": f"Bearer {regular_user_token}"}
    )

    assert response.status_code == 403
```

---

### Category 2: UPDATE EPISODE (5 tests)

#### Test 2.1: Should update episode fields
```python
@pytest.mark.asyncio
async def test_update_episode_success(test_db, admin_user, sample_episode):
    """Should update episode fields and return updated data"""
    update_data = {
        "episode_date": "2025-11-08",
        "status": "generating_content"
    }

    response = await client.put(
        f"/admin/episodes/{sample_episode.id}",
        json=update_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["episode_date"] == "2025-11-08"
    assert data["status"] == "generating_content"

    # Verify audit log
    audit_log = await test_db.execute(
        select(AuditLog).where(
            AuditLog.action_type == "update_episode",
            AuditLog.resource_id == sample_episode.id
        )
    )
    assert audit_log.scalar_one_or_none() is not None
```

#### Test 2.2: Should reject non-existent episode (404)
```python
@pytest.mark.asyncio
async def test_update_episode_not_found(test_db, admin_user):
    """Should return 404 when episode doesn't exist"""
    update_data = {"episode_date": "2025-11-08"}

    response = await client.put(
        "/admin/episodes/99999",
        json=update_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 404
```

#### Test 2.3: Should update only provided fields
```python
@pytest.mark.asyncio
async def test_update_episode_partial(test_db, admin_user, sample_episode):
    """Should update only the fields provided in request"""
    original_status = sample_episode.status
    update_data = {"episode_date": "2025-11-08"}

    response = await client.put(
        f"/admin/episodes/{sample_episode.id}",
        json=update_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["episode_date"] == "2025-11-08"
    assert data["status"] == original_status  # Unchanged
```

#### Test 2.4: Should require admin permission (403)
```python
@pytest.mark.asyncio
async def test_update_episode_requires_admin(test_db, regular_user, sample_episode):
    """Should return 403 when non-admin tries to update"""
    update_data = {"episode_date": "2025-11-08"}

    response = await client.put(
        f"/admin/episodes/{sample_episode.id}",
        json=update_data,
        headers={"Authorization": f"Bearer {regular_user_token}"}
    )

    assert response.status_code == 403
```

#### Test 2.5: Should update timestamp
```python
@pytest.mark.asyncio
async def test_update_episode_updates_timestamp(test_db, admin_user, sample_episode):
    """Should update updated_at timestamp"""
    original_updated_at = sample_episode.updated_at

    # Wait 1 second to ensure timestamp difference
    await asyncio.sleep(1)

    update_data = {"episode_date": "2025-11-08"}
    response = await client.put(
        f"/admin/episodes/{sample_episode.id}",
        json=update_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    updated_at = datetime.fromisoformat(data["updated_at"].replace('Z', '+00:00'))
    assert updated_at > original_updated_at
```

---

### Category 3: STATE TRANSITION (5 tests)

#### Test 3.1: Should transition to valid state
```python
@pytest.mark.asyncio
async def test_state_transition_success(test_db, admin_user, sample_episode):
    """Should transition episode to valid next state"""
    sample_episode.status = "pending"
    await test_db.commit()

    transition_data = {
        "new_state": "generating_content",
        "reason": "Starting episode generation"
    }

    response = await client.put(
        f"/admin/episodes/{sample_episode.id}/state",
        json=transition_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["episode"]["status"] == "generating_content"
    assert data["previous_state"] == "pending"
    assert data["transition_reason"] == "Starting episode generation"
```

#### Test 3.2: Should reject invalid state transition (400)
```python
@pytest.mark.asyncio
async def test_state_transition_invalid(test_db, admin_user, sample_episode):
    """Should return 400 for invalid state transition"""
    sample_episode.status = "completed"
    await test_db.commit()

    transition_data = {
        "new_state": "generating_content",  # Cannot go back
        "reason": "Invalid transition attempt"
    }

    response = await client.put(
        f"/admin/episodes/{sample_episode.id}/state",
        json=transition_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 400
    assert "invalid transition" in response.json()["detail"].lower()
```

#### Test 3.3: Should log reason in audit (audit log verification)
```python
@pytest.mark.asyncio
async def test_state_transition_logs_reason(test_db, admin_user, sample_episode):
    """Should log transition reason in audit log"""
    transition_data = {
        "new_state": "generating_content",
        "reason": "Custom reason for transition"
    }

    response = await client.put(
        f"/admin/episodes/{sample_episode.id}/state",
        json=transition_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200

    # Verify audit log contains reason
    audit_log = await test_db.execute(
        select(AuditLog).where(
            AuditLog.action_type == "episode_state_transition",
            AuditLog.resource_id == sample_episode.id
        )
    )
    log = audit_log.scalar_one()
    assert log.details["reason"] == "Custom reason for transition"
    assert log.details["old_state"] == "pending"
    assert log.details["new_state"] == "generating_content"
```

#### Test 3.4: Should require admin permission (403)
```python
@pytest.mark.asyncio
async def test_state_transition_requires_admin(test_db, regular_user, sample_episode):
    """Should return 403 when non-admin tries state transition"""
    transition_data = {
        "new_state": "generating_content",
        "reason": "Unauthorized attempt"
    }

    response = await client.put(
        f"/admin/episodes/{sample_episode.id}/state",
        json=transition_data,
        headers={"Authorization": f"Bearer {regular_user_token}"}
    )

    assert response.status_code == 403
```

#### Test 3.5: Should clear error when leaving failed state
```python
@pytest.mark.asyncio
async def test_state_transition_clears_error(test_db, admin_user, sample_episode):
    """Should clear error_message when transitioning from failed"""
    sample_episode.status = "failed"
    sample_episode.error_message = "LLM API timeout"
    await test_db.commit()

    transition_data = {
        "new_state": "pending",
        "reason": "Retrying after error resolution"
    }

    response = await client.put(
        f"/admin/episodes/{sample_episode.id}/state",
        json=transition_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["episode"]["error_message"] is None
```

---

### Category 4: DELETE OPERATIONS (4 tests)

#### Test 4.1: Should delete single episode
```python
@pytest.mark.asyncio
async def test_delete_episode_success(test_db, admin_user, sample_episode):
    """Should delete episode and return 204"""
    episode_id = sample_episode.id

    response = await client.delete(
        f"/admin/episodes/{episode_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 204

    # Verify episode deleted
    result = await test_db.execute(
        select(Episode).where(Episode.id == episode_id)
    )
    assert result.scalar_one_or_none() is None

    # Verify audit log created
    audit_log = await test_db.execute(
        select(AuditLog).where(
            AuditLog.action_type == "delete_episode",
            AuditLog.resource_id == episode_id
        )
    )
    assert audit_log.scalar_one_or_none() is not None
```

#### Test 4.2: Should bulk delete multiple episodes
```python
@pytest.mark.asyncio
async def test_bulk_delete_success(test_db, admin_user, sample_episodes):
    """Should delete multiple episodes in single operation"""
    episode_ids = [ep.id for ep in sample_episodes[:3]]

    request_data = {"episode_ids": episode_ids}

    response = await client.post(
        "/admin/episodes/bulk-delete",
        json=request_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["affected_count"] == 3

    # Verify episodes deleted
    result = await test_db.execute(
        select(Episode).where(Episode.id.in_(episode_ids))
    )
    assert result.scalars().all() == []
```

#### Test 4.3: Should create audit logs for all deletions
```python
@pytest.mark.asyncio
async def test_bulk_delete_creates_audit_logs(test_db, admin_user, sample_episodes):
    """Should create audit log for each deleted episode"""
    episode_ids = [ep.id for ep in sample_episodes[:3]]

    request_data = {"episode_ids": episode_ids}

    response = await client.post(
        "/admin/episodes/bulk-delete",
        json=request_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200

    # Verify audit logs created for all
    for episode_id in episode_ids:
        audit_log = await test_db.execute(
            select(AuditLog).where(
                AuditLog.action_type == "bulk_delete_episode",
                AuditLog.resource_id == episode_id
            )
        )
        assert audit_log.scalar_one_or_none() is not None
```

#### Test 4.4: Should require admin permission (403)
```python
@pytest.mark.asyncio
async def test_delete_requires_admin(test_db, regular_user, sample_episode):
    """Should return 403 when non-admin tries to delete"""
    response = await client.delete(
        f"/admin/episodes/{sample_episode.id}",
        headers={"Authorization": f"Bearer {regular_user_token}"}
    )

    assert response.status_code == 403
```

---

### Category 5: BULK OPERATIONS (4 tests)

#### Test 5.1: Should bulk update states
```python
@pytest.mark.asyncio
async def test_bulk_state_update_success(test_db, admin_user, sample_episodes):
    """Should update state for multiple episodes"""
    episode_ids = [ep.id for ep in sample_episodes[:5]]

    # Set all to pending first
    for ep in sample_episodes[:5]:
        ep.status = "completed"
    await test_db.commit()

    request_data = {
        "episode_ids": episode_ids,
        "new_state": "archived",
        "reason": "Archiving old episodes"
    }

    response = await client.post(
        "/admin/episodes/bulk-state",
        json=request_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["affected_count"] == 5

    # Verify all episodes updated
    result = await test_db.execute(
        select(Episode).where(Episode.id.in_(episode_ids))
    )
    episodes = result.scalars().all()
    assert all(ep.status == "archived" for ep in episodes)
```

#### Test 5.2: Should handle empty list gracefully
```python
@pytest.mark.asyncio
async def test_bulk_state_update_empty_list(test_db, admin_user):
    """Should return 422 for empty episode list"""
    request_data = {
        "episode_ids": [],
        "new_state": "archived"
    }

    response = await client.post(
        "/admin/episodes/bulk-state",
        json=request_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 422
```

#### Test 5.3: Should create audit logs per episode
```python
@pytest.mark.asyncio
async def test_bulk_state_update_creates_audit_logs(test_db, admin_user, sample_episodes):
    """Should create audit log for each updated episode"""
    episode_ids = [ep.id for ep in sample_episodes[:3]]

    request_data = {
        "episode_ids": episode_ids,
        "new_state": "cancelled",
        "reason": "Cancelled via bulk operation"
    }

    response = await client.post(
        "/admin/episodes/bulk-state",
        json=request_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200

    # Verify audit logs for all
    for episode_id in episode_ids:
        audit_log = await test_db.execute(
            select(AuditLog).where(
                AuditLog.action_type == "bulk_state_update",
                AuditLog.resource_id == episode_id
            )
        )
        log = audit_log.scalar_one()
        assert log.details["new_state"] == "cancelled"
        assert log.details["reason"] == "Cancelled via bulk operation"
```

#### Test 5.4: Should require admin permission (403)
```python
@pytest.mark.asyncio
async def test_bulk_state_update_requires_admin(test_db, regular_user, sample_episodes):
    """Should return 403 when non-admin tries bulk update"""
    episode_ids = [ep.id for ep in sample_episodes[:3]]

    request_data = {
        "episode_ids": episode_ids,
        "new_state": "archived"
    }

    response = await client.post(
        "/admin/episodes/bulk-state",
        json=request_data,
        headers={"Authorization": f"Bearer {regular_user_token}"}
    )

    assert response.status_code == 403
```

---

### Category 6: RETRY OPERATIONS (2 tests)

#### Test 6.1: Should retry failed episode
```python
@pytest.mark.asyncio
async def test_retry_episode_success(test_db, admin_user, sample_episode):
    """Should reset failed episode to pending"""
    sample_episode.status = "failed"
    sample_episode.error_message = "LLM API timeout"
    await test_db.commit()

    response = await client.post(
        f"/admin/episodes/{sample_episode.id}/retry",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["episode"]["status"] == "pending"
    assert data["episode"]["error_message"] is None
    assert data["previous_state"] == "failed"

    # Verify audit log
    audit_log = await test_db.execute(
        select(AuditLog).where(
            AuditLog.action_type == "episode_retry",
            AuditLog.resource_id == sample_episode.id
        )
    )
    log = audit_log.scalar_one()
    assert log.details["previous_error"] == "LLM API timeout"
```

#### Test 6.2: Should reject non-failed episodes (400)
```python
@pytest.mark.asyncio
async def test_retry_episode_invalid_state(test_db, admin_user, sample_episode):
    """Should return 400 when trying to retry non-failed episode"""
    sample_episode.status = "completed"
    await test_db.commit()

    response = await client.post(
        f"/admin/episodes/{sample_episode.id}/retry",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 400
    assert "only failed episodes" in response.json()["detail"].lower()
```

---

## Testing Strategy

### Test Fixtures

```python
# backend/tests/conftest.py

@pytest.fixture
async def sample_podcast(test_db, admin_user):
    """Create sample podcast"""
    podcast = Podcast(
        user_id=admin_user.id,
        title="Tech News Daily",
        description="Daily tech podcast",
        language="en",
        status="active"
    )
    test_db.add(podcast)
    await test_db.commit()
    await test_db.refresh(podcast)
    return podcast


@pytest.fixture
async def sample_episode(test_db, sample_podcast):
    """Create sample episode"""
    episode = Episode(
        podcast_id=sample_podcast.id,
        episode_date="2025-11-07",
        status="pending"
    )
    test_db.add(episode)
    await test_db.commit()
    await test_db.refresh(episode)
    return episode


@pytest.fixture
async def sample_episodes(test_db, sample_podcast):
    """Create multiple sample episodes"""
    episodes = []
    for i in range(10):
        episode = Episode(
            podcast_id=sample_podcast.id,
            episode_date=f"2025-11-{7+i:02d}",
            status="pending"
        )
        test_db.add(episode)
        episodes.append(episode)

    await test_db.commit()
    for ep in episodes:
        await test_db.refresh(ep)

    return episodes


@pytest.fixture
def admin_token(admin_user):
    """Generate JWT token for admin user"""
    return create_jwt_token(admin_user.id, is_admin=True)


@pytest.fixture
def regular_user_token(regular_user):
    """Generate JWT token for regular user"""
    return create_jwt_token(regular_user.id, is_admin=False)
```

### Coverage Requirements

**Minimum 80% code coverage required**:

```bash
# Run tests with coverage
pytest backend/tests/unit/api/admin/test_episodes.py \
    --cov=backend/app/api/v1/admin/episodes \
    --cov=backend/app/services/episode_state_service \
    --cov-report=html \
    --cov-report=term-missing

# Expected output:
# backend/app/api/v1/admin/episodes.py        95%
# backend/app/services/episode_state_service.py  100%
# backend/app/schemas/admin/episodes.py       90%
# -----------------------------------------------------
# TOTAL                                      92%
```

### Test Execution

```bash
# Run all episode tests
pytest backend/tests/unit/api/admin/test_episodes.py -v

# Run specific test category
pytest backend/tests/unit/api/admin/test_episodes.py::test_create_episode_success -v

# Run with coverage report
pytest backend/tests/unit/api/admin/test_episodes.py --cov --cov-report=html
```

---

## Integration

### Router Registration

**File**: `backend/app/main.py`

```python
from app.api.v1.admin.episodes import router as episodes_router

app = FastAPI(title="PodForger Admin API")

# Include episodes router
app.include_router(
    episodes_router,
    prefix="/api/v1",
    tags=["admin"]
)
```

### Database Migration

**File**: `backend/alembic/versions/YYYYMMDD_add_episode_state_checks.py`

```python
"""Add state machine validation to episodes table

Revision ID: abc123def456
"""

from alembic import op
import sqlalchemy as sa

def upgrade():
    # Add CHECK constraint for valid states
    op.create_check_constraint(
        'check_episode_status',
        'episodes',
        sa.column('status').in_([
            'pending', 'generating_content', 'generating_topics',
            'writing_script', 'generating_audio', 'processing_audio',
            'concatenating_audio', 'completed', 'failed', 'cancelled', 'archived'
        ])
    )

def downgrade():
    op.drop_constraint('check_episode_status', 'episodes')
```

### Frontend Integration

Episodes router provides data for React-Admin frontend components (see Phase 2 Step 4).

**Expected Frontend Components**:
- `EpisodeList` - List with status badges and filters
- `EpisodeEdit` - Edit form with state controls
- `EpisodeCreate` - Create form
- `EpisodeShow` - Detail view with segments
- `RetryButton` - Retry failed episodes
- `StateTransitionButton` - Manual state changes

---

## Success Criteria

### Functional Requirements

- ✅ **7 Endpoints Implemented**: All CRUD + state + retry + bulk operations
- ✅ **State Machine Working**: 11 states with transition validation
- ✅ **Manual Transitions**: Admin can override states with reason logging
- ✅ **Retry Logic**: Failed episodes can be reset to pending
- ✅ **Bulk Operations**: Delete and state update for multiple episodes
- ✅ **Audit Logging**: All operations logged with user attribution
- ✅ **Authorization**: All endpoints require admin role
- ✅ **Validation**: Pydantic schemas enforce data integrity

### Testing Requirements

- ✅ **25 Unit Tests**: All passing with 80%+ coverage
- ✅ **Test Categories**: Create (5), Update (5), State (5), Delete (4), Bulk (4), Retry (2)
- ✅ **Error Scenarios**: Invalid data, missing resources, permission denials
- ✅ **Edge Cases**: Duplicate episodes, invalid transitions, terminal states
- ✅ **Audit Verification**: All operations create audit logs

### Quality Standards

- ✅ **Type Hints**: All functions have complete type annotations
- ✅ **Docstrings**: All public methods documented
- ✅ **Structured Logging**: Contextual logs for all operations
- ✅ **Error Handling**: Meaningful error messages with appropriate status codes
- ✅ **Code Organization**: Clear separation of concerns (API, service, schemas)

### Documentation

- ✅ **API Documentation**: FastAPI auto-generates OpenAPI docs
- ✅ **State Machine**: Clear diagram and transition rules
- ✅ **TDD Plan**: Complete test specifications
- ✅ **Integration Guide**: Router registration and frontend integration
- ✅ **Examples**: Request/response examples for all endpoints

---

## Appendix: Complete Code Checklist

### Files to Create

1. **Schemas**:
   - `backend/app/schemas/admin/episodes.py` (8 schemas, 400+ lines)

2. **API Router**:
   - `backend/app/api/v1/admin/episodes.py` (9 endpoints, 800+ lines)

3. **Service Layer**:
   - `backend/app/services/episode_state_service.py` (state machine logic, 150+ lines)

4. **Tests**:
   - `backend/tests/unit/api/admin/test_episodes.py` (25 tests, 600+ lines)

### Files to Modify

1. **Main Application**:
   - `backend/app/main.py` (add router registration)

2. **Database Migration**:
   - Create new migration for CHECK constraint validation

### Verification Checklist

- [ ] All 7 endpoints respond correctly
- [ ] State machine validation working
- [ ] Manual transitions with reason logging
- [ ] Retry mechanism resets failed episodes
- [ ] Bulk operations handle multiple episodes
- [ ] All 25 tests passing
- [ ] Coverage >= 80%
- [ ] Audit logs created for all operations
- [ ] Authorization enforced on all endpoints
- [ ] Pydantic validation catches invalid data
- [ ] Error messages are clear and actionable
- [ ] Documentation complete and accurate
- [ ] Integration with frontend tested

---

**End of Document**

Total Lines: ~1,850 lines of comprehensive specification including:
- Complete Pydantic schemas (8 schemas with full validation)
- Complete API endpoints (9 endpoints with full implementation)
- Complete service layer (state machine validation)
- Complete TDD plan (25 detailed test cases)
- Complete integration guide
- Complete documentation

**Next Steps for DEV03**:
1. Create schema file with all Pydantic models
2. Create service file with state machine logic
3. Write all 25 unit tests (RED phase)
4. Implement API endpoints to pass tests (GREEN phase)
5. Refactor and optimize (REFACTOR phase)
6. Verify 80%+ coverage
7. Test integration with frontend
8. Update API documentation
9. Create database migration if needed
10. Mark module as complete
