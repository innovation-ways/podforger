# Design Document: F028-Part1 - User Podcast Subscription System

**Feature ID**: F028-Part1
**Feature Name**: User Podcast Subscription System (Database & API)
**Parent Feature**: F028 - User Feed of Subscribed Podcasts
**Priority**: HIGH
**Effort Estimate**: Medium (3-4 days)
**Dependencies**: None (foundational)
**Phase**: 2 Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Implement the foundational subscription system that allows users to subscribe to podcasts and receive personalized episode feeds, similar to YouTube's subscription functionality.

### 1.2 Problem Statement

**Current State**:
- Users can discover public podcasts (DD-17 implemented)
- Users can create their own podcasts (DD-F004 implemented)
- **No way to "follow" or "subscribe" to podcasts created by others**
- No personalized feed showing episodes from subscribed podcasts
- No notification system for new episodes from subscribed podcasts

**User Pain Points**:
1. **Discovery without retention**: Users can browse public podcasts but can't save favorites
2. **Manual tracking**: Users must remember to check specific podcasts for new episodes
3. **Missed content**: Users miss new episodes from podcasts they enjoy
4. **Poor engagement**: No mechanism to build a regular listening habit
5. **No personalization**: All users see the same public discovery page

**Business Impact**:
- Low user retention (no reason to return daily)
- Low engagement metrics (no personalized content)
- Missed growth opportunity (no viral subscription mechanics)

### 1.3 Goals

**Primary Goals**:
- Users can subscribe to any public podcast with one click
- Users can unsubscribe from podcasts
- Users can view list of their subscribed podcasts
- Backend supports subscription relationship tracking
- Foundation for personalized feed (Part 2)
- Foundation for notification system (future)

**Secondary Goals**:
- Prevent duplicate subscriptions (idempotent subscribe)
- Track subscription timestamp for sorting
- Enable/disable notifications per subscription
- Admin visibility into subscription metrics
- Subscription count visible on podcast cards

**Technical Goals**:
- Subscription queries optimized (< 50ms)
- Database indexes for fast lookups
- RESTful API design following PodForger conventions
- 85%+ test coverage
- Atomic operations (no race conditions)

### 1.4 Non-Goals

- **Episode feed generation** (Part 2 - separate feature)
- **Email notifications for new episodes** (future feature)
- **Push notifications** (future feature)
- **Subscription analytics dashboard** (future feature)
- **Social features** (sharing subscriptions, following users)
- **Podcast recommendations** (future ML feature)
- **Import subscriptions from OPML** (future feature)

### 1.5 Success Criteria

✅ Users can subscribe to any public podcast via API
✅ Users can unsubscribe from podcasts via API
✅ Users can list their subscribed podcasts with pagination
✅ Users can check subscription status for a specific podcast
✅ Duplicate subscriptions prevented (idempotent operations)
✅ Users cannot subscribe to their own podcasts
✅ Users cannot subscribe to private podcasts (unless they own them)
✅ Database queries execute in < 50ms (p95)
✅ All API endpoints follow PodForger naming conventions
✅ 85%+ test coverage (unit + integration tests)
✅ Subscription count accurate on podcast responses
✅ Atomic operations (no race conditions in subscribe/unsubscribe)

---

## 2. Database Changes

### 2.1 New Tables

#### Table: `user_podcast_subscriptions`

**Purpose**: Track user subscriptions to podcasts (many-to-many relationship).

**Schema**:

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| subscription_id | INTEGER (PK) | NO | auto | Primary key (auto-increment sequence) |
| user_id | INTEGER (FK) | NO | - | Foreign key to `users(user_id)` |
| podcast_id | INTEGER (FK) | NO | - | Foreign key to `podcasts(podcast_id)` |
| notification_enabled | BOOLEAN | NO | true | Email notifications for new episodes |
| subscribed_at | TIMESTAMP WITH TIME ZONE | NO | now() | Subscription timestamp |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Record creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- **PRIMARY KEY**: `pk_user_podcast_subscriptions` on (subscription_id)
- **UNIQUE CONSTRAINT**: `uq_user_podcast_subscription` on (user_id, podcast_id) - Prevent duplicate subscriptions
- **INDEX**: `idx_subscriptions_user_id` on (user_id) - Fast lookup of user's subscriptions
- **INDEX**: `idx_subscriptions_podcast_id` on (podcast_id) - Fast lookup of podcast's subscribers
- **INDEX**: `idx_subscriptions_subscribed_at` on (subscribed_at) - Sorting by subscription date
- **INDEX**: `idx_subscriptions_user_podcast` on (user_id, subscribed_at DESC) - Feed queries optimization (Part 2)

**Foreign Keys**:
- `user_id` → `users(user_id)` ON DELETE CASCADE (delete subscriptions when user deleted)
- `podcast_id` → `podcasts(podcast_id)` ON DELETE CASCADE (delete subscriptions when podcast deleted)

**Triggers**:
- `update_user_podcast_subscriptions_updated_at` - Auto-update `updated_at` on UPDATE

**Sequence**:
- `user_podcast_subscriptions_subscription_id_seq` - Auto-increment for subscription_id

**Estimated Row Count**: 10K-100K subscriptions (depends on user growth)

**Storage Estimate**: ~100 bytes per row → 10MB for 100K subscriptions

---

### 2.2 Modified Tables

#### Table: `podcasts` (Add subscription count)

**No schema modification required.**

Subscription count will be computed dynamically via SQL query or cached:

```sql
SELECT COUNT(*) FROM user_podcast_subscriptions WHERE podcast_id = ?
```

For performance optimization (future), consider adding a denormalized column:
- `subscriber_count` INTEGER DEFAULT 0
- Updated via trigger on `user_podcast_subscriptions` INSERT/DELETE

