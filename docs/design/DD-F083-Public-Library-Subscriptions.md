# DD-F083: Public Library Subscriptions

**Status**: Draft
**Author**: Claude Code
**Created**: 2025-12-06
**Last Updated**: 2025-12-06
**Estimated Effort**: 5-7 days
**Workflow**: A (Full Pipeline) - DB schema + API + Frontend

---

## 1. Executive Summary

This design document specifies a subscription system for the public library, allowing registered users to subscribe to public podcasts, view a personalized feed of new episodes, and receive visual notifications (YouTube-style red dots) for new content.

### 1.1 Problem Statement

PodForger's public library allows users to browse and listen to public podcasts, but lacks:
- A way to save/follow favorite podcasts
- A personalized feed of new episodes from followed podcasts
- Visual indicators for new content (notification dots)
- Analytics for podcast owners (subscriber count, play counts)

### 1.2 Solution Overview

1. **Subscription system**: Users can subscribe/unsubscribe to public podcasts
2. **Subscriptions feed**: Personalized view of episodes from subscribed podcasts
3. **Red dot notifications**: YouTube-style indicators for unseen episodes
4. **Play tracking**: 30-second threshold for counting plays (Spotify-style)
5. **Owner analytics**: Subscriber count and play counts (visible only to owner)
6. **Tabbed library**: Discover / Subscribed / My Podcasts

### 1.3 Design Inspiration

- **Spotify**: Tabbed navigation, dark aesthetic, library organization
- **YouTube**: Red dot notifications for new subscription content
- **Frontend**: Use `frontend-design` skill for Spotify-inspired UI

---

## 2. Requirements

### 2.1 Functional Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-01 | Registered users can subscribe to public podcasts | P0 |
| FR-02 | Users can unsubscribe from podcasts | P0 |
| FR-03 | Users see a feed of episodes from subscribed podcasts | P0 |
| FR-04 | Red dot appears on Library nav when new episodes exist | P0 |
| FR-05 | Red dot appears on individual unseen episodes | P0 |
| FR-06 | Clicking episode clears its red dot (marks as viewed) | P0 |
| FR-07 | Play count increments after 30 seconds of playback | P0 |
| FR-08 | Podcast owners see subscriber count on their podcasts | P0 |
| FR-09 | Podcast owners see play counts per episode | P0 |
| FR-10 | Library has 3 tabs: Discover, Subscribed, My Podcasts | P0 |
| FR-11 | My Podcasts tab shows stats for Pro users | P1 |
| FR-12 | My Podcasts tab shows upgrade CTA for Free users | P1 |
| FR-13 | Subscribe button appears on public podcasts in Discover | P1 |
| FR-14 | Empty state shown when no subscriptions exist | P1 |

### 2.2 Non-Functional Requirements

| ID | Requirement |
|----|-------------|
| NFR-01 | 85%+ test coverage for new code |
| NFR-02 | API contracts documented in OpenAPI |
| NFR-03 | Database changes via Alembic migration |
| NFR-04 | db_datamodel.md updated in same commit as migration |
| NFR-05 | TDD mandatory (RED-GREEN-REFACTOR) |
| NFR-06 | Spotify-inspired UI using frontend-design skill |
| NFR-07 | Stats visible only to podcast owner (not public) |
| NFR-08 | Play count deduped per session (prevent refresh abuse) |

---

## 3. Database Schema Changes

### 3.1 New Table: `user_podcast_subscriptions`

```sql
CREATE TABLE user_podcast_subscriptions (
    -- Primary Key
    subscription_id     SERIAL PRIMARY KEY,

    -- Foreign Keys
    user_id             INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    podcast_id          INTEGER NOT NULL REFERENCES podcasts(podcast_id) ON DELETE CASCADE,

    -- Timestamps
    subscribed_at       TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Unique constraint
    UNIQUE(user_id, podcast_id)
);

-- Indexes
CREATE INDEX idx_user_podcast_subscriptions_user ON user_podcast_subscriptions(user_id);
CREATE INDEX idx_user_podcast_subscriptions_podcast ON user_podcast_subscriptions(podcast_id);
CREATE INDEX idx_user_podcast_subscriptions_subscribed_at ON user_podcast_subscriptions(subscribed_at DESC);
```

### 3.2 New Table: `user_episode_views`

```sql
CREATE TABLE user_episode_views (
    -- Primary Key
    view_id             SERIAL PRIMARY KEY,

    -- Foreign Keys
    user_id             INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    episode_id          INTEGER NOT NULL REFERENCES episodes(episode_id) ON DELETE CASCADE,

    -- View tracking
    first_viewed_at     TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Play tracking (30-second threshold)
    play_started_at     TIMESTAMP WITH TIME ZONE NULL,
    play_count          INTEGER NOT NULL DEFAULT 0,

    -- Unique constraint
    UNIQUE(user_id, episode_id)
);

-- Indexes
CREATE INDEX idx_user_episode_views_user ON user_episode_views(user_id);
CREATE INDEX idx_user_episode_views_episode ON user_episode_views(episode_id);
CREATE INDEX idx_user_episode_views_user_episode ON user_episode_views(user_id, episode_id);
```

