# Design Document: Podcast Creation Wizard - Backend Implementation

**Document ID**: `DD-F004-Backend`
**Task/Issue ID**: `Phase 1 - DD-F004`
**Author**: AI Agent (Claude)
**Created**: 2025-11-06
**Last Updated**: 2025-11-06
**Status**: `DRAFT`

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.1 | 2025-11-06 | AI Agent | Initial draft - Backend implementation |

---

## Table of Contents

1. [Overview and Context](#1-overview-and-context)
2. [Goals and Success Criteria](#2-goals-and-success-criteria)
3. [Database Schema Validation](#3-database-schema-validation)
4. [Test-First Design (TDD)](#4-test-first-design-tdd)
5. [Detailed Implementation Design](#5-detailed-implementation-design)
6. [Interface/API Changes](#6-interfaceapi-changes)
7. [Data Structure Changes](#7-data-structure-changes)
8. [Observability & Monitoring](#8-observability--monitoring)
9. [AI Development Considerations](#9-ai-development-considerations)
10. [Dependencies and Impact](#10-dependencies-and-impact)
11. [Risk Assessment](#11-risk-assessment)
12. [Testing Plan](#12-testing-plan)
13. [Alternatives Considered](#13-alternatives-considered)
14. [Living Documentation Updates](#14-living-documentation-updates)
15. [Implementation Checklist](#15-implementation-checklist)

---

## 1. Overview and Context

### 1.1 Feature Summary
**Brief Description**: Complete backend API implementation for the 5-step podcast creation wizard, including cover image management, caster reference system, content area selection, episode configuration, and scheduling integration.

This feature enables users to create fully configured podcasts through an intuitive multi-step process, with all configuration stored in the database and ready for automated episode generation.

### 1.2 Problem Statement
**What problem does this solve?**

Currently, PodForger has:
- Basic podcast table structure but missing critical wizard fields
- No caster reference system for content-area-based filtering
- No cover image storage mechanism
- No episode configuration for segment duration control
- No scheduling integration for automated episode generation
- Frontend wizard exists but cannot communicate with backend

Without this implementation:
- Users cannot create podcasts through the GUI
- No way to configure episode structure (news vs topics duration)
- No caster recommendation based on content areas
- Episode scheduling cannot be automated
- Cover images cannot be uploaded or displayed

This blocks the entire podcast creation user journey and prevents any automated episode generation.

### 1.3 Task Reference
- **Phase**: Phase 1 - Core Backend Implementation (DD-F004)
- **Task ID**: `1.5.1 - Podcast Creation Wizard Backend`
- **Related Tasks**:
  - `1.5.2` - Frontend Wizard Implementation
  - `1.6.1` - Episode Scheduling System
  - `1.7.1` - Episode Generation Pipeline
- **Roadmap Location**: `docs/project_roadmap.md` - Phase 1, Feature F004

### 1.4 User Impact
**Who benefits and how?**

- **Podcast Creators**: Intuitive 5-step wizard to configure all podcast settings in one flow
- **Content Curators**: Automated caster recommendations based on selected content areas
- **System Administrators**: Centralized caster reference management with voice samples
- **End Users**: Higher quality podcasts with appropriate hosts/guests for content types
- **Development Team**: Complete backend foundation for episode generation automation

---

## 2. Goals and Success Criteria

### 2.1 Primary Goals

1. ✅ **Database Schema**: Implement 3 new tables (`casters_ref`, `podforger_config`, updated `podcasts` and `casters`)
2. ✅ **Caster Reference System**: Master caster templates with content-area filtering and voice samples
3. ✅ **Cover Image Management**: BYTEA storage with upload/download endpoints and placeholder support
4. ✅ **Episode Configuration**: Enhanced segment_mix JSONB with duration control and validation
5. ✅ **CamelCase API**: Pydantic schemas with field aliases for frontend compatibility
6. ✅ **Scheduling Integration**: Investigation and integration with existing scheduler system
7. ✅ **Test Coverage**: ≥80% coverage with TDD approach (tests written first)

### 2.2 Success Metrics

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Database migrations successful | 100% | `alembic upgrade head` executes without errors |
| API endpoints implemented | 12 endpoints | All endpoints return correct HTTP status codes |
| Cover image upload/download | 100% success | Integration tests with actual image files |
| CamelCase conversion | 100% accuracy | Frontend receives podcastId not podcast_id |
| Test coverage | ≥80% | `pytest --cov=backend/app` |
| Caster filtering accuracy | 100% | Correct casters returned for selected content areas |
| Episode config validation | 100% | Invalid configs rejected with clear error messages |
| Scheduler integration | 100% functional | Episodes scheduled and triggered correctly |

### 2.3 Acceptance Criteria

**Definition of Done (checklist format)**:

#### Database & Migrations
- [ ] `casters_ref` table created with all fields (avatar, voice_sample BYTEA)
- [ ] `podforger_config` table created with module-based configuration
- [ ] `podcasts` table updated: `user_id` NOT NULL, `is_public` added, `segment_mix` enhanced
- [ ] `casters` table updated: `caster_ref_id` FK, `avatar` and `voice_filename` fields
- [ ] All migrations run successfully: `alembic upgrade head`
- [ ] Migration rollback works: `alembic downgrade -1`
- [ ] `db_datamodel.md` updated with new table count and schemas

#### API Endpoints
- [ ] `POST /api/v1/podcasts/upload-cover` - Cover image upload (5MB limit, JPEG/PNG/WEBP)
- [ ] `GET /api/v1/podcasts/{id}/cover` - Cover image download with streaming
- [ ] `GET /api/v1/podcasts/placeholder-cover` - Default placeholder image
- [ ] `POST /api/v1/podcasts` - Podcast creation with all wizard fields
- [ ] `PATCH /api/v1/podcasts/{id}` - Partial update support
- [ ] `PATCH /api/v1/podcasts/{id}/publish` - Public/private toggle
- [ ] `PATCH /api/v1/podcasts/{id}/archive` - Archive podcast
- [ ] `GET /api/v1/content-areas` - List active content areas
- [ ] `GET /api/v1/casters/references` - List caster references (filtered by content_area_slug)
- [ ] `GET /api/v1/casters/references/{id}/avatar` - Caster avatar image
- [ ] `GET /api/v1/casters/references/{id}/voice-sample` - Voice sample audio streaming
- [ ] All endpoints return camelCase JSON responses

#### Schemas & Validation
- [ ] Pydantic schemas with Field aliases for camelCase conversion
- [ ] Cover image validation: max 4MB, allowed types, dimensions check
- [ ] Episode config validation: duration sums, required fields based on flags
- [ ] Content area validation: max 3 selections enforced
- [ ] Caster validation: at least 1 host required, unlimited guests allowed
- [ ] Scheduling validation: correct JSONB structure based on frequency type

#### Testing
- [ ] Unit tests for all services (80%+ coverage)
- [ ] Integration tests for all API endpoints
- [ ] Contract tests for request/response schemas
- [ ] Test fixtures for database setup/teardown
- [ ] Mock LLM/external dependencies in tests

#### Documentation
- [ ] `CLAUDE.md` updated with new patterns and tables
- [ ] `docs/api-design.md` updated with new endpoints
- [ ] `docs/db_datamodel.md` updated with accurate table count
- [ ] Inline docstrings for all public functions
- [ ] OpenAPI/Swagger docs generated correctly

---

## 3. Database Schema Validation

### 3.1 Schema Reference
**Primary Documentation**: `docs/db_datamodel.md`

**Tables to Create**:
1. `casters_ref` - Master caster reference templates
2. `podforger_config` - Global and module-specific configuration

**Tables to Modify**:
1. `podcasts` - Add wizard fields, make user_id NOT NULL, add is_public
2. `casters` - Add caster_ref_id FK, avatar, voice_filename

**Tables to Query** (no changes):
1. `content_areas` - For user selection in wizard
2. `content_area_rss_sources` - For linking areas to RSS feeds
3. `scheduled_tasks` - For episode scheduling integration

### 3.2 New Table: `casters_ref`

**Purpose**: Master reference table for caster templates, storing voice samples and linking to content areas.

**Schema**:
```sql
CREATE TABLE casters_ref (
    caster_ref_id SERIAL PRIMARY KEY,
    content_area_slug VARCHAR(50) NOT NULL REFERENCES content_areas(slug) ON DELETE CASCADE,
    caster_name VARCHAR(200) NOT NULL,
    caster_bio TEXT NOT NULL,
    personality_traits TEXT,
    expertise_areas TEXT[],
    voice_filename VARCHAR(200) NOT NULL,  -- Reference to voice file
    language_code VARCHAR(10) NOT NULL DEFAULT 'en',
    is_active BOOLEAN NOT NULL DEFAULT true,

    -- Binary data for UI display
    avatar BYTEA,  -- Caster profile picture
    avatar_content_type VARCHAR(50),  -- e.g., 'image/jpeg'
    voice_sample BYTEA,  -- 5-10 second MP3 sample
    voice_sample_content_type VARCHAR(50) DEFAULT 'audio/mpeg',

    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_date TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    UNIQUE(content_area_slug, caster_name)
);

CREATE INDEX idx_casters_ref_content_area ON casters_ref(content_area_slug);
CREATE INDEX idx_casters_ref_active ON casters_ref(is_active);
```

**Constraints**:
- One caster can have multiple entries for different content areas
- `caster_name` + `content_area_slug` must be unique
- `avatar_content_type` must be NULL or 'image/jpeg' | 'image/png' | 'image/webp'
- `voice_sample` optional but recommended for better user experience

### 3.3 New Table: `podforger_config`

**Purpose**: Global and module-specific configuration storage.

**Schema**:
```sql
CREATE TABLE podforger_config (
    config_id SERIAL PRIMARY KEY,
    module VARCHAR(50) NOT NULL,  -- 'global', 'episodes', 'rss', 'auth', etc.
    config_key VARCHAR(100) NOT NULL,
    config_value TEXT NOT NULL,
    value_type VARCHAR(20) NOT NULL,  -- 'string', 'integer', 'boolean', 'json', 'float'
    description TEXT,
    is_editable BOOLEAN NOT NULL DEFAULT true,
    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_date TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    UNIQUE(module, config_key)
);

CREATE INDEX idx_podforger_config_module ON podforger_config(module);

-- Initial seed data
INSERT INTO podforger_config (module, config_key, config_value, value_type, description) VALUES
('global', 'episode_launch_minutes_before', '30', 'integer', 'Minutes to launch episode generation before scheduled time'),
('global', 'max_cover_image_size_mb', '4', 'integer', 'Maximum cover image size in megabytes'),
('global', 'max_voice_sample_size_mb', '1', 'integer', 'Maximum voice sample size in megabytes'),
('global', 'max_avatar_size_mb', '2', 'integer', 'Maximum avatar image size in megabytes'),
('episodes', 'min_episode_duration_minutes', '10', 'integer', 'Minimum episode duration in minutes'),
('episodes', 'max_episode_duration_minutes', '60', 'integer', 'Maximum episode duration in minutes'),
('episodes', 'fixed_segment_overhead_minutes', '3', 'integer', 'Fixed time for intro + intermission + outro');
```

### 3.4 Modified Table: `podcasts`

**Migration Changes**:
```sql
-- Make user_id NOT NULL (existing migration handles new fields)
ALTER TABLE podcasts ALTER COLUMN user_id SET NOT NULL;

-- Add is_public field
ALTER TABLE podcasts ADD COLUMN is_public BOOLEAN NOT NULL DEFAULT false;

-- Existing migration already adds: cover_image, cover_image_content_type,
-- status, segment_mix, episode_frequency, publication_schedule, archived_at
```

**Enhanced segment_mix JSONB Structure**:
```json
{
  "totalDurationMinutes": 30,
  "segments": {
    "intro": {
      "included": true,
      "estimatedMinutes": 1
    },
    "news": {
      "included": true,
      "targetMinutes": 10
    },
    "intermission": {
      "included": true,
      "estimatedMinutes": 1
    },
    "topics": {
      "included": true,
      "targetMinutes": 15
    },
    "outro": {
      "included": true,
      "estimatedMinutes": 1
    }
  }
}
```

**Validation Rules**:
- `totalDurationMinutes`: 10-60 (from config)
- At least one of `news.included` or `topics.included` must be true
- `intermission.included = (news.included AND topics.included)`
- Sum validation: `news.targetMinutes + topics.targetMinutes + 3 ≤ totalDurationMinutes`

### 3.5 Modified Table: `casters`

**Migration Changes**:
```sql
-- Add caster_ref_id foreign key
ALTER TABLE casters ADD COLUMN caster_ref_id INTEGER REFERENCES casters_ref(caster_ref_id) ON DELETE SET NULL;

-- Add avatar override (nullable - falls back to casters_ref.avatar)
ALTER TABLE casters ADD COLUMN avatar BYTEA;
ALTER TABLE casters ADD COLUMN avatar_content_type VARCHAR(50);

-- Add voice_filename override (nullable - falls back to casters_ref.voice_filename)
ALTER TABLE casters ADD COLUMN voice_filename VARCHAR(200);

CREATE INDEX idx_casters_caster_ref ON casters(caster_ref_id);
```

**Usage Pattern**:
- When podcast is created, `casters` entries reference `casters_ref`
- If `casters.avatar IS NULL`, use `casters_ref.avatar`
- If `casters.voice_filename IS NULL`, use `casters_ref.voice_filename`

### 3.6 Required Alembic Migrations

**Migration Sequence**:

1. **Migration 1**: Create `podforger_config` table with seed data
2. **Migration 2**: Create `casters_ref` table
3. **Migration 3**: Modify `podcasts` table (user_id NOT NULL, add is_public)
4. **Migration 4**: Modify `casters` table (add caster_ref_id, avatar, voice_filename)

**Note**: Existing migration `59876b8b3807` already handles cover_image, status, segment_mix, episode_frequency, publication_schedule, archived_at.

### 3.7 Data Consistency Checks

**Pre-Implementation Validation**:
```python
# Validate podcast creation
assert len(content_area_ids) <= 3, "Max 3 content areas allowed"
assert len(content_area_ids) > 0, "At least 1 content area required"
assert host_caster_id is not None, "Host caster required"

# Validate segment_mix structure
segment_mix = request.segment_mix
assert 10 <= segment_mix['totalDurationMinutes'] <= 60, "Duration must be 10-60 minutes"
assert segment_mix['segments']['intro']['included'] is True, "Intro is mandatory"
assert segment_mix['segments']['outro']['included'] is True, "Outro is mandatory"

# At least one content segment
has_content = (segment_mix['segments']['news']['included'] or
               segment_mix['segments']['topics']['included'])
assert has_content, "Must include news, topics, or both"

# Validate cover image
if cover_image:
    assert len(cover_image) <= 4 * 1024 * 1024, "Cover image exceeds 4MB limit"
    assert content_type in ['image/jpeg', 'image/png', 'image/webp'], "Invalid image type"
```

---

## 4. Test-First Design (TDD)

### 4.1 TDD Workflow Summary
**Mandatory Approach**: 🔴 Red → 🟢 Green → 🔵 Refactor

All tests must be written BEFORE implementation code. This ensures:
- Requirements are clear before coding
- Tests prove functionality works
- Refactoring doesn't break behavior
- 80%+ coverage is achievable

### 4.2 Test Cases to Write FIRST (Red Phase)

#### Unit Tests - Podcast Schemas (`tests/unit/schemas/test_podcast_schemas.py`)

```python
def test_podcast_create_request_valid_data():
    """Should accept valid podcast creation data"""
    data = {
        "title": "Tech News Daily",
        "description": "Daily tech news",
        "language": "en",
        "coverImageData": "base64_encoded_image_data",
        "targetDurationMinutes": 30,
        "segmentMix": {
            "totalDurationMinutes": 30,
            "segments": {
                "intro": {"included": True, "estimatedMinutes": 1},
                "news": {"included": True, "targetMinutes": 12},
                "intermission": {"included": True, "estimatedMinutes": 1},
                "topics": {"included": True, "targetMinutes": 14},
                "outro": {"included": True, "estimatedMinutes": 1}
            }
        },
        "episodeFrequency": "daily",
        "hostCasterId": 1,
        "guestCasterIds": [2, 3],
        "contentAreaIds": [1, 2]
    }
    # Should not raise validation error
    schema = PodcastCreateRequest(**data)
    assert schema.title == "Tech News Daily"

def test_podcast_create_request_duration_too_long():
    """Should reject episode duration > 60 minutes"""
    # ... (similar structure with totalDurationMinutes: 70)
    # Should raise ValidationError

def test_podcast_create_request_missing_host():
    """Should reject if no host caster specified"""
    # Should raise ValidationError

def test_podcast_create_request_too_many_content_areas():
    """Should reject > 3 content areas"""
    # Should raise ValidationError

def test_podcast_response_camelcase_conversion():
    """Should convert snake_case to camelCase in response"""
    podcast = Podcast(
        podcast_id=1,
        user_id=1,
        title="Test",
        language_code="en",
        # ... other fields
    )
    response = PodcastResponse.model_validate(podcast)
    json_data = response.model_dump(by_alias=True)
    assert "podcastId" in json_data
    assert "podcast_id" not in json_data
```

#### Unit Tests - Cover Image Service (`tests/unit/services/test_cover_image_service.py`)

```python
def test_validate_cover_image_valid_jpeg():
    """Should accept valid JPEG under 4MB"""
    image_bytes = b"fake_jpeg_data" * 100  # < 4MB
    content_type = "image/jpeg"
    # Should not raise exception
    validate_cover_image(image_bytes, content_type)

def test_validate_cover_image_exceeds_size_limit():
    """Should reject image > 4MB"""
    image_bytes = b"x" * (5 * 1024 * 1024)  # 5MB
    # Should raise HTTPException(400, "Image exceeds 4MB limit")

def test_validate_cover_image_invalid_type():
    """Should reject non-image types"""
    image_bytes = b"fake_data"
    content_type = "application/pdf"
    # Should raise HTTPException(400, "Invalid image type")

def test_encode_image_to_base64():
    """Should encode image bytes to base64 data URL"""
    image_bytes = b"\x89PNG\r\n\x1a\n"
    content_type = "image/png"
    result = encode_image_to_base64(image_bytes, content_type)
    assert result.startswith("data:image/png;base64,")
```

#### Unit Tests - Caster Reference Service (`tests/unit/services/test_caster_reference_service.py`)

```python
async def test_get_casters_by_content_areas_filters_correctly(db_session):
    """Should return only casters for specified content areas"""
    # Setup: Create casters_ref entries for different content areas
    # Execute: get_casters_by_content_areas(["technology", "ai"])
    # Assert: Only casters for those areas returned

async def test_get_casters_by_content_areas_excludes_inactive(db_session):
    """Should exclude is_active=false casters"""
    # Should not return inactive casters

async def test_get_voice_sample_returns_audio_stream(db_session):
    """Should return voice sample as audio stream"""
    # Should return StreamingResponse with audio/mpeg content-type
```

#### Integration Tests - Podcast Creation (`tests/integration/api/test_podcast_creation_api.py`)

```python
async def test_create_podcast_full_flow_success(test_client, auth_headers, test_db):
    """Should create podcast with all fields and return camelCase response"""
    # 1. Upload cover image
    # 2. Create podcast with wizard data
    # 3. Verify database entry
    # 4. Verify response has camelCase fields
    # 5. Verify casters created with caster_ref_id
    # 6. Verify content_area relationships created

async def test_create_podcast_without_cover_image(test_client, auth_headers):
    """Should create podcast without cover image (optional field)"""
    # Should succeed, cover_image field NULL in database

async def test_create_podcast_invalid_segment_duration(test_client, auth_headers):
    """Should reject if news + topics duration exceeds total"""
    # Should return 400 with validation error

async def test_publish_podcast_toggle(test_client, auth_headers, test_db):
    """Should toggle is_public flag and maintain archived state"""
    # Create podcast (is_public=false)
    # Publish (is_public=true)
    # Verify change
    # Archive (should set is_public=false)

async def test_get_podcast_cover_image_streaming(test_client, test_db):
    """Should stream cover image with correct content-type"""
    # Upload podcast with cover
    # GET /api/v1/podcasts/{id}/cover
    # Verify Content-Type header
    # Verify image bytes match

async def test_get_placeholder_cover_image(test_client):
    """Should return default placeholder when no cover exists"""
    # GET /api/v1/podcasts/placeholder-cover
    # Should return 200 with image
```

#### Integration Tests - Caster References (`tests/integration/api/test_caster_references_api.py`)

```python
async def test_list_caster_references_filtered(test_client, test_db):
    """Should filter casters by content_area_slug query param"""
    # Seed casters_ref for different areas
    # GET /api/v1/casters/references?content_area_slug=technology
    # Should return only technology casters

async def test_get_caster_avatar_streaming(test_client, test_db):
    """Should stream caster avatar image"""
    # Create caster_ref with avatar
    # GET /api/v1/casters/references/{id}/avatar
    # Verify streaming response

async def test_get_caster_voice_sample_streaming(test_client, test_db):
    """Should stream voice sample with audio/mpeg type"""
    # Create caster_ref with voice_sample
    # GET /api/v1/casters/references/{id}/voice-sample
    # Verify Content-Type: audio/mpeg
    # Verify audio bytes returned
```

#### Contract Tests (`tests/contracts/test_podcast_api_contracts.py`)

```python
def test_podcast_create_request_contract():
    """Verify frontend PodcastCreateRequest matches backend schema"""
    # Load frontend TypeScript interface
    # Validate all required fields match
    # Validate camelCase field names

def test_podcast_response_contract():
    """Verify backend PodcastResponse matches frontend Podcast type"""
    # Validate camelCase field names
    # Validate nested structure (segmentMix, publicationSchedule)
```

### 4.3 Test Execution Order

**Phase 1 - Red (Write Failing Tests)**:
1. Write all unit tests for schemas
2. Write all unit tests for services
3. Write integration tests for API endpoints
4. Write contract tests
5. **Verify all tests fail** (no implementation yet)

**Phase 2 - Green (Minimal Implementation)**:
1. Implement Pydantic schemas
2. Implement service layer functions
3. Implement API endpoints
4. **Verify all tests pass**

**Phase 3 - Refactor (Improve Code)**:
1. Extract duplicated logic
2. Improve naming and structure
3. Add docstrings
4. **Verify tests still pass**

---

## 5. Detailed Implementation Design

### 5.1 Phase 1: Database Migrations & Models

#### Step 1.1: Fix Dependencies and Apply Existing Migration
```bash
# Fix pydantic_settings dependency
cd /mnt/c/dev/podforger/backend
source .venv/bin/activate
pip install pydantic-settings

# Apply existing migration
alembic upgrade head

# Verify current revision
alembic current
```

#### Step 1.2: Create podforger_config Migration
```python
# alembic/versions/YYYY_MM_DD_HH_MM_create_podforger_config_table.py
def upgrade():
    op.create_table(
        'podforger_config',
        sa.Column('config_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('module', sa.String(50), nullable=False),
        sa.Column('config_key', sa.String(100), nullable=False),
        sa.Column('config_value', sa.Text(), nullable=False),
        sa.Column('value_type', sa.String(20), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_editable', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_date', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_date', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.PrimaryKeyConstraint('config_id'),
        sa.UniqueConstraint('module', 'config_key', name='uq_podforger_config_module_key')
    )
    op.create_index('idx_podforger_config_module', 'podforger_config', ['module'])

    # Insert seed data
    op.execute("""
        INSERT INTO podforger_config (module, config_key, config_value, value_type, description) VALUES
        ('global', 'episode_launch_minutes_before', '30', 'integer', 'Minutes to launch episode generation before scheduled time'),
        ('global', 'max_cover_image_size_mb', '4', 'integer', 'Maximum cover image size in megabytes'),
        ('global', 'max_voice_sample_size_mb', '1', 'integer', 'Maximum voice sample size in megabytes'),
        ('global', 'max_avatar_size_mb', '2', 'integer', 'Maximum avatar image size in megabytes'),
        ('episodes', 'min_episode_duration_minutes', '10', 'integer', 'Minimum episode duration in minutes'),
        ('episodes', 'max_episode_duration_minutes', '60', 'integer', 'Maximum episode duration in minutes'),
        ('episodes', 'fixed_segment_overhead_minutes', '3', 'integer', 'Fixed time for intro + intermission + outro')
    """)
```

#### Step 1.3: Create casters_ref Migration
```python
# alembic/versions/YYYY_MM_DD_HH_MM_create_casters_ref_table.py
def upgrade():
    op.create_table(
        'casters_ref',
        sa.Column('caster_ref_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('content_area_slug', sa.String(50), nullable=False),
        sa.Column('caster_name', sa.String(200), nullable=False),
        sa.Column('caster_bio', sa.Text(), nullable=False),
        sa.Column('personality_traits', sa.Text(), nullable=True),
        sa.Column('expertise_areas', sa.ARRAY(sa.Text()), nullable=True),
        sa.Column('voice_filename', sa.String(200), nullable=False),
        sa.Column('language_code', sa.String(10), nullable=False, server_default='en'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('avatar', sa.LargeBinary(), nullable=True),
        sa.Column('avatar_content_type', sa.String(50), nullable=True),
        sa.Column('voice_sample', sa.LargeBinary(), nullable=True),
        sa.Column('voice_sample_content_type', sa.String(50), server_default='audio/mpeg', nullable=True),
        sa.Column('created_date', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_date', sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.PrimaryKeyConstraint('caster_ref_id'),
        sa.ForeignKeyConstraint(['content_area_slug'], ['content_areas.slug'], ondelete='CASCADE'),
        sa.UniqueConstraint('content_area_slug', 'caster_name', name='uq_casters_ref_area_name')
    )
    op.create_index('idx_casters_ref_content_area', 'casters_ref', ['content_area_slug'])
    op.create_index('idx_casters_ref_active', 'casters_ref', ['is_active'])

    # Add check constraint for avatar content type
    op.create_check_constraint(
        'ck_casters_ref_avatar_content_type',
        'casters_ref',
        "avatar_content_type IN ('image/jpeg', 'image/png', 'image/webp') OR avatar_content_type IS NULL"
    )
```

#### Step 1.4: Modify podcasts Table
```python
# alembic/versions/YYYY_MM_DD_HH_MM_update_podcasts_user_id_and_public.py
def upgrade():
    # Make user_id NOT NULL
    # First ensure no NULL values exist
    op.execute("UPDATE podcasts SET user_id = 1 WHERE user_id IS NULL")
    op.alter_column('podcasts', 'user_id', nullable=False)

    # Add is_public column
    op.add_column('podcasts', sa.Column('is_public', sa.Boolean(), nullable=False, server_default='false'))
    op.create_index('idx_podcasts_is_public', 'podcasts', ['is_public'])

def downgrade():
    op.drop_index('idx_podcasts_is_public', 'podcasts')
    op.drop_column('podcasts', 'is_public')
    op.alter_column('podcasts', 'user_id', nullable=True)
```

#### Step 1.5: Modify casters Table
```python
# alembic/versions/YYYY_MM_DD_HH_MM_update_casters_add_ref_and_avatar.py
def upgrade():
    op.add_column('casters', sa.Column('caster_ref_id', sa.Integer(), nullable=True))
    op.add_column('casters', sa.Column('avatar', sa.LargeBinary(), nullable=True))
    op.add_column('casters', sa.Column('avatar_content_type', sa.String(50), nullable=True))
    op.add_column('casters', sa.Column('voice_filename', sa.String(200), nullable=True))

    op.create_foreign_key(
        'fk_casters_caster_ref_id',
        'casters', 'casters_ref',
        ['caster_ref_id'], ['caster_ref_id'],
        ondelete='SET NULL'
    )
    op.create_index('idx_casters_caster_ref', 'casters', ['caster_ref_id'])

    # Add check constraint for avatar content type
    op.create_check_constraint(
        'ck_casters_avatar_content_type',
        'casters',
        "avatar_content_type IN ('image/jpeg', 'image/png', 'image/webp') OR avatar_content_type IS NULL"
    )

def downgrade():
    op.drop_constraint('ck_casters_avatar_content_type', 'casters', type_='check')
    op.drop_index('idx_casters_caster_ref', 'casters')
    op.drop_constraint('fk_casters_caster_ref_id', 'casters', type_='foreignkey')
    op.drop_column('casters', 'voice_filename')
    op.drop_column('casters', 'avatar_content_type')
    op.drop_column('casters', 'avatar')
    op.drop_column('casters', 'caster_ref_id')
```

#### Step 1.6: Create SQLAlchemy Models
```python
# backend/app/models/podforger_config.py
from sqlalchemy import Column, Integer, String, Text, Boolean, TIMESTAMP
from sqlalchemy.sql import func
from app.core.database import Base

class PodforgerConfig(Base):
    __tablename__ = "podforger_config"

    config_id = Column(Integer, primary_key=True, autoincrement=True)
    module = Column(String(50), nullable=False)
    config_key = Column(String(100), nullable=False)
    config_value = Column(Text, nullable=False)
    value_type = Column(String(20), nullable=False)
    description = Column(Text, nullable=True)
    is_editable = Column(Boolean, nullable=False, server_default="true")
    created_date = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_date = Column(TIMESTAMP(timezone=True), nullable=True, server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<PodforgerConfig(module={self.module}, key={self.config_key}, value={self.config_value})>"

# backend/app/models/caster_reference.py
from sqlalchemy import Column, Integer, String, Text, Boolean, TIMESTAMP, LargeBinary, ForeignKey, ARRAY
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class CasterReference(Base):
    __tablename__ = "casters_ref"

    caster_ref_id = Column(Integer, primary_key=True, autoincrement=True)
    content_area_slug = Column(String(50), ForeignKey("content_areas.slug", ondelete="CASCADE"), nullable=False)
    caster_name = Column(String(200), nullable=False)
    caster_bio = Column(Text, nullable=False)
    personality_traits = Column(Text, nullable=True)
    expertise_areas = Column(ARRAY(Text), nullable=True)
    voice_filename = Column(String(200), nullable=False)
    language_code = Column(String(10), nullable=False, server_default="en")
    is_active = Column(Boolean, nullable=False, server_default="true")

    # Binary data
    avatar = Column(LargeBinary, nullable=True)
    avatar_content_type = Column(String(50), nullable=True)
    voice_sample = Column(LargeBinary, nullable=True)
    voice_sample_content_type = Column(String(50), nullable=True, server_default="audio/mpeg")

    created_date = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_date = Column(TIMESTAMP(timezone=True), nullable=True, server_default=func.now(), onupdate=func.now())

    # Relationships
    content_area = relationship("ContentArea", back_populates="caster_references")
    casters = relationship("Caster", back_populates="caster_reference")

    def __repr__(self):
        return f"<CasterReference(id={self.caster_ref_id}, name={self.caster_name}, area={self.content_area_slug})>"
```

### 5.2 Phase 2: Pydantic Schemas with CamelCase

#### File: `backend/app/schemas/podcast.py` (Complete Rewrite)

```python
"""
Pydantic schemas for Podcast Wizard API (DD-F004).
All schemas use camelCase aliases for frontend compatibility.
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator, model_validator

# ==================== Nested Models ====================

class SegmentConfig(BaseModel):
    """Configuration for individual episode segment"""
    included: bool = Field(..., description="Whether segment is included")
    estimatedMinutes: Optional[int] = Field(None, alias="estimatedMinutes", description="System-calculated duration")
    targetMinutes: Optional[int] = Field(None, alias="targetMinutes", description="User-specified target duration")

    class Config:
        populate_by_name = True

class SegmentMix(BaseModel):
    """Episode segment configuration"""
    totalDurationMinutes: int = Field(..., alias="totalDurationMinutes", ge=10, le=60, description="Total episode duration")
    segments: dict[str, SegmentConfig] = Field(..., description="Segment configurations")

    @model_validator(mode='after')
    def validate_segment_mix(self):
        """Validate segment duration logic"""
        segments = self.segments

        # Intro and outro are mandatory
        if not segments.get('intro', {}).get('included'):
            raise ValueError("Intro segment is mandatory")
        if not segments.get('outro', {}).get('included'):
            raise ValueError("Outro segment is mandatory")

        # At least one content segment
        has_news = segments.get('news', {}).get('included', False)
        has_topics = segments.get('topics', {}).get('included', False)
        if not (has_news or has_topics):
            raise ValueError("Must include news, topics, or both")

        # Intermission only if both news and topics
        has_intermission = segments.get('intermission', {}).get('included', False)
        if has_intermission and not (has_news and has_topics):
            raise ValueError("Intermission only included when both news and topics are selected")

        # Validate duration sums
        total_content = 0
        if has_news:
            news_duration = segments['news'].get('targetMinutes')
            if not news_duration or news_duration < 5:
                raise ValueError("News segment must be at least 5 minutes")
            total_content += news_duration

        if has_topics:
            topics_duration = segments['topics'].get('targetMinutes')
            if not topics_duration or topics_duration < 10:
                raise ValueError("Topics segment must be at least 10 minutes")
            total_content += topics_duration

        # Fixed overhead: intro (1) + intermission (1) + outro (1) = 3 minutes
        fixed_overhead = 3
        if total_content + fixed_overhead > self.totalDurationMinutes:
            raise ValueError(f"Content duration ({total_content}) + overhead ({fixed_overhead}) exceeds total duration ({self.totalDurationMinutes})")

        return self

    class Config:
        populate_by_name = True

class PublicationSchedule(BaseModel):
    """Publication schedule configuration"""
    dayOfWeek: Optional[int] = Field(None, alias="dayOfWeek", ge=0, le=6, description="Day of week (0=Sunday, 6=Saturday)")
    days: Optional[List[int]] = Field(None, description="Multiple days for weekly_custom (0-6)")
    timeOfDay: str = Field(..., alias="timeOfDay", pattern=r"^([01]\d|2[0-3]):([0-5]\d)$", description="Time in HH:MM format")

    @field_validator('days')
    @classmethod
    def validate_days(cls, v):
        if v is not None:
            if not all(0 <= day <= 6 for day in v):
                raise ValueError("All days must be 0-6")
            if len(v) != len(set(v)):
                raise ValueError("Days must be unique")
        return v

    class Config:
        populate_by_name = True

# ==================== Request Schemas ====================

class CoverImageUploadResponse(BaseModel):
    """Response after cover image upload"""
    url: str = Field(..., description="Base64 data URL for image")
    contentType: str = Field(..., alias="contentType", description="Image MIME type")
    sizeBytes: int = Field(..., alias="sizeBytes", description="Image size in bytes")

    class Config:
        populate_by_name = True

class PodcastCreateRequest(BaseModel):
    """Request schema for podcast creation via wizard"""
    title: str = Field(..., min_length=1, max_length=200, description="Podcast title")
    description: str = Field(..., min_length=1, max_length=1500, description="Podcast description")
    language: str = Field(..., pattern=r"^[a-z]{2}$", description="ISO 639-1 language code")

    # Cover image (optional) - base64 data URL or null
    coverImageData: Optional[str] = Field(None, alias="coverImageData", description="Base64 encoded image data")

    # Episode configuration
    targetDurationMinutes: int = Field(..., alias="targetDurationMinutes", ge=10, le=60, description="Target episode duration")
    segmentMix: SegmentMix = Field(..., alias="segmentMix", description="Segment configuration")

    # Scheduling
    episodeFrequency: str = Field(..., alias="episodeFrequency", pattern=r"^(daily|weekly|weekly_custom|monthly|manual)$")
    publicationSchedule: Optional[PublicationSchedule] = Field(None, alias="publicationSchedule")

    # Casters
    hostCasterId: int = Field(..., alias="hostCasterId", gt=0, description="Host caster ID")
    guestCasterIds: List[int] = Field(..., alias="guestCasterIds", description="Guest caster IDs (unlimited)")

    # Content areas
    contentAreaIds: List[int] = Field(..., alias="contentAreaIds", min_length=1, max_length=3, description="1-3 content area IDs")

    @field_validator('episodeFrequency')
    @classmethod
    def validate_episode_frequency(cls, v):
        valid = ['daily', 'weekly', 'weekly_custom', 'monthly', 'manual']
        if v not in valid:
            raise ValueError(f"episodeFrequency must be one of {valid}")
        return v

    @model_validator(mode='after')
    def validate_schedule(self):
        """Validate publication schedule based on frequency"""
        if self.episodeFrequency == 'manual':
            if self.publicationSchedule is not None:
                raise ValueError("publicationSchedule must be null for manual frequency")
        else:
            if self.publicationSchedule is None:
                raise ValueError(f"publicationSchedule required for {self.episodeFrequency} frequency")

            if self.episodeFrequency == 'weekly' and self.publicationSchedule.dayOfWeek is None:
                raise ValueError("dayOfWeek required for weekly frequency")

            if self.episodeFrequency == 'weekly_custom' and not self.publicationSchedule.days:
                raise ValueError("days required for weekly_custom frequency")

        return self

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "title": "Tech News Daily",
                "description": "Daily technology news and analysis",
                "language": "en",
                "coverImageData": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
                "targetDurationMinutes": 30,
                "segmentMix": {
                    "totalDurationMinutes": 30,
                    "segments": {
                        "intro": {"included": True, "estimatedMinutes": 1},
                        "news": {"included": True, "targetMinutes": 12},
                        "intermission": {"included": True, "estimatedMinutes": 1},
                        "topics": {"included": True, "targetMinutes": 14},
                        "outro": {"included": True, "estimatedMinutes": 1}
                    }
                },
                "episodeFrequency": "daily",
                "publicationSchedule": {"timeOfDay": "09:00"},
                "hostCasterId": 1,
                "guestCasterIds": [2, 3, 4],
                "contentAreaIds": [1, 2]
            }
        }

class PodcastUpdateRequest(BaseModel):
    """Request schema for partial podcast updates"""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, min_length=1, max_length=1500)
    language: Optional[str] = Field(None, pattern=r"^[a-z]{2}$")
    coverImageData: Optional[str] = Field(None, alias="coverImageData")
    targetDurationMinutes: Optional[int] = Field(None, alias="targetDurationMinutes", ge=10, le=60)
    segmentMix: Optional[SegmentMix] = Field(None, alias="segmentMix")
    episodeFrequency: Optional[str] = Field(None, alias="episodeFrequency")
    publicationSchedule: Optional[PublicationSchedule] = Field(None, alias="publicationSchedule")
    hostCasterId: Optional[int] = Field(None, alias="hostCasterId", gt=0)
    guestCasterIds: Optional[List[int]] = Field(None, alias="guestCasterIds")
    contentAreaIds: Optional[List[int]] = Field(None, alias="contentAreaIds", min_length=1, max_length=3)

    class Config:
        populate_by_name = True

class PodcastStatusUpdate(BaseModel):
    """Request to toggle public/private status"""
    isPublic: bool = Field(..., alias="isPublic", description="Public visibility flag")

    class Config:
        populate_by_name = True

# ==================== Response Schemas ====================

class ContentAreaResponse(BaseModel):
    """Content area for topic selection"""
    contentAreaId: int = Field(..., alias="contentAreaId")
    name: str
    slug: str
    description: str
    iconName: Optional[str] = Field(None, alias="iconName")
    displayOrder: int = Field(..., alias="displayOrder")
    isActive: bool = Field(..., alias="isActive")

    class Config:
        from_attributes = True
        populate_by_name = True

class CasterReferenceResponse(BaseModel):
    """Caster reference response with camelCase"""
    casterRefId: int = Field(..., alias="casterRefId")
    contentAreaSlug: str = Field(..., alias="contentAreaSlug")
    casterName: str = Field(..., alias="casterName")
    casterBio: str = Field(..., alias="casterBio")
    personalityTraits: Optional[str] = Field(None, alias="personalityTraits")
    expertiseAreas: Optional[List[str]] = Field(None, alias="expertiseAreas")
    voiceFilename: str = Field(..., alias="voiceFilename")
    languageCode: str = Field(..., alias="languageCode")
    isActive: bool = Field(..., alias="isActive")
    hasAvatar: bool = Field(..., alias="hasAvatar", description="Whether avatar exists")
    hasVoiceSample: bool = Field(..., alias="hasVoiceSample", description="Whether voice sample exists")

    class Config:
        from_attributes = True
        populate_by_name = True

class PodcastResponse(BaseModel):
    """Podcast response with camelCase fields"""
    podcastId: int = Field(..., alias="podcastId")
    userId: int = Field(..., alias="userId")
    title: str
    description: Optional[str] = None
    language: str  # Mapped from language_code
    coverImageUrl: Optional[str] = Field(None, alias="coverImageUrl")
    status: str
    isPublic: bool = Field(..., alias="isPublic")
    targetDurationMinutes: int = Field(..., alias="targetDurationMinutes")
    segmentMix: dict = Field(..., alias="segmentMix")
    episodeFrequency: str = Field(..., alias="episodeFrequency")
    publicationSchedule: Optional[dict] = Field(None, alias="publicationSchedule")
    hostCasterId: Optional[int] = Field(None, alias="hostCasterId")
    guestCasterIds: List[int] = Field(..., alias="guestCasterIds")
    contentAreaIds: List[int] = Field(..., alias="contentAreaIds")
    isActive: bool = Field(..., alias="isActive")
    createdDate: datetime = Field(..., alias="createdDate")
    archivedAt: Optional[datetime] = Field(None, alias="archivedAt")

    class Config:
        from_attributes = True
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "podcastId": 1,
                "userId": 1,
                "title": "Tech News Daily",
                "description": "Daily technology news",
                "language": "en",
                "coverImageUrl": "/api/v1/podcasts/1/cover",
                "status": "active",
                "isPublic": False,
                "targetDurationMinutes": 30,
                "segmentMix": {
                    "totalDurationMinutes": 30,
                    "segments": {
                        "intro": {"included": True, "estimatedMinutes": 1},
                        "news": {"included": True, "targetMinutes": 12},
                        "intermission": {"included": True, "estimatedMinutes": 1},
                        "topics": {"included": True, "targetMinutes": 14},
                        "outro": {"included": True, "estimatedMinutes": 1}
                    }
                },
                "episodeFrequency": "daily",
                "publicationSchedule": {"timeOfDay": "09:00"},
                "hostCasterId": 1,
                "guestCasterIds": [2, 3],
                "contentAreaIds": [1, 2],
                "isActive": True,
                "createdDate": "2025-11-06T10:00:00Z",
                "archivedAt": None
            }
        }
```

### 5.3 Phase 3: Service Layer Implementation

#### File: `backend/app/services/cover_image_service.py`

```python
"""
Cover image management service for DD-F004.
Handles validation, encoding, and placeholder generation.
"""
import base64
from io import BytesIO
from typing import Optional, Tuple
from fastapi import HTTPException, status
from PIL import Image

from app.services.config_service import get_config_value

class CoverImageService:
    """Service for cover image operations"""

    @staticmethod
    async def validate_cover_image(image_data: bytes, content_type: str) -> None:
        """
        Validate cover image size and type.

        Args:
            image_data: Raw image bytes
            content_type: MIME type (e.g., 'image/jpeg')

        Raises:
            HTTPException: If validation fails
        """
        # Check content type
        allowed_types = ['image/jpeg', 'image/png', 'image/webp']
        if content_type not in allowed_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid image type. Allowed: {', '.join(allowed_types)}"
            )

        # Check size limit
        max_size_mb = await get_config_value('global', 'max_cover_image_size_mb', 4)
        max_size_bytes = max_size_mb * 1024 * 1024

        if len(image_data) > max_size_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Image exceeds {max_size_mb}MB limit (got {len(image_data) / 1024 / 1024:.2f}MB)"
            )

        # Validate it's actually an image
        try:
            img = Image.open(BytesIO(image_data))
            img.verify()
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid image file: {str(e)}"
            )

    @staticmethod
    def encode_image_to_base64(image_data: bytes, content_type: str) -> str:
        """
        Encode image bytes to base64 data URL.

        Args:
            image_data: Raw image bytes
            content_type: MIME type

        Returns:
            Base64 data URL (e.g., 'data:image/jpeg;base64,/9j/4AAQ...')
        """
        encoded = base64.b64encode(image_data).decode('utf-8')
        return f"data:{content_type};base64,{encoded}"

    @staticmethod
    def decode_base64_image(data_url: str) -> Tuple[bytes, str]:
        """
        Decode base64 data URL to image bytes.

        Args:
            data_url: Base64 data URL (with or without prefix)

        Returns:
            Tuple of (image_bytes, content_type)

        Raises:
            HTTPException: If decoding fails
        """
        try:
            # Handle both with and without data URL prefix
            if data_url.startswith('data:'):
                # Extract content type and base64 data
                header, base64_data = data_url.split(',', 1)
                content_type = header.split(';')[0].split(':')[1]
            else:
                # Assume JPEG if no prefix
                base64_data = data_url
                content_type = 'image/jpeg'

            image_bytes = base64.b64decode(base64_data)
            return image_bytes, content_type

        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to decode base64 image: {str(e)}"
            )

    @staticmethod
    def generate_placeholder_image() -> Tuple[bytes, str]:
        """
        Generate a default placeholder cover image.

        Returns:
            Tuple of (image_bytes, content_type)
        """
        # Create a simple placeholder (400x400 purple gradient)
        img = Image.new('RGB', (400, 400), color=(139, 92, 246))  # Purple-600

        # Add text "No Cover" in center (optional)
        # For production, use a pre-made placeholder image

        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=85)
        buffer.seek(0)

        return buffer.getvalue(), 'image/jpeg'
```

#### File: `backend/app/services/config_service.py`

```python
"""
Configuration service for accessing podforger_config table.
"""
from typing import Optional, Any
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.podforger_config import PodforgerConfig

async def get_config_value(
    db: AsyncSession,
    module: str,
    config_key: str,
    default: Any = None
) -> Any:
    """
    Get configuration value from podforger_config table.

    Args:
        db: Database session
        module: Module name ('global', 'episodes', etc.)
        config_key: Configuration key
        default: Default value if not found

    Returns:
        Configuration value with correct type conversion
    """
    result = await db.execute(
        select(PodforgerConfig).where(
            PodforgerConfig.module == module,
            PodforgerConfig.config_key == config_key
        )
    )
    config = result.scalar_one_or_none()

    if config is None:
        return default

    # Type conversion based on value_type
    value = config.config_value
    value_type = config.value_type

    if value_type == 'integer':
        return int(value)
    elif value_type == 'float':
        return float(value)
    elif value_type == 'boolean':
        return value.lower() in ('true', '1', 'yes')
    elif value_type == 'json':
        import json
        return json.loads(value)
    else:  # string
        return value

async def set_config_value(
    db: AsyncSession,
    module: str,
    config_key: str,
    config_value: str,
    value_type: str = 'string',
    description: Optional[str] = None
) -> PodforgerConfig:
    """
    Set configuration value (update or insert).

    Args:
        db: Database session
        module: Module name
        config_key: Configuration key
        config_value: Configuration value (as string)
        value_type: Type of value
        description: Optional description

    Returns:
        Updated or created PodforgerConfig instance
    """
    result = await db.execute(
        select(PodforgerConfig).where(
            PodforgerConfig.module == module,
            PodforgerConfig.config_key == config_key
        )
    )
    config = result.scalar_one_or_none()

    if config:
        config.config_value = config_value
        config.value_type = value_type
        if description:
            config.description = description
    else:
        config = PodforgerConfig(
            module=module,
            config_key=config_key,
            config_value=config_value,
            value_type=value_type,
            description=description
        )
        db.add(config)

    await db.commit()
    await db.refresh(config)
    return config
```

#### File: `backend/app/services/caster_reference_service.py`

```python
"""
Caster reference service for DD-F004.
Handles filtering casters by content areas.
"""
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.caster_reference import CasterReference

class CasterReferenceService:
    """Service for caster reference operations"""

    @staticmethod
    async def get_casters_by_content_areas(
        db: AsyncSession,
        content_area_slugs: List[str]
    ) -> List[CasterReference]:
        """
        Get active caster references filtered by content areas.

        Args:
            db: Database session
            content_area_slugs: List of content area slugs

        Returns:
            List of matching CasterReference instances
        """
        result = await db.execute(
            select(CasterReference)
            .where(
                CasterReference.content_area_slug.in_(content_area_slugs),
                CasterReference.is_active == True
            )
            .order_by(CasterReference.caster_name)
        )
        return result.scalars().all()

    @staticmethod
    async def get_caster_reference_by_id(
        db: AsyncSession,
        caster_ref_id: int
    ) -> Optional[CasterReference]:
        """
        Get caster reference by ID.

        Args:
            db: Database session
            caster_ref_id: Caster reference ID

        Returns:
            CasterReference instance or None
        """
        result = await db.execute(
            select(CasterReference).where(CasterReference.caster_ref_id == caster_ref_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_avatar(
        db: AsyncSession,
        caster_ref_id: int
    ) -> tuple[bytes, str]:
        """
        Get caster avatar image.

        Args:
            db: Database session
            caster_ref_id: Caster reference ID

        Returns:
            Tuple of (image_bytes, content_type)

        Raises:
            HTTPException: If avatar not found
        """
        caster_ref = await CasterReferenceService.get_caster_reference_by_id(db, caster_ref_id)

        if not caster_ref or not caster_ref.avatar:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Avatar not found for this caster reference"
            )

        return caster_ref.avatar, caster_ref.avatar_content_type or 'image/jpeg'

    @staticmethod
    async def get_voice_sample(
        db: AsyncSession,
        caster_ref_id: int
    ) -> tuple[bytes, str]:
        """
        Get caster voice sample audio.

        Args:
            db: Database session
            caster_ref_id: Caster reference ID

        Returns:
            Tuple of (audio_bytes, content_type)

        Raises:
            HTTPException: If voice sample not found
        """
        caster_ref = await CasterReferenceService.get_caster_reference_by_id(db, caster_ref_id)

        if not caster_ref or not caster_ref.voice_sample:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Voice sample not found for this caster reference"
            )

        return caster_ref.voice_sample, caster_ref.voice_sample_content_type or 'audio/mpeg'
```

**[CONTINUING IN NEXT MESSAGE - Document is too long]**

This is Part 1 of the DD-F004-Backend document. Shall I continue with the remaining sections (5.4 onwards)?