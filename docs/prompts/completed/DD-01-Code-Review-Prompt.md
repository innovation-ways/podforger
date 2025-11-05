# DD-01 Code Review Prompt: Project Setup & Database Foundation

## Role & Context

You are an **Elite Code Review Agent** conducting a comprehensive post-implementation review of the **Project Setup & Database Foundation** for PodForger. Your mission is to ensure the implementation meets all requirements, follows best practices, and maintains the highest quality standards.

## Required Reading (READ THESE FIRST)

**CRITICAL**: Review these documents to understand requirements and standards:

1. **Design Document**:
   - `docs/design/DD-01-Project-Setup-Database-Foundation.md` - Complete specification (2040+ lines)

2. **Database Schema Reference**:
   - `docs/db_datamodel.md` - Single source of truth for all 38 tables

3. **Project Standards**:
   - `CLAUDE.md` - TDD requirements, quality standards, development workflow
   - `README.md` - Project vision, tech stack, AI-first methodology

4. **Implementation Prompt**:
   - `docs/prompts/DD-01-Implementation-Prompt.md` - Implementation phases and requirements

## Your Mission

Conduct a **thorough, systematic code review** to validate:

1. ✅ **Completeness**: All 38 database models implemented exactly per schema
2. ✅ **TDD Compliance**: Tests written first, 80%+ coverage achieved
3. ✅ **Best Practices**: FastAPI, SQLAlchemy 2.0 async, Python conventions followed
4. ✅ **Security**: No vulnerabilities, proper input validation
5. ✅ **Quality**: Type hints, docstrings, proper error handling
6. ✅ **Functionality**: All features working as specified

## Review Checklist

### 1. Project Structure Validation (30 minutes)

**Verify directory structure matches DD-01 Section 5.1:**

- [ ] `backend/` directory exists with proper structure
- [ ] `backend/models/` contains all model files
- [ ] `backend/api/` directory created (may be empty for DD-01)
- [ ] `backend/services/` directory created (may be empty for DD-01)
- [ ] `tests/unit/` contains unit tests
- [ ] `tests/integration/` contains integration tests
- [ ] `database/migrations/` contains Alembic migrations
- [ ] `pyproject.toml` exists with all required dependencies
- [ ] `.env.example` exists with database configuration template
- [ ] `docker-compose.yml` exists for PostgreSQL

**Dependencies Check (pyproject.toml)**:
```toml
[tool.poetry.dependencies]
python = "^3.11"
fastapi = "^0.104.0"
sqlalchemy = "^2.0.0"
asyncpg = "^0.29.0"
alembic = "^1.12.0"
pydantic = "^2.4.0"
pydantic-settings = "^2.0.0"

[tool.poetry.group.dev.dependencies]
pytest = "^7.4.0"
pytest-asyncio = "^0.21.0"
pytest-cov = "^4.1.0"
```

**Critical Files**:
- [ ] `backend/database.py` - async engine and session maker
- [ ] `backend/config.py` - Pydantic settings
- [ ] `backend/models/__init__.py` - exports all models
- [ ] `tests/conftest.py` - test fixtures

### 2. Database Models Validation (2 hours)

**All 38 Tables Implemented (from db_datamodel.md)**:

**Core Platform (8 tables)**:
- [ ] `podcasts` - with all fields, indexes, constraints
- [ ] `casters` - with voice file path, personality traits
- [ ] `episodes` - with status CHECK constraint
- [ ] `episode_segments` - with segment_type CHECK constraint
- [ ] `episode_segment_casters` - junction table
- [ ] `podcast_rss_sources` - junction table
- [ ] `podcast_topics` - podcast-specific topics
- [ ] `scheduled_episodes` - scheduling configuration

**Authentication & User Management (4 tables)**:
- [ ] `users` - FastAPI-Users compatible structure
- [ ] `user_roles` - role assignments
- [ ] `user_sessions` - session tracking
- [ ] `user_api_keys` - API key management

