# Integration Test Dependency Fix Plan

**Objective**: Fix all integration tests that fail due to missing database dependencies and foreign key constraint violations.

**Problem**: Tests are creating entities (podcasts, episodes, segments, etc.) without first creating their required parent entities, causing FK constraint violations.

**Solution**: Launch parallel AI agents to fix test fixtures and add proper dependency chains.

---

## Phase 1: Create Factory Helpers (PREREQUISITE)

**Must complete FIRST before running parallel agents**

### Agent 1: Test Data Factory Creation

**Prompt:**
```
# Task: Create Test Data Factory for PodForger Integration Tests

## Context
You are working on the PodForger backend test suite. Integration tests are failing because they create database entities without their required dependencies (foreign key violations).

## Your Task
Create a comprehensive test data factory helper at `backend/tests/utils/factories.py` that:

1. **Creates complete dependency chains automatically**
2. **Follows the database dependency order:**
   - Level 0: users, content_areas, prompt_templates, rss_sources, llm_configurations
   - Level 1: podcasts (requires user_id)
   - Level 2: episodes, casters, topics (require podcast_id)
   - Level 3: segments (require episode_id), tts_jobs (require episode_id + caster_id)
   - Level 4: episode_segment_casters, segment_sources (require segment_id)

3. **Factory Methods Required:**
   - `create_user(**kwargs)` - Returns User
   - `create_podcast(session, user=None, **kwargs)` - Auto-creates user if None
   - `create_episode(session, podcast=None, **kwargs)` - Auto-creates podcast+user if None
   - `create_caster(session, podcast=None, **kwargs)` - Auto-creates podcast+user if None
   - `create_segment(session, episode=None, **kwargs)` - Auto-creates episode+podcast+user if None
   - `create_topic(session, podcast=None, **kwargs)` - Auto-creates podcast+user if None
   - `create_rss_source(**kwargs)` - No dependencies
   - `create_rss_article(session, source=None, **kwargs)` - Auto-creates source if None
   - `create_classification(session, article=None, podcast=None, **kwargs)` - Auto-creates both if None
   - `create_tts_job(session, episode=None, caster=None, **kwargs)` - Auto-creates dependencies
   - `create_complete_podcast_setup(session, num_episodes=3, num_casters=2)` - One-call setup

4. **Key Requirements:**
   - Use `uuid.uuid4().hex[:8]` for unique emails/titles to avoid duplicates
   - All methods must be `async`
   - Use `session.flush()` before accessing auto-generated IDs
   - Use `session.commit()` and `session.refresh()` before returning
   - Handle optional dependencies gracefully
   - Add docstrings explaining each method

## Reference Files
- Database schema: `/home/user/podforger/docs/db_datamodel.md`
- Existing fixtures: `/home/user/podforger/backend/tests/conftest.py`
- Model imports: `/home/user/podforger/backend/app/models/`

## Expected Output
Create `/home/user/podforger/backend/tests/utils/factories.py` with a `TestDataFactory` class containing all methods above.

## Success Criteria
✅ File created at correct path
✅ All 11+ factory methods implemented
✅ Proper async/await usage
✅ Auto-dependency creation working
✅ Unique identifiers to prevent duplicates
✅ Comprehensive docstrings

DO NOT modify any test files yet - just create the factory helper.
```

---

## Phase 2: Fix Integration Tests (RUN IN PARALLEL)

**Run these agents AFTER Phase 1 completes**

### Agent 2: Fix Model Tests

