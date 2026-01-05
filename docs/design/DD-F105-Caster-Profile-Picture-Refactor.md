# F105 - Caster Profile Picture Refactor

**Feature ID**: F105
**Version**: 1.0
**Last Updated**: 2026-01-05
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Sergio Gaspar
**Workflow**: Workflow A - Full Pipeline (database schema changes)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow A - Full Pipeline (database schema changes + API changes)
- **Agent Responsible**: Design Architect Agent (Phase 1)
- **Contract-First Development**: OpenAPI contracts updated for schema changes
- **Expected Outputs**:
  - This design document
  - Alembic migration for database changes
  - Updated `docs/db_datamodel.md`
  - Updated `docs/api-design.md`

**Reference Documents**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A Specification: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`
- Agent Prompts: `docs/prompts/agents/`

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

This feature refactors how caster profile pictures (avatars) are stored in PodForger. Currently, caster avatars are stored as binary data (BYTEA) directly in the database, which complicates management and environment migrations. This change moves profile pictures to filesystem storage in `frontend/public/assets/caster_pics/` with only the filename stored in the database.

Additionally, this feature removes unused fields from the database:
- `avatar` and `avatar_content_type` from `casters` table
- `avatar`, `avatar_content_type`, `voice_sample`, and `voice_sample_content_type` from `casters_ref` table

Voice samples are already stored as files (referenced by `voice_filename`), so removing these binary fields aligns the avatar storage pattern with the existing voice sample pattern.

### Feature ID
- **ID**: F105
- **Phase**: Phase 5 (Polish)
- **Priority**: MEDIUM
- **Effort Estimate**: Medium (2-4 days)

### Dependencies
- **Depends On**: None
- **Blocks**: None

### Affected Modules
Check all that apply:
- [x] Backend (Python/FastAPI)
- [x] Frontend (Next.js/React)
- [x] Database (PostgreSQL)
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Caster Model**: `backend/app/models/caster.py`
- **Caster Ref Model**: `backend/app/models/caster_ref.py`
- **Caster API**: `backend/app/api/v1/casters.py`
- **Caster Reference Service**: `backend/app/services/caster_reference_service.py`
- **Database Schema**: `docs/db_datamodel.md` (sections 2.4 casters, 2.5 casters_ref)
- **Frontend Component**: `frontend/components/podcasts/CasterDisplayCard.tsx`

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2026_01_05_1000_f105_caster_profile_pic_refactor.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
This migration:
1. Adds `profile_pic` column (VARCHAR(255)) to both `casters` and `casters_ref` tables
2. Removes `avatar` and `avatar_content_type` columns from `casters` table
3. Removes `avatar`, `avatar_content_type`, `voice_sample`, and `voice_sample_content_type` columns from `casters_ref` table
4. Removes associated CHECK constraints for content types

#### Migration SQL (upgrade)
```sql
-- Add profile_pic column to casters table
ALTER TABLE casters ADD COLUMN profile_pic VARCHAR(255) NULL;

-- Add profile_pic column to casters_ref table
ALTER TABLE casters_ref ADD COLUMN profile_pic VARCHAR(255) NULL;

-- Remove constraints from casters table
ALTER TABLE casters DROP CONSTRAINT IF EXISTS ck_casters_avatar_content_type;

-- Remove avatar columns from casters table
ALTER TABLE casters DROP COLUMN IF EXISTS avatar;
ALTER TABLE casters DROP COLUMN IF EXISTS avatar_content_type;

-- Remove constraints from casters_ref table
ALTER TABLE casters_ref DROP CONSTRAINT IF EXISTS ck_casters_ref_avatar_content_type;
ALTER TABLE casters_ref DROP CONSTRAINT IF EXISTS ck_casters_ref_voice_sample_content_type;

-- Remove avatar and voice_sample columns from casters_ref table
ALTER TABLE casters_ref DROP COLUMN IF EXISTS avatar;
ALTER TABLE casters_ref DROP COLUMN IF EXISTS avatar_content_type;
ALTER TABLE casters_ref DROP COLUMN IF EXISTS voice_sample;
ALTER TABLE casters_ref DROP COLUMN IF EXISTS voice_sample_content_type;

-- Add comment for documentation
COMMENT ON COLUMN casters.profile_pic IS 'Profile picture filename (stored in frontend/public/assets/caster_pics/)';
COMMENT ON COLUMN casters_ref.profile_pic IS 'Profile picture filename (stored in frontend/public/assets/caster_pics/)';
```

#### Migration SQL (downgrade)
```sql
-- Add back avatar columns to casters table
ALTER TABLE casters ADD COLUMN avatar BYTEA NULL;
ALTER TABLE casters ADD COLUMN avatar_content_type VARCHAR(50) NULL;

