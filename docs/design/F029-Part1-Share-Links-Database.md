# F029-Part1 - Direct Share Links for Episodes (Database Schema & Backend Core)

**Feature ID**: F029-Part1
**Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Development Team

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

Part 1 implements the foundational database schema and backend core functionality for generating shareable URLs for individual podcast episodes. This includes adding share token fields to the `episodes` table, creating the `ShareLinkService` for token generation and validation, and exposing authenticated API endpoints for creating and revoking share links.

This is the **foundation** for F029's complete Direct Share Links feature. Parts 2 and 3 will build on this foundation to add public APIs and frontend UI.

### Feature ID
- **ID**: F029-Part1
- **Phase**: Phase 2 - Frontend & Admin UI
- **Priority**: HIGH
- **Effort Estimate**: Medium (1-2 days)

### Dependencies
- **Depends On**:
  - None (foundational implementation)
- **Blocks**:
  - F029-Part2: Public Episode API & Player Metadata (requires share tokens in database)
  - F029-Part3: Frontend Share UI & Embedded Player (requires backend APIs)

### Affected Modules
Check all that apply:
- [x] Backend (Python/FastAPI)
- [ ] Frontend (Next.js/React)
- [x] Database (PostgreSQL)
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Functional Requirements**: `docs/design/Future_Enhancements_Phase2_overview.md`
- **API Design**: `docs/api-design.md` (Section: Episode Sharing)
- **Database Schema**: `docs/db_datamodel.md` (episodes table)

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified (complete sections below)

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2025_11_09_1400_f029_part1_add_episode_share_fields.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
Add share link functionality fields to the `episodes` table to support generating unique shareable URLs for completed episodes. Includes share token generation, enable/disable flag, creation timestamp, and analytics tracking (view count and last access time).

#### Migration SQL (upgrade)
```sql
-- Add share link fields to episodes table
ALTER TABLE episodes
  ADD COLUMN share_token VARCHAR(100) UNIQUE DEFAULT NULL,
  ADD COLUMN share_enabled BOOLEAN NOT NULL DEFAULT FALSE,
  ADD COLUMN share_created_at TIMESTAMP WITH TIME ZONE DEFAULT NULL,
  ADD COLUMN share_view_count INTEGER NOT NULL DEFAULT 0,
  ADD COLUMN share_last_accessed_at TIMESTAMP WITH TIME ZONE DEFAULT NULL;

-- Create index for fast token lookup (public access will query by token)
CREATE INDEX idx_episodes_share_token ON episodes(share_token) WHERE share_token IS NOT NULL;

-- Create index for analytics queries (find most viewed shared episodes)
CREATE INDEX idx_episodes_share_enabled_views ON episodes(share_enabled, share_view_count DESC) WHERE share_enabled = TRUE;

-- Add check constraint to ensure share_token is unique when not null
-- Note: UNIQUE constraint already handles this, but documenting for clarity

-- Add check constraint to ensure share_created_at is set when share_enabled is true
-- Note: This will be enforced in application logic, not database constraint
```