**Prompt:**
```
# Task: Fix Integration Model Tests - Add Missing Dependencies

## Context
Integration tests in `backend/tests/integration/models/` are failing with foreign key violations because they create entities without required parent entities.

## Your Task
Fix ALL test files in `backend/tests/integration/models/`:
- test_episode_model.py
- test_podcast_model.py
- test_podcast_model_updates.py
- test_caster_model_updates.py
- test_caster_ref_model.py
- test_rss_models.py
- test_llm_models.py
- test_user_model.py
- test_podforger_config_model.py

## Changes Required
For EACH test file:

1. **Import the factory helper:**
   ```python
   from tests.utils.factories import TestDataFactory
   ```

2. **Fix all fixtures that create entities:**
   - Replace hardcoded IDs with actual entity creation
   - Use factory methods to auto-create dependencies

   BEFORE (❌ WRONG):
   ```python
   @pytest.fixture
   async def test_episode(session):
       episode = Episode(podcast_id=999, title="Test")  # FK violation!
       session.add(episode)
       await session.commit()
       return episode
   ```

   AFTER (✅ CORRECT):
   ```python
   @pytest.fixture
   async def test_episode(session):
       # Factory auto-creates podcast + user
       episode = await TestDataFactory.create_episode(session, title="Test")
       return episode
   ```

3. **Fix tests that directly create entities in test bodies:**
   ```python
   # BEFORE (❌)
   async def test_create_podcast(session):
       podcast = Podcast(user_id=999, title="Test")  # FK violation!
       session.add(podcast)
       await session.commit()

   # AFTER (✅)
   async def test_create_podcast(session):
       podcast = await TestDataFactory.create_podcast(session, title="Test")
       assert podcast.podcast_id is not None
   ```

4. **For tests that need specific control, create dependencies explicitly:**
   ```python
   async def test_podcast_belongs_to_user(session):
       # Create user first
       user = await TestDataFactory.create_user(session, email="owner@example.com")

       # Create podcast with that user
       podcast = await TestDataFactory.create_podcast(session, user=user, title="User's Podcast")

       # Verify
       assert podcast.user_id == user.user_id
   ```

## Dependency Order Reference
- **Users**: No dependencies
- **Podcasts**: Requires user_id → users
- **Episodes**: Requires podcast_id → podcasts (which requires user)
- **Casters**: Requires podcast_id → podcasts
- **Segments**: Requires episode_id → episodes
- **Topics**: Requires podcast_id → podcasts
- **RSS Articles**: Requires source_id → rss_sources
- **Classifications**: Requires article_id + podcast_id

## Files to Fix (9 files)
/home/user/podforger/backend/tests/integration/models/test_*.py

## Success Criteria
✅ All 9 model test files updated
✅ No hardcoded foreign key IDs
✅ All tests use TestDataFactory or explicit dependency creation
✅ Tests run without FK violations
✅ All existing test assertions still pass

Run `make test-integration-models` to verify after completion.
```

---

### Agent 3: Fix Service Tests (Part 1 - Core Services)

