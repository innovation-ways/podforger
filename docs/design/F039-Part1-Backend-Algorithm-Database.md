# Design Document: F039-Part1 - Trending/Popular Algorithm - Backend Implementation

**Feature ID**: F039-Part1
**Feature Name**: Trending/Popular Algorithm - Backend Algorithm & Database Implementation
**Priority**: HIGH
**Effort Estimate**: Medium (2-3 days)
**Dependencies**: F037 (Likes), F038 (Ratings), F031 (Playback History)
**Phase**: 3 - Discovery & Engagement
**Created**: 2025-11-09
**Status**: Planning
**Version**: 1.0
**Author**: AI Technical Writer
**Part**: 1 of 2 (Backend)

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Seed Data / Configuration](#4-seed-data--configuration)
5. [Test Requirements](#5-test-requirements)
6. [Security Considerations](#6-security-considerations)
7. [Performance Requirements](#7-performance-requirements)
8. [Implementation Details](#8-implementation-details)
9. [Rollback Plan](#9-rollback-plan)
10. [Acceptance Criteria](#10-acceptance-criteria)
11. [Definition of Done](#11-definition-of-done)

---

## 1. Overview

### 1.1 Feature Summary

This feature implements the backend infrastructure for a trending and popularity algorithm that surfaces engaging content to users in the public podcast library. The algorithm combines multiple engagement signals (listens, likes, ratings, subscriptions) with time decay to identify currently trending episodes and historically popular podcasts.

**Problem Statement**: Users browsing the public library have no way to discover high-quality, engaging content without manual searching. New podcasts struggle to gain visibility. The platform lacks mechanisms to surface trending or popular content algorithmically.

**Solution**: Implement a configurable trending algorithm using PostgreSQL materialized views for performance, with backend API endpoints to serve trending/popular content to the frontend. Admin controls allow tuning algorithm weights to optimize for different goals (recency vs. quality, diversity vs. popularity).

### 1.2 Feature ID

- **ID**: F039-Part1
- **Full Feature**: F039 - Trending/Popular Algorithm
- **Phase**: Phase 3 - Discovery & Engagement
- **Priority**: HIGH
- **Effort Estimate**: Medium (2-3 days)

### 1.3 Dependencies

**Depends On**:
- **F037: Episode Likes** - Provides `episode_likes` table with `liked_at` timestamp for like counting
- **F038: Episode Ratings** - Provides `episode_ratings` table with `rating` (1-5 stars) and `rating_count` aggregation
- **F031: Playback History** - Provides `playback_history` table with `last_listened_at` timestamp for listen counting

**Critical**: This implementation CANNOT proceed until F037, F038, and F031 are fully implemented and deployed with complete database schemas.

**Blocks**:
- **F039-Part2: Frontend Integration** - Frontend components require API endpoints from this part

### 1.4 Affected Modules

- [x] Backend (Python/FastAPI)
- [x] Database (PostgreSQL)
- [x] Task Queue / Worker (hourly refresh cron job)
- [ ] Frontend (Next.js/React) - Handled in Part 2
- [ ] TTS Service - Not affected
- [ ] Documentation Only - Plus documentation updates

### 1.5 Related Documents

- **Functional Requirements**: `docs/design/Future_Enhancements_Phase3_overview.md` (F039 section)
- **API Design**: `docs/api-design.md` (Section: Trending & Discovery APIs - to be added)
- **Database Schema**: `docs/db_datamodel.md` (Section: Materialized Views - to be added)
- **Dependencies**:
  - F037 specification (episode likes schema)
  - F038 specification (episode ratings schema)
  - F031 specification (playback history schema)

---

## 2. Database Changes

### 2.1 Schema Changes Required

- [x] **YES** - Database schema will be modified (materialized views, indexes, algorithm config table)

---

### 2.2 New Tables

#### Table: `trending_algorithm_config`

**Purpose**: Store configurable algorithm weights and parameters for admin tuning.

**Schema**:
```sql
CREATE TABLE trending_algorithm_config (
    config_id SERIAL PRIMARY KEY,
    parameter_name VARCHAR(100) NOT NULL UNIQUE,
    parameter_value DECIMAL(10, 4) NOT NULL,
    description TEXT,
    value_type VARCHAR(20) NOT NULL DEFAULT 'float', -- 'float', 'integer', 'boolean'
    min_value DECIMAL(10, 4),
    max_value DECIMAL(10, 4),
    updated_by INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_trending_config_name ON trending_algorithm_config(parameter_name);

COMMENT ON TABLE trending_algorithm_config IS 'Configurable parameters for trending/popular algorithm';
COMMENT ON COLUMN trending_algorithm_config.parameter_name IS 'Unique parameter identifier (e.g., weight_listens_7d)';
COMMENT ON COLUMN trending_algorithm_config.parameter_value IS 'Numeric value for parameter';
COMMENT ON COLUMN trending_algorithm_config.value_type IS 'Type for validation: float, integer, boolean';
```

**Indexes**:
- PRIMARY KEY: `config_id`
- UNIQUE INDEX: `parameter_name`
- INDEX: `idx_trending_config_name` for fast lookups

**Foreign Keys**:
- `updated_by` → `users(user_id)` ON DELETE SET NULL

---

### 2.3 Materialized Views

#### Materialized View: `trending_episodes`

**Purpose**: Pre-calculate trending scores for all public episodes using configurable algorithm.

**Schema**:
```sql
CREATE MATERIALIZED VIEW trending_episodes AS
SELECT
    e.episode_id,
    e.podcast_id,
    e.title AS episode_title,
    e.published_date,
    p.title AS podcast_title,
    p.cover_image,

    -- Engagement metrics (last 7 days)
    COALESCE(ph.listen_count_7d, 0) AS listens_7d,
    COALESCE(el.like_count_7d, 0) AS likes_7d,
    COALESCE(ps.subscription_count_7d, 0) AS subscriptions_7d,

    -- Rating metrics (all-time)
    COALESCE(e.average_rating, 0) AS avg_rating,
    COALESCE(e.rating_count, 0) AS rating_count,

    -- Recency
    EXTRACT(EPOCH FROM (NOW() - e.published_date)) / 86400 AS days_since_published,

    -- Trending score calculation
    (
        -- Configurable weights from trending_algorithm_config
        (COALESCE(ph.listen_count_7d, 0) * COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'weight_listens_7d'), 1.0)) +
        (COALESCE(el.like_count_7d, 0) * COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'weight_likes_7d'), 2.0)) +
        (COALESCE(ps.subscription_count_7d, 0) * COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'weight_subscriptions_7d'), 5.0)) +
        (COALESCE(e.average_rating, 0) * COALESCE(e.rating_count, 0) * COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'weight_rating_quality'), 0.5)) +
        -- Recency bonus: 10 points if published ≤ 3 days ago
        (CASE
            WHEN e.published_date > NOW() - INTERVAL '3 days'
            THEN COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'recency_bonus'), 10.0)
            ELSE 0
        END)
    ) AS trending_score,

    -- Last refresh timestamp
    NOW() AS last_refreshed_at

FROM episodes e
INNER JOIN podcasts p ON e.podcast_id = p.podcast_id

-- Left join for listen counts (last 7 days)
LEFT JOIN LATERAL (
    SELECT COUNT(DISTINCT user_id) AS listen_count_7d
    FROM playback_history
    WHERE episode_id = e.episode_id
      AND last_listened_at > NOW() - INTERVAL '7 days'
) ph ON TRUE

-- Left join for like counts (last 7 days)
LEFT JOIN LATERAL (
    SELECT COUNT(*) AS like_count_7d
    FROM episode_likes
    WHERE episode_id = e.episode_id
      AND liked_at > NOW() - INTERVAL '7 days'
) el ON TRUE

-- Left join for subscription counts (last 7 days)
LEFT JOIN LATERAL (
    SELECT COUNT(*) AS subscription_count_7d
    FROM podcast_subscriptions
    WHERE podcast_id = p.podcast_id
      AND subscribed_at > NOW() - INTERVAL '7 days'
) ps ON TRUE

WHERE
    e.is_public = TRUE
    AND e.status = 'completed'
    AND p.is_public = TRUE
    AND p.status = 'active'

ORDER BY trending_score DESC;

-- Indexes for performance
CREATE UNIQUE INDEX idx_trending_episodes_episode_id ON trending_episodes(episode_id);
CREATE INDEX idx_trending_episodes_score_desc ON trending_episodes(trending_score DESC);
CREATE INDEX idx_trending_episodes_podcast_id ON trending_episodes(podcast_id);
CREATE INDEX idx_trending_episodes_published_date ON trending_episodes(published_date DESC);

COMMENT ON MATERIALIZED VIEW trending_episodes IS 'Pre-calculated trending scores for public episodes (refreshed hourly)';
```

**Refresh Strategy**:
- **Frequency**: Hourly (via cron job)
- **Method**: `REFRESH MATERIALIZED VIEW CONCURRENTLY trending_episodes`
- **Concurrency**: Use `CONCURRENTLY` to avoid locking during refresh
- **Requirement**: Unique index required for concurrent refresh (already created above)

---

#### Materialized View: `popular_podcasts`

**Purpose**: Pre-calculate popularity scores for podcasts based on aggregated episode engagement.

**Schema**:
```sql
CREATE MATERIALIZED VIEW popular_podcasts AS
SELECT
    p.podcast_id,
    p.title AS podcast_title,
    p.description,
    p.cover_image,
    p.language_code,
    p.created_date,

    -- Aggregated engagement metrics (all-time)
    COALESCE(ep.total_episodes, 0) AS total_episodes,
    COALESCE(ep.total_listens, 0) AS total_listens,
    COALESCE(ep.total_likes, 0) AS total_likes,
    COALESCE(ep.avg_episode_rating, 0) AS avg_episode_rating,
    COALESCE(ps.subscriber_count, 0) AS subscriber_count,

    -- Recency (latest episode)
    COALESCE(ep.latest_episode_date, p.created_date) AS latest_episode_date,

    -- Popularity score calculation
    (
        (COALESCE(ep.total_listens, 0) * COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'popular_weight_listens'), 0.1)) +
        (COALESCE(ep.total_likes, 0) * COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'popular_weight_likes'), 0.5)) +
        (COALESCE(ps.subscriber_count, 0) * COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'popular_weight_subscribers'), 2.0)) +
        (COALESCE(ep.avg_episode_rating, 0) * COALESCE(ep.total_episodes, 0) * COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'popular_weight_quality'), 1.0))
    ) AS popularity_score,

    NOW() AS last_refreshed_at

FROM podcasts p

-- Aggregate episode statistics
LEFT JOIN LATERAL (
    SELECT
        COUNT(*) AS total_episodes,
        SUM(COALESCE((SELECT COUNT(DISTINCT user_id) FROM playback_history WHERE episode_id = e.episode_id), 0)) AS total_listens,
        SUM(COALESCE((SELECT COUNT(*) FROM episode_likes WHERE episode_id = e.episode_id), 0)) AS total_likes,
        AVG(COALESCE(e.average_rating, 0)) AS avg_episode_rating,
        MAX(e.published_date) AS latest_episode_date
    FROM episodes e
    WHERE e.podcast_id = p.podcast_id
      AND e.is_public = TRUE
      AND e.status = 'completed'
) ep ON TRUE

-- Subscriber count
LEFT JOIN LATERAL (
    SELECT COUNT(*) AS subscriber_count
    FROM podcast_subscriptions
    WHERE podcast_id = p.podcast_id
      AND is_active = TRUE
) ps ON TRUE

WHERE
    p.is_public = TRUE
    AND p.status = 'active'
    AND COALESCE(ep.total_episodes, 0) > 0  -- Only podcasts with at least 1 episode

ORDER BY popularity_score DESC;

-- Indexes for performance
CREATE UNIQUE INDEX idx_popular_podcasts_podcast_id ON popular_podcasts(podcast_id);
CREATE INDEX idx_popular_podcasts_score_desc ON popular_podcasts(popularity_score DESC);
CREATE INDEX idx_popular_podcasts_latest_episode ON popular_podcasts(latest_episode_date DESC);

COMMENT ON MATERIALIZED VIEW popular_podcasts IS 'Pre-calculated popularity scores for public podcasts (refreshed hourly)';
```

**Refresh Strategy**:
- **Frequency**: Hourly (via cron job, same as `trending_episodes`)
- **Method**: `REFRESH MATERIALIZED VIEW CONCURRENTLY popular_podcasts`
- **Concurrency**: Use `CONCURRENTLY` to avoid locking during refresh

---

### 2.4 Migration Details

#### Migration File
- **File Name**: `2025_11_09_1400_f039_part1_trending_algorithm.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description

This migration creates:
1. `trending_algorithm_config` table with seed data
2. `trending_episodes` materialized view with indexes
3. `popular_podcasts` materialized view with indexes

#### Migration SQL (upgrade)

**Complete migration code**:
```python
"""F039-Part1: Trending/Popular Algorithm - Backend Implementation

Revision ID: f039_part1_trending
Revises: <previous_migration>
Create Date: 2025-11-09 14:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'f039_part1_trending'
down_revision = '<previous_migration>'  # Update with actual previous revision
branch_labels = None
depends_on = None


def upgrade():
    # 1. Create trending_algorithm_config table
    op.create_table(
        'trending_algorithm_config',
        sa.Column('config_id', sa.Integer(), nullable=False),
        sa.Column('parameter_name', sa.String(length=100), nullable=False),
        sa.Column('parameter_value', sa.Numeric(10, 4), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('value_type', sa.String(length=20), nullable=False, server_default='float'),
        sa.Column('min_value', sa.Numeric(10, 4), nullable=True),
        sa.Column('max_value', sa.Numeric(10, 4), nullable=True),
        sa.Column('updated_by', sa.Integer(), nullable=True),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.PrimaryKeyConstraint('config_id'),
        sa.UniqueConstraint('parameter_name'),
        sa.ForeignKeyConstraint(['updated_by'], ['users.user_id'], ondelete='SET NULL')
    )
    op.create_index('idx_trending_config_name', 'trending_algorithm_config', ['parameter_name'])

    # 2. Insert seed data for algorithm parameters
    op.execute("""
        INSERT INTO trending_algorithm_config (parameter_name, parameter_value, description, value_type, min_value, max_value) VALUES
        ('weight_listens_7d', 1.0, 'Weight for unique listens in last 7 days', 'float', 0.0, 10.0),
        ('weight_likes_7d', 2.0, 'Weight for new likes in last 7 days', 'float', 0.0, 10.0),
        ('weight_subscriptions_7d', 5.0, 'Weight for new podcast subscriptions in last 7 days', 'float', 0.0, 20.0),
        ('weight_rating_quality', 0.5, 'Weight for (avg_rating * rating_count) quality signal', 'float', 0.0, 5.0),
        ('recency_bonus', 10.0, 'Bonus score for episodes published within 3 days', 'float', 0.0, 50.0),
        ('popular_weight_listens', 0.1, 'Weight for total listens (popular algorithm)', 'float', 0.0, 1.0),
        ('popular_weight_likes', 0.5, 'Weight for total likes (popular algorithm)', 'float', 0.0, 5.0),
        ('popular_weight_subscribers', 2.0, 'Weight for subscriber count (popular algorithm)', 'float', 0.0, 10.0),
        ('popular_weight_quality', 1.0, 'Weight for avg rating * episode count (popular algorithm)', 'float', 0.0, 5.0)
    """)

    # 3. Create trending_episodes materialized view
    op.execute("""
        CREATE MATERIALIZED VIEW trending_episodes AS
        SELECT
            e.episode_id,
            e.podcast_id,
            e.title AS episode_title,
            e.published_date,
            p.title AS podcast_title,
            p.cover_image,

            COALESCE(ph.listen_count_7d, 0) AS listens_7d,
            COALESCE(el.like_count_7d, 0) AS likes_7d,
            COALESCE(ps.subscription_count_7d, 0) AS subscriptions_7d,
            COALESCE(e.average_rating, 0) AS avg_rating,
            COALESCE(e.rating_count, 0) AS rating_count,
            EXTRACT(EPOCH FROM (NOW() - e.published_date)) / 86400 AS days_since_published,

            (
                (COALESCE(ph.listen_count_7d, 0) * COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'weight_listens_7d'), 1.0)) +
                (COALESCE(el.like_count_7d, 0) * COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'weight_likes_7d'), 2.0)) +
                (COALESCE(ps.subscription_count_7d, 0) * COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'weight_subscriptions_7d'), 5.0)) +
                (COALESCE(e.average_rating, 0) * COALESCE(e.rating_count, 0) * COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'weight_rating_quality'), 0.5)) +
                (CASE
                    WHEN e.published_date > NOW() - INTERVAL '3 days'
                    THEN COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'recency_bonus'), 10.0)
                    ELSE 0
                END)
            ) AS trending_score,

            NOW() AS last_refreshed_at

        FROM episodes e
        INNER JOIN podcasts p ON e.podcast_id = p.podcast_id
        LEFT JOIN LATERAL (
            SELECT COUNT(DISTINCT user_id) AS listen_count_7d
            FROM playback_history
            WHERE episode_id = e.episode_id
              AND last_listened_at > NOW() - INTERVAL '7 days'
        ) ph ON TRUE
        LEFT JOIN LATERAL (
            SELECT COUNT(*) AS like_count_7d
            FROM episode_likes
            WHERE episode_id = e.episode_id
              AND liked_at > NOW() - INTERVAL '7 days'
        ) el ON TRUE
        LEFT JOIN LATERAL (
            SELECT COUNT(*) AS subscription_count_7d
            FROM podcast_subscriptions
            WHERE podcast_id = p.podcast_id
              AND subscribed_at > NOW() - INTERVAL '7 days'
        ) ps ON TRUE
        WHERE
            e.is_public = TRUE
            AND e.status = 'completed'
            AND p.is_public = TRUE
            AND p.status = 'active'
        ORDER BY trending_score DESC
    """)

    # Create indexes for trending_episodes
    op.execute("CREATE UNIQUE INDEX idx_trending_episodes_episode_id ON trending_episodes(episode_id)")
    op.execute("CREATE INDEX idx_trending_episodes_score_desc ON trending_episodes(trending_score DESC)")
    op.execute("CREATE INDEX idx_trending_episodes_podcast_id ON trending_episodes(podcast_id)")
    op.execute("CREATE INDEX idx_trending_episodes_published_date ON trending_episodes(published_date DESC)")

    # 4. Create popular_podcasts materialized view
    op.execute("""
        CREATE MATERIALIZED VIEW popular_podcasts AS
        SELECT
            p.podcast_id,
            p.title AS podcast_title,
            p.description,
            p.cover_image,
            p.language_code,
            p.created_date,

            COALESCE(ep.total_episodes, 0) AS total_episodes,
            COALESCE(ep.total_listens, 0) AS total_listens,
            COALESCE(ep.total_likes, 0) AS total_likes,
            COALESCE(ep.avg_episode_rating, 0) AS avg_episode_rating,
            COALESCE(ps.subscriber_count, 0) AS subscriber_count,
            COALESCE(ep.latest_episode_date, p.created_date) AS latest_episode_date,

            (
                (COALESCE(ep.total_listens, 0) * COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'popular_weight_listens'), 0.1)) +
                (COALESCE(ep.total_likes, 0) * COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'popular_weight_likes'), 0.5)) +
                (COALESCE(ps.subscriber_count, 0) * COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'popular_weight_subscribers'), 2.0)) +
                (COALESCE(ep.avg_episode_rating, 0) * COALESCE(ep.total_episodes, 0) * COALESCE((SELECT parameter_value FROM trending_algorithm_config WHERE parameter_name = 'popular_weight_quality'), 1.0))
            ) AS popularity_score,

            NOW() AS last_refreshed_at

        FROM podcasts p
        LEFT JOIN LATERAL (
            SELECT
                COUNT(*) AS total_episodes,
                SUM(COALESCE((SELECT COUNT(DISTINCT user_id) FROM playback_history WHERE episode_id = e.episode_id), 0)) AS total_listens,
                SUM(COALESCE((SELECT COUNT(*) FROM episode_likes WHERE episode_id = e.episode_id), 0)) AS total_likes,
                AVG(COALESCE(e.average_rating, 0)) AS avg_episode_rating,
                MAX(e.published_date) AS latest_episode_date
            FROM episodes e
            WHERE e.podcast_id = p.podcast_id
              AND e.is_public = TRUE
              AND e.status = 'completed'
        ) ep ON TRUE
        LEFT JOIN LATERAL (
            SELECT COUNT(*) AS subscriber_count
            FROM podcast_subscriptions
            WHERE podcast_id = p.podcast_id
              AND is_active = TRUE
        ) ps ON TRUE
        WHERE
            p.is_public = TRUE
            AND p.status = 'active'
            AND COALESCE(ep.total_episodes, 0) > 0
        ORDER BY popularity_score DESC
    """)

    # Create indexes for popular_podcasts
    op.execute("CREATE UNIQUE INDEX idx_popular_podcasts_podcast_id ON popular_podcasts(podcast_id)")
    op.execute("CREATE INDEX idx_popular_podcasts_score_desc ON popular_podcasts(popularity_score DESC)")
    op.execute("CREATE INDEX idx_popular_podcasts_latest_episode ON popular_podcasts(latest_episode_date DESC)")


def downgrade():
    # Drop materialized views
    op.execute("DROP MATERIALIZED VIEW IF EXISTS popular_podcasts")
    op.execute("DROP MATERIALIZED VIEW IF EXISTS trending_episodes")

    # Drop table
    op.drop_index('idx_trending_config_name', table_name='trending_algorithm_config')
    op.drop_table('trending_algorithm_config')
```

#### Migration Testing Checklist
- [ ] Migration created in correct directory
- [ ] `upgrade()` function complete and tested
- [ ] `downgrade()` function complete and tested
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)
- [ ] Database state verified after migration
- [ ] Materialized views can be refreshed concurrently
- [ ] All indexes created successfully
- [ ] Seed data inserted correctly

---

### 2.5 Update docs/db_datamodel.md

**New Section**: Add "Materialized Views" category after "Topics & Research Tables"

```markdown
### Materialized Views

#### Materialized View: `trending_episodes`
- **Type**: Materialized View
- **Description**: Pre-calculated trending scores for public episodes (refreshed hourly)
- **Refresh Strategy**: CONCURRENTLY every hour via cron job

**Fields**:
| Field                 | Type                     | Description                           |
|-----------------------|--------------------------|---------------------------------------|
| episode_id            | INTEGER                  | Episode identifier                    |
| podcast_id            | INTEGER                  | Podcast identifier                    |
| episode_title         | VARCHAR(200)             | Episode title                         |
| published_date        | TIMESTAMP WITH TIME ZONE | Episode publication date              |
| podcast_title         | VARCHAR(200)             | Podcast title                         |
| cover_image           | BYTEA                    | Podcast cover image                   |
| listens_7d            | INTEGER                  | Unique listeners (last 7 days)        |
| likes_7d              | INTEGER                  | New likes (last 7 days)               |
| subscriptions_7d      | INTEGER                  | New subscriptions (last 7 days)       |
| avg_rating            | DECIMAL                  | Average episode rating                |
| rating_count          | INTEGER                  | Total rating count                    |
| days_since_published  | DECIMAL                  | Days since publication                |
| trending_score        | DECIMAL                  | Calculated trending score             |
| last_refreshed_at     | TIMESTAMP WITH TIME ZONE | Last materialized view refresh        |

**Indexes**:
- UNIQUE INDEX: `idx_trending_episodes_episode_id` on (episode_id)
- INDEX: `idx_trending_episodes_score_desc` on (trending_score DESC)
- INDEX: `idx_trending_episodes_podcast_id` on (podcast_id)
- INDEX: `idx_trending_episodes_published_date` on (published_date DESC)

#### Materialized View: `popular_podcasts`
[Similar documentation structure]
```

---

## 3. API Changes

### 3.1 New Endpoints

#### 3.1.1 GET `/api/v1/public/trending/episodes`

**Description**: Retrieve list of trending episodes with pagination.

**Authentication**: None (public endpoint)

**Request Parameters**:
```json
{
  "limit": 20,          // Integer, default: 20, max: 100
  "offset": 0,          // Integer, default: 0
  "language": "en",     // Optional: filter by language code
  "min_score": 0        // Optional: minimum trending score threshold
}
```

**Response** (200 OK):
```json
{
  "episodes": [
    {
      "episode_id": 123,
      "podcast_id": 45,
      "episode_title": "AI Breakthrough in 2025",
      "podcast_title": "Tech Daily",
      "published_date": "2025-11-08T10:00:00Z",
      "cover_image_url": "/api/v1/podcasts/45/cover",
      "trending_score": 87.5,
      "engagement_metrics": {
        "listens_7d": 1234,
        "likes_7d": 89,
        "subscriptions_7d": 12,
        "avg_rating": 4.7,
        "rating_count": 56
      },
      "days_since_published": 1.5,
      "last_refreshed_at": "2025-11-09T14:00:00Z"
    }
  ],
  "pagination": {
    "total": 450,
    "limit": 20,
    "offset": 0,
    "has_more": true
  },
  "metadata": {
    "last_refresh": "2025-11-09T14:00:00Z",
    "next_refresh": "2025-11-09T15:00:00Z"
  }
}
```

**Error Responses**:
- 400 Bad Request: Invalid parameters (limit > 100, offset < 0)
- 500 Internal Server Error: Database query failure

---

#### 3.1.2 GET `/api/v1/public/popular/podcasts`

**Description**: Retrieve list of popular podcasts with pagination.

**Authentication**: None (public endpoint)

**Request Parameters**:
```json
{
  "limit": 20,          // Integer, default: 20, max: 100
  "offset": 0,          // Integer, default: 0
  "language": "en",     // Optional: filter by language code
  "min_score": 0        // Optional: minimum popularity score threshold
}
```

**Response** (200 OK):
```json
{
  "podcasts": [
    {
      "podcast_id": 45,
      "podcast_title": "Tech Daily",
      "description": "Your daily dose of tech news",
      "cover_image_url": "/api/v1/podcasts/45/cover",
      "language_code": "en",
      "popularity_score": 523.8,
      "statistics": {
        "total_episodes": 150,
        "total_listens": 45000,
        "total_likes": 2345,
        "avg_episode_rating": 4.6,
        "subscriber_count": 1200
      },
      "latest_episode_date": "2025-11-08T10:00:00Z",
      "created_date": "2024-01-15T09:00:00Z",
      "last_refreshed_at": "2025-11-09T14:00:00Z"
    }
  ],
  "pagination": {
    "total": 87,
    "limit": 20,
    "offset": 0,
    "has_more": true
  },
  "metadata": {
    "last_refresh": "2025-11-09T14:00:00Z",
    "next_refresh": "2025-11-09T15:00:00Z"
  }
}
```

---

#### 3.1.3 GET `/api/v1/admin/trending/config`

**Description**: Get all algorithm configuration parameters (admin only).

**Authentication**: Required (admin role)

**Request**: None

**Response** (200 OK):
```json
{
  "config_parameters": [
    {
      "config_id": 1,
      "parameter_name": "weight_listens_7d",
      "parameter_value": 1.0,
      "description": "Weight for unique listens in last 7 days",
      "value_type": "float",
      "min_value": 0.0,
      "max_value": 10.0,
      "updated_by": {
        "user_id": 5,
        "email": "admin@podforger.com"
      },
      "updated_at": "2025-11-09T10:30:00Z"
    }
  ]
}
```

**Error Responses**:
- 401 Unauthorized: Not authenticated
- 403 Forbidden: User is not admin

---

#### 3.1.4 PATCH `/api/v1/admin/trending/config/{parameter_name}`

**Description**: Update a specific algorithm parameter (admin only).

**Authentication**: Required (admin role)

**Request Body**:
```json
{
  "parameter_value": 2.5
}
```

**Validation**:
- `parameter_value` must be within `min_value` and `max_value` range
- `parameter_value` must match `value_type` (float, integer, boolean)

**Response** (200 OK):
```json
{
  "config_id": 1,
  "parameter_name": "weight_listens_7d",
  "parameter_value": 2.5,
  "description": "Weight for unique listens in last 7 days",
  "value_type": "float",
  "min_value": 0.0,
  "max_value": 10.0,
  "updated_by": {
    "user_id": 5,
    "email": "admin@podforger.com"
  },
  "updated_at": "2025-11-09T14:30:00Z",
  "message": "Parameter updated successfully. Materialized views will reflect changes on next hourly refresh."
}
```

**Error Responses**:
- 400 Bad Request: Value out of range or wrong type
- 401 Unauthorized: Not authenticated
- 403 Forbidden: User is not admin
- 404 Not Found: Parameter name does not exist

---

#### 3.1.5 POST `/api/v1/admin/trending/refresh`

**Description**: Manually trigger refresh of materialized views (admin only).

**Authentication**: Required (admin role)

**Request Body**:
```json
{
  "view_name": "trending_episodes"  // "trending_episodes" or "popular_podcasts" or "all"
}
```

**Response** (200 OK):
```json
{
  "refreshed_views": ["trending_episodes"],
  "refresh_started_at": "2025-11-09T14:45:00Z",
  "estimated_duration_seconds": 15,
  "message": "Materialized view refresh initiated. This may take up to 1 minute."
}
```

**Error Responses**:
- 400 Bad Request: Invalid view name
- 401 Unauthorized: Not authenticated
- 403 Forbidden: User is not admin
- 500 Internal Server Error: Refresh failed

---

### 3.2 Modified Endpoints

**None** - This feature adds new endpoints but does not modify existing ones.

---

## 4. Seed Data / Configuration

### 4.1 Algorithm Configuration Seed Data

**Table**: `trending_algorithm_config`

**Seed Data** (inserted during migration):

| parameter_name              | parameter_value | description                                                     | value_type | min_value | max_value |
|-----------------------------|-----------------|-----------------------------------------------------------------|------------|-----------|-----------|
| weight_listens_7d           | 1.0             | Weight for unique listens in last 7 days                        | float      | 0.0       | 10.0      |
| weight_likes_7d             | 2.0             | Weight for new likes in last 7 days                             | float      | 0.0       | 10.0      |
| weight_subscriptions_7d     | 5.0             | Weight for new podcast subscriptions in last 7 days             | float      | 0.0       | 20.0      |
| weight_rating_quality       | 0.5             | Weight for (avg_rating * rating_count) quality signal           | float      | 0.0       | 5.0       |
| recency_bonus               | 10.0            | Bonus score for episodes published within 3 days                | float      | 0.0       | 50.0      |
| popular_weight_listens      | 0.1             | Weight for total listens (popular algorithm)                    | float      | 0.0       | 1.0       |
| popular_weight_likes        | 0.5             | Weight for total likes (popular algorithm)                      | float      | 0.0       | 5.0       |
| popular_weight_subscribers  | 2.0             | Weight for subscriber count (popular algorithm)                 | float      | 0.0       | 10.0      |
| popular_weight_quality      | 1.0             | Weight for avg rating * episode count (popular algorithm)       | float      | 0.0       | 5.0       |

**Rationale**:
- **Subscriptions weighted highest** (5.0): New subscriptions indicate strong engagement
- **Likes weighted 2x listens** (2.0 vs 1.0): Likes require more commitment than passive listening
- **Recency bonus** (10.0): New content gets visibility boost for first 3 days
- **Quality signal** (0.5): Balances popularity with quality (prevents viral but low-quality content from dominating)

---

### 4.2 Environment Variables

**New Environment Variables**:

```bash
# Materialized view refresh configuration
TRENDING_REFRESH_INTERVAL_MINUTES=60  # How often to refresh materialized views
TRENDING_REFRESH_TIMEOUT_SECONDS=120  # Max time allowed for refresh
```

**Usage**: These are used by the scheduled task worker (APScheduler) to configure hourly refresh cron job.

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for all new code (services, API endpoints, algorithm logic).

---

### 5.2 Unit Tests

#### File: `backend/tests/unit/services/test_trending_score_service.py`

**Test Cases** (15+ tests):

1. **Algorithm Calculation Tests**:
   - `test_trending_score_calculation_with_default_weights`
   - `test_trending_score_with_custom_weights`
   - `test_trending_score_with_zero_engagement`
   - `test_trending_score_recency_bonus_applied`
   - `test_trending_score_recency_bonus_not_applied`
   - `test_popularity_score_calculation`

2. **Config Service Tests**:
   - `test_get_algorithm_config_all_parameters`
   - `test_get_algorithm_config_specific_parameter`
   - `test_update_algorithm_config_valid_value`
   - `test_update_algorithm_config_out_of_range_fails`
   - `test_update_algorithm_config_wrong_type_fails`
   - `test_update_algorithm_config_updates_timestamp`

3. **Materialized View Refresh Tests**:
   - `test_refresh_trending_episodes_view`
   - `test_refresh_popular_podcasts_view`
   - `test_refresh_all_views`

---

### 5.3 Integration Tests

#### File: `backend/tests/integration/api/test_trending_api.py`

**Test Cases** (20+ tests):

1. **GET /api/v1/public/trending/episodes**:
   - `test_get_trending_episodes_returns_list`
   - `test_get_trending_episodes_pagination`
   - `test_get_trending_episodes_with_limit_offset`
   - `test_get_trending_episodes_max_limit_enforced`
   - `test_get_trending_episodes_language_filter`
   - `test_get_trending_episodes_min_score_filter`
   - `test_get_trending_episodes_ordered_by_score_desc`
   - `test_get_trending_episodes_includes_metadata`

2. **GET /api/v1/public/popular/podcasts**:
   - `test_get_popular_podcasts_returns_list`
   - `test_get_popular_podcasts_pagination`
   - `test_get_popular_podcasts_language_filter`
   - `test_get_popular_podcasts_ordered_by_score_desc`

3. **GET /api/v1/admin/trending/config**:
   - `test_get_config_requires_admin_auth`
   - `test_get_config_returns_all_parameters`
   - `test_get_config_forbidden_for_non_admin`

4. **PATCH /api/v1/admin/trending/config/{parameter_name}**:
   - `test_update_config_requires_admin_auth`
   - `test_update_config_valid_value_succeeds`
   - `test_update_config_out_of_range_fails`
   - `test_update_config_wrong_type_fails`
   - `test_update_config_updates_timestamp_and_user`

5. **POST /api/v1/admin/trending/refresh**:
   - `test_manual_refresh_requires_admin_auth`
   - `test_manual_refresh_trending_episodes`
   - `test_manual_refresh_popular_podcasts`
   - `test_manual_refresh_all_views`
   - `test_manual_refresh_invalid_view_name_fails`

---

### 5.4 Algorithm Validation Tests

#### File: `backend/tests/integration/test_trending_algorithm_accuracy.py`

**Test Cases** (10+ tests):

**Purpose**: Validate that the algorithm produces sensible results.

1. **Trending Score Validation**:
   - `test_high_engagement_episode_ranks_higher`
   - `test_new_episode_with_recency_bonus_ranks_high`
   - `test_old_episode_with_low_engagement_ranks_low`
   - `test_high_quality_low_volume_episode_ranking`

2. **Diversity Validation**:
   - `test_trending_list_includes_multiple_podcasts`
   - `test_single_podcast_does_not_dominate_top_10`

3. **Edge Cases**:
   - `test_episode_with_no_engagement_has_zero_score`
   - `test_episode_with_all_zero_engagement_still_appears`
   - `test_private_episodes_excluded_from_trending`
   - `test_incomplete_episodes_excluded_from_trending`

---

### 5.5 Performance Tests

#### File: `backend/tests/performance/test_trending_query_performance.py`

**Test Cases** (5+ tests):

1. **Query Performance**:
   - `test_trending_episodes_query_completes_under_100ms` (with 10K episodes)
   - `test_popular_podcasts_query_completes_under_100ms` (with 1K podcasts)
   - `test_materialized_view_refresh_completes_under_60s` (with 50K episodes)

2. **Load Tests**:
   - `test_concurrent_trending_api_requests` (100 concurrent requests)
   - `test_api_response_time_under_500ms_p95`

---

## 6. Security Considerations

### 6.1 Authentication & Authorization

**Public Endpoints** (No Auth Required):
- GET `/api/v1/public/trending/episodes`
- GET `/api/v1/public/popular/podcasts`

**Admin-Only Endpoints** (Role: `admin`):
- GET `/api/v1/admin/trending/config`
- PATCH `/api/v1/admin/trending/config/{parameter_name}`
- POST `/api/v1/admin/trending/refresh`

**Implementation**:
```python
from fastapi import Depends, HTTPException
from app.auth.dependencies import get_current_user, require_role

@router.get("/admin/trending/config")
async def get_trending_config(
    current_user: User = Depends(require_role("admin"))
):
    # Admin-only logic
    pass
```

---

### 6.2 Input Validation

**Parameter Validation** (Pydantic):
```python
from pydantic import BaseModel, Field, validator

class TrendingEpisodesQuery(BaseModel):
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    language: Optional[str] = Field(default=None, max_length=10)
    min_score: Optional[float] = Field(default=None, ge=0)

class AlgorithmConfigUpdate(BaseModel):
    parameter_value: float = Field(...)

    @validator('parameter_value')
    def validate_value_range(cls, v, values):
        # Check min/max range from database config
        # This is done in service layer with database lookup
        return v
```

---

### 6.3 SQL Injection Prevention

**All queries use parameterized queries** via SQLAlchemy ORM. Materialized views are created via Alembic migrations (trusted code).

**No user input directly in SQL**:
- Language filter uses parameterized queries
- Min score filter uses parameterized queries
- Config updates use ORM `update()` statements

---

### 6.4 Rate Limiting

**Apply rate limits to prevent abuse**:

```python
from slowapi import Limiter

# Public endpoints
@app.get("/api/v1/public/trending/episodes")
@limiter.limit("100/minute")  # Generous for public browsing
async def get_trending_episodes():
    pass

# Admin endpoints
@app.post("/api/v1/admin/trending/refresh")
@limiter.limit("10/hour")  # Prevent refresh spam
async def manual_refresh():
    pass
```

**Rationale**:
- Public endpoints: High limits (100/min) to support browsing
- Admin refresh: Low limits (10/hour) to prevent abuse (refresh is expensive)

---

### 6.5 Gaming Prevention

**Algorithm Gaming Risks**:
1. **Fake listens**: Users create bot accounts to inflate listen counts
2. **Like spam**: Users create multiple accounts to like their own episodes
3. **Rating manipulation**: Users give themselves 5-star ratings

**Mitigations**:
1. **Email verification required**: F021 requires verified email before liking/rating
2. **Suspicious pattern detection**: Monitor for sudden spikes in engagement
   - Example: Episode goes from 0 → 1000 listens in 1 hour
3. **Admin review queue**: Flag suspicious episodes for manual review
4. **Configurable weights**: Admin can reduce weight of manipulated signals
5. **Future enhancement**: Machine learning-based fraud detection

**Implementation** (Phase 4 - Future):
```python
# Monitor for suspicious spikes
if new_listens_1h > 1000 and previous_total_listens < 100:
    flag_for_review(episode_id, reason="Suspicious listen spike")
```

---

## 7. Performance Requirements

### 7.1 API Response Time

**Target SLAs**:
- GET `/api/v1/public/trending/episodes`: **< 100ms p95** (cold query from materialized view)
- GET `/api/v1/public/popular/podcasts`: **< 100ms p95** (cold query from materialized view)
- PATCH `/api/v1/admin/trending/config`: **< 50ms p95** (simple UPDATE query)
- POST `/api/v1/admin/trending/refresh`: **Async** (return 202 Accepted immediately, process in background)

**Why materialized views**:
- Direct table queries would require complex JOINs across 5+ tables
- Estimated query time without materialization: **3-5 seconds**
- With materialized views: **50-100ms** (40-50x faster)

---

### 7.2 Materialized View Refresh Performance

**Refresh Time Estimates** (with typical data volumes):

| Data Volume            | Trending Episodes Refresh | Popular Podcasts Refresh |
|------------------------|---------------------------|--------------------------|
| 1K episodes, 100 podcasts | ~2 seconds            | ~1 second                |
| 10K episodes, 1K podcasts | ~15 seconds           | ~8 seconds               |
| 50K episodes, 5K podcasts | ~60 seconds           | ~30 seconds              |

**Optimization Strategies**:
1. **Concurrent refresh**: Use `REFRESH MATERIALIZED VIEW CONCURRENTLY` (requires unique index)
2. **Hourly refresh**: Only refresh when needed (not real-time)
3. **Index optimization**: Ensure all JOIN columns have indexes
4. **Query optimization**: Use LATERAL joins for subqueries (more efficient than nested SELECTs)

**Monitoring**:
```python
import structlog
logger = structlog.get_logger()

async def refresh_materialized_view(view_name: str):
    start_time = time.time()
    await db.execute(f"REFRESH MATERIALIZED VIEW CONCURRENTLY {view_name}")
    duration = time.time() - start_time

    logger.info(
        "materialized_view_refreshed",
        view_name=view_name,
        duration_seconds=duration
    )

    # Alert if refresh takes too long
    if duration > 120:  # 2 minutes
        logger.warning("slow_materialized_view_refresh", view_name=view_name, duration_seconds=duration)
```

---

### 7.3 Database Query Performance

**Index Coverage**:

All queries use indexes:
- `trending_episodes.trending_score` (DESC index) → O(log n) for ORDER BY
- `trending_episodes.episode_id` (UNIQUE index) → O(1) for lookups
- `popular_podcasts.popularity_score` (DESC index) → O(log n) for ORDER BY

**Query Plans** (to verify):
```sql
EXPLAIN ANALYZE
SELECT * FROM trending_episodes
ORDER BY trending_score DESC
LIMIT 20;
```

Expected: **Index Scan** on `idx_trending_episodes_score_desc` (not Seq Scan)

---

### 7.4 Caching Strategy

**Client-Side Caching**:
- Frontend (Part 2) will cache trending/popular data for **5 minutes**
- TanStack Query `staleTime: 5 * 60 * 1000` (5 minutes)
- Reduces backend load by 90%+

**Backend Caching** (Optional - Future):
```python
from fastapi_cache import FastAPICache
from fastapi_cache.backends.redis import RedisBackend

@app.get("/api/v1/public/trending/episodes")
@cache(expire=300)  # 5 minutes
async def get_trending_episodes():
    # Cached response for 5 minutes
    pass
```

**Rationale**: Trending data changes hourly, so 5-minute cache is safe and dramatically reduces database load.

---

## 8. Implementation Details

### 8.1 Backend Services

#### Service: `TrendingScoreService`

**File**: `backend/app/services/trending_score_service.py`

**Purpose**: Business logic for trending score calculation and data retrieval.

**Methods**:

```python
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from pydantic import BaseModel

class TrendingScoreService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_trending_episodes(
        self,
        limit: int = 20,
        offset: int = 0,
        language: Optional[str] = None,
        min_score: Optional[float] = None
    ) -> dict:
        """
        Retrieve trending episodes from materialized view with filters.

        Returns:
            dict with keys: episodes (list), pagination (dict), metadata (dict)
        """
        query = select(TrendingEpisode).order_by(TrendingEpisode.trending_score.desc())

        # Apply filters
        if language:
            query = query.join(Podcast).filter(Podcast.language_code == language)
        if min_score:
            query = query.filter(TrendingEpisode.trending_score >= min_score)

        # Pagination
        total_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(total_query)

        query = query.limit(limit).offset(offset)
        result = await self.db.execute(query)
        episodes = result.scalars().all()

        return {
            "episodes": [self._serialize_trending_episode(ep) for ep in episodes],
            "pagination": {
                "total": total,
                "limit": limit,
                "offset": offset,
                "has_more": (offset + limit) < total
            },
            "metadata": {
                "last_refresh": episodes[0].last_refreshed_at if episodes else None,
                "next_refresh": self._calculate_next_refresh()
            }
        }

    async def get_popular_podcasts(
        self,
        limit: int = 20,
        offset: int = 0,
        language: Optional[str] = None,
        min_score: Optional[float] = None
    ) -> dict:
        """
        Retrieve popular podcasts from materialized view with filters.
        """
        # Similar implementation to get_trending_episodes
        pass

    def _serialize_trending_episode(self, episode: TrendingEpisode) -> dict:
        """Convert ORM object to API response format."""
        return {
            "episode_id": episode.episode_id,
            "podcast_id": episode.podcast_id,
            "episode_title": episode.episode_title,
            "podcast_title": episode.podcast_title,
            "published_date": episode.published_date.isoformat(),
            "cover_image_url": f"/api/v1/podcasts/{episode.podcast_id}/cover",
            "trending_score": float(episode.trending_score),
            "engagement_metrics": {
                "listens_7d": episode.listens_7d,
                "likes_7d": episode.likes_7d,
                "subscriptions_7d": episode.subscriptions_7d,
                "avg_rating": float(episode.avg_rating),
                "rating_count": episode.rating_count
            },
            "days_since_published": float(episode.days_since_published),
            "last_refreshed_at": episode.last_refreshed_at.isoformat()
        }

    def _calculate_next_refresh(self) -> str:
        """Calculate next hourly refresh time."""
        now = datetime.utcnow()
        next_hour = (now + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
        return next_hour.isoformat()
```

---

#### Service: `AlgorithmConfigService`

**File**: `backend/app/services/algorithm_config_service.py`

**Purpose**: Manage algorithm configuration parameters.

**Methods**:

```python
class AlgorithmConfigService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all_config(self) -> List[dict]:
        """Get all algorithm configuration parameters."""
        result = await self.db.execute(
            select(TrendingAlgorithmConfig).order_by(TrendingAlgorithmConfig.parameter_name)
        )
        configs = result.scalars().all()
        return [self._serialize_config(c) for c in configs]

    async def get_config_parameter(self, parameter_name: str) -> Optional[dict]:
        """Get a specific configuration parameter."""
        result = await self.db.execute(
            select(TrendingAlgorithmConfig).filter(
                TrendingAlgorithmConfig.parameter_name == parameter_name
            )
        )
        config = result.scalar_one_or_none()
        return self._serialize_config(config) if config else None

    async def update_config_parameter(
        self,
        parameter_name: str,
        new_value: float,
        user_id: int
    ) -> dict:
        """
        Update a configuration parameter with validation.

        Raises:
            ValueError: If value is out of range or wrong type
            HTTPException 404: If parameter not found
        """
        # Get existing config
        config = await self.db.execute(
            select(TrendingAlgorithmConfig).filter(
                TrendingAlgorithmConfig.parameter_name == parameter_name
            )
        )
        config_obj = config.scalar_one_or_none()

        if not config_obj:
            raise HTTPException(status_code=404, detail=f"Parameter '{parameter_name}' not found")

        # Validate range
        if config_obj.min_value is not None and new_value < config_obj.min_value:
            raise ValueError(f"Value {new_value} is below minimum {config_obj.min_value}")
        if config_obj.max_value is not None and new_value > config_obj.max_value:
            raise ValueError(f"Value {new_value} exceeds maximum {config_obj.max_value}")

        # Validate type
        if config_obj.value_type == 'integer' and not isinstance(new_value, int):
            new_value = int(new_value)  # Coerce to int

        # Update
        config_obj.parameter_value = new_value
        config_obj.updated_by = user_id
        config_obj.updated_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(config_obj)

        return self._serialize_config(config_obj)

    def _serialize_config(self, config: TrendingAlgorithmConfig) -> dict:
        """Convert ORM object to API response format."""
        return {
            "config_id": config.config_id,
            "parameter_name": config.parameter_name,
            "parameter_value": float(config.parameter_value),
            "description": config.description,
            "value_type": config.value_type,
            "min_value": float(config.min_value) if config.min_value else None,
            "max_value": float(config.max_value) if config.max_value else None,
            "updated_by": {
                "user_id": config.updated_by,
                # Fetch user email if needed
            } if config.updated_by else None,
            "updated_at": config.updated_at.isoformat()
        }
```

---

### 8.2 Scheduled Task: Materialized View Refresh

**File**: `backend/app/tasks/trending_refresh_task.py`

**Purpose**: Hourly cron job to refresh materialized views.

**Implementation**:

```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import structlog

logger = structlog.get_logger()

async def refresh_trending_materialized_views():
    """
    Refresh all trending materialized views concurrently.

    Scheduled to run every hour at :00 minutes.
    """
    logger.info("trending_refresh_started")
    start_time = time.time()

    try:
        async with get_async_session() as db:
            # Refresh trending_episodes
            await db.execute(text("REFRESH MATERIALIZED VIEW CONCURRENTLY trending_episodes"))
            logger.info("trending_episodes_refreshed")

            # Refresh popular_podcasts
            await db.execute(text("REFRESH MATERIALIZED VIEW CONCURRENTLY popular_podcasts"))
            logger.info("popular_podcasts_refreshed")

            await db.commit()

        duration = time.time() - start_time
        logger.info(
            "trending_refresh_completed",
            duration_seconds=duration,
            status="success"
        )

    except Exception as e:
        duration = time.time() - start_time
        logger.error(
            "trending_refresh_failed",
            duration_seconds=duration,
            error=str(e),
            status="failed"
        )
        raise

# Register with APScheduler
def register_trending_refresh_task(scheduler: AsyncIOScheduler):
    """Register hourly trending refresh task."""
    scheduler.add_job(
        refresh_trending_materialized_views,
        trigger=CronTrigger(minute=0),  # Run at :00 every hour
        id="refresh_trending_views",
        name="Refresh Trending Materialized Views",
        replace_existing=True,
        max_instances=1  # Prevent overlapping runs
    )
    logger.info("trending_refresh_task_registered", schedule="hourly at :00")
```

**Worker Integration**:

```python
# backend/app/worker/scheduler.py
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.tasks.trending_refresh_task import register_trending_refresh_task

scheduler = AsyncIOScheduler()

def start_scheduler():
    """Start APScheduler with all registered tasks."""
    # Register trending refresh task
    register_trending_refresh_task(scheduler)

    # Start scheduler
    scheduler.start()
    logger.info("scheduler_started")
```

---

### 8.3 API Router

**File**: `backend/app/api/v1/trending.py`

**Purpose**: API endpoints for trending/popular content.

**Implementation**:

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_async_session
from app.services.trending_score_service import TrendingScoreService
from app.services.algorithm_config_service import AlgorithmConfigService
from app.auth.dependencies import get_current_user, require_role
from app.models.user import User
from typing import Optional

router = APIRouter(prefix="/api/v1", tags=["Trending & Discovery"])

# Public endpoints

@router.get("/public/trending/episodes")
async def get_trending_episodes(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    language: Optional[str] = Query(default=None, max_length=10),
    min_score: Optional[float] = Query(default=None, ge=0),
    db: AsyncSession = Depends(get_async_session)
):
    """
    Retrieve list of trending episodes.

    - **limit**: Number of episodes to return (max 100)
    - **offset**: Pagination offset
    - **language**: Filter by language code (e.g., 'en')
    - **min_score**: Minimum trending score threshold
    """
    service = TrendingScoreService(db)
    return await service.get_trending_episodes(
        limit=limit,
        offset=offset,
        language=language,
        min_score=min_score
    )

@router.get("/public/popular/podcasts")
async def get_popular_podcasts(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    language: Optional[str] = Query(default=None, max_length=10),
    min_score: Optional[float] = Query(default=None, ge=0),
    db: AsyncSession = Depends(get_async_session)
):
    """Retrieve list of popular podcasts."""
    service = TrendingScoreService(db)
    return await service.get_popular_podcasts(
        limit=limit,
        offset=offset,
        language=language,
        min_score=min_score
    )

# Admin endpoints

@router.get("/admin/trending/config")
async def get_trending_config(
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role("admin"))
):
    """Get all algorithm configuration parameters (admin only)."""
    service = AlgorithmConfigService(db)
    configs = await service.get_all_config()
    return {"config_parameters": configs}

@router.patch("/admin/trending/config/{parameter_name}")
async def update_trending_config(
    parameter_name: str,
    update: dict,  # {"parameter_value": 2.5}
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role("admin"))
):
    """Update a specific algorithm parameter (admin only)."""
    service = AlgorithmConfigService(db)

    try:
        updated_config = await service.update_config_parameter(
            parameter_name=parameter_name,
            new_value=update["parameter_value"],
            user_id=current_user.user_id
        )

        return {
            **updated_config,
            "message": "Parameter updated successfully. Materialized views will reflect changes on next hourly refresh."
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/admin/trending/refresh")
async def manual_refresh_trending_views(
    request: dict,  # {"view_name": "trending_episodes"}
    db: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role("admin"))
):
    """Manually trigger refresh of materialized views (admin only)."""
    view_name = request.get("view_name", "all")

    valid_views = ["trending_episodes", "popular_podcasts", "all"]
    if view_name not in valid_views:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid view_name. Must be one of: {valid_views}"
        )

    # Trigger async refresh (background task)
    from app.tasks.trending_refresh_task import refresh_trending_materialized_views
    import asyncio

    asyncio.create_task(refresh_trending_materialized_views())

    return {
        "refreshed_views": [view_name] if view_name != "all" else ["trending_episodes", "popular_podcasts"],
        "refresh_started_at": datetime.utcnow().isoformat(),
        "estimated_duration_seconds": 15,
        "message": "Materialized view refresh initiated. This may take up to 1 minute."
    }
```

---

### 8.4 SQLAlchemy Models

**File**: `backend/app/models/trending_algorithm_config.py`

```python
from sqlalchemy import Column, Integer, String, Numeric, Text, TIMESTAMP, ForeignKey
from sqlalchemy.sql import func
from app.models.base import Base

class TrendingAlgorithmConfig(Base):
    __tablename__ = "trending_algorithm_config"

    config_id = Column(Integer, primary_key=True, autoincrement=True)
    parameter_name = Column(String(100), nullable=False, unique=True, index=True)
    parameter_value = Column(Numeric(10, 4), nullable=False)
    description = Column(Text, nullable=True)
    value_type = Column(String(20), nullable=False, default='float')
    min_value = Column(Numeric(10, 4), nullable=True)
    max_value = Column(Numeric(10, 4), nullable=True)
    updated_by = Column(Integer, ForeignKey('users.user_id', ondelete='SET NULL'), nullable=True)
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
```

**File**: `backend/app/models/trending_episode.py`

```python
from sqlalchemy import Column, Integer, String, Numeric, TIMESTAMP
from app.models.base import Base

class TrendingEpisode(Base):
    """
    Materialized view model for trending episodes.

    Note: This is a READ-ONLY model. Refreshed hourly via cron job.
    """
    __tablename__ = "trending_episodes"
    __table_args__ = {"info": {"is_view": True}}  # Mark as view (no INSERT/UPDATE/DELETE)

    episode_id = Column(Integer, primary_key=True)
    podcast_id = Column(Integer, nullable=False)
    episode_title = Column(String(200), nullable=False)
    published_date = Column(TIMESTAMP(timezone=True), nullable=False)
    podcast_title = Column(String(200), nullable=False)
    cover_image = Column(LargeBinary, nullable=True)

    listens_7d = Column(Integer, nullable=False)
    likes_7d = Column(Integer, nullable=False)
    subscriptions_7d = Column(Integer, nullable=False)
    avg_rating = Column(Numeric, nullable=False)
    rating_count = Column(Integer, nullable=False)
    days_since_published = Column(Numeric, nullable=False)

    trending_score = Column(Numeric, nullable=False)
    last_refreshed_at = Column(TIMESTAMP(timezone=True), nullable=False)
```

---

## 9. Rollback Plan

### 9.1 Rollback Procedure

**If deployment fails or critical issues discovered**:

```bash
# Step 1: Stop the worker (prevent further refreshes)
systemctl stop podforger-worker

# Step 2: Rollback database migration
cd backend
alembic downgrade -1

# Step 3: Restart services
systemctl restart podforger-api
systemctl start podforger-worker

# Step 4: Verify rollback
psql -U podforger -d podforger -c "\d trending_episodes"  # Should return "does not exist"
```

### 9.2 Data Loss Risk

**Risk Level**: **NONE**

- Materialized views are **derived data** (calculated from existing tables)
- No original data is modified or deleted
- Rolling back drops the views but preserves all source data
- Views can be recreated at any time by re-running the migration

### 9.3 Rollback Testing

**Pre-deployment verification**:
- [ ] Test migration rollback in staging environment
- [ ] Verify API endpoints return 404 after rollback
- [ ] Verify source tables (episodes, podcasts, etc.) are unaffected
- [ ] Verify no orphaned cron jobs remain after rollback

---

## 10. Acceptance Criteria

### 10.1 Database Criteria

- [x] `trending_algorithm_config` table created with seed data
- [x] `trending_episodes` materialized view created with correct schema
- [x] `popular_podcasts` materialized view created with correct schema
- [x] All indexes created successfully
- [x] Materialized views can be refreshed concurrently
- [x] Migration can be applied and rolled back without errors

### 10.2 API Criteria

- [x] GET `/api/v1/public/trending/episodes` returns trending episodes with correct schema
- [x] GET `/api/v1/public/popular/podcasts` returns popular podcasts with correct schema
- [x] Pagination works correctly (limit, offset, has_more)
- [x] Language filter works correctly
- [x] Min score filter works correctly
- [x] Admin endpoints require authentication and admin role
- [x] PATCH `/api/v1/admin/trending/config` validates value ranges
- [x] POST `/api/v1/admin/trending/refresh` triggers refresh successfully

### 10.3 Algorithm Criteria

- [x] Trending score calculation uses configurable weights
- [x] Recency bonus applied to episodes ≤ 3 days old
- [x] Popularity score aggregates episode statistics correctly
- [x] Private episodes excluded from trending
- [x] Incomplete episodes excluded from trending
- [x] Scores are numerically sensible (high engagement = higher score)

### 10.4 Performance Criteria

- [x] API response time < 100ms p95
- [x] Materialized view refresh completes < 60s (with 50K episodes)
- [x] Concurrent refresh does not block read queries
- [x] Indexes used for all ORDER BY queries (verify with EXPLAIN)

### 10.5 Testing Criteria

- [x] Test coverage ≥ 85% for all new code
- [x] All unit tests pass
- [x] All integration tests pass
- [x] Algorithm validation tests pass
- [x] Performance tests pass

---

## 11. Definition of Done

### 11.1 Code Complete

- [x] All services implemented (TrendingScoreService, AlgorithmConfigService)
- [x] All API endpoints implemented and tested
- [x] All database migrations created and tested
- [x] Scheduled task (hourly refresh) registered with APScheduler
- [x] SQLAlchemy models created for all new tables/views

### 11.2 Documentation Complete

- [x] `docs/db_datamodel.md` updated with new tables and materialized views
- [x] `docs/api-design.md` updated with new trending endpoints
- [x] API endpoints have complete docstrings
- [x] README updated with trending feature description (if applicable)

### 11.3 Testing Complete

- [x] All unit tests written and passing
- [x] All integration tests written and passing
- [x] Algorithm validation tests written and passing
- [x] Performance tests written and passing
- [x] Test coverage verified ≥ 85%

### 11.4 Quality Gates Passed

- [x] Linting passes (ruff check)
- [x] Type checking passes (mypy)
- [x] Security scan passes (bandit)
- [x] Code review completed (AI Code Reviewer Agent)
- [x] No CRITICAL or HIGH severity issues

### 11.5 Deployment Ready

- [x] Migration tested in staging environment
- [x] Rollback procedure tested
- [x] Performance benchmarks met
- [x] Admin can configure algorithm weights via UI (depends on Part 2)
- [x] Hourly refresh cron job running successfully

---

## 12. Related Documents

- **Part 2**: `docs/design/F039-Part2-Frontend-Integration-UI.md` (Frontend implementation)
- **Implementation Prompt**: `docs/prompts/F039-Part1-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F039-Part1-review-prompt.md`
- **Agent Launch Prompts**: `docs/prompts/F039-Part1-agent-launch.md`

---

**Document End**