#### Migration SQL (downgrade)
```sql
-- Remove indexes first
DROP INDEX IF EXISTS idx_episodes_share_enabled_views;
DROP INDEX IF EXISTS idx_episodes_share_token;

-- Remove columns
ALTER TABLE episodes
  DROP COLUMN IF EXISTS share_last_accessed_at,
  DROP COLUMN IF EXISTS share_view_count,
  DROP COLUMN IF EXISTS share_created_at,
  DROP COLUMN IF EXISTS share_enabled,
  DROP COLUMN IF EXISTS share_token;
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

**Table Name**: `episodes`

**Action**: [x] Modified Existing

**Schema Definition** (NEW FIELDS ONLY):
```sql
-- Existing episodes table with new share link fields
ALTER TABLE episodes ADD COLUMN (
    share_token VARCHAR(100) UNIQUE DEFAULT NULL,         -- Unique token for share URL (UUID4 format)
    share_enabled BOOLEAN NOT NULL DEFAULT FALSE,         -- Whether sharing is enabled for this episode
    share_created_at TIMESTAMP WITH TIME ZONE DEFAULT NULL, -- When share link was first created
    share_view_count INTEGER NOT NULL DEFAULT 0,          -- Number of times shared episode was viewed
    share_last_accessed_at TIMESTAMP WITH TIME ZONE DEFAULT NULL -- Last time someone accessed shared episode
);
```

**New Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| share_token | VARCHAR(100) | YES | NULL | Unique token for shareable URL (generated on demand, UUID4 format) |
| share_enabled | BOOLEAN | NO | FALSE | Whether sharing is currently enabled for this episode |
| share_created_at | TIMESTAMP WITH TIME ZONE | YES | NULL | Timestamp when share link was first created |
| share_view_count | INTEGER | NO | 0 | Number of times shared episode has been viewed (analytics) |
| share_last_accessed_at | TIMESTAMP WITH TIME ZONE | YES | NULL | Last time someone accessed the shared episode (analytics) |

**New Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_episodes_share_token | share_token | BTREE | Fast lookup of episodes by share token for public access |
| idx_episodes_share_enabled_views | share_enabled, share_view_count DESC | BTREE | Analytics queries for most viewed shared episodes (partial index, only enabled shares) |

**Foreign Keys**: (None added)

**Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| uq_episodes_share_token | UNIQUE | Ensures share_token is unique across all episodes (handled by UNIQUE modifier) |

**Business Rules** (enforced in application logic):
- Share token can only be generated for episodes with status='completed'
- Share token is generated once and persists until sharing is revoked
- When share_enabled is set to FALSE, share_token remains but link becomes inactive
- share_view_count is incremented atomically on each public access
- share_last_accessed_at is updated atomically on each public access

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [ ] Table count in header (no new tables)
- [x] Modified table section (episodes table)
- [x] Indexes section
- [ ] Foreign keys section (no new FKs)
- [ ] "Referenced By" section (no changes)

**Documentation Snippet** (copy this into db_datamodel.md under episodes table):
```markdown
#### Share Link Fields (F029-Part1)

**New Fields**:
- share_token (VARCHAR(100), UNIQUE, NULLABLE) - Unique token for shareable URL (UUID4 format, generated on demand)
- share_enabled (BOOLEAN, NOT NULL, DEFAULT FALSE) - Whether sharing is enabled for this episode
- share_created_at (TIMESTAMP WITH TIME ZONE, NULLABLE) - When share link was first created
- share_view_count (INTEGER, NOT NULL, DEFAULT 0) - Number of times shared episode was viewed
- share_last_accessed_at (TIMESTAMP WITH TIME ZONE, NULLABLE) - Last access timestamp for analytics

**New Indexes**:
- idx_episodes_share_token (share_token) - Fast lookup by share token for public access
- idx_episodes_share_enabled_views (share_enabled, share_view_count DESC) WHERE share_enabled=TRUE - Analytics queries

**Business Rules**:
- Share token only generated for episodes with status='completed'
- Share token persists even when share_enabled=FALSE (allows re-enabling without new URL)
- share_view_count incremented atomically on each public access
- share_last_accessed_at updated atomically on each public access
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [ ] Test fixtures updated to include new fields (optional fields, no changes needed)
- [ ] Test data factories created (ShareLinkFactory not needed, using Episode model)
- [x] Database session fixtures compatible with new schema (yes, backward compatible)

#### Test Database Schema Validation
- [ ] Tests run successfully against new schema
- [ ] Test data creation works with new fields
- [ ] Foreign key constraints work in tests (N/A, no new FKs)

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoints will be added/modified (complete sections below)

---

### 3.1 Endpoints Added/Modified

#### **Endpoint 1**: Generate Share Link

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **Backend URL** | `/api/v1/episodes/{episode_id}/share` |
| **Frontend URL** | `/api/v1/episodes/{episode_id}/share` |
| **Authentication** | Required (JWT token) |
| **Authorization** | Episode must belong to authenticated user |

**Request Schema**:
```json
{}
```
*(Empty body - share link generation is triggered by POST request)*