**For Part 1, we will compute subscription count dynamically** (simpler, no trigger complexity).

---

### 2.3 Seed Data

**No seed data required.**

Subscriptions are user-generated data created via API endpoints.

**Test Data** (for development/testing only):
- Create sample subscriptions in test database
- Seed file: `backend/tests/fixtures/subscriptions_fixture.py`

---

### 2.4 Migration Required

**Migration File**: `backend/alembic/versions/YYYY_MM_DD_HHMM_f028_part1_user_podcast_subscriptions.py`

**Migration Operations**:
1. Create `user_podcast_subscriptions` table
2. Create primary key constraint
3. Create unique constraint on (user_id, podcast_id)
4. Create indexes (6 total)
5. Create foreign key constraints
6. Create updated_at trigger
7. Create sequence for subscription_id

**Migration Reversibility**:
- `upgrade()`: Create table, indexes, constraints
- `downgrade()`: Drop table (cascades to foreign keys)

**Migration Testing**:
```bash
# Test upgrade
alembic upgrade head

# Verify table exists
psql -d podforger -c "\d user_podcast_subscriptions"

# Test downgrade
alembic downgrade -1

# Verify table dropped
psql -d podforger -c "\d user_podcast_subscriptions"  # Should error
```

---

## 3. API Changes

### 3.1 New Endpoints

#### 1. Subscribe to Podcast

**POST** `/api/v1/podcasts/{podcast_id}/subscribe`

**Description**: Subscribe authenticated user to a podcast.

**Authentication**: Required (JWT Bearer token)

**Path Parameters**:
- `podcast_id` (integer, required): Podcast ID to subscribe to

**Request Body**: None

**Response** (201 Created):
```json
{
  "subscription_id": 123,
  "podcast_id": 456,
  "subscribed_at": "2025-11-09T14:30:00Z",
  "notification_enabled": true,
  "message": "Successfully subscribed to podcast"
}
```

**Response** (200 OK) - Already subscribed:
```json
{
  "subscription_id": 123,
  "podcast_id": 456,
  "subscribed_at": "2025-11-01T10:00:00Z",
  "notification_enabled": true,
  "message": "Already subscribed to this podcast"
}
```

**Error Responses**:

**400 Bad Request** (Cannot subscribe to own podcast):
```json
{
  "detail": "Cannot subscribe to your own podcast",
  "error_code": "CANNOT_SUBSCRIBE_TO_OWN_PODCAST"
}
```

**403 Forbidden** (Podcast is private):
```json
{
  "detail": "Cannot subscribe to private podcast",
  "error_code": "PODCAST_NOT_PUBLIC"
}
```

