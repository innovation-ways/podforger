# F027 Implementation Prompt: Podcast Subscription System

## Context

You are an AI developer implementing the **Podcast Subscription System** for PodForger. This feature enables users to subscribe to public podcasts (similar to YouTube channel subscriptions), creating a persistent relationship between users and podcast creators. Users can follow podcasts, receive notifications about new episodes, and access a personalized feed of content.

## Required Reading (READ THESE FIRST)

**CRITICAL**: Read these documents in order before starting implementation:

1. **Project Instructions**:
   - `CLAUDE.md` - TDD requirements, quality standards, AI-first development philosophy

2. **Database Schema**:
   - `docs/db_datamodel.md` - Existing tables: users (user_id), podcasts (podcast_id, is_public), episodes (episode_id)

3. **Design Document**:
   - `docs/design/F027-Podcast-Subscription-System.md` - Complete specification (1040 lines)

4. **Related Designs**:
   - `docs/design/DD-F004-Podcast-Wizard.md` - Podcast creation wizard (is_public field context)

## Your Task

Implement Podcast Subscription System including:

1. **Database Migration** (New `podcast_subscriptions` table with indexes and triggers)
2. **SQLAlchemy Model** (PodcastSubscription model with relationships)
3. **Pydantic Schemas** (Request/response schemas for 7 API endpoints)
4. **SubscriptionService** (Business logic: subscribe, unsubscribe, get subscriptions, subscriber count, feed)
5. **API Endpoints** (7 endpoints for subscription management)
6. **Frontend Components** (SubscribeButton, Subscriptions page, Subscription feed)
7. **Frontend API Client** (TypeScript functions for all endpoints)

**Time Estimate**: 18-24 hours

---

## Implementation Order

### Phase 1: Dependencies (30 minutes)

**Verify existing dependencies**:
```toml
# These should already be installed from Phase 1
sqlalchemy = "^2.0.0"
alembic = "^1.12.0"
fastapi = "^0.104.0"
pydantic = "^2.0.0"
structlog = "^23.2.0"
pytest = "^7.4.0"
pytest-asyncio = "^0.21.0"
```

**No new dependencies required** - all tools already available.

**Verify database schema**:
```bash
# Check that required tables exist
psql -d podforger -c "\d users"
psql -d podforger -c "\d podcasts"
psql -d podforger -c "\d episodes"
```

**Expected Output**: All three tables should exist with is_public column in podcasts table.

**Migrations needed**: Yes - create `podcast_subscriptions` table (Phase 2)

---

### Phase 2: TDD - Write Tests FIRST (4 hours)

**CRITICAL**: Write ALL tests BEFORE implementing any services or endpoints.

#### Unit Tests: SubscriptionService (40 tests)

**File**: `backend/tests/unit/test_subscription_service.py`

**Test List**:
1. `test_subscribe_to_public_podcast_success` - User can subscribe to public podcast
2. `test_subscribe_to_private_podcast_fails` - Cannot subscribe to private podcast (403)
3. `test_subscribe_to_nonexistent_podcast_fails` - Cannot subscribe to non-existent podcast (404)
4. `test_subscribe_idempotent_returns_existing` - Subscribing twice returns same subscription
5. `test_subscribe_creates_with_notification_enabled` - notification_enabled defaults to True
6. `test_subscribe_creates_with_notification_disabled` - Can set notification_enabled to False
7. `test_resubscribe_after_unsubscribe_reactivates` - Resubscribing clears unsubscribed_at
8. `test_unsubscribe_sets_soft_delete_timestamp` - Unsubscribe sets unsubscribed_at
9. `test_unsubscribe_when_not_subscribed_fails` - Cannot unsubscribe if not subscribed
10. `test_get_user_subscriptions_returns_active_only` - Only returns active subscriptions
11. `test_get_user_subscriptions_includes_podcast_details` - Joins podcast data
12. `test_get_user_subscriptions_pagination_works` - Page and limit work correctly
13. `test_get_user_subscriptions_sort_recent` - Sort by subscribed_at DESC
14. `test_get_user_subscriptions_sort_alphabetical` - Sort by podcast title ASC
15. `test_get_user_subscriptions_calculates_unread_count` - Counts episodes after last_viewed
16. `test_get_user_subscriptions_empty_when_no_subscriptions` - Returns empty list
17. `test_get_subscriber_count_returns_correct_count` - Counts active subscriptions
18. `test_get_subscriber_count_excludes_unsubscribed` - Only counts active (unsubscribed_at IS NULL)
19. `test_get_subscriber_count_returns_zero_for_no_subscribers` - Returns 0 when none
20. `test_is_user_subscribed_returns_true_when_subscribed` - Check subscription status
21. `test_is_user_subscribed_returns_false_when_not_subscribed` - Check subscription status
22. `test_toggle_notification_enabled_updates_preference` - Can toggle notifications
23. `test_toggle_notification_requires_ownership` - Cannot toggle other user's subscription
24. `test_get_subscription_feed_returns_recent_episodes` - Returns episodes from subscribed podcasts
25. `test_get_subscription_feed_marks_new_episodes` - is_new flag for unread episodes
26. `test_get_subscription_feed_pagination_works` - Feed pagination
27. `test_get_subscription_feed_filters_by_since_date` - Filter episodes by date
28. `test_get_subscription_feed_orders_by_published_date_desc` - Most recent first
29. `test_get_subscription_feed_empty_when_no_subscriptions` - Returns empty when no subs
30. `test_mark_episode_viewed_updates_last_viewed` - Updates last_viewed_episode_id
31. `test_mark_episode_viewed_requires_ownership` - Cannot update other user's subscription
32. `test_mark_episode_viewed_requires_episode_in_podcast` - Episode must belong to podcast
33. `test_subscribe_prevents_self_subscription` - User cannot subscribe to own podcast
34. `test_unique_constraint_one_sub_per_user_podcast` - Database enforces unique constraint
35. `test_cascade_delete_when_user_deleted` - Subscription deleted when user deleted
36. `test_cascade_delete_when_podcast_deleted` - Subscription deleted when podcast deleted
37. `test_set_null_when_episode_deleted` - last_viewed_episode_id set to NULL
38. `test_updated_at_auto_updates_on_change` - Trigger updates updated_at
39. `test_subscription_active_property_true_when_active` - is_active property
40. `test_subscription_active_property_false_when_unsubscribed` - is_active property

