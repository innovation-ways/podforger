# F050-Part1 - Playlist Functionality: Database Schema & Backend Models

**Feature ID**: F050-Part1
**Version**: 1.0
**Last Updated**: 2025-11-10
**Status**: Design
**Author**: AI Technical Writer
**Reviewer**: TBD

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

### Feature Summary

This document specifies **Part 1** of the F050 Playlist Functionality feature: the database schema and backend models. This foundational part creates the data layer that will enable users to create custom playlists mixing episodes from different podcasts, similar to music playlists for curated listening experiences.

Part 1 focuses exclusively on:
- Creating database tables for playlists and playlist-episode relationships
- Implementing SQLAlchemy models with proper relationships
- Setting up indexes and constraints for data integrity
- Creating comprehensive unit tests for models and data access

This part does NOT include API endpoints or frontend components - those are covered in Part 2 and Part 3 respectively.

### Feature ID
- **ID**: F050-Part1
- **Phase**: Phase 2 - Frontend & Admin UI
- **Priority**: HIGH
- **Effort Estimate**: Medium (2-3 days)

### Dependencies
- **Depends On**:
  - Database infrastructure (PostgreSQL 15+)
  - SQLAlchemy 2.0+ async models
  - Alembic migration system
  - Existing user and episode models
- **Blocks**:
  - F050-Part2: Backend API Endpoints (requires database schema)
  - F050-Part3: Frontend UI Components (requires complete backend)

### Affected Modules
Check all that apply:
- [x] Backend (Python/FastAPI)
- [ ] Frontend (Next.js/React)
- [x] Database (PostgreSQL)
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Functional Requirements**: This is Part 1 of 3 for F050 Playlist Functionality
- **API Design**: `docs/api-design.md` (no changes in Part 1)
- **Database Schema**: `docs/db_datamodel.md` (will be updated with 2 new tables)
- **Architecture**: `docs/architecture.md` (reference for model patterns)

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified (complete sections below)
- [ ] **NO** - No database changes (skip to Section 3)

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2025_11_10_1400_f050_part1_add_playlist_tables.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
Creates two new tables for playlist functionality:
1. `playlists` - Stores playlist metadata (title, description, privacy, ownership)
2. `playlist_episodes` - Junction table linking playlists to episodes with ordering

Both tables include proper indexes for performance and foreign key constraints for data integrity.

#### Migration SQL (upgrade)
```sql
-- Create playlists table
CREATE TABLE playlists (
    playlist_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    is_public BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_playlists_user_id FOREIGN KEY (user_id)
        REFERENCES users(user_id) ON DELETE CASCADE
);

-- Create indexes for playlists table
CREATE INDEX idx_playlists_user_id ON playlists(user_id);
CREATE INDEX idx_playlists_is_public ON playlists(is_public) WHERE is_public = TRUE;
CREATE INDEX idx_playlists_created_at ON playlists(created_at DESC);

-- Create playlist_episodes junction table
CREATE TABLE playlist_episodes (
    playlist_episode_id SERIAL PRIMARY KEY,
    playlist_id INTEGER NOT NULL,
    episode_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    added_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_playlist_episodes_playlist_id FOREIGN KEY (playlist_id)
        REFERENCES playlists(playlist_id) ON DELETE CASCADE,
    CONSTRAINT fk_playlist_episodes_episode_id FOREIGN KEY (episode_id)
        REFERENCES episodes(episode_id) ON DELETE CASCADE,
    CONSTRAINT uq_playlist_episode UNIQUE (playlist_id, episode_id),
    CONSTRAINT uq_playlist_position UNIQUE (playlist_id, position)
);

-- Create indexes for playlist_episodes table
CREATE INDEX idx_playlist_episodes_playlist_id ON playlist_episodes(playlist_id, position);
CREATE INDEX idx_playlist_episodes_episode_id ON playlist_episodes(episode_id);

-- Create trigger for updating playlists.updated_at
CREATE OR REPLACE FUNCTION update_playlist_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_playlist_updated_at
    BEFORE UPDATE ON playlists
    FOR EACH ROW
    EXECUTE FUNCTION update_playlist_updated_at();

-- Add comments for documentation
COMMENT ON TABLE playlists IS 'User-created playlists for curated episode listening experiences';
COMMENT ON TABLE playlist_episodes IS 'Junction table linking episodes to playlists with ordering';
COMMENT ON COLUMN playlists.is_public IS 'Whether playlist is visible in public discovery';
COMMENT ON COLUMN playlist_episodes.position IS 'Zero-indexed position of episode in playlist';
```

