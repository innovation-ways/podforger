# DD-F026: Public Library Browsing Page - Database Design

**Status**: Draft
**Version**: 1.0
**Last Updated**: 2025-11-20
**Feature ID**: F026
**Module**: Database
**Related Docs**: `DD-F026-Overview.md`, `DD-F026-Backend.md`, `DD-F026-Frontend.md`

---

## 1. Overview

This document specifies the database schema usage for the Public Library Browsing Page feature. **F026 requires NO new tables or schema modifications** - it reuses the existing database schema established in previous features.

### Goals
- Document which existing tables are used for public library functionality
- Specify query patterns for efficient public episode listing
- Identify optimal indexes for performance
- Verify F025 migration status for `is_public` field on episodes

### Non-Goals
- No new tables to create
- No new columns to add
- No migrations to write (unless is_public field is missing)
- No schema modifications

---

## 2. Existing Schema Usage

### 2.1 Core Tables Used

#### Table: `episodes`
**Purpose**: Source of public episode data

**Fields Used**:
| Field                  | Type                     | Usage                                      |
|------------------------|--------------------------|------------------------------------------|
| episode_id             | INTEGER (PK)             | Primary key for episode identification   |
| podcast_id             | INTEGER (FK)             | Link to podcast metadata                 |
| episode_number         | INTEGER                  | Display episode numbering                |
| title                  | VARCHAR(200)             | Episode title for display                |
| description            | TEXT                     | Episode description (optional display)   |
| status                 | VARCHAR(20)              | **FILTER**: Must be 'completed'          |
| audio_file_path        | VARCHAR(500)             | Audio file URL for playback              |
| audio_duration_seconds | INTEGER                  | Display duration in UI                   |
| published_date         | TIMESTAMP WITH TIME ZONE | **SORT**: Recent episodes (DESC)         |
| is_active              | BOOLEAN                  | **FILTER**: Must be true (not deleted)   |

**Missing Field (F025 Verification Required)**:
- `is_public BOOLEAN` - **STATUS TBD**
  - Check if F025 migration added this field to episodes table
  - If missing: Need migration to add `is_public BOOLEAN DEFAULT false`
  - If exists: Use for filtering public episodes

**Query Pattern**:
```sql
SELECT
  e.episode_id,
  e.podcast_id,
  e.episode_number,
  e.title,
  e.description,
  e.audio_file_path,
  e.audio_duration_seconds,
  e.published_date
FROM episodes e
WHERE
  e.status = 'completed'
  AND e.is_active = true
  -- AND e.is_public = true (pending F025 verification)
ORDER BY e.published_date DESC
LIMIT 20 OFFSET 0;
```

---

#### Table: `podcasts`
**Purpose**: Podcast metadata for episode context

**Fields Used**:
| Field                   | Type         | Usage                              |
|-------------------------|--------------|------------------------------------|
| podcast_id              | INTEGER (PK) | Link from episodes                 |
| user_id                 | INTEGER (FK) | Creator identification             |
| title                   | VARCHAR(200) | Display podcast name in episode card |
| cover_image             | BYTEA        | Episode thumbnail (inherited)      |
| cover_image_content_type| VARCHAR(50)  | Image MIME type for rendering      |
| is_public               | BOOLEAN      | **NOTE**: Podcast-level visibility (F025) |
| is_active               | BOOLEAN      | Filter out inactive podcasts       |

**Query Join**:
```sql
SELECT
  e.*,
  p.title AS podcast_title,
  p.cover_image,
  p.cover_image_content_type,
  p.user_id
FROM episodes e
INNER JOIN podcasts p ON e.podcast_id = p.podcast_id
WHERE p.is_active = true;
```

---

#### Table: `podcast_content_areas` (Junction Table)
**Purpose**: Many-to-many relationship between podcasts and content areas

**Fields Used**:
| Field              | Type         | Usage                                   |
|--------------------|--------------|----------------------------------------|
| podcast_id         | INTEGER (FK) | Link to podcasts                       |
| content_area_id    | INTEGER (FK) | Link to content_areas                  |

