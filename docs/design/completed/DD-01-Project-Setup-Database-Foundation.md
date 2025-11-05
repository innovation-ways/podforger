# Design Document: Project Setup & Database Foundation

**Document ID**: `DD-01-Project-Setup-Database-Foundation`
**Task/Issue ID**: `1.1.1, 1.1.2, 1.1.3, 1.1.4`
**Author**: AI Agent
**Created**: 2025-10-25
**Last Updated**: 2025-10-25
**Status**: `DRAFT`

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.1 | 2025-10-25 | AI Agent | Initial draft |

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
**Brief Description**: Complete FastAPI backend initialization with SQLAlchemy 2.0 async models for all 38 database tables, Alembic migration framework, and pytest testing infrastructure.

This is the foundational implementation that establishes the entire backend structure for PodForger.

### 1.2 Problem Statement
**What problem does this solve?**

Currently, PodForger has comprehensive Phase 0 documentation (database schema, architecture, API design) but zero implementation code. This creates a critical blocker:

- No database tables exist in PostgreSQL
- No Python codebase structure for backend services
- No way to run tests or begin feature development
- No migration system to track schema evolution
- Cannot proceed with any Phase 1 tasks (authentication, RSS, classification, etc.)

Without this foundation, the entire project cannot move forward. All subsequent features depend on database models and FastAPI structure.

### 1.3 Task Reference
- **Phase**: Phase 1 - Core Backend Implementation
- **Task IDs**: `1.1.1, 1.1.2, 1.1.3, 1.1.4`
- **Related Tasks**: ALL Phase 1 tasks (DD-02 through DD-12)
- **Roadmap Location**: `docs/project_roadmap.md` - Phase 1, Milestone 1.1

**Task Breakdown**:
1. **Task 1.1.1** - FastAPI Project Initialization (S complexity)
2. **Task 1.1.2** - Database Models Implementation (L complexity)
3. **Task 1.1.3** - Alembic Migration Setup (M complexity)
4. **Task 1.1.4** - Test Database Setup (M complexity)

### 1.4 User Impact
**Who benefits and how?**

- **Developers**: Can begin implementing features against working database models
- **AI Agents**: Can execute TDD workflow with functional testing infrastructure
- **Project**: Moves from documentation-only to working codebase
- **System**: Establishes data persistence layer for all features

---

## 2. Goals and Success Criteria

### 2.1 Primary Goals

1. ✅ **Project Structure**: Create professional FastAPI project structure following Python best practices
2. ✅ **Database Models**: Implement all 38 tables from `docs/db_datamodel.md` as SQLAlchemy 2.0 async models
3. ✅ **Migration System**: Configure Alembic for database version control
4. ✅ **Test Infrastructure**: Set up pytest with async support and database fixtures
5. ✅ **Code Quality**: Achieve 80%+ test coverage on all model code

### 2.2 Success Metrics

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| All tables implemented | 38/38 tables | Count SQLAlchemy models |
| Alembic migrations working | 100% success | Run `alembic upgrade head` without errors |
| Test database automation | 100% success | Pytest creates/tears down test DB |
| Model test coverage | ≥80% | `pytest --cov=backend/app/models` |
| Type checking passing | 100% | `mypy backend/` with no errors |
| Linting passing | 100% | `ruff check backend/` with no issues |

### 2.3 Acceptance Criteria

**Definition of Done (checklist format)**:

- [ ] FastAPI project structure created with all directories
- [ ] All 38 database models implemented as SQLAlchemy classes
- [ ] All relationships, indexes, constraints from schema docs implemented
- [ ] Alembic configured and initial migration created
- [ ] `alembic upgrade head` creates all tables successfully
- [ ] `alembic downgrade base` drops all tables successfully
- [ ] Pytest configured with async support (pytest-asyncio)
- [ ] Test database fixtures create isolated test environments
- [ ] Sample model tests demonstrate testing patterns
- [ ] All tests pass with ≥80% coverage
- [ ] Type hints on all models and functions
- [ ] Documentation strings on all models
- [ ] `CLAUDE.md` updated with project structure details
- [ ] `CONTRIBUTING.md` verified for accuracy

---

## 3. Database Schema Validation

### 3.1 Schema Reference
**Primary Documentation**: `docs/db_datamodel.md`

**Tables to Implement**: 38 total across 6 categories

**Core Platform Tables** (8 tables):
- `podcasts` - Podcast configuration and metadata
- `casters` - Podcast hosts/guests with voice configs
- `episodes` - Episode state machine and lifecycle
- `episode_segments` - Individual audio segments
- `episode_segment_casters` - Caster assignments to segments
- `podcast_rss_sources` - RSS sources associated with podcasts
- `podcast_topics` - Podcast-specific topics
- `scheduled_episodes` - Episode scheduling configuration

**Authentication & User Management** (4 tables):
- `users` - User accounts (FastAPI-Users compatible)
- `user_roles` - Role assignments
- `user_sessions` - Session tracking
- `user_api_keys` - API key management

**Task Processing & Queue** (2 tables):
- `task_queue` - PostgreSQL-based async task queue
- `scheduled_tasks` - Cron-style recurring tasks

**Audit & Security** (3 tables):
- `audit_logs` - User action audit trail
- `security_incidents` - Security event tracking
- `metrics` - System metrics storage

**RSS & Content** (6 tables):
- `rss_sources` - RSS feed configurations
- `rss_articles` - Fetched articles with content
- `rss_fetch_jobs` - RSS fetch operation tracking
- `classification_jobs` - Article classification tracking
- `rss_article_classifications` - Classification results

**Episodes & Audio** (7 tables):
- `episodes` (already counted in core)
- `episode_segments` (already counted in core)
- `episode_topics` - Topics assigned to episodes
- `episode_articles` - Articles used in episodes
- `audio_generation_jobs` - TTS job tracking
- `audio_files` - Generated audio metadata
- `episode_publishing_jobs` - Publishing operation tracking

**LLM & Classification** (5 tables):
- `llm_configurations` - Multi-provider LLM configs
- `llm_usage_logs` - LLM API call tracking
- `classification_jobs` (already counted in RSS)
- `rss_article_classifications` (already counted in RSS)
- `prompt_templates` - Reusable prompt templates

**Topics & Search** (3 tables):
- `topics` - Discovered topics from articles
- `topic_research_jobs` - Topic research tracking
- `topic_search_results` - Web search results for topics

### 3.2 Schema Validation Checklist

**Before Implementation**:
- [x] Review `docs/db_datamodel.md` for all 38 tables
- [ ] Verify all column types match PostgreSQL types
- [ ] Confirm all foreign keys defined correctly
- [ ] Check all indexes documented
- [ ] Validate all constraints (CHECK, UNIQUE, NOT NULL)
- [ ] Confirm CASCADE behavior on foreign keys