**Prompt:**
```
# Task: Fix Integration Service Tests (Part 1) - Core Services

## Context
Integration tests in `backend/tests/integration/services/` are failing with FK violations. Fix the core service tests.

## Your Task
Fix these 12 service test files:
- test_episode_service.py
- test_episode_workflow_service.py
- test_episode_scheduling_service.py
- test_podcast_service.py
- test_user_podcast_service.py
- test_segment_service.py
- test_caster_service.py
- test_caster_matching_service.py
- test_caster_reference_service.py
- test_audit_service.py
- test_config_service.py
- test_cover_image_service.py

## Changes Required

1. **Import factory helper:**
   ```python
   from tests.utils.factories import TestDataFactory
   ```

2. **Fix service-level fixtures:**
   ```python
   # BEFORE (❌)
   @pytest.fixture
   async def episode(db_session):
       episode = Episode(podcast_id=999, title="Test")
       db_session.add(episode)
       await db_session.commit()
       return episode

   # AFTER (✅)
   @pytest.fixture
   async def episode(db_session):
       return await TestDataFactory.create_episode(db_session, title="Test")
   ```

3. **Fix tests using `db_session` fixture:**
   - Many service tests use `db_session` instead of `session`
   - Both are aliases for the same thing (AsyncSession)
   - Apply same fixes regardless of fixture name

4. **Pattern for service tests:**
   ```python
   @pytest.mark.asyncio
   async def test_create_segment(db_session):
       from app.services.segment_service import SegmentService

       # Create complete dependency chain
       episode = await TestDataFactory.create_episode(db_session)

       # Test the service
       service = SegmentService(db_session)
       segment = await service.create_segment(
           episode_id=episode.episode_id,
           segment_type="intro",
           script_text="Test intro"
       )

       assert segment.segment_id is not None
       assert segment.episode_id == episode.episode_id
   ```

5. **For tests needing specific setup:**
   ```python
   async def test_episode_with_segments(db_session):
       # Use complete setup factory
       setup = await TestDataFactory.create_complete_podcast_setup(
           db_session,
           num_episodes=1
       )
       episode = setup["episodes"][0]

       # Create segments
       for i in range(3):
           segment = await TestDataFactory.create_segment(
               db_session,
               episode=episode,
               segment_type="topic",
               segment_order=i
           )
   ```

## Dependency Chains
- **SegmentService tests**: Need episode → podcast → user
- **EpisodeService tests**: Need podcast → user
- **PodcastService tests**: Need user
- **CasterService tests**: Need podcast → user
- **AuditService tests**: May need user

## Success Criteria
✅ All 12 service test files fixed
✅ Factory methods used consistently
✅ No FK violations
✅ Tests pass with proper dependencies

Run `pytest backend/tests/integration/services/test_episode_service.py -v` to verify.
```

---

### Agent 4: Fix Service Tests (Part 2 - LLM & Content)

**Prompt:**
```
# Task: Fix Integration Service Tests (Part 2) - LLM & Content Services

## Context
Fix integration tests for LLM-related and content services.

## Your Task
Fix these 12 service test files:
- test_article_classification_service.py
- test_article_selection_service.py
- test_classification_job_service.py
- test_llm_config_service.py
- test_prompt_template_service.py
- test_script_generation_service.py
- test_topic_discovery_service.py
- test_topic_script_workflow.py
- test_fetch_job_service.py
- test_public_podcast_service.py
- test_rbac_service.py
- test_user_profile_service.py

## Changes Required

1. **Import factory:**
   ```python
   from tests.utils.factories import TestDataFactory
   ```

2. **Fix classification/article tests:**
   ```python
   # Classification needs: article + podcast (which each have dependencies)

   # BEFORE (❌)
   @pytest.fixture
   async def classification(db_session):
       classification = RSSArticleClassification(
           article_id=999,
           podcast_id=888,
           is_relevant=True
       )
       db_session.add(classification)
       await db_session.commit()
       return classification

   # AFTER (✅)
   @pytest.fixture
   async def classification(db_session):
       return await TestDataFactory.create_classification(
           db_session,
           is_relevant=True,
           confidence_score=95
       )
   ```

3. **Fix topic tests:**
   ```python
   # Topics need podcast → user

   # AFTER (✅)
   @pytest.fixture
   async def topic(db_session):
       return await TestDataFactory.create_topic(
           db_session,
           topic_title="AI Healthcare",
           topic_source="llm"
       )
   ```

4. **Fix LLM config tests:**
   ```python
   # LLM configs have no FK dependencies, but tests may use them with jobs

   @pytest.mark.asyncio
   async def test_classification_with_llm_config(db_session):
       # Create podcast with user
       podcast = await TestDataFactory.create_podcast(db_session)

       # Create LLM config (no dependencies)
       llm_config = LLMConfiguration(
           model_name="gpt-4",
           provider="openai",
           usage_context="classification"
       )
       db_session.add(llm_config)
       await db_session.commit()

       # Use both in classification job
       job = await TestDataFactory.create_classification_job(
           db_session,
           podcast=podcast,
           llm_config_id=llm_config.llm_config_id
       )
   ```

5. **Fix RSS article tests:**
   ```python
   # Articles need RSS source (no FK dependencies)

   async def test_article_classification(db_session):
       # Create source
       source = await TestDataFactory.create_rss_source(
           db_session,
           rss_name="TechCrunch"
       )

       # Create article
       article = await TestDataFactory.create_rss_article(
           db_session,
           source=source,
           title="AI News"
       )

       # Create classification (needs article + podcast)
       classification = await TestDataFactory.create_classification(
           db_session,
           article=article
       )
   ```

## Dependency Chains
- **Classifications**: Need article_id + podcast_id
- **Articles**: Need source_id → rss_sources
- **Topics**: Need podcast_id → podcasts → users
- **Scripts**: Need episode_id → episodes → podcasts → users
- **LLM Configs**: No dependencies (standalone)
- **Prompt Templates**: No dependencies (seeded once)

## Success Criteria
✅ All 12 service test files fixed
✅ Proper dependency chains for classifications/articles/topics
✅ No FK violations
✅ Tests pass

Run `pytest backend/tests/integration/services/test_article*.py -v` to verify.
```