**Query Join for Filtering**:
```sql
SELECT e.*, p.*, ca.name AS content_area_name
FROM episodes e
INNER JOIN podcasts p ON e.podcast_id = p.podcast_id
INNER JOIN podcast_content_areas pca ON p.podcast_id = pca.podcast_id
INNER JOIN content_areas ca ON pca.content_area_id = ca.content_area_id
WHERE ca.slug = 'technology';  -- Filter by content area
```

---

#### Table: `content_areas`
**Purpose**: Content area taxonomy for filtering

**Fields Used**:
| Field              | Type         | Usage                                   |
|--------------------|--------------|----------------------------------------|
| content_area_id    | INTEGER (PK) | Primary key                            |
| name               | VARCHAR(100) | Display name (e.g., "Technology")      |
| slug               | VARCHAR(50)  | URL-friendly identifier for filtering  |

**Query for Filter Options**:
```sql
-- Fetch all content areas for filter sidebar
SELECT
  ca.content_area_id,
  ca.name,
  ca.slug,
  COUNT(DISTINCT e.episode_id) AS episode_count
FROM content_areas ca
INNER JOIN podcast_content_areas pca ON ca.content_area_id = pca.content_area_id
INNER JOIN podcasts p ON pca.podcast_id = p.podcast_id
INNER JOIN episodes e ON p.podcast_id = e.podcast_id
WHERE
  e.status = 'completed'
  AND e.is_active = true
  -- AND e.is_public = true (pending verification)
GROUP BY ca.content_area_id, ca.name, ca.slug
ORDER BY ca.name ASC;
```

---

#### Table: `users`
**Purpose**: Creator information for attribution

**Fields Used**:
| Field       | Type         | Usage                                   |
|-------------|--------------|-----------------------------------------|
| user_id     | INTEGER (PK) | Link from podcasts.user_id              |
| first_name  | VARCHAR(50)  | Creator display name (part 1)           |
| last_name   | VARCHAR(50)  | Creator display name (part 2)           |
| email       | VARCHAR(255) | **NOT EXPOSED** (privacy)               |

**Query Join**:
```sql
SELECT
  e.*,
  p.*,
  u.first_name,
  u.last_name,
  CONCAT(u.first_name, ' ', u.last_name) AS creator_name
FROM episodes e
INNER JOIN podcasts p ON e.podcast_id = p.podcast_id
INNER JOIN users u ON p.user_id = u.user_id;
```

---

## 3. Complete Query Specification

### 3.1 Public Episodes List Query

**Endpoint**: `GET /api/v1/episodes/public`

**Query Parameters**:
- `content_area` (optional): Slug of content area to filter by
- `page` (default: 1): Page number for pagination
- `per_page` (default: 20, max: 50): Episodes per page

**SQL Query (SQLAlchemy Translation)**:

```sql
SELECT
  -- Episode fields
  e.episode_id,
  e.podcast_id,
  e.episode_number,
  e.title,
  e.description,
  e.audio_file_path,
  e.audio_duration_seconds,
  e.published_date,
  e.status,

  -- Podcast fields
  p.title AS podcast_title,
  p.cover_image,
  p.cover_image_content_type,

  -- Creator fields
  u.user_id AS creator_id,
  u.first_name AS creator_first_name,
  u.last_name AS creator_last_name,
  CONCAT(u.first_name, ' ', u.last_name) AS creator_name,

  -- Content areas (aggregated)
  ARRAY_AGG(ca.name) AS content_areas

FROM episodes e

-- Join podcast metadata
INNER JOIN podcasts p
  ON e.podcast_id = p.podcast_id

-- Join creator information
INNER JOIN users u
  ON p.user_id = u.user_id

-- Join content areas (for filtering and display)
LEFT JOIN podcast_content_areas pca
  ON p.podcast_id = pca.podcast_id
LEFT JOIN content_areas ca
  ON pca.content_area_id = ca.content_area_id

WHERE
  -- Episode filters
  e.status = 'completed'
  AND e.is_active = true
  -- AND e.is_public = true  -- Pending F025 verification

  -- Podcast filters
  AND p.is_active = true

  -- Content area filter (optional)
  AND (
    :content_area_filter IS NULL
    OR ca.slug = :content_area_filter
  )

GROUP BY
  e.episode_id,
  p.podcast_id,
  u.user_id

ORDER BY
  e.published_date DESC

LIMIT :per_page
OFFSET (:page - 1) * :per_page;
```