**404 Not Found** (Podcast doesn't exist):
```json
{
  "detail": "Podcast not found",
  "error_code": "PODCAST_NOT_FOUND"
}
```

**Validation Rules**:
- Podcast must exist
- Podcast must be public (is_public=true) OR user must be owner
- User cannot subscribe to their own podcasts (business rule)
- Idempotent operation (subscribing twice returns 200 with existing subscription)

**Business Logic**:
1. Check podcast exists and is public
2. Check user doesn't own podcast
3. Check for existing subscription
4. If exists: return 200 with existing subscription
5. If not exists: create subscription, return 201

---

#### 2. Unsubscribe from Podcast

**DELETE** `/api/v1/podcasts/{podcast_id}/unsubscribe`

**Description**: Unsubscribe authenticated user from a podcast.

**Authentication**: Required (JWT Bearer token)

**Path Parameters**:
- `podcast_id` (integer, required): Podcast ID to unsubscribe from

**Request Body**: None

**Response** (204 No Content): Success (no body)

**Response** (200 OK) - Not subscribed:
```json
{
  "message": "Not subscribed to this podcast"
}
```

**Error Responses**:

**404 Not Found** (Podcast doesn't exist):
```json
{
  "detail": "Podcast not found",
  "error_code": "PODCAST_NOT_FOUND"
}
```

**Validation Rules**:
- Podcast must exist
- Idempotent operation (unsubscribing twice returns 200 with message)

**Business Logic**:
1. Check podcast exists
2. Delete subscription (if exists)
3. Return 204 No Content

---

#### 3. List User's Subscriptions

**GET** `/api/v1/users/me/subscriptions`

**Description**: List authenticated user's subscribed podcasts with pagination.

**Authentication**: Required (JWT Bearer token)

**Query Parameters**:
- `limit` (integer, optional): Results per page (1-100, default: 20)
- `offset` (integer, optional): Pagination offset (default: 0)
- `order_by` (string, optional): Sort field (`subscribed_at`, `title`, default: `subscribed_at`)
- `order_direction` (string, optional): Sort direction (`asc`, `desc`, default: `desc`)

**Response** (200 OK):
```json
{
  "subscriptions": [
    {
      "subscription_id": 123,
      "podcast": {
        "podcast_id": 456,
        "title": "Tech News Daily",
        "description": "Daily technology news and analysis",
        "language_code": "en",
        "is_public": true,
        "episode_count": 25,
        "subscriber_count": 1250,
        "created_at": "2025-10-25T10:00:00Z"
      },
      "subscribed_at": "2025-11-01T10:00:00Z",
      "notification_enabled": true
    },
    {
      "subscription_id": 124,
      "podcast": {
        "podcast_id": 789,
        "title": "Science Explained",
        "description": "Breaking down complex science topics",
        "language_code": "en",
        "is_public": true,
        "episode_count": 50,
        "subscriber_count": 3400,
        "created_at": "2025-09-15T08:00:00Z"
      },
      "subscribed_at": "2025-11-05T14:20:00Z",
      "notification_enabled": true
    }
  ],
  "total": 15,
  "limit": 20,
  "offset": 0
}
```

**Validation Rules**:
- `limit`: Must be 1-100 (default 20)
- `offset`: Must be >= 0 (default 0)
- `order_by`: Must be one of (`subscribed_at`, `title`)
- `order_direction`: Must be one of (`asc`, `desc`)

**Business Logic**:
1. Fetch subscriptions for authenticated user
2. Join with podcasts table to get podcast details
3. Compute subscriber_count for each podcast
4. Apply pagination (limit, offset)
5. Apply sorting (order_by, order_direction)
6. Return subscriptions with podcast details

**Query Optimization**:
- Use `JOIN` instead of N+1 queries
- Use `COUNT()` window function for subscriber_count
- Use index on (user_id, subscribed_at)

---

#### 4. Check Subscription Status

**GET** `/api/v1/podcasts/{podcast_id}/subscription-status`

**Description**: Check if authenticated user is subscribed to a podcast.

**Authentication**: Required (JWT Bearer token)

**Path Parameters**:
- `podcast_id` (integer, required): Podcast ID to check

**Response** (200 OK):
```json
{
  "podcast_id": 456,
  "is_subscribed": true,
  "subscription_id": 123,
  "subscribed_at": "2025-11-01T10:00:00Z",
  "notification_enabled": true
}
```

**Response** (200 OK) - Not subscribed:
```json
{
  "podcast_id": 456,
  "is_subscribed": false
}
```

**Error Responses**:

**404 Not Found** (Podcast doesn't exist):
```json
{
  "detail": "Podcast not found",
  "error_code": "PODCAST_NOT_FOUND"
}
```

**Validation Rules**:
- Podcast must exist

**Business Logic**:
1. Check podcast exists
2. Query subscription for (user_id, podcast_id)
3. Return subscription status

---

### 3.2 Modified Endpoints

#### GET /api/v1/public/podcasts (Add subscriber_count)

**Existing Response**:
```json
{
  "podcasts": [
    {
      "podcast_id": 1,
      "title": "Tech News Daily",
      "description": "Daily technology news",
      "episode_count": 25
    }
  ]
}
```

**Modified Response** (add `subscriber_count`):
```json
{
  "podcasts": [
    {
      "podcast_id": 1,
      "title": "Tech News Daily",
      "description": "Daily technology news",
      "episode_count": 25,
      "subscriber_count": 1250
    }
  ]
}
```

**Implementation**:
- Add LEFT JOIN to `user_podcast_subscriptions` table
- Use `COUNT()` aggregate function
- Group by podcast_id

---

#### GET /api/v1/public/podcasts/{podcast_id} (Add subscriber_count)

**Modified Response** (add `subscriber_count`):
```json
{
  "podcast_id": 1,
  "title": "Tech News Daily",
  "description": "Daily technology news",
  "episode_count": 25,
  "subscriber_count": 1250,
  "is_subscribed": false
}
```

**Additional Field** (if user authenticated):
- `is_subscribed` (boolean): True if authenticated user is subscribed

---

### 3.3 Response Schema Changes

**New Pydantic Schemas** (`backend/app/schemas/subscriptions.py`):

```python
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class SubscriptionCreate(BaseModel):
    """Request schema for creating subscription (empty - podcast_id in URL)"""
    pass

class SubscriptionResponse(BaseModel):
    """Response schema for subscription"""
    subscription_id: int
    podcast_id: int
    subscribed_at: datetime
    notification_enabled: bool
    message: Optional[str] = None

    class Config:
        from_attributes = True

class SubscriptionStatusResponse(BaseModel):
    """Response schema for subscription status check"""
    podcast_id: int
    is_subscribed: bool
    subscription_id: Optional[int] = None
    subscribed_at: Optional[datetime] = None
    notification_enabled: Optional[bool] = None

class PodcastWithSubscription(BaseModel):
    """Podcast details with subscription info"""
    podcast_id: int
    title: str
    description: Optional[str]
    language_code: str
    is_public: bool
    episode_count: int
    subscriber_count: int
    created_at: datetime

class UserSubscriptionResponse(BaseModel):
    """User subscription with nested podcast"""
    subscription_id: int
    podcast: PodcastWithSubscription
    subscribed_at: datetime
    notification_enabled: bool

class UserSubscriptionListResponse(BaseModel):
    """Paginated list of user subscriptions"""
    subscriptions: list[UserSubscriptionResponse]
    total: int
    limit: int
    offset: int
```

---

## 4. Seed Data Requirements

**No seed data required.**

Subscriptions are user-generated via API interactions.

**Test Fixtures** (for automated testing):
- Create sample users
- Create sample public podcasts
- Create sample subscriptions
- File: `backend/tests/fixtures/subscriptions_fixture.py`

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for subscription system.

### 5.2 Unit Tests

**File**: `backend/tests/unit/services/test_subscription_service.py`

**Test Cases** (30+ tests):

#### SubscriptionService.subscribe()
1. `test_subscribe_to_public_podcast_creates_subscription`
2. `test_subscribe_to_public_podcast_returns_existing_if_already_subscribed`
3. `test_subscribe_to_own_podcast_raises_error`
4. `test_subscribe_to_private_podcast_raises_error`
5. `test_subscribe_to_nonexistent_podcast_raises_error`
6. `test_subscribe_sets_notification_enabled_to_true_by_default`
7. `test_subscribe_creates_subscription_with_correct_timestamps`

#### SubscriptionService.unsubscribe()
8. `test_unsubscribe_deletes_subscription_if_exists`
9. `test_unsubscribe_returns_success_if_not_subscribed`
10. `test_unsubscribe_from_nonexistent_podcast_raises_error`
11. `test_unsubscribe_deletes_correct_subscription`

#### SubscriptionService.get_user_subscriptions()
12. `test_get_user_subscriptions_returns_empty_list_if_no_subscriptions`
13. `test_get_user_subscriptions_returns_all_subscriptions_for_user`
14. `test_get_user_subscriptions_includes_podcast_details`
15. `test_get_user_subscriptions_includes_subscriber_count`
16. `test_get_user_subscriptions_pagination_works`
17. `test_get_user_subscriptions_sorts_by_subscribed_at_desc_by_default`
18. `test_get_user_subscriptions_sorts_by_title_asc`
19. `test_get_user_subscriptions_total_count_correct`

#### SubscriptionService.check_subscription_status()
20. `test_check_subscription_status_returns_true_if_subscribed`
21. `test_check_subscription_status_returns_false_if_not_subscribed`
22. `test_check_subscription_status_includes_subscription_details_if_subscribed`
23. `test_check_subscription_status_for_nonexistent_podcast_raises_error`

#### SubscriptionService.get_subscriber_count()
24. `test_get_subscriber_count_returns_zero_for_podcast_with_no_subscribers`
25. `test_get_subscriber_count_returns_correct_count`
26. `test_get_subscriber_count_for_nonexistent_podcast_raises_error`

#### Database Constraints
27. `test_cannot_create_duplicate_subscription_same_user_podcast`
28. `test_subscription_deleted_when_user_deleted`
29. `test_subscription_deleted_when_podcast_deleted`
30. `test_updated_at_trigger_updates_timestamp_on_update`

---

### 5.3 Integration Tests

**File**: `backend/tests/integration/api/test_subscription_api.py`

**Test Cases** (25+ tests):

#### POST /api/v1/podcasts/{podcast_id}/subscribe
1. `test_subscribe_endpoint_creates_subscription_and_returns_201`
2. `test_subscribe_endpoint_returns_200_if_already_subscribed`
3. `test_subscribe_endpoint_requires_authentication`
4. `test_subscribe_endpoint_returns_400_for_own_podcast`
5. `test_subscribe_endpoint_returns_403_for_private_podcast`
6. `test_subscribe_endpoint_returns_404_for_nonexistent_podcast`
7. `test_subscribe_endpoint_idempotent`

#### DELETE /api/v1/podcasts/{podcast_id}/unsubscribe
8. `test_unsubscribe_endpoint_deletes_subscription_and_returns_204`
9. `test_unsubscribe_endpoint_returns_200_if_not_subscribed`
10. `test_unsubscribe_endpoint_requires_authentication`
11. `test_unsubscribe_endpoint_returns_404_for_nonexistent_podcast`
12. `test_unsubscribe_endpoint_idempotent`

#### GET /api/v1/users/me/subscriptions
13. `test_list_subscriptions_requires_authentication`
14. `test_list_subscriptions_returns_empty_list_if_no_subscriptions`
15. `test_list_subscriptions_returns_user_subscriptions_only`
16. `test_list_subscriptions_includes_podcast_details`
17. `test_list_subscriptions_pagination_works`
18. `test_list_subscriptions_sorting_by_subscribed_at_desc`
19. `test_list_subscriptions_sorting_by_title_asc`
20. `test_list_subscriptions_total_count_correct`

#### GET /api/v1/podcasts/{podcast_id}/subscription-status
21. `test_subscription_status_requires_authentication`
22. `test_subscription_status_returns_true_if_subscribed`
23. `test_subscription_status_returns_false_if_not_subscribed`
24. `test_subscription_status_includes_subscription_details`
25. `test_subscription_status_returns_404_for_nonexistent_podcast`

---

### 5.4 Performance Tests

**File**: `backend/tests/performance/test_subscription_queries.py`

**Test Cases** (5 tests):

1. `test_subscribe_query_executes_in_under_50ms`
2. `test_unsubscribe_query_executes_in_under_50ms`
3. `test_list_subscriptions_query_executes_in_under_100ms_for_1000_subscriptions`
4. `test_check_subscription_status_query_executes_in_under_30ms`
5. `test_get_subscriber_count_query_executes_in_under_50ms`

**Performance Targets**:
- Subscribe/unsubscribe: < 50ms (p95)
- List subscriptions (100 items): < 100ms (p95)
- Check subscription status: < 30ms (p95)
- Get subscriber count: < 50ms (p95)

---

## 6. Implementation Details

### 6.1 SQLAlchemy Model

**File**: `backend/app/models/user_podcast_subscription.py`

```python
from sqlalchemy import Column, Integer, ForeignKey, Boolean, TIMESTAMP, Index, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class UserPodcastSubscription(Base):
    __tablename__ = "user_podcast_subscriptions"

    subscription_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    podcast_id = Column(Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False)
    notification_enabled = Column(Boolean, nullable=False, default=True)
    subscribed_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="subscriptions")
    podcast = relationship("Podcast", back_populates="subscribers")

    # Indexes
    __table_args__ = (
        UniqueConstraint('user_id', 'podcast_id', name='uq_user_podcast_subscription'),
        Index('idx_subscriptions_user_id', 'user_id'),
        Index('idx_subscriptions_podcast_id', 'podcast_id'),
        Index('idx_subscriptions_subscribed_at', 'subscribed_at'),
        Index('idx_subscriptions_user_podcast', 'user_id', 'subscribed_at'),
    )

    def __repr__(self):
        return f"<UserPodcastSubscription(id={self.subscription_id}, user={self.user_id}, podcast={self.podcast_id})>"
```

**Update User Model** (`backend/app/models/user.py`):
```python
class User(Base):
    # ... existing fields ...

    # Add relationship
    subscriptions = relationship("UserPodcastSubscription", back_populates="user", cascade="all, delete-orphan")
```

**Update Podcast Model** (`backend/app/models/podcast.py`):
```python
class Podcast(Base):
    # ... existing fields ...

    # Add relationship
    subscribers = relationship("UserPodcastSubscription", back_populates="podcast", cascade="all, delete-orphan")
```

---

### 6.2 Service Layer

**File**: `backend/app/services/subscription_service.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, asc
from sqlalchemy.orm import joinedload
from app.models.user_podcast_subscription import UserPodcastSubscription
from app.models.podcast import Podcast
from app.models.user import User
from app.schemas.subscriptions import (
    SubscriptionResponse,
    SubscriptionStatusResponse,
    UserSubscriptionResponse,
    UserSubscriptionListResponse,
    PodcastWithSubscription
)
from fastapi import HTTPException, status
from typing import Optional, Literal
import structlog

logger = structlog.get_logger(__name__)

class SubscriptionService:
    """Service for managing podcast subscriptions"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def subscribe(
        self,
        user_id: int,
        podcast_id: int
    ) -> SubscriptionResponse:
        """
        Subscribe user to podcast.

        Business Rules:
        - Podcast must exist and be public (or user is owner)
        - User cannot subscribe to their own podcast
        - Idempotent: returns existing subscription if already subscribed

        Returns:
            SubscriptionResponse with 201 (created) or 200 (existing)

        Raises:
            HTTPException 400: Cannot subscribe to own podcast
            HTTPException 403: Cannot subscribe to private podcast
            HTTPException 404: Podcast not found
        """
        # Check podcast exists
        podcast = await self._get_podcast_or_404(podcast_id)

        # Check user doesn't own podcast
        if podcast.user_id == user_id:
            logger.warning("subscribe_to_own_podcast_attempted", user_id=user_id, podcast_id=podcast_id)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot subscribe to your own podcast",
            )

        # Check podcast is public
        if not podcast.is_public:
            logger.warning("subscribe_to_private_podcast_attempted", user_id=user_id, podcast_id=podcast_id)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot subscribe to private podcast",
            )

        # Check for existing subscription
        existing = await self._get_subscription(user_id, podcast_id)
        if existing:
            logger.info("subscription_already_exists", user_id=user_id, podcast_id=podcast_id)
            return SubscriptionResponse(
                subscription_id=existing.subscription_id,
                podcast_id=existing.podcast_id,
                subscribed_at=existing.subscribed_at,
                notification_enabled=existing.notification_enabled,
                message="Already subscribed to this podcast"
            )

        # Create subscription
        subscription = UserPodcastSubscription(
            user_id=user_id,
            podcast_id=podcast_id,
            notification_enabled=True
        )
        self.db.add(subscription)
        await self.db.commit()
        await self.db.refresh(subscription)

        logger.info("subscription_created", user_id=user_id, podcast_id=podcast_id, subscription_id=subscription.subscription_id)

        return SubscriptionResponse(
            subscription_id=subscription.subscription_id,
            podcast_id=subscription.podcast_id,
            subscribed_at=subscription.subscribed_at,
            notification_enabled=subscription.notification_enabled,
            message="Successfully subscribed to podcast"
        )

    async def unsubscribe(
        self,
        user_id: int,
        podcast_id: int
    ) -> dict:
        """
        Unsubscribe user from podcast.

        Idempotent: returns success even if not subscribed.

        Returns:
            dict with message

        Raises:
            HTTPException 404: Podcast not found
        """
        # Check podcast exists
        await self._get_podcast_or_404(podcast_id)

        # Delete subscription if exists
        subscription = await self._get_subscription(user_id, podcast_id)
        if subscription:
            await self.db.delete(subscription)
            await self.db.commit()
            logger.info("subscription_deleted", user_id=user_id, podcast_id=podcast_id)
            return {"message": "Successfully unsubscribed from podcast"}
        else:
            logger.info("unsubscribe_not_subscribed", user_id=user_id, podcast_id=podcast_id)
            return {"message": "Not subscribed to this podcast"}

    async def get_user_subscriptions(
        self,
        user_id: int,
        limit: int = 20,
        offset: int = 0,
        order_by: Literal["subscribed_at", "title"] = "subscribed_at",
        order_direction: Literal["asc", "desc"] = "desc"
    ) -> UserSubscriptionListResponse:
        """
        Get user's subscribed podcasts with pagination and sorting.

        Args:
            user_id: User ID
            limit: Results per page (1-100)
            offset: Pagination offset
            order_by: Sort field (subscribed_at or title)
            order_direction: Sort direction (asc or desc)

        Returns:
            UserSubscriptionListResponse with subscriptions and metadata
        """
        # Build query with joins
        query = (
            select(UserPodcastSubscription)
            .options(joinedload(UserPodcastSubscription.podcast))
            .where(UserPodcastSubscription.user_id == user_id)
        )

        # Apply sorting
        if order_by == "subscribed_at":
            sort_field = UserPodcastSubscription.subscribed_at
        else:  # title
            sort_field = Podcast.title

        if order_direction == "desc":
            query = query.order_by(desc(sort_field))
        else:
            query = query.order_by(asc(sort_field))

        # Apply pagination
        query = query.limit(limit).offset(offset)

        # Execute query
        result = await self.db.execute(query)
        subscriptions = result.scalars().all()

        # Get total count
        count_query = select(func.count()).select_from(UserPodcastSubscription).where(
            UserPodcastSubscription.user_id == user_id
        )
        total = await self.db.scalar(count_query) or 0

        # Build response with subscriber counts
        subscription_responses = []
        for sub in subscriptions:
            subscriber_count = await self.get_subscriber_count(sub.podcast_id)

            podcast_data = PodcastWithSubscription(
                podcast_id=sub.podcast.podcast_id,
                title=sub.podcast.title,
                description=sub.podcast.description,
                language_code=sub.podcast.language_code,
                is_public=sub.podcast.is_public,
                episode_count=await self._get_episode_count(sub.podcast_id),
                subscriber_count=subscriber_count,
                created_at=sub.podcast.created_date
            )

            subscription_responses.append(
                UserSubscriptionResponse(
                    subscription_id=sub.subscription_id,
                    podcast=podcast_data,
                    subscribed_at=sub.subscribed_at,
                    notification_enabled=sub.notification_enabled
                )
            )

        logger.info("user_subscriptions_fetched", user_id=user_id, count=len(subscription_responses), total=total)

        return UserSubscriptionListResponse(
            subscriptions=subscription_responses,
            total=total,
            limit=limit,
            offset=offset
        )

    async def check_subscription_status(
        self,
        user_id: int,
        podcast_id: int
    ) -> SubscriptionStatusResponse:
        """
        Check if user is subscribed to podcast.

        Returns:
            SubscriptionStatusResponse with is_subscribed and details

        Raises:
            HTTPException 404: Podcast not found
        """
        # Check podcast exists
        await self._get_podcast_or_404(podcast_id)

        # Check subscription
        subscription = await self._get_subscription(user_id, podcast_id)

        if subscription:
            return SubscriptionStatusResponse(
                podcast_id=podcast_id,
                is_subscribed=True,
                subscription_id=subscription.subscription_id,
                subscribed_at=subscription.subscribed_at,
                notification_enabled=subscription.notification_enabled
            )
        else:
            return SubscriptionStatusResponse(
                podcast_id=podcast_id,
                is_subscribed=False
            )

    async def get_subscriber_count(self, podcast_id: int) -> int:
        """
        Get subscriber count for a podcast.

        Args:
            podcast_id: Podcast ID

        Returns:
            int: Number of subscribers
        """
        query = select(func.count()).select_from(UserPodcastSubscription).where(
            UserPodcastSubscription.podcast_id == podcast_id
        )
        count = await self.db.scalar(query)
        return count or 0

    # Private helper methods

    async def _get_podcast_or_404(self, podcast_id: int) -> Podcast:
        """Get podcast or raise 404"""
        query = select(Podcast).where(Podcast.podcast_id == podcast_id)
        result = await self.db.execute(query)
        podcast = result.scalar_one_or_none()

        if not podcast:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Podcast not found"
            )

        return podcast

    async def _get_subscription(
        self,
        user_id: int,
        podcast_id: int
    ) -> Optional[UserPodcastSubscription]:
        """Get subscription if exists"""
        query = select(UserPodcastSubscription).where(
            UserPodcastSubscription.user_id == user_id,
            UserPodcastSubscription.podcast_id == podcast_id
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def _get_episode_count(self, podcast_id: int) -> int:
        """Get episode count for podcast"""
        from app.models.episode import Episode
        query = select(func.count()).select_from(Episode).where(
            Episode.podcast_id == podcast_id
        )
        count = await self.db.scalar(query)
        return count or 0
```

---

### 6.3 API Router

**File**: `backend/app/api/v1/subscriptions.py`

```python
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.services.subscription_service import SubscriptionService
from app.schemas.subscriptions import (
    SubscriptionResponse,
    SubscriptionStatusResponse,
    UserSubscriptionListResponse
)
from typing import Literal

router = APIRouter(prefix="/api/v1", tags=["subscriptions"])

@router.post(
    "/podcasts/{podcast_id}/subscribe",
    response_model=SubscriptionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Subscribe to podcast",
    description="Subscribe authenticated user to a podcast. Idempotent operation."
)
async def subscribe_to_podcast(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Subscribe to a podcast"""
    service = SubscriptionService(db)
    return await service.subscribe(current_user.user_id, podcast_id)


@router.delete(
    "/podcasts/{podcast_id}/unsubscribe",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Unsubscribe from podcast",
    description="Unsubscribe authenticated user from a podcast. Idempotent operation."
)
async def unsubscribe_from_podcast(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Unsubscribe from a podcast"""
    service = SubscriptionService(db)
    await service.unsubscribe(current_user.user_id, podcast_id)


@router.get(
    "/users/me/subscriptions",
    response_model=UserSubscriptionListResponse,
    summary="List user's subscriptions",
    description="Get authenticated user's subscribed podcasts with pagination and sorting."
)
async def list_user_subscriptions(
    limit: int = 20,
    offset: int = 0,
    order_by: Literal["subscribed_at", "title"] = "subscribed_at",
    order_direction: Literal["asc", "desc"] = "desc",
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List user's subscribed podcasts"""
    service = SubscriptionService(db)
    return await service.get_user_subscriptions(
        user_id=current_user.user_id,
        limit=limit,
        offset=offset,
        order_by=order_by,
        order_direction=order_direction
    )


@router.get(
    "/podcasts/{podcast_id}/subscription-status",
    response_model=SubscriptionStatusResponse,
    summary="Check subscription status",
    description="Check if authenticated user is subscribed to a podcast."
)
async def check_subscription_status(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Check if user is subscribed to podcast"""
    service = SubscriptionService(db)
    return await service.check_subscription_status(current_user.user_id, podcast_id)
```

**Register Router** in `backend/app/main.py`:
```python
from app.api.v1 import subscriptions

app.include_router(subscriptions.router)
```

---

## 7. Security Considerations

### 7.1 Authorization

**Business Rules**:
- ✅ Users can only subscribe to PUBLIC podcasts (is_public=true)
- ✅ Users cannot subscribe to their own podcasts
- ✅ Users can only view their own subscriptions (no access to other users' subscription lists)
- ✅ Authentication required for all subscription endpoints

**Implementation**:
- `get_current_user` dependency enforces authentication
- Service layer validates podcast ownership
- Service layer validates podcast is_public status

### 7.2 Input Validation

**Validation Rules**:
- `podcast_id`: Must be positive integer
- `limit`: Must be 1-100 (default 20)
- `offset`: Must be >= 0 (default 0)
- `order_by`: Must be one of (`subscribed_at`, `title`)
- `order_direction`: Must be one of (`asc`, `desc`)

**Implementation**:
- Pydantic schemas validate request data
- FastAPI path/query parameter validation
- Database constraints prevent invalid data

### 7.3 SQL Injection Prevention

**Protection**:
- ✅ Use SQLAlchemy ORM (parameterized queries)
- ✅ Never concatenate user input into SQL strings
- ✅ Use prepared statements for all queries

### 7.4 Rate Limiting

**Recommendations** (F022 integration):
- Subscribe endpoint: 20/minute per user (prevent spam subscriptions)
- Unsubscribe endpoint: 20/minute per user
- List subscriptions: 60/minute per user
- Check subscription status: 100/minute per user

---

## 8. Performance Considerations

### 8.1 Query Optimization

**Indexes Created**:
1. `idx_subscriptions_user_id` - Fast user subscription lookups
2. `idx_subscriptions_podcast_id` - Fast podcast subscriber lookups
3. `idx_subscriptions_subscribed_at` - Sorting by subscription date
4. `idx_subscriptions_user_podcast` - Composite index for feed queries (Part 2)

**Query Patterns**:
- Use `JOIN` instead of N+1 queries for list subscriptions
- Use `COUNT()` window function for subscriber counts
- Use `LIMIT` and `OFFSET` for pagination
- Use index hints if needed (PostgreSQL EXPLAIN ANALYZE)

**Expected Performance**:
- Subscribe: < 50ms (p95)
- Unsubscribe: < 50ms (p95)
- List subscriptions (100 items): < 100ms (p95)
- Check subscription status: < 30ms (p95)
- Get subscriber count: < 50ms (p95)

### 8.2 Caching Strategy (Future Optimization)

**Cacheable Data**:
- Subscriber count per podcast (cache for 5 minutes)
- User's subscription list (cache for 1 minute)
- Subscription status (cache for 30 seconds)

**Cache Invalidation**:
- Invalidate on subscribe/unsubscribe
- Use Redis for distributed caching

**Not Implemented in Part 1** (keep it simple, optimize later if needed).

### 8.3 Database Load

**Read/Write Ratio**: 90% reads, 10% writes (estimated)

**Write Operations**:
- Subscribe: 1 INSERT
- Unsubscribe: 1 DELETE

**Read Operations**:
- List subscriptions: 1 SELECT with JOIN
- Check subscription status: 1 SELECT
- Get subscriber count: 1 SELECT COUNT

**Scalability**:
- Current design supports 10K-100K subscriptions without issues
- For 1M+ subscriptions, consider:
  - Read replicas for list queries
  - Materialized views for subscriber counts
  - Redis caching layer

---

## 9. Monitoring & Observability

### 9.1 Metrics to Track

**Subscription Metrics**:
- Total subscriptions (gauge)
- Subscriptions created per hour (counter)
- Subscriptions deleted per hour (counter)
- Average subscriptions per user (gauge)
- Most subscribed podcasts (top 10)

**Performance Metrics**:
- Subscribe endpoint latency (p50, p95, p99)
- Unsubscribe endpoint latency (p50, p95, p99)
- List subscriptions query time (p50, p95, p99)
- Check subscription status query time (p50, p95, p99)

**Error Metrics**:
- Subscribe failures (400/403/404 errors)
- Unsubscribe failures (404 errors)
- Database errors (connection/timeout)

**Prometheus Metrics** (example):
```python
from prometheus_client import Counter, Histogram, Gauge

subscriptions_created = Counter(
    'subscriptions_created_total',
    'Total number of subscriptions created'
)

subscriptions_deleted = Counter(
    'subscriptions_deleted_total',
    'Total number of subscriptions deleted'
)

subscription_query_duration = Histogram(
    'subscription_query_duration_seconds',
    'Time spent in subscription queries',
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0]
)

total_subscriptions = Gauge(
    'total_subscriptions',
    'Total number of active subscriptions'
)
```

### 9.2 Structured Logging

**Log Events**:
- `subscription_created` - User subscribed to podcast
- `subscription_already_exists` - User attempted duplicate subscription
- `subscription_deleted` - User unsubscribed from podcast
- `subscribe_to_own_podcast_attempted` - Validation error
- `subscribe_to_private_podcast_attempted` - Authorization error
- `user_subscriptions_fetched` - List subscriptions query executed

**Log Context**:
- `user_id` - User performing action
- `podcast_id` - Target podcast
- `subscription_id` - Subscription ID (if applicable)
- `duration_ms` - Query execution time

**Example Log**:
```json
{
  "event": "subscription_created",
  "user_id": 123,
  "podcast_id": 456,
  "subscription_id": 789,
  "duration_ms": 42,
  "timestamp": "2025-11-09T14:30:00Z"
}
```

### 9.3 Alerting (Recommended)

**Alerts**:
- Subscribe endpoint error rate > 5% for 5 minutes
- Subscribe endpoint latency p95 > 200ms for 5 minutes
- Total subscriptions dropped by >10% in 1 hour (data loss detection)
- Database connection pool exhausted

---

## 10. Rollback Plan

### 10.1 Migration Rollback

**If Issues Detected After Deployment**:

1. **Database Rollback**:
   ```bash
   cd backend
   alembic downgrade -1
   ```

   This will:
   - Drop `user_podcast_subscriptions` table
   - Drop all indexes and constraints
   - Remove foreign key relationships

2. **Code Rollback**:
   - Revert to previous git commit
   - Redeploy backend without subscription endpoints
   - Remove subscription routes from `main.py`

3. **Verify Rollback**:
   ```bash
   # Check table doesn't exist
   psql -d podforger -c "\d user_podcast_subscriptions"  # Should error

   # Verify API endpoints removed
   curl http://localhost:8000/api/v1/podcasts/1/subscribe  # Should 404
   ```

### 10.2 Data Preservation

**If Rollback Needed But Want to Preserve Subscription Data**:

1. **Export subscription data before rollback**:
   ```sql
   COPY user_podcast_subscriptions TO '/tmp/subscriptions_backup.csv' CSV HEADER;
   ```

2. **Rollback migration**

3. **Re-import data after fix deployed**:
   ```sql
   COPY user_podcast_subscriptions FROM '/tmp/subscriptions_backup.csv' CSV HEADER;
   ```

### 10.3 Zero-Downtime Deployment

**Recommended Deployment Strategy**:
1. Deploy migration (creates table, no code changes yet)
2. Verify table created successfully
3. Deploy code with subscription endpoints
4. Monitor for errors
5. If errors: rollback code, keep table (no data loss)

---

## 11. Documentation Updates

### 11.1 Files to Update

**MUST UPDATE**:
- ✅ `docs/db_datamodel.md` - Add `user_podcast_subscriptions` table documentation
- ✅ `docs/api-design.md` - Add subscription endpoints documentation
- ✅ `CLAUDE.md` - Add subscription system overview (if significant architectural change)

**Example Update for `docs/db_datamodel.md`**:
```markdown
### Table: `user_podcast_subscriptions`
- **Type**: Junction Table
- **Description**: Tracks user subscriptions to podcasts (many-to-many)

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| subscription_id | INTEGER (PK) | NO | auto | Primary key |
| user_id | INTEGER (FK) | NO | - | Foreign key to users |
| podcast_id | INTEGER (FK) | NO | - | Foreign key to podcasts |
...
```

---

## 12. Success Metrics

### 12.1 Functional Metrics

- ✅ 4 API endpoints implemented and tested
- ✅ 85%+ test coverage achieved
- ✅ All unit tests passing (30+ tests)
- ✅ All integration tests passing (25+ tests)
- ✅ Migration reversible (upgrade/downgrade tested)

### 12.2 Performance Metrics

- ✅ Subscribe endpoint: < 50ms p95
- ✅ Unsubscribe endpoint: < 50ms p95
- ✅ List subscriptions: < 100ms p95 for 100 items
- ✅ Check subscription status: < 30ms p95

### 12.3 Quality Metrics

- ✅ No linting errors (ruff check passes)
- ✅ No type errors (mypy passes)
- ✅ No security vulnerabilities (bandit scan clean)
- ✅ All database constraints enforced
- ✅ Structured logging implemented
- ✅ Prometheus metrics exported

---

## 13. Dependencies

### 13.1 Prerequisites

- ✅ Phase 1 Backend Complete (197 endpoints)
- ✅ User authentication system (JWT)
- ✅ Public podcast discovery (DD-17)
- ✅ Database migration system (Alembic)

### 13.2 Blocks

**Part 1 blocks**:
- F028-Part2 (Feed API) - Depends on subscription table and relationships
- F028-Part3 (Frontend UI) - Depends on subscription API endpoints

---

## 14. Future Enhancements (Out of Scope for Part 1)

### 14.1 Notification System

**Future Feature**: Email notifications when subscribed podcast publishes new episode

**Requirements**:
- Email template for new episode notification
- Background job to check for new episodes
- User preference to enable/disable notifications per subscription
- Batch email sending (not one-by-one)

**Database Changes**:
- Use existing `notification_enabled` column in `user_podcast_subscriptions`
- Add `last_notified_episode_id` to track which episodes user was notified about

### 14.2 Subscription Analytics

**Future Feature**: Admin dashboard for subscription insights

**Metrics**:
- Top 10 most subscribed podcasts
- Subscription growth rate (daily/weekly/monthly)
- Churn rate (subscriptions deleted)
- Average subscriptions per user
- User retention (subscribed users still active after 30/60/90 days)

### 14.3 Social Features

**Future Features**:
- See which friends/users subscribe to same podcasts
- Share subscription lists
- Export subscriptions as OPML
- Import subscriptions from other podcast apps

---

## 15. Acceptance Criteria

**Definition of Done for Part 1**:

✅ **Database**:
- [ ] Migration file created and tested (upgrade + downgrade)
- [ ] `user_podcast_subscriptions` table exists with all fields
- [ ] All indexes created
- [ ] All foreign key constraints created
- [ ] Unique constraint on (user_id, podcast_id) enforced
- [ ] `docs/db_datamodel.md` updated

✅ **Backend Services**:
- [ ] `SubscriptionService` implemented with all methods
- [ ] SQLAlchemy model created
- [ ] Pydantic schemas created

✅ **API Endpoints**:
- [ ] POST `/api/v1/podcasts/{id}/subscribe` implemented
- [ ] DELETE `/api/v1/podcasts/{id}/unsubscribe` implemented
- [ ] GET `/api/v1/users/me/subscriptions` implemented
- [ ] GET `/api/v1/podcasts/{id}/subscription-status` implemented
- [ ] All endpoints documented in `docs/api-design.md`

✅ **Tests**:
- [ ] 30+ unit tests written and passing
- [ ] 25+ integration tests written and passing
- [ ] Test coverage >= 85%
- [ ] All tests follow TDD (written before implementation)

✅ **Quality**:
- [ ] No linting errors (ruff check passes)
- [ ] No type errors (mypy passes)
- [ ] No security issues (bandit passes)
- [ ] Structured logging implemented
- [ ] All error cases handled gracefully

✅ **Performance**:
- [ ] Subscribe endpoint < 50ms (p95)
- [ ] Unsubscribe endpoint < 50ms (p95)
- [ ] List subscriptions < 100ms (p95)
- [ ] All queries use indexes

✅ **Documentation**:
- [ ] Design document reviewed and approved
- [ ] API documentation complete
- [ ] Database schema documented
- [ ] Code has docstrings

---

**Document End**