-- Add back constraint to casters table
ALTER TABLE casters ADD CONSTRAINT ck_casters_avatar_content_type
    CHECK (avatar_content_type IN ('image/jpeg', 'image/png', 'image/webp') OR avatar_content_type IS NULL);

-- Add back avatar and voice_sample columns to casters_ref table
ALTER TABLE casters_ref ADD COLUMN avatar BYTEA NULL;
ALTER TABLE casters_ref ADD COLUMN avatar_content_type VARCHAR(50) NULL;
ALTER TABLE casters_ref ADD COLUMN voice_sample BYTEA NULL;
ALTER TABLE casters_ref ADD COLUMN voice_sample_content_type VARCHAR(50) NULL;

-- Add back constraints to casters_ref table
ALTER TABLE casters_ref ADD CONSTRAINT ck_casters_ref_avatar_content_type
    CHECK (avatar_content_type IN ('image/jpeg', 'image/png', 'image/webp') OR avatar_content_type IS NULL);
ALTER TABLE casters_ref ADD CONSTRAINT ck_casters_ref_voice_sample_content_type
    CHECK (voice_sample_content_type IN ('audio/mpeg', 'audio/wav', 'audio/ogg') OR voice_sample_content_type IS NULL);

-- Remove profile_pic columns
ALTER TABLE casters DROP COLUMN IF EXISTS profile_pic;
ALTER TABLE casters_ref DROP COLUMN IF EXISTS profile_pic;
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

#### Table: `casters` (Modified)

**Action**: [x] Modified Existing

**Fields Changed**:
| Field | Change | Old Type | New Type | Description |
|-------|--------|----------|----------|-------------|
| profile_pic | ADDED | - | VARCHAR(255) | Filename of profile picture |
| avatar | REMOVED | BYTEA | - | Binary image data (removed) |
| avatar_content_type | REMOVED | VARCHAR(50) | - | MIME type for avatar (removed) |

**New Schema** (relevant fields only):
```sql
-- New field added
profile_pic VARCHAR(255) NULL  -- Filename only, e.g., 'john_smith.png'

-- Fields removed
-- avatar BYTEA NULL (REMOVED)
-- avatar_content_type VARCHAR(50) NULL (REMOVED)
```

**Constraints Removed**:
- `ck_casters_avatar_content_type`

---

#### Table: `casters_ref` (Modified)

**Action**: [x] Modified Existing

**Fields Changed**:
| Field | Change | Old Type | New Type | Description |
|-------|--------|----------|----------|-------------|
| profile_pic | ADDED | - | VARCHAR(255) | Filename of profile picture |
| avatar | REMOVED | BYTEA | - | Binary image data (removed) |
| avatar_content_type | REMOVED | VARCHAR(50) | - | MIME type for avatar (removed) |
| voice_sample | REMOVED | BYTEA | - | Binary audio data (removed - unused) |
| voice_sample_content_type | REMOVED | VARCHAR(50) | - | MIME type for voice sample (removed - unused) |

**New Schema** (relevant fields only):
```sql
-- New field added
profile_pic VARCHAR(255) NULL  -- Filename only, e.g., 'alex_sterling.png'

-- Fields removed
-- avatar BYTEA NULL (REMOVED)
-- avatar_content_type VARCHAR(50) NULL (REMOVED)
-- voice_sample BYTEA NULL (REMOVED)
-- voice_sample_content_type VARCHAR(50) NULL (REMOVED)
```

**Constraints Removed**:
- `ck_casters_ref_avatar_content_type`
- `ck_casters_ref_voice_sample_content_type`

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [ ] Modified table: `casters` section
- [ ] Modified table: `casters_ref` section
- [ ] Constraints section (remove old, no new)
- [ ] Notes section (update storage pattern description)

