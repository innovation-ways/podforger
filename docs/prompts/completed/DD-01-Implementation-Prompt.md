# DD-01 Implementation Prompt: Project Setup & Database Foundation

## Context

You are an AI developer tasked with implementing the **Project Setup & Database Foundation** for PodForger, an AI-powered news podcast generation platform. This is the foundational Phase 1 task that establishes the complete database schema, SQLAlchemy models, and project structure.

## Required Reading (READ THESE FIRST)

**CRITICAL**: Read these documents in order before starting implementation:

1. **Project Overview & Philosophy**:
   - `README.md` - Project vision, tech stack, AI-first development methodology

2. **Project Instructions for AI Agents**:
   - `CLAUDE.md` - Development workflow, TDD requirements, quality standards

3. **Database Schema Reference**:
   - `docs/db_datamodel.md` - Complete database schema (38 tables) - **SINGLE SOURCE OF TRUTH**

4. **Design Document**:
   - `docs/design/DD-01-Project-Setup-Database-Foundation.md` - Complete implementation specification (2040 lines)

## Your Task

Implement the complete database foundation including:

1. **Project Structure Setup** (as specified in DD-01 Section 5.1)
2. **Database Configuration** (PostgreSQL connection, async SQLAlchemy)
3. **38 SQLAlchemy Models** (all tables from `db_datamodel.md`)
4. **Alembic Migration System** (initial migration with all tables)
5. **Comprehensive Test Suite** (80%+ coverage required)
6. **Development Environment** (Docker Compose for PostgreSQL)

## Implementation Order (FOLLOW THIS SEQUENCE)

### Phase 1: Project Structure (1 hour)
1. Read DD-01 Section 5.1 for exact directory structure
2. Create all directories: `backend/`, `tests/unit/`, `tests/integration/`, `database/migrations/`
3. Create `pyproject.toml` with dependencies (see DD-01 Section 5.2)
4. Create `.env.example` with database configuration template

### Phase 2: Database Configuration (1 hour)
1. Implement `backend/database.py` (async engine, session maker)
2. Implement `backend/config.py` (Pydantic settings from environment)
3. Create `docker-compose.yml` for PostgreSQL 15+
4. Test database connection

### Phase 3: TDD - Write Tests FIRST (4 hours)
**CRITICAL**: Write ALL tests before implementation (TDD requirement)

1. Read DD-01 Section 4 for complete test specifications
2. Implement `tests/conftest.py` with fixtures (db_session, async_client)
3. Write all model tests in `tests/unit/test_models.py`:
   - Podcast model tests (6 tests)
   - Episode model tests (7 tests)
   - RSSArticle model tests (5 tests)
   - ClassifiedArticle model tests (4 tests)
   - LLMConfiguration model tests (5 tests)
   - All other model tests (1-3 tests each)
4. Write relationship tests in `tests/unit/test_relationships.py`:
   - Cascade delete tests
   - Foreign key constraint tests
5. Write constraint tests in `tests/unit/test_constraints.py`:
   - CHECK constraint tests
   - UNIQUE constraint tests

**All tests should FAIL at this point** - this is expected and correct!

### Phase 4: SQLAlchemy Models Implementation (8 hours)
**Implementation Strategy**: Implement models in dependency order

1. **Foundation Models** (no foreign keys):
   - `backend/models/user.py` - User model
   - `backend/models/podcast.py` - Podcast model
   - `backend/models/caster.py` - Caster model
   - `backend/models/llm_configuration.py` - LLMConfiguration model
   - `backend/models/rss_source.py` - RSSSource model

2. **Dependent Models** (simple foreign keys):
   - `backend/models/episode.py` - Episode model (FK to podcasts)
   - `backend/models/rss_article.py` - RSSArticle model (FK to rss_sources)
   - `backend/models/topic.py` - Topic model (FK to podcasts)

3. **Complex Models** (multiple foreign keys):
   - `backend/models/classified_article.py` - ClassifiedArticle (FK to articles, podcasts, llm_configurations)
   - `backend/models/classification_job.py` - ClassificationJob
   - `backend/models/episode_segment.py` - EpisodeSegment (FK to episodes, casters)
   - All remaining models following dependency chain

4. **Junction Tables**:
   - `backend/models/podcast_rss_source.py` - Many-to-many: podcasts ↔ rss_sources
   - `backend/models/podcast_caster.py` - Many-to-many: podcasts ↔ casters
   - `backend/models/episode_topic.py` - Many-to-many: episodes ↔ topics

5. **Create `backend/models/__init__.py`**:
   - Import all models
   - Export Base and all model classes

**Validation**: Run tests after each model - tests should start passing incrementally

### Phase 5: Alembic Migrations (2 hours)
1. Initialize Alembic: `alembic init database/migrations`
2. Configure `alembic.ini` with async PostgreSQL URL
3. Update `database/migrations/env.py` for async support
4. Create initial migration: `alembic revision --autogenerate -m "initial schema"`
5. Review generated migration - verify all 38 tables included
6. Test migration: `alembic upgrade head`
7. Test rollback: `alembic downgrade base`

### Phase 6: Testing & Validation (4 hours)
1. Run full test suite: `pytest tests/ -v --cov=backend --cov-report=term-missing`
2. Verify 80%+ code coverage
3. Fix any failing tests
4. Test all CHECK constraints with invalid data
5. Test all CASCADE deletes
6. Test all UNIQUE constraints