**Query Bindings**:
- `:content_area_filter` - Content area slug or NULL
- `:page` - Page number (1-based)
- `:per_page` - Results per page (20 default, 50 max)

---

### 3.2 Total Count Query (for Pagination)

```sql
SELECT COUNT(DISTINCT e.episode_id) AS total
FROM episodes e
INNER JOIN podcasts p ON e.podcast_id = p.podcast_id
LEFT JOIN podcast_content_areas pca ON p.podcast_id = pca.podcast_id
LEFT JOIN content_areas ca ON pca.content_area_id = ca.content_area_id
WHERE
  e.status = 'completed'
  AND e.is_active = true
  -- AND e.is_public = true
  AND p.is_active = true
  AND (:content_area_filter IS NULL OR ca.slug = :content_area_filter);
```

---

## 4. Index Optimization

### 4.1 Existing Indexes (Sufficient)

**episodes table**:
- ✅ `pk_episodes` - PRIMARY KEY (episode_id)
- ✅ `idx_episodes_is_active` - INDEX (is_active) - Filters inactive episodes efficiently
- ✅ `uq_podcast_episode_number` - UNIQUE (podcast_id, episode_number)

**podcasts table**:
- ✅ `pk_podcasts` - PRIMARY KEY (podcast_id)
- ✅ `idx_podcasts_user_id` - INDEX (user_id) - Joins to users efficiently
- ✅ `idx_podcasts_is_public` - INDEX (is_public) - (For podcast-level filtering)

**podcast_content_areas table**:
- ✅ `pk_podcast_content_areas` - PRIMARY KEY (podcast_id, content_area_id)
- ✅ Composite key serves as index for joins

**users table**:
- ✅ `pk_users` - PRIMARY KEY (user_id)

---

### 4.2 Recommended New Indexes (Optional, for Performance)

**If F025 adds is_public to episodes table**:

```sql
-- Composite index for public episode queries (sort + filter)
CREATE INDEX idx_episodes_public_library
ON episodes (is_public, published_date DESC, is_active)
WHERE is_public = true AND is_active = true;

-- Partial index for completed public episodes
CREATE INDEX idx_episodes_completed_public
ON episodes (published_date DESC)
WHERE status = 'completed' AND is_active = true;
-- AND is_public = true (if field exists)
```

**Rationale**:
- `idx_episodes_public_library`: Optimizes the main query pattern (filter by is_public=true, sort by published_date DESC)
- Partial index reduces index size (only includes relevant rows)
- DESC order on published_date supports ORDER BY clause directly

**Query Plan Impact**:
- Before: Index Scan on episodes (filter on is_active) → Sort → Limit
- After: Index Scan on idx_episodes_public_library → Limit (no sort needed)
- Expected speedup: 2-3x for public library queries

---

## 5. Migration Plan

### 5.1 F025 Verification Required

**Action**: Check if `episodes.is_public` field exists

**Method 1: Database Query**:
```sql
SELECT column_name, data_type, is_nullable, column_default
FROM information_schema.columns
WHERE table_name = 'episodes' AND column_name = 'is_public';
```

**Method 2: Alembic Migration Check**:
```bash
# Search for migration adding is_public to episodes
grep -r "is_public.*episode" backend/alembic/versions/
```

---

### 5.2 If is_public Field is Missing

**Migration File**: `backend/alembic/versions/2025_11_20_XXXX_f025_add_is_public_to_episodes.py`