**Documentation Snippet for `casters` table**:
```markdown
#### Table: `casters`
- **Type**: Table
- **Description**: Podcast hosts and guests with voice configurations

**Fields**:
| Field              | Type                     | Nullable | Default           | Description                         |
|--------------------|--------------------------|----------|-------------------|-------------------------------------|
| caster_id          | INTEGER (PK)             | NO       | auto              | Primary key                         |
| podcast_id         | INTEGER (FK)             | NO       | auto              | Foreign key                         |
| caster_name        | VARCHAR(200)             | NO       | -                 | Caster display name                 |
| caster_bio         | TEXT                     | NO       | -                 | Caster biography (REQUIRED)         |
| role               | VARCHAR(50)              | NO       | -                 | Role: 'host' or 'guest'             |
| personality_traits | JSONB                    | YES      | NULL              | Personality traits (JSON object)    |
| expertise_areas    | TEXT[]                   | YES      | NULL              | Array of expertise areas            |
| voice_provider     | VARCHAR(50)              | NO       | -                 | Voice provider (e.g., 'vibevoice')  |
| voice_id           | VARCHAR(200)             | NO       | -                 | Voice ID from provider              |
| voice_filename     | VARCHAR(255)             | YES      | NULL              | Voice reference file for TTS        |
| voice_speed        | INTEGER                  | NO       | 100               | Voice speed (100 = normal)          |
| voice_pitch        | INTEGER                  | NO       | 100               | Voice pitch (100 = normal)          |
| language_code      | VARCHAR(10)              | NO       | 'en'              | Language code                       |
| is_active          | BOOLEAN                  | NO       | true              | Active status                       |
| created_date       | TIMESTAMP WITH TIME ZONE | NO       | now()             | Creation timestamp                  |
| caster_ref_id      | INTEGER (FK)             | YES      | NULL              | Optional reference to casters_ref   |
| profile_pic        | VARCHAR(255)             | YES      | NULL              | **[F105]** Profile picture filename |

**Notes**:
- ⚠️ **F105 Update**: Removed avatar/avatar_content_type columns. Profile pictures now stored as files in `frontend/public/assets/caster_pics/` with filename in profile_pic column.
```

**Documentation Snippet for `casters_ref` table**:
```markdown
#### Table: `casters_ref`
- **Type**: Table
- **Description**: Master caster templates for podcast wizard (DD-F004)

**Fields**:
| Field                     | Type                     | Nullable | Default           | Description                                |
|---------------------------|--------------------------|----------|-------------------|--------------------------------------------|
| caster_ref_id             | INTEGER (PK)             | NO       | auto              | Primary key                                |
| content_area_slug         | VARCHAR(50) (FK)         | NO       | -                 | Foreign key to content_areas               |
| caster_name               | VARCHAR(100)             | NO       | -                 | Display name (e.g., "Alex Thompson")       |
| caster_bio                | TEXT                     | NO       | -                 | Short biography describing the caster      |
| personality_traits        | JSONB                    | YES      | NULL              | Personality traits (JSON object)           |
| expertise_areas           | TEXT[]                   | YES      | NULL              | Array of expertise topics                  |
| voice_filename            | VARCHAR(255)             | NO       | -                 | Voice reference file for TTS               |
| language_code             | VARCHAR(10)              | NO       | 'en'              | ISO language code (default: 'en')          |
| profile_pic               | VARCHAR(255)             | YES      | NULL              | **[F105]** Profile picture filename        |
| is_active                 | BOOLEAN                  | NO       | true              | Whether caster is available for selection  |
| created_date              | TIMESTAMP WITH TIME ZONE | NO       | CURRENT_TIMESTAMP | Creation timestamp                         |
| updated_date              | TIMESTAMP WITH TIME ZONE | NO       | CURRENT_TIMESTAMP | Last update timestamp (auto-updated)       |

**Notes**:
- ⚠️ **F105 Update**: Removed avatar, avatar_content_type, voice_sample, voice_sample_content_type columns. Profile pictures now stored as files in `frontend/public/assets/caster_pics/` with filename in profile_pic column.
- ⚠️ **Voice Samples**: Voice samples accessed via voice_filename field pointing to TTS service files (not stored in DB).
- Model property: `has_profile_pic` checks for non-null profile_pic
- Model property: `has_voice_sample` checks for voice_filename existence on disk
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [ ] Update test fixtures to use `profile_pic` instead of `avatar`/`avatar_content_type`
- [ ] Remove fixtures that create casters with avatar binary data
- [ ] Update factory functions to set `profile_pic` field

#### Test Database Schema Validation
- [ ] Tests run successfully against new schema
- [ ] Test data creation works with new fields
- [ ] Old avatar-related test code removed/updated

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoints will be modified

---

### 3.1 Endpoints Modified

**Endpoint 1**: GET Caster Avatar (casters table)

| Attribute | Old Value | New Value |
|-----------|-----------|-----------|
| **Method** | GET | GET |
| **Backend URL** | `/api/v1/casters/{caster_id}/avatar` | `/api/v1/casters/{caster_id}/avatar` |
| **Behavior** | Serves binary from DB or redirects to default | Redirects to file URL or default |

**New Response Logic**:
1. If caster has `profile_pic` set → Redirect to `/assets/caster_pics/{profile_pic}`
2. If caster has `caster_ref_id` and ref has `profile_pic` → Redirect to `/assets/caster_pics/{ref.profile_pic}`
3. Else → Redirect to `/assets/default_caster_logo.png`

---

**Endpoint 2**: GET Caster Reference Avatar

| Attribute | Old Value | New Value |
|-----------|-----------|-----------|
| **Method** | GET | GET |
| **Backend URL** | `/api/v1/podcasts/casters/references/{caster_ref_id}/avatar` | `/api/v1/podcasts/casters/references/{caster_ref_id}/avatar` |
| **Behavior** | Serves binary from DB or redirects to default | Redirects to file URL or default |

**New Response Logic**:
1. If caster_ref has `profile_pic` set → Redirect to `/assets/caster_pics/{profile_pic}`
2. Else → Redirect to `/assets/default_caster_logo.png`

---

**Endpoint 3**: GET Caster Reference Voice Sample

| Attribute | Old Value | New Value |
|-----------|-----------|-----------|
| **Method** | GET | GET |
| **Backend URL** | `/api/v1/podcasts/casters/references/{caster_ref_id}/voice-sample` | `/api/v1/podcasts/casters/references/{caster_ref_id}/voice-sample` |
| **Behavior** | Serves binary from DB | Serves file from disk via voice_filename |

**New Response Logic**:
1. Look up caster_ref by ID
2. Get `voice_filename` field
3. Read file from TTS voices directory (using existing `get_voice_sample_path()` function)
4. Stream file content

---

### 3.2 Schema Changes

**CasterReferenceResponse Schema** (modified):

```python
class CasterReferenceResponse(BaseModel):
    casterRefId: int
    contentAreaSlug: str
    casterName: str
    casterBio: str
    personalityTraits: str | None
    expertiseAreas: list[str] | None
    voiceFilename: str
    languageCode: str
    isActive: bool
    hasAvatar: bool  # RENAMED: Now checks profile_pic instead of avatar binary
    hasVoiceSample: bool  # UPDATED: Now checks voice_filename + file existence
    avatarUrl: str | None
    voiceSampleUrl: str | None
    profilePic: str | None  # NEW: Added for direct access to filename