**Test Example**:
```python
import pytest
from backend.app.services.subscription_service import SubscriptionService
from backend.app.models.podcast_subscription import PodcastSubscription
from backend.app.models.podcast import Podcast
from backend.app.models.user import User
from sqlalchemy.ext.asyncio import AsyncSession

class TestSubscriptionService:

    @pytest.mark.asyncio
    async def test_subscribe_to_public_podcast_success(
        self,
        db_session: AsyncSession,
        test_user: User,
        public_podcast: Podcast
    ):
        """Test that user can subscribe to a public podcast"""
        # Arrange
        service = SubscriptionService(db_session)

        # Act
        subscription = await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id,
            notification_enabled=True
        )

        # Assert
        assert subscription.user_id == test_user.user_id
        assert subscription.podcast_id == public_podcast.podcast_id
        assert subscription.notification_enabled is True
        assert subscription.unsubscribed_at is None
        assert subscription.is_active is True

    @pytest.mark.asyncio
    async def test_subscribe_to_private_podcast_fails(
        self,
        db_session: AsyncSession,
        test_user: User,
        private_podcast: Podcast
    ):
        """Test that user cannot subscribe to a non-public podcast"""
        # Arrange
        service = SubscriptionService(db_session)

        # Act & Assert
        with pytest.raises(PermissionError, match="Podcast is not public"):
            await service.subscribe(
                user_id=test_user.user_id,
                podcast_id=private_podcast.podcast_id
            )

    @pytest.mark.asyncio
    async def test_subscribe_idempotent_returns_existing(
        self,
        db_session: AsyncSession,
        test_user: User,
        public_podcast: Podcast
    ):
        """Test that subscribing twice returns the same subscription (idempotent)"""
        # Arrange
        service = SubscriptionService(db_session)
        sub1 = await service.subscribe(test_user.user_id, public_podcast.podcast_id)

        # Act
        sub2 = await service.subscribe(test_user.user_id, public_podcast.podcast_id)

        # Assert
        assert sub1.subscription_id == sub2.subscription_id
```

**Run tests** (they should FAIL):
```bash
pytest backend/tests/unit/test_subscription_service.py -v
# Expected: 40 failed (service doesn't exist yet)
```

#### Integration Tests: Subscription API (20 tests)

**File**: `backend/tests/integration/test_subscription_api.py`