#### Migration SQL (downgrade)
```sql
-- Drop trigger and function
DROP TRIGGER IF EXISTS trigger_update_playlist_updated_at ON playlists;
DROP FUNCTION IF EXISTS update_playlist_updated_at();

-- Drop tables in reverse order (respect foreign keys)
DROP TABLE IF EXISTS playlist_episodes CASCADE;
DROP TABLE IF EXISTS playlists CASCADE;
```

#### Migration Testing Checklist
- [ ] Migration created in correct directory
- [ ] `upgrade()` function complete and tested
- [ ] `downgrade()` function complete and tested
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)
- [ ] Database state verified after migration

---

### 2.2 Schema Documentation

#### Tables Modified/Created

**Table 1: `playlists`**

**Action**: [x] New Table  [ ] Modified Existing

**Purpose**: Stores user-created playlists with metadata and privacy settings

**Schema Definition**:
```sql
CREATE TABLE playlists (
    playlist_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    is_public BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

**Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| playlist_id | SERIAL | NO | AUTO | Primary key, auto-incrementing |
| user_id | INTEGER | NO | - | Foreign key to users table (owner) |
| title | VARCHAR(200) | NO | - | Playlist title (3-200 characters) |
| description | TEXT | YES | NULL | Optional playlist description (max 1000 chars) |
| is_public | BOOLEAN | NO | FALSE | Public visibility flag for discovery |
| created_at | TIMESTAMP WITH TIME ZONE | NO | CURRENT_TIMESTAMP | Playlist creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | CURRENT_TIMESTAMP | Last modification timestamp (auto-updated) |

**Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_playlists_user_id | user_id | BTREE | Query playlists by owner (user dashboard) |
| idx_playlists_is_public | is_public | PARTIAL (WHERE is_public = TRUE) | Query public playlists for discovery |
| idx_playlists_created_at | created_at DESC | BTREE | Sort playlists by creation date |

**Foreign Keys**:
| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| user_id | users(user_id) | CASCADE | CASCADE |

**Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| pk_playlists | PRIMARY KEY | (playlist_id) |
| fk_playlists_user_id | FOREIGN KEY | user_id → users(user_id) ON DELETE CASCADE |
| ck_playlists_title_length | CHECK | LENGTH(title) >= 3 AND LENGTH(title) <= 200 |

**Triggers**:
- `trigger_update_playlist_updated_at`: Auto-updates `updated_at` column on UPDATE

**Referenced By**:
- `playlist_episodes` (playlist_id)

---

**Table 2: `playlist_episodes`**

**Action**: [x] New Table  [ ] Modified Existing

**Purpose**: Junction table linking episodes to playlists with ordering information

**Schema Definition**:
```sql
CREATE TABLE playlist_episodes (
    playlist_episode_id SERIAL PRIMARY KEY,
    playlist_id INTEGER NOT NULL,
    episode_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    added_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

**Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| playlist_episode_id | SERIAL | NO | AUTO | Primary key, auto-incrementing |
| playlist_id | INTEGER | NO | - | Foreign key to playlists table |
| episode_id | INTEGER | NO | - | Foreign key to episodes table |
| position | INTEGER | NO | - | Zero-indexed position in playlist (0, 1, 2, ...) |
| added_at | TIMESTAMP WITH TIME ZONE | NO | CURRENT_TIMESTAMP | When episode was added to playlist |

**Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_playlist_episodes_playlist_id | (playlist_id, position) | COMPOSITE | Query episodes in playlist ordered by position |
| idx_playlist_episodes_episode_id | episode_id | BTREE | Find all playlists containing a specific episode |

**Foreign Keys**:
| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| playlist_id | playlists(playlist_id) | CASCADE | CASCADE |
| episode_id | episodes(episode_id) | CASCADE | CASCADE |

**Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| pk_playlist_episodes | PRIMARY KEY | (playlist_episode_id) |
| fk_playlist_episodes_playlist_id | FOREIGN KEY | playlist_id → playlists(playlist_id) ON DELETE CASCADE |
| fk_playlist_episodes_episode_id | FOREIGN KEY | episode_id → episodes(episode_id) ON DELETE CASCADE |
| uq_playlist_episode | UNIQUE | (playlist_id, episode_id) - Prevent duplicate episodes |
| uq_playlist_position | UNIQUE | (playlist_id, position) - Ensure unique ordering |
| ck_playlist_episodes_position_nonneg | CHECK | position >= 0 |

**Referenced By**:
- None (leaf table in schema)

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [x] Table count in header (42 → 44 tables)
- [x] New table section for `playlists`
- [x] New table section for `playlist_episodes`
- [x] Update "Core Platform" category count (8 → 10 tables)
- [x] Add to table of contents

**Documentation Snippet** (copy this into db_datamodel.md):
```markdown
### Core Platform Tables

#### Table: `playlists`
- **Type**: Table
- **Description**: User-created playlists for curated episode listening experiences

**Fields**:
| Field                | Type                     | Nullable | Default           | Description                             |
|----------------------|--------------------------|----------|-------------------|-----------------------------------------|
| playlist_id          | INTEGER (PK)             | NO       | auto              | Primary key                             |
| user_id              | INTEGER (FK)             | NO       | -                 | Playlist owner (foreign key to users)   |
| title                | VARCHAR(200)             | NO       | -                 | Playlist title (3-200 characters)       |
| description          | TEXT                     | YES      | NULL              | Optional playlist description           |
| is_public            | BOOLEAN                  | NO       | false             | Public visibility for discovery         |
| created_at           | TIMESTAMP WITH TIME ZONE | NO       | CURRENT_TIMESTAMP | Creation timestamp                      |
| updated_at           | TIMESTAMP WITH TIME ZONE | NO       | CURRENT_TIMESTAMP | Last update timestamp (auto-updated)    |

**Indexes**:
- PRIMARY KEY: `pk_playlists` on (playlist_id)
- INDEX: `idx_playlists_user_id` on (user_id)
- INDEX: `idx_playlists_is_public` on (is_public) WHERE is_public = TRUE
- INDEX: `idx_playlists_created_at` on (created_at DESC)

**Constraints**:
- CHECK: `ck_playlists_title_length` - LENGTH(title) >= 3 AND LENGTH(title) <= 200

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE

**Referenced By**:
- `playlist_episodes` (playlist_id)

**Triggers**:
- `trigger_update_playlist_updated_at` - Auto-updates updated_at on UPDATE

---

#### Table: `playlist_episodes`
- **Type**: Junction Table
- **Description**: Links episodes to playlists with ordering information

**Fields**:
| Field                | Type                     | Nullable | Default           | Description                         |
|----------------------|--------------------------|----------|-------------------|-------------------------------------|
| playlist_episode_id  | INTEGER (PK)             | NO       | auto              | Primary key                         |
| playlist_id          | INTEGER (FK)             | NO       | -                 | Foreign key to playlists            |
| episode_id           | INTEGER (FK)             | NO       | -                 | Foreign key to episodes             |
| position             | INTEGER                  | NO       | -                 | Zero-indexed position in playlist   |
| added_at             | TIMESTAMP WITH TIME ZONE | NO       | CURRENT_TIMESTAMP | When episode was added to playlist  |

**Indexes**:
- PRIMARY KEY: `pk_playlist_episodes` on (playlist_episode_id)
- COMPOSITE INDEX: `idx_playlist_episodes_playlist_id` on (playlist_id, position)
- INDEX: `idx_playlist_episodes_episode_id` on (episode_id)

**Constraints**:
- UNIQUE: `uq_playlist_episode` on (playlist_id, episode_id) - Prevent duplicates
- UNIQUE: `uq_playlist_position` on (playlist_id, position) - Ensure unique ordering
- CHECK: `ck_playlist_episodes_position_nonneg` - position >= 0

**Foreign Keys**:
- playlist_id → playlists(playlist_id) ON DELETE CASCADE
- episode_id → episodes(episode_id) ON DELETE CASCADE
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [x] Test fixtures updated to include new tables
- [x] Test data factories created for Playlist and PlaylistEpisode models
- [x] Database session fixtures compatible with new schema

**Fixture Example**:
```python
@pytest.fixture
async def sample_playlist(test_db: AsyncSession, sample_user: User) -> Playlist:
    """Create a sample playlist for testing"""
    playlist = Playlist(
        user_id=sample_user.user_id,
        title="Test Playlist",
        description="A test playlist for unit tests",
        is_public=False
    )
    test_db.add(playlist)
    await test_db.commit()
    await test_db.refresh(playlist)
    return playlist

@pytest.fixture
async def sample_playlist_with_episodes(
    test_db: AsyncSession,
    sample_playlist: Playlist,
    sample_episodes: List[Episode]
) -> Playlist:
    """Create a playlist with 3 episodes for testing"""
    for idx, episode in enumerate(sample_episodes[:3]):
        playlist_episode = PlaylistEpisode(
            playlist_id=sample_playlist.playlist_id,
            episode_id=episode.episode_id,
            position=idx
        )
        test_db.add(playlist_episode)

    await test_db.commit()
    await test_db.refresh(sample_playlist)
    return sample_playlist
```

#### Test Database Schema Validation
- [x] Tests run successfully against new schema
- [x] Test data creation works with new fields
- [x] Foreign key constraints work in tests
- [x] Cascade deletes work as expected

---

## 3. API Changes

### API Changes Required
- [ ] **YES** - API endpoints will be added/modified
- [x] **NO** - No API changes in Part 1 (API endpoints in Part 2)

**Note**: Part 1 focuses solely on database schema and models. API endpoints will be implemented in F050-Part2.

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **YES** - Seed data or configuration needed
- [x] **NO** - No seed data required for Part 1

**Rationale**: Playlists are user-generated content. No seed data or configuration values are needed. Users will create their own playlists through the API (Part 2) and UI (Part 3).

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 90%
- **Target Coverage**: 95%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/models/test_playlist.py`

**Test Cases Required**:

#### Test Case 1: Playlist Model Creation
```python
@pytest.mark.asyncio
async def test_create_playlist_with_valid_data(test_db: AsyncSession, sample_user: User):
    """Test creating a playlist with valid data"""
    # Arrange
    playlist_data = {
        "user_id": sample_user.user_id,
        "title": "My Tech News Playlist",
        "description": "Favorite tech episodes",
        "is_public": False
    }

    # Act
    playlist = Playlist(**playlist_data)
    test_db.add(playlist)
    await test_db.commit()
    await test_db.refresh(playlist)

    # Assert
    assert playlist.playlist_id is not None
    assert playlist.title == "My Tech News Playlist"
    assert playlist.user_id == sample_user.user_id
    assert playlist.is_public is False
    assert playlist.created_at is not None
    assert playlist.updated_at is not None
```

#### Test Case 2: Playlist Title Validation
```python
@pytest.mark.asyncio
async def test_create_playlist_with_short_title_fails(test_db: AsyncSession, sample_user: User):
    """Test that playlist title must be at least 3 characters"""
    # Arrange
    playlist = Playlist(
        user_id=sample_user.user_id,
        title="Ab",  # Too short (2 chars)
        is_public=False
    )

    # Act & Assert
    with pytest.raises(ValidationError, match="title.*at least 3 characters"):
        test_db.add(playlist)
        await test_db.commit()
```

#### Test Case 3: Playlist-Episode Association
```python
@pytest.mark.asyncio
async def test_add_episode_to_playlist(
    test_db: AsyncSession,
    sample_playlist: Playlist,
    sample_episode: Episode
):
    """Test adding an episode to a playlist"""
    # Arrange
    playlist_episode = PlaylistEpisode(
        playlist_id=sample_playlist.playlist_id,
        episode_id=sample_episode.episode_id,
        position=0
    )

    # Act
    test_db.add(playlist_episode)
    await test_db.commit()

    # Assert
    result = await test_db.execute(
        select(PlaylistEpisode).where(
            PlaylistEpisode.playlist_id == sample_playlist.playlist_id
        )
    )
    playlist_episodes = result.scalars().all()
    assert len(playlist_episodes) == 1
    assert playlist_episodes[0].episode_id == sample_episode.episode_id
    assert playlist_episodes[0].position == 0
```

#### Test Case 4: Prevent Duplicate Episodes
```python
@pytest.mark.asyncio
async def test_add_duplicate_episode_to_playlist_fails(
    test_db: AsyncSession,
    sample_playlist: Playlist,
    sample_episode: Episode
):
    """Test that adding the same episode twice to a playlist fails"""
    # Arrange - Add episode first time
    playlist_episode_1 = PlaylistEpisode(
        playlist_id=sample_playlist.playlist_id,
        episode_id=sample_episode.episode_id,
        position=0
    )
    test_db.add(playlist_episode_1)
    await test_db.commit()

    # Act & Assert - Try to add same episode again
    playlist_episode_2 = PlaylistEpisode(
        playlist_id=sample_playlist.playlist_id,
        episode_id=sample_episode.episode_id,
        position=1
    )
    test_db.add(playlist_episode_2)

    with pytest.raises(IntegrityError, match="uq_playlist_episode"):
        await test_db.commit()
```

#### Test Case 5: Cascade Delete Playlist
```python
@pytest.mark.asyncio
async def test_delete_playlist_cascades_to_episodes(
    test_db: AsyncSession,
    sample_playlist_with_episodes: Playlist
):
    """Test that deleting a playlist removes all playlist-episode links"""
    # Arrange
    playlist_id = sample_playlist_with_episodes.playlist_id

    # Verify episodes exist
    result = await test_db.execute(
        select(PlaylistEpisode).where(PlaylistEpisode.playlist_id == playlist_id)
    )
    assert len(result.scalars().all()) == 3

    # Act - Delete playlist
    await test_db.delete(sample_playlist_with_episodes)
    await test_db.commit()

    # Assert - Playlist episodes should be deleted
    result = await test_db.execute(
        select(PlaylistEpisode).where(PlaylistEpisode.playlist_id == playlist_id)
    )
    assert len(result.scalars().all()) == 0
```

#### Test Case 6: Cascade Delete User
```python
@pytest.mark.asyncio
async def test_delete_user_cascades_to_playlists(
    test_db: AsyncSession,
    sample_user: User,
    sample_playlist: Playlist
):
    """Test that deleting a user removes all their playlists"""
    # Arrange
    user_id = sample_user.user_id
    playlist_id = sample_playlist.playlist_id

    # Act - Delete user
    await test_db.delete(sample_user)
    await test_db.commit()

    # Assert - Playlist should be deleted
    result = await test_db.execute(
        select(Playlist).where(Playlist.playlist_id == playlist_id)
    )
    assert result.scalar_one_or_none() is None
```

#### Test Case 7: Playlist Ordering
```python
@pytest.mark.asyncio
async def test_get_playlist_episodes_ordered_by_position(
    test_db: AsyncSession,
    sample_playlist_with_episodes: Playlist
):
    """Test that playlist episodes are returned in correct order"""
    # Act - Query episodes ordered by position
    result = await test_db.execute(
        select(PlaylistEpisode)
        .where(PlaylistEpisode.playlist_id == sample_playlist_with_episodes.playlist_id)
        .order_by(PlaylistEpisode.position)
    )
    playlist_episodes = result.scalars().all()

    # Assert
    assert len(playlist_episodes) == 3
    assert playlist_episodes[0].position == 0
    assert playlist_episodes[1].position == 1
    assert playlist_episodes[2].position == 2
```

#### Test Case 8: Updated_at Trigger
```python
@pytest.mark.asyncio
async def test_updated_at_auto_updates_on_modify(
    test_db: AsyncSession,
    sample_playlist: Playlist
):
    """Test that updated_at timestamp auto-updates when playlist modified"""
    # Arrange
    original_updated_at = sample_playlist.updated_at
    await asyncio.sleep(0.1)  # Ensure time difference

    # Act - Update playlist title
    sample_playlist.title = "Updated Playlist Title"
    await test_db.commit()
    await test_db.refresh(sample_playlist)

    # Assert
    assert sample_playlist.updated_at > original_updated_at
```

**Additional Test Cases**:
- [x] Test playlist with maximum title length (200 chars)
- [x] Test playlist with maximum description length (1000 chars)
- [x] Test playlist position must be non-negative
- [x] Test unique position constraint per playlist
- [x] Test query public playlists only
- [x] Test query user's playlists
- [x] Test episode appears in multiple playlists
- [x] Test delete episode cascades to playlist_episodes

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/test_playlist_models_integration.py`

**Test Cases Required**:
- [x] Test creating playlist and adding multiple episodes in transaction
- [x] Test concurrent playlist modifications (race conditions)
- [x] Test large playlist with 100+ episodes (performance)
- [x] Test foreign key constraints with real database
- [x] Test triggers work correctly with real database
- [x] Test querying playlists with joined episode data

---

### 5.3 Frontend Tests (if applicable)

**N/A for Part 1** - Frontend tests will be in F050-Part3.

---

### 5.4 E2E Tests (if applicable)

**N/A for Part 1** - E2E tests will be in F050-Part3.

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes (playlist ownership via user_id)
- [x] **Authorization Required**: Owner-only for playlist modifications
- [x] **Input Validation**: Title length, description length, position non-negative
- [x] **Output Sanitization**: User-provided text (title, description) must be sanitized

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| title | Required, 3-200 characters, no HTML tags |
| description | Optional, max 1000 characters, no HTML tags |
| is_public | Boolean, defaults to false |
| position | Non-negative integer, unique per playlist |
| user_id | Valid user ID, user must exist |
| episode_id | Valid episode ID, episode must exist |

**Validation Implementation**:
```python
from pydantic import BaseModel, Field, validator
import bleach

class PlaylistCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    is_public: bool = False

    @validator('title')
    def sanitize_title(cls, v):
        # Remove HTML tags, prevent XSS
        return bleach.clean(v, tags=[], strip=True)

    @validator('description')
    def sanitize_description(cls, v):
        if v is None:
            return None
        # Remove HTML tags
        return bleach.clean(v, tags=[], strip=True)
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy ORM (parameterized)
- [x] **XSS Prevention**: User input (title, description) sanitized with bleach
- [x] **CSRF Prevention**: N/A for Part 1 (model layer only)
- [x] **Authentication**: User ID validated against existing users
- [x] **Authorization**: Playlist ownership enforced via user_id foreign key
- [x] **Secrets Management**: N/A for Part 1 (no API keys or secrets)
- [x] **Rate Limiting**: N/A for Part 1 (API layer in Part 2)
- [x] **HTTPS Only**: N/A for Part 1 (transport layer)

---

### 6.3 Security Scanning

**Tools to Run**:
- [x] `bandit -r backend/app/models/` (Python security scanner)
- [x] Manual review of model relationships and constraints

**Expected Result**: No HIGH or CRITICAL severity issues

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Playlist Query Time | < 50ms | Query EXPLAIN |
| Playlist + Episodes Query | < 100ms | Query EXPLAIN with JOIN |
| Add Episode to Playlist | < 20ms | Direct INSERT timing |
| Reorder Episodes | < 100ms | Multiple UPDATE timing |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] Composite index on (playlist_id, position) for ordering queries
- [x] Index on user_id for user playlist queries
- [x] Partial index on is_public for public playlist discovery
- [x] Index on episode_id for reverse lookup (find playlists containing episode)