```

**CasterResponse Schema** (modified):

```python
class CasterResponse(BaseModel):
    casterId: int
    casterName: str
    casterBio: str
    role: str
    voiceProvider: str | None
    voiceFilename: str | None
    voiceSpeed: int
    voicePitch: int
    languageCode: str
    personalityTraits: dict | str | None
    expertiseAreas: list[str] | None
    isActive: bool
    createdDate: datetime
    profilePic: str | None  # NEW: Added for direct access to filename
    # REMOVED: avatar, avatarContentType fields
```

---

### 3.3 Frontend/Backend URL Alignment Verification

**URL Comparison Table**:
| Backend URL | Frontend URL | Match? | Notes |
|-------------|--------------|--------|-------|
| `/api/v1/casters/{id}/avatar` | `/api/v1/casters/{id}/avatar` | ✅ | Redirects to static file |
| `/api/v1/podcasts/casters/references/{id}/avatar` | `castersApi.getAvatarUrl(id)` | ✅ | Redirects to static file |
| `/assets/caster_pics/{filename}` | Direct static file access | ✅ | Served by Next.js |
| `/assets/default_caster_logo.png` | Default fallback | ✅ | Existing pattern |

---

### 3.4 docs/api-design.md Update

**Sections to Update**:
- [ ] Casters API section - avatar endpoint behavior change
- [ ] Podcast Wizard API section - caster reference avatar endpoint
- [ ] Schema definitions for CasterResponse and CasterReferenceResponse

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **NO** - No new seed data required

**Note**: Existing casters in `database/seed/003_casters_reference.sql` will need to be manually updated to include `profile_pic` values when profile pictures are uploaded. This is a manual admin task, not automated seed data.

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test Files to Update**:
- `backend/tests/unit/services/test_caster_service.py`
- `backend/tests/unit/services/test_caster_reference_service.py`
- `backend/tests/unit/schemas/test_caster_schema.py`

**Test Cases Required**:

#### test_caster_reference_service.py
```python
# Updated tests
def test_build_caster_response_with_profile_pic():
    """Test CasterReferenceResponse includes profile_pic and hasAvatar is True"""
    caster = CasterRef(profile_pic="test_caster.png", ...)
    response = build_caster_response(caster, "/api/v1/podcasts")
    assert response.hasAvatar == True
    assert response.profilePic == "test_caster.png"
    assert response.avatarUrl == "/api/v1/podcasts/casters/references/1/avatar"

def test_build_caster_response_without_profile_pic():
    """Test hasAvatar is False when profile_pic is None"""
    caster = CasterRef(profile_pic=None, ...)
    response = build_caster_response(caster, "/api/v1/podcasts")
    assert response.hasAvatar == False
    assert response.avatarUrl is None

def test_has_voice_sample_checks_file_existence():
    """Test hasVoiceSample checks voice_filename + file on disk"""
    # With voice file existing
    caster = CasterRef(voice_filename="test_voice", ...)
    with patch('app.services.caster_reference_service.has_voice_sample_file', return_value=True):
        response = build_caster_response(caster, "/api/v1/podcasts")
        assert response.hasVoiceSample == True