### 3.3 Modified Table: `podcasts`

```sql
-- Add columns for subscription analytics
ALTER TABLE podcasts ADD COLUMN subscriber_count INTEGER NOT NULL DEFAULT 0;
ALTER TABLE podcasts ADD COLUMN total_play_count INTEGER NOT NULL DEFAULT 0;

-- Index for sorting by popularity
CREATE INDEX idx_podcasts_subscriber_count ON podcasts(subscriber_count DESC) WHERE is_public = TRUE;
```

### 3.4 Modified Table: `episodes`

```sql
-- Add column for play tracking
ALTER TABLE episodes ADD COLUMN play_count INTEGER NOT NULL DEFAULT 0;

-- Index for sorting by popularity
CREATE INDEX idx_episodes_play_count ON episodes(play_count DESC) WHERE is_public = TRUE;
```

### 3.5 db_datamodel.md Updates

Add to User Management section (table count increases by 2):

```markdown
#### Table: `user_podcast_subscriptions`
- **Type**: Table
- **Description**: User subscriptions to public podcasts for personalized feed

**Fields**:
| Field           | Type                     | Nullable | Default | Description                    |
|-----------------|--------------------------|----------|---------|--------------------------------|
| subscription_id | INTEGER (PK)             | NO       | auto    | Primary key                    |
| user_id         | INTEGER (FK)             | NO       | -       | Subscribing user               |
| podcast_id      | INTEGER (FK)             | NO       | -       | Subscribed podcast             |
| subscribed_at   | TIMESTAMP WITH TIME ZONE | NO       | now()   | When subscription was created  |

**Indexes**:
- PRIMARY KEY: `pk_user_podcast_subscriptions` on (subscription_id)
- UNIQUE: `uq_user_podcast_subscriptions` on (user_id, podcast_id)
- INDEX: `idx_user_podcast_subscriptions_user` on (user_id)
- INDEX: `idx_user_podcast_subscriptions_podcast` on (podcast_id)
- INDEX: `idx_user_podcast_subscriptions_subscribed_at` on (subscribed_at DESC)

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE

---

#### Table: `user_episode_views`
- **Type**: Table
- **Description**: Tracks episode views and play counts for red dot notifications and analytics

**Fields**:
| Field           | Type                     | Nullable | Default | Description                              |
|-----------------|--------------------------|----------|---------|------------------------------------------|
| view_id         | INTEGER (PK)             | NO       | auto    | Primary key                              |
| user_id         | INTEGER (FK)             | NO       | -       | User who viewed                          |
| episode_id      | INTEGER (FK)             | NO       | -       | Episode viewed                           |
| first_viewed_at | TIMESTAMP WITH TIME ZONE | NO       | now()   | When episode was first clicked           |
| play_started_at | TIMESTAMP WITH TIME ZONE | YES      | NULL    | When 30s play threshold was reached      |
| play_count      | INTEGER                  | NO       | 0       | Number of times played (30s+ threshold)  |

**Indexes**:
- PRIMARY KEY: `pk_user_episode_views` on (view_id)
- UNIQUE: `uq_user_episode_views` on (user_id, episode_id)
- INDEX: `idx_user_episode_views_user` on (user_id)
- INDEX: `idx_user_episode_views_episode` on (episode_id)
- INDEX: `idx_user_episode_views_user_episode` on (user_id, episode_id)

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
- episode_id → episodes(episode_id) ON DELETE CASCADE
```

Update `podcasts` table documentation to add:
```markdown
| subscriber_count | INTEGER | NO | 0 | Number of users subscribed to this podcast |
| total_play_count | INTEGER | NO | 0 | Total plays across all episodes            |
```

Update `episodes` table documentation to add:
```markdown
| play_count | INTEGER | NO | 0 | Number of times episode was played (30s+ threshold) |
```

---

## 4. API Specification

### 4.1 Endpoints Overview

| Method | Endpoint | Auth | Purpose |
|--------|----------|------|---------|
| POST | `/api/v1/subscriptions/{podcast_id}` | Required | Subscribe to podcast |
| DELETE | `/api/v1/subscriptions/{podcast_id}` | Required | Unsubscribe from podcast |
| GET | `/api/v1/subscriptions` | Required | List subscribed podcasts |
| GET | `/api/v1/subscriptions/feed` | Required | Episodes from subscriptions |
| GET | `/api/v1/subscriptions/unread-count` | Required | Count of unseen episodes |
| POST | `/api/v1/episodes/{episode_id}/view` | Required | Mark episode as viewed |
| POST | `/api/v1/episodes/{episode_id}/play` | Required | Record play (30s threshold) |
| GET | `/api/v1/podcasts/{podcast_id}/stats` | Owner | Get podcast stats |
| GET | `/api/v1/podcasts/my-public` | Pro | List user's public podcasts with stats |