**Test List**:
1. `test_subscribe_endpoint_creates_subscription_201` - POST /podcasts/{id}/subscribe
2. `test_subscribe_endpoint_returns_existing_200` - POST /podcasts/{id}/subscribe (already subscribed)
3. `test_subscribe_endpoint_podcast_not_found_404` - POST with invalid podcast_id
4. `test_subscribe_endpoint_podcast_not_public_403` - POST to private podcast
5. `test_subscribe_endpoint_unauthorized_401` - POST without auth token
6. `test_unsubscribe_endpoint_success_200` - DELETE /podcasts/{id}/subscribe
7. `test_unsubscribe_endpoint_not_subscribed_404` - DELETE when not subscribed
8. `test_unsubscribe_endpoint_unauthorized_401` - DELETE without auth token
9. `test_get_subscriptions_endpoint_returns_list_200` - GET /subscriptions
10. `test_get_subscriptions_endpoint_pagination` - GET /subscriptions?page=2&limit=10
11. `test_get_subscriptions_endpoint_sort_recent` - GET /subscriptions?sort=recent
12. `test_get_subscriptions_endpoint_sort_alphabetical` - GET /subscriptions?sort=alphabetical
13. `test_get_subscriptions_endpoint_unauthorized_401` - GET without auth token
14. `test_get_subscriber_count_endpoint_returns_count_200` - GET /podcasts/{id}/subscribers/count
15. `test_get_subscriber_count_endpoint_not_found_404` - GET with invalid podcast_id
16. `test_toggle_notifications_endpoint_updates_200` - PATCH /subscriptions/{id}/notifications
17. `test_toggle_notifications_endpoint_forbidden_403` - PATCH other user's subscription
18. `test_subscription_feed_endpoint_returns_episodes_200` - GET /subscriptions/feed
19. `test_mark_viewed_endpoint_updates_last_viewed_200` - POST /subscriptions/{id}/mark-viewed
20. `test_mark_viewed_endpoint_forbidden_403` - POST to other user's subscription

**Run tests** (they should FAIL):
```bash
pytest backend/tests/integration/test_subscription_api.py -v
# Expected: 20 failed (endpoints don't exist yet)
```

#### Edge Case Tests (Additional coverage)

**Critical edge cases to test**:
- User cannot subscribe to their own podcast
- Soft delete pattern: unsubscribed_at set correctly
- Resubscribe clears unsubscribed_at (reactivation)
- Subscriber count excludes soft-deleted subscriptions
- Feed only shows episodes from active subscriptions
- Partial indexes used for performance (verify EXPLAIN)

### Expected Test Status After Phase 2

```
Total: 60+ failed, 0 passed
```

**This is CORRECT**. You've written tests that describe the desired behavior.

---

### Phase 3: Implement Database Migration (1 hour)

**File**: `backend/alembic/versions/2025_11_10_1500_f027_podcast_subscriptions.py`

#### Implementation Checklist

- [ ] Migration file created with correct naming
- [ ] `upgrade()` function creates `podcast_subscriptions` table
- [ ] All columns defined with correct types and constraints
- [ ] Foreign keys created with ON DELETE CASCADE/SET NULL
- [ ] Unique constraint on (user_id, podcast_id)
- [ ] 4 indexes created (including partial indexes)
- [ ] Trigger function created for updated_at auto-update
- [ ] Trigger created on UPDATE
- [ ] Table and column comments added
- [ ] `downgrade()` function drops all objects in reverse order

#### Key Implementation from Design Document

**Migration upgrade():**
```python
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

def upgrade():
    # Create table
    op.create_table(
        'podcast_subscriptions',
        sa.Column('subscription_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('podcast_id', sa.Integer(), nullable=False),
        sa.Column('subscribed_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('notification_enabled', sa.Boolean(), server_default=sa.text('true'), nullable=False),
        sa.Column('last_viewed_episode_id', sa.Integer(), nullable=True),
        sa.Column('unsubscribed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], name='fk_podcast_subscriptions_user', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['podcast_id'], ['podcasts.podcast_id'], name='fk_podcast_subscriptions_podcast', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['last_viewed_episode_id'], ['episodes.episode_id'], name='fk_podcast_subscriptions_last_episode', ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('subscription_id', name='pk_podcast_subscriptions'),
        sa.UniqueConstraint('user_id', 'podcast_id', name='uq_user_podcast_subscription')
    )

    # Create indexes (including partial indexes for active subscriptions)
    op.create_index(
        'idx_podcast_subscriptions_user_id',
        'podcast_subscriptions',
        ['user_id'],
        postgresql_where=sa.text('unsubscribed_at IS NULL')
    )
    op.create_index(
        'idx_podcast_subscriptions_podcast_id',
        'podcast_subscriptions',
        ['podcast_id'],
        postgresql_where=sa.text('unsubscribed_at IS NULL')
    )
    op.create_index(
        'idx_podcast_subscriptions_subscribed_at',
        'podcast_subscriptions',
        [sa.text('subscribed_at DESC')]
    )
    op.create_index(
        'idx_podcast_subscriptions_active',
        'podcast_subscriptions',
        ['user_id', sa.text('subscribed_at DESC')],
        postgresql_where=sa.text('unsubscribed_at IS NULL')
    )

    # Create trigger function for updated_at
    op.execute("""
        CREATE OR REPLACE FUNCTION update_podcast_subscriptions_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = CURRENT_TIMESTAMP;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)

    # Create trigger
    op.execute("""
        CREATE TRIGGER trigger_update_podcast_subscriptions_updated_at
            BEFORE UPDATE ON podcast_subscriptions
            FOR EACH ROW
            EXECUTE FUNCTION update_podcast_subscriptions_updated_at();
    """)

    # Add comments
    op.execute("COMMENT ON TABLE podcast_subscriptions IS 'User subscriptions to public podcasts (follow/unfollow tracking)'")
    op.execute("COMMENT ON COLUMN podcast_subscriptions.notification_enabled IS 'Whether user wants email notifications for new episodes'")

def downgrade():
    # Drop in reverse order
    op.execute('DROP TRIGGER IF EXISTS trigger_update_podcast_subscriptions_updated_at ON podcast_subscriptions')
    op.execute('DROP FUNCTION IF EXISTS update_podcast_subscriptions_updated_at()')
    op.drop_index('idx_podcast_subscriptions_active', table_name='podcast_subscriptions')
    op.drop_index('idx_podcast_subscriptions_subscribed_at', table_name='podcast_subscriptions')
    op.drop_index('idx_podcast_subscriptions_podcast_id', table_name='podcast_subscriptions')
    op.drop_index('idx_podcast_subscriptions_user_id', table_name='podcast_subscriptions')
    op.drop_table('podcast_subscriptions')
```