**Response Schema (Success - 201 Created)**:
```json
{
  "episode_id": 123,
  "share_token": "a1b2c3d4-e5f6-4789-a012-3456789abcde",
  "share_url": "https://podforger.com/share/a1b2c3d4-e5f6-4789-a012-3456789abcde",
  "share_enabled": true,
  "share_created_at": "2025-11-09T14:30:00Z",
  "share_view_count": 0,
  "message": "Share link created successfully"
}
```

**Response Schema (Success - 200 OK if already exists)**:
```json
{
  "episode_id": 123,
  "share_token": "existing-token-uuid",
  "share_url": "https://podforger.com/share/existing-token-uuid",
  "share_enabled": true,
  "share_created_at": "2025-11-08T10:00:00Z",
  "share_view_count": 42,
  "message": "Share link already exists"
}
```

**Response Schema (Error)**:
```json
{
  "detail": "Episode not found or does not belong to user"
}
```

**Status Codes**:
- `201 Created` - Share link created successfully (new)
- `200 OK` - Share link already exists (returns existing)
- `400 Bad Request` - Episode status is not 'completed'
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - Episode does not belong to user
- `404 Not Found` - Episode not found

**Business Logic**:
1. Validate user is authenticated
2. Fetch episode by episode_id
3. Verify episode belongs to authenticated user (episode.podcast.user_id == user.id)
4. Verify episode status is 'completed' (only completed episodes can be shared)
5. If share_token already exists and share_enabled=TRUE:
   - Return existing share link (200 OK)
6. If share_token exists but share_enabled=FALSE:
   - Set share_enabled=TRUE
   - Return existing share link with updated status (200 OK)
7. If share_token is NULL:
   - Generate new UUID4 token
   - Set share_token, share_enabled=TRUE, share_created_at=now()
   - Save to database
   - Return new share link (201 Created)
8. Construct full share URL: `{BASE_URL}/share/{share_token}`

---

#### **Endpoint 2**: Revoke Share Link

| Attribute | Value |
|-----------|-------|
| **Method** | DELETE |
| **Backend URL** | `/api/v1/episodes/{episode_id}/share` |
| **Frontend URL** | `/api/v1/episodes/{episode_id}/share` |
| **Authentication** | Required (JWT token) |
| **Authorization** | Episode must belong to authenticated user |

**Request Schema**:
```json
{}
```
*(Empty body - revocation triggered by DELETE request)*

**Response Schema (Success)**:
```json
{
  "episode_id": 123,
  "share_enabled": false,
  "message": "Share link revoked successfully"
}
```

**Response Schema (Error)**:
```json
{
  "detail": "Episode not found or does not belong to user"
}
```

**Status Codes**:
- `200 OK` - Share link revoked successfully
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - Episode does not belong to user
- `404 Not Found` - Episode not found

**Business Logic**:
1. Validate user is authenticated
2. Fetch episode by episode_id
3. Verify episode belongs to authenticated user
4. Set share_enabled=FALSE
5. Save to database
6. Return success message
7. **Note**: share_token is NOT deleted, only disabled (allows re-enabling with same URL)

---