**Example Validation**:
```python
# Verify episodes table matches schema
from app.models.episode import Episode

# Check columns exist
assert hasattr(Episode, 'episode_id')
assert hasattr(Episode, 'podcast_id')
assert hasattr(Episode, 'status')
assert hasattr(Episode, 'audio_file_path')

# Check relationships
assert hasattr(Episode, 'podcast')  # Many-to-one to Podcast
assert hasattr(Episode, 'segments')  # One-to-many to EpisodeSegment
assert hasattr(Episode, 'topics')  # Many-to-many to Topic

# Check constraints
assert Episode.status.type.enums == [
    'pending', 'generating_content', 'generating_topics',
    'writing_script', 'generating_audio', 'processing_audio',
    'concatenating_audio', 'completed', 'failed'
]
```

### 3.3 Required Alembic Migrations

**Migration Needed?**: ☑ Yes ☐ No

**Initial Migration** (creates all 38 tables):

```python
# alembic/versions/2025_10_25_0001_initial_schema.py
"""Initial schema with all 38 tables

Revision ID: 0001
Revises:
Create Date: 2025-10-25

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    # Core Platform Tables
    op.create_table('podcasts',
        sa.Column('podcast_id', sa.Integer(), primary_key=True),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('language_code', sa.String(10), nullable=False, server_default='en'),
        sa.Column('target_duration_minutes', sa.Integer(), nullable=False, server_default='15'),
        sa.Column('topic_focus', sa.Text(), nullable=True),
        sa.Column('eligible_host_casters', postgresql.ARRAY(sa.Integer()), nullable=True),
        sa.Column('eligible_guest_casters', postgresql.ARRAY(sa.Integer()), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_date', sa.DateTime(timezone=True),
                  nullable=False, server_default=sa.text('CURRENT_TIMESTAMP'))
    )

    op.create_table('casters',
        sa.Column('caster_id', sa.Integer(), primary_key=True),
        sa.Column('caster_name', sa.String(100), nullable=False),
        sa.Column('caster_bio', sa.Text(), nullable=False),
        sa.Column('role', sa.String(20), nullable=False),
        sa.Column('personality_traits', sa.Text(), nullable=True),
        sa.Column('expertise_areas', postgresql.ARRAY(sa.Text()), nullable=True),
        sa.Column('voice_file', sa.String(255), nullable=False),
        sa.Column('language_code', sa.String(10), nullable=False, server_default='en'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_date', sa.DateTime(timezone=True),
                  nullable=False, server_default=sa.text('CURRENT_TIMESTAMP'))
    )
    op.create_index('idx_casters_role', 'casters', ['role'])
    op.create_index('idx_casters_language', 'casters', ['language_code'])
    op.create_index('idx_casters_active', 'casters', ['is_active'],
                    postgresql_where=sa.text('is_active = true'))

    # ... Continue for all 38 tables ...

def downgrade():
    # Drop tables in reverse dependency order
    op.drop_table('episode_segment_casters')
    op.drop_table('episode_topics')
    op.drop_table('episode_articles')
    op.drop_table('episode_segments')
    op.drop_table('episodes')
    op.drop_table('podcasts')
    # ... Continue for all tables ...
```

### 3.4 Data Consistency Checks

**Constraints to Validate**:

```python
# Foreign key validation
assert Episode.podcast_id.foreign_keys  # Must reference podcasts.podcast_id
assert EpisodeSegment.episode_id.foreign_keys  # Must reference episodes.episode_id

# Enum validation
assert Episode.status.type.name == 'episode_status'
assert EpisodeSegment.segment_type.type.name == 'segment_type'

# Index validation
from sqlalchemy import inspect
inspector = inspect(engine)
indexes = inspector.get_indexes('episodes')
assert any(idx['name'] == 'idx_episodes_podcast_status' for idx in indexes)

# Unique constraint validation
unique_constraints = inspector.get_unique_constraints('episodes')
assert any(
    set(uc['column_names']) == {'podcast_id', 'episode_number'}
    for uc in unique_constraints
)
```

---

## 4. Test-First Design (TDD)

### 4.1 TDD Workflow Summary
**Mandatory Approach**: 🔴 Red → 🟢 Green → 🔵 Refactor

### 4.2 Test Cases to Write FIRST (Red Phase)

**Unit Tests for Models** (write before implementing models):

```python
# tests/unit/models/test_podcast_model.py

import pytest
from sqlalchemy.exc import IntegrityError

def test_podcast_creation_requires_title():
    """Test podcast cannot be created without title"""
    # 🔴 RED: This test will FAIL initially (model doesn't exist)
    with pytest.raises(IntegrityError):
        podcast = Podcast(description="Test")
        await session.add(podcast)
        await session.commit()

def test_podcast_has_default_duration():
    """Test podcast has default 15-minute duration"""
    # 🔴 RED: This test will FAIL initially
    podcast = Podcast(title="Test Podcast")
    await session.add(podcast)
    await session.commit()

    assert podcast.target_duration_minutes == 15

def test_podcast_cascade_deletes_episodes():
    """Test deleting podcast deletes associated episodes"""
    # 🔴 RED: This test will FAIL initially
    podcast = await create_test_podcast(session)
    episode = await create_test_episode(session, podcast_id=podcast.podcast_id)

    await session.delete(podcast)
    await session.commit()

    # Episode should be deleted due to CASCADE
    result = await session.get(Episode, episode.episode_id)
    assert result is None

def test_podcast_relationship_to_episodes():
    """Test podcast.episodes relationship works"""
    # 🔴 RED: This test will FAIL initially
    podcast = await create_test_podcast(session)
    episode1 = await create_test_episode(session, podcast_id=podcast.podcast_id)
    episode2 = await create_test_episode(session, podcast_id=podcast.podcast_id)

    await session.refresh(podcast)
    assert len(podcast.episodes) == 2
    assert episode1 in podcast.episodes
    assert episode2 in podcast.episodes


# tests/unit/models/test_episode_model.py

def test_episode_status_enum_valid_values():
    """Test episode status only accepts valid enum values"""
    # 🔴 RED: This test will FAIL initially
    episode = Episode(
        podcast_id=1,
        episode_number=1,
        status='invalid_status'
    )

    with pytest.raises(ValueError, match="invalid_status"):
        await session.add(episode)
        await session.commit()

def test_episode_status_defaults_to_pending():
    """Test new episode has status='pending'"""
    # 🔴 RED: This test will FAIL initially
    episode = Episode(podcast_id=1, episode_number=1)
    await session.add(episode)
    await session.commit()

    assert episode.status == 'pending'

def test_episode_unique_number_per_podcast():
    """Test episode_number is unique within podcast"""
    # 🔴 RED: This test will FAIL initially
    podcast = await create_test_podcast(session)

    episode1 = Episode(
        podcast_id=podcast.podcast_id,
        episode_number=1,
        title="Episode 1"
    )
    await session.add(episode1)
    await session.commit()

    # Try to create duplicate episode number
    episode2 = Episode(
        podcast_id=podcast.podcast_id,
        episode_number=1,  # Duplicate!
        title="Episode 1 Duplicate"
    )

    with pytest.raises(IntegrityError):
        await session.add(episode2)
        await session.commit()


# tests/unit/models/test_rss_article_model.py

def test_rss_article_url_required():
    """Test article requires URL"""
    # 🔴 RED: This test will FAIL initially
    article = RSSArticle(title="Test Article")

    with pytest.raises(IntegrityError):
        await session.add(article)
        await session.commit()

def test_rss_article_url_unique():
    """Test article URL is unique"""
    # 🔴 RED: This test will FAIL initially
    article1 = RSSArticle(
        title="Article 1",
        url="https://example.com/article",
        source_id=1
    )
    await session.add(article1)
    await session.commit()

    # Try duplicate URL
    article2 = RSSArticle(
        title="Article 2",
        url="https://example.com/article",  # Duplicate!
        source_id=1
    )

    with pytest.raises(IntegrityError):
        await session.add(article2)
        await session.commit()
```