```python
"""F025: Add is_public and published_at to episodes table

Revision ID: XXXX
Revises: <previous_revision>
Create Date: 2025-11-20
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import TIMESTAMP

# revision identifiers
revision = 'XXXX'
down_revision = '<previous_revision>'
branch_labels = None
depends_on = None


def upgrade():
    """Add is_public and published_at fields to episodes table."""

    # Add is_public column
    op.add_column(
        'episodes',
        sa.Column('is_public', sa.Boolean(), nullable=False, server_default='false')
    )

    # Add published_at column (NOTE: published_date already exists, using published_at for consistency with F025 docs)
    # Check if published_date should be renamed or if we need a separate published_at field
    op.add_column(
        'episodes',
        sa.Column('published_at', TIMESTAMP(timezone=True), nullable=True)
    )

    # Migrate existing published_date data to published_at
    # (If we decide to replace published_date with published_at)
    op.execute(
        """
        UPDATE episodes
        SET published_at = published_date
        WHERE published_date IS NOT NULL;
        """
    )

    # Create composite index for public library queries
    op.create_index(
        'idx_episodes_public_library',
        'episodes',
        ['is_public', sa.text('published_at DESC'), 'is_active'],
        postgresql_where=sa.text("is_public = true AND is_active = true")
    )


def downgrade():
    """Remove is_public and published_at fields from episodes table."""

    # Drop index
    op.drop_index('idx_episodes_public_library', table_name='episodes')

    # Drop columns
    op.drop_column('episodes', 'published_at')
    op.drop_column('episodes', 'is_public')
```

**Migration Execution**:
```bash
# Generate migration
alembic revision -m "F025: Add is_public to episodes table"

# Review generated migration
cat backend/alembic/versions/2025_11_20_XXXX_*.py

# Apply migration
alembic upgrade head

# Verify
psql -U podforger -d podforger -c "\d episodes"
```

---

### 5.3 If is_public Field Exists

**Action**: Document field usage, no migration needed

**Verify Field Configuration**:
```sql
SELECT
  column_name,
  data_type,
  is_nullable,
  column_default
FROM information_schema.columns
WHERE table_name = 'episodes'
  AND column_name IN ('is_public', 'published_at', 'published_date');
```

**Expected Result**:
| column_name    | data_type                   | is_nullable | column_default |
|----------------|-----------------------------|-------------|----------------|
| is_public      | boolean                     | NO          | false          |
| published_at   | timestamp with time zone    | YES         | NULL           |
| published_date | timestamp with time zone    | YES         | NULL           |

---

## 6. Data Integrity

### 6.1 Constraints

**Existing Constraints (No Changes)**:
- `pk_episodes` - PRIMARY KEY (episode_id)
- `uq_podcast_episode_number` - UNIQUE (podcast_id, episode_number)
- `ck_episodes_ck_episode_status` - CHECK (status IN (...))
- `fk_episodes_podcast_id` - FOREIGN KEY (podcast_id) REFERENCES podcasts(podcast_id)

**No New Constraints Required**: F026 uses existing constraints

---

### 6.2 Data Validation

**Query-Level Validation**:
```python
# Ensure only completed, active, public episodes are returned
def validate_episode_for_library(episode):
    assert episode.status == 'completed', "Only completed episodes allowed"
    assert episode.is_active == true, "Only active episodes allowed"
    # assert episode.is_public == true, "Only public episodes allowed" (pending F025)
    assert episode.podcast.is_active == true, "Podcast must be active"
```

---

## 7. Performance Considerations

### 7.1 Query Optimization

**Expected Query Performance**:
- **Target**: <100ms for 20 episodes with all joins
- **Current Bottleneck**: published_date sorting without index
- **Solution**: Add composite index (see Section 4.2)

**N+1 Query Prevention**:
```python
# SQLAlchemy: Use joinedload() to fetch related data in single query
from sqlalchemy.orm import joinedload

query = (
    select(Episode)
    .where(Episode.status == 'completed', Episode.is_active == True)
    .options(
        joinedload(Episode.podcast)
        .joinedload(Podcast.user),
        joinedload(Episode.podcast)
        .joinedload(Podcast.content_areas)
    )
    .order_by(Episode.published_date.desc())
    .limit(per_page)
    .offset((page - 1) * per_page)
)
```

---

### 7.2 Caching Strategy (Future)

**Cache Key Pattern**:
```
public_library:page={page}:per_page={per_page}:content_area={slug}
```

**Cache TTL**: 5 minutes (balance freshness vs performance)

**Cache Invalidation**:
- When new episode is published
- When episode is unpublished
- When podcast content_areas change

**Implementation** (Deferred to Future):
- Redis for caching episode lists
- Cache warming on publish action
- Stale-while-revalidate pattern

---

## 8. Rollback Plan

### 8.1 Migration Rollback (If Needed)

**If F025 Migration Was Applied**:
```bash
# Rollback one migration
alembic downgrade -1

# Verify rollback
psql -U podforger -d podforger -c "\d episodes"
```