#### **Endpoint 3**: Get Share Link Status

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/episodes/{episode_id}/share` |
| **Frontend URL** | `/api/v1/episodes/{episode_id}/share` |
| **Authentication** | Required (JWT token) |
| **Authorization** | Episode must belong to authenticated user |

**Request Schema**: N/A (GET request)

**Response Schema (Success - Share Link Exists)**:
```json
{
  "episode_id": 123,
  "share_token": "a1b2c3d4-e5f6-4789-a012-3456789abcde",
  "share_url": "https://podforger.com/share/a1b2c3d4-e5f6-4789-a012-3456789abcde",
  "share_enabled": true,
  "share_created_at": "2025-11-09T14:30:00Z",
  "share_view_count": 42,
  "share_last_accessed_at": "2025-11-09T16:00:00Z"
}
```

**Response Schema (Success - No Share Link)**:
```json
{
  "episode_id": 123,
  "share_token": null,
  "share_url": null,
  "share_enabled": false,
  "share_created_at": null,
  "share_view_count": 0,
  "share_last_accessed_at": null
}
```

**Response Schema (Error)**:
```json
{
  "detail": "Episode not found or does not belong to user"
}
```

**Status Codes**:
- `200 OK` - Share link status returned
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - Episode does not belong to user
- `404 Not Found` - Episode not found

**Business Logic**:
1. Validate user is authenticated
2. Fetch episode by episode_id
3. Verify episode belongs to authenticated user
4. Return share link information (or null if no share link exists)

---

### 3.2 Frontend/Backend URL Alignment Verification

**Verification Checklist**:
- [x] Backend URL matches frontend URL exactly
- [x] Path parameters consistent (`{episode_id}`)
- [x] Query parameters documented (N/A)
- [x] Request/response schemas match on both sides

**URL Comparison Table**:
| Backend URL | Frontend URL | Match? |
|-------------|--------------|--------|
| POST /api/v1/episodes/{episode_id}/share | POST /api/v1/episodes/{episode_id}/share | ✅ |
| DELETE /api/v1/episodes/{episode_id}/share | DELETE /api/v1/episodes/{episode_id}/share | ✅ |
| GET /api/v1/episodes/{episode_id}/share | GET /api/v1/episodes/{episode_id}/share | ✅ |

---

### 3.3 docs/api-design.md Update

**Sections to Update**:
- [x] Endpoint list (add episode sharing endpoints)
- [x] Endpoint documentation (full details)
- [x] Request/response examples
- [x] Error response documentation
- [x] Authentication/authorization requirements

**Documentation Snippet** (copy this into api-design.md):
```markdown
### Episode Sharing (F029-Part1)

#### POST /api/v1/episodes/{episode_id}/share

**Description**: Generate a shareable link for a completed episode

**Authentication**: Required (JWT token)

**Authorization**: Episode must belong to authenticated user

**Path Parameters**:
- `episode_id` (integer): The ID of the episode to share

**Request Body**: None

**Response (201 Created - New Share Link)**:
```json
{
  "episode_id": 123,
  "share_token": "a1b2c3d4-e5f6-4789-a012-3456789abcde",
  "share_url": "https://podforger.com/share/a1b2c3d4-e5f6-4789-a012-3456789abcde",
  "share_enabled": true,
  "share_created_at": "2025-11-09T14:30:00Z",
  "share_view_count": 0,
  "message": "Share link created successfully"
}
```

**Response (200 OK - Existing Share Link)**:
```json
{
  "episode_id": 123,
  "share_token": "existing-token",
  "share_url": "https://podforger.com/share/existing-token",
  "share_enabled": true,
  "share_created_at": "2025-11-08T10:00:00Z",
  "share_view_count": 42,
  "message": "Share link already exists"
}
```

**Errors**:
- 400: Episode status is not 'completed'
- 401: Not authenticated
- 403: Episode does not belong to user
- 404: Episode not found

---

#### DELETE /api/v1/episodes/{episode_id}/share

**Description**: Revoke a shareable link for an episode

**Authentication**: Required (JWT token)

**Authorization**: Episode must belong to authenticated user

**Path Parameters**:
- `episode_id` (integer): The ID of the episode

**Request Body**: None

**Response (200 OK)**:
```json
{
  "episode_id": 123,
  "share_enabled": false,
  "message": "Share link revoked successfully"
}
```

**Errors**:
- 401: Not authenticated
- 403: Episode does not belong to user
- 404: Episode not found

---

#### GET /api/v1/episodes/{episode_id}/share

**Description**: Get share link status and analytics for an episode

**Authentication**: Required (JWT token)

**Authorization**: Episode must belong to authenticated user

**Path Parameters**:
- `episode_id` (integer): The ID of the episode

**Request Body**: None

**Response (200 OK - With Share Link)**:
```json
{
  "episode_id": 123,
  "share_token": "a1b2c3d4-e5f6-4789-a012-3456789abcde",
  "share_url": "https://podforger.com/share/a1b2c3d4-e5f6-4789-a012-3456789abcde",
  "share_enabled": true,
  "share_created_at": "2025-11-09T14:30:00Z",
  "share_view_count": 42,
  "share_last_accessed_at": "2025-11-09T16:00:00Z"
}
```