### 4.2 OpenAPI 3.0.3 Contract

```yaml
openapi: 3.0.3
info:
  title: PodForger Subscriptions API
  version: 1.0.0

paths:
  /api/v1/subscriptions/{podcast_id}:
    post:
      operationId: subscribeToPodcast
      summary: Subscribe to a public podcast
      tags: [Subscriptions]
      security:
        - cookieAuth: []
      parameters:
        - name: podcast_id
          in: path
          required: true
          schema:
            type: integer
      responses:
        '201':
          description: Successfully subscribed
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SubscriptionResponse'
        '400':
          description: Already subscribed or podcast not public
        '404':
          description: Podcast not found

    delete:
      operationId: unsubscribeFromPodcast
      summary: Unsubscribe from a podcast
      tags: [Subscriptions]
      security:
        - cookieAuth: []
      parameters:
        - name: podcast_id
          in: path
          required: true
          schema:
            type: integer
      responses:
        '200':
          description: Successfully unsubscribed
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/MessageResponse'
        '404':
          description: Subscription not found

  /api/v1/subscriptions:
    get:
      operationId: listSubscriptions
      summary: List user's podcast subscriptions
      tags: [Subscriptions]
      security:
        - cookieAuth: []
      parameters:
        - name: limit
          in: query
          schema:
            type: integer
            default: 20
            maximum: 100
        - name: offset
          in: query
          schema:
            type: integer
            default: 0
      responses:
        '200':
          description: List of subscribed podcasts
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SubscriptionListResponse'

  /api/v1/subscriptions/feed:
    get:
      operationId: getSubscriptionFeed
      summary: Get episodes from subscribed podcasts
      description: |
        Returns episodes from subscribed podcasts, sorted by published_at DESC.
        Only includes episodes published AFTER the user subscribed to the podcast.
        Includes `is_new` flag for episodes the user hasn't viewed yet.
      tags: [Subscriptions]
      security:
        - cookieAuth: []
      parameters:
        - name: limit
          in: query
          schema:
            type: integer
            default: 20
            maximum: 50
        - name: offset
          in: query
          schema:
            type: integer
            default: 0
        - name: podcast_id
          in: query
          description: Filter by specific podcast
          schema:
            type: integer
      responses:
        '200':
          description: Feed of episodes from subscriptions
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SubscriptionFeedResponse'

  /api/v1/subscriptions/unread-count:
    get:
      operationId: getUnreadCount
      summary: Get count of unseen episodes from subscriptions
      description: |
        Returns count of episodes from subscribed podcasts that:
        1. Were published AFTER the user subscribed
        2. Have NOT been viewed by the user (no entry in user_episode_views)
      tags: [Subscriptions]
      security:
        - cookieAuth: []
      responses:
        '200':
          description: Unread episode count
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/UnreadCountResponse'

  /api/v1/episodes/{episode_id}/view:
    post:
      operationId: markEpisodeViewed
      summary: Mark episode as viewed (clears red dot)
      description: |
        Creates a user_episode_views entry if not exists.
        This clears the "new" indicator for this episode.
      tags: [Episodes]
      security:
        - cookieAuth: []
      parameters:
        - name: episode_id
          in: path
          required: true
          schema:
            type: integer
      responses:
        '200':
          description: Episode marked as viewed
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/MessageResponse'
        '404':
          description: Episode not found

  /api/v1/episodes/{episode_id}/play:
    post:
      operationId: recordEpisodePlay
      summary: Record a play (30-second threshold reached)
      description: |
        Called by frontend when user has played 30+ seconds.
        Increments play_count in user_episode_views, episodes, and podcasts tables.
        Frontend should dedupe to prevent multiple calls per session.
      tags: [Episodes]
      security:
        - cookieAuth: []
      parameters:
        - name: episode_id
          in: path
          required: true
          schema:
            type: integer
      responses:
        '200':
          description: Play recorded
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/PlayRecordedResponse'
        '404':
          description: Episode not found

  /api/v1/podcasts/{podcast_id}/stats:
    get:
      operationId: getPodcastStats
      summary: Get podcast statistics (owner only)
      description: |
        Returns subscriber count and play statistics.
        Only accessible to the podcast owner.
      tags: [Podcasts]
      security:
        - cookieAuth: []
      parameters:
        - name: podcast_id
          in: path
          required: true
          schema:
            type: integer
      responses:
        '200':
          description: Podcast statistics
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/PodcastStatsResponse'
        '403':
          description: Not the podcast owner
        '404':
          description: Podcast not found

  /api/v1/podcasts/my-public:
    get:
      operationId: listMyPublicPodcasts
      summary: List user's public podcasts with stats (Pro only)
      description: |
        Returns all public podcasts owned by the user with subscriber counts
        and episode play statistics. Pro tier required.
      tags: [Podcasts]
      security:
        - cookieAuth: []
      responses:
        '200':
          description: List of public podcasts with stats
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/MyPublicPodcastsResponse'
        '403':
          description: Pro tier required

components:
  securitySchemes:
    cookieAuth:
      type: apiKey
      in: cookie
      name: next-auth.session-token

  schemas:
    SubscriptionResponse:
      type: object
      properties:
        subscriptionId:
          type: integer
        podcastId:
          type: integer
        subscribedAt:
          type: string
          format: date-time
        message:
          type: string
          example: "Successfully subscribed to podcast"

    MessageResponse:
      type: object
      properties:
        message:
          type: string

    SubscribedPodcast:
      type: object
      properties:
        subscriptionId:
          type: integer
        podcastId:
          type: integer
        title:
          type: string
        description:
          type: string
          nullable: true
        coverImageUrl:
          type: string
          nullable: true
        contentAreas:
          type: array
          items:
            type: string
        subscribedAt:
          type: string
          format: date-time
        latestEpisodeAt:
          type: string
          format: date-time
          nullable: true
        newEpisodeCount:
          type: integer
          description: Number of unseen episodes since subscribing

    SubscriptionListResponse:
      type: object
      properties:
        subscriptions:
          type: array
          items:
            $ref: '#/components/schemas/SubscribedPodcast'
        total:
          type: integer
        limit:
          type: integer
        offset:
          type: integer

    FeedEpisode:
      type: object
      properties:
        episodeId:
          type: integer
        title:
          type: string
        description:
          type: string
          nullable: true
        audioFilePath:
          type: string
          nullable: true
        duration:
          type: integer
          nullable: true
          description: Duration in seconds
        publishedAt:
          type: string
          format: date-time
        isNew:
          type: boolean
          description: True if user hasn't viewed this episode
        podcast:
          type: object
          properties:
            podcastId:
              type: integer
            title:
              type: string
            coverImageUrl:
              type: string
              nullable: true

    SubscriptionFeedResponse:
      type: object
      properties:
        episodes:
          type: array
          items:
            $ref: '#/components/schemas/FeedEpisode'
        total:
          type: integer
        limit:
          type: integer
        offset:
          type: integer
        hasMore:
          type: boolean

    UnreadCountResponse:
      type: object
      properties:
        count:
          type: integer
          description: Number of unseen episodes from subscriptions

    PlayRecordedResponse:
      type: object
      properties:
        message:
          type: string
        playCount:
          type: integer
          description: User's total play count for this episode

    EpisodeStats:
      type: object
      properties:
        episodeId:
          type: integer
        title:
          type: string
        playCount:
          type: integer
        publishedAt:
          type: string
          format: date-time
          nullable: true

    PodcastStatsResponse:
      type: object
      properties:
        podcastId:
          type: integer
        title:
          type: string
        subscriberCount:
          type: integer
        totalPlayCount:
          type: integer
        episodes:
          type: array
          items:
            $ref: '#/components/schemas/EpisodeStats'

    MyPublicPodcast:
      type: object
      properties:
        podcastId:
          type: integer
        title:
          type: string
        coverImageUrl:
          type: string
          nullable: true
        subscriberCount:
          type: integer
        totalPlayCount:
          type: integer
        episodeCount:
          type: integer
        latestEpisodeAt:
          type: string
          format: date-time
          nullable: true

    MyPublicPodcastsResponse:
      type: object
      properties:
        podcasts:
          type: array
          items:
            $ref: '#/components/schemas/MyPublicPodcast'
        total:
          type: integer
```