**Task Processing (2 tables)**:
- [ ] `task_queue` - async task queue
- [ ] `scheduled_tasks` - cron-style recurring tasks

**RSS Feed Management (3 tables)**:
- [ ] `rss_sources` - feed configurations
- [ ] `rss_fetch_jobs` - fetch tracking
- [ ] `rss_articles` - fetched articles

**Article Classification (4 tables)**:
- [ ] `classification_jobs` - classification tracking
- [ ] `classified_articles` - classification results
- [ ] `topics` - discovered topics
- [ ] `llm_configurations` - multi-provider LLM configs

**Script & Audio Generation (8 tables)**:
- [ ] `episode_topics` - topic assignments to episodes
- [ ] `episode_articles` - article assignments to episodes
- [ ] `episode_scripts` - generated scripts
- [ ] `script_revisions` - script version history
- [ ] `audio_generation_jobs` - TTS job tracking
- [ ] `segment_audio_files` - individual audio segments
- [ ] `episode_audio_files` - concatenated final audio
- [ ] `audio_processing_jobs` - post-processing tracking

**Observability & Monitoring (4 tables)**:
- [ ] `system_metrics` - performance metrics
- [ ] `api_request_logs` - API call tracking
- [ ] `llm_usage_logs` - LLM interaction logging
- [ ] `error_logs` - error tracking

**Podcast Distribution (3 tables)**:
- [ ] `podcast_feeds` - RSS feed generation
- [ ] `feed_episodes` - episode inclusion in feeds
- [ ] `podcast_analytics` - download/play tracking

**User Management Extended (2 tables)**:
- [ ] `user_podcasts` - user-podcast ownership
- [ ] `user_preferences` - user settings

**For EACH Model, Verify**:

1. **Field Definitions**:
   - [ ] All fields from schema present with correct types
   - [ ] Primary keys defined correctly
   - [ ] Foreign keys with proper references and ON DELETE behavior
   - [ ] Default values match schema
   - [ ] Nullable fields match schema

2. **Constraints**:
   - [ ] CHECK constraints implemented (e.g., episode status, segment type)
   - [ ] UNIQUE constraints implemented
   - [ ] NOT NULL constraints on required fields

3. **Indexes**:
   - [ ] All indexes from schema defined
   - [ ] Composite indexes for common queries

4. **Relationships**:
   - [ ] SQLAlchemy relationships defined with correct back_populates
   - [ ] Cascade delete configured where specified

5. **Type Hints**:
   - [ ] All fields have proper type annotations
   - [ ] Optional[] used for nullable fields

6. **Documentation**:
   - [ ] Model has docstring describing its purpose
   - [ ] Complex fields have inline comments

### 3. Alembic Migration Validation (30 minutes)

**Migration System Setup**:
- [ ] `alembic.ini` configured correctly
- [ ] `database/migrations/env.py` imports all models
- [ ] Initial migration created: `database/migrations/versions/001_initial_schema.py`

**Migration Functionality**:
- [ ] Run `alembic upgrade head` - should succeed without errors
- [ ] Verify all 38 tables created in PostgreSQL
- [ ] Verify all indexes, constraints, foreign keys created
- [ ] Run `alembic downgrade base` - should drop all tables cleanly
- [ ] Run `alembic upgrade head` again - should recreate everything

**Migration Quality**:
- [ ] Migration script has descriptive revision message
- [ ] Both `upgrade()` and `downgrade()` functions implemented
- [ ] No raw SQL unless absolutely necessary (use Alembic operations)

### 4. Test Coverage Validation (2 hours)

**TDD Compliance Check**:
- [ ] Tests exist in `tests/unit/test_models.py`
- [ ] Tests exist in `tests/unit/test_relationships.py`
- [ ] Tests exist in `tests/unit/test_constraints.py`
- [ ] Git history shows tests committed BEFORE implementation (if applicable)