```

#### test_caster_schema.py
```python
def test_caster_response_has_profile_pic_field():
    """Test CasterResponse schema includes profilePic field"""
    data = {
        "casterId": 1,
        "casterName": "Test",
        "profilePic": "test.png",
        ...
    }
    response = CasterResponse(**data)
    assert response.profilePic == "test.png"

def test_caster_response_no_avatar_binary_fields():
    """Test CasterResponse does not have avatar binary fields"""
    assert not hasattr(CasterResponse, 'avatar')
    assert not hasattr(CasterResponse, 'avatarContentType')
```

---

### 5.2 Integration Tests

**Test Files to Update**:
- `backend/tests/integration/api/test_casters_user_api.py`
- `backend/tests/integration/api/test_admin_casters_api.py`
- `backend/tests/integration/services/test_caster_reference_service_int.py`
- `backend/tests/integration/models/test_caster_ref_model.py`
- `backend/tests/integration/models/test_caster_model_updates.py`

**Test Cases Required**:

#### test_casters_user_api.py
```python
async def test_get_caster_avatar_with_profile_pic():
    """Test avatar endpoint redirects to profile pic file"""
    # Create caster with profile_pic set
    caster = Caster(profile_pic="test_caster.png", ...)

    response = await client.get(f"/api/v1/casters/{caster.caster_id}/avatar")

    assert response.status_code == 307
    assert "/assets/caster_pics/test_caster.png" in response.headers["location"]

async def test_get_caster_avatar_fallback_to_ref():
    """Test avatar endpoint falls back to caster_ref profile_pic"""
    # Create caster_ref with profile_pic, caster without
    caster_ref = CasterRef(profile_pic="ref_pic.png", ...)
    caster = Caster(profile_pic=None, caster_ref_id=caster_ref.caster_ref_id, ...)

    response = await client.get(f"/api/v1/casters/{caster.caster_id}/avatar")

    assert response.status_code == 307
    assert "/assets/caster_pics/ref_pic.png" in response.headers["location"]

async def test_get_caster_avatar_default_fallback():
    """Test avatar endpoint redirects to default when no profile_pic"""
    caster = Caster(profile_pic=None, caster_ref_id=None, ...)

    response = await client.get(f"/api/v1/casters/{caster.caster_id}/avatar")

    assert response.status_code == 307
    assert "/assets/default_caster_logo.png" in response.headers["location"]
```

#### test_caster_ref_model.py
```python
async def test_caster_ref_has_profile_pic_property():
    """Test has_profile_pic property works correctly"""
    caster_ref = CasterRef(profile_pic="test.png", ...)
    assert caster_ref.has_profile_pic == True

    caster_ref.profile_pic = None
    assert caster_ref.has_profile_pic == False

async def test_caster_ref_no_avatar_binary_columns():
    """Test avatar and voice_sample binary columns removed"""
    caster_ref = CasterRef(...)
    assert not hasattr(caster_ref, 'avatar')
    assert not hasattr(caster_ref, 'avatar_content_type')
    assert not hasattr(caster_ref, 'voice_sample')
    assert not hasattr(caster_ref, 'voice_sample_content_type')
```

---

### 5.3 Frontend Tests

**Test Files to Update**:
- `frontend/tests/unit/components/podcasts/CasterDisplayCard.test.tsx`

**Test Cases Required**:

```typescript
describe('CasterDisplayCard with profile_pic', () => {
  test('should use profile pic URL when available', () => {
    const casterWithPic = {
      ...mockHostCaster,
      profilePic: 'alex_sterling.png'
    };

    render(<CasterDisplayCard mode="host" caster={casterWithPic} onEdit={mockOnEdit} />);

    const avatar = screen.getByAltText('Alex Sterling');
    // URL should now point to static file path via API redirect
    expect(avatar).toHaveAttribute('src', expect.stringContaining('/avatar'));
  });

  test('should fallback to default when no profile pic', async () => {
    const casterNoPic = {
      ...mockHostCaster,
      profilePic: null
    };

    render(<CasterDisplayCard mode="host" caster={casterNoPic} onEdit={mockOnEdit} />);

    const avatar = screen.getByAltText('Alex Sterling');
    fireEvent.error(avatar);

    await waitFor(() => {
      expect(avatar).toHaveAttribute('src', '/assets/default_caster_logo.png');
    });
  });
});
```

---

### 5.4 E2E Tests

**Test Files to Update**:
- `frontend/tests/e2e/specs/podcast-settings-casters.spec.ts`
- `frontend/tests/e2e/specs/caster-voice-sample.spec.ts`

**Test Cases Required**:

```typescript
test('caster avatar displays correctly from profile pic', async ({ page }) => {
  // Navigate to podcast settings with casters
  await page.goto('/dashboard/library/podcasts/1/settings');

  // Wait for caster section to load
  await page.waitForSelector('[data-testid="caster-display-card"]');

  // Check avatar image is visible (either profile pic or default)
  const avatar = page.locator('[data-testid="caster-avatar"]');
  await expect(avatar).toBeVisible();

  // Verify image loads without error (has valid src)
  const src = await avatar.getAttribute('src');
  expect(src).toBeTruthy();
});