**Integration Tests for Database** (write before database setup):

```python
# tests/integration/test_database_setup.py

import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

async def test_database_connection():
    """Test can connect to test database"""
    # 🔴 RED: This test will FAIL initially (no DB setup)
    engine = create_async_engine(TEST_DATABASE_URL)
    async with engine.begin() as conn:
        result = await conn.execute(text("SELECT 1"))
        assert result.scalar() == 1

async def test_all_tables_created():
    """Test all 38 tables exist after migration"""
    # 🔴 RED: This test will FAIL initially
    from sqlalchemy import inspect

    async with engine.connect() as conn:
        inspector = inspect(conn)
        tables = await conn.run_sync(lambda sync_conn: inspector.get_table_names())

    expected_tables = [
        'podcasts', 'casters', 'episodes', 'episode_segments',
        'users', 'rss_sources', 'rss_articles', 'classification_jobs',
        'topics', 'llm_configurations', 'task_queue', 'audit_logs',
        # ... all 38 tables
    ]

    for table in expected_tables:
        assert table in tables, f"Table {table} not found in database"

async def test_foreign_keys_enforced():
    """Test foreign key constraints are enforced"""
    # 🔴 RED: This test will FAIL initially
    # Try to create episode with non-existent podcast_id
    episode = Episode(podcast_id=99999, episode_number=1)

    with pytest.raises(IntegrityError, match="foreign key constraint"):
        await session.add(episode)
        await session.commit()
```

### 4.3 Mock/Fixture Strategies

**Test Fixtures**:

```python
# tests/conftest.py

import pytest
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.core.database import Base

# Test database URL
TEST_DATABASE_URL = "postgresql+asyncpg://podforger:test@localhost:5432/podforger_test"

@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="session")
async def engine():
    """Create test database engine"""
    engine = create_async_engine(TEST_DATABASE_URL, echo=True)
    yield engine
    await engine.dispose()

@pytest.fixture(scope="session")
async def setup_database(engine):
    """Create all tables before tests, drop after"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest.fixture
async def session(engine, setup_database):
    """Create clean database session for each test"""
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async with async_session() as session:
        yield session
        await session.rollback()  # Rollback after each test

@pytest.fixture
async def test_podcast(session):
    """Create test podcast"""
    from app.models.podcast import Podcast

    podcast = Podcast(
        title="Test Podcast",
        description="Test Description",
        target_duration_minutes=20
    )
    session.add(podcast)
    await session.commit()
    await session.refresh(podcast)
    return podcast

@pytest.fixture
async def test_episode(session, test_podcast):
    """Create test episode"""
    from app.models.episode import Episode

    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Test Episode",
        status='pending'
    )
    session.add(episode)
    await session.commit()
    await session.refresh(episode)
    return episode
```

### 4.4 Expected Test Coverage

**Minimum Coverage Requirements**:

| Component | Target Coverage | Critical Paths |
|-----------|----------------|----------------|
| Models | 95%+ | All columns, relationships, constraints |
| Database Setup | 100% | Connection, migration, teardown |
| Fixtures | 100% | Fixture creation, cleanup |
| Enums | 100% | Valid values, invalid value rejection |

### 4.5 Test Execution Order

**Development Workflow**:

1. 🔴 **RED Phase**: Write ALL model tests (they MUST fail because models don't exist)
2. 🟢 **GREEN Phase**: Implement SQLAlchemy models to pass tests
3. 🔵 **REFACTOR Phase**: Improve model organization, add type hints, docstrings
4. **Verify Coverage**: `pytest --cov=backend/app/models --cov-report=term-missing`
5. **Type Check**: `mypy backend/app/models`
6. **Lint**: `ruff check backend/app/models`

---

## 5. Detailed Implementation Design

### 5.1 Architecture Overview

**Project Structure**:

```
backend/
├── alembic/
│   ├── versions/
│   │   └── 2025_10_25_0001_initial_schema.py
│   ├── env.py
│   └── script.py.mako
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI application entry
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py              # Pydantic settings
│   │   ├── database.py            # Database session management
│   │   └── security.py            # Security utilities (future)
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py                # Base model class
│   │   ├── podcast.py             # Podcast model
│   │   ├── caster.py              # Caster model
│   │   ├── episode.py             # Episode + EpisodeSegment models
│   │   ├── user.py                # User models
│   │   ├── rss.py                 # RSS models
│   │   ├── classification.py      # Classification models
│   │   ├── llm.py                 # LLM configuration models
│   │   ├── task.py                # Task queue models
│   │   ├── topic.py               # Topic models
│   │   └── audit.py               # Audit/security models
│   ├── schemas/                   # Pydantic schemas (future)
│   ├── api/                       # API endpoints (future)
│   ├── services/                  # Business logic (future)
│   └── tasks/                     # Background tasks (future)
├── tests/
│   ├── __init__.py
│   ├── conftest.py                # Pytest fixtures
│   ├── unit/
│   │   ├── models/
│   │   │   ├── test_podcast_model.py
│   │   │   ├── test_episode_model.py
│   │   │   ├── test_rss_model.py
│   │   │   └── ...
│   ├── integration/
│   │   ├── test_database_setup.py
│   │   └── test_alembic_migrations.py
├── alembic.ini
├── pyproject.toml
├── requirements.txt
└── README.md
```

### 5.2 Classes and Methods

**Base Model**:

```python
# backend/app/models/base.py

from sqlalchemy.orm import DeclarativeBase, declared_attr
from sqlalchemy import MetaData

# PostgreSQL naming convention for constraints
POSTGRES_NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s"
}

metadata = MetaData(naming_convention=POSTGRES_NAMING_CONVENTION)

class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models"""
    metadata = metadata

    @declared_attr
    def __tablename__(cls) -> str:
        """Auto-generate table name from class name"""
        # Convert CamelCase to snake_case
        import re
        name = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', cls.__name__)
        return re.sub('([a-z0-9])([A-Z])', r'\1_\2', name).lower()
```

**Podcast Model**:

```python
# backend/app/models/podcast.py

from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ARRAY
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.base import Base

class Podcast(Base):
    """
    Podcast configuration and metadata.

    A podcast is the top-level container for episodes, RSS sources,
    casters, and configuration settings.
    """
    __tablename__ = 'podcasts'

    # Primary Key
    podcast_id = Column(Integer, primary_key=True, autoincrement=True)

    # Core Fields
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    language_code = Column(String(10), nullable=False, server_default='en')
    target_duration_minutes = Column(Integer, nullable=False, server_default='15')
    topic_focus = Column(Text, nullable=True)

    # Caster Configuration
    eligible_host_casters = Column(ARRAY(Integer), nullable=True)
    eligible_guest_casters = Column(ARRAY(Integer), nullable=True)

    # Status
    is_active = Column(Boolean, nullable=False, server_default='true')

    # Timestamps
    created_date = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    # Relationships
    episodes = relationship(
        "Episode",
        back_populates="podcast",
        cascade="all, delete-orphan",
        passive_deletes=True
    )

    rss_sources = relationship(
        "PodcastRSSSource",
        back_populates="podcast",
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Podcast(id={self.podcast_id}, title='{self.title}')>"
```

**Episode Model**:

```python
# backend/app/models/episode.py

from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime,
    ForeignKey, Enum, DECIMAL, BigInteger, UniqueConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.models.base import Base

class EpisodeStatus(str, enum.Enum):
    """Episode lifecycle status"""
    PENDING = 'pending'
    GENERATING_CONTENT = 'generating_content'
    GENERATING_TOPICS = 'generating_topics'
    WRITING_SCRIPT = 'writing_script'
    GENERATING_AUDIO = 'generating_audio'
    PROCESSING_AUDIO = 'processing_audio'
    CONCATENATING_AUDIO = 'concatenating_audio'
    COMPLETED = 'completed'
    FAILED = 'failed'

class Episode(Base):
    """
    Podcast episode with state machine tracking.

    Episodes progress through multiple states from creation to completion,
    generating content, topics, scripts, and audio along the way.
    """
    __tablename__ = 'episodes'

    # Primary Key
    episode_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    podcast_id = Column(
        Integer,
        ForeignKey('podcasts.podcast_id', ondelete='CASCADE'),
        nullable=False
    )

    # Core Fields
    episode_number = Column(Integer, nullable=False)
    title = Column(String(200), nullable=True)
    description = Column(Text, nullable=True)

    # State Machine
    status = Column(
        Enum(EpisodeStatus, name='episode_status'),
        nullable=False,
        server_default='pending'
    )

    # Content
    script_content = Column(Text, nullable=True)

    # Audio
    audio_file_path = Column(String(500), nullable=True)
    audio_duration_seconds = Column(Integer, nullable=True)
    audio_file_size_bytes = Column(BigInteger, nullable=True)

    # Cost Tracking
    total_cost_usd = Column(DECIMAL(10, 4), nullable=False, server_default='0.0000')

    # Timestamps
    created_date = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )
    completed_date = Column(DateTime(timezone=True), nullable=True)
    published_date = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint('podcast_id', 'episode_number', name='uq_podcast_episode_number'),
    )

    # Relationships
    podcast = relationship("Podcast", back_populates="episodes")

    segments = relationship(
        "EpisodeSegment",
        back_populates="episode",
        cascade="all, delete-orphan",
        passive_deletes=True
    )

    topics = relationship(
        "EpisodeTopic",
        back_populates="episode",
        cascade="all, delete-orphan"
    )

    articles = relationship(
        "EpisodeArticle",
        back_populates="episode",
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Episode(id={self.episode_id}, podcast_id={self.podcast_id}, number={self.episode_number}, status={self.status})>"


class SegmentType(str, enum.Enum):
    """Episode segment types"""
    INTRO = 'intro'
    NEWS = 'news'
    MAIN_TRANSITION = 'main_transition'
    TOPIC = 'topic'
    QUICK_TRANSITION = 'quick_transition'
    OUTRO = 'outro'

class EpisodeSegment(Base):
    """
    Individual segments within an episode.

    Each episode consists of multiple segments (intro, news, topics, outro)
    that are generated, synthesized to audio, and concatenated.
    """
    __tablename__ = 'episode_segments'

    # Primary Key
    segment_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    episode_id = Column(
        Integer,
        ForeignKey('episodes.episode_id', ondelete='CASCADE'),
        nullable=False
    )

    # Core Fields
    segment_order = Column(Integer, nullable=False)
    segment_type = Column(
        Enum(SegmentType, name='segment_type'),
        nullable=False
    )
    script_text = Column(Text, nullable=False)

    # Audio
    audio_file_path = Column(String(500), nullable=True)
    audio_duration_seconds = Column(Integer, nullable=True)

    # Timestamps
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )
    generated_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    episode = relationship("Episode", back_populates="segments")

    casters = relationship(
        "EpisodeSegmentCaster",
        back_populates="segment",
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<EpisodeSegment(id={self.segment_id}, episode_id={self.episode_id}, type={self.segment_type}, order={self.segment_order})>"
```

**RSS Article Model**:

```python
# backend/app/models/rss.py

from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime,
    ForeignKey, UniqueConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.base import Base

class RSSSource(Base):
    """RSS feed source configuration"""
    __tablename__ = 'rss_sources'

    source_id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    url = Column(String(500), nullable=False, unique=True)
    is_active = Column(Boolean, nullable=False, server_default='true')
    fetch_frequency_hours = Column(Integer, nullable=False, server_default='6')
    created_date = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    # Relationships
    articles = relationship(
        "RSSArticle",
        back_populates="source",
        cascade="all, delete-orphan"
    )

    podcasts = relationship(
        "PodcastRSSSource",
        back_populates="source"
    )

    def __repr__(self) -> str:
        return f"<RSSSource(id={self.source_id}, name='{self.name}')>"


class RSSArticle(Base):
    """Fetched RSS article with full content"""
    __tablename__ = 'rss_articles'

    article_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    source_id = Column(
        Integer,
        ForeignKey('rss_sources.source_id', ondelete='CASCADE'),
        nullable=False
    )

    # Core Fields
    title = Column(String(500), nullable=False)
    url = Column(String(1000), nullable=False, unique=True)
    summary = Column(Text, nullable=True)
    content = Column(Text, nullable=True)
    author = Column(String(200), nullable=True)

    # Classification Results
    is_relevant = Column(Boolean, nullable=True)
    classification_reasoning = Column(Text, nullable=True)
    classified_at = Column(DateTime(timezone=True), nullable=True)

    # Timestamps
    published_at = Column(DateTime(timezone=True), nullable=True)
    fetched_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )
    content_extracted_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    source = relationship("RSSSource", back_populates="articles")

    classifications = relationship(
        "RSSArticleClassification",
        back_populates="article",
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<RSSArticle(id={self.article_id}, title='{self.title[:50]}...')>"
```

**User Model** (FastAPI-Users compatible):

```python
# backend/app/models/user.py

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.models.base import Base

class UserRole(str, enum.Enum):
    """User roles for RBAC"""
    ADMIN = 'admin'
    USER = 'user'

class User(Base):
    """
    User account model compatible with FastAPI-Users.

    Manages authentication, authorization, and user profile data.
    """
    __tablename__ = 'users'

    # Primary Key (FastAPI-Users uses 'id' not 'user_id')
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Authentication Fields (FastAPI-Users required)
    email = Column(String(320), nullable=False, unique=True, index=True)
    hashed_password = Column(String(1024), nullable=False)
    is_active = Column(Boolean, nullable=False, server_default='true')
    is_superuser = Column(Boolean, nullable=False, server_default='false')
    is_verified = Column(Boolean, nullable=False, server_default='false')

    # Additional Fields
    role = Column(
        Enum(UserRole, name='user_role'),
        nullable=False,
        server_default='user'
    )
    full_name = Column(String(200), nullable=True)

    # Timestamps
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email='{self.email}', role={self.role})>"
```

**LLM Configuration Model**:

```python
# backend/app/models/llm.py

from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime,
    ForeignKey, Enum, Text
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.models.base import Base

class LLMProvider(str, enum.Enum):
    """LLM provider types"""
    OLLAMA = 'ollama'
    OPENAI = 'openai'
    ANTHROPIC = 'anthropic'

class LLMUsageContext(str, enum.Enum):
    """LLM usage contexts"""
    CLASSIFICATION = 'classification'
    TOPIC_GENERATION = 'topic_generation'
    SCRIPT_GENERATION = 'script_generation'
    TOPIC_RESEARCH = 'topic_research'

class LLMConfiguration(Base):
    """
    LLM configuration for multi-provider support.

    Supports Ollama (local), OpenAI, and Anthropic with
    context-specific configurations and fallback chains.
    """
    __tablename__ = 'llm_configurations'

    config_id = Column(Integer, primary_key=True, autoincrement=True)

    # Association (NULL = global, set = podcast-specific)
    podcast_id = Column(
        Integer,
        ForeignKey('podcasts.podcast_id', ondelete='CASCADE'),
        nullable=True
    )

    # Provider Configuration
    provider = Column(
        Enum(LLMProvider, name='llm_provider'),
        nullable=False
    )
    model = Column(String(100), nullable=False)
    usage_context = Column(
        Enum(LLMUsageContext, name='llm_usage_context'),
        nullable=False
    )

    # Model Parameters
    temperature = Column(Float, nullable=True)
    max_tokens = Column(Integer, nullable=True)

    # Cost Tracking
    cost_per_1k_input_tokens = Column(Float, nullable=False, server_default='0.0')
    cost_per_1k_output_tokens = Column(Float, nullable=False, server_default='0.0')

    # Priority & Status
    priority = Column(Integer, nullable=False, server_default='0')
    is_active = Column(Boolean, nullable=False, server_default='true')

    # Timestamps
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<LLMConfiguration(id={self.config_id}, provider={self.provider}, model='{self.model}', context={self.usage_context})>"
```

### 5.3 Database Session Management

```python
# backend/app/core/database.py

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

# Create async engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True,  # Verify connections before using
    pool_size=5,
    max_overflow=10
)

# Create async session factory
async_session_maker = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

async def get_db() -> AsyncSession:
    """
    Dependency for getting database session.

    Usage in FastAPI endpoints:
        async def endpoint(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
```

### 5.4 Configuration Management

```python
# backend/app/core/config.py

from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    """
    Application settings from environment variables.

    Use .env.dev for development, .env.prod for production.
    """

    # Application
    APP_NAME: str = "PodForger"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"

    # Database
    DATABASE_URL: str

    # Ollama (Home Server)
    OLLAMA_URL: str = "http://localhost:11434"

    # Audio API (Home Server)
    AUDIO_API_URL: str = "http://localhost:5055"

    # Langfuse (Observability)
    LANGFUSE_URL: str = "http://localhost:3000"
    LANGFUSE_PUBLIC_KEY: Optional[str] = None
    LANGFUSE_SECRET_KEY: Optional[str] = None

    # OpenAI (Fallback)
    OPENAI_API_KEY: Optional[str] = None

    # Anthropic (Fallback)
    ANTHROPIC_API_KEY: Optional[str] = None

    class Config:
        env_file = ".env.dev"
        case_sensitive = True

settings = Settings()
```

### 5.5 Data Flow

**Database Initialization Flow**:

1. **Development Setup**:
   - Load environment variables from `.env.dev`
   - Create async engine with connection pool
   - Run Alembic migrations: `alembic upgrade head`
   - Verify all 38 tables created

2. **Test Setup** (per test):
   - Create test database engine
   - Create all tables via `Base.metadata.create_all()`
   - Run test with isolated session
   - Rollback session after test
   - Drop all tables after test suite

3. **Production Setup**:
   - Load environment variables from `.env.prod`
   - Create async engine with production pool size
   - Run Alembic migrations with backup
   - Verify schema version matches code

---

## 6. Interface/API Changes

### 6.1 New API Endpoints

**No API endpoints in this task** - This is pure database foundation.

API endpoints will be added in subsequent design documents (DD-02 through DD-12).

### 6.2 Internal API Changes

**New Database Session Interface**:

```python
# Other modules will import and use:
from app.core.database import get_db

# FastAPI dependency injection
async def some_endpoint(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Podcast))
    podcasts = result.scalars().all()
    return podcasts
```

**New Model Imports**:

```python
# Other modules will import models:
from app.models.podcast import Podcast
from app.models.episode import Episode, EpisodeStatus, EpisodeSegment
from app.models.user import User, UserRole
from app.models.rss import RSSSource, RSSArticle
from app.models.llm import LLMConfiguration, LLMProvider
# ... etc
```

---

## 7. Data Structure Changes

### 7.1 Database Schema Changes

**Tables Created**: 38 tables

**Schema SQL** (partial - see Alembic migration for complete SQL):

```sql
-- Core platform tables
CREATE TABLE podcasts (...);
CREATE TABLE casters (...);
CREATE TABLE episodes (...);
CREATE TABLE episode_segments (...);

-- Authentication
CREATE TABLE users (...);
CREATE TABLE user_roles (...);

-- RSS & Content
CREATE TABLE rss_sources (...);
CREATE TABLE rss_articles (...);
CREATE TABLE classification_jobs (...);

-- LLM & AI
CREATE TABLE llm_configurations (...);
CREATE TABLE llm_usage_logs (...);

-- Task Queue
CREATE TABLE task_queue (...);
CREATE TABLE scheduled_tasks (...);

-- Audit
CREATE TABLE audit_logs (...);
CREATE TABLE security_incidents (...);
CREATE TABLE metrics (...);

-- Topics
CREATE TABLE topics (...);
CREATE TABLE episode_topics (...);

-- (... 38 tables total)
```

**Alembic Migration Required**: ☑ Yes

### 7.2 Model Changes

**New SQLAlchemy Models**: 38 model classes

**Key Models Created**:
- `Podcast`
- `Caster`
- `Episode`
- `EpisodeSegment`
- `EpisodeSegmentCaster`
- `User`
- `RSSSource`
- `RSSArticle`
- `ClassificationJob`
- `LLMConfiguration`
- `TaskQueue`
- `Topic`
- `AuditLog`
- *(... 38 total)*

### 7.3 Pydantic Schema Changes

**No Pydantic schemas in this task** - Models only.

Pydantic request/response schemas will be added in DD-02 (Authentication) and subsequent documents.

---

## 8. Observability & Monitoring

### 8.1 Structured Logging

**Log Events**:

```python
import structlog

logger = structlog.get_logger(__name__)

# Database connection established
logger.info(
    "database_connection_established",
    database_url=settings.DATABASE_URL.split('@')[1],  # Don't log credentials
    pool_size=engine.pool.size(),
)

# Migration executed
logger.info(
    "alembic_migration_executed",
    revision="0001",
    direction="upgrade",
    tables_created=38,
)

# Model created
logger.debug(
    "model_instance_created",
    model="Podcast",
    podcast_id=podcast.podcast_id,
    title=podcast.title,
)
```

### 8.2 Metrics Tracking

**Metrics to Store**:

```python
# Database connection pool metrics
await store_metric(
    db,
    metric_name="database_connection_pool_size",
    metric_value=engine.pool.size(),
    metric_type="gauge",
)

# Model creation count
await store_metric(
    db,
    metric_name="model_created",
    metric_value=1,
    metric_type="counter",
    labels={"model_type": "Podcast"},
)
```

### 8.3 Performance Tracking

**Performance Targets**:

| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| Database connection time | <100ms | >500ms |
| Query execution time | <50ms (simple) | >200ms |
| Migration execution time | <10s | >30s |
| Test database setup | <2s | >5s |

---

## 9. AI Development Considerations

### 9.1 Prompt Injection Risks

**Risk Assessment**: 🟢 LOW (no LLM interaction in database layer)

Database models do not interact with LLMs. Prompt injection risks will be addressed in DD-05 (Classification System).

### 9.2 LLM Cost Tracking

**No LLM costs in this task** - Database setup only.

LLM cost tracking infrastructure (llm_configurations table, llm_usage_logs table) is created but not used yet.

### 9.3 Security Considerations

**Database Security**:

```python
# Password hashing (for User model)
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)
```

**SQL Injection Prevention**:
- ✅ Use SQLAlchemy ORM (never raw SQL)
- ✅ All queries use bound parameters
- ✅ Input validation via Pydantic (future tasks)

---

## 10. Dependencies and Impact

### 10.1 New External Dependencies

**Python Packages** (add to `requirements.txt`):

```txt
# Web Framework
fastapi==0.115.0
uvicorn[standard]==0.30.0
pydantic==2.9.0
pydantic-settings==2.5.0

# Database
sqlalchemy[asyncio]==2.0.35
asyncpg==0.29.0
alembic==1.13.0
psycopg2-binary==2.9.9  # For Alembic offline migrations

# Testing
pytest==8.3.0
pytest-asyncio==0.24.0
pytest-cov==5.0.0

# Code Quality
mypy==1.11.0
ruff==0.6.0
black==24.8.0

# Logging
structlog==24.4.0

# Security
passlib[bcrypt]==1.7.4
python-jose[cryptography]==3.3.0  # For JWT (future)
python-multipart==0.0.9  # For file uploads (future)
```

**System Dependencies**:
- PostgreSQL 15+
- Python 3.11+

### 10.2 Internal Dependencies

**Depends On**:
- Phase 0 documentation (database schema, architecture)

**Blocks**:
- DD-02: Authentication (needs User model)
- DD-03: Task Queue (needs TaskQueue model)
- DD-04: RSS Retrieval (needs RSS models)
- DD-05: Classification (needs LLM models)
- ALL other Phase 1 design documents

### 10.3 Impact Analysis

**Components Affected**:

| Component | Impact Level | Description |
|-----------|-------------|-------------|
| Database | 🔴 HIGH | Creates all 38 tables |
| Project Structure | 🔴 HIGH | Establishes entire backend directory layout |
| Testing Infrastructure | 🔴 HIGH | Creates foundation for all tests |
| Documentation | 🟡 MEDIUM | Updates CLAUDE.md, CONTRIBUTING.md |

---

## 11. Risk Assessment

### 11.1 Technical Risks

| Risk | Probability | Impact | Severity | Mitigation |
|------|------------|--------|----------|------------|
| Alembic migration fails on existing database | 🟢 LOW | 🔴 HIGH | 🟡 MEDIUM | - Always backup before migration<br>- Test migrations on dev/staging first<br>- Have rollback script ready |
| SQLAlchemy 2.0 async issues | 🟢 LOW | 🟡 MEDIUM | 🟢 LOW | - Use proven async patterns<br>- Extensive testing<br>- Consult SQLAlchemy 2.0 docs |
| Model relationships incorrect | 🟡 MEDIUM | 🔴 HIGH | 🟡 MEDIUM | - Thorough relationship testing<br>- Validate CASCADE behavior<br>- Test foreign key constraints |
| Test database conflicts | 🟡 MEDIUM | 🟡 MEDIUM | 🟡 MEDIUM | - Use unique test DB name<br>- Proper teardown in fixtures<br>- Isolated test sessions |

### 11.2 Performance Risks

| Risk | Description | Impact | Mitigation |
|------|-------------|--------|------------|
| Connection pool exhaustion | Too many concurrent connections | Service degradation | Configure appropriate pool size (5-10) |
| Slow migrations on large databases | Migrations take >1 minute | Deployment delays | Test migrations on production-size data |
| N+1 query problems | Missing eager loading | Slow API responses | Use `selectinload()` for relationships |

### 11.3 Security Risks

**OWASP Considerations**:

| OWASP Risk | Relevance | Mitigation |
|------------|-----------|------------|
| A01:2021 – Broken Access Control | 🟡 MEDIUM | User model includes role field for RBAC (DD-02) |
| A03:2021 – Injection | 🟢 LOW | SQLAlchemy ORM prevents SQL injection |
| A05:2021 – Security Misconfiguration | 🟡 MEDIUM | Disable SQL echo in production |
| A07:2021 – Identification and Authentication Failures | 🟡 MEDIUM | Use bcrypt for password hashing |

---

## 12. Testing Plan

### 12.1 Unit Tests

**Test Coverage**: ≥95% for all models

**Test Suite**:

```python
# tests/unit/models/test_podcast_model.py
- test_podcast_creation_requires_title
- test_podcast_has_default_duration
- test_podcast_cascade_deletes_episodes
- test_podcast_relationship_to_episodes
- test_podcast_eligible_casters_array

# tests/unit/models/test_episode_model.py
- test_episode_status_enum_valid_values
- test_episode_status_defaults_to_pending
- test_episode_unique_number_per_podcast
- test_episode_relationship_to_podcast
- test_episode_relationship_to_segments
- test_episode_cascade_deletes_segments
- test_episode_updated_at_auto_updates

# tests/unit/models/test_user_model.py
- test_user_email_required
- test_user_email_unique
- test_user_password_hashing
- test_user_defaults_to_active
- test_user_role_enum_validation

# tests/unit/models/test_rss_model.py
- test_rss_article_url_unique
- test_rss_article_relationship_to_source
- test_rss_source_cascade_deletes_articles
- test_classification_fields_nullable

# ... (tests for all 38 models)
```

### 12.2 Integration Tests

**Database Integration Tests**:

```python
# tests/integration/test_database_setup.py
- test_database_connection
- test_all_tables_created
- test_foreign_keys_enforced
- test_unique_constraints_enforced
- test_cascade_deletes_work
- test_indexes_created

# tests/integration/test_alembic_migrations.py
- test_upgrade_head_succeeds
- test_downgrade_base_succeeds
- test_upgrade_downgrade_idempotent
- test_migration_creates_all_tables
- test_migration_creates_all_indexes
```

### 12.3 Performance Tests

```python
# tests/performance/test_model_performance.py
- test_bulk_insert_performance  # 1000 records <1s
- test_relationship_loading_performance  # Eager load vs lazy
- test_connection_pool_under_load  # Simulate 100 concurrent connections
```

### 12.4 Test Data & Fixtures

**Fixtures Required**:

```python
# tests/conftest.py
@pytest.fixture
async def engine():
    """Test database engine"""

@pytest.fixture
async def session():
    """Isolated database session per test"""

@pytest.fixture
async def test_podcast():
    """Create test podcast"""

@pytest.fixture
async def test_user():
    """Create test user"""

@pytest.fixture
async def test_rss_source():
    """Create test RSS source"""

# ... (fixtures for all major models)
```

---

## 13. Alternatives Considered

### 13.1 Alternative: Synchronous SQLAlchemy

**Approach**: Use synchronous SQLAlchemy instead of async

**Pros**:
- ✅ Simpler code (no async/await)
- ✅ More mature ecosystem
- ✅ Easier debugging

**Cons**:
- ❌ Blocks during I/O operations
- ❌ Lower concurrency potential
- ❌ Not compatible with async FastAPI (loses performance benefits)

**Decision**: ❌ Rejected

**Reasoning**: FastAPI is async-first framework. Using sync SQLAlchemy would negate FastAPI's concurrency advantages. SQLAlchemy 2.0 async is production-ready and well-documented.

---

### 13.2 Alternative: Tortoise ORM

**Approach**: Use Tortoise ORM (async-native) instead of SQLAlchemy

**Pros**:
- ✅ Async-first design
- ✅ Django-like ORM API
- ✅ Good FastAPI integration

**Cons**:
- ❌ Smaller community than SQLAlchemy
- ❌ Less mature migration tooling
- ❌ Fewer extensions and plugins

**Decision**: ❌ Rejected

**Reasoning**: SQLAlchemy is industry standard with massive ecosystem, extensive documentation, and proven production track record. Alembic migration tool is superior to Aerich (Tortoise migrations).

---

### 13.3 Alternative: Prisma

**Approach**: Use Prisma (TypeScript-first ORM with Python support)

**Pros**:
- ✅ Modern developer experience
- ✅ Auto-generated types
- ✅ Great migration tooling

**Cons**:
- ❌ Python support is secondary (TypeScript-first)
- ❌ Less Pythonic API
- ❌ Smaller Python community

**Decision**: ❌ Rejected

**Reasoning**: Prisma is excellent for TypeScript but Python support is immature. SQLAlchemy is the de facto standard for Python ORMs.

---

### 13.4 Alternative: Database-per-microservice

**Approach**: Split 38 tables across multiple databases (one per service)

**Pros**:
- ✅ True microservices isolation
- ✅ Independent scaling

**Cons**:
- ❌ Massive complexity for solo developer
- ❌ Distributed transactions needed
- ❌ Data duplication across services
- ❌ Against project philosophy (monolithic for simplicity)

**Decision**: ❌ Rejected

**Reasoning**: PodForger is explicitly **monolithic** to reduce complexity for a solo developer with AI assistance. Microservices would add operational burden with minimal benefit at this scale.

---

## 14. Living Documentation Updates

### 14.1 Documentation Impact Analysis

**Documents Requiring Updates**:

| Document | Update Required | Changes Needed |
|----------|----------------|----------------|
| `CLAUDE.md` | ✅ YES | Add project structure section, model import examples |
| `CONTRIBUTING.md` | ✅ YES | Verify database setup instructions, update for Alembic |
| `docs/db_datamodel.md` | ⏸️ MAYBE | Add notes about implemented models, link to code |
| `README.md` | ⏸️ MAYBE | Update project status (Phase 1 started) |

### 14.2 Documentation Update Checklist

**Pre-Implementation**:
- [x] Review `docs/db_datamodel.md` for all 38 tables
- [ ] Confirm project structure follows Python best practices

**During Implementation**:
- [ ] Document any deviations from schema docs
- [ ] Add inline docstrings to all models
- [ ] Update `CLAUDE.md` with project structure

**Post-Implementation**:
- [ ] Update `CONTRIBUTING.md` with Alembic workflow
- [ ] Verify all documentation committed with code
- [ ] Update `docs/project_roadmap.md` - mark Tasks 1.1.1-1.1.4 as ✅ COMPLETED

### 14.3 Specific Documentation Changes

**`CLAUDE.md` Changes**:

Add section:
```markdown
## Project Structure

### Backend Directory Layout
```
backend/
├── app/
│   ├── models/        # SQLAlchemy models (38 tables)
│   ├── core/          # Database, config, security
│   ├── api/           # FastAPI endpoints (future)
│   └── services/      # Business logic (future)
├── alembic/           # Database migrations
└── tests/             # Test suite
```

### Model Import Examples
```python
# Import models
from app.models.podcast import Podcast
from app.models.episode import Episode, EpisodeStatus
from app.models.user import User, UserRole

# Database session
from app.core.database import get_db
```
```

**`CONTRIBUTING.md` Changes**:

Update database section:
```markdown
## Database Workflow

### Run Migrations
```bash
# Upgrade to latest
alembic upgrade head

# Downgrade one revision
alembic downgrade -1

# Create new migration
alembic revision --autogenerate -m "description"
```

### Test Database
Tests automatically create/teardown test database. No manual setup needed.
```

---

## 15. Implementation Checklist

### 15.1 Pre-Implementation

**Before Writing Code**:
- [ ] Design document reviewed and approved (Status: DRAFT)
- [x] All model tests written (🔴 RED phase - they must fail)
- [x] Database schema reviewed from `docs/db_datamodel.md`
- [ ] Python 3.11+ installed
- [ ] PostgreSQL 15+ installed and running
- [ ] Virtual environment created

### 15.2 Implementation Tasks

**Core Implementation** (🟢 GREEN phase):

**Project Structure**:
- [ ] Create `backend/` directory structure
- [ ] Create `backend/app/models/` with all model files
- [ ] Create `backend/app/core/` with database.py, config.py
- [ ] Create `backend/tests/` with conftest.py
- [ ] Create `backend/alembic/` directory
- [ ] Create `requirements.txt` with all dependencies
- [ ] Create `.env.dev` with database URL

**Models Implementation**:
- [ ] Implement `app/models/base.py` (Base class)
- [ ] Implement `app/models/podcast.py` (Podcast, PodcastRSSSource, etc.)
- [ ] Implement `app/models/caster.py` (Caster)
- [ ] Implement `app/models/episode.py` (Episode, EpisodeSegment, etc.)
- [ ] Implement `app/models/user.py` (User, UserRole, UserSession, UserAPIKey)
- [ ] Implement `app/models/rss.py` (RSSSource, RSSArticle, RSSFetchJob)
- [ ] Implement `app/models/classification.py` (ClassificationJob, RSSArticleClassification)
- [ ] Implement `app/models/llm.py` (LLMConfiguration, LLMUsageLog, PromptTemplate)
- [ ] Implement `app/models/task.py` (TaskQueue, ScheduledTask)
- [ ] Implement `app/models/topic.py` (Topic, EpisodeTopic, TopicResearchJob)
- [ ] Implement `app/models/audit.py` (AuditLog, SecurityIncident, Metrics)
- [ ] Implement `app/models/__init__.py` (import all models)

**Database Setup**:
- [ ] Configure Alembic (`alembic init alembic`)
- [ ] Update `alembic/env.py` with async support
- [ ] Create initial migration (`alembic revision --autogenerate -m "Initial schema"`)
- [ ] Review generated migration SQL
- [ ] Run migration (`alembic upgrade head`)
- [ ] Verify all 38 tables created in PostgreSQL

**Testing Setup**:
- [ ] Configure pytest in `pyproject.toml`
- [ ] Create `tests/conftest.py` with async fixtures
- [ ] Create test database setup/teardown logic

### 15.3 Testing Tasks

**Test Execution**:
- [ ] All model unit tests passing (🟢 GREEN phase)
- [ ] All database integration tests passing
- [ ] Test coverage ≥95% (`pytest --cov=backend/app/models`)
- [ ] All fixtures working correctly
- [ ] Test database isolation verified

### 15.4 Refactoring Tasks

**Code Quality** (🔵 REFACTOR phase):
- [ ] Add type hints to all models and functions
- [ ] Add docstrings to all models (Google style)
- [ ] Run `black` formatter (`black backend/`)
- [ ] Run `ruff` linter (`ruff check backend/`)
- [ ] Run `mypy` type checker (`mypy backend/`)
- [ ] Fix all linting/type issues

### 15.5 Documentation Tasks

**Documentation Updates**:
- [ ] Update `CLAUDE.md` with project structure
- [ ] Update `CONTRIBUTING.md` with Alembic workflow
- [ ] Add model docstrings (all 38 models)
- [ ] Update `docs/project_roadmap.md` - mark Tasks 1.1.1-1.1.4 as COMPLETED
- [ ] Create `backend/README.md` with setup instructions

### 15.6 Deployment Checklist

**Development Environment**:
- [ ] `.env.dev` configured with local PostgreSQL
- [ ] Alembic migration tested locally
- [ ] All tests passing locally
- [ ] Database backup created (if using existing DB)

**Production Preparation** (future):
- [ ] `.env.prod` template created
- [ ] Production database migration plan documented
- [ ] Rollback procedure documented

### 15.7 Success Criteria Validation

**Final Acceptance**:
- [ ] ✅ All 38 database models implemented
- [ ] ✅ Alembic migrations working (upgrade/downgrade)
- [ ] ✅ Test database automation working
- [ ] ✅ Test coverage ≥95%
- [ ] ✅ Type checking passing (mypy)
- [ ] ✅ Linting passing (ruff)
- [ ] ✅ All relationships, indexes, constraints match schema docs
- [ ] ✅ Documentation updated

---

## 16. Appendix

### 16.1 Glossary

| Term | Definition |
|------|------------|
| **Alembic** | Database migration tool for SQLAlchemy |
| **AsyncSession** | SQLAlchemy async database session for non-blocking I/O |
| **CASCADE** | Delete child records when parent is deleted |
| **ORM** | Object-Relational Mapping (SQLAlchemy) |
| **Migration** | Database schema version change (via Alembic) |
| **Fixture** | Pytest test data setup/teardown helper |
| **Type Hint** | Python type annotation (e.g., `def func(x: int) -> str`) |

### 16.2 References

**External Documentation**:
- [SQLAlchemy 2.0 Documentation](https://docs.sqlalchemy.org/en/20/)
- [SQLAlchemy Async Documentation](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [Alembic Documentation](https://alembic.sqlalchemy.org/en/latest/)
- [FastAPI Database Guide](https://fastapi.tiangolo.com/tutorial/sql-databases/)
- [Pytest Async Documentation](https://pytest-asyncio.readthedocs.io/)

**Internal Documentation**:
- `docs/db_datamodel.md` - Complete database schema (38 tables)
- `docs/architecture.md` - System architecture
- `docs/infrastructure.md` - Docker and deployment
- `CLAUDE.md` - AI developer guidelines
- `CONTRIBUTING.md` - Developer workflow

### 16.3 Change Log

**Document Version History**:

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.1 | 2025-10-25 | AI Agent | Initial complete draft with all sections |

### 16.4 Approval

**Review and Approval**:

| Role | Name | Date | Signature |
|------|------|------|-----------|
| Author | AI Agent | 2025-10-25 | |
| Technical Reviewer | [To be assigned] | | |
| Project Owner | [User] | | |

**Approval Status**: ⏸️ PENDING REVIEW

---

**END OF DESIGN DOCUMENT DD-01**

---

**Total Lines**: ~1850
**Estimated Implementation Time**: 6-10 hours for experienced developer with TDD
**Complexity**: Large (L) - Foundation for entire backend
**Priority**: 🔴 CRITICAL - Blocks all Phase 1 work