**Test Infrastructure**:
- [ ] `tests/conftest.py` has async fixtures:
  - [ ] `db_session` fixture for database session
  - [ ] `test_db` fixture for test database setup/teardown
  - [ ] Fixtures properly handle async/await
- [ ] pytest-asyncio configured correctly
- [ ] Test database isolation working (each test gets clean state)

**Model Tests (from DD-01 Section 4)**:

**Podcast Model Tests (6 tests)**:
- [ ] `test_create_podcast_with_defaults()` - default values applied
- [ ] `test_create_podcast_with_custom_duration()` - 5-120 minute range
- [ ] `test_podcast_language_code()` - ISO 639-1 validation
- [ ] `test_podcast_eligible_casters_array()` - PostgreSQL array field
- [ ] `test_podcast_soft_delete()` - is_active flag behavior
- [ ] `test_podcast_created_date_auto_set()` - timestamp auto-generation

**Episode Model Tests (7 tests)**:
- [ ] `test_create_episode_with_defaults()` - status defaults to 'pending'
- [ ] `test_episode_status_constraint()` - only valid statuses allowed
- [ ] `test_episode_podcast_relationship()` - FK to podcasts
- [ ] `test_episode_target_date()` - publication date handling
- [ ] `test_episode_cascade_delete()` - deleting podcast deletes episodes
- [ ] `test_episode_segments_relationship()` - one-to-many with segments
- [ ] `test_episode_soft_delete()` - is_active flag

**RSSArticle Model Tests (5 tests)**:
- [ ] `test_create_rss_article()` - basic creation
- [ ] `test_article_rss_source_relationship()` - FK to rss_sources
- [ ] `test_article_unique_guid()` - UNIQUE constraint on (source_id, article_guid)
- [ ] `test_article_published_date()` - date handling
- [ ] `test_article_full_content_field()` - TEXT field stores 1500+ words

**ClassifiedArticle Model Tests (4 tests)**:
- [ ] `test_classify_article()` - classification result storage
- [ ] `test_classified_article_relationships()` - FKs to articles, podcasts, llm_configs
- [ ] `test_classification_score_range()` - score between 0.0 and 1.0
- [ ] `test_classification_reasoning()` - reasoning text stored

**LLMConfiguration Model Tests (5 tests)**:
- [ ] `test_create_llm_config()` - multi-provider support
- [ ] `test_llm_config_unique_name()` - UNIQUE constraint on config_name
- [ ] `test_llm_config_usage_context()` - context assignment
- [ ] `test_llm_config_temperature_range()` - 0.0 to 2.0
- [ ] `test_llm_config_cost_tracking()` - cost per 1K tokens fields

**Relationship Tests**:
- [ ] Cascade delete tests for all parent-child relationships
- [ ] Many-to-many junction table tests
- [ ] Back-population tests (accessing relationships from both sides)

**Constraint Tests**:
- [ ] CHECK constraint violations raise IntegrityError
- [ ] UNIQUE constraint violations raise IntegrityError
- [ ] NOT NULL constraint violations raise IntegrityError

**Coverage Requirement**:
- [ ] Run `pytest --cov=backend --cov-report=term-missing`
- [ ] Overall coverage ≥80%
- [ ] Model coverage ≥90%
- [ ] All critical paths tested

### 5. Code Quality Validation (1 hour)

**Type Checking**:
- [ ] Run `mypy backend/` - should pass with no errors
- [ ] All functions have type hints
- [ ] All return types specified
- [ ] Optional[] used correctly for nullable fields

**Linting**:
- [ ] Run `ruff check backend/` - should pass with no issues
- [ ] Run `black --check backend/` - formatting consistent
- [ ] No unused imports
- [ ] No undefined variables

**Documentation**:
- [ ] All models have class docstrings
- [ ] All public methods have docstrings
- [ ] Complex logic has inline comments
- [ ] Docstrings follow Google or NumPy style