**Response (200 OK - No Share Link)**:
```json
{
  "episode_id": 123,
  "share_token": null,
  "share_url": null,
  "share_enabled": false,
  "share_created_at": null,
  "share_view_count": 0,
  "share_last_accessed_at": null
}
```

**Errors**:
- 401: Not authenticated
- 403: Episode does not belong to user
- 404: Episode not found
```

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **NO** - No seed data required (share links generated dynamically by users)

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/services/test_share_link_service.py`

**Test Cases Required**:

#### ShareLinkService Tests (15 tests)

1. **test_generate_share_link_for_completed_episode**
   - Create episode with status='completed'
   - Call generate_share_link(episode_id)
   - Verify share_token is UUID4 format
   - Verify share_enabled=True
   - Verify share_created_at is set
   - Verify share_url is correct format

2. **test_generate_share_link_returns_existing_token**
   - Create episode with existing share_token
   - Call generate_share_link(episode_id)
   - Verify returns existing token (not new one)
   - Verify share_view_count unchanged

3. **test_generate_share_link_fails_for_non_completed_episode**
   - Create episode with status='pending'
   - Call generate_share_link(episode_id)
   - Verify raises ValueError (only completed episodes can be shared)

4. **test_generate_share_link_enables_disabled_share**
   - Create episode with share_token but share_enabled=False
   - Call generate_share_link(episode_id)
   - Verify share_enabled set to True
   - Verify share_token unchanged (same token reused)

5. **test_get_episode_by_share_token_success**
   - Create episode with share_token and share_enabled=True
   - Call get_episode_by_share_token(token)
   - Verify returns correct episode

6. **test_get_episode_by_share_token_fails_if_disabled**
   - Create episode with share_token but share_enabled=False
   - Call get_episode_by_share_token(token)
   - Verify returns None (disabled shares not accessible)

7. **test_get_episode_by_share_token_fails_for_invalid_token**
   - Call get_episode_by_share_token("invalid-token")
   - Verify returns None

8. **test_revoke_share_link_success**
   - Create episode with active share link
   - Call revoke_share_link(episode_id)
   - Verify share_enabled=False
   - Verify share_token still exists (not deleted)

9. **test_revoke_share_link_idempotent**
   - Create episode with share_enabled=False
   - Call revoke_share_link(episode_id)
   - Verify no error (idempotent operation)

10. **test_track_share_view_increments_count**
    - Create episode with share_view_count=5
    - Call track_share_view(share_token)
    - Verify share_view_count=6

11. **test_track_share_view_updates_last_accessed**
    - Create episode with share_last_accessed_at=None
    - Call track_share_view(share_token)
    - Verify share_last_accessed_at is set to current time

12. **test_track_share_view_is_atomic**
    - Concurrent test: 10 threads call track_share_view(token)
    - Verify share_view_count incremented by exactly 10 (no race condition)

13. **test_share_token_is_unique_across_episodes**
    - Create 2 episodes
    - Generate share links for both
    - Verify share_tokens are different

14. **test_share_url_construction**
    - Create episode with share_token
    - Call get_share_url(episode_id)
    - Verify URL format: https://podforger.com/share/{token}