test('voice sample plays for casters with voice file', async ({ page }) => {
  // Navigate to podcast wizard caster selection
  await page.goto('/podcasts/new');

  // Select a caster with voice sample
  const casterCard = page.locator('[data-testid="caster-card"]').first();
  await casterCard.click();

  // Check voice preview is available
  const voicePreview = page.locator('text=Voice preview available');
  await expect(voicePreview).toBeVisible();
});
```

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: No (avatar URLs are public for display)
- [ ] **Authorization Required**: Admin only for updating profile_pic
- [x] **Input Validation**: Filename validation (no path traversal)
- [x] **Output Sanitization**: N/A (static file serving)

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| profile_pic | Filename only (no paths), alphanumeric + underscore + hyphen + dot, max 255 chars, valid image extension |

**Validation Implementation**:
```python
import re

def validate_profile_pic_filename(filename: str | None) -> bool:
    """
    Validate profile_pic filename to prevent path traversal attacks.

    Args:
        filename: The filename to validate (or None)

    Returns:
        True if valid, False otherwise
    """
    if filename is None:
        return True  # NULL is allowed

    # Pattern: alphanumeric, underscore, hyphen, dot only
    # Must end with image extension
    pattern = r'^[a-zA-Z0-9_\-]+\.(png|jpg|jpeg|webp|gif)$'
    return bool(re.match(pattern, filename)) and len(filename) <= 255
```

---

### 6.2 Security Checklist

- [x] **Path Traversal Prevention**: Filename-only storage, no paths allowed
- [x] **Static File Serving**: Files served by Next.js from public directory (safe)
- [x] **No Binary Upload Endpoint**: Profile pics managed manually by admin
- [x] **Secrets Management**: No secrets involved

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Avatar Load Time | < 200ms | Network panel |
| API Redirect Time | < 50ms | API monitoring |
| Static File Caching | 1 week | Cache-Control header |

---

### 7.1 Database Performance

**Query Optimization**:
- [ ] No additional queries needed (profile_pic loaded with caster data)
- [ ] Existing indexes sufficient

---

### 7.2 Caching Strategy

**Caching Implementation**:
| Data | Cache Type | TTL | Invalidation Strategy |
|------|------------|-----|----------------------|
| Profile pic files | Browser cache | 1 week | Version query param |
| Default avatar | Browser cache | 1 week | Permanent |
| Avatar redirect | No cache | - | Always redirect |

**Cache Headers** (for static files):
```
Cache-Control: public, max-age=604800
```

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:

1. **Migration**: `backend/alembic/versions/2026_01_05_1000_f105_caster_profile_pic_refactor.py`

2. **Models** (modify):
   - `backend/app/models/caster.py` - Remove avatar fields, add profile_pic
   - `backend/app/models/caster_ref.py` - Remove avatar/voice_sample fields, add profile_pic

3. **Services** (modify):
   - `backend/app/services/caster_reference_service.py` - Update avatar/voice_sample functions

4. **Schemas** (modify):
   - `backend/app/schemas/caster.py` - Update response schemas

5. **APIs** (modify):
   - `backend/app/api/v1/casters.py` - Update avatar endpoint to redirect
   - `backend/app/api/v1/podcast_wizard.py` - Update avatar endpoint to redirect

---

#### Model Changes: caster.py
```python
# REMOVE these fields:
# avatar: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
# avatar_content_type: Mapped[str | None] = mapped_column(String(50), nullable=True)

# ADD this field:
profile_pic: Mapped[str | None] = mapped_column(String(255), nullable=True)

# ADD this property:
@property
def has_profile_pic(self) -> bool:
    """Check if caster has a profile picture."""
    return self.profile_pic is not None and len(self.profile_pic) > 0
```

---

#### Model Changes: caster_ref.py
```python
# REMOVE these fields:
# avatar: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
# avatar_content_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
# voice_sample: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
# voice_sample_content_type: Mapped[str | None] = mapped_column(String(50), nullable=True)

# ADD this field:
profile_pic: Mapped[str | None] = mapped_column(String(255), nullable=True)

# UPDATE has_avatar property to:
@property
def has_avatar(self) -> bool:
    """Check if caster has a profile picture (renamed from has_avatar for compatibility)."""
    return self.profile_pic is not None and len(self.profile_pic) > 0