---

### Agent 5: Fix API Tests (Admin & Public)

**Prompt:**
```
# Task: Fix Integration API Tests - Admin & Public APIs

## Context
Fix API integration tests that use the test client to make HTTP requests.

## Your Task
Fix these 23 API test files:
- api/admin/test_*.py (11 files)
- api/test_*.py (12 files)

Including:
- test_admin_podcasts_api.py
- test_admin_users_api.py
- test_admin_casters_api.py
- test_podcast_api.py
- test_public_podcast_api.py
- test_topic_api.py
- test_caster_reference_api.py
- And all others in those directories

## Changes Required

1. **Import factory:**
   ```python
   from tests.utils.factories import TestDataFactory
   ```

2. **Fix API test fixtures:**
   API tests often create entities for endpoints to act upon:

   ```python
   # BEFORE (❌)
   @pytest.fixture
   async def podcast_for_api_test(session):
       podcast = Podcast(user_id=999, title="API Test Podcast")
       session.add(podcast)
       await session.commit()
       return podcast

   # AFTER (✅)
   @pytest.fixture
   async def podcast_for_api_test(session):
       return await TestDataFactory.create_podcast(
           session,
           title="API Test Podcast"
       )
   ```

3. **Fix tests that create data for API calls:**
   ```python
   @pytest.mark.asyncio
   async def test_get_podcast_detail(client_user, session, regular_user):
       # Create podcast owned by the authenticated user
       podcast = await TestDataFactory.create_podcast(
           session,
           user=regular_user,
           title="My Podcast"
       )

       # Make API request
       response = await client_user.get(f"/api/v1/podcasts/{podcast.podcast_id}")
       assert response.status_code == 200
       assert response.json()["title"] == "My Podcast"
   ```

4. **Admin API tests pattern:**
   ```python
   @pytest.mark.asyncio
   async def test_admin_list_all_podcasts(client_admin, session):
       # Create multiple podcasts with different owners
       podcast1 = await TestDataFactory.create_podcast(session, title="Podcast 1")
       podcast2 = await TestDataFactory.create_podcast(session, title="Podcast 2")

       # Admin can see all
       response = await client_admin.get("/api/v1/admin/podcasts")
       assert response.status_code == 200
       data = response.json()
       assert len(data["podcasts"]) >= 2
   ```

5. **Public API tests pattern:**
   ```python
   @pytest.mark.asyncio
   async def test_public_podcast_discovery(client, session):
       # Create public podcast
       podcast = await TestDataFactory.create_podcast(
           session,
           title="Public Podcast",
           is_public=True
       )

       # Unauthenticated request should work
       response = await client.get("/api/v1/public/podcasts")
       assert response.status_code == 200
   ```

6. **Tests with existing fixtures:**
   Many API tests already use fixtures like `regular_user`, `user_podcast`, etc. from conftest.py. These are already correct! Just fix any that create entities inline.

## Key Points
- API tests use `client`, `client_user`, `client_admin` fixtures
- Many already have good fixtures in conftest.py (don't duplicate)
- Focus on tests that create entities inline in test body
- Ensure ownership matches authenticated user for authorization tests

## Success Criteria
✅ All 23 API test files reviewed and fixed
✅ No inline entity creation with hardcoded FKs
✅ Proper use of factory for test data
✅ Authorization tests have correct ownership
✅ Tests pass without FK violations

Run `pytest backend/tests/integration/api/ -v` to verify.
```