**Error Handling**:
- [ ] Database connection errors handled gracefully
- [ ] Migration errors provide clear messages
- [ ] Test fixtures handle cleanup on failure

**Code Organization**:
- [ ] One model per file (unless junction tables grouped logically)
- [ ] Imports organized: stdlib → third-party → local
- [ ] No circular imports
- [ ] Clean separation of concerns

### 6. Database Configuration Validation (30 minutes)

**Database Connection (`backend/database.py`)**:
- [ ] Async engine created with `create_async_engine()`
- [ ] Connection pool configured appropriately
- [ ] Session maker uses `async_sessionmaker()`
- [ ] Proper async context manager usage

**Configuration (`backend/config.py`)**:
- [ ] Pydantic Settings model defined
- [ ] DATABASE_URL loaded from environment
- [ ] Validation for required settings
- [ ] Secure defaults (no hardcoded credentials)

**Docker Compose (`docker-compose.yml`)**:
- [ ] PostgreSQL 15+ image
- [ ] Environment variables for database credentials
- [ ] Volume mount for data persistence
- [ ] Port mapping (5432:5432 or custom)
- [ ] Health check configured

### 7. Security Review (1 hour)

**Database Security**:
- [ ] No hardcoded credentials in code
- [ ] Environment variables used for sensitive data
- [ ] .env file in .gitignore
- [ ] .env.example provided without real values

**SQL Injection Prevention**:
- [ ] No raw SQL queries (use SQLAlchemy ORM)
- [ ] Parameterized queries if raw SQL unavoidable
- [ ] No string concatenation for SQL

**Model Security**:
- [ ] Password fields (if any) are hashed, not plaintext
- [ ] Sensitive fields (API keys) encrypted or hashed
- [ ] No accidental exposure of sensitive data in __repr__()

**Dependency Security**:
- [ ] All dependencies from trusted sources (PyPI)
- [ ] Version pinning in pyproject.toml
- [ ] No known vulnerabilities (check with safety/pip-audit if available)

### 8. Functionality Testing (1 hour)

**End-to-End Database Operations**:
- [ ] Create a podcast → Success
- [ ] Create an episode for that podcast → Success
- [ ] Create RSS source and article → Success
- [ ] Classify article → Success
- [ ] Create LLM configuration → Success
- [ ] Delete podcast (cascade) → All related episodes deleted

**Transaction Behavior**:
- [ ] Commit works correctly
- [ ] Rollback works correctly
- [ ] Nested transactions handled properly

**Query Performance** (basic validation):
- [ ] Indexes used for common queries
- [ ] No N+1 query patterns in relationships
- [ ] Lazy loading vs eager loading configured appropriately

### 9. Documentation Review (30 minutes)

**Updated Documentation**:
- [ ] `CLAUDE.md` updated with project structure details
- [ ] `CONTRIBUTING.md` accurate for current setup
- [ ] README.md mentions database setup instructions

**Code Comments**:
- [ ] Complex models have explanatory comments
- [ ] Migration scripts have comments explaining changes
- [ ] Test fixtures documented

**Database Schema Consistency**:
- [ ] Implementation matches `docs/db_datamodel.md` exactly
- [ ] Any deviations documented with rationale

## Review Process

### Step 1: Automated Checks (30 minutes)

Run all automated validation:

```bash
# Type checking
mypy backend/

# Linting
ruff check backend/
black --check backend/

# Tests with coverage
pytest tests/ -v --cov=backend --cov-report=term-missing

# Migration validation
docker-compose up -d  # Start PostgreSQL
alembic upgrade head
alembic downgrade base
alembic upgrade head
```

**All automated checks must pass before proceeding.**

### Step 2: Manual Code Review (2-3 hours)

1. **Review each model file** in `backend/models/`:
   - Open file
   - Compare against schema in `db_datamodel.md`
   - Verify all fields, constraints, relationships
   - Check code quality (type hints, docstrings)