#### Run Migration

```bash
# Apply migration
alembic upgrade head

# Verify table created
psql -d podforger -c "\d podcast_subscriptions"

# Verify indexes created
psql -d podforger -c "\di podcast_subscriptions*"

# Test rollback
alembic downgrade -1

# Verify table dropped
psql -d podforger -c "\d podcast_subscriptions"
# Should return: relation "podcast_subscriptions" does not exist

# Re-apply migration
alembic upgrade head
```

---

### Phase 4: Implement SQLAlchemy Model (1 hour)

**File**: `backend/app/models/podcast_subscription.py`

#### Implementation Checklist

- [ ] Class: `PodcastSubscription`
- [ ] All columns defined with correct types
- [ ] Relationships to User, Podcast, Episode
- [ ] Property: `is_active` (returns unsubscribed_at is None)
- [ ] Indexes defined via `__table_args__`
- [ ] Type hints on all fields
- [ ] Docstrings for class and properties

#### Implementation Example

```python
from sqlalchemy import Column, Integer, Boolean, DateTime, ForeignKey, Index, text
from sqlalchemy.orm import relationship
from backend.app.core.database import Base
from datetime import datetime
from typing import Optional

class PodcastSubscription(Base):
    """
    User subscription to a public podcast.

    Implements soft delete pattern (unsubscribed_at tracks when user unsubscribed).
    Supports email notifications and tracks last viewed episode for unread badges.
    """

    __tablename__ = "podcast_subscriptions"

    subscription_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False
    )
    podcast_id = Column(
        Integer,
        ForeignKey("podcasts.podcast_id", ondelete="CASCADE"),
        nullable=False
    )
    subscribed_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text('CURRENT_TIMESTAMP')
    )
    notification_enabled = Column(
        Boolean,
        nullable=False,
        server_default=text('true')
    )
    last_viewed_episode_id = Column(
        Integer,
        ForeignKey("episodes.episode_id", ondelete="SET NULL"),
        nullable=True
    )
    unsubscribed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text('CURRENT_TIMESTAMP')
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text('CURRENT_TIMESTAMP'),
        onupdate=datetime.utcnow
    )

    # Relationships
    user = relationship("User", back_populates="podcast_subscriptions")
    podcast = relationship("Podcast", back_populates="subscriptions")
    last_viewed_episode = relationship("Episode", foreign_keys=[last_viewed_episode_id])

    # Indexes (partial indexes for performance)
    __table_args__ = (
        Index(
            'idx_podcast_subscriptions_user_id',
            'user_id',
            postgresql_where=text('unsubscribed_at IS NULL')
        ),
        Index(
            'idx_podcast_subscriptions_podcast_id',
            'podcast_id',
            postgresql_where=text('unsubscribed_at IS NULL')
        ),
        Index(
            'idx_podcast_subscriptions_subscribed_at',
            text('subscribed_at DESC')
        ),
        Index(
            'idx_podcast_subscriptions_active',
            'user_id',
            text('subscribed_at DESC'),
            postgresql_where=text('unsubscribed_at IS NULL')
        ),
    )

    @property
    def is_active(self) -> bool:
        """Check if subscription is active (not unsubscribed)"""
        return self.unsubscribed_at is None

    def __repr__(self) -> str:
        return (
            f"<PodcastSubscription("
            f"id={self.subscription_id}, "
            f"user_id={self.user_id}, "
            f"podcast_id={self.podcast_id}, "
            f"active={self.is_active})>"
        )
```

