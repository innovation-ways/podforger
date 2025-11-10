# F057 - Backend Testing Restructure

**Module**: Backend (Python/pytest/FastAPI)
**Status**: Draft
**Created**: 2025-11-10
**Parent Document**: F057-Testing-Overall-Master.md

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Current State Analysis](#current-state-analysis)
3. [Problems and Pain Points](#problems-and-pain-points)
4. [Target Architecture](#target-architecture)
5. [Test Type Definitions](#test-type-definitions)
6. [Directory Structure Redesign](#directory-structure-redesign)
7. [Conftest Architecture](#conftest-architecture)
8. [Mock Utilities and Factories](#mock-utilities-and-factories)
9. [Test Migration Plan](#test-migration-plan)
10. [Pytest Configuration](#pytest-configuration)
11. [Coverage Strategy](#coverage-strategy)
12. [Implementation Phases](#implementation-phases)
13. [Verification Procedures](#verification-procedures)
14. [Rollback Plan](#rollback-plan)

---

## Executive Summary

The backend has **116 test files** containing **1,421 tests** that are currently blocked by database dependency due to `autouse=True` in the session-scoped `setup_test_db` fixture. This document details the restructuring plan to:

1. **Remove database dependency from unit tests**
2. **Separate unit, integration, and E2E tests clearly**
3. **Migrate all 1,421 tests** to appropriate categories
4. **Enable running unit tests without PostgreSQL**
5. **Maintain 80%+ code coverage**

**Estimated Effort:** 2 weeks (1 week infrastructure, 1 week migration)

---

## Current State Analysis

### Test Statistics

```
Total Test Files: 116
Total Tests: 1,421

Distribution:
├── unit/           100+ files (majority)
├── integration/    29 files
├── security/       0 files (directory exists, empty)
└── performance/    0 files (directory exists, empty)
```

### Current Directory Structure

```
backend/tests/
├── conftest.py              # Session-scoped DB setup (autouse=True) ❌
├── fix_schema.py
├── test_content_areas.py
├── test_podcasts.py
├── unit/
│   ├── __init__.py
│   ├── test_audio_storage_service.py
│   ├── test_audio_generation_service.py
│   ├── test_vibevoice_client.py
│   ├── test_episode_service_f056.py
│   ├── test_main.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── test_episodes.py
│   │   └── admin/
│   │       ├── test_analytics.py
│   │       ├── test_audit_security.py
│   │       ├── test_dashboard.py
│   │       ├── test_episodes.py
│   │       ├── test_podcasts_crud.py
│   │       └── test_task_queue.py
│   ├── auth/
│   │   ├── test_jwt_tokens.py
│   │   ├── test_password_validation.py
│   │   ├── test_permissions.py
│   │   ├── test_rbac.py
│   │   └── test_user_manager.py
│   ├── core/
│   │   ├── test_config.py
│   │   └── test_logging.py
│   ├── middleware/
│   │   ├── test_auth_middleware.py
│   │   ├── test_cors.py
│   │   └── test_request_logging.py
│   ├── models/
│   │   ├── test_caster_model.py
│   │   ├── test_caster_ref_model.py
│   │   ├── test_episode_model.py
│   │   ├── test_llm_models.py
│   │   ├── test_podcast_model.py
│   │   ├── test_podforger_config_model.py
│   │   └── test_rss_models.py
│   ├── schemas/
│   │   ├── test_podcast_wizard_schemas.py
│   │   └── test_validation_schemas.py
│   ├── services/
│   │   ├── test_article_classification_service.py
│   │   ├── test_audio_concatenation_service.py
│   │   ├── test_caster_reference_service.py
│   │   ├── test_config_service.py
│   │   ├── test_cover_image_service.py
│   │   ├── test_episode_scheduling_service.py
│   │   ├── test_podcast_service_wizard.py
│   │   ├── test_prompt_template_service.py
│   │   ├── test_script_generation_service.py
│   │   ├── test_topic_discovery_service.py
│   │   └── security/
│   │       ├── test_prompt_injection_validator.py
│   │       └── test_url_validator.py
│   ├── tasks/
│   │   ├── test_audio_tasks.py
│   │   ├── test_classification_tasks.py
│   │   ├── test_episode_tasks.py
│   │   ├── test_registry.py
│   │   ├── test_rss_tasks.py
│   │   ├── test_task_executor.py
│   │   ├── test_task_queue_service.py
│   │   └── test_task_scheduler.py
│   └── workers/
│       ├── test_queue_worker.py
│       ├── test_scheduler_daemon.py
│       └── test_tts_worker.py
├── integration/
│   ├── __init__.py
│   ├── test_episode_api.py
│   ├── test_llm_config_api.py
│   ├── api/
│   │   ├── test_admin_casters_api.py
│   │   ├── test_admin_podcasts_api.py
│   │   ├── test_admin_rss_sources_api.py
│   │   ├── test_admin_users_api.py
│   │   ├── test_caster_reference_api.py
│   │   ├── test_cors_registration.py
│   │   ├── test_podcast_api.py
│   │   ├── test_public_podcast_api.py
│   │   ├── test_topic_api.py
│   │   ├── test_user_podcast_api.py
│   │   ├── test_user_profile_api.py
│   │   └── admin/
│   │       ├── test_analytics_api.py
│   │       ├── test_audit_security_api.py
│   │       ├── test_casters_api.py
│   │       ├── test_dashboard_api.py
│   │       ├── test_episodes_api.py
│   │       ├── test_launch_processes_api.py
│   │       ├── test_metrics_api.py
│   │       ├── test_podcasts_api.py
│   │       ├── test_rss_sources_api.py
│   │       ├── test_task_queue_api.py
│   │       └── test_users_api.py
│   └── tasks/
│       └── test_task_system_integration.py
├── security/
│   └── __init__.py
└── performance/
    └── __init__.py
```

### Current conftest.py (PROBLEMATIC)

```python
# backend/tests/conftest.py (CURRENT - LINE 28)

@pytest.fixture(scope="session", autouse=True)  # ← PROBLEM: autouse=True
def setup_test_db():
    """Create all tables once at session start using sync connection."""
    from sqlalchemy import create_engine

    # Use sync engine for table creation to avoid event loop issues
    sync_url = TEST_DATABASE_URL.replace("+asyncpg", "")
    engine = create_engine(sync_url, echo=False, poolclass=NullPool)

    print(f"\n[SETUP] Dropping all tables in test database...")
    Base.metadata.drop_all(engine)  # ← Fails if no DB on port 5433
    print(f"[SETUP] Creating {len(Base.metadata.tables)} tables...")
    Base.metadata.create_all(engine)

    yield

    # Cleanup at end of session
    print(f"\n[TEARDOWN] Dropping all tables...")
    Base.metadata.drop_all(engine)
    engine.dispose()
```

**Problem:** This fixture runs for EVERY test, even pure unit tests that don't need a database.

---

## Problems and Pain Points

### 1. Database Dependency Blocks All Tests ❌

**Current Error:**
```
sqlalchemy.exc.OperationalError: (psycopg2.OperationalError)
connection to server at "localhost" (127.0.0.1), port 5433 failed:
Connection refused
```

**Impact:**
- Cannot run unit tests without Docker/PostgreSQL
- Cannot run tests in minimal environments
- Slow CI/CD (must start PostgreSQL for ALL tests)
- Developer friction (Docker must be running for all test work)

### 2. Mixed Test Types in unit/ Directory ❌

**Examples of tests in `unit/` that actually need DB:**

```python
# backend/tests/unit/api/admin/test_analytics.py
async def test_get_llm_costs_success(client, admin_token, llm_analytics_data):
    # ^ Uses 'client' fixture which depends on database
    response = await client.get("/api/v1/admin/analytics/llm-costs", ...)
```

```python
# backend/tests/unit/models/test_podcast_model.py
async def test_podcast_creation_with_required_fields(session):
    # ^ Uses 'session' fixture which is database session
    podcast = Podcast(title="Tech Daily", description="Daily tech news")
    session.add(podcast)
    await session.commit()
```

**These are integration tests disguised as unit tests!**

### 3. No E2E Test Organization ❌

- No `e2e/` directory exists
- E2E tests (if any) are mixed with integration tests
- No full-system workflow tests defined

### 4. Incomplete Test Utilities ❌

- No centralized mock factories
- No shared test data builders
- Each test file creates its own mocks
- Code duplication across test files

### 5. Confusing Fixture Dependencies ❌

```python
# Fixture dependency chain (CURRENT)
test_function(client)
    ↓
client(session)
    ↓
session(setup_test_db)  ← Implicitly triggered via autouse
    ↓
setup_test_db()  ← Connects to DB (fails if no DB)
```

**Developer doesn't realize their test needs DB until it fails!**

---

## Target Architecture

### Test Pyramid

```
              /\
             /  \       E2E Tests (~15 tests)
            /    \      - Full episode generation pipeline
           /______\     - RSS fetch → classify → topics → scripts → audio
          /        \
         /          \   Integration Tests (~420 tests)
        /            \  - API endpoints with real DB
       /______________\ - Service layer with real DB
      /                \
     /                  \ Unit Tests (~850+ tests)
    /                    \- Pure logic, mocked I/O
   /______________________\- Fast, no external dependencies
```

### Test Type Distribution (Target)

```
Unit Tests (60%):        850+ tests  | ~30 seconds  | No DB, no I/O
Integration Tests (38%): 420 tests   | ~2 minutes   | Real DB
E2E Tests (2%):          15 tests    | ~3 minutes   | Full system
```

---

## Test Type Definitions

### Unit Tests ✅

**Definition:** Tests that verify **single units of logic** with **no external dependencies**.

**Characteristics:**
- ✅ No database access
- ✅ No file system I/O
- ✅ No network calls (HTTP, Redis, etc.)
- ✅ No external services (Ollama, S3, etc.)
- ✅ Mocked/stubbed dependencies
- ✅ Fast execution (<100ms per test)
- ✅ Can run in parallel

**Examples:**

```python
# ✅ GOOD UNIT TEST
def test_register_task_decorator_adds_to_registry():
    """Test task registration decorator (pure logic)."""
    @register_task("test_task")
    async def test_func(payload: dict) -> None:
        pass

    assert "test_task" in _TASK_REGISTRY
    assert _TASK_REGISTRY["test_task"] == test_func

# ✅ GOOD UNIT TEST (with mocks)
async def test_vibevoice_client_generates_audio(mock_http_client):
    """Test TTS client with mocked HTTP."""
    client = VibeVoiceClient(api_url="http://localhost:5000")

    mock_http_client.post.return_value = AsyncMock(
        status_code=200,
        content=b"WAV audio data"
    )

    audio = await client.generate_audio(text="test", voice_file="mock.wav")
    assert audio == b"WAV audio data"

# ❌ BAD UNIT TEST (has DB dependency)
async def test_create_podcast(session):  # ← DB session!
    podcast = Podcast(title="Test", description="Test")
    session.add(podcast)
    await session.commit()  # ← Database I/O!
    assert podcast.podcast_id is not None
```

### Integration Tests ✅

**Definition:** Tests that verify **component interactions** with **real external dependencies**.

**Characteristics:**
- ✅ Real database (PostgreSQL on port 5433)
- ✅ Real service layer
- ✅ Real API endpoints
- ✅ Tests workflows across layers
- ✅ Slower execution (~1-5 seconds per test)
- ⚠️ May need to run sequentially (DB conflicts)

**Examples:**

```python
# ✅ GOOD INTEGRATION TEST
async def test_create_podcast_api_persists_to_database(client, admin_token, session):
    """Test POST /api/v1/podcasts creates record in DB."""
    response = await client.post(
        "/api/v1/podcasts",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "title": "Tech News",
            "description": "Daily tech news",
            "language": "en"
        }
    )

    assert response.status_code == 201
    podcast_id = response.json()["podcastId"]

    # Verify in database
    result = await session.execute(
        select(Podcast).where(Podcast.podcast_id == podcast_id)
    )
    podcast = result.scalar_one()
    assert podcast.title == "Tech News"

# ✅ GOOD INTEGRATION TEST
async def test_article_classification_service_saves_results(session):
    """Test classification service with real DB."""
    service = ArticleClassificationService(session)

    # Create test article
    article = RSSArticle(
        title="Test Article",
        url="https://example.com/article",
        content="Test content"
    )
    session.add(article)
    await session.commit()

    # Classify (may use mock LLM, but saves to real DB)
    classification = await service.classify_article(article.article_id)

    # Verify saved to DB
    result = await session.execute(
        select(ArticleClassification).where(
            ArticleClassification.article_id == article.article_id
        )
    )
    assert result.scalar_one().classification == classification
```

### E2E Tests ✅

**Definition:** Tests that verify **full system workflows** from start to finish.

**Characteristics:**
- ✅ Full system running (API, DB, workers, TTS, etc.)
- ✅ Tests complete user journeys
- ✅ Real or near-real services
- ✅ Slowest execution (30s - 5 minutes per test)
- ⚠️ Must run sequentially
- ⚠️ May have flakiness

**Examples:**

```python
# ✅ GOOD E2E TEST
async def test_full_episode_generation_pipeline():
    """Test complete episode generation from RSS to audio file."""
    # 1. Create podcast
    podcast = await create_podcast(
        title="Tech Daily",
        description="Daily tech news"
    )

    # 2. Add RSS sources
    await add_rss_source(
        podcast_id=podcast.id,
        url="https://example.com/feed.xml"
    )

    # 3. Trigger RSS fetch
    fetch_job_id = await trigger_rss_fetch(podcast.id)
    await wait_for_job_completion(fetch_job_id, timeout=60)

    # 4. Classify articles
    classification_job_id = await trigger_classification(podcast.id)
    await wait_for_job_completion(classification_job_id, timeout=120)

    # 5. Discover topics
    topics = await discover_topics(podcast.id)
    assert len(topics) > 0

    # 6. Generate episode
    episode_id = await generate_episode(podcast.id, topics=topics)
    await wait_for_episode_completion(episode_id, timeout=300)

    # 7. Verify episode file exists
    episode = await get_episode(episode_id)
    assert episode.status == "completed"
    assert episode.audio_file_url is not None
    assert await file_exists(episode.audio_file_url)
```

---

## Directory Structure Redesign

### Target Structure

```
backend/tests/
├── conftest.py                     # Shared, no autouse
├── pytest.ini                      # Pytest config
│
├── utils/                          # Test utilities (NEW)
│   ├── __init__.py
│   ├── mocks.py                   # Mock factories
│   ├── factories.py               # Data factories
│   ├── assertions.py              # Custom assertions
│   └── helpers.py                 # Test helpers
│
├── unit/                           # Pure unit tests (NO DB)
│   ├── conftest.py                # Mock fixtures only
│   ├── __init__.py
│   │
│   ├── api/                       # API logic tests (mocked deps)
│   │   ├── __init__.py
│   │   ├── test_episode_validation.py
│   │   └── admin/
│   │       ├── test_analytics_logic.py
│   │       └── test_dashboard_logic.py
│   │
│   ├── auth/                      # Auth logic tests
│   │   ├── test_jwt_tokens.py
│   │   ├── test_password_validation.py
│   │   ├── test_permissions.py
│   │   └── test_rbac.py
│   │
│   ├── core/                      # Core logic tests
│   │   ├── test_config.py
│   │   └── test_logging.py
│   │
│   ├── middleware/                # Middleware logic tests
│   │   ├── test_auth_middleware.py
│   │   └── test_request_logging.py
│   │
│   ├── models/                    # Model validation tests (NO DB)
│   │   ├── test_podcast_validation.py
│   │   ├── test_episode_validation.py
│   │   └── test_schema_definitions.py
│   │
│   ├── schemas/                   # Pydantic schema tests
│   │   ├── test_podcast_wizard_schemas.py
│   │   └── test_validation_schemas.py
│   │
│   ├── services/                  # Service logic tests (mocked deps)
│   │   ├── test_article_classification_logic.py
│   │   ├── test_script_generation_logic.py
│   │   ├── test_topic_discovery_logic.py
│   │   ├── test_cover_image_service.py
│   │   ├── test_prompt_template_service.py
│   │   └── security/
│   │       ├── test_prompt_injection_validator.py
│   │       └── test_url_validator.py
│   │
│   ├── tasks/                     # Task logic tests (mocked deps)
│   │   ├── test_registry.py
│   │   ├── test_task_executor.py
│   │   └── test_task_scheduler_logic.py
│   │
│   └── workers/                   # Worker logic tests (mocked deps)
│       ├── test_queue_worker_logic.py
│       └── test_scheduler_daemon_logic.py
│
├── integration/                    # Integration tests (REAL DB)
│   ├── conftest.py                # DB fixtures (autouse OK here!)
│   ├── __init__.py
│   │
│   ├── api/                       # API endpoint tests (real DB)
│   │   ├── __init__.py
│   │   ├── test_podcast_crud_api.py
│   │   ├── test_episode_api.py
│   │   ├── test_user_podcast_api.py
│   │   ├── test_caster_reference_api.py
│   │   ├── test_topic_api.py
│   │   └── admin/
│   │       ├── test_analytics_api.py
│   │       ├── test_dashboard_api.py
│   │       ├── test_podcasts_api.py
│   │       ├── test_episodes_api.py
│   │       ├── test_users_api.py
│   │       └── test_task_queue_api.py
│   │
│   ├── models/                    # Model persistence tests (real DB)
│   │   ├── test_podcast_crud.py
│   │   ├── test_episode_crud.py
│   │   ├── test_caster_crud.py
│   │   └── test_relationships.py
│   │
│   ├── services/                  # Service integration tests (real DB)
│   │   ├── test_podcast_service.py
│   │   ├── test_episode_service.py
│   │   ├── test_article_classification_service.py
│   │   └── test_topic_discovery_service.py
│   │
│   └── tasks/                     # Task integration tests (real DB)
│       ├── test_rss_tasks.py
│       ├── test_classification_tasks.py
│       └── test_episode_tasks.py
│
└── e2e/                            # End-to-end tests (FULL SYSTEM)
    ├── conftest.py                # Full system fixtures
    ├── __init__.py
    ├── test_episode_generation_pipeline.py
    ├── test_rss_fetch_to_classification.py
    └── test_user_podcast_creation_workflow.py
```

### Migration Summary

**Files to Move:**
- `unit/models/test_*_model.py` → Split:
  - Validation logic → `unit/models/test_*_validation.py`
  - DB CRUD → `integration/models/test_*_crud.py`

- `unit/api/admin/test_*.py` → Split:
  - Logic tests → `unit/api/admin/test_*_logic.py`
  - API tests → `integration/api/admin/test_*_api.py`

- `unit/services/test_*.py` → Split:
  - Logic with mocks → Stay in `unit/services/`
  - DB interactions → `integration/services/`

**Files to Create:**
- `tests/utils/mocks.py`
- `tests/utils/factories.py`
- `tests/utils/assertions.py`
- `tests/unit/conftest.py`
- `tests/integration/conftest.py`
- `tests/e2e/conftest.py`

---

## Conftest Architecture

### Root conftest.py (Shared, No autouse)

```python
# backend/tests/conftest.py (NEW)
"""
Shared pytest configuration and fixtures.

NOTE: No autouse fixtures here!
DB fixtures are opt-in via explicit test dependencies.
"""

import asyncio
from collections.abc import AsyncGenerator
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.pool import NullPool

from app.core.database import Base

# Import all models to register them with Base.metadata
import app.models  # noqa: F401

# Test database URL (postgres-test container on port 5433)
TEST_DATABASE_URL = "postgresql+asyncpg://podforger:test@localhost:5433/podforger_test"


# ============================================================================
# Database Fixtures (NOT autouse - opt-in only)
# ============================================================================

@pytest.fixture(scope="session")  # ← NO autouse=True!
def setup_test_db():
    """
    Create all tables once at session start.

    Tests that need database must explicitly request 'session' or 'db_session'.
    This fixture is triggered indirectly when a test uses 'session' fixture.
    """
    from sqlalchemy import create_engine

    # Use sync engine for table creation
    sync_url = TEST_DATABASE_URL.replace("+asyncpg", "")

    try:
        engine = create_engine(sync_url, echo=False, poolclass=NullPool)

        print(f"\n[SETUP] Creating test database tables...")
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
        print(f"[SETUP] Created {len(Base.metadata.tables)} tables")

        yield

        print(f"\n[TEARDOWN] Dropping test database tables...")
        Base.metadata.drop_all(engine)
        engine.dispose()
    except Exception as e:
        pytest.skip(f"Test database unavailable: {e}")


@pytest_asyncio.fixture(scope="function")
async def session(setup_test_db) -> AsyncGenerator[AsyncSession, None]:
    """
    Create clean database session for each test.

    Explicitly depends on setup_test_db, so DB setup only happens
    when tests actually use this fixture.
    """
    engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)

    async with engine.connect() as conn:
        sess = AsyncSession(bind=conn, expire_on_commit=False)

        yield sess

        await sess.close()

        # Cleanup: delete all data after test
        async with engine.begin() as cleanup_conn:
            for table in reversed(Base.metadata.sorted_tables):
                try:
                    await cleanup_conn.execute(table.delete())
                except Exception:
                    pass

    await engine.dispose()


# ============================================================================
# Authentication Test Fixtures
# ============================================================================

@pytest_asyncio.fixture
async def client(session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """HTTP client for API testing with test database override."""
    from httpx import AsyncClient
    from app.main import app
    from app.core.database import get_db
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession as AS
    from sqlalchemy.pool import NullPool

    test_engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)

    async def override_get_db():
        async with AS(test_engine, expire_on_commit=False) as test_session:
            try:
                yield test_session
                await test_session.commit()
            except Exception:
                await test_session.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()
    await test_engine.dispose()


@pytest_asyncio.fixture
async def admin_user(session: AsyncSession):
    """Create admin user for testing."""
    from app.models.user import User
    from app.auth.password import hash_password

    user = User(
        email="admin@example.com",
        hashed_password=hash_password("AdminPass123!"),
        first_name="Admin",
        last_name="User",
        is_active=True,
        is_verified=True,
        is_superuser=True
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def admin_token(admin_user):
    """Generate JWT token for admin user."""
    from app.auth.jwt_manager import create_access_token

    token = create_access_token(
        data={"sub": str(admin_user.id), "email": admin_user.email}
    )
    return token


# ============================================================================
# Pytest Configuration
# ============================================================================

def pytest_configure(config):
    """Register custom markers."""
    config.addinivalue_line("markers", "unit: Unit tests (fast, no DB)")
    config.addinivalue_line("markers", "integration: Integration tests (requires DB)")
    config.addinivalue_line("markers", "e2e: End-to-end tests (requires full system)")
    config.addinivalue_line("markers", "slow: Slow tests (>5 seconds)")
```

### Unit Tests conftest.py (Mocks Only)

```python
# backend/tests/unit/conftest.py (NEW)
"""
Unit test fixtures - NO DATABASE.

All fixtures here provide mocks and test data builders.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta


# ============================================================================
# Mock Database Session
# ============================================================================

@pytest.fixture
def mock_db_session():
    """Mock database session for unit tests."""
    session = AsyncMock()
    session.add = MagicMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.refresh = AsyncMock()
    session.execute = AsyncMock()
    session.close = AsyncMock()
    return session


# ============================================================================
# Mock LLM Clients
# ============================================================================

@pytest.fixture
def mock_ollama_client():
    """Mock Ollama LLM client."""
    client = AsyncMock()
    client.generate = AsyncMock(return_value={
        "response": "Test response from Ollama",
        "prompt_eval_count": 100,
        "eval_count": 50,
    })
    return client


@pytest.fixture
def mock_openai_client():
    """Mock OpenAI client."""
    client = AsyncMock()
    client.chat.completions.create = AsyncMock(return_value=MagicMock(
        choices=[MagicMock(message=MagicMock(content="Test response from OpenAI"))],
        usage=MagicMock(prompt_tokens=100, completion_tokens=50)
    ))
    return client


@pytest.fixture
def mock_anthropic_client():
    """Mock Anthropic client."""
    client = AsyncMock()
    client.messages.create = AsyncMock(return_value=MagicMock(
        content=[MagicMock(text="Test response from Claude")],
        usage=MagicMock(input_tokens=100, output_tokens=50)
    ))
    return client


# ============================================================================
# Mock HTTP Client
# ============================================================================

@pytest.fixture
def mock_http_client():
    """Mock httpx AsyncClient."""
    client = AsyncMock()
    client.get = AsyncMock()
    client.post = AsyncMock()
    client.put = AsyncMock()
    client.delete = AsyncMock()
    client.__aenter__ = AsyncMock(return_value=client)
    client.__aexit__ = AsyncMock()
    return client


# ============================================================================
# Mock TTS Client
# ============================================================================

@pytest.fixture
def mock_vibevoice_client():
    """Mock VibeVoice TTS client."""
    client = AsyncMock()
    client.generate_audio = AsyncMock(return_value=b"WAV audio data")
    client.check_health = AsyncMock(return_value=True)
    return client


# ============================================================================
# Mock S3/Storage
# ============================================================================

@pytest.fixture
def mock_s3_client():
    """Mock boto3 S3 client."""
    client = MagicMock()
    client.upload_fileobj = MagicMock()
    client.download_fileobj = MagicMock()
    client.generate_presigned_url = MagicMock(return_value="https://example.com/file.mp3")
    return client


# ============================================================================
# Test Data Factories
# ============================================================================

@pytest.fixture
def podcast_factory():
    """Factory for creating test podcast data."""
    def _create_podcast(**kwargs):
        defaults = {
            "podcast_id": 1,
            "title": "Test Podcast",
            "description": "Test Description",
            "language_code": "en",
            "target_duration_minutes": 15,
            "is_active": True,
            "created_date": datetime.now(),
        }
        defaults.update(kwargs)
        return defaults
    return _create_podcast


@pytest.fixture
def episode_factory():
    """Factory for creating test episode data."""
    def _create_episode(**kwargs):
        defaults = {
            "episode_id": 1,
            "podcast_id": 1,
            "episode_number": 1,
            "episode_title": "Test Episode",
            "episode_date": datetime.now().date(),
            "status": "pending",
            "created_date": datetime.now(),
        }
        defaults.update(kwargs)
        return defaults
    return _create_episode


# ============================================================================
# Pytest Markers
# ============================================================================

pytestmark = pytest.mark.unit
```

### Integration Tests conftest.py (DB Fixtures)

```python
# backend/tests/integration/conftest.py (NEW)
"""
Integration test fixtures - WITH DATABASE.

All fixtures here assume database is available.
autouse=True is OK here because all tests in this directory need DB.
"""

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.pool import NullPool

from app.core.database import Base
import app.models  # noqa: F401

TEST_DATABASE_URL = "postgresql+asyncpg://podforger:test@localhost:5433/podforger_test"


# ============================================================================
# Integration Test Database Setup
# ============================================================================

@pytest.fixture(scope="session", autouse=True)  # ← autouse OK for integration tests!
def setup_integration_test_db():
    """
    Create all tables for integration tests.

    autouse=True is ACCEPTABLE here because ALL tests in integration/
    directory need database.
    """
    from sqlalchemy import create_engine

    sync_url = TEST_DATABASE_URL.replace("+asyncpg", "")
    engine = create_engine(sync_url, echo=False, poolclass=NullPool)

    print(f"\n[INTEGRATION SETUP] Creating database tables...")
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    yield

    print(f"\n[INTEGRATION TEARDOWN] Dropping database tables...")
    Base.metadata.drop_all(engine)
    engine.dispose()


# Integration tests use shared session fixture from root conftest.py

# ============================================================================
# Pytest Markers
# ============================================================================

pytestmark = pytest.mark.integration
```

### E2E Tests conftest.py (Full System)

```python
# backend/tests/e2e/conftest.py (NEW)
"""
E2E test fixtures - FULL SYSTEM.

Fixtures for running full system integration tests.
"""

import pytest
import pytest_asyncio
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

TEST_DATABASE_URL = "postgresql+asyncpg://podforger:test@localhost:5433/podforger_test"


# ============================================================================
# E2E System Fixtures
# ============================================================================

@pytest_asyncio.fixture(scope="module")
async def e2e_system():
    """
    Setup full system for E2E tests.

    This fixture ensures all services are running:
    - PostgreSQL (test DB)
    - Redis (task queue)
    - Celery workers
    - FastAPI app
    """
    # Verify PostgreSQL is running
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    try:
        async with engine.connect() as conn:
            await conn.execute("SELECT 1")
        print("[E2E] PostgreSQL is running")
    except Exception as e:
        pytest.skip(f"PostgreSQL not available for E2E tests: {e}")
    finally:
        await engine.dispose()

    # TODO: Check Redis, Celery workers, etc.

    yield

    # Cleanup


@pytest.fixture
def wait_for_job_completion():
    """Helper to wait for async job completion."""
    async def _wait(job_id: str, timeout: int = 60):
        """Wait for job to complete with timeout."""
        start = asyncio.get_event_loop().time()
        while True:
            # TODO: Check job status
            if asyncio.get_event_loop().time() - start > timeout:
                raise TimeoutError(f"Job {job_id} did not complete in {timeout}s")
            await asyncio.sleep(1)
    return _wait


# ============================================================================
# Pytest Markers
# ============================================================================

pytestmark = pytest.mark.e2e
```

---

## Mock Utilities and Factories

### tests/utils/mocks.py (NEW)

```python
# backend/tests/utils/mocks.py
"""
Mock factories for unit tests.

Provides pre-configured mocks for common dependencies.
"""

from unittest.mock import AsyncMock, MagicMock
from datetime import datetime


class MockDatabaseSession:
    """Mock database session with common methods."""

    def __init__(self):
        self.add = MagicMock()
        self.commit = AsyncMock()
        self.rollback = AsyncMock()
        self.refresh = AsyncMock()
        self.execute = AsyncMock()
        self.close = AsyncMock()
        self.flush = AsyncMock()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass


class MockLLMClient:
    """Mock LLM client (Ollama/OpenAI/Anthropic)."""

    def __init__(self, provider="ollama"):
        self.provider = provider
        self.generate = AsyncMock(return_value={
            "response": f"Test response from {provider}",
            "prompt_eval_count": 100,
            "eval_count": 50,
        })


class MockTTSClient:
    """Mock TTS client (VibeVoice)."""

    def __init__(self):
        self.generate_audio = AsyncMock(return_value=b"WAV audio data")
        self.check_health = AsyncMock(return_value=True)


class MockS3Client:
    """Mock S3/storage client."""

    def __init__(self):
        self.upload_fileobj = MagicMock()
        self.download_fileobj = MagicMock()
        self.generate_presigned_url = MagicMock(
            return_value="https://example.com/file.mp3"
        )


def create_mock_http_response(status_code=200, json_data=None, content=None):
    """Create mock HTTP response."""
    response = AsyncMock()
    response.status_code = status_code
    response.json = AsyncMock(return_value=json_data or {})
    response.content = content or b""
    response.text = content.decode() if content else ""
    return response
```

### tests/utils/factories.py (NEW)

```python
# backend/tests/utils/factories.py
"""
Test data factories.

Provides builders for creating test data objects.
"""

from datetime import datetime, date, timedelta
from decimal import Decimal
from typing import Optional


class PodcastFactory:
    """Factory for creating test podcast data."""

    @staticmethod
    def build(**kwargs):
        """Build podcast dict with defaults."""
        defaults = {
            "podcast_id": 1,
            "user_id": 1,
            "title": "Test Podcast",
            "description": "Test Description",
            "language_code": "en",
            "target_duration_minutes": 15,
            "is_active": True,
            "created_date": datetime.now(),
            "updated_date": datetime.now(),
        }
        defaults.update(kwargs)
        return defaults


class EpisodeFactory:
    """Factory for creating test episode data."""

    @staticmethod
    def build(**kwargs):
        """Build episode dict with defaults."""
        defaults = {
            "episode_id": 1,
            "podcast_id": 1,
            "episode_number": 1,
            "episode_title": "Episode 1: Test",
            "episode_date": date.today(),
            "status": "pending",
            "created_date": datetime.now(),
        }
        defaults.update(kwargs)
        return defaults


class ArticleFactory:
    """Factory for creating test article data."""

    @staticmethod
    def build(**kwargs):
        """Build article dict with defaults."""
        defaults = {
            "article_id": 1,
            "rss_source_id": 1,
            "title": "Test Article",
            "url": "https://example.com/article",
            "content": "Test article content",
            "published_date": datetime.now(),
            "fetched_date": datetime.now(),
        }
        defaults.update(kwargs)
        return defaults


class UserFactory:
    """Factory for creating test user data."""

    @staticmethod
    def build(is_superuser=False, **kwargs):
        """Build user dict with defaults."""
        defaults = {
            "id": 1,
            "email": "test@example.com",
            "first_name": "Test",
            "last_name": "User",
            "is_active": True,
            "is_verified": True,
            "is_superuser": is_superuser,
            "created_at": datetime.now(),
        }
        defaults.update(kwargs)
        return defaults
```

### tests/utils/assertions.py (NEW)

```python
# backend/tests/utils/assertions.py
"""
Custom assertions for tests.

Provides domain-specific assertion helpers.
"""

from datetime import datetime, timedelta


def assert_recent_timestamp(timestamp: datetime, seconds=5):
    """Assert timestamp is within last N seconds."""
    now = datetime.now()
    diff = (now - timestamp).total_seconds()
    assert 0 <= diff <= seconds, f"Timestamp {timestamp} is not recent (diff: {diff}s)"


def assert_valid_uuid(value: str):
    """Assert value is a valid UUID."""
    import uuid
    try:
        uuid.UUID(value)
    except (ValueError, AttributeError):
        raise AssertionError(f"'{value}' is not a valid UUID")


def assert_valid_url(url: str):
    """Assert value is a valid URL."""
    import validators
    assert validators.url(url), f"'{url}' is not a valid URL"


def assert_audio_data(data: bytes):
    """Assert data looks like audio (WAV/MP3)."""
    assert len(data) > 0, "Audio data is empty"

    # Check for WAV header
    if data.startswith(b'RIFF'):
        assert b'WAVE' in data[:12], "Invalid WAV header"
    # Check for MP3 header
    elif data.startswith(b'\xff\xfb') or data.startswith(b'ID3'):
        pass  # Valid MP3
    else:
        raise AssertionError("Data does not appear to be valid audio")
```

---

## Test Migration Plan

### Phase 1: Identify and Categorize (Week 1, Days 1-2)

**Goal:** Audit all 116 test files and categorize each test.

**Process:**
1. Read each test file
2. For each test function, determine:
   - Does it use `session` fixture? → Integration
   - Does it use `client` fixture? → Integration (API test)
   - Does it mock all I/O? → Unit
   - Does it test full workflow? → E2E

3. Create categorization spreadsheet:
   ```
   File | Test Name | Current Location | Target Location | Dependencies
   -----|-----------|------------------|-----------------|-------------
   test_podcast_model.py | test_create_podcast | unit/models/ | integration/models/ | session
   test_registry.py | test_register_task | unit/tasks/ | unit/tasks/ | none (stays)
   ```

**Deliverable:** Complete categorization of all 1,421 tests

### Phase 2: Create Infrastructure (Week 1, Days 3-5)

**Tasks:**
1. Create `tests/utils/` directory and modules
2. Create new conftest.py files (root, unit, integration, e2e)
3. Update pytest.ini with markers
4. Write mock utilities and factories
5. Test infrastructure with sample tests

**Deliverable:** New test infrastructure ready

### Phase 3: Migrate Unit Tests (Week 2, Days 1-3)

**Process:**
1. Start with purely logic tests (no DB, no I/O)
2. For each file:
   - Copy to new location
   - Update imports
   - Replace fixtures with mocks
   - Run tests to verify they pass
   - Delete old file once confirmed

**Priority Order:**
1. `tasks/test_registry.py` (pure logic)
2. `schemas/test_*.py` (pydantic validation)
3. `auth/test_password_validation.py` (pure logic)
4. `services/test_*_logic.py` (split from services)

**Verification:**
```bash
# After each migration batch
pytest tests/unit/ -v --no-cov
# Should run WITHOUT database!
```

### Phase 4: Migrate Integration Tests (Week 2, Days 4-5)

**Process:**
1. Move DB-dependent tests to `integration/`
2. Update conftest to use integration conftest.py
3. Verify tests still pass with real DB

**Priority Order:**
1. `models/test_*_model.py` → `integration/models/test_*_crud.py`
2. `api/*/test_*_api.py` → `integration/api/`
3. `services/test_*_service.py` → `integration/services/`

**Verification:**
```bash
# Start postgres-test container
docker-compose -f docker-compose.dev.yml up -d postgres-test

# Run integration tests
pytest tests/integration/ -v
```

### Phase 5: Create E2E Tests (Week 2, Day 5)

**Process:**
1. Identify full-system workflows
2. Create new E2E test files
3. Write tests using E2E fixtures

**Initial E2E Tests:**
- `test_episode_generation_pipeline.py`
- `test_rss_fetch_to_classification.py`
- `test_user_podcast_creation_workflow.py`

---

## Pytest Configuration

### Updated pytest.ini

```ini
# pytest.ini (ROOT)
[pytest]
# Test discovery patterns
python_files = test_*.py
python_classes = Test*
python_functions = test_*

# Test paths
testpaths = backend/tests

# Console output
console_output_style = progress
addopts =
    --strict-markers
    --verbose
    --tb=short

# Asyncio configuration
asyncio_mode = auto
asyncio_default_fixture_loop_scope = function

# Markers for test categorization
markers =
    unit: Unit tests (fast, isolated, mocked dependencies)
    integration: Integration tests (slower, requires database)
    e2e: End-to-end tests (full system, real services)
    slow: Slow tests that take >5 seconds
    requires_db: Tests that require PostgreSQL database

# Coverage configuration
[coverage:run]
source = backend/app
omit =
    */tests/*
    */migrations/*
    */__pycache__/*
    */site-packages/*
    */venv/*

[coverage:report]
precision = 2
skip_covered = False
show_missing = True

[coverage:html]
directory = backend/htmlcov
```

### Run Commands

```bash
# Unit tests only (NO DB required)
pytest tests/unit/ -v -m unit

# Integration tests (DB required)
pytest tests/integration/ -v -m integration

# E2E tests (full system required)
pytest tests/e2e/ -v -m e2e

# All tests
pytest tests/ -v

# With coverage
pytest tests/ -v --cov=app --cov-report=html
```

---

## Coverage Strategy

### Target Coverage by Test Type

```
Unit Tests:        85%+ coverage of business logic
Integration Tests: 80%+ coverage of API endpoints
E2E Tests:         Coverage of critical workflows
Overall:           80%+ total coverage
```

### Coverage Exclusions

```python
# pyproject.toml
[tool.coverage.run]
omit = [
    "*/tests/*",
    "*/migrations/*",
    "*/example_tasks.py",
    "*/task_system.py",  # Deprecated
    "*/rbac_service.py",  # Deprecated
]
```

---

## Implementation Phases

### Week 1: Infrastructure

**Days 1-2: Audit & Categorization**
- [ ] Audit all 116 test files
- [ ] Categorize all 1,421 tests
- [ ] Create migration spreadsheet
- [ ] Identify high-priority tests

**Days 3-5: Build Infrastructure**
- [ ] Create `tests/utils/` modules
- [ ] Write `tests/utils/mocks.py`
- [ ] Write `tests/utils/factories.py`
- [ ] Write `tests/utils/assertions.py`
- [ ] Create new conftest.py files (root, unit, integration, e2e)
- [ ] Update pytest.ini
- [ ] Test infrastructure with sample tests

**Verification:**
- [ ] Sample unit test runs without DB
- [ ] Sample integration test runs with DB
- [ ] Mock utilities work correctly

### Week 2: Migration

**Days 1-3: Unit Test Migration**
- [ ] Migrate pure logic tests first
- [ ] Migrate schema validation tests
- [ ] Migrate service logic tests (with mocks)
- [ ] Migrate task tests
- [ ] Verify all unit tests pass WITHOUT DB

**Days 4-5: Integration Test Migration**
- [ ] Move model CRUD tests to integration/
- [ ] Move API endpoint tests to integration/
- [ ] Move service integration tests
- [ ] Verify all integration tests pass WITH DB

**Day 5: E2E Tests**
- [ ] Create E2E test structure
- [ ] Write initial E2E tests
- [ ] Verify E2E tests with full system

**Final Verification:**
- [ ] All 1,421 tests still pass
- [ ] Unit tests run without DB (<1 min)
- [ ] Integration tests run with DB (<3 min)
- [ ] 80%+ coverage maintained
- [ ] Documentation updated

---

## Verification Procedures

### Unit Test Verification Checklist

```bash
# 1. Stop database
docker-compose -f docker-compose.dev.yml stop postgres-test

# 2. Run unit tests (should NOT fail due to DB)
pytest tests/unit/ -v

# Expected: All tests pass in <1 minute

# 3. Verify no database calls
pytest tests/unit/ -v --assert=plain 2>&1 | grep "Connection refused"
# Expected: No "Connection refused" errors
```

### Integration Test Verification Checklist

```bash
# 1. Start database
docker-compose -f docker-compose.dev.yml up -d postgres-test

# 2. Wait for DB ready
sleep 5

# 3. Run integration tests
pytest tests/integration/ -v

# Expected: All tests pass, using real DB

# 4. Verify DB cleanup between tests
pytest tests/integration/test_podcast_crud.py -v -s
# Expected: No data pollution between tests
```

### Coverage Verification

```bash
# 1. Run all tests with coverage
pytest tests/ -v --cov=app --cov-report=html --cov-report=term

# 2. Check coverage threshold
pytest tests/ -v --cov=app --cov-fail-under=80

# Expected: Coverage >= 80%
```

### Full Test Suite Verification

```bash
# Run complete test suite
./test-runner.sh backend all

# Expected output:
# ✓ Unit tests: 850+ passed in ~30s
# ✓ Integration tests: 420 passed in ~2min
# ✓ E2E tests: 15 passed in ~3min
# ✓ Total coverage: 80%+
```

---

## Rollback Plan

### If Unit Test Migration Fails

**Rollback Steps:**
```bash
# 1. Restore original unit tests
git checkout HEAD -- backend/tests/unit/

# 2. Restore original conftest.py
git checkout HEAD -- backend/tests/conftest.py

# 3. Delete new utils/
rm -rf backend/tests/utils/

# 4. Verify tests work again
pytest tests/unit/ -v
```

### If Integration Test Migration Fails

**Rollback Steps:**
```bash
# 1. Restore original integration tests
git checkout HEAD -- backend/tests/integration/

# 2. Verify tests work
pytest tests/integration/ -v
```

### Incremental Rollback

- Each test file migration should be a separate git commit
- Can rollback individual files if needed
- Keep old files until new ones verified

---

## Success Criteria

### Functional Requirements ✅

- [ ] All 1,421 backend tests migrated
- [ ] Unit tests run WITHOUT database
- [ ] Integration tests run WITH database
- [ ] All tests still pass after migration
- [ ] 80%+ code coverage maintained

### Non-Functional Requirements ✅

- [ ] Unit tests complete in <1 minute
- [ ] Integration tests complete in <3 minutes
- [ ] Clear error messages
- [ ] Easy to add new tests

### Documentation ✅

- [ ] Testing guide updated
- [ ] Migration complete documented
- [ ] New test structure documented

---

**Document Version:** 1.0
**Last Updated:** 2025-11-10
**Next Review:** After implementation completion