---

### Agent 6: Fix Root Level Tests (Audio, Workers, Tasks)

**Prompt:**
```
# Task: Fix Root Level Integration Tests - Audio, Workers, Tasks

## Context
Fix integration tests in the root integration directory and specialized subdirectories.

## Your Task
Fix these test files:

**Root directory (14 files):**
- test_audio_*.py (5 files)
- test_episode_*.py (4 files)
- test_launch_processes_api.py
- test_llm_config_api.py
- test_main.py
- test_vibevoice_client.py

**Subdirectories:**
- tasks/test_*.py (6 files)
- workers/test_*.py (3 files)
- auth/test_*.py (3 files)
- core/test_*.py (3 files)
- middleware/test_*.py (1 file)
- security/test_*.py (1 file)

## Changes Required

1. **Import factory:**
   ```python
   from tests.utils.factories import TestDataFactory
   ```

2. **Fix audio service tests:**
   Audio tests need complete chains: segment → episode → podcast → user

   ```python
   @pytest.mark.asyncio
   async def test_audio_generation(db_session):
       # Create segment with full chain
       segment = await TestDataFactory.create_segment(
           db_session,
           segment_type="intro",
           script_text="Welcome to the show"
       )

       # Test audio generation
       service = AudioGenerationService(db_session)
       result = await service.generate_audio(segment.segment_id)
       assert result is not None
   ```

3. **Fix TTS worker tests:**
   TTS jobs need: episode + caster (both need podcast → user)

   ```python
   @pytest.mark.asyncio
   async def test_tts_job_processing(db_session):
       # Create episode with caster
       setup = await TestDataFactory.create_complete_podcast_setup(
           db_session,
           num_episodes=1,
           num_casters=2
       )

       episode = setup["episodes"][0]
       caster = setup["casters"][0]

       # Create TTS job
       job = await TestDataFactory.create_tts_job(
           db_session,
           episode=episode,
           caster=caster,
           text="Hello world"
       )

       assert job.status == "pending"
   ```

4. **Fix task tests:**
   Task tests often create jobs/episodes for processing:

   ```python
   @pytest.mark.asyncio
   async def test_episode_generation_task(db_session):
       # Create podcast for episode generation
       podcast = await TestDataFactory.create_podcast(
           db_session,
           title="Task Test Podcast"
       )

       # Run task
       from app.tasks.episode_tasks import generate_episode
       result = await generate_episode(podcast.podcast_id)
       assert result["status"] == "success"
   ```

5. **Fix auth/RBAC tests:**
   These already have many good fixtures in main conftest.py. Focus on:
   - Tests creating inline podcasts for ownership checks
   - Tests creating roles/permissions

   ```python
   @pytest.mark.asyncio
   async def test_user_can_access_own_podcast(client_user, session, regular_user):
       # Create podcast owned by authenticated user
       podcast = await TestDataFactory.create_podcast(
           session,
           user=regular_user,
           title="My Podcast"
       )

       # User can access
       response = await client_user.get(f"/api/v1/podcasts/{podcast.podcast_id}")
       assert response.status_code == 200
   ```

6. **Fix core tests:**
   - test_database.py: Likely just schema tests, minimal fixes needed
   - test_episode_context.py: Needs episode → podcast → user
   - test_episode_stage.py: Needs episode → podcast → user

## Dependency Chains Summary
- **Audio tests**: segment → episode → podcast → user
- **TTS tests**: tts_job → episode + caster → podcast → user
- **Task tests**: Varies, often podcast → user or episode → podcast → user
- **Worker tests**: Similar to TTS tests
- **Auth tests**: Use existing fixtures (regular_user, admin_user, etc.)
- **Core tests**: Mostly episode → podcast → user

## Success Criteria
✅ All ~31 test files reviewed and fixed
✅ Complex dependency chains handled correctly
✅ Audio/TTS tests have proper segment/job setup
✅ No FK violations
✅ All tests pass

Run `pytest backend/tests/integration/test_audio*.py -v` and
`pytest backend/tests/integration/tasks/ -v` to verify.
```