**Update User model** (`backend/app/models/user.py`):
```python
# Add relationship
podcast_subscriptions = relationship("PodcastSubscription", back_populates="user", cascade="all, delete-orphan")
```

**Update Podcast model** (`backend/app/models/podcast.py`):
```python
# Add relationship
subscriptions = relationship("PodcastSubscription", back_populates="podcast", cascade="all, delete-orphan")
```

---

### Phase 5: Implement Pydantic Schemas (1 hour)

**File**: `backend/app/schemas/subscription.py`

#### Schemas to Implement

- [ ] `SubscribeRequest` - Request schema for subscribe endpoint
- [ ] `SubscriptionResponse` - Response schema for subscription details
- [ ] `SubscriptionsListResponse` - Response schema for list of subscriptions
- [ ] `SubscriberCountResponse` - Response schema for subscriber count
- [ ] `ToggleNotificationRequest` - Request schema for notification toggle
- [ ] `SubscriptionFeedResponse` - Response schema for subscription feed
- [ ] `MarkViewedRequest` - Request schema for mark episode viewed
- [ ] Field validation with Pydantic validators

#### Implementation Example

```python
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from datetime import datetime

class SubscribeRequest(BaseModel):
    """Request schema for subscribing to a podcast"""
    notification_enabled: bool = Field(default=True, description="Enable email notifications")

class LatestEpisodeInfo(BaseModel):
    """Latest episode information for subscription"""
    episode_id: int
    title: str
    published_date: datetime

    model_config = ConfigDict(from_attributes=True)

class SubscriptionResponse(BaseModel):
    """Response schema for subscription details"""
    subscription_id: int
    user_id: int
    podcast_id: int
    podcast_title: str
    podcast_description: Optional[str] = None
    podcast_cover_image_url: Optional[str] = None
    owner_name: str
    subscribed_at: datetime
    notification_enabled: bool
    unread_episode_count: int = 0
    latest_episode: Optional[LatestEpisodeInfo] = None

    model_config = ConfigDict(from_attributes=True)

class SubscriptionsListResponse(BaseModel):
    """Response schema for list of subscriptions"""
    subscriptions: List[SubscriptionResponse]
    total: int
    page: int
    limit: int
    has_more: bool

class SubscriberCountResponse(BaseModel):
    """Response schema for subscriber count"""
    podcast_id: int
    subscriber_count: int
    is_subscribed: bool = False

class ToggleNotificationRequest(BaseModel):
    """Request schema for toggling notification preferences"""
    notification_enabled: bool

class EpisodeFeedItem(BaseModel):
    """Episode item in subscription feed"""
    episode_id: int
    podcast_id: int
    podcast_title: str
    podcast_cover_image_url: Optional[str] = None
    episode_number: int
    title: str
    description: Optional[str] = None
    audio_file_url: Optional[str] = None
    duration_seconds: Optional[int] = None
    published_date: datetime
    is_new: bool = False

    model_config = ConfigDict(from_attributes=True)

class SubscriptionFeedResponse(BaseModel):
    """Response schema for subscription feed"""
    episodes: List[EpisodeFeedItem]
    total: int
    page: int
    limit: int
    has_more: bool

class MarkViewedRequest(BaseModel):
    """Request schema for marking episode as viewed"""
    episode_id: int = Field(..., gt=0, description="Episode ID to mark as viewed")
```

---

### Phase 6: Implement SubscriptionService (3 hours)

**File**: `backend/app/services/subscription_service.py`

#### Implementation Checklist

- [ ] Class: `SubscriptionService`
- [ ] Method: `subscribe(user_id, podcast_id, notification_enabled)` - Subscribe to podcast
- [ ] Method: `unsubscribe(user_id, podcast_id)` - Unsubscribe from podcast
- [ ] Method: `get_user_subscriptions(user_id, page, limit, sort)` - Get user's subscriptions
- [ ] Method: `get_subscriber_count(podcast_id)` - Get subscriber count
- [ ] Method: `is_user_subscribed(user_id, podcast_id)` - Check subscription status
- [ ] Method: `toggle_notification(subscription_id, user_id, enabled)` - Toggle notifications
- [ ] Method: `get_subscription_feed(user_id, page, limit, since)` - Get episode feed
- [ ] Method: `mark_episode_viewed(subscription_id, user_id, episode_id)` - Update last viewed
- [ ] Logging: All operations with structlog
- [ ] Type hints: All functions have type annotations
- [ ] Docstrings: All public methods documented
- [ ] Error handling: Proper exceptions for all error cases