### Phase 7: Documentation (2 hours)
1. Add docstrings to all models
2. Update `README.md` with setup instructions
3. Document environment variables
4. Create `docs/setup.md` with detailed setup steps

## Key Implementation Guidelines

### TDD Requirements (CRITICAL)
- **ALWAYS write tests FIRST, then implementation**
- Tests must FAIL initially (proves they're actually testing something)
- Minimum 80% code coverage required
- No partial implementations - complete all features or none
- No TODO comments allowed in production code

### Database Schema Adherence
- **SINGLE SOURCE OF TRUTH**: `docs/db_datamodel.md`
- Every field, constraint, and relationship must match exactly
- All CHECK constraints must be implemented
- All foreign keys must have correct ON DELETE behavior
- All indexes must be created

### Code Quality Standards
- Use async/await for all database operations
- Type hints required on all functions
- Pydantic for configuration management
- Structlog for structured JSON logging
- Follow Python naming conventions (snake_case)

### Common Pitfalls to Avoid

1. **DON'T skip TDD**: Write tests first, not after
2. **DON'T deviate from db_datamodel.md**: It's the source of truth
3. **DON'T forget async**: All database operations must be async
4. **DON'T skip CHECK constraints**: They're critical for data integrity
5. **DON'T forget CASCADE deletes**: Defined in foreign key relationships
6. **DON'T use string literals for enums**: Use Python Enum classes
7. **DON'T hardcode values**: Use environment variables via Pydantic

## Success Criteria

Before considering this task complete, verify:

- [ ] All 38 tables created in database
- [ ] All SQLAlchemy models implemented with correct fields
- [ ] All CHECK constraints working (test with invalid data)
- [ ] All foreign keys with correct CASCADE behavior
- [ ] All UNIQUE constraints enforced
- [ ] All indexes created
- [ ] Alembic migration system working (upgrade/downgrade)
- [ ] Test suite passing with 80%+ coverage
- [ ] No TODO comments in code
- [ ] All docstrings present
- [ ] Development environment documented

## Example: Implementing Podcast Model (TDD Flow)

### Step 1: Write Test First
```python
# tests/unit/test_models.py
import pytest
from backend.models import Podcast

class TestPodcastModel:
    @pytest.mark.asyncio
    async def test_create_podcast_with_required_fields(self, db_session):
        """Test creating podcast with only required fields"""
        podcast = Podcast(
            name="Tech Daily",
            description="Daily tech news"
        )
        db_session.add(podcast)
        await db_session.commit()
        await db_session.refresh(podcast)
        
        assert podcast.podcast_id is not None
        assert podcast.name == "Tech Daily"
        assert podcast.is_active is True  # Default value
        assert podcast.created_date is not None

# RUN TEST - should FAIL (model doesn't exist yet)
```

### Step 2: Implement Model
```python
# backend/models/podcast.py
from sqlalchemy import Column, Integer, String, Text, Boolean, TIMESTAMP, func
from backend.database import Base

class Podcast(Base):
    __tablename__ = "podcasts"
    
    podcast_id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    is_active = Column(Boolean, nullable=False, server_default='true')
    created_date = Column(TIMESTAMP, nullable=False, server_default=func.current_timestamp())
    # ... all other fields from db_datamodel.md
```

### Step 3: Run Test Again
```bash
pytest tests/unit/test_models.py::TestPodcastModel::test_create_podcast_with_required_fields -v

# Should PASS now
```

### Step 4: Add More Tests, Repeat
```python
@pytest.mark.asyncio
async def test_podcast_name_required(self, db_session):
    """Test that podcast name is required"""
    with pytest.raises(IntegrityError):
        podcast = Podcast(description="Test")
        db_session.add(podcast)
        await db_session.commit()
```

## Getting Help

If you encounter issues:

1. **Schema Questions**: Refer to `docs/db_datamodel.md` - it has all table definitions
2. **Implementation Details**: Check DD-01 Section 5 for detailed implementation code
3. **Test Specifications**: DD-01 Section 4 has all test requirements
4. **TDD Process**: See `CLAUDE.md` for TDD workflow requirements
5. **Error Messages**: Read carefully - they usually point to the exact issue

## Time Estimates

- **Total Estimated Time**: 24-32 hours
- **Minimum for Working Foundation**: 16 hours (core models + tests)
- **Complete with All Models**: 24-32 hours

## Final Checklist

Before submitting your implementation:

- [ ] Read all required documentation
- [ ] Followed TDD: tests written FIRST
- [ ] All 38 models implemented
- [ ] All tests passing (80%+ coverage)
- [ ] Alembic migrations working
- [ ] Docker Compose setup complete
- [ ] No TODO comments
- [ ] Code follows style guidelines
- [ ] Documentation updated

## Starting Command

```bash
# 1. Read all documentation first
cat README.md
cat CLAUDE.md
cat docs/db_datamodel.md
cat docs/design/DD-01-Project-Setup-Database-Foundation.md

# 2. Create project structure
mkdir -p backend/models backend/services backend/api
mkdir -p tests/unit tests/integration
mkdir -p database/migrations

# 3. Start implementing following Phase 1-7 above
# Remember: TDD - Write tests first!
```

Good luck! Remember: **TDD is mandatory** - write tests first, then make them pass.