15. **test_get_share_link_status**
    - Create episode with share link
    - Call get_share_link_status(episode_id)
    - Verify returns all share link fields

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/api/test_episode_sharing_api.py`

**Test Cases Required**:

#### API Integration Tests (10 tests)

1. **test_post_create_share_link_success**
   - POST /api/v1/episodes/{id}/share
   - Verify 201 Created
   - Verify response contains share_token and share_url
   - Verify database updated correctly

2. **test_post_create_share_link_returns_existing**
   - Episode already has share link
   - POST /api/v1/episodes/{id}/share
   - Verify 200 OK
   - Verify returns existing token

3. **test_post_create_share_link_requires_authentication**
   - POST /api/v1/episodes/{id}/share without token
   - Verify 401 Unauthorized

4. **test_post_create_share_link_requires_ownership**
   - User A creates episode
   - User B tries POST /api/v1/episodes/{id}/share
   - Verify 403 Forbidden

5. **test_post_create_share_link_requires_completed_status**
   - Episode has status='pending'
   - POST /api/v1/episodes/{id}/share
   - Verify 400 Bad Request

6. **test_delete_revoke_share_link_success**
   - Episode has active share link
   - DELETE /api/v1/episodes/{id}/share
   - Verify 200 OK
   - Verify share_enabled=False in database

7. **test_delete_revoke_share_link_requires_authentication**
   - DELETE /api/v1/episodes/{id}/share without token
   - Verify 401 Unauthorized

8. **test_delete_revoke_share_link_requires_ownership**
   - User A creates episode with share link
   - User B tries DELETE /api/v1/episodes/{id}/share
   - Verify 403 Forbidden

9. **test_get_share_link_status_success**
   - GET /api/v1/episodes/{id}/share
   - Verify 200 OK
   - Verify response contains share link data

10. **test_get_share_link_status_returns_null_if_not_shared**
    - Episode has no share link
    - GET /api/v1/episodes/{id}/share
    - Verify 200 OK
    - Verify share_token=null, share_enabled=false

---

### 5.3 Frontend Tests (if applicable)

**N/A** - Part 1 is backend-only. Frontend tests will be in Part 3.

---

### 5.4 E2E Tests (if applicable)

**N/A** - Part 1 is backend-only. E2E tests will be in Part 3.

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes (all endpoints)
- [x] **Authorization Required**: Episode ownership validation
- [x] **Input Validation**: Episode ID, episode status
- [x] **Output Sanitization**: N/A (no user-generated content in responses)

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| episode_id (path param) | Must be positive integer, must exist in database |
| episode.status | Must be 'completed' to generate share link |
| episode.podcast.user_id | Must match authenticated user ID (authorization) |

**Validation Implementation**:
```python
from pydantic import BaseModel, Field, validator

class ShareLinkCreateRequest(BaseModel):
    """No request body needed, but episode is validated in service"""
    pass

# Validation in service layer
async def generate_share_link(episode_id: int, user: User) -> ShareLinkResponse:
    episode = await get_episode_by_id(episode_id)

    if not episode:
        raise HTTPException(404, "Episode not found")

    if episode.podcast.user_id != user.user_id:
        raise HTTPException(403, "Episode does not belong to user")

    if episode.status != "completed":
        raise HTTPException(400, "Only completed episodes can be shared")

    # Proceed with share link generation
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy ORM (parameterized)
- [x] **XSS Prevention**: N/A (no user input rendered in HTML)
- [x] **CSRF Prevention**: N/A (stateless JWT authentication)
- [x] **Authentication**: JWT tokens validated on all endpoints
- [x] **Authorization**: Episode ownership verified before any operation
- [x] **Secrets Management**: No secrets involved in this feature
- [ ] **Rate Limiting**: Will be added in F022 (Rate Limiting feature)
- [x] **HTTPS Only**: Enforced in production (nginx configuration)

**Additional Security Measures**:
- Share tokens use UUID4 format (cryptographically random, 122 bits of entropy)
- Share tokens are not sequential or predictable
- Disabled shares (share_enabled=FALSE) cannot be accessed publicly
- Episode ownership verified on every authenticated request

---

### 6.3 Security Scanning

**Tools to Run**:
- [ ] `bandit -r backend/app/services/share_link_service.py`
- [ ] `bandit -r backend/app/api/v1/episodes.py` (share endpoints)
- [ ] Manual review of authorization logic

**Expected Result**: No HIGH or CRITICAL severity issues

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| API Response Time (p95) | < 200ms | API monitoring |
| Database Query Time (share token lookup) | < 50ms | Query EXPLAIN |
| Share link generation | < 100ms | Service benchmarking |
| Atomic increment (view count) | < 10ms | Database monitoring |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] Index on share_token for fast lookups (idx_episodes_share_token)
- [x] Partial index on share_enabled for analytics queries
- [x] No N+1 queries (single query to fetch episode with podcast and user)
- [x] Atomic increment for share_view_count (prevents race conditions)