See Design Document Section 8.1 for complete implementation example.

#### Run Unit Tests (should PASS now)

```bash
pytest backend/tests/unit/test_subscription_service.py -v

# Expected output:
# Total: 40 passed, 0 failed
```

---

### Phase 7: Implement API Endpoints (2 hours)

**File**: `backend/app/api/v1/subscriptions.py`

#### Endpoints to Implement

- [ ] `POST /api/v1/podcasts/{podcast_id}/subscribe` - Subscribe to podcast
- [ ] `DELETE /api/v1/podcasts/{podcast_id}/subscribe` - Unsubscribe from podcast
- [ ] `GET /api/v1/subscriptions` - Get user's subscriptions
- [ ] `GET /api/v1/podcasts/{podcast_id}/subscribers/count` - Get subscriber count
- [ ] `PATCH /api/v1/subscriptions/{subscription_id}/notifications` - Toggle notifications
- [ ] `GET /api/v1/subscriptions/feed` - Get subscription feed
- [ ] `POST /api/v1/subscriptions/{subscription_id}/mark-viewed` - Mark episode viewed

#### Security Requirements

**All endpoints (except subscriber count) require**:
- JWT authentication via `Depends(get_current_user)`
- Authorization checks (user owns subscription)

**Role Requirements**:
- Subscribe/Unsubscribe: Any authenticated user
- Get subscriptions: Own subscriptions only
- Toggle notifications: Subscription owner only
- Mark viewed: Subscription owner only

#### Endpoint Example

```python
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.core.database import get_db_session
from backend.app.core.auth import get_current_user
from backend.app.models.user import User
from backend.app.services.subscription_service import SubscriptionService
from backend.app.schemas.subscription import (
    SubscribeRequest,
    SubscriptionResponse,
    SubscriptionsListResponse,
    SubscriberCountResponse,
)
import structlog

router = APIRouter(prefix="/api/v1", tags=["subscriptions"])
logger = structlog.get_logger()

@router.post(
    "/podcasts/{podcast_id}/subscribe",
    response_model=SubscriptionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Subscribe to a podcast",
    description="Subscribe to a public podcast. Idempotent - returns existing subscription if already subscribed."
)
async def subscribe_to_podcast(
    podcast_id: int,
    request: SubscribeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Subscribe user to a public podcast"""
    service = SubscriptionService(db)

    try:
        subscription = await service.subscribe(
            user_id=current_user.user_id,
            podcast_id=podcast_id,
            notification_enabled=request.notification_enabled
        )

        # Get subscriber count
        subscriber_count = await service.get_subscriber_count(podcast_id)

        logger.info(
            "user_subscribed_to_podcast",
            user_id=current_user.user_id,
            podcast_id=podcast_id,
            subscription_id=subscription.subscription_id
        )

        return SubscriptionResponse(
            subscription_id=subscription.subscription_id,
            user_id=subscription.user_id,
            podcast_id=subscription.podcast_id,
            podcast_title=subscription.podcast.title,
            podcast_description=subscription.podcast.description,
            podcast_cover_image_url=f"/api/v1/podcasts/{podcast_id}/cover",
            owner_name=f"{subscription.podcast.user.first_name} {subscription.podcast.user.last_name}",
            subscribed_at=subscription.subscribed_at,
            notification_enabled=subscription.notification_enabled,
            unread_episode_count=0,
            subscriber_count=subscriber_count
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

@router.delete(
    "/podcasts/{podcast_id}/subscribe",
    status_code=status.HTTP_200_OK,
    summary="Unsubscribe from a podcast"
)
async def unsubscribe_from_podcast(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Unsubscribe user from a podcast (soft delete)"""
    service = SubscriptionService(db)

    try:
        await service.unsubscribe(
            user_id=current_user.user_id,
            podcast_id=podcast_id
        )

        logger.info(
            "user_unsubscribed_from_podcast",
            user_id=current_user.user_id,
            podcast_id=podcast_id
        )

        return {
            "message": "Successfully unsubscribed from podcast",
            "podcast_id": podcast_id
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )

# Implement remaining 5 endpoints following same pattern...
```

#### Run Integration Tests (should PASS now)

```bash
pytest backend/tests/integration/test_subscription_api.py -v

# Expected output:
# Total: 20 passed, 0 failed
```

---

### Phase 8: Frontend Components (4 hours)

**Files to Create**:
- `frontend/components/SubscribeButton.tsx` - Subscribe/unsubscribe button component
- `frontend/app/subscriptions/page.tsx` - My Subscriptions page
- `frontend/app/subscriptions/feed/page.tsx` - Subscription feed page
- `frontend/lib/api/subscriptions.ts` - API client functions
- `frontend/types/subscription.ts` - TypeScript types