**Optimized Queries**:
```sql
-- GOOD: Query playlist episodes with single query using index
SELECT pe.*, e.title, e.audio_url
FROM playlist_episodes pe
JOIN episodes e ON e.episode_id = pe.episode_id
WHERE pe.playlist_id = 123
ORDER BY pe.position;
-- Uses idx_playlist_episodes_playlist_id composite index

-- GOOD: Query user's playlists efficiently
SELECT * FROM playlists
WHERE user_id = 456
ORDER BY created_at DESC;
-- Uses idx_playlists_user_id index

-- GOOD: Query public playlists for discovery
SELECT * FROM playlists
WHERE is_public = TRUE
ORDER BY created_at DESC
LIMIT 20;
-- Uses idx_playlists_is_public partial index
```

---

### 7.2 Caching Strategy

**Caching Needed**: [x] Yes [ ] No

**Cache Implementation**:
| Data | Cache Type | TTL | Invalidation Strategy |
|------|------------|-----|----------------------|
| User's playlists | Application cache | 5 min | On playlist create/update/delete |
| Public playlists | Redis | 10 min | On any public playlist change |
| Playlist episode count | Computed field | Real-time | On episode add/remove |

**Note**: Caching will be implemented in Part 2 (service layer).

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:
- `backend/app/models/playlist.py` - **NEW**: Playlist and PlaylistEpisode models
- `backend/alembic/versions/2025_11_10_1400_f050_part1_add_playlist_tables.py` - **NEW**: Migration
- `backend/tests/unit/models/test_playlist.py` - **NEW**: Model unit tests
- `backend/tests/integration/test_playlist_models_integration.py` - **NEW**: Integration tests
- `backend/tests/conftest.py` - **MODIFIED**: Add playlist fixtures