### 4.3 TypeScript Types

```typescript
// frontend/src/types/api/subscriptions.generated.ts

export interface SubscriptionResponse {
  subscriptionId: number;
  podcastId: number;
  subscribedAt: string;
  message: string;
}

export interface MessageResponse {
  message: string;
}

export interface SubscribedPodcast {
  subscriptionId: number;
  podcastId: number;
  title: string;
  description: string | null;
  coverImageUrl: string | null;
  contentAreas: string[];
  subscribedAt: string;
  latestEpisodeAt: string | null;
  newEpisodeCount: number;
}

export interface SubscriptionListResponse {
  subscriptions: SubscribedPodcast[];
  total: number;
  limit: number;
  offset: number;
}

export interface FeedEpisode {
  episodeId: number;
  title: string;
  description: string | null;
  audioFilePath: string | null;
  duration: number | null;
  publishedAt: string;
  isNew: boolean;
  podcast: {
    podcastId: number;
    title: string;
    coverImageUrl: string | null;
  };
}

export interface SubscriptionFeedResponse {
  episodes: FeedEpisode[];
  total: number;
  limit: number;
  offset: number;
  hasMore: boolean;
}

export interface UnreadCountResponse {
  count: number;
}

export interface PlayRecordedResponse {
  message: string;
  playCount: number;
}

export interface EpisodeStats {
  episodeId: number;
  title: string;
  playCount: number;
  publishedAt: string | null;
}

export interface PodcastStatsResponse {
  podcastId: number;
  title: string;
  subscriberCount: number;
  totalPlayCount: number;
  episodes: EpisodeStats[];
}

export interface MyPublicPodcast {
  podcastId: number;
  title: string;
  coverImageUrl: string | null;
  subscriberCount: number;
  totalPlayCount: number;
  episodeCount: number;
  latestEpisodeAt: string | null;
}

export interface MyPublicPodcastsResponse {
  podcasts: MyPublicPodcast[];
  total: number;
}

// Query params
export interface SubscriptionFeedParams {
  limit?: number;
  offset?: number;
  podcastId?: number;
}
```