# Alias for clarity
has_profile_pic = has_avatar

# UPDATE has_voice_sample property to check file existence:
@property
def has_voice_sample(self) -> bool:
    """Check if voice sample file exists on disk."""
    from app.services.caster_reference_service import has_voice_sample_file
    return self.voice_filename is not None and has_voice_sample_file(self.voice_filename)
```

---

#### Service Changes: caster_reference_service.py
```python
# UPDATE get_caster_avatar function:
async def get_caster_avatar(db: AsyncSession, caster_ref_id: int) -> str | None:
    """
    Get caster profile picture filename.

    Returns:
        profile_pic filename or None if not set
    """
    caster = await get_caster_ref_by_id(db, caster_ref_id)
    if not caster:
        raise ValueError(f"Caster reference {caster_ref_id} not found")
    return caster.profile_pic

# UPDATE get_caster_voice_sample to read from file:
async def get_caster_voice_sample(db: AsyncSession, caster_ref_id: int) -> tuple[bytes, str]:
    """
    Get caster voice sample from file system.
    """
    caster = await get_caster_ref_by_id(db, caster_ref_id)
    if not caster:
        raise ValueError(f"Caster reference {caster_ref_id} not found")

    if not caster.voice_filename:
        raise ValueError(f"Caster reference {caster_ref_id} has no voice filename")

    voice_path = get_voice_sample_path(caster.voice_filename)
    if voice_path is None:
        raise ValueError(f"Voice sample file not found for {caster.voice_filename}")

    with open(voice_path, 'rb') as f:
        content = f.read()

    # Determine content type from extension
    ext = voice_path.suffix.lower()
    content_types = {'.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg'}
    content_type = content_types.get(ext, 'audio/wav')

    return content, content_type

# UPDATE build_caster_response:
def build_caster_response(caster: CasterRef, base_url: str) -> CasterReferenceResponse:
    """Build CasterReferenceResponse from CasterRef model."""
    avatar_url = None
    if caster.has_avatar:  # Now checks profile_pic
        avatar_url = f"{base_url}/casters/references/{caster.caster_ref_id}/avatar"

    voice_sample_url = None
    if caster.has_voice_sample:  # Now checks voice_filename + file exists
        voice_sample_url = f"{base_url}/casters/references/{caster.caster_ref_id}/voice-sample"

    return CasterReferenceResponse(
        casterRefId=caster.caster_ref_id,
        # ... other fields ...
        hasAvatar=caster.has_avatar,
        hasVoiceSample=caster.has_voice_sample,
        avatarUrl=avatar_url,
        voiceSampleUrl=voice_sample_url,
        profilePic=caster.profile_pic,  # NEW FIELD
    )
```

---

#### API Changes: casters.py
```python
from fastapi.responses import RedirectResponse

@router.get("/{caster_id}/avatar")
async def get_caster_avatar(
    caster_id: int,
    db: AsyncSession = Depends(get_db),
) -> RedirectResponse:
    """
    Redirect to caster avatar image.

    Priority:
    1. Caster's own profile_pic
    2. Caster reference's profile_pic
    3. Default avatar
    """
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload

    result = await db.execute(
        select(Caster)
        .options(selectinload(Caster.caster_ref))
        .where(Caster.caster_id == caster_id)
    )
    caster = result.scalar_one_or_none()

    if not caster:
        raise HTTPException(404, "Caster not found")

    # Check caster's own profile_pic first
    if caster.profile_pic:
        return RedirectResponse(
            url=f"/assets/caster_pics/{caster.profile_pic}",
            status_code=307,
            headers={"Cache-Control": "public, max-age=86400"}
        )

    # Fall back to caster reference profile_pic
    if caster.caster_ref and caster.caster_ref.profile_pic:
        return RedirectResponse(
            url=f"/assets/caster_pics/{caster.caster_ref.profile_pic}",
            status_code=307,
            headers={"Cache-Control": "public, max-age=86400"}
        )

    # Default fallback
    return RedirectResponse(
        url="/assets/default_caster_logo.png",
        status_code=307,
        headers={"Cache-Control": "public, max-age=604800"}
    )
```

---

### 8.2 Frontend Implementation

**Files to Create/Modify**:

1. **Utility** (create): `frontend/lib/utils/caster-image.ts`
2. **Components** (modify):
   - `frontend/components/podcasts/CasterDisplayCard.tsx`
   - `frontend/components/podcasts/CasterSelectorDialog.tsx`
   - `frontend/components/episodes/CasterPopover.tsx`
3. **Admin** (modify):
   - `frontend/src/admin/resources/casters/CasterEdit.tsx`
   - `frontend/src/admin/resources/casters/CasterShow.tsx`
   - `frontend/src/admin/resources/casters/CasterList.tsx`

---

#### New Utility: caster-image.ts
```typescript
/**
 * Get the URL for a caster's profile picture.
 *
 * @param profilePic - The profile picture filename (or null)
 * @returns Full URL path to the image
 */