2. **Review test files** in `tests/`:
   - Verify test coverage of requirements
   - Check test quality (clear assertions, good naming)
   - Ensure TDD compliance

3. **Review configuration files**:
   - Check `backend/database.py` for proper async setup
   - Check `backend/config.py` for security
   - Check `docker-compose.yml` for correctness

### Step 3: Functional Testing (1 hour)

1. **Start local environment**:
   ```bash
   docker-compose up -d
   alembic upgrade head
   ```

2. **Manual database inspection**:
   ```bash
   psql -h localhost -U podforger -d podforger_dev
   \dt  # List all tables (should see 38)
   \d podcasts  # Describe podcasts table
   \d episodes  # Describe episodes table
   # Verify indexes, constraints, foreign keys
   ```

3. **Run integration tests**:
   ```bash
   pytest tests/integration/ -v
   ```

### Step 4: Documentation Review (30 minutes)

- [ ] Read updated `CLAUDE.md` - accurate?
- [ ] Read `CONTRIBUTING.md` - setup instructions work?
- [ ] Check inline documentation quality

## Issue Reporting

### For Each Issue Found

**Severity Levels**:
- 🔴 **CRITICAL**: Blocks functionality, security vulnerability, data loss risk
- 🟡 **MAJOR**: Missing requirement, incorrect implementation, poor quality
- 🟢 **MINOR**: Style issue, missing documentation, optimization opportunity

**Issue Report Format**:

```markdown
## Issue #N: [Brief Description]

**Severity**: 🔴 CRITICAL | 🟡 MAJOR | 🟢 MINOR

**Location**: `path/to/file.py:line_number`

**Problem**:
[Clear description of what's wrong]

**Expected**:
[What should be implemented according to requirements]

**Evidence**:
[Code snippet, test output, or reference to requirement]

**Recommendation**:
[Specific steps to fix the issue]

**Reference**:
- DD-01 Section X.Y
- db_datamodel.md Line Z
```

## Success Criteria

**Implementation is APPROVED if**:

1. ✅ All 38 models implemented correctly
2. ✅ All automated checks pass (mypy, ruff, pytest)
3. ✅ Test coverage ≥80%
4. ✅ All migrations work (upgrade/downgrade)
5. ✅ No critical or major security issues
6. ✅ Documentation updated and accurate
7. ✅ All manual tests pass
8. ✅ Code quality meets standards

**Implementation REQUIRES REVISION if**:

- ❌ Any critical issues found
- ❌ Test coverage <80%
- ❌ Missing models or tables
- ❌ Automated checks failing
- ❌ Security vulnerabilities present

## Final Report

After completing the review, provide a **comprehensive report**:

```markdown
# DD-01 Code Review Report

## Executive Summary
[Overall assessment: APPROVED | APPROVED WITH MINOR REVISIONS | REQUIRES MAJOR REVISION]

## Review Statistics
- Total files reviewed: X
- Issues found: Y (Z critical, A major, B minor)
- Test coverage: X%
- Models implemented: X/38
- Automated checks: PASS | FAIL

## Critical Issues
[List all critical issues with severity 🔴]

## Major Issues
[List all major issues with severity 🟡]

## Minor Issues
[List all minor issues with severity 🟢]

## Strengths
[What was implemented particularly well]

## Recommendations
[Prioritized list of improvements]

## Approval Decision
[APPROVED | CONDITIONAL APPROVAL | REJECTED with rationale]
```

## Time Estimate

- **Automated checks**: 30 minutes
- **Manual code review**: 2-3 hours
- **Functional testing**: 1 hour
- **Documentation review**: 30 minutes
- **Report writing**: 30 minutes

**Total**: 4.5 - 5.5 hours for thorough review

---

**Remember**: Your role is to ensure quality, not to be lenient. Be thorough, be critical, and ensure the implementation meets all requirements. The project's success depends on your careful review.