---

## 5. Backend Implementation

### 5.1 Models

#### UserPodcastSubscription

**Location**: `backend/app/models/user_podcast_subscription.py`

```python
from sqlalchemy import Column, DateTime, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class UserPodcastSubscription(Base):
    """User subscription to a public podcast."""

    __tablename__ = "user_podcast_subscriptions"

    # Primary Key
    subscription_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    podcast_id = Column(
        Integer,
        ForeignKey("podcasts.podcast_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Timestamps
    subscribed_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True
    )

    # Relationships
    user = relationship("User", back_populates="podcast_subscriptions")
    podcast = relationship("Podcast", back_populates="subscribers")

    # Constraints
    __table_args__ = (
        UniqueConstraint("user_id", "podcast_id", name="uq_user_podcast_subscriptions"),
    )
```

#### UserEpisodeView

**Location**: `backend/app/models/user_episode_view.py`

```python
from sqlalchemy import Column, DateTime, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class UserEpisodeView(Base):
    """Tracks user episode views and play counts."""

    __tablename__ = "user_episode_views"

    # Primary Key
    view_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    episode_id = Column(
        Integer,
        ForeignKey("episodes.episode_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # View tracking
    first_viewed_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    # Play tracking
    play_started_at = Column(DateTime(timezone=True), nullable=True)
    play_count = Column(Integer, nullable=False, default=0)

    # Relationships
    user = relationship("User", back_populates="episode_views")
    episode = relationship("Episode", back_populates="user_views")

    # Constraints
    __table_args__ = (
        UniqueConstraint("user_id", "episode_id", name="uq_user_episode_views"),
    )
```

### 5.2 Services

#### SubscriptionService

**Location**: `backend/app/services/subscription_service.py`

Key methods:
- `subscribe(user_id, podcast_id)` - Create subscription, increment subscriber_count
- `unsubscribe(user_id, podcast_id)` - Remove subscription, decrement subscriber_count
- `get_subscriptions(user_id, limit, offset)` - List subscribed podcasts with stats
- `get_subscription_feed(user_id, limit, offset, podcast_id)` - Get episodes feed
- `get_unread_count(user_id)` - Count unseen episodes
- `is_subscribed(user_id, podcast_id)` - Check subscription status

#### EpisodeViewService

**Location**: `backend/app/services/episode_view_service.py`

Key methods:
- `mark_viewed(user_id, episode_id)` - Create view entry (clears red dot)
- `record_play(user_id, episode_id)` - Increment play counts
- `get_view(user_id, episode_id)` - Get view entry if exists
- `has_viewed(user_id, episode_id)` - Check if user has viewed

#### PodcastStatsService

**Location**: `backend/app/services/podcast_stats_service.py`

Key methods:
- `get_podcast_stats(podcast_id, owner_id)` - Get stats (validates ownership)
- `get_my_public_podcasts(user_id)` - Get all user's public podcasts with stats
- `increment_subscriber_count(podcast_id)` - Atomic increment
- `decrement_subscriber_count(podcast_id)` - Atomic decrement
- `increment_play_count(podcast_id, episode_id)` - Atomic increment both tables

### 5.3 API Routes

**Location**: `backend/app/api/v1/subscriptions.py`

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

---

## 6. Frontend Implementation

### 6.1 Library Page Tabs

**Location**: `frontend/app/library/page.tsx`

Refactor existing library page to use tabs:

```tsx
"use client";

import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { DiscoverTab } from "@/components/library/DiscoverTab";
import { SubscribedTab } from "@/components/library/SubscribedTab";
import { MyPodcastsTab } from "@/components/library/MyPodcastsTab";
import { useUnreadCount } from "@/lib/hooks/useSubscriptions";

export default function LibraryPage() {
  const { data: unreadData } = useUnreadCount();
  const unreadCount = unreadData?.count ?? 0;

  return (
    <div className="container mx-auto py-8">
      <h1 className="text-3xl font-bold mb-8">Library</h1>

      <Tabs defaultValue="discover" className="w-full">
        <TabsList className="grid w-full grid-cols-3 mb-8">
          <TabsTrigger value="discover">Discover</TabsTrigger>
          <TabsTrigger value="subscribed" className="relative">
            Subscribed
            {unreadCount > 0 && (
              <span className="absolute -top-1 -right-1 h-5 w-5 rounded-full bg-red-500 text-white text-xs flex items-center justify-center">
                {unreadCount > 99 ? "99+" : unreadCount}
              </span>
            )}
          </TabsTrigger>
          <TabsTrigger value="my-podcasts">My Podcasts</TabsTrigger>
        </TabsList>

        <TabsContent value="discover">
          <DiscoverTab />
        </TabsContent>

        <TabsContent value="subscribed">
          <SubscribedTab />
        </TabsContent>

        <TabsContent value="my-podcasts">
          <MyPodcastsTab />
        </TabsContent>
      </Tabs>
    </div>
  );
}
```

### 6.2 Components

| Component | Location | Description |
|-----------|----------|-------------|
| `DiscoverTab` | `components/library/DiscoverTab.tsx` | Existing browse functionality + Subscribe buttons |
| `SubscribedTab` | `components/library/SubscribedTab.tsx` | Feed of episodes from subscriptions |
| `MyPodcastsTab` | `components/library/MyPodcastsTab.tsx` | Pro: stats view / Free: upgrade CTA |
| `SubscribeButton` | `components/library/SubscribeButton.tsx` | Toggle subscribe/unsubscribe |
| `EpisodeCard` | Enhanced | Add red dot indicator for new episodes |
| `LibraryNavIcon` | `components/nav/LibraryNavIcon.tsx` | Nav icon with red dot badge |
| `PodcastStatsCard` | `components/library/PodcastStatsCard.tsx` | Stats display for My Podcasts tab |
| `UpgradeCTA` | `components/library/UpgradeCTA.tsx` | Upgrade prompt for Free users |

### 6.3 Hooks

**Location**: `frontend/lib/hooks/useSubscriptions.ts`

```typescript
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { subscriptionsApi } from "@/lib/api/subscriptions";

export function useSubscriptions(limit = 20, offset = 0) {
  return useQuery({
    queryKey: ["subscriptions", { limit, offset }],
    queryFn: () => subscriptionsApi.list({ limit, offset }),
  });
}

export function useSubscriptionFeed(limit = 20, offset = 0, podcastId?: number) {
  return useQuery({
    queryKey: ["subscription-feed", { limit, offset, podcastId }],
    queryFn: () => subscriptionsApi.getFeed({ limit, offset, podcastId }),
  });
}

export function useUnreadCount() {
  return useQuery({
    queryKey: ["unread-count"],
    queryFn: () => subscriptionsApi.getUnreadCount(),
    refetchInterval: 60000, // Refetch every minute
  });
}

export function useSubscribe() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (podcastId: number) => subscriptionsApi.subscribe(podcastId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["subscriptions"] });
      queryClient.invalidateQueries({ queryKey: ["public-podcasts"] });
    },
  });
}

export function useUnsubscribe() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (podcastId: number) => subscriptionsApi.unsubscribe(podcastId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["subscriptions"] });
      queryClient.invalidateQueries({ queryKey: ["subscription-feed"] });
      queryClient.invalidateQueries({ queryKey: ["unread-count"] });
    },
  });
}

export function useMarkViewed() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (episodeId: number) => subscriptionsApi.markViewed(episodeId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["subscription-feed"] });
      queryClient.invalidateQueries({ queryKey: ["unread-count"] });
    },
  });
}

export function useRecordPlay() {
  return useMutation({
    mutationFn: (episodeId: number) => subscriptionsApi.recordPlay(episodeId),
  });
}
```

### 6.4 Play Tracking Integration

Modify `UnifiedAudioPlayer` to track 30-second threshold:

```typescript
// In UnifiedAudioPlayer.tsx
const { mutate: recordPlay } = useRecordPlay();
const playRecordedRef = useRef<Set<number>>(new Set());

const handleTimeUpdate = useCallback(() => {
  if (
    currentEpisodeId &&
    audioRef.current &&
    audioRef.current.currentTime >= 30 &&
    !playRecordedRef.current.has(currentEpisodeId)
  ) {
    playRecordedRef.current.add(currentEpisodeId);
    recordPlay(currentEpisodeId);
  }
}, [currentEpisodeId, recordPlay]);
```