See Design Document Section 8.2 for complete implementation examples.

#### Component Checklist

- [ ] SubscribeButton shows correct state (subscribed/unsubscribed)
- [ ] SubscribeButton handles loading states
- [ ] SubscribeButton shows subscriber count
- [ ] Subscriptions page displays list with pagination
- [ ] Subscriptions page shows unread badges
- [ ] Feed page displays recent episodes from subscribed podcasts
- [ ] Notification toggle component works
- [ ] All components use TypeScript with proper types
- [ ] Error handling with toast notifications
- [ ] Loading states with skeletons

---

### Phase 9: Security Implementation (1 hour)

#### Security Checklist

- [ ] JWT authentication on all protected endpoints
- [ ] Authorization: User can only manage own subscriptions
- [ ] Input validation with Pydantic schemas
- [ ] Prevent subscribing to private podcasts (is_public check)
- [ ] Prevent subscribing to own podcasts
- [ ] SQL injection prevention (SQLAlchemy ORM only)
- [ ] No sensitive data in logs
- [ ] Rate limiting (standard 60 req/min per user)

#### Run Security Tests

```bash
# Security scan
bandit -r backend/app/ -ll

# Expected: No HIGH or CRITICAL issues
```

---

### Phase 10: Observability (1 hour)

#### Metrics to Implement

**File**: `backend/app/metrics/subscription_metrics.py`

```python
from prometheus_client import Counter, Gauge, Histogram

# Subscription metrics
subscription_created_total = Counter(
    "subscription_created_total",
    "Total subscriptions created",
    ["podcast_id"]
)

subscription_deleted_total = Counter(
    "subscription_deleted_total",
    "Total subscriptions deleted (unsubscribed)",
    ["podcast_id"]
)

active_subscriptions_gauge = Gauge(
    "active_subscriptions_total",
    "Total active subscriptions",
    ["podcast_id"]
)

subscription_api_duration_seconds = Histogram(
    "subscription_api_duration_seconds",
    "Subscription API endpoint duration",
    ["endpoint", "method"]
)
```

#### Logging to Implement

All subscription operations logged:

```python
logger.info(
    "podcast_subscribed",
    user_id=user_id,
    podcast_id=podcast_id,
    subscription_id=subscription.subscription_id,
    notification_enabled=notification_enabled
)

logger.info(
    "podcast_unsubscribed",
    user_id=user_id,
    podcast_id=podcast_id,
    subscription_id=subscription_id
)

logger.error(
    "subscription_failed",
    user_id=user_id,
    podcast_id=podcast_id,
    error=str(e)
)
```

---

### Phase 11: Testing & Validation (2 hours)

#### Run Full Test Suite

```bash
# All tests
pytest backend/tests/ -v --cov=backend --cov-report=term-missing

# Expected output:
# Total: 60+ passed, 0 failed
# Coverage: 85%+ for backend/app/services/subscription_service.py
# Coverage: 85%+ for backend/app/api/v1/subscriptions.py
```

#### Verify Coverage

```bash
pytest backend/tests/ --cov=backend --cov-report=html
# Open htmlcov/index.html
# Verify subscription_service.py and subscriptions.py have 85%+ coverage
```

#### Manual Testing

```bash
# Start development server
uvicorn backend.main:app --reload

# Test 1: Subscribe to podcast
curl -X POST http://localhost:8000/api/v1/podcasts/1/subscribe \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"notification_enabled": true}'

# Expected response: 201 Created with subscription details

# Test 2: Get subscriptions
curl http://localhost:8000/api/v1/subscriptions \
  -H "Authorization: Bearer <token>"

# Expected response: 200 OK with subscriptions list

# Test 3: Unsubscribe
curl -X DELETE http://localhost:8000/api/v1/podcasts/1/subscribe \
  -H "Authorization: Bearer <token>"

# Expected response: 200 OK with confirmation message
```

---

### Phase 12: Documentation Updates (1 hour)

#### Update docs/db_datamodel.md

- [ ] Update table count in header (42 → 43)
- [ ] Add podcast_subscriptions table section (copy from design doc Section 2.3)
- [ ] Update users table "Referenced By" section
- [ ] Update podcasts table "Referenced By" section
- [ ] Update episodes table "Referenced By" section

#### Update docs/api-design.md

- [ ] Add "Subscription Management API" section
- [ ] Document all 7 endpoints (copy from design doc Section 3.3)
- [ ] Include request/response examples
- [ ] Document error codes

---

### Phase 13: Code Review & Quality (1 hour)