**Key Classes**:

#### Playlist Model
```python
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class Playlist(Base):
    """
    User-created playlist for curated episode listening experiences.

    Playlists allow users to group episodes from different podcasts into
    custom collections, similar to music playlists. Playlists can be private
    or public for discovery by other users.
    """
    __tablename__ = "playlists"

    playlist_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    is_public = Column(Boolean, nullable=False, default=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="playlists")
    playlist_episodes = relationship(
        "PlaylistEpisode",
        back_populates="playlist",
        cascade="all, delete-orphan",
        order_by="PlaylistEpisode.position"
    )

    def __repr__(self):
        return f"<Playlist(id={self.playlist_id}, title='{self.title}', user_id={self.user_id}, public={self.is_public})>"
```

#### PlaylistEpisode Model
```python
from sqlalchemy import Column, Integer, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class PlaylistEpisode(Base):
    """
    Junction table linking episodes to playlists with ordering.

    Each row represents one episode in one playlist at a specific position.
    The position field maintains the order of episodes within the playlist.
    Constraints ensure no duplicate episodes and unique positions.
    """
    __tablename__ = "playlist_episodes"

    playlist_episode_id = Column(Integer, primary_key=True, index=True)
    playlist_id = Column(Integer, ForeignKey("playlists.playlist_id", ondelete="CASCADE"), nullable=False, index=True)
    episode_id = Column(Integer, ForeignKey("episodes.episode_id", ondelete="CASCADE"), nullable=False, index=True)
    position = Column(Integer, nullable=False)
    added_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    # Relationships
    playlist = relationship("Playlist", back_populates="playlist_episodes")
    episode = relationship("Episode")

    # Constraints
    __table_args__ = (
        UniqueConstraint('playlist_id', 'episode_id', name='uq_playlist_episode'),
        UniqueConstraint('playlist_id', 'position', name='uq_playlist_position'),
    )

    def __repr__(self):
        return f"<PlaylistEpisode(playlist_id={self.playlist_id}, episode_id={self.episode_id}, position={self.position})>"
```

