# Backend Implementation Prompt: F083 - Public Library Subscriptions

**Feature ID**: F083
**Design Document**: `docs/design/DD-F083-Public-Library-Subscriptions.md`
**Target Agent**: Backend Implementation Agent
**Created**: 2025-12-06
**Workflow**: Workflow A - Phase 3 (Implementation)

---

## AI Development Strategy Context

This implementation follows the **AI Development Strategy** specialized agent prompts:
- **Primary Agent**: `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`
- **Contract-First**: OpenAPI contract defined in Design Document Section 4.2
- **TDD Mandatory**: RED-GREEN-REFACTOR cycle required
- **Coverage Target**: 85%+ required

**Reference Documents**:
- Design Document: `docs/design/DD-F083-Public-Library-Subscriptions.md`
- OpenAPI Contract: Design Document Section 4.2
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`

---

## Mission

You are an **AI Backend Implementation Agent** tasked with implementing the Public Library Subscriptions system for PodForger.

**Goal**: Create a subscription system allowing users to:
- Subscribe/unsubscribe to public podcasts
- View a personalized feed of episodes from subscribed podcasts
- Track episode views and plays (30-second threshold)
- Access subscriber count and play statistics (owner-only)

---

## Required Reading (Read These FIRST)

Before writing any code, read these documents completely:

1. **Design Document**: `docs/design/DD-F083-Public-Library-Subscriptions.md` (ALL sections)
2. **PodForger Guidelines**: `CLAUDE.md`
3. **Database Schema**: `docs/db_datamodel.md`
4. **Existing Code Reference**:
   - `backend/app/models/podcast.py` - Podcast model (add columns)
   - `backend/app/models/episode.py` - Episode model (add column)
   - `backend/app/services/public_podcast_service.py` - Public podcast patterns
   - `backend/app/api/v1/public_podcasts.py` - API route patterns
   - `backend/app/services/tier_service.py` - Tier checking patterns

---

## Implementation Tasks

### Task 1: Create Alembic Migration

**File**: `backend/alembic/versions/2025_12_XX_f083_subscriptions.py`

**Requirements**:
- Create `user_podcast_subscriptions` table per Design Document Section 3.1
- Create `user_episode_views` table per Design Document Section 3.2
- Add `subscriber_count` and `total_play_count` columns to `podcasts` table
- Add `play_count` column to `episodes` table
- Include all indexes for performance
- Both upgrade() and downgrade() functions

```python
"""F083: Add subscription and episode view tracking tables

Revision ID: f083_subscriptions
Create Date: 2025-12-XX
"""
from alembic import op
import sqlalchemy as sa

revision = 'f083_subscriptions'
down_revision = '...'  # Get from current head
branch_labels = None
depends_on = None