**Data Loss Warning**:
- Rolling back drops `is_public` and `published_at` columns
- **Data Loss**: All publishing metadata lost
- **Mitigation**: Export publishing data before rollback
  ```sql
  SELECT episode_id, is_public, published_at
  INTO TABLE episodes_publishing_backup
  FROM episodes
  WHERE is_public = true;
  ```

---

### 8.2 Query Rollback (No Schema Changes)

**If F026 Backend Changes Only**:
- No database rollback needed
- Remove new endpoint, revert frontend
- No data loss risk

---

## 9. Monitoring & Observability

### 9.1 Query Performance Monitoring

**Metrics to Track**:
- Average query execution time (target: <100ms)
- 95th percentile query time (target: <200ms)
- Query count per minute (monitor traffic)
- Slow query log (queries >500ms)

**PostgreSQL Query Stats**:
```sql
-- Enable pg_stat_statements extension
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

-- Monitor public library queries
SELECT
  calls,
  mean_exec_time,
  max_exec_time,
  query
FROM pg_stat_statements
WHERE query LIKE '%episodes%public%'
ORDER BY mean_exec_time DESC
LIMIT 10;
```

---

### 9.2 Data Quality Monitoring

**Alerts**:
- Zero public episodes returned (potential query bug)
- Spike in query errors (>1% error rate)
- Slow queries (>500ms)

**Health Check Query**:
```sql
SELECT
  COUNT(*) AS total_public_episodes,
  COUNT(DISTINCT podcast_id) AS unique_podcasts,
  AVG(audio_duration_seconds) AS avg_duration
FROM episodes
WHERE status = 'completed'
  AND is_active = true;
  -- AND is_public = true (pending F025);
```

---

## 10. Documentation Updates

### 10.1 Update db_datamodel.md

**When F025 Migration Runs**:
```markdown
#### Table: `episodes`
...

**Fields**:
| Field                  | Type                     | Nullable | Default | Description                   |
|------------------------|--------------------------|----------|---------|-------------------------------|
| ...
| is_public              | BOOLEAN                  | NO       | false   | **[F025]** Public visibility  |
| published_at           | TIMESTAMP WITH TIME ZONE | YES      | NULL    | **[F025]** Publication timestamp |
| published_date         | TIMESTAMP WITH TIME ZONE | YES      | NULL    | Publication date (deprecated, use published_at) |
| ...

**Indexes**:
- ...
- INDEX: `idx_episodes_public_library` on (is_public, published_at DESC, is_active) WHERE is_public=true **[F026]**
```

---

## 11. Checklist

### Verification
- [ ] Check if `episodes.is_public` field exists (query information_schema)
- [ ] Check if `episodes.published_at` field exists
- [ ] Determine if published_date should be used or if published_at is separate
- [ ] Review existing indexes on episodes table
- [ ] Verify podcast_content_areas junction table structure

### Migration (If Needed)
- [ ] Create Alembic migration for is_public field
- [ ] Add published_at field or use existing published_date
- [ ] Create composite index idx_episodes_public_library
- [ ] Test migration up/down
- [ ] Update docs/db_datamodel.md with new fields

### Testing
- [ ] Test public library query with 100+ episodes
- [ ] Test content_area filtering with multiple categories
- [ ] Test pagination with edge cases (empty, last page)
- [ ] Verify N+1 query prevention with SQLAlchemy joinedload()
- [ ] Load test with 1000+ concurrent requests

### Documentation
- [ ] Update db_datamodel.md with F025/F026 changes
- [ ] Document query patterns in this file
- [ ] Add performance benchmarks

---

## 12. References

### Related Documents
- **Overview**: `DD-F026-Overview.md`
- **Backend**: `DD-F026-Backend.md`
- **Frontend**: `DD-F026-Frontend.md`

### Implementation Prompts
- `F026-Agent-Prompts.md`

### Existing Documentation
- `docs/db_datamodel.md` - Complete database schema (52 tables)
- `docs/design/DD-F025-Database.md` - F025 database changes (is_public field)

---

**Document Version**: 1.0
**Approved By**: [Pending]
**Date**: 2025-11-20
**Lines**: ~570