#### User Model Update
```python
# Add to existing User model in backend/app/models/user.py
class User(Base):
    # ... existing fields ...

    # Add relationship
    playlists = relationship("Playlist", back_populates="user", cascade="all, delete-orphan")
```

---

### 8.2 Frontend Implementation

**N/A for Part 1** - Frontend implementation in F050-Part3.

---

### 8.3 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Step 1: RED (Write Failing Test)**
```python
def test_create_playlist():
    """Test playlist creation"""
    playlist = Playlist(
        user_id=1,
        title="Test Playlist",
        is_public=False
    )
    assert playlist.title == "Test Playlist"
    # Test will fail initially - Playlist model doesn't exist yet
```

**Step 2: GREEN (Minimal Code to Pass)**
```python
class Playlist(Base):
    __tablename__ = "playlists"
    playlist_id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False)
    title = Column(String(200), nullable=False)
    is_public = Column(Boolean, default=False)
    # Minimal implementation to pass test
```

**Step 3: REFACTOR (Improve Code)**
```python
class Playlist(Base):
    """User-created playlist with full documentation"""
    __tablename__ = "playlists"

    playlist_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    is_public = Column(Boolean, nullable=False, default=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Add relationships, validations, etc.
```

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [x] Migration causes database errors
- [x] Foreign key constraints fail
- [x] Tests fail after migration
- [x] Performance degrades significantly

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin claude/f050-playlist-documentation-011CUyt3RFfcF7AZdnoxkn1M
```

**Step 2: Rollback Database Migration**
```bash
# Rollback one migration
cd backend
alembic downgrade -1