**Optimized Query Examples**:
```sql
-- Fast lookup by share token (uses idx_episodes_share_token)
SELECT * FROM episodes WHERE share_token = 'a1b2c3d4-...';

-- Atomic increment of view count (prevents race conditions)
UPDATE episodes SET
  share_view_count = share_view_count + 1,
  share_last_accessed_at = NOW()
WHERE share_token = 'a1b2c3d4-...';

-- Analytics query (uses idx_episodes_share_enabled_views)
SELECT * FROM episodes
WHERE share_enabled = TRUE
ORDER BY share_view_count DESC
LIMIT 10;
```

---

### 7.2 Caching Strategy

**Caching Needed**: [ ] Yes [x] No (for Part 1)

**Rationale**: Share link generation is infrequent (typically once per episode). Public access caching will be handled in Part 2 (public API endpoints).

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:
- `backend/app/services/share_link_service.py` - NEW (Business logic for share links)
- `backend/app/schemas/episode_sharing.py` - NEW (Pydantic schemas for share API)
- `backend/app/api/v1/episodes.py` - MODIFIED (Add share endpoints)
- `backend/app/models/episode.py` - MODIFIED (Add share fields - after migration)
- `backend/alembic/versions/2025_11_09_1400_f029_part1_*.py` - NEW (Migration)

**Key Functions/Classes**:

#### ShareLinkService
```python
class ShareLinkService:
    """Service for managing episode share links"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def generate_share_link(
        self,
        episode_id: int,
        user: User
    ) -> ShareLinkResponse:
        """
        Generate a shareable link for an episode.

        If episode already has a share link, returns existing link.
        If share was previously disabled, re-enables it.

        Args:
            episode_id: ID of the episode to share
            user: Authenticated user (must own the episode)

        Returns:
            ShareLinkResponse with share_token and share_url

        Raises:
            HTTPException(404): Episode not found
            HTTPException(403): Episode does not belong to user
            HTTPException(400): Episode status is not 'completed'
        """
        # Implementation

    async def get_episode_by_share_token(
        self,
        share_token: str
    ) -> Optional[Episode]:
        """
        Get episode by share token.

        Only returns episode if share is enabled.

        Args:
            share_token: The share token to lookup

        Returns:
            Episode object if found and enabled, None otherwise
        """
        # Implementation

    async def revoke_share_link(
        self,
        episode_id: int,
        user: User
    ) -> dict:
        """
        Revoke (disable) a share link.

        Share token is not deleted, only disabled.

        Args:
            episode_id: ID of the episode
            user: Authenticated user (must own the episode)

        Returns:
            Dict with success message

        Raises:
            HTTPException(404): Episode not found
            HTTPException(403): Episode does not belong to user
        """
        # Implementation

    async def track_share_view(
        self,
        share_token: str
    ) -> None:
        """
        Track a view of a shared episode.

        Atomically increments share_view_count and updates share_last_accessed_at.

        Args:
            share_token: The share token
        """
        # Implementation (atomic UPDATE query)

    async def get_share_link_status(
        self,
        episode_id: int,
        user: User
    ) -> ShareLinkResponse:
        """
        Get share link status and analytics.

        Args:
            episode_id: ID of the episode
            user: Authenticated user (must own the episode)

        Returns:
            ShareLinkResponse with all share link data

        Raises:
            HTTPException(404): Episode not found
            HTTPException(403): Episode does not belong to user
        """
        # Implementation
```

---

### 8.2 Frontend Implementation

**N/A** - Part 1 is backend-only. Frontend implementation in Part 3.

---

### 8.3 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Step 1: RED (Write Failing Test)**
```python
def test_generate_share_link_for_completed_episode(test_db, sample_user, sample_episode):
    """Test share link generation for completed episode"""
    # Arrange
    service = ShareLinkService(test_db)
    sample_episode.status = "completed"
    test_db.add(sample_episode)
    await test_db.commit()

    # Act
    result = await service.generate_share_link(sample_episode.episode_id, sample_user)

    # Assert
    assert result.share_token is not None
    assert result.share_enabled is True
    assert result.share_created_at is not None
    assert "podforger.com/share/" in result.share_url
```