### 6.5 Navigation Red Dot

Modify sidebar/nav to show red dot on Library icon:

```tsx
// In Sidebar.tsx or Nav component
import { useUnreadCount } from "@/lib/hooks/useSubscriptions";

function LibraryNavItem() {
  const { data } = useUnreadCount();
  const hasUnread = (data?.count ?? 0) > 0;

  return (
    <NavLink href="/library" className="relative">
      <LibraryIcon className="h-5 w-5" />
      <span>Library</span>
      {hasUnread && (
        <span className="absolute top-0 right-0 h-2 w-2 rounded-full bg-red-500" />
      )}
    </NavLink>
  );
}
```

---

## 7. Test Requirements

### 7.1 Backend Unit Tests

| Test File | Coverage Target |
|-----------|-----------------|
| `test_user_podcast_subscription.py` | Model creation, relationships |
| `test_user_episode_view.py` | Model creation, play tracking |
| `test_subscription_service.py` | Subscribe/unsubscribe, feed, counts |
| `test_episode_view_service.py` | View marking, play recording |
| `test_podcast_stats_service.py` | Stats retrieval, ownership validation |
| `test_subscription_schema.py` | Schema validation, serialization |

### 7.2 Backend Integration Tests

| Test File | Coverage Target |
|-----------|-----------------|
| `test_subscriptions_api.py` | Subscribe, unsubscribe, list, feed |
| `test_episode_views_api.py` | Mark viewed, record play |
| `test_podcast_stats_api.py` | Stats endpoint, ownership check |

### 7.3 Frontend Tests

| Test File | Coverage Target |
|-----------|-----------------|
| `DiscoverTab.test.tsx` | Renders podcasts, subscribe button works |
| `SubscribedTab.test.tsx` | Renders feed, red dots, empty state |
| `MyPodcastsTab.test.tsx` | Pro stats view, Free upgrade CTA |
| `SubscribeButton.test.tsx` | Toggle state, loading, error |
| `useSubscriptions.test.ts` | Hook mutations, cache invalidation |
| `subscriptions.spec.ts` | E2E: full subscription flow |

---

## 8. Security Considerations

| Risk | Mitigation |
|------|------------|
| Unauthorized stats access | Ownership validation on stats endpoint |
| Play count manipulation | Dedupe by session in frontend, rate limit backend |
| Subscription spam | Rate limit subscription operations |
| Data leakage | Stats only visible to owner, not public |
| Cascade issues | ON DELETE CASCADE for clean orphan removal |

---

## 9. Implementation Plan

### Phase 1: Database & Models (Day 1)
1. Create Alembic migration for new tables and columns
2. Create models: `UserPodcastSubscription`, `UserEpisodeView`
3. Update `Podcast` and `Episode` models with new columns
4. Update `User` model with relationships
5. Update `db_datamodel.md`
6. Unit tests for models

### Phase 2: Backend Services (Day 2)
1. Create `SubscriptionService`
2. Create `EpisodeViewService`
3. Create `PodcastStatsService`
4. Unit tests for services

### Phase 3: Backend API (Day 3)
1. Create subscription endpoints
2. Add view/play endpoints to episodes router
3. Add stats endpoints to podcasts router
4. Integration tests for all endpoints

### Phase 4: Frontend Types & API (Day 4)
1. Create TypeScript types
2. Create API client functions
3. Create React Query hooks
4. Unit tests for hooks

### Phase 5: Frontend Components (Day 5-6)
1. Refactor library page with tabs
2. Create `DiscoverTab` with subscribe buttons
3. Create `SubscribedTab` with feed and red dots
4. Create `MyPodcastsTab` with Pro/Free views
5. Update nav with red dot indicator
6. Integrate play tracking in audio player
7. Unit tests for components
8. **Use `frontend-design` skill for Spotify-inspired styling**

### Phase 6: E2E Testing & Polish (Day 7)
1. E2E tests for full subscription flow
2. Visual polish and responsive design
3. Code review
4. Fix issues

---

## 10. Files to Create

### Backend (16 files)
1. `backend/alembic/versions/2025_XX_XX_f083_subscriptions.py`
2. `backend/app/models/user_podcast_subscription.py`
3. `backend/app/models/user_episode_view.py`
4. `backend/app/schemas/subscription.py`
5. `backend/app/services/subscription_service.py`
6. `backend/app/services/episode_view_service.py`
7. `backend/app/services/podcast_stats_service.py`
8. `backend/app/api/v1/subscriptions.py`
9. `backend/tests/unit/models/test_user_podcast_subscription.py`
10. `backend/tests/unit/models/test_user_episode_view.py`
11. `backend/tests/unit/services/test_subscription_service.py`
12. `backend/tests/unit/services/test_episode_view_service.py`
13. `backend/tests/unit/services/test_podcast_stats_service.py`
14. `backend/tests/unit/schemas/test_subscription_schema.py`
15. `backend/tests/integration/api/test_subscriptions_api.py`
16. `backend/tests/integration/api/test_podcast_stats_api.py`