export function getCasterImageUrl(profilePic: string | null | undefined): string {
  if (profilePic) {
    return `/assets/caster_pics/${profilePic}`;
  }
  return '/assets/default_caster_logo.png';
}

/**
 * Default caster avatar fallback
 */
export const DEFAULT_CASTER_AVATAR = '/assets/default_caster_logo.png';

/**
 * Directory where caster profile pictures are stored
 */
export const CASTER_PICS_DIR = '/assets/caster_pics';
```

---

#### Component Updates: CasterDisplayCard.tsx
```typescript
import { getCasterImageUrl, DEFAULT_CASTER_AVATAR } from '@/lib/utils/caster-image';

// In the component, update image handling:
const [imageSrc, setImageSrc] = useState<string>(
  caster?.profilePic
    ? getCasterImageUrl(caster.profilePic)
    : castersApi.getAvatarUrl(caster?.casterRefId ?? 0)  // API handles fallback
);

const handleImageError = () => {
  setImageSrc(DEFAULT_CASTER_AVATAR);
};

// In JSX:
<Image
  src={imageSrc}
  alt={caster.casterName}
  onError={handleImageError}
  // ... other props
/>
```

---

#### Admin Updates: CasterEdit.tsx
```typescript
// Add profile_pic field to the form
<TextInput source="profilePic" label="Profile Picture Filename" fullWidth helperText="Filename in /assets/caster_pics/ (e.g., john_smith.png)" />
```

---

### 8.3 File System Setup

**Directory to Create**:
```
frontend/public/assets/caster_pics/
```

**Add to .gitkeep**:
```bash
touch frontend/public/assets/caster_pics/.gitkeep
```

**Expected Usage**:
1. Admin uploads image file to `frontend/public/assets/caster_pics/` (manual)
2. Admin updates caster record: `UPDATE casters_ref SET profile_pic = 'filename.png' WHERE caster_ref_id = X;`
3. Frontend displays image via `/assets/caster_pics/filename.png`

---

### 8.4 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Step 1: RED (Write Failing Tests)**
1. Write unit tests for new `profile_pic` field in models
2. Write integration tests for avatar endpoint redirect behavior
3. Write frontend tests for image URL handling

**Step 2: GREEN (Minimal Implementation)**
1. Create Alembic migration
2. Update models with new field
3. Update services and API endpoints
4. Update frontend components

**Step 3: REFACTOR**
1. Clean up code
2. Add documentation
3. Optimize performance

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [ ] Migration fails in production
- [ ] Avatar/image display breaks across the application
- [ ] Performance degradation > 50%

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Rollback Database Migration**
```bash
# Rollback one migration
alembic downgrade -1

# Verify rollback successful
alembic current
```

**Step 3: Verify Application**
```bash
# Check application health
curl http://localhost:8000/health

# Run smoke tests
pytest tests/smoke/
```

---

## 10. Acceptance Criteria

### Functional Criteria
- [ ] Caster avatars display correctly using profile_pic field
- [ ] Default avatar displays when profile_pic is null
- [ ] Voice samples play correctly via voice_filename
- [ ] Admin can update profile_pic field in admin panel
- [ ] All existing caster display functionality works unchanged

### Technical Criteria
- [ ] Database migration runs without errors
- [ ] Migration rollback works correctly
- [ ] API endpoints return correct redirects
- [ ] No console errors in frontend
- [ ] Static files served with correct caching headers

### Testing Criteria
- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] All E2E tests pass
- [ ] Test coverage ≥ 85%
- [ ] Manual testing completed

---

## 11. Definition of Done

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85%
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)

### Documentation ✅
- [ ] This design document complete
- [ ] `docs/db_datamodel.md` updated with schema changes
- [ ] `docs/api-design.md` updated with endpoint behavior changes

### Database ✅
- [ ] Alembic migration created and tested
- [ ] Migration rollback (`downgrade`) tested
- [ ] `docs/db_datamodel.md` updated

### Code Review ✅
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Rollback procedure documented and tested
- [ ] `frontend/public/assets/caster_pics/` directory created

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F105-backend-implementation-prompt.md`
- **Frontend Implementation Prompt**: `docs/prompts/F105-frontend-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F105-code-review-prompt.md`
- **Agent Launch**: `docs/prompts/F105-agent-launch.md`

### Related Features
- **Related**: F004 (Podcast Wizard - introduced casters_ref)
- **Related**: F085 (Multiple TTS Provider Support)

### Pull Request
- **Git Branch**: `feature/F105-caster-profile-pic-refactor`

---

**Document End**