**Step 2: GREEN (Minimal Code to Pass)**
```python
async def generate_share_link(self, episode_id: int, user: User) -> ShareLinkResponse:
    import uuid
    episode = await self.db.get(Episode, episode_id)

    if not episode or episode.podcast.user_id != user.user_id:
        raise HTTPException(403)

    if episode.status != "completed":
        raise HTTPException(400)

    if not episode.share_token:
        episode.share_token = str(uuid.uuid4())
        episode.share_enabled = True
        episode.share_created_at = datetime.utcnow()
        await self.db.commit()

    return ShareLinkResponse(
        episode_id=episode.episode_id,
        share_token=episode.share_token,
        share_url=f"https://podforger.com/share/{episode.share_token}",
        share_enabled=episode.share_enabled,
        share_created_at=episode.share_created_at,
        share_view_count=episode.share_view_count
    )
```

**Step 3: REFACTOR (Improve Code)**
- Add proper error messages
- Extract URL construction to config
- Add logging
- Optimize database queries
- Tests still pass

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [ ] Deployment causes production errors
- [ ] Database migration fails
- [ ] Performance degrades significantly
- [ ] Security vulnerability discovered

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin claude/f029-share-links-documentation-*
```

**Step 2: Rollback Database Migration**
```bash
# Rollback migration
cd backend
alembic downgrade -1

# Verify rollback successful
alembic current
```

**Step 3: Verify Application**
```bash
# Check application health
curl http://localhost:8000/health

# Run smoke tests
pytest tests/smoke/ -v
```

**Step 4: Clear Cache (if applicable)**
Not needed for Part 1 (no caching implemented)

---

### 9.2 Rollback Testing

- [ ] Rollback procedure documented above
- [ ] Rollback tested in staging environment
- [ ] Migration downgrade tested
- [ ] Team notified of rollback procedure

---

## 10. Acceptance Criteria

All criteria must be met for feature to be considered complete:

### Functional Criteria
- [ ] User can generate a share link for a completed episode
- [ ] Share link uses unique UUID4 token
- [ ] Share link can be revoked (disabled)
- [ ] Share link can be re-enabled without changing URL
- [ ] Share view count increments on each access (Part 2)
- [ ] Only completed episodes can be shared
- [ ] Only episode owner can generate/revoke share links
- [ ] API returns appropriate error messages for invalid requests

### Technical Criteria
- [ ] All API endpoints return correct status codes
- [ ] Database schema matches design
- [ ] Indexes created for performance
- [ ] No console errors or warnings
- [ ] No security vulnerabilities
- [ ] Performance targets met (<200ms API response time)

### Testing Criteria
- [ ] All unit tests pass (15+ tests)
- [ ] All integration tests pass (10+ tests)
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

### Database (if applicable) ✅
- [ ] Alembic migration created and tested
- [ ] Migration rollback (`downgrade`) tested
- [ ] `docs/db_datamodel.md` updated with new schema
- [ ] Test database schema updated

### API Alignment (if applicable) ✅
- [ ] Backend endpoints documented in `docs/api-design.md`
- [ ] Request/response schemas documented
- [ ] OpenAPI schema validated

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met
- [ ] Security requirements met

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F029-Part1-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F029-Part1-review-prompt.md`
- **Agent Launch**: `docs/prompts/F029-Part1-agent-launch.md`
- **Implementation Report**: `docs/reports/F029-Part1-implementation-report.md` (generated)
- **Code Review Report**: `docs/reports/F029-Part1-code-review-report.md` (generated)

### Related Features
- **Depends On**: None
- **Blocks**: F029-Part2, F029-Part3
- **Related**: F022 (Rate Limiting - will protect share endpoints)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F029-Part1-share-links-database`
- **Git Commits**: TBD

---

**Document End**
