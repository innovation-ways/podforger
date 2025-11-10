# F056 - Recent Episodes Module (Backend)

**Feature ID**: F056
**Version**: 1.0
**Last Updated**: 2025-11-10
**Status**: Design
**Author**: AI Designer Agent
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

The Recent Episodes Module (Backend) provides API endpoints and database infrastructure to support the dashboard's recent episodes display and full episodes listing. This module addresses the current limitation where the dashboard shows mock data instead of real episode information from the database.

**Key Backend Capabilities**:
- Fetch user's recent episodes across all podcasts (limit 5)
- Fetch all user episodes with filtering (podcast, date range, status)
- Status mapping system to convert internal DB statuses to user-friendly display values
- Podcast cover image retrieval via JOIN (episodes don't have their own covers)
- Smart empty state detection (has podcasts vs no podcasts)

### Feature ID
- **ID**: F056
- **Phase**: Phase 0 - Foundation Stage
- **Priority**: HIGH
- **Effort Estimate**: Medium (2-4 days)

### Dependencies
- **Depends On**:
  - DD-F004: Podcast Creation Wizard - User must have podcasts table with cover_image field
  - Existing episodes API infrastructure
- **Blocks**:
  - F056-Frontend: Frontend implementation depends on these API endpoints

### Affected Modules
Check all that apply:
- [x] Backend (Python/FastAPI)
- [ ] Frontend (Next.js/React)
- [x] Database (PostgreSQL)
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Functional Requirements**: User requirements discussion
- **API Design**: `docs/api-design.md` (will add new endpoints)
- **Database Schema**: `docs/db_datamodel.md` (will add episode_status_mappings table)

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified (complete sections below)
- [ ] **NO** - No database changes (skip to Section 3)

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2025_11_10_1800_f056_add_episode_status_mappings.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
Creates a new `episode_status_mappings` table to map internal database episode statuses to user-friendly display statuses with icons and colors for the frontend. This enables decoupling of backend status values from frontend presentation.

#### Migration SQL (upgrade)
```sql
-- Create episode_status_mappings table
CREATE TABLE episode_status_mappings (
    mapping_id SERIAL PRIMARY KEY,
    db_status VARCHAR(50) NOT NULL UNIQUE,
    display_status VARCHAR(50) NOT NULL,
    description TEXT,
    icon VARCHAR(50),
    color VARCHAR(50),
    created_date TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_date TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
);

-- Create index on db_status for fast lookups
CREATE INDEX idx_episode_status_mappings_db_status ON episode_status_mappings(db_status);

-- Add comment to table
COMMENT ON TABLE episode_status_mappings IS 'Maps internal episode status values to user-friendly display values for frontend presentation';
```

#### Migration SQL (downgrade)
```sql
-- Drop index
DROP INDEX IF EXISTS idx_episode_status_mappings_db_status;

-- Drop table
DROP TABLE IF EXISTS episode_status_mappings;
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

**Table Name**: `episode_status_mappings`

**Action**: [x] New Table  [ ] Modified Existing

**Schema Definition**:
```sql
CREATE TABLE episode_status_mappings (
    mapping_id SERIAL PRIMARY KEY,
    db_status VARCHAR(50) NOT NULL UNIQUE,
    display_status VARCHAR(50) NOT NULL,
    description TEXT,
    icon VARCHAR(50),
    color VARCHAR(50),
    created_date TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_date TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
);

CREATE INDEX idx_episode_status_mappings_db_status ON episode_status_mappings(db_status);
```

**Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| mapping_id | SERIAL | NO | AUTO | Primary key |
| db_status | VARCHAR(50) | NO | - | Internal database status value (must match episodes.status constraint) |
| display_status | VARCHAR(50) | NO | - | User-friendly status for frontend display |
| description | TEXT | YES | NULL | Human-readable description of what this status means |
| icon | VARCHAR(50) | YES | NULL | Icon name/identifier for frontend (e.g., 'CheckCircle', 'Clock', 'AlertCircle') |
| color | VARCHAR(50) | YES | NULL | Color hex code or name (e.g., '#10B981', 'green', 'yellow') |
| created_date | TIMESTAMP WITH TIME ZONE | NO | NOW() | Record creation timestamp |
| updated_date | TIMESTAMP WITH TIME ZONE | NO | NOW() | Record update timestamp |

**Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| pk_episode_status_mappings | mapping_id | PRIMARY KEY | Primary key |
| idx_episode_status_mappings_db_status | db_status | BTREE | Fast lookup of mappings by internal status |

**Foreign Keys**:
None - this is a reference/lookup table.

**Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| uq_episode_status_mappings_db_status | UNIQUE | db_status (each internal status maps to exactly one display status) |

**Referenced By**:
None - this is queried via service layer, not via foreign keys.

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [x] Table count in header (42 → 43 tables)
- [x] New table section (episode_status_mappings under "Episodes & Audio" category)
- [x] Referenced By section (N/A for this reference table)

**Documentation Snippet** (copy this into db_datamodel.md):
```markdown
#### Table: `episode_status_mappings`
- **Type**: Table
- **Description**: Maps internal episode status values to user-friendly display statuses

**Fields**:
| Field Name         | Type                     | Nullable | Default | Description                                    |
|--------------------|--------------------------|----------|---------|------------------------------------------------|
| mapping_id         | SERIAL (PK)              | NO       | auto    | Primary key                                    |
| db_status          | VARCHAR(50)              | NO       | -       | Internal database status (from episodes.status)|
| display_status     | VARCHAR(50)              | NO       | -       | User-friendly display status                   |
| description        | TEXT                     | YES      | NULL    | Description of what this status means          |
| icon               | VARCHAR(50)              | YES      | NULL    | Icon identifier for frontend                   |
| color              | VARCHAR(50)              | YES      | NULL    | Color code/name for frontend                   |
| created_date       | TIMESTAMP WITH TIME ZONE | NO       | now()   | Creation timestamp                             |
| updated_date       | TIMESTAMP WITH TIME ZONE | NO       | now()   | Last update timestamp                          |

**Indexes**:
- PRIMARY KEY: `pk_episode_status_mappings` on (mapping_id)
- INDEX: `idx_episode_status_mappings_db_status` on (db_status)
- UNIQUE: `uq_episode_status_mappings_db_status` on (db_status)

**Constraints**:
- UNIQUE: db_status (each internal status has exactly one mapping)

**Notes**:
- ⚠️ **Reference Table**: Used by frontend to display user-friendly status labels
- ⚠️ **Seed Data**: Populated via F056_seed.sql with 11 status mappings
- Internal statuses come from `episodes.status` CHECK constraint
- Frontend uses display_status, icon, and color for UI presentation
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [ ] No changes needed to conftest.py (new table is independent)
- [x] Add seed data loading for test database (episode_status_mappings)

#### Test Database Schema Validation
- [ ] Tests run successfully against new schema
- [ ] Test data creation works with new table
- [ ] Seed data loaded in test fixtures

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoints will be added/modified (complete sections below)
- [ ] **NO** - No API changes (skip to Section 4)

---

### 3.1 Endpoints Added/Modified

**Endpoint 1**: Get Recent Episodes

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/episodes/recent` |
| **Frontend URL** | `/api/v1/episodes/recent` |
| **Authentication** | Required |
| **Authorization** | Any Authenticated User |

**Query Parameters**:
- `limit` (optional, integer, default=5): Number of episodes to return

**Request Example**:
```http
GET /api/v1/episodes/recent?limit=5
Authorization: Bearer <jwt_token>
```

**Response Schema (Success - 200 OK)**:
```json
{
  "total": 42,
  "items": [
    {
      "episode_id": 123,
      "podcast_id": 45,
      "podcast_title": "Tech News Daily",
      "podcast_cover_url": "/api/v1/podcasts/45/cover",
      "episode_number": 12,
      "title": "AI Breakthrough in Healthcare",
      "description": "Exploring recent advances in medical AI...",
      "status": "published",
      "display_status": "Published",
      "status_icon": "CheckCircle",
      "status_color": "#10B981",
      "audio_file_path": "/episodes/123/audio.mp3",
      "audio_duration_seconds": 1234,
      "total_cost_usd": 2.45,
      "created_date": "2025-11-08T10:00:00Z",
      "completed_date": "2025-11-08T11:30:00Z",
      "published_date": "2025-11-08T12:00:00Z"
    }
  ]
}
```

**Response Schema (Error - 401 Unauthorized)**:
```json
{
  "detail": "Not authenticated"
}
```

**Status Codes**:
- `200 OK` - Success
- `401 Unauthorized` - Not authenticated
- `500 Internal Server Error` - Server error

**Business Logic**:
1. Extract user_id from JWT token
2. Query all episodes for podcasts owned by user (JOIN podcasts table)
3. Include podcast_title and cover_image from podcasts table
4. Map episode status to display values using episode_status_mappings table
5. Order by created_date DESC
6. Limit to specified number (default 5)
7. Return enriched episode data with podcast information

---

**Endpoint 2**: Get All Episodes with Filtering

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/episodes` |
| **Frontend URL** | `/api/v1/episodes` |
| **Authentication** | Required |
| **Authorization** | Any Authenticated User |

**Query Parameters**:
- `page` (optional, integer, default=1, min=1): Page number for pagination
- `per_page` (optional, integer, default=20, min=1, max=100): Results per page
- `podcast_id` (optional, integer): Filter by specific podcast
- `status` (optional, string): Filter by episode status (db_status value)
- `date_from` (optional, string, format=YYYY-MM-DD): Filter episodes created on or after this date
- `date_to` (optional, string, format=YYYY-MM-DD): Filter episodes created on or before this date

**Request Example**:
```http
GET /api/v1/episodes?page=1&per_page=20&podcast_id=45&status=completed&date_from=2025-11-01&date_to=2025-11-10
Authorization: Bearer <jwt_token>
```

**Response Schema (Success - 200 OK)**:
```json
{
  "total": 156,
  "page": 1,
  "per_page": 20,
  "items": [
    {
      "episode_id": 123,
      "podcast_id": 45,
      "podcast_title": "Tech News Daily",
      "podcast_cover_url": "/api/v1/podcasts/45/cover",
      "episode_number": 12,
      "title": "AI Breakthrough in Healthcare",
      "description": "Exploring recent advances in medical AI...",
      "status": "completed",
      "display_status": "Completed",
      "status_icon": "CheckCircle",
      "status_color": "#10B981",
      "audio_file_path": "/episodes/123/audio.mp3",
      "audio_duration_seconds": 1234,
      "total_cost_usd": 2.45,
      "created_date": "2025-11-08T10:00:00Z",
      "completed_date": "2025-11-08T11:30:00Z",
      "published_date": null
    }
  ]
}
```

**Response Schema (Error)**:
```json
{
  "detail": "Invalid date format. Use YYYY-MM-DD"
}
```

**Status Codes**:
- `200 OK` - Success
- `400 Bad Request` - Invalid query parameters (e.g., invalid date format)
- `401 Unauthorized` - Not authenticated
- `422 Unprocessable Entity` - Invalid parameter types
- `500 Internal Server Error` - Server error

**Business Logic**:
1. Extract user_id from JWT token
2. Validate query parameters (date format, pagination bounds)
3. Build SQL query with filters:
   - JOIN podcasts table to get podcast_title and cover_image
   - LEFT JOIN episode_status_mappings to get display_status, icon, color
   - WHERE podcast_id IN (user's podcasts)
   - Filter by podcast_id if provided
   - Filter by status if provided
   - Filter by date_from if provided (created_date >= date_from)
   - Filter by date_to if provided (created_date <= date_to)
4. Count total matching records
5. Apply pagination (LIMIT per_page OFFSET (page-1)*per_page)
6. Order by created_date DESC
7. Return paginated results with total count

---

**Endpoint 3**: Check User Has Podcasts

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/podcasts/count` |
| **Frontend URL** | `/api/v1/podcasts/count` |
| **Authentication** | Required |
| **Authorization** | Any Authenticated User |

**Request Example**:
```http
GET /api/v1/podcasts/count
Authorization: Bearer <jwt_token>
```

**Response Schema (Success - 200 OK)**:
```json
{
  "count": 3,
  "has_podcasts": true
}
```

**Status Codes**:
- `200 OK` - Success
- `401 Unauthorized` - Not authenticated

**Business Logic**:
1. Extract user_id from JWT token
2. Count podcasts owned by user (WHERE user_id = ?)
3. Return count and boolean flag (has_podcasts = count > 0)

---

### 3.2 Frontend/Backend URL Alignment Verification

**Verification Checklist**:
- [x] Backend URL matches frontend URL exactly
- [x] Path parameters consistent
- [x] Query parameters documented
- [x] Request/response schemas will match on both sides

**URL Comparison Table**:
| Backend URL | Frontend URL | Match? |
|-------------|--------------|--------|
| /api/v1/episodes/recent | /api/v1/episodes/recent | ✅ |
| /api/v1/episodes | /api/v1/episodes | ✅ |
| /api/v1/podcasts/count | /api/v1/podcasts/count | ✅ |

---

### 3.3 docs/api-design.md Update

**Sections to Update**:
- [x] Add new endpoint section: "Episode Listing Endpoints"
- [x] Document GET /api/v1/episodes/recent
- [x] Document GET /api/v1/episodes
- [x] Document GET /api/v1/podcasts/count
- [x] Include request/response examples
- [x] Document query parameters

**Documentation Snippet** (copy this into api-design.md):
```markdown
### GET /api/v1/episodes/recent

**Description**: Get recent episodes for authenticated user across all their podcasts

**Authentication**: Required (JWT token)

**Authorization**: Any authenticated user

**Query Parameters**:
- `limit` (optional, integer, default=5): Number of episodes to return

**Response (200 OK)**:
```json
{
  "total": 42,
  "items": [
    {
      "episode_id": 123,
      "podcast_id": 45,
      "podcast_title": "Tech News Daily",
      "podcast_cover_url": "/api/v1/podcasts/45/cover",
      "episode_number": 12,
      "title": "AI Breakthrough",
      "description": "...",
      "status": "completed",
      "display_status": "Completed",
      "status_icon": "CheckCircle",
      "status_color": "#10B981",
      "audio_duration_seconds": 1234,
      "total_cost_usd": 2.45,
      "created_date": "2025-11-08T10:00:00Z",
      "completed_date": "2025-11-08T11:30:00Z"
    }
  ]
}
```

**Errors**:
- 401: Not authenticated
- 500: Server error

---

### GET /api/v1/episodes

**Description**: Get all episodes for authenticated user with filtering and pagination

**Authentication**: Required (JWT token)

**Authorization**: Any authenticated user

**Query Parameters**:
- `page` (optional, integer, default=1): Page number
- `per_page` (optional, integer, default=20, max=100): Results per page
- `podcast_id` (optional, integer): Filter by podcast
- `status` (optional, string): Filter by status
- `date_from` (optional, string, YYYY-MM-DD): Filter from date
- `date_to` (optional, string, YYYY-MM-DD): Filter to date

**Response (200 OK)**: Same structure as /api/v1/episodes/recent with pagination

**Errors**:
- 400: Invalid query parameters
- 401: Not authenticated
- 422: Invalid parameter types
- 500: Server error
```

---

## 4. Seed Data / Configuration

### Seed Data Required
- [x] **YES** - Seed data needed (complete sections below)
- [ ] **NO** - No seed data required (skip to Section 5)

---

### 4.1 Seed SQL File

#### File Details
- **File Name**: `F056_seed.sql`
- **Location**: `database/seed/`

#### Seed SQL Content
```sql
-- F056: Recent Episodes Module - Episode Status Mappings Seed Data
-- Description: Populates episode_status_mappings table with display values for all episode statuses
-- Idempotent: Can be run multiple times safely (uses ON CONFLICT DO UPDATE)

-- Clear existing mappings (for idempotency)
-- Note: Using ON CONFLICT instead to avoid deletion

-- Insert/Update status mappings
-- These map episodes.status values (from CHECK constraint) to user-friendly display values

INSERT INTO episode_status_mappings (db_status, display_status, description, icon, status_color)
VALUES
  ('pending', 'Pending', 'Episode queued for generation', 'Clock', '#6B7280'),
  ('script_generation', 'Writing Script', 'AI is generating the episode script', 'FileText', '#F59E0B'),
  ('audio_generation', 'Generating Audio', 'Converting script to audio', 'Mic', '#F59E0B'),
  ('completed', 'Completed', 'Episode generation finished successfully', 'CheckCircle', '#10B981'),
  ('failed', 'Failed', 'Episode generation encountered an error', 'AlertCircle', '#EF4444'),
  ('generating_content', 'Fetching Content', 'Gathering articles and content', 'Download', '#3B82F6'),
  ('generating_topics', 'Discovering Topics', 'AI is finding topics from articles', 'Lightbulb', '#8B5CF6'),
  ('writing_script', 'Writing Script', 'Creating episode script', 'Edit', '#F59E0B'),
  ('generating_audio', 'Generating Audio', 'Synthesizing speech', 'Volume2', '#F59E0B'),
  ('processing_audio', 'Processing Audio', 'Enhancing and normalizing audio', 'Settings', '#F59E0B'),
  ('concatenating_audio', 'Finalizing Audio', 'Assembling final episode file', 'Link', '#F59E0B')
ON CONFLICT (db_status) DO UPDATE
  SET display_status = EXCLUDED.display_status,
      description = EXCLUDED.description,
      icon = EXCLUDED.icon,
      color = EXCLUDED.color,
      updated_date = NOW();

-- Verify seed data
SELECT db_status, display_status, icon, color FROM episode_status_mappings ORDER BY mapping_id;
```

#### Seed Data Testing
- [ ] Seed file is idempotent (uses ON CONFLICT DO UPDATE)
- [ ] Seed file tested manually: `psql -d podforger < database/seed/F056_seed.sql`
- [ ] Seed file can be run multiple times without errors
- [ ] Seed data appears correctly in database
- [ ] All 11 status mappings inserted

#### Rollback Seed Data (if needed)
```sql
-- Rollback F056 seed data if deployment fails
DELETE FROM episode_status_mappings WHERE db_status IN (
  'pending', 'script_generation', 'audio_generation', 'completed', 'failed',
  'generating_content', 'generating_topics', 'writing_script',
  'generating_audio', 'processing_audio', 'concatenating_audio'
);
```

---

### 4.2 Environment Variables

No new environment variables required.

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/test_episode_service_recent.py`

**Test Cases Required**:

#### Test Case 1: Get Recent Episodes - Happy Path
```python
@pytest.mark.asyncio
async def test_get_recent_episodes_returns_user_episodes(db_session, sample_user, sample_podcasts, sample_episodes):
    """Test that recent episodes returns only user's episodes with podcast info"""
    # Arrange
    service = EpisodeService(db_session)
    user_id = sample_user.user_id

    # Act
    result = await service.get_recent_episodes(user_id, limit=5)

    # Assert
    assert len(result["items"]) <= 5
    assert result["total"] > 0
    for episode in result["items"]:
        assert episode["podcast_title"] is not None
        assert episode["podcast_cover_url"] is not None
        assert episode["display_status"] is not None
        assert episode["status_icon"] is not None
        assert episode["status_color"] is not None
```

**Additional Test Cases**:
- [ ] Test get_recent_episodes with limit parameter
- [ ] Test get_recent_episodes returns empty when user has no episodes
- [ ] Test get_recent_episodes includes podcast information
- [ ] Test get_recent_episodes maps status correctly
- [ ] Test get_recent_episodes orders by created_date DESC
- [ ] Test get_all_episodes with no filters
- [ ] Test get_all_episodes with podcast_id filter
- [ ] Test get_all_episodes with status filter
- [ ] Test get_all_episodes with date_from filter
- [ ] Test get_all_episodes with date_to filter
- [ ] Test get_all_episodes with date range filter
- [ ] Test get_all_episodes with combined filters
- [ ] Test get_all_episodes pagination
- [ ] Test get_all_episodes invalid date format (error)
- [ ] Test get_all_episodes invalid pagination params (error)
- [ ] Test get_podcast_count returns correct count
- [ ] Test get_podcast_count returns zero for new user
- [ ] Test status mapping service gets correct display values
- [ ] Test status mapping service handles unknown status gracefully

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/test_episodes_api.py`

**Test Cases Required**:
- [ ] Test GET /api/v1/episodes/recent endpoint end-to-end
- [ ] Test GET /api/v1/episodes endpoint with filters end-to-end
- [ ] Test GET /api/v1/podcasts/count endpoint
- [ ] Test authentication required for all endpoints
- [ ] Test user can only see their own episodes
- [ ] Test pagination works correctly
- [ ] Test filtering works correctly
- [ ] Test status mapping appears in response

---

### 5.3 Frontend Tests (if applicable)

Not applicable - covered in F056-Frontend design document.

---

### 5.4 E2E Tests (if applicable)

Not applicable - covered in F056-Frontend design document.

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes - All endpoints require JWT authentication
- [x] **Authorization Required**: User can only access their own episodes
- [x] **Input Validation**: Query parameters validated (date format, pagination bounds)
- [x] **Output Sanitization**: Database output sanitized via Pydantic schemas

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| limit | Integer, min=1, max=100 |
| page | Integer, min=1 |
| per_page | Integer, min=1, max=100 |
| podcast_id | Integer, must belong to authenticated user |
| status | String, must match episode_status_mappings.db_status |
| date_from | String, format YYYY-MM-DD, valid date |
| date_to | String, format YYYY-MM-DD, valid date |

**Validation Implementation**:
```python
from pydantic import BaseModel, Field, validator
from datetime import date as date_type

class EpisodeListQueryParams(BaseModel):
    page: int = Field(1, ge=1, description="Page number")
    per_page: int = Field(20, ge=1, le=100, description="Results per page")
    podcast_id: Optional[int] = Field(None, description="Filter by podcast")
    status: Optional[str] = Field(None, description="Filter by status")
    date_from: Optional[str] = Field(None, regex=r'^\d{4}-\d{2}-\d{2}$', description="Filter from date (YYYY-MM-DD)")
    date_to: Optional[str] = Field(None, regex=r'^\d{4}-\d{2}-\d{2}$', description="Filter to date (YYYY-MM-DD)")

    @validator('date_from', 'date_to')
    def validate_date_format(cls, v):
        if v is not None:
            try:
                date_type.fromisoformat(v)
            except ValueError:
                raise ValueError('Invalid date format. Use YYYY-MM-DD')
        return v
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy parameterized statements
- [x] **XSS Prevention**: All output via Pydantic schemas (auto-sanitized)
- [x] **CSRF Prevention**: N/A (stateless JWT API)
- [x] **Authentication**: JWT tokens validated on all endpoints
- [x] **Authorization**: User can only access episodes from their own podcasts (verified via JOIN)
- [x] **Secrets Management**: No secrets in this module
- [x] **Rate Limiting**: API endpoints rate-limited by FastAPI middleware (existing)
- [x] **HTTPS Only**: Enforced at infrastructure level (existing)

---

### 6.3 Security Scanning

**Tools to Run**:
- [ ] `bandit -r backend/` (Python security scanner)
- [ ] Manual review of SQL queries (ensure parameterized)
- [ ] Manual review of authorization logic

**Expected Result**: No HIGH or CRITICAL severity issues

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| GET /api/v1/episodes/recent (p95) | < 200ms | API monitoring |
| GET /api/v1/episodes (p95) | < 500ms | API monitoring |
| Database Query Time | < 100ms | Query EXPLAIN |
| Episode status lookup | < 5ms | Query EXPLAIN |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] No N+1 queries - Single query with JOINs for recent episodes
- [x] Appropriate indexes - Using existing indexes on episodes.created_date, podcasts.user_id
- [x] New index on episode_status_mappings.db_status for fast status lookups
- [x] Pagination implemented (LIMIT/OFFSET)

**Optimized Query Example**:
```sql
-- GOOD: Single query with joins
SELECT
  e.episode_id,
  e.podcast_id,
  e.episode_number,
  e.title,
  e.description,
  e.status,
  e.audio_file_path,
  e.audio_duration_seconds,
  e.total_cost_usd,
  e.created_date,
  e.completed_date,
  e.published_date,
  p.title as podcast_title,
  CASE
    WHEN p.cover_image IS NOT NULL THEN '/api/v1/podcasts/' || p.podcast_id || '/cover'
    ELSE NULL
  END as podcast_cover_url,
  sm.display_status,
  sm.icon as status_icon,
  sm.color as status_color
FROM episodes e
INNER JOIN podcasts p ON p.podcast_id = e.podcast_id
LEFT JOIN episode_status_mappings sm ON sm.db_status = e.status
WHERE p.user_id = ?
ORDER BY e.created_date DESC
LIMIT 5;

-- Query plan should show:
-- - Index scan on podcasts(user_id)
-- - Index scan on episodes(podcast_id, created_date)
-- - Index lookup on episode_status_mappings(db_status)
```

---

### 7.2 Caching Strategy

**Caching Needed**: [ ] Yes [x] No

**Rationale**: Episode data changes frequently during generation. Real-time data is more important than caching. If performance issues arise, can add Redis caching with 30-second TTL for recent episodes.

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:
- `backend/app/api/v1/episodes.py` - Add new endpoints (MODIFY existing file)
- `backend/app/services/episode_service.py` - Add new methods (MODIFY existing file)
- `backend/app/services/status_mapping_service.py` - NEW service for status lookups
- `backend/app/models/episode_status_mapping.py` - NEW model for status mappings table
- `backend/app/schemas/episode.py` - Add new response schemas (MODIFY existing file)

**Key Functions/Classes**:

#### EpisodeStatusMappingService
```python
class EpisodeStatusMappingService:
    """Service for handling episode status mappings"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self._cache: Dict[str, Dict] = {}  # In-memory cache for mappings

    async def get_mapping(self, db_status: str) -> Optional[Dict]:
        """
        Get display mapping for a database status.

        Args:
            db_status: Internal database status value

        Returns:
            Dict with display_status, icon, color or None if not found

        Example:
            mapping = await service.get_mapping('completed')
            # Returns: {
            #   'display_status': 'Completed',
            #   'icon': 'CheckCircle',
            #   'color': '#10B981'
            # }
        """
        # Check cache first
        if db_status in self._cache:
            return self._cache[db_status]

        # Query database
        result = await self.db.execute(
            select(EpisodeStatusMapping).where(
                EpisodeStatusMapping.db_status == db_status
            )
        )
        mapping = result.scalar_one_or_none()

        if mapping:
            data = {
                'display_status': mapping.display_status,
                'icon': mapping.icon,
                'color': mapping.color
            }
            self._cache[db_status] = data
            return data

        return None

    async def get_all_mappings(self) -> List[Dict]:
        """
        Get all status mappings (for frontend to build status filter dropdown).

        Returns:
            List of all status mappings
        """
        result = await self.db.execute(
            select(EpisodeStatusMapping).order_by(EpisodeStatusMapping.display_status)
        )
        mappings = result.scalars().all()
        return [
            {
                'db_status': m.db_status,
                'display_status': m.display_status,
                'icon': m.icon,
                'color': m.color,
                'description': m.description
            }
            for m in mappings
        ]
```

#### EpisodeService Updates
```python
class EpisodeService:
    """Existing service - add new methods"""

    async def get_recent_episodes(
        self,
        user_id: int,
        limit: int = 5
    ) -> Dict:
        """
        Get recent episodes for user across all their podcasts.

        Args:
            user_id: User ID from JWT token
            limit: Maximum number of episodes to return

        Returns:
            Dict with 'total' count and 'items' list

        Raises:
            ValueError: If user_id invalid
        """
        # Build query with JOINs
        query = (
            select(
                Episode,
                Podcast.title.label('podcast_title'),
                Podcast.podcast_id.label('podcast_id'),
                Podcast.cover_image,
                EpisodeStatusMapping.display_status,
                EpisodeStatusMapping.icon.label('status_icon'),
                EpisodeStatusMapping.color.label('status_color')
            )
            .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
            .outerjoin(
                EpisodeStatusMapping,
                Episode.status == EpisodeStatusMapping.db_status
            )
            .where(Podcast.user_id == user_id)
            .order_by(Episode.created_date.desc())
            .limit(limit)
        )

        result = await self.db.execute(query)
        rows = result.all()

        # Count total episodes
        count_query = (
            select(func.count(Episode.episode_id))
            .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
            .where(Podcast.user_id == user_id)
        )
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()

        # Build response
        items = []
        for row in rows:
            episode, podcast_title, podcast_id, cover_image, display_status, icon, color = row

            # Generate podcast cover URL if cover exists
            podcast_cover_url = f"/api/v1/podcasts/{podcast_id}/cover" if cover_image else None

            items.append({
                'episode_id': episode.episode_id,
                'podcast_id': podcast_id,
                'podcast_title': podcast_title,
                'podcast_cover_url': podcast_cover_url,
                'episode_number': episode.episode_number,
                'title': episode.title,
                'description': episode.description,
                'status': episode.status,
                'display_status': display_status or episode.status,  # Fallback to db_status
                'status_icon': icon,
                'status_color': color,
                'audio_file_path': episode.audio_file_path,
                'audio_duration_seconds': episode.audio_duration_seconds,
                'total_cost_usd': float(episode.total_cost_usd),
                'created_date': episode.created_date.isoformat(),
                'completed_date': episode.completed_date.isoformat() if episode.completed_date else None,
                'published_date': episode.published_date.isoformat() if episode.published_date else None
            })

        return {
            'total': total,
            'items': items
        }

    async def get_all_episodes_filtered(
        self,
        user_id: int,
        page: int = 1,
        per_page: int = 20,
        podcast_id: Optional[int] = None,
        status: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None
    ) -> Dict:
        """
        Get all episodes for user with filtering and pagination.

        Args:
            user_id: User ID from JWT token
            page: Page number (1-indexed)
            per_page: Results per page
            podcast_id: Optional filter by podcast
            status: Optional filter by status
            date_from: Optional filter by created_date >= this date
            date_to: Optional filter by created_date <= this date

        Returns:
            Dict with total, page, per_page, items

        Raises:
            ValueError: If filters invalid
        """
        # Similar implementation to get_recent_episodes but with filters
        # and pagination logic
        pass  # Implementation follows same pattern as get_recent_episodes
```

---

### 8.2 Frontend Implementation

Not applicable - covered in F056-Frontend design document.

---

### 8.3 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Step 1: RED (Write Failing Test)**
```python
@pytest.mark.asyncio
async def test_get_recent_episodes_returns_podcast_info(db_session, sample_user):
    """Test that recent episodes include podcast title and cover"""
    service = EpisodeService(db_session)

    result = await service.get_recent_episodes(sample_user.user_id, limit=5)

    assert len(result["items"]) > 0
    assert result["items"][0]["podcast_title"] is not None
    assert result["items"][0]["podcast_cover_url"] is not None
    # Test fails - method doesn't exist yet
```

**Step 2: GREEN (Minimal Code to Pass)**
```python
async def get_recent_episodes(self, user_id: int, limit: int = 5) -> Dict:
    # Minimal query to pass test
    return {"total": 0, "items": []}
```

**Step 3: REFACTOR (Real Implementation)**
```python
async def get_recent_episodes(self, user_id: int, limit: int = 5) -> Dict:
    # Full implementation with JOIN, status mapping, etc.
    # Tests still pass
```

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [x] Deployment causes production errors
- [x] Database migration fails
- [x] Performance degrades significantly
- [x] Security vulnerability discovered

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Rollback Database Migration**
```bash
# Rollback migration
cd backend
alembic downgrade -1

# Verify rollback successful
alembic current
```

**Step 3: Restore Seed Data (if needed)**
```bash
# Run rollback seed SQL
psql -d podforger < database/seed/F056_rollback.sql
```

**Step 4: Verify Application**
```bash
# Check application health
curl http://localhost:8000/health

# Test existing endpoints still work
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/podcasts
```

---

### 9.2 Rollback Testing

- [ ] Rollback procedure documented above
- [ ] Rollback tested in staging environment
- [ ] Migration downgrade() tested
- [ ] Team notified of rollback procedure

---

## 10. Acceptance Criteria

All criteria must be met for feature to be considered complete:

### Functional Criteria
- [ ] User can fetch their recent 5 episodes via API
- [ ] Recent episodes include podcast title and cover image
- [ ] Recent episodes include display_status, status_icon, status_color
- [ ] User can fetch all episodes with pagination
- [ ] User can filter episodes by podcast_id
- [ ] User can filter episodes by status
- [ ] User can filter episodes by date range
- [ ] Pagination works correctly (page, per_page, total)
- [ ] User can check if they have podcasts (for empty state logic)
- [ ] Status mappings work for all 11 episode statuses
- [ ] Error messages displayed for invalid inputs

### Technical Criteria
- [ ] All API endpoints return correct status codes
- [ ] Database schema matches design (episode_status_mappings table)
- [ ] Seed data loads correctly (11 status mappings)
- [ ] No SQL injection vulnerabilities
- [ ] User authorization enforced (can only see own episodes)
- [ ] Performance targets met (< 200ms for recent, < 500ms for filtered)

### Testing Criteria
- [ ] All unit tests pass (18+ test cases)
- [ ] All integration tests pass (8+ test cases)
- [ ] Test coverage ≥ 85%
- [ ] Manual testing completed

---

## 11. Definition of Done

All items must be checked before feature is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85% (verified with coverage report)
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation ✅
- [ ] This design document complete
- [ ] API changes documented in `docs/api-design.md`
- [ ] DB changes documented in `docs/db_datamodel.md`
- [ ] Code comments added for complex logic
- [ ] Docstrings added for all public functions

### Database ✅
- [ ] Alembic migration created and tested
- [ ] Migration rollback (`downgrade`) tested
- [ ] `docs/db_datamodel.md` updated with episode_status_mappings table
- [ ] Test database schema updated
- [ ] Seed data created and tested (F056_seed.sql)

### API Alignment ✅
- [ ] Backend endpoints implemented
- [ ] `docs/api-design.md` documents all 3 endpoints
- [ ] Request/response schemas match design doc
- [ ] Frontend URLs will match backend URLs (verified in F056-Frontend)

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Feature works in test environment
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met
- [ ] Security requirements met

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F056-backend-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F056-backend-review-prompt.md`
- **Agent Launch**: `docs/prompts/F056-agent-launch.md`
- **Frontend Design**: `docs/design/F056-Recent-Episodes-Frontend.md`
- **Implementation Report**: `docs/reports/F056-backend-implementation-report.md` (generated during implementation)
- **Code Review Report**: `docs/reports/F056-backend-code-review-report.md` (generated during review)

### Related Features
- **Depends On**: DD-F004 (Podcast Creation Wizard - podcasts.cover_image)
- **Blocks**: F056-Frontend (frontend needs these API endpoints)
- **Related**: DD-12 (Episode Management API - extends existing endpoints)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F056-recent-episodes-backend`
- **Git Commits**: TBD

---

**Document End**