---

### Agent 7: Update Integration Conftest & Global Fixtures

**Prompt:**
```
# Task: Enhance Integration Test Global Fixtures

## Context
Update the integration test `conftest.py` to provide commonly-used fixtures that leverage the new factory.

## Your Task

1. **Update `/home/user/podforger/backend/tests/integration/conftest.py`**

2. **Add factory-based fixtures for common entities:**

```python
# Add these imports
from tests.utils.factories import TestDataFactory

# Add after existing fixtures:

@pytest.fixture
async def user(session):
    """Create a test user using factory."""
    return await TestDataFactory.create_user(session)

@pytest.fixture
async def podcast(session):
    """Create a test podcast with user using factory."""
    return await TestDataFactory.create_podcast(session)

@pytest.fixture
async def episode(session):
    """Create a test episode with podcast+user using factory."""
    return await TestDataFactory.create_episode(session)

@pytest.fixture
async def caster(session):
    """Create a test caster with podcast+user using factory."""
    return await TestDataFactory.create_caster(session)

@pytest.fixture
async def segment(session):
    """Create a test segment with full chain using factory."""
    return await TestDataFactory.create_segment(session)

@pytest.fixture
async def rss_source(session):
    """Create a test RSS source using factory."""
    return await TestDataFactory.create_rss_source(session)

@pytest.fixture
async def rss_article(session):
    """Create a test RSS article with source using factory."""
    return await TestDataFactory.create_rss_article(session)

@pytest.fixture
async def topic(session):
    """Create a test topic with podcast+user using factory."""
    return await TestDataFactory.create_topic(session)

@pytest.fixture
async def complete_setup(session):
    """Create complete podcast setup: user + podcast + episodes + casters."""
    return await TestDataFactory.create_complete_podcast_setup(session)
```

3. **Add fixture aliases for compatibility:**
   Some tests use `db_session` instead of `session`. Ensure compatibility:

```python
@pytest.fixture
async def db_session(session):
    """Alias for session fixture (for test compatibility)."""
    return session
```

4. **Document fixture usage in docstring:**
   Add comprehensive module docstring explaining:
   - How fixtures auto-create dependencies
   - Dependency order
   - When to use factory directly vs fixtures
   - Examples

## Expected Changes
- Add ~10 new fixtures
- Update module docstring
- Keep all existing fixtures (don't remove anything)
- Import TestDataFactory

## Success Criteria
✅ New fixtures added to conftest.py
✅ TestDataFactory imported
✅ db_session alias exists
✅ Comprehensive documentation in docstring
✅ No existing fixtures broken

This provides test-level convenience while maintaining the factory pattern.
```

---

## Phase 3: Validation & Verification

### Agent 8: Final Validation & Test Execution