def upgrade() -> None:
    # Create user_podcast_subscriptions table
    op.create_table(
        'user_podcast_subscriptions',
        sa.Column('subscription_id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False),
        sa.Column('podcast_id', sa.Integer(), sa.ForeignKey('podcasts.podcast_id', ondelete='CASCADE'), nullable=False),
        sa.Column('subscribed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('user_id', 'podcast_id', name='uq_user_podcast_subscriptions'),
    )

    op.create_index('idx_user_podcast_subscriptions_user', 'user_podcast_subscriptions', ['user_id'])
    op.create_index('idx_user_podcast_subscriptions_podcast', 'user_podcast_subscriptions', ['podcast_id'])
    op.create_index('idx_user_podcast_subscriptions_subscribed_at', 'user_podcast_subscriptions', ['subscribed_at'], postgresql_ops={'subscribed_at': 'DESC'})

    # Create user_episode_views table
    op.create_table(
        'user_episode_views',
        sa.Column('view_id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False),
        sa.Column('episode_id', sa.Integer(), sa.ForeignKey('episodes.episode_id', ondelete='CASCADE'), nullable=False),
        sa.Column('first_viewed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('play_started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('play_count', sa.Integer(), nullable=False, default=0),
        sa.UniqueConstraint('user_id', 'episode_id', name='uq_user_episode_views'),
    )

    op.create_index('idx_user_episode_views_user', 'user_episode_views', ['user_id'])
    op.create_index('idx_user_episode_views_episode', 'user_episode_views', ['episode_id'])
    op.create_index('idx_user_episode_views_user_episode', 'user_episode_views', ['user_id', 'episode_id'])

    # Add columns to podcasts table
    op.add_column('podcasts', sa.Column('subscriber_count', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('podcasts', sa.Column('total_play_count', sa.Integer(), nullable=False, server_default='0'))
    op.create_index('idx_podcasts_subscriber_count', 'podcasts', ['subscriber_count'], postgresql_ops={'subscriber_count': 'DESC'}, postgresql_where=sa.text('is_public = TRUE'))

    # Add column to episodes table
    op.add_column('episodes', sa.Column('play_count', sa.Integer(), nullable=False, server_default='0'))
    op.create_index('idx_episodes_play_count', 'episodes', ['play_count'], postgresql_ops={'play_count': 'DESC'}, postgresql_where=sa.text('is_public = TRUE'))

def downgrade() -> None:
    # Remove episode column
    op.drop_index('idx_episodes_play_count', table_name='episodes')
    op.drop_column('episodes', 'play_count')

    # Remove podcast columns
    op.drop_index('idx_podcasts_subscriber_count', table_name='podcasts')
    op.drop_column('podcasts', 'total_play_count')
    op.drop_column('podcasts', 'subscriber_count')

    # Drop tables
    op.drop_table('user_episode_views')
    op.drop_table('user_podcast_subscriptions')
```

---

### Task 2: Create Models (TDD)

#### UserPodcastSubscription Model

**File**: `backend/app/models/user_podcast_subscription.py`
**Test File**: `backend/tests/unit/models/test_user_podcast_subscription.py`

**Requirements** (from Design Document Section 5.1):
- Follow pattern from existing association models
- Include relationships to User and Podcast
- `to_dict()` method

**Required Tests**:
```python
def test_user_podcast_subscription_create():
    """Test creating a UserPodcastSubscription instance"""

def test_user_podcast_subscription_unique_constraint():
    """Test user can only subscribe to same podcast once"""

def test_user_podcast_subscription_cascade_delete_user():
    """Test subscription deleted when user is deleted"""

def test_user_podcast_subscription_cascade_delete_podcast():
    """Test subscription deleted when podcast is deleted"""

def test_user_podcast_subscription_to_dict():
    """Test to_dict() returns correct structure"""
```

#### UserEpisodeView Model

**File**: `backend/app/models/user_episode_view.py`
**Test File**: `backend/tests/unit/models/test_user_episode_view.py`

**Required Tests**:
```python
def test_user_episode_view_create():
    """Test creating a UserEpisodeView instance"""

def test_user_episode_view_play_count_default():
    """Test play_count defaults to 0"""

def test_user_episode_view_unique_constraint():
    """Test user can only have one view record per episode"""

def test_user_episode_view_to_dict():
    """Test to_dict() returns correct structure"""
```

---

### Task 3: Create Schemas (TDD)

**File**: `backend/app/schemas/subscription.py`
**Test File**: `backend/tests/unit/schemas/test_subscription_schema.py`

**Requirements**:
- CamelCase serialization using `serialization_alias`
- All schemas from Design Document Section 4.2

```python
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from datetime import datetime


class SubscriptionResponse(BaseModel):
    """Response after subscribing to a podcast"""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    subscription_id: int = Field(..., serialization_alias="subscriptionId")
    podcast_id: int = Field(..., serialization_alias="podcastId")
    subscribed_at: datetime = Field(..., serialization_alias="subscribedAt")
    message: str


class SubscribedPodcast(BaseModel):
    """A podcast the user is subscribed to"""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    subscription_id: int = Field(..., serialization_alias="subscriptionId")
    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    description: Optional[str] = None
    cover_image_url: Optional[str] = Field(None, serialization_alias="coverImageUrl")
    content_areas: list[str] = Field(default_factory=list, serialization_alias="contentAreas")
    subscribed_at: datetime = Field(..., serialization_alias="subscribedAt")
    latest_episode_at: Optional[datetime] = Field(None, serialization_alias="latestEpisodeAt")
    new_episode_count: int = Field(..., serialization_alias="newEpisodeCount")


class SubscriptionListResponse(BaseModel):
    """Paginated list of subscriptions"""
    subscriptions: list[SubscribedPodcast]
    total: int
    limit: int
    offset: int


class FeedEpisodePodcast(BaseModel):
    """Podcast info nested in feed episode"""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    cover_image_url: Optional[str] = Field(None, serialization_alias="coverImageUrl")


class FeedEpisode(BaseModel):
    """Episode in subscription feed"""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    episode_id: int = Field(..., serialization_alias="episodeId")
    title: str
    description: Optional[str] = None
    audio_file_path: Optional[str] = Field(None, serialization_alias="audioFilePath")
    duration: Optional[int] = None
    published_at: datetime = Field(..., serialization_alias="publishedAt")
    is_new: bool = Field(..., serialization_alias="isNew")
    podcast: FeedEpisodePodcast


class SubscriptionFeedResponse(BaseModel):
    """Paginated feed of episodes from subscriptions"""
    episodes: list[FeedEpisode]
    total: int
    limit: int
    offset: int
    has_more: bool = Field(..., serialization_alias="hasMore")


class UnreadCountResponse(BaseModel):
    """Count of unseen episodes"""
    count: int


class PlayRecordedResponse(BaseModel):
    """Response after recording a play"""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    message: str
    play_count: int = Field(..., serialization_alias="playCount")


class EpisodeStats(BaseModel):
    """Stats for a single episode (owner view)"""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    episode_id: int = Field(..., serialization_alias="episodeId")
    title: str
    play_count: int = Field(..., serialization_alias="playCount")
    published_at: Optional[datetime] = Field(None, serialization_alias="publishedAt")


class PodcastStatsResponse(BaseModel):
    """Stats for a podcast (owner view)"""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    subscriber_count: int = Field(..., serialization_alias="subscriberCount")
    total_play_count: int = Field(..., serialization_alias="totalPlayCount")
    episodes: list[EpisodeStats]


class MyPublicPodcast(BaseModel):
    """User's public podcast with stats"""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    cover_image_url: Optional[str] = Field(None, serialization_alias="coverImageUrl")
    subscriber_count: int = Field(..., serialization_alias="subscriberCount")
    total_play_count: int = Field(..., serialization_alias="totalPlayCount")
    episode_count: int = Field(..., serialization_alias="episodeCount")
    latest_episode_at: Optional[datetime] = Field(None, serialization_alias="latestEpisodeAt")


class MyPublicPodcastsResponse(BaseModel):
    """List of user's public podcasts with stats"""
    podcasts: list[MyPublicPodcast]
    total: int
```

**Required Tests**:
```python
def test_subscription_response_camel_case():
    """Test SubscriptionResponse outputs camelCase"""

def test_subscribed_podcast_all_fields():
    """Test SubscribedPodcast includes all fields"""

def test_feed_episode_is_new_flag():
    """Test FeedEpisode includes isNew flag"""

def test_podcast_stats_owner_only_fields():
    """Test PodcastStatsResponse has owner-only stats"""

def test_my_public_podcast_stats():
    """Test MyPublicPodcast includes subscriber and play counts"""
```

---

### Task 4: Create Services (TDD)

#### SubscriptionService

**File**: `backend/app/services/subscription_service.py`
**Test File**: `backend/tests/unit/services/test_subscription_service.py`

**Key Methods**:
- `subscribe(user_id, podcast_id)` - Subscribe and increment subscriber_count
- `unsubscribe(user_id, podcast_id)` - Unsubscribe and decrement subscriber_count
- `get_subscriptions(user_id, limit, offset)` - List subscribed podcasts with stats
- `get_subscription_feed(user_id, limit, offset, podcast_id)` - Get episodes from subscriptions
- `get_unread_count(user_id)` - Count unseen episodes
- `is_subscribed(user_id, podcast_id)` - Check if subscribed

**Required Tests**:
```python
async def test_subscribe_creates_subscription():
    """Test subscribe creates a new subscription"""

async def test_subscribe_increments_subscriber_count():
    """Test subscribe increments podcast.subscriber_count"""

async def test_subscribe_to_nonpublic_podcast_fails():
    """Test subscribing to private podcast fails with 400"""

async def test_subscribe_twice_fails():
    """Test subscribing twice fails with 400"""

async def test_unsubscribe_removes_subscription():
    """Test unsubscribe removes the subscription"""

async def test_unsubscribe_decrements_subscriber_count():
    """Test unsubscribe decrements podcast.subscriber_count"""

async def test_get_subscriptions_returns_podcasts():
    """Test get_subscriptions returns subscribed podcasts"""

async def test_get_subscriptions_includes_new_episode_count():
    """Test subscriptions include count of unseen episodes"""

async def test_get_subscription_feed_returns_episodes():
    """Test get_subscription_feed returns episodes from subscriptions"""

async def test_get_subscription_feed_only_after_subscribe():
    """Test feed only includes episodes published after subscription"""

async def test_get_subscription_feed_marks_is_new():
    """Test feed correctly marks episodes as new/viewed"""

async def test_get_unread_count():
    """Test get_unread_count returns correct count"""

async def test_is_subscribed_true():
    """Test is_subscribed returns True when subscribed"""

async def test_is_subscribed_false():
    """Test is_subscribed returns False when not subscribed"""
```

#### EpisodeViewService

**File**: `backend/app/services/episode_view_service.py`
**Test File**: `backend/tests/unit/services/test_episode_view_service.py`

**Key Methods**:
- `mark_viewed(user_id, episode_id)` - Create view entry (clears red dot)
- `record_play(user_id, episode_id)` - Increment play counts atomically
- `has_viewed(user_id, episode_id)` - Check if user has viewed

**Required Tests**:
```python
async def test_mark_viewed_creates_entry():
    """Test mark_viewed creates user_episode_views entry"""

async def test_mark_viewed_idempotent():
    """Test mark_viewed is idempotent (can call multiple times)"""

async def test_record_play_increments_user_play_count():
    """Test record_play increments user_episode_views.play_count"""

async def test_record_play_increments_episode_play_count():
    """Test record_play increments episodes.play_count"""

async def test_record_play_increments_podcast_total_play_count():
    """Test record_play increments podcasts.total_play_count"""

async def test_record_play_sets_play_started_at():
    """Test first play sets play_started_at timestamp"""

async def test_has_viewed_true():
    """Test has_viewed returns True after viewing"""

async def test_has_viewed_false():
    """Test has_viewed returns False before viewing"""
```

#### PodcastStatsService

**File**: `backend/app/services/podcast_stats_service.py`
**Test File**: `backend/tests/unit/services/test_podcast_stats_service.py`

**Key Methods**:
- `get_podcast_stats(podcast_id, owner_id)` - Get stats (validates ownership)
- `get_my_public_podcasts(user_id)` - Get user's public podcasts with stats

**Required Tests**:
```python
async def test_get_podcast_stats_owner():
    """Test owner can get podcast stats"""

async def test_get_podcast_stats_non_owner_fails():
    """Test non-owner gets 403"""

async def test_get_podcast_stats_includes_episodes():
    """Test stats include episode-level play counts"""

async def test_get_my_public_podcasts():
    """Test get_my_public_podcasts returns user's public podcasts"""

async def test_get_my_public_podcasts_includes_stats():
    """Test returned podcasts include subscriber and play counts"""

async def test_get_my_public_podcasts_empty_for_free_user():
    """Test free user gets empty list (no public podcasts)"""
```

---

### Task 5: Create API Routes (TDD)

**File**: `backend/app/api/v1/subscriptions.py`
**Test File**: `backend/tests/integration/api/test_subscriptions_api.py`

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.subscription import (
    SubscriptionResponse,
    SubscriptionListResponse,
    SubscriptionFeedResponse,
    UnreadCountResponse,
)
from app.services.subscription_service import SubscriptionService

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])


@router.post("/{podcast_id}", response_model=SubscriptionResponse, status_code=201)
async def subscribe_to_podcast(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Subscribe to a public podcast."""
    service = SubscriptionService(db)
    return await service.subscribe(current_user.user_id, podcast_id)


@router.delete("/{podcast_id}")
async def unsubscribe_from_podcast(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Unsubscribe from a podcast."""
    service = SubscriptionService(db)
    await service.unsubscribe(current_user.user_id, podcast_id)
    return {"message": "Successfully unsubscribed"}


@router.get("", response_model=SubscriptionListResponse)
async def list_subscriptions(
    limit: int = Query(default=20, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List user's podcast subscriptions."""
    service = SubscriptionService(db)
    return await service.get_subscriptions(current_user.user_id, limit, offset)


@router.get("/feed", response_model=SubscriptionFeedResponse)
async def get_subscription_feed(
    limit: int = Query(default=20, le=50),
    offset: int = Query(default=0, ge=0),
    podcast_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get episodes from subscribed podcasts."""
    service = SubscriptionService(db)
    return await service.get_subscription_feed(
        current_user.user_id, limit, offset, podcast_id
    )


@router.get("/unread-count", response_model=UnreadCountResponse)
async def get_unread_count(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get count of unseen episodes from subscriptions."""
    service = SubscriptionService(db)
    count = await service.get_unread_count(current_user.user_id)
    return {"count": count}
```

**Add Episode View/Play Endpoints** to `backend/app/api/v1/episodes.py`:

```python
@router.post("/{episode_id}/view")
async def mark_episode_viewed(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark episode as viewed (clears red dot)."""
    service = EpisodeViewService(db)
    await service.mark_viewed(current_user.user_id, episode_id)
    return {"message": "Episode marked as viewed"}


@router.post("/{episode_id}/play", response_model=PlayRecordedResponse)
async def record_episode_play(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Record a play (30-second threshold reached)."""
    service = EpisodeViewService(db)
    result = await service.record_play(current_user.user_id, episode_id)
    return result
```

**Add Podcast Stats Endpoints** to `backend/app/api/v1/user_podcasts.py`:

```python
@router.get("/{podcast_id}/stats", response_model=PodcastStatsResponse)
async def get_podcast_stats(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get podcast statistics (owner only)."""
    service = PodcastStatsService(db)
    return await service.get_podcast_stats(podcast_id, current_user.user_id)


@router.get("/my-public", response_model=MyPublicPodcastsResponse)
async def list_my_public_podcasts(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List user's public podcasts with stats (Pro only)."""
    # Check Pro tier
    tier_service = TierService(db)
    has_access = await tier_service.check_feature_access(
        current_user.user_id, "can_publish_publicly"
    )
    if not has_access:
        raise HTTPException(
            status_code=403,
            detail={
                "detail": "Viewing public podcast stats requires Pro subscription",
                "error_code": "TIER_RESTRICTION",
            }
        )

    service = PodcastStatsService(db)
    return await service.get_my_public_podcasts(current_user.user_id)
```

**Required Integration Tests**:
```python
# test_subscriptions_api.py
async def test_subscribe_to_podcast():
    """Test POST /subscriptions/{podcast_id} creates subscription"""

async def test_subscribe_requires_auth():
    """Test 401 without authentication"""

async def test_subscribe_to_private_podcast_fails():
    """Test 400 when subscribing to private podcast"""

async def test_subscribe_twice_fails():
    """Test 400 when already subscribed"""

async def test_unsubscribe_from_podcast():
    """Test DELETE /subscriptions/{podcast_id} removes subscription"""

async def test_unsubscribe_not_subscribed():
    """Test 404 when not subscribed"""

async def test_list_subscriptions():
    """Test GET /subscriptions returns subscribed podcasts"""

async def test_list_subscriptions_pagination():
    """Test pagination works correctly"""

async def test_subscription_feed():
    """Test GET /subscriptions/feed returns episodes"""

async def test_subscription_feed_only_public_episodes():
    """Test feed only includes public episodes"""

async def test_subscription_feed_is_new_flag():
    """Test isNew flag is correct"""

async def test_unread_count():
    """Test GET /subscriptions/unread-count returns count"""

# test_episode_views_api.py
async def test_mark_episode_viewed():
    """Test POST /episodes/{id}/view marks as viewed"""

async def test_mark_viewed_idempotent():
    """Test marking viewed twice succeeds"""

async def test_record_episode_play():
    """Test POST /episodes/{id}/play records play"""

async def test_record_play_increments_counts():
    """Test play increments all related counts"""

# test_podcast_stats_api.py
async def test_get_podcast_stats_owner():
    """Test GET /podcasts/{id}/stats for owner"""

async def test_get_podcast_stats_non_owner():
    """Test 403 for non-owner"""

async def test_my_public_podcasts_pro_user():
    """Test GET /podcasts/my-public for Pro user"""

async def test_my_public_podcasts_free_user():
    """Test 403 for Free user"""
```

---

### Task 6: Update Existing Models

**1. `backend/app/models/podcast.py`**:
```python
# Add columns
subscriber_count = Column(Integer, nullable=False, server_default="0")
total_play_count = Column(Integer, nullable=False, server_default="0")

# Add relationship
subscribers = relationship("UserPodcastSubscription", back_populates="podcast", cascade="all, delete-orphan")
```

**2. `backend/app/models/episode.py`**:
```python
# Add column
play_count = Column(Integer, nullable=False, server_default="0")

# Add relationship
user_views = relationship("UserEpisodeView", back_populates="episode", cascade="all, delete-orphan")
```

**3. `backend/app/models/user.py`**:
```python
# Add relationships
podcast_subscriptions = relationship("UserPodcastSubscription", back_populates="user", cascade="all, delete-orphan")
episode_views = relationship("UserEpisodeView", back_populates="user", cascade="all, delete-orphan")
```

**4. `backend/app/models/__init__.py`**:
```python
from app.models.user_podcast_subscription import UserPodcastSubscription
from app.models.user_episode_view import UserEpisodeView
```

---

### Task 7: Update db_datamodel.md

Add the new tables documentation per Design Document Section 3.5.

**Update table count** in the header.

**Add new tables**:
- `user_podcast_subscriptions`
- `user_episode_views`

**Update existing tables**:
- `podcasts` - add subscriber_count, total_play_count columns
- `episodes` - add play_count column

---

## Implementation Workflow

```
Step 1: Create Feature Branch
git checkout -b feature/F083-subscriptions-backend

Step 2: Create Migration
alembic revision -m "F083: Add subscription and episode view tracking"
# Implement upgrade() and downgrade()
alembic upgrade head

Step 3: RED Phase - Write Failing Tests
# Write ALL tests first for:
# - Models, Schemas, Services, API

Step 4: GREEN Phase - Implement to Pass Tests
# Implement in order:
# 1. Models
# 2. Schemas
# 3. Services
# 4. API Routes
# 5. Register routers

Step 5: REFACTOR Phase - Clean Up
# Add docstrings, type hints, clean imports

Step 6: Update Documentation
# Update db_datamodel.md with new tables and columns

Step 7: Verify
pytest backend/tests/unit/ -v --cov=backend/app --cov-report=term-missing
pytest backend/tests/integration/api/test_subscriptions_api.py -v
pytest backend/tests/integration/api/test_podcast_stats_api.py -v
ruff check backend/
mypy backend/
bandit -r backend/app/

Step 8: Generate Report
# Create docs/reports/F083-backend-implementation-report.md
```

---

## Critical Requirements Checklist

### Must Complete (AUTO-FAIL if missing):
- [ ] Tests written BEFORE implementation (TDD)
- [ ] Test coverage >= 85% for new code
- [ ] All tests passing
- [ ] No linting errors (ruff check passes)
- [ ] No type errors (mypy passes)
- [ ] No security issues (bandit scan clean)
- [ ] Response matches OpenAPI schema (camelCase)
- [ ] Subscription increments/decrements subscriber_count atomically
- [ ] Play count updates atomically (all 3 tables)
- [ ] Owner-only access enforced on stats endpoints
- [ ] Pro-tier check on /my-public endpoint
- [ ] db_datamodel.md updated in same commit

### Forbidden Practices (DO NOT DO):
- No skip writing tests
- No write implementation before tests
- No leave TODO comments
- No N+1 queries
- No race conditions on count updates (use atomic operations)
- No expose stats to non-owners
- No forget to update db_datamodel.md

---

## Output Deliverables

1. **New Files Created**:
   - `backend/alembic/versions/2025_12_XX_f083_subscriptions.py`
   - `backend/app/models/user_podcast_subscription.py`
   - `backend/app/models/user_episode_view.py`
   - `backend/app/schemas/subscription.py`
   - `backend/app/services/subscription_service.py`
   - `backend/app/services/episode_view_service.py`
   - `backend/app/services/podcast_stats_service.py`
   - `backend/app/api/v1/subscriptions.py`
   - `backend/tests/unit/models/test_user_podcast_subscription.py`
   - `backend/tests/unit/models/test_user_episode_view.py`
   - `backend/tests/unit/services/test_subscription_service.py`
   - `backend/tests/unit/services/test_episode_view_service.py`
   - `backend/tests/unit/services/test_podcast_stats_service.py`
   - `backend/tests/unit/schemas/test_subscription_schema.py`
   - `backend/tests/integration/api/test_subscriptions_api.py`
   - `backend/tests/integration/api/test_podcast_stats_api.py`

2. **Files Modified**:
   - `backend/app/models/__init__.py`
   - `backend/app/models/user.py`
   - `backend/app/models/podcast.py`
   - `backend/app/models/episode.py`
   - `backend/app/api/v1/__init__.py`
   - `backend/app/api/v1/episodes.py`
   - `backend/app/api/v1/user_podcasts.py`
   - `docs/db_datamodel.md`

3. **Verification Results**:
   - pytest output with coverage
   - ruff check output
   - mypy check output
   - bandit scan output

4. **Implementation Report**:
   - `docs/reports/F083-backend-implementation-report.md`

---

## Success Criteria

Your implementation is successful if:
- All tests pass (100% pass rate)
- Test coverage >= 85%
- No linting errors
- No type errors
- No security issues
- API responses match OpenAPI schema (camelCase)
- Subscription count updates work atomically
- Play count tracking works correctly
- Stats only visible to podcast owner
- db_datamodel.md updated correctly