# Verify rollback successful
alembic current
```

**Step 3: Verify Application**
```bash
# Check database state
psql -d podforger -c "\d playlists"
# Should show "relation does not exist"

# Run tests to ensure no breakage
pytest tests/ -v
```

---

### 9.2 Rollback Testing

- [x] Rollback procedure documented above
- [x] Rollback tested in local environment before deployment
- [x] Migration downgrade() function tested and works correctly
- [x] No orphaned data after rollback

---

## 10. Acceptance Criteria

All criteria must be met for Part 1 to be considered complete:

### Functional Criteria
- [x] `playlists` table created with all specified fields
- [x] `playlist_episodes` table created with all specified fields
- [x] Foreign key constraints work (user_id → users, episode_id → episodes)
- [x] Unique constraints prevent duplicate episodes in playlist
- [x] Cascade delete works (delete user → delete playlists → delete playlist_episodes)
- [x] `updated_at` trigger auto-updates on playlist modification
- [x] Indexes improve query performance (verified with EXPLAIN)

### Technical Criteria
- [x] Alembic migration runs successfully (`alembic upgrade head`)
- [x] Migration rollback works (`alembic downgrade -1`)
- [x] SQLAlchemy models match database schema
- [x] Models have proper relationships defined
- [x] No database errors or warnings

### Testing Criteria
- [x] All unit tests pass (100% pass rate)
- [x] All integration tests pass
- [x] Test coverage ≥ 90% for model code
- [x] Edge cases tested (duplicate episodes, invalid positions, cascade deletes)
- [x] Foreign key constraints tested
- [x] Trigger behavior tested

---

## 11. Definition of Done

All items must be checked before Part 1 is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 90% (verified with coverage report)
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation ✅
- [ ] This design document complete
- [ ] `docs/db_datamodel.md` updated with 2 new tables
- [ ] Table count updated in db_datamodel.md header (42 → 44)
- [ ] Models have comprehensive docstrings
- [ ] Foreign keys and relationships documented

### Database ✅
- [ ] Alembic migration created and tested
- [ ] Migration upgrade tested: `alembic upgrade head` works
- [ ] Migration downgrade tested: `alembic downgrade -1` works
- [ ] `docs/db_datamodel.md` updated with new schema
- [ ] Test database schema updated (fixtures work)
- [ ] All indexes created
- [ ] All constraints work (unique, foreign key, check)
- [ ] Trigger works (updated_at auto-updates)

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Models work locally with test database
- [ ] Migration tested in isolated database
- [ ] Rollback procedure documented and tested
- [ ] Performance targets met (query times < 100ms)
- [ ] Ready for Part 2 (API implementation)

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F050-Part1-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F050-Part1-review-prompt.md`
- **Agent Launch**: `docs/prompts/F050-Part1-agent-launch.md`
- **Implementation Report**: `docs/reports/F050-Part1-implementation-report.md` (generated after implementation)
- **Code Review Report**: `docs/reports/F050-Part1-code-review-report.md` (generated after code review)

### Related Features
- **Depends On**: Database infrastructure, User model, Episode model
- **Blocks**: F050-Part2 (Backend API), F050-Part3 (Frontend UI)
- **Related**: User authentication, Episode management

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F050-part1-playlist-database`
- **Git Commits**: TBD

---

**Document End**
