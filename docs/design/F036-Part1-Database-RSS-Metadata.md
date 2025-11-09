# Design Document: F036-Part1 - RSS Feed Database Schema & Metadata Service

**Feature ID**: F036-Part1
**Feature Name**: RSS Feed Generation per Podcast - Part 1: Database Schema & Metadata Service
**Priority**: HIGH
**Effort Estimate**: Small (1-2 days)
**Dependencies**: None (foundational)
**Phase**: 2 Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Establish the database foundation for RSS feed generation by creating tables and models to store RSS/iTunes podcast metadata, enabling PodForger podcasts to be distributed via standard RSS feeds to podcast apps (Apple Podcasts, Pocket Casts, Overcast, etc.).

### 1.2 Problem Statement

**Current State**:
- Podcasts exist only within PodForger web platform
- No RSS feed generation capability
- Missing RSS-specific metadata (iTunes categories, explicit content flags, copyright, etc.)
- Users cannot subscribe in external podcast apps
- Limited distribution reach (web-only platform)

**Consequences Without RSS Feeds**:
1. **Limited Reach**: Users can only listen on PodForger.com
2. **Poor User Experience**: Cannot use favorite podcast apps
3. **Platform Lock-in**: Discourages adoption
4. **Missed Discovery**: Not indexed by podcast directories (Apple, Spotify, etc.)
5. **Competitive Disadvantage**: All major podcast platforms support RSS

### 1.3 Goals

**Primary Goals**:
- Create database schema for RSS podcast metadata
- Store iTunes-specific podcast metadata (categories, explicit flags, author, owner)
- Create SQLAlchemy models for RSS configuration
- Implement RSS metadata service for CRUD operations
- Achieve 85%+ test coverage for all new code

**Secondary Goals**:
- Flexible schema to support future RSS extensions (Google Podcasts, Spotify tags)
- Validation to ensure compliance with RSS 2.0 and Apple Podcasts requirements
- Migration is fully reversible (rollback support)

### 1.4 Non-Goals

- **RSS XML generation** (Part 2 - RSS Generation Service)
- **Frontend RSS configuration UI** (Part 3 - Frontend)
- **Feed validation** (Part 2 - RSS Generation Service)
- **Feed caching** (Part 2 - RSS Generation Service)
- **Feed hosting** (Part 2 - RSS Generation Service)

### 1.5 Success Criteria

✅ Database migration created and tested (upgrade + downgrade)
✅ `podcast_rss_config` table created with all iTunes fields
✅ SQLAlchemy models created with validation
✅ Pydantic schemas created for API request/response
✅ RSSMetadataService implements CRUD operations
✅ 85%+ test coverage (models, schemas, service)
✅ docs/db_datamodel.md updated with new table
✅ All tests passing
✅ No linting or type errors

---

## 2. Database Changes

### 2.1 New Tables

#### Table: `podcast_rss_config`

**Purpose**: Store RSS 2.0 and iTunes podcast namespace metadata for each podcast.

**Schema Definition**:
```sql
CREATE TABLE podcast_rss_config (
    id SERIAL PRIMARY KEY,
    podcast_id INTEGER NOT NULL UNIQUE,

    -- iTunes Podcast Metadata
    itunes_category VARCHAR(100),
    itunes_subcategory VARCHAR(100),
    itunes_explicit VARCHAR(10) NOT NULL DEFAULT 'no',
    itunes_author VARCHAR(255),
    itunes_owner_name VARCHAR(255),
    itunes_owner_email VARCHAR(255),
    itunes_type VARCHAR(20) DEFAULT 'episodic',
    itunes_copyright VARCHAR(255),
    itunes_subtitle VARCHAR(255),
    itunes_summary TEXT,
    itunes_keywords VARCHAR(255),

    -- Additional RSS Metadata
    language_code VARCHAR(10) DEFAULT 'en',
    managing_editor VARCHAR(255),
    web_master VARCHAR(255),

    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),

    -- Foreign Key
    CONSTRAINT fk_podcast_rss_config_podcast
        FOREIGN KEY (podcast_id)
        REFERENCES podcasts(id)
        ON DELETE CASCADE
);

-- Indexes
CREATE INDEX idx_podcast_rss_config_podcast_id ON podcast_rss_config(podcast_id);
CREATE INDEX idx_podcast_rss_config_explicit ON podcast_rss_config(itunes_explicit);
CREATE INDEX idx_podcast_rss_config_category ON podcast_rss_config(itunes_category);

-- Constraints
ALTER TABLE podcast_rss_config
    ADD CONSTRAINT chk_itunes_explicit
    CHECK (itunes_explicit IN ('yes', 'no', 'clean'));

ALTER TABLE podcast_rss_config
    ADD CONSTRAINT chk_itunes_type
    CHECK (itunes_type IN ('episodic', 'serial'));

-- Trigger for updated_at
CREATE TRIGGER update_podcast_rss_config_updated_at
    BEFORE UPDATE ON podcast_rss_config
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
```

**Fields**:

| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| id | SERIAL | NO | AUTO | Primary key |
| podcast_id | INTEGER | NO | - | FK to podcasts.id (UNIQUE) |
| itunes_category | VARCHAR(100) | YES | NULL | Primary iTunes category (e.g., "Technology") |
| itunes_subcategory | VARCHAR(100) | YES | NULL | iTunes subcategory (e.g., "Tech News") |
| itunes_explicit | VARCHAR(10) | NO | 'no' | Explicit content flag: yes/no/clean |
| itunes_author | VARCHAR(255) | YES | NULL | Author name (shown in podcast apps) |
| itunes_owner_name | VARCHAR(255) | YES | NULL | Owner name (contact info) |
| itunes_owner_email | VARCHAR(255) | YES | NULL | Owner email (contact info) |
| itunes_type | VARCHAR(20) | YES | 'episodic' | Podcast type: episodic or serial |
| itunes_copyright | VARCHAR(255) | YES | NULL | Copyright notice |
| itunes_subtitle | VARCHAR(255) | YES | NULL | Short subtitle (max 255 chars) |
| itunes_summary | TEXT | YES | NULL | Long summary (can be full description) |
| itunes_keywords | VARCHAR(255) | YES | NULL | Comma-separated keywords |
| language_code | VARCHAR(10) | YES | 'en' | Language code (ISO 639-1) |
| managing_editor | VARCHAR(255) | YES | NULL | Editorial contact email |
| web_master | VARCHAR(255) | YES | NULL | Technical contact email |
| created_at | TIMESTAMP | NO | NOW() | Record creation timestamp |
| updated_at | TIMESTAMP | NO | NOW() | Record last update timestamp |

**Indexes**:

| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_podcast_rss_config_podcast_id | podcast_id | BTREE | Fast lookup by podcast |
| idx_podcast_rss_config_explicit | itunes_explicit | BTREE | Filter by explicit content |
| idx_podcast_rss_config_category | itunes_category | BTREE | Filter by category |

**Foreign Keys**:

| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| podcast_id | podcasts(id) | CASCADE | CASCADE |

**Constraints**:

| Constraint Name | Type | Definition |
|----------------|------|------------|
| chk_itunes_explicit | CHECK | itunes_explicit IN ('yes', 'no', 'clean') |
| chk_itunes_type | CHECK | itunes_type IN ('episodic', 'serial') |

**Referenced By**:
- None (this is a leaf table)

---

### 2.2 Modified Tables

**No existing tables modified** for Part 1.

---

### 2.3 Migration Details