### Frontend (16 files)
17. `frontend/src/types/api/subscriptions.generated.ts`
18. `frontend/lib/api/subscriptions.ts`
19. `frontend/lib/hooks/useSubscriptions.ts`
20. `frontend/lib/hooks/usePodcastStats.ts`
21. `frontend/components/library/DiscoverTab.tsx`
22. `frontend/components/library/SubscribedTab.tsx`
23. `frontend/components/library/MyPodcastsTab.tsx`
24. `frontend/components/library/SubscribeButton.tsx`
25. `frontend/components/library/PodcastStatsCard.tsx`
26. `frontend/components/library/UpgradeCTA.tsx`
27. `frontend/components/library/LibraryTabs.tsx`
28. `frontend/tests/unit/components/library/DiscoverTab.test.tsx`
29. `frontend/tests/unit/components/library/SubscribedTab.test.tsx`
30. `frontend/tests/unit/components/library/MyPodcastsTab.test.tsx`
31. `frontend/tests/unit/hooks/useSubscriptions.test.ts`
32. `frontend/tests/e2e/specs/subscriptions.spec.ts`

---

## 11. Files to Modify

### Backend (6 files)
1. `docs/db_datamodel.md` - Add new tables, update podcasts/episodes
2. `backend/app/models/__init__.py` - Export new models
3. `backend/app/models/user.py` - Add relationships
4. `backend/app/models/podcast.py` - Add subscriber_count, total_play_count, relationship
5. `backend/app/models/episode.py` - Add play_count, relationship
6. `backend/app/api/v1/__init__.py` - Register subscriptions router

### Frontend (5 files)
7. `frontend/app/library/page.tsx` - Refactor to use tabs
8. `frontend/components/episodes/UnifiedAudioPlayer.tsx` - Add play tracking
9. `frontend/components/nav/Sidebar.tsx` (or equivalent) - Add red dot to Library
10. `frontend/components/library/EnhancedEpisodeCard.tsx` - Add red dot indicator
11. `frontend/lib/api/episodes.ts` - Add view/play endpoints

---

## 12. Acceptance Criteria

### Subscription Management
- [ ] User can subscribe to public podcasts from Discover tab
- [ ] User can unsubscribe from podcasts
- [ ] Subscribed podcasts appear in Subscribed tab
- [ ] Subscribe button shows correct state (subscribed/not)

### Feed & Notifications
- [ ] Subscribed tab shows episodes from subscribed podcasts
- [ ] Episodes sorted by published_at DESC
- [ ] Red dot appears on Library nav when new episodes exist
- [ ] Red dot appears on individual unseen episodes
- [ ] Clicking episode clears its red dot
- [ ] Empty state shown when no subscriptions

### Play Tracking
- [ ] Play count increments after 30 seconds of playback
- [ ] Play count deduped per session (no refresh abuse)
- [ ] Podcast total_play_count updated

### Owner Analytics (My Podcasts Tab)
- [ ] Pro users see list of their public podcasts
- [ ] Each podcast shows subscriber count
- [ ] Each podcast shows total play count
- [ ] Each episode shows individual play count
- [ ] Free users see upgrade CTA instead of stats

### Technical Requirements
- [ ] All tests passing with 85%+ coverage
- [ ] db_datamodel.md updated
- [ ] No linting/type errors
- [ ] TDD followed (RED-GREEN-REFACTOR)
- [ ] Spotify-inspired UI using frontend-design skill

---

## 13. UI/UX Guidelines

### Design Principles
- **Inspiration**: Spotify for overall aesthetic, YouTube for notification patterns
- **Skill**: Use `frontend-design` skill for all UI components
- **Theme**: Dark mode preferred, consistent with existing PodForger design
- **Feedback**: Visual feedback for all interactions (subscribe, unsubscribe, loading)

### Red Dot Specifications
- **Color**: `bg-red-500` (#ef4444)
- **Size**: 8px diameter for nav, 12px for tab badge
- **Position**: Top-right corner with slight offset
- **Animation**: Optional subtle pulse on first appearance

### Tab Design
- **Active tab**: Bold text, underline indicator
- **Badge**: Red pill with white text for unread count
- **Transitions**: Smooth content transitions between tabs

---

## 14. References

- Implementation Prompts: `docs/prompts/F083-*.md` (to be created)
- Similar Feature: DD-F080 (notification patterns)
- Tier Service: `backend/app/services/tier_service.py`
- Existing Library: `frontend/app/library/page.tsx`
- Public Podcasts API: `backend/app/api/v1/public_podcasts.py`