#### Self-Review Checklist

**Code Quality**:
- [ ] All functions have type hints
- [ ] All public methods have docstrings
- [ ] No TODO comments
- [ ] No placeholder implementations
- [ ] Consistent naming (snake_case for Python, camelCase for TypeScript)

**Testing**:
- [ ] 85%+ test coverage verified
- [ ] All 60+ tests passing
- [ ] No skipped tests
- [ ] Edge cases covered (soft delete, idempotency, reactivation)

**Security**:
- [ ] JWT authentication on protected endpoints
- [ ] Authorization checks (user owns subscription)
- [ ] Input validation with Pydantic
- [ ] Cannot subscribe to private podcasts
- [ ] Cannot subscribe to own podcasts

**Observability**:
- [ ] Prometheus metrics implemented
- [ ] Structured logging implemented
- [ ] All operations logged

#### Run Linting

```bash
ruff check backend/
black --check backend/
mypy backend/

# Fix all issues before proceeding
```

---

## Success Criteria

You are DONE when ALL of the following are true:

**Functional**:
- ✅ 7 API endpoints implemented and working
- ✅ SubscriptionService with 8 methods implemented
- ✅ Database migration applied successfully
- ✅ Frontend components implemented (SubscribeButton, Subscriptions page, Feed page)
- ✅ Subscribe/unsubscribe working end-to-end
- ✅ Subscription feed showing recent episodes
- ✅ Subscriber count displayed correctly
- ✅ Notification toggle working

**Testing**:
- ✅ 60+ tests passing (40 unit + 20 integration + frontend tests)
- ✅ 85%+ test coverage verified
- ✅ No skipped tests
- ✅ Edge cases covered (soft delete, idempotency, reactivation)

**Security**:
- ✅ JWT authentication required on protected endpoints
- ✅ Authorization: User can only manage own subscriptions
- ✅ Cannot subscribe to private podcasts
- ✅ Cannot subscribe to own podcasts
- ✅ Input validation with Pydantic

**Quality**:
- ✅ Type hints on all functions
- ✅ Docstrings on all public methods
- ✅ No TODO comments
- ✅ Linting passes (ruff, black, mypy)
- ✅ Structured logging implemented
- ✅ Prometheus metrics implemented

**Documentation**:
- ✅ docs/db_datamodel.md updated (podcast_subscriptions table)
- ✅ docs/api-design.md updated (7 new endpoints)
- ✅ API endpoints documented (OpenAPI auto-generated)
- ✅ Service methods documented (docstrings)

---

## Common Pitfalls to Avoid

1. **Don't skip TDD**: Write tests FIRST, then implementation
2. **Don't forget soft delete**: Use unsubscribed_at IS NULL in all queries
3. **Don't allow private podcast subscriptions**: Check is_public = TRUE
4. **Don't allow self-subscriptions**: Prevent user subscribing to own podcast
5. **Don't forget partial indexes**: Indexes must include `WHERE unsubscribed_at IS NULL`
6. **Don't use N+1 queries**: Join podcast details in subscription list
7. **Don't forget idempotency**: Subscribe endpoint should return existing subscription
8. **Don't forget reactivation**: Resubscribe should clear unsubscribed_at
9. **Don't forget authorization**: Check subscription ownership before updates
10. **Don't forget to update relationships**: Add podcast_subscriptions to User and Podcast models

---

## Time Breakdown

| Phase | Description | Time |
|-------|-------------|------|
| 1 | Dependencies | 0.5h |
| 2 | TDD - Write Tests FIRST | 4h |
| 3 | Database Migration | 1h |
| 4 | SQLAlchemy Model | 1h |
| 5 | Pydantic Schemas | 1h |
| 6 | SubscriptionService | 3h |
| 7 | API Endpoints | 2h |
| 8 | Frontend Components | 4h |
| 9 | Security Implementation | 1h |
| 10 | Observability | 1h |
| 11 | Testing & Validation | 2h |
| 12 | Documentation Updates | 1h |
| 13 | Code Review & Quality | 1h |
| **Total** | | **22.5h** |

---

## References

- **Design Document**: `docs/design/F027-Podcast-Subscription-System.md` (complete specification)
- **Database Schema**: `docs/db_datamodel.md` (lines for users, podcasts, episodes tables)
- **Related Features**: `docs/design/DD-F004-Podcast-Wizard.md` (is_public field context)
- **TDD Methodology**: `CLAUDE.md` + `docs/AI_DEVELOPMENT_GUIDELINE.md`

---

**Remember**: Quality over speed. A well-tested, properly implemented feature with comprehensive soft-delete support and idempotency is worth more than a rushed, broken implementation.

Good luck! 🚀