#### Migration File
- **File Name**: `2025_11_09_HHMM_f036_part1_add_podcast_rss_config.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
Creates `podcast_rss_config` table to store RSS 2.0 and iTunes podcast namespace metadata for generating standard RSS feeds.

#### Migration SQL (upgrade)
```python
def upgrade() -> None:
    # Create podcast_rss_config table
    op.create_table(
        'podcast_rss_config',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('podcast_id', sa.Integer(), nullable=False),
        sa.Column('itunes_category', sa.String(length=100), nullable=True),
        sa.Column('itunes_subcategory', sa.String(length=100), nullable=True),
        sa.Column('itunes_explicit', sa.String(length=10), nullable=False, server_default='no'),
        sa.Column('itunes_author', sa.String(length=255), nullable=True),
        sa.Column('itunes_owner_name', sa.String(length=255), nullable=True),
        sa.Column('itunes_owner_email', sa.String(length=255), nullable=True),
        sa.Column('itunes_type', sa.String(length=20), nullable=True, server_default='episodic'),
        sa.Column('itunes_copyright', sa.String(length=255), nullable=True),
        sa.Column('itunes_subtitle', sa.String(length=255), nullable=True),
        sa.Column('itunes_summary', sa.Text(), nullable=True),
        sa.Column('itunes_keywords', sa.String(length=255), nullable=True),
        sa.Column('language_code', sa.String(length=10), nullable=True, server_default='en'),
        sa.Column('managing_editor', sa.String(length=255), nullable=True),
        sa.Column('web_master', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')),
        sa.PrimaryKeyConstraint('id')
    )

    # Create unique constraint on podcast_id
    op.create_unique_constraint('uq_podcast_rss_config_podcast_id', 'podcast_rss_config', ['podcast_id'])

    # Create foreign key
    op.create_foreign_key(
        'fk_podcast_rss_config_podcast',
        'podcast_rss_config', 'podcasts',
        ['podcast_id'], ['id'],
        ondelete='CASCADE'
    )

    # Create indexes
    op.create_index('idx_podcast_rss_config_podcast_id', 'podcast_rss_config', ['podcast_id'])
    op.create_index('idx_podcast_rss_config_explicit', 'podcast_rss_config', ['itunes_explicit'])
    op.create_index('idx_podcast_rss_config_category', 'podcast_rss_config', ['itunes_category'])

    # Create CHECK constraints
    op.create_check_constraint(
        'chk_itunes_explicit',
        'podcast_rss_config',
        "itunes_explicit IN ('yes', 'no', 'clean')"
    )
    op.create_check_constraint(
        'chk_itunes_type',
        'podcast_rss_config',
        "itunes_type IN ('episodic', 'serial')"
    )
```

#### Migration SQL (downgrade)
```python
def downgrade() -> None:
    # Drop CHECK constraints
    op.drop_constraint('chk_itunes_type', 'podcast_rss_config', type_='check')
    op.drop_constraint('chk_itunes_explicit', 'podcast_rss_config', type_='check')

    # Drop indexes
    op.drop_index('idx_podcast_rss_config_category', 'podcast_rss_config')
    op.drop_index('idx_podcast_rss_config_explicit', 'podcast_rss_config')
    op.drop_index('idx_podcast_rss_config_podcast_id', 'podcast_rss_config')

    # Drop foreign key
    op.drop_constraint('fk_podcast_rss_config_podcast', 'podcast_rss_config', type_='foreignkey')

    # Drop unique constraint
    op.drop_constraint('uq_podcast_rss_config_podcast_id', 'podcast_rss_config', type_='unique')

    # Drop table
    op.drop_table('podcast_rss_config')
```

#### Migration Testing Checklist
- [ ] Migration created in correct directory
- [ ] `upgrade()` function complete and tested
- [ ] `downgrade()` function complete and tested
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)
- [ ] Database state verified after migration

---

### 2.4 docs/db_datamodel.md Update

**Sections to Update**:
- [ ] Table count in header (increment by 1)
- [ ] New table section for `podcast_rss_config`
- [ ] Indexes section
- [ ] Foreign keys section

**Documentation Snippet** (copy this into db_datamodel.md):
```markdown
### X.X podcast_rss_config

Stores RSS 2.0 and iTunes podcast namespace metadata for generating standard RSS feeds compatible with all podcast apps.

**Purpose**: Enable podcast distribution beyond PodForger platform via RSS feeds.

**Fields:**
- id (SERIAL, PRIMARY KEY)
- podcast_id (INTEGER, NOT NULL, UNIQUE, FK → podcasts.id) - Podcast this RSS config belongs to
- itunes_category (VARCHAR(100)) - Primary iTunes category (e.g., "Technology")
- itunes_subcategory (VARCHAR(100)) - iTunes subcategory (e.g., "Tech News")
- itunes_explicit (VARCHAR(10), NOT NULL, DEFAULT 'no') - Explicit content: yes/no/clean
- itunes_author (VARCHAR(255)) - Author name shown in podcast apps
- itunes_owner_name (VARCHAR(255)) - Owner name for contact info
- itunes_owner_email (VARCHAR(255)) - Owner email for contact info
- itunes_type (VARCHAR(20), DEFAULT 'episodic') - Podcast type: episodic or serial
- itunes_copyright (VARCHAR(255)) - Copyright notice
- itunes_subtitle (VARCHAR(255)) - Short subtitle (max 255 chars)
- itunes_summary (TEXT) - Long summary (full description)
- itunes_keywords (VARCHAR(255)) - Comma-separated keywords for search
- language_code (VARCHAR(10), DEFAULT 'en') - Language code (ISO 639-1)
- managing_editor (VARCHAR(255)) - Editorial contact email
- web_master (VARCHAR(255)) - Technical contact email
- created_at (TIMESTAMP, NOT NULL, DEFAULT NOW())
- updated_at (TIMESTAMP, NOT NULL, DEFAULT NOW())

**Indexes:**
- idx_podcast_rss_config_podcast_id (podcast_id)
- idx_podcast_rss_config_explicit (itunes_explicit)
- idx_podcast_rss_config_category (itunes_category)

**Foreign Keys:**
- podcast_id → podcasts.id (ON DELETE CASCADE)

**Constraints:**
- chk_itunes_explicit: itunes_explicit IN ('yes', 'no', 'clean')
- chk_itunes_type: itunes_type IN ('episodic', 'serial')

**Referenced By:**
- None (leaf table)
```

---

## 3. API Changes

### API Changes Required
- [ ] **NO** - No API changes in Part 1 (database/models only)

Part 1 focuses on database schema and models. API endpoints will be created in Part 2.

---

## 4. Seed Data Requirements

### Seed Data Required
- [ ] **NO** - No seed data required

RSS configuration is created per-podcast by users, not seeded globally.

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for all new code.

---

### 5.2 Unit Tests

#### Test File: `backend/tests/unit/models/test_podcast_rss_config.py`

**Test Cases** (15+ tests):

**1. Model Creation**:
```python
def test_create_podcast_rss_config_with_minimal_data():
    """Test creating RSS config with only required fields"""
    config = PodcastRSSConfig(
        podcast_id=1,
        itunes_explicit='no'
    )
    assert config.podcast_id == 1
    assert config.itunes_explicit == 'no'
    assert config.itunes_type == 'episodic'  # default
    assert config.language_code == 'en'  # default

def test_create_podcast_rss_config_with_all_fields():
    """Test creating RSS config with all iTunes metadata"""
    config = PodcastRSSConfig(
        podcast_id=1,
        itunes_category='Technology',
        itunes_subcategory='Tech News',
        itunes_explicit='no',
        itunes_author='John Doe',
        itunes_owner_name='Jane Smith',
        itunes_owner_email='jane@example.com',
        itunes_type='episodic',
        itunes_copyright='© 2025 PodForger',
        itunes_subtitle='AI-powered tech news',
        itunes_summary='Full summary of the podcast',
        itunes_keywords='tech, AI, news',
        language_code='en',
        managing_editor='editor@example.com',
        web_master='webmaster@example.com'
    )
    assert config.itunes_category == 'Technology'
    assert config.itunes_owner_email == 'jane@example.com'
```

**2. Validation Tests**:
```python
def test_itunes_explicit_accepts_valid_values():
    """Test explicit field accepts yes/no/clean"""
    for value in ['yes', 'no', 'clean']:
        config = PodcastRSSConfig(podcast_id=1, itunes_explicit=value)
        assert config.itunes_explicit == value

def test_itunes_explicit_rejects_invalid_values():
    """Test explicit field rejects invalid values"""
    with pytest.raises(ValidationError):
        PodcastRSSConfig(podcast_id=1, itunes_explicit='maybe')

def test_itunes_type_accepts_episodic_and_serial():
    """Test type field accepts episodic/serial"""
    for value in ['episodic', 'serial']:
        config = PodcastRSSConfig(podcast_id=1, itunes_type=value)
        assert config.itunes_type == value

def test_itunes_type_rejects_invalid_values():
    """Test type field rejects invalid values"""
    with pytest.raises(ValidationError):
        PodcastRSSConfig(podcast_id=1, itunes_type='seasonal')
```

**3. Foreign Key Tests**:
```python
async def test_podcast_rss_config_requires_valid_podcast_id(db_session):
    """Test foreign key constraint requires valid podcast"""
    config = PodcastRSSConfig(
        podcast_id=99999,  # Non-existent podcast
        itunes_explicit='no'
    )
    db_session.add(config)

    with pytest.raises(IntegrityError):
        await db_session.commit()

async def test_cascade_delete_removes_rss_config_when_podcast_deleted(db_session):
    """Test ON DELETE CASCADE removes RSS config when podcast deleted"""
    podcast = Podcast(title='Test Podcast', language='en')
    db_session.add(podcast)
    await db_session.commit()

    config = PodcastRSSConfig(
        podcast_id=podcast.id,
        itunes_explicit='no'
    )
    db_session.add(config)
    await db_session.commit()

    # Delete podcast
    await db_session.delete(podcast)
    await db_session.commit()

    # RSS config should be deleted
    result = await db_session.get(PodcastRSSConfig, config.id)
    assert result is None
```

**4. Unique Constraint Tests**:
```python
async def test_one_rss_config_per_podcast(db_session):
    """Test podcast_id unique constraint"""
    podcast = Podcast(title='Test Podcast', language='en')
    db_session.add(podcast)
    await db_session.commit()

    config1 = PodcastRSSConfig(podcast_id=podcast.id, itunes_explicit='no')
    db_session.add(config1)
    await db_session.commit()

    config2 = PodcastRSSConfig(podcast_id=podcast.id, itunes_explicit='yes')
    db_session.add(config2)

    with pytest.raises(IntegrityError):
        await db_session.commit()
```

**5. Timestamp Tests**:
```python
async def test_created_at_set_on_creation(db_session):
    """Test created_at timestamp auto-populated"""
    config = PodcastRSSConfig(podcast_id=1, itunes_explicit='no')
    db_session.add(config)
    await db_session.commit()

    assert config.created_at is not None
    assert isinstance(config.created_at, datetime)

async def test_updated_at_changes_on_update(db_session):
    """Test updated_at timestamp changes on update"""
    config = PodcastRSSConfig(podcast_id=1, itunes_explicit='no')
    db_session.add(config)
    await db_session.commit()

    original_updated_at = config.updated_at

    # Wait 1 second
    await asyncio.sleep(1)

    # Update config
    config.itunes_author = 'New Author'
    await db_session.commit()

    assert config.updated_at > original_updated_at
```

---

#### Test File: `backend/tests/unit/schemas/test_podcast_rss_schemas.py`

**Test Cases** (10+ tests):

**1. Schema Validation**:
```python
def test_rss_config_create_schema_with_valid_data():
    """Test RSSConfigCreate schema with valid data"""
    data = {
        'itunes_category': 'Technology',
        'itunes_explicit': 'no',
        'itunes_author': 'John Doe'
    }
    schema = RSSConfigCreate(**data)
    assert schema.itunes_category == 'Technology'
    assert schema.itunes_explicit == 'no'

def test_rss_config_create_validates_explicit_values():
    """Test explicit field validation in schema"""
    with pytest.raises(ValidationError):
        RSSConfigCreate(itunes_explicit='invalid')

def test_rss_config_create_validates_email_format():
    """Test email validation for owner email"""
    with pytest.raises(ValidationError):
        RSSConfigCreate(itunes_owner_email='not-an-email')

    # Valid email should work
    schema = RSSConfigCreate(itunes_owner_email='valid@example.com')
    assert schema.itunes_owner_email == 'valid@example.com'
```

**2. Schema Serialization**:
```python
def test_rss_config_response_schema_serializes_correctly():
    """Test RSSConfigResponse schema serialization"""
    config = PodcastRSSConfig(
        id=1,
        podcast_id=123,
        itunes_category='Technology',
        itunes_explicit='no',
        created_at=datetime.now(),
        updated_at=datetime.now()
    )

    schema = RSSConfigResponse.from_orm(config)
    assert schema.id == 1
    assert schema.podcast_id == 123
    assert schema.itunes_category == 'Technology'
```

---

#### Test File: `backend/tests/unit/services/test_rss_metadata_service.py`

**Test Cases** (20+ tests):

**1. Create RSS Config**:
```python
@pytest.mark.asyncio
async def test_create_rss_config_with_valid_data(db_session):
    """Test creating RSS config via service"""
    service = RSSMetadataService(db_session)
    podcast = Podcast(id=1, title='Test', language='en')
    db_session.add(podcast)
    await db_session.commit()

    data = RSSConfigCreate(
        itunes_category='Technology',
        itunes_explicit='no',
        itunes_author='John Doe'
    )

    config = await service.create_rss_config(podcast_id=1, data=data)

    assert config.id is not None
    assert config.podcast_id == 1
    assert config.itunes_category == 'Technology'

@pytest.mark.asyncio
async def test_create_rss_config_fails_if_already_exists(db_session):
    """Test creating duplicate RSS config raises error"""
    service = RSSMetadataService(db_session)

    # Create first config
    await service.create_rss_config(podcast_id=1, data=RSSConfigCreate(itunes_explicit='no'))

    # Try to create duplicate
    with pytest.raises(IntegrityError):
        await service.create_rss_config(podcast_id=1, data=RSSConfigCreate(itunes_explicit='yes'))
```

**2. Get RSS Config**:
```python
@pytest.mark.asyncio
async def test_get_rss_config_by_podcast_id(db_session):
    """Test retrieving RSS config by podcast ID"""
    service = RSSMetadataService(db_session)

    # Create config
    await service.create_rss_config(podcast_id=1, data=RSSConfigCreate(itunes_explicit='no'))

    # Retrieve it
    config = await service.get_rss_config_by_podcast_id(podcast_id=1)

    assert config is not None
    assert config.podcast_id == 1

@pytest.mark.asyncio
async def test_get_rss_config_returns_none_if_not_found(db_session):
    """Test get returns None for non-existent config"""
    service = RSSMetadataService(db_session)

    config = await service.get_rss_config_by_podcast_id(podcast_id=99999)

    assert config is None
```

**3. Update RSS Config**:
```python
@pytest.mark.asyncio
async def test_update_rss_config_with_valid_data(db_session):
    """Test updating RSS config"""
    service = RSSMetadataService(db_session)

    # Create config
    config = await service.create_rss_config(
        podcast_id=1,
        data=RSSConfigCreate(itunes_explicit='no', itunes_author='John')
    )

    # Update it
    updated_data = RSSConfigUpdate(itunes_author='Jane Doe', itunes_category='News')
    updated_config = await service.update_rss_config(podcast_id=1, data=updated_data)

    assert updated_config.itunes_author == 'Jane Doe'
    assert updated_config.itunes_category == 'News'
    assert updated_config.itunes_explicit == 'no'  # unchanged

@pytest.mark.asyncio
async def test_update_rss_config_raises_error_if_not_found(db_session):
    """Test updating non-existent config raises error"""
    service = RSSMetadataService(db_session)

    with pytest.raises(ValueError, match="RSS config not found"):
        await service.update_rss_config(
            podcast_id=99999,
            data=RSSConfigUpdate(itunes_author='Jane')
        )
```

**4. Delete RSS Config**:
```python
@pytest.mark.asyncio
async def test_delete_rss_config(db_session):
    """Test deleting RSS config"""
    service = RSSMetadataService(db_session)

    # Create config
    await service.create_rss_config(podcast_id=1, data=RSSConfigCreate(itunes_explicit='no'))

    # Delete it
    result = await service.delete_rss_config(podcast_id=1)

    assert result is True

    # Verify deleted
    config = await service.get_rss_config_by_podcast_id(podcast_id=1)
    assert config is None

@pytest.mark.asyncio
async def test_delete_rss_config_returns_false_if_not_found(db_session):
    """Test deleting non-existent config returns False"""
    service = RSSMetadataService(db_session)

    result = await service.delete_rss_config(podcast_id=99999)

    assert result is False
```

**5. List RSS Configs**:
```python
@pytest.mark.asyncio
async def test_list_rss_configs_with_filters(db_session):
    """Test listing RSS configs with category filter"""
    service = RSSMetadataService(db_session)

    # Create multiple configs
    await service.create_rss_config(1, RSSConfigCreate(itunes_category='Technology', itunes_explicit='no'))
    await service.create_rss_config(2, RSSConfigCreate(itunes_category='News', itunes_explicit='no'))
    await service.create_rss_config(3, RSSConfigCreate(itunes_category='Technology', itunes_explicit='yes'))

    # Filter by category
    tech_configs = await service.list_rss_configs(category='Technology')

    assert len(tech_configs) == 2
    assert all(c.itunes_category == 'Technology' for c in tech_configs)
```

---

### 5.3 Integration Tests

**File**: `backend/tests/integration/test_podcast_rss_config_integration.py`

**Test Cases** (5+ tests):

1. `test_create_podcast_and_rss_config_together`
2. `test_delete_podcast_cascades_to_rss_config`
3. `test_update_rss_config_persists_to_database`
4. `test_query_podcasts_with_rss_configs_via_join`
5. `test_rss_config_constraints_enforced_at_database_level`

---

## 6. Security Considerations

### 6.1 Input Validation

**Fields to Validate**:

| Field | Validation Rules |
|-------|------------------|
| itunes_explicit | Enum: 'yes', 'no', 'clean' only |
| itunes_type | Enum: 'episodic', 'serial' only |
| itunes_owner_email | Valid email format, max 255 chars |
| itunes_category | Max 100 chars, alphanumeric + spaces |
| itunes_keywords | Max 255 chars, no special chars |
| language_code | Valid ISO 639-1 code (2 letters) |

**Validation Implementation**:
```python
from pydantic import BaseModel, Field, validator, EmailStr

class RSSConfigCreate(BaseModel):
    itunes_category: Optional[str] = Field(None, max_length=100)
    itunes_subcategory: Optional[str] = Field(None, max_length=100)
    itunes_explicit: Literal['yes', 'no', 'clean'] = 'no'
    itunes_author: Optional[str] = Field(None, max_length=255)
    itunes_owner_name: Optional[str] = Field(None, max_length=255)
    itunes_owner_email: Optional[EmailStr] = None
    itunes_type: Literal['episodic', 'serial'] = 'episodic'
    itunes_copyright: Optional[str] = Field(None, max_length=255)
    itunes_subtitle: Optional[str] = Field(None, max_length=255)
    itunes_summary: Optional[str] = None
    itunes_keywords: Optional[str] = Field(None, max_length=255)
    language_code: Optional[str] = Field('en', regex=r'^[a-z]{2}$')

    @validator('itunes_keywords')
    def validate_keywords(cls, v):
        if v and any(c in v for c in '<>"'):
            raise ValueError('Keywords cannot contain HTML special characters')
        return v
```

---

### 6.2 Security Checklist

- [ ] **SQL Injection Prevention**: All queries use parameterized statements (SQLAlchemy ORM)
- [ ] **XSS Prevention**: RSS metadata sanitized before XML generation (Part 2)
- [ ] **Email Validation**: Owner email validated with EmailStr
- [ ] **Character Limits**: All fields have max length constraints
- [ ] **Enum Validation**: explicit and type fields restricted to allowed values
- [ ] **Authorization**: Only podcast owner can create/update RSS config (Part 2 - API)
- [ ] **No Secrets**: No sensitive data stored in RSS config

---

## 7. Performance Considerations

### 7.1 Performance Requirements

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| RSS Config Query Time | < 50ms | Query EXPLAIN |
| Index Usage | 100% | EXPLAIN shows index scan |
| Migration Time | < 1s | Alembic upgrade time |

---

### 7.2 Database Indexes

**Indexes Created**:
1. **idx_podcast_rss_config_podcast_id** (podcast_id) - Fast lookup by podcast
2. **idx_podcast_rss_config_explicit** (itunes_explicit) - Filter by explicit content
3. **idx_podcast_rss_config_category** (itunes_category) - Filter/search by category

**Query Optimization**:
```sql
-- Fast lookup by podcast ID (uses idx_podcast_rss_config_podcast_id)
SELECT * FROM podcast_rss_config WHERE podcast_id = 123;

-- Filter by category (uses idx_podcast_rss_config_category)
SELECT * FROM podcast_rss_config WHERE itunes_category = 'Technology';

-- Join with podcasts table
SELECT p.*, rss.*
FROM podcasts p
LEFT JOIN podcast_rss_config rss ON rss.podcast_id = p.id
WHERE p.is_public = TRUE;
```

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create**:
- `backend/app/models/podcast_rss_config.py` - SQLAlchemy model
- `backend/app/schemas/podcast_rss.py` - Pydantic schemas
- `backend/app/services/rss_metadata_service.py` - CRUD service
- `backend/alembic/versions/2025_11_09_HHMM_f036_part1_add_podcast_rss_config.py` - Migration

---

#### Model: PodcastRSSConfig

**File**: `backend/app/models/podcast_rss_config.py`

```python
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, CheckConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class PodcastRSSConfig(Base):
    """RSS 2.0 and iTunes podcast metadata for feed generation"""

    __tablename__ = 'podcast_rss_config'

    id = Column(Integer, primary_key=True, index=True)
    podcast_id = Column(Integer, ForeignKey('podcasts.id', ondelete='CASCADE'), nullable=False, unique=True)

    # iTunes Podcast Metadata
    itunes_category = Column(String(100), nullable=True, index=True)
    itunes_subcategory = Column(String(100), nullable=True)
    itunes_explicit = Column(String(10), nullable=False, default='no', index=True)
    itunes_author = Column(String(255), nullable=True)
    itunes_owner_name = Column(String(255), nullable=True)
    itunes_owner_email = Column(String(255), nullable=True)
    itunes_type = Column(String(20), nullable=True, default='episodic')
    itunes_copyright = Column(String(255), nullable=True)
    itunes_subtitle = Column(String(255), nullable=True)
    itunes_summary = Column(Text, nullable=True)
    itunes_keywords = Column(String(255), nullable=True)

    # Additional RSS Metadata
    language_code = Column(String(10), nullable=True, default='en')
    managing_editor = Column(String(255), nullable=True)
    web_master = Column(String(255), nullable=True)

    # Timestamps
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    # Constraints
    __table_args__ = (
        CheckConstraint("itunes_explicit IN ('yes', 'no', 'clean')", name='chk_itunes_explicit'),
        CheckConstraint("itunes_type IN ('episodic', 'serial')", name='chk_itunes_type'),
    )

    # Relationships
    podcast = relationship('Podcast', back_populates='rss_config')
```

---

#### Schemas: Pydantic

**File**: `backend/app/schemas/podcast_rss.py`

```python
from typing import Optional, Literal
from datetime import datetime
from pydantic import BaseModel, Field, EmailStr, validator

class RSSConfigBase(BaseModel):
    """Base RSS config schema"""
    itunes_category: Optional[str] = Field(None, max_length=100)
    itunes_subcategory: Optional[str] = Field(None, max_length=100)
    itunes_explicit: Literal['yes', 'no', 'clean'] = 'no'
    itunes_author: Optional[str] = Field(None, max_length=255)
    itunes_owner_name: Optional[str] = Field(None, max_length=255)
    itunes_owner_email: Optional[EmailStr] = None
    itunes_type: Literal['episodic', 'serial'] = 'episodic'
    itunes_copyright: Optional[str] = Field(None, max_length=255)
    itunes_subtitle: Optional[str] = Field(None, max_length=255)
    itunes_summary: Optional[str] = None
    itunes_keywords: Optional[str] = Field(None, max_length=255)
    language_code: Optional[str] = Field('en', regex=r'^[a-z]{2}$')
    managing_editor: Optional[str] = Field(None, max_length=255)
    web_master: Optional[str] = Field(None, max_length=255)

    @validator('itunes_keywords')
    def validate_keywords(cls, v):
        """Prevent HTML special characters in keywords"""
        if v and any(c in v for c in '<>"'):
            raise ValueError('Keywords cannot contain HTML special characters')
        return v

class RSSConfigCreate(RSSConfigBase):
    """Schema for creating RSS config"""
    pass

class RSSConfigUpdate(RSSConfigBase):
    """Schema for updating RSS config (all fields optional)"""
    itunes_explicit: Optional[Literal['yes', 'no', 'clean']] = None
    itunes_type: Optional[Literal['episodic', 'serial']] = None
    language_code: Optional[str] = None

class RSSConfigResponse(RSSConfigBase):
    """Schema for RSS config response"""
    id: int
    podcast_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
```

---

#### Service: RSSMetadataService

**File**: `backend/app/services/rss_metadata_service.py`

```python
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.models.podcast_rss_config import PodcastRSSConfig
from app.schemas.podcast_rss import RSSConfigCreate, RSSConfigUpdate

class RSSMetadataService:
    """Service for managing podcast RSS metadata"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_rss_config(
        self,
        podcast_id: int,
        data: RSSConfigCreate
    ) -> PodcastRSSConfig:
        """
        Create RSS configuration for a podcast.

        Args:
            podcast_id: ID of the podcast
            data: RSS configuration data

        Returns:
            Created RSS config object

        Raises:
            IntegrityError: If RSS config already exists for podcast
        """
        config = PodcastRSSConfig(
            podcast_id=podcast_id,
            **data.dict(exclude_unset=True)
        )
        self.db.add(config)
        await self.db.commit()
        await self.db.refresh(config)
        return config

    async def get_rss_config_by_podcast_id(
        self,
        podcast_id: int
    ) -> Optional[PodcastRSSConfig]:
        """
        Get RSS configuration for a podcast.

        Args:
            podcast_id: ID of the podcast

        Returns:
            RSS config object or None if not found
        """
        query = select(PodcastRSSConfig).where(
            PodcastRSSConfig.podcast_id == podcast_id
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def update_rss_config(
        self,
        podcast_id: int,
        data: RSSConfigUpdate
    ) -> PodcastRSSConfig:
        """
        Update RSS configuration for a podcast.

        Args:
            podcast_id: ID of the podcast
            data: Updated RSS configuration data

        Returns:
            Updated RSS config object

        Raises:
            ValueError: If RSS config not found
        """
        config = await self.get_rss_config_by_podcast_id(podcast_id)
        if not config:
            raise ValueError(f"RSS config not found for podcast {podcast_id}")

        update_data = data.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(config, key, value)

        await self.db.commit()
        await self.db.refresh(config)
        return config

    async def delete_rss_config(self, podcast_id: int) -> bool:
        """
        Delete RSS configuration for a podcast.

        Args:
            podcast_id: ID of the podcast

        Returns:
            True if deleted, False if not found
        """
        config = await self.get_rss_config_by_podcast_id(podcast_id)
        if not config:
            return False

        await self.db.delete(config)
        await self.db.commit()
        return True

    async def list_rss_configs(
        self,
        category: Optional[str] = None,
        explicit: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[PodcastRSSConfig]:
        """
        List RSS configurations with optional filters.

        Args:
            category: Filter by iTunes category
            explicit: Filter by explicit flag
            limit: Maximum number of results
            offset: Offset for pagination

        Returns:
            List of RSS config objects
        """
        query = select(PodcastRSSConfig)

        if category:
            query = query.where(PodcastRSSConfig.itunes_category == category)
        if explicit:
            query = query.where(PodcastRSSConfig.itunes_explicit == explicit)

        query = query.limit(limit).offset(offset)

        result = await self.db.execute(query)
        return result.scalars().all()
```

---

### 8.2 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Step 1: RED (Write Failing Test)**
```python
def test_create_podcast_rss_config():
    """Test RSS config creation"""
    config = PodcastRSSConfig(podcast_id=1, itunes_explicit='no')
    assert config.podcast_id == 1
    # Test fails - model doesn't exist yet
```

**Step 2: GREEN (Minimal Code to Pass)**
```python
class PodcastRSSConfig(Base):
    __tablename__ = 'podcast_rss_config'
    id = Column(Integer, primary_key=True)
    podcast_id = Column(Integer, nullable=False)
    itunes_explicit = Column(String(10), default='no')
```

**Step 3: REFACTOR (Improve Code)**
```python
# Add full model with all fields, constraints, relationships
# Add validation, docstrings, type hints
# Tests still pass
```

---

## 9. Rollback Plan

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

### 9.2 Rollback Testing

- [ ] Rollback procedure documented above
- [ ] Rollback tested in staging environment
- [ ] Migration downgrade() function tested
- [ ] No data loss on rollback (RSS configs deleted cleanly)

---

## 10. Acceptance Criteria

All criteria must be met for Part 1 to be considered complete:

### Functional Criteria
- [ ] `podcast_rss_config` table created in database
- [ ] PodcastRSSConfig model works with all iTunes fields
- [ ] RSSMetadataService CRUD operations work
- [ ] Foreign key constraint enforces podcast_id validity
- [ ] Unique constraint prevents duplicate configs per podcast
- [ ] Cascade delete removes RSS config when podcast deleted

### Technical Criteria
- [ ] Migration upgrade works without errors
- [ ] Migration downgrade works without errors
- [ ] All indexes created and used by queries
- [ ] All constraints enforced at database level
- [ ] Pydantic schemas validate data correctly

### Testing Criteria
- [ ] All unit tests pass (models, schemas, service)
- [ ] All integration tests pass
- [ ] Test coverage ≥ 85%
- [ ] Manual testing completed

---

## 11. Definition of Done

All items must be checked before Part 1 is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85% (verified with coverage report)
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation ✅
- [ ] This design document complete
- [ ] DB changes documented in `docs/db_datamodel.md`
- [ ] Table count updated in db_datamodel.md header
- [ ] Code comments added for complex logic
- [ ] Docstrings added for all public functions

### Database ✅
- [ ] Alembic migration created and tested
- [ ] Migration rollback (`downgrade`) tested
- [ ] `docs/db_datamodel.md` updated with new schema
- [ ] Test database schema updated
- [ ] All indexes, constraints, foreign keys verified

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
- **Implementation Prompt**: `docs/prompts/F036-Part1-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F036-Part1-review-prompt.md`
- **Agent Launch**: `docs/prompts/F036-Part1-agent-launch.md`
- **Implementation Report**: `docs/reports/F036-Part1-implementation-report.md` (created after implementation)
- **Code Review Report**: `docs/reports/F036-Part1-code-review-report.md` (created after review)

### Related Features
- **Depends On**: None (foundational)
- **Blocks**: F036-Part2 (RSS Generation Service), F036-Part3 (Frontend UI)
- **Related**: F004 (Podcast Creation Wizard - uses same podcasts table)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F036-part1-database-rss-metadata`
- **Git Commits**: TBD

---

**Document End**