**Prompt:**
```
# Task: Validate All Integration Test Fixes

## Context
After all agents have completed their fixes, validate that integration tests pass.

## Your Task

1. **Run the full integration test suite:**
   ```bash
   cd /home/user/podforger/backend
   make test-integration
   ```

2. **Check for any remaining FK violations:**
   - Look for errors containing "violates foreign key constraint"
   - Look for errors containing "ForeignKeyViolation"

3. **If any tests still fail, categorize them:**
   - FK violations → Need dependency fixes
   - Assertion failures → Test logic issues (separate from this task)
   - Import errors → Factory import issues
   - Other errors → Investigate

4. **For any remaining FK violations:**
   - Identify which entity is being created
   - Trace back to find missing dependency
   - Apply factory pattern fix
   - Document in a summary

5. **Generate report:**
   Create `/home/user/podforger/TEST_FIX_VALIDATION_REPORT.md` with:
   - Total tests run
   - Tests passed/failed/skipped
   - Any remaining FK violations with file/line numbers
   - Summary of fixes applied
   - Recommendations for any remaining issues

## Success Criteria
✅ Integration test suite runs without FK violations
✅ Validation report generated
✅ Any remaining failures documented
✅ All dependency chains working

Run: `make test-integration 2>&1 | tee test-output.log`
```

---

## Execution Instructions

### Sequential Execution (Recommended)

**Step 1**: Run Agent 1 (Factory Creation)
```bash
# This MUST complete first
# Verify: backend/tests/utils/factories.py exists with TestDataFactory class
```

**Step 2**: Run Agents 2-7 IN PARALLEL
```bash
# All 6 agents can run simultaneously after factory is ready
# Agent 2: Model tests
# Agent 3: Core service tests
# Agent 4: LLM/Content service tests
# Agent 5: API tests
# Agent 6: Root/Audio/Worker tests
# Agent 7: Global fixtures
```

**Step 3**: Run Agent 8 (Validation)
```bash
# After all fixes complete
# Generates final report
```

### Parallel Execution Groups

```
Phase 1 (BLOCKING):
  └─ Agent 1: Factory Creation [~15 min]

Phase 2 (PARALLEL after Phase 1):
  ├─ Agent 2: Model Tests [~20 min]
  ├─ Agent 3: Core Services [~25 min]
  ├─ Agent 4: LLM/Content Services [~25 min]
  ├─ Agent 5: API Tests [~30 min]
  ├─ Agent 6: Root/Audio/Worker Tests [~30 min]
  └─ Agent 7: Global Fixtures [~10 min]

Phase 3 (BLOCKING after Phase 2):
  └─ Agent 8: Validation [~15 min]

Total Time: ~15 min + ~30 min (parallel) + ~15 min = ~60 minutes
```

---

## File Coverage Summary

| Agent | Files | Directories |
|-------|-------|-------------|
| Agent 1 | 1 new file | `backend/tests/utils/` |
| Agent 2 | 9 files | `backend/tests/integration/models/` |
| Agent 3 | 12 files | `backend/tests/integration/services/` (core) |
| Agent 4 | 12 files | `backend/tests/integration/services/` (llm/content) |
| Agent 5 | 23 files | `backend/tests/integration/api/` + `api/admin/` |
| Agent 6 | 31 files | `backend/tests/integration/` (root + subdirs) |
| Agent 7 | 1 file | `backend/tests/integration/conftest.py` |
| **TOTAL** | **89 files** | **All integration tests** |

---

## Expected Outcome

After all agents complete:

✅ **Zero FK violations** in integration tests
✅ **Complete dependency chains** for all entity creation
✅ **Reusable factory** for future tests
✅ **Clean test fixtures** following best practices
✅ **Passing test suite**: `make test-integration` succeeds

---

## Rollback Plan

If issues occur:
1. All changes are in test files (no production code modified)
2. Git revert: `git checkout backend/tests/integration/`
3. Keep factory file: `backend/tests/utils/factories.py` (it's standalone)
4. Re-run specific failing agent

---

**Version**: 1.0
**Created**: 2025-11-17
**Status**: Ready for execution
**Estimated Total Time**: 60 minutes (with parallelization)
