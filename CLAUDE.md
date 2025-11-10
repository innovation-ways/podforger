# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**PodForger** is an AI-powered news podcast generation platform that automatically creates multi-speaker podcast episodes from RSS news feeds. The project is in **Phase 2 - Frontend Stage** with database schemas defined but minimal implementation code.

**Status**: Active Implementation Phase
**Current Phase**: Phase 2 - Frontend & Admin UI (UI Complete, Backend Integration Pending)

### Technology Stack
- **Language**: Python 3.11+ with FastAPI
- **Database**: PostgreSQL 15+ with Alembic migrations
- **LLM**: Ollama (self-hosted), OpenAI, Anthropic
- **Audio**: VibeVoice TTS engine

---

## Development Philosophy

### AI-First Development
This project uses an **AI-agent-driven workflow** with comprehensive quality gates:

1. **TDD Mandatory**: Always write tests first, then implementation
2. **No Partial Features**: Complete implementations only - no TODO comments, no stub functions, no placeholders
3. **4-Stage Validation Pipeline**:
   - Stage 1-2: Automated linting, tests, coverage (80%+ required), security scanning
   - Stage 3: AI code review (architecture, security, performance)
   - Stage 4: Risk-based human approval (low: auto-approve, medium/high: review required)

### Quality Standards
- **80%+ code coverage** requirement for all new code
- **Contract testing** between services before integration
- **Feature flags** for all new features (safe rollouts)
- **Observability first**: Metrics, logs, traces from day one

---

## Database Architecture

### Core Schema Components

The database is the most mature part of the codebase. Comprehensive schema documentation exists in `docs/db_datamodel.md` which serves as the **single source of truth** for all database objects.

**Key Tables**:
- `podcasts` - Podcast configuration and metadata
- `casters` - Podcast hosts/guests with voice configs and personality traits
- `episodes` - Episode state machine with lifecycle tracking
- `episode_segments` - Individual audio segments (intro, news, topic, outro, transitions)
- `rss_sources` - RSS feed configurations
- `rss_articles` - Fetched articles with full content
- `llm_configurations` - Multi-provider LLM config with usage contexts
- `classification_jobs` - Article relevance classification tracking
- `topics` - Discovered topics from classified articles
- `episode_topics` - Topic assignment to episodes

**Important Constraints**:
- Episodes have status checks: `pending`, `script_generation`, `audio_generation`, `completed`, `failed`, etc.
- Segments have type checks: `intro`, `news`, `main_transition`, `topic`, `quick_transition`, `outro`
- LLM configs support multiple usage contexts: `topic_generation`, `classification`, `script_generation`, etc.

**Database Operations**:
- All schema changes MUST be done via Alembic migrations (database/migrations/)
- Always check `docs/db_datamodel.md` before modifying schemas
- Update `db_datamodel.md` after any schema changes

---

## Key Architectural Patterns

### Multi-LLM Configuration System
The system supports **multiple LLM providers** (OpenAI, Anthropic, Ollama) with context-specific configurations. When implementing LLM interactions:

1. Use `llm_configurations` table to select appropriate model for the task
2. Filter by `usage_context` (e.g., `topic_generation`, `classification`, `script_generation`)
3. Respect `priority` field for model selection
4. Track costs via `cost_per_1k_input_tokens` and `cost_per_1k_output_tokens`

### Database-Driven LLM Prompts (DD-18) ✅

**Status**: COMPLETE (2025-11-08)

All LLM prompts have been migrated from hardcoded strings to database-driven templates stored in the `prompt_templates` table. This enables runtime configurability without code deployment.

**Architecture**:
- **PromptTemplateService**: Core service with per-instance in-memory caching
  - Cache hit rate: >95% after first load
  - Cache lifetime: Instance lifetime (session-scoped)
  - Thread-safe: Each service instance has its own cache
- **8 Prompt Templates**: All templates seeded via Alembic migration
  - `article_classification` - Article relevance classification
  - `topic_generation` - Topic discovery from article clusters
  - `script_intro` - Episode intro generation
  - `script_news` - News summary segment
  - `script_topic` - Topic deep-dive discussion
  - `script_main_transition` - Segment transitions
  - `script_quick_transition` - Quick topic transitions
  - `script_outro` - Episode outro


### Episode Generation Pipeline
Episodes go through multiple states:
1. `pending` → Initial creation
2. `generating_content` → Fetching and processing articles
3. `generating_topics` → LLM-based topic discovery
4. `writing_script` → Script generation for segments
5. `generating_audio` → TTS synthesis
6. `processing_audio` → Audio post-processing
7. `concatenating_audio` → Final episode assembly
8. `completed` → Ready for publication

### RSS Article Processing
1. **Fetch** from `rss_sources` (tracked in `rss_fetch_jobs`)
2. **Store** basic metadata in `rss_articles`
3. **Extract** full content (upgrade from 200-word summaries to 1500+ words)
4. **Classify** relevance via LLM (tracked in `classification_jobs`)
5. **Discover** topics from relevant articles

---

## Development Workflow

### Current Project State
⚠️ **Active Implementation Phase**: Database schemas stable, implementation code underway. All directories (src/, tests/, backend/, etc.) have been created.

### When Implementing New Features

1. **Check Database Schema First**: Review `docs/db_datamodel.md` to understand data model
2. **TDD Required**: Write tests before implementation
3. **No Partial Implementations**: Complete all functionality - no TODOs, no stubs
4. **Update Documentation**: Update `db_datamodel.md` if schemas change
5. **Follow Conventions**:
   - Python: snake_case, type hints required
   - Database: snake_case, foreign keys with ON DELETE CASCADE where appropriate
   - Tests: pytest, 80%+ coverage

### Creating Directory Structure
When creating code directories for the first time:
- Follow Python/FastAPI best practices
- Separate concerns: `backend/api/`, `backend/services/`, `backend/models/`
- Tests mirror source structure: `tests/unit/`, `tests/integration/`
- Scripts and utilities: `scripts/`, `tools/`

---

## Common Pitfalls to Avoid

1. **Don't bypass TDD**: Tests first, always
2. **Don't ignore database docs**: `db_datamodel.md` is the source of truth
3. **Don't create partial features**: Complete implementations only
4. **Don't hardcode LLM configs**: Use `llm_configurations` table
5. **Don't skip status transitions**: Follow episode/segment state machines
6. **Don't assume simple article text**: Implement full content extraction (1500+ words)
7. **User model changes**: `full_name` has been split into `first_name` and `last_name` (migration 0208a9ac0c9a)
8. **User preferences**: Use `user_preferences` table for theme and email notification settings

---

## TDD Enforcement for AI Development

### Red-Green-Refactor Discipline

**MANDATORY**: All code must follow strict TDD workflow:

1. **🔴 RED**: Write failing test first
   - Test defines expected behavior
   - Test must fail initially (proves it's testing something)
   - Use descriptive test names: `test_generate_episode_creates_segments_in_correct_order()`

2. **🟢 GREEN**: Write minimal code to pass
   - Implement only what's needed to pass the test
   - No extra features, no premature optimization
   - Get to green as quickly as possible

3. **🔵 REFACTOR**: Clean up code
   - Improve structure without changing behavior
   - Tests must still pass after refactoring
   - Extract functions, improve naming, reduce duplication

### Test-First Examples

**❌ WRONG** (Implementation First):
```python
# Writing implementation before tests
def generate_topics(articles: list) -> list:
    # ... implementation code ...
    return topics

# Then writing tests after
def test_generate_topics():
    # ... tests ...
```

**✅ RIGHT** (Test First):
```python
# 🔴 RED: Write test first
def test_generate_topics_returns_list_of_topics():
    articles = [
        {"title": "AI Advances", "content": "..."},
        {"title": "Climate News", "content": "..."},
    ]

    topics = generate_topics(articles)

    assert isinstance(topics, list)
    assert len(topics) > 0
    assert all("title" in t for t in topics)
    # Test fails - function doesn't exist yet

# 🟢 GREEN: Minimal implementation
def generate_topics(articles: list) -> list:
    return [{"title": "Sample Topic"}]
    # Test passes with minimal code

# 🔵 REFACTOR: Real implementation
def generate_topics(articles: list) -> list:
    # Real LLM-based topic generation
    # Tests still pass
```

### Coverage Requirements

**Minimum 80% code coverage** for all new code:

```bash
# Run tests with coverage
pytest --cov=backend --cov-report=html --cov-report=term-missing

# Coverage report must show:
# - Overall coverage >= 80%
# - No untested critical paths
# - All error handling tested
```

**Coverage Enforcement**:
- ✅ Unit tests: 90%+ coverage
- ✅ Integration tests: Critical paths covered
- ✅ Edge cases: Error conditions, boundary values
- ❌ No skipped tests in production code
- ❌ No coverage bypasses without explicit justification

### Test Categories

**Unit Tests** (`tests/unit/`):
- Test individual functions/methods in isolation
- Mock external dependencies (database, APIs, file system)
- Fast execution (< 1 second per test)
- 90%+ coverage of business logic

**Integration Tests** (`tests/integration/`):
- Test component interactions
- Use test database (not mocks)
- Slower execution (acceptable up to 10 seconds)
- Cover critical user journeys

**Contract Tests** (`tests/contracts/`):
- Test service interfaces before integration
- Verify API request/response schemas
- Validate database constraints
- Ensure backwards compatibility

### Example Test Structure

```python
# tests/unit/services/test_topic_generation.py
import pytest
from unittest.mock import Mock, AsyncMock
from backend.app.services.topic_generation import generate_topics

class TestTopicGeneration:
    """Unit tests for topic generation service"""

    @pytest.mark.asyncio
    async def test_generate_topics_with_valid_articles(self):
        """Should generate topics from classified articles"""
        # Arrange
        articles = [
            {"id": 1, "title": "AI Breakthrough", "content": "..."},
            {"id": 2, "title": "Climate Report", "content": "..."},
        ]
        llm_client = AsyncMock()
        llm_client.generate.return_value = {
            "response": '{"topics": [{"title": "AI Innovation"}]}',
            "prompt_eval_count": 100,
            "eval_count": 50,
        }

        # Act
        result = await generate_topics(articles, llm_client)

        # Assert
        assert len(result) == 1
        assert result[0]["title"] == "AI Innovation"
        llm_client.generate.assert_called_once()

    @pytest.mark.asyncio
    async def test_generate_topics_handles_llm_error(self):
        """Should raise exception when LLM fails"""
        articles = [{"id": 1, "title": "Test", "content": "..."}]
        llm_client = AsyncMock()
        llm_client.generate.side_effect = Exception("LLM API error")

        with pytest.raises(Exception, match="LLM API error"):
            await generate_topics(articles, llm_client)

    @pytest.mark.asyncio
    async def test_generate_topics_with_empty_articles(self):
        """Should return empty list when no articles provided"""
        result = await generate_topics([], AsyncMock())
        assert result == []
```

### Test Fixtures

```python
# tests/conftest.py
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from app.core.database import Base

@pytest.fixture
async def test_db():
    """Provide test database session"""
    engine = create_async_engine("postgresql+asyncpg://test:test@localhost/test_podforger")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSession(engine) as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest.fixture
def sample_podcast():
    """Provide sample podcast data"""
    return {
        "title": "Tech News Daily",
        "description": "Daily technology news",
        "language": "en",
        "topic_keywords": ["technology", "AI", "software"],
    }
```

### Forbidden Patterns

**❌ NEVER**:
- Skip tests to make builds pass: `@pytest.mark.skip("TODO: fix later")`
- Disable coverage requirements: `# pragma: no cover`
- Write tests after implementation
- Use production database in tests
- Commit code without tests
- Leave TODO comments in implementation code
- Create stub functions: `raise NotImplementedError()`

**✅ ALWAYS**:
- Write test first, implementation second
- Use mocks for external dependencies
- Test error conditions and edge cases
- Keep tests fast and isolated
- Use descriptive test names
- Clean up test data after each test

---

## Documentation Standards

### Living Documentation Principle

All documentation must be **maintained as code changes**. Outdated documentation is worse than no documentation.

### Critical Documentation Files

**MUST UPDATE** when corresponding changes occur:

1. **`docs/db_datamodel.md`** - Update when:
   - Adding/removing tables
   - Adding/removing columns
   - Changing constraints or indexes
   - Modifying foreign key relationships
   - **Update header table count**

2. **`docs/architecture.md`** - Update when:
   - Adding new services/components
   - Changing deployment architecture
   - Modifying technology stack
   - Changing integration patterns

3. **`docs/api-design.md`** - Update when:
   - Adding/removing endpoints
   - Changing request/response schemas
   - Modifying authentication requirements
   - Adding new API versions

4. **`docs/project_roadmap.md`** - Update when:
   - Completing tasks (mark as ✅)
   - Adding new features to roadmap
   - Changing priorities
   - Updating phase timelines

5. **`CLAUDE.md` (this file)** - Update when:
   - Adding architectural patterns
   - Changing development workflow
   - Adding new conventions
   - Modifying quality standards

### Documentation-Code Sync Workflow

```bash
# 1. Make code changes with TDD
pytest  # Tests pass

# 2. Update relevant documentation
# - Check which docs are affected
# - Update sections with accurate information
# - Verify examples match current code

# 3. Commit together
git add backend/app/models/episode.py docs/db_datamodel.md
git commit -m "Add episode segments table with transition types

- Added episode_segments table with segment types
- Updated docs/db_datamodel.md with new schema
- Added tests for segment creation workflow"
```

### Code Comments Guidelines

**When to Comment**:
- ✅ Complex business logic requiring context
- ✅ Non-obvious performance optimizations
- ✅ Security-critical code sections
- ✅ Workarounds for external API limitations
- ✅ Database query optimization reasoning

**When NOT to Comment**:
- ❌ Obvious code: `i += 1  # Increment i`
- ❌ TODO comments in production code (use GitHub issues instead)
- ❌ Commented-out code (use git history)
- ❌ Restating function names: `def get_user() -> User: """Get user"""` (redundant)

**Good Comments**:
```python
# LLM prompt must be under 4096 tokens due to Ollama context limit
# We truncate article content while preserving key information
truncated_content = truncate_with_context(article.content, max_tokens=3000)

# Using binary search instead of linear for 10x performance improvement
# on large RSS feed lists (benchmarked with 10K+ feeds)
index = bisect.bisect_left(sorted_feeds, target_feed)

# Stripe webhook requires raw body for signature validation
# FastAPI's request.json() consumes body, so we read raw bytes first
raw_body = await request.body()
```

**Bad Comments**:
```python
# Set status to completed
episode.status = "completed"  # WRONG: Obvious

# TODO: Implement error handling  # WRONG: Use GitHub issues
async def process_episode():
    pass  # WRONG: Empty stub function

# Old implementation - commented out  # WRONG: Use git history
# def old_generate_topics():
#     return []
```

### Docstring Standards

Use Google-style docstrings for all public functions:

```python
async def generate_episode_script(
    episode_id: int,
    topics: list[dict],
    casters: list[dict],
    llm_config: dict,
) -> dict:
    """Generate complete episode script with intro, topics, and outro.

    Orchestrates LLM-based script generation for each segment type,
    tracking costs and performance via Langfuse.

    Args:
        episode_id: Database ID of the episode
        topics: List of topic dicts with id, title, description
        casters: List of caster dicts with id, name, voice_id, personality
        llm_config: LLM configuration with provider, model, temperature

    Returns:
        Dict with keys:
            - segments: List of segment dicts (type, script, caster_id)
            - total_tokens: Total tokens used across all generations
            - total_cost_usd: Total cost in USD
            - langfuse_trace_id: Trace ID for observability

    Raises:
        LLMError: If any LLM generation fails
        ValidationError: If topics or casters data is invalid

    Example:
        >>> topics = [{"id": 1, "title": "AI News", "description": "..."}]
        >>> casters = [{"id": 1, "name": "Alex", "voice_id": "voice_1"}]
        >>> llm_config = {"provider": "ollama", "model": "llama3.1"}
        >>> result = await generate_episode_script(123, topics, casters, llm_config)
        >>> print(result["segments"][0]["type"])
        "intro"
    """
    # Implementation...
```

### API Documentation

FastAPI auto-generates API docs, but enhance with:

```python
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

router = APIRouter(tags=["episodes"])

class EpisodeGenerateRequest(BaseModel):
    """Request schema for episode generation"""

    podcast_id: int = Field(..., description="Podcast ID", example=123)
    date: str = Field(..., description="Episode date (YYYY-MM-DD)", example="2025-10-25")

    model_config = {
        "json_schema_extra": {
            "example": {
                "podcast_id": 123,
                "date": "2025-10-25"
            }
        }
    }

@router.post(
    "/episodes/generate",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Generate new episode",
    description="""
    Triggers episode generation for specified podcast and date.

    The process is asynchronous - this endpoint returns immediately
    with 202 Accepted. Use the episode_id to poll for completion status
    via GET /episodes/{episode_id}.

    **Generation Pipeline**:
    1. Fetch classified articles for date range
    2. Generate topics via LLM
    3. Generate scripts for each segment
    4. Generate audio via TTS
    5. Concatenate and normalize audio

    **Estimated Time**: 5-15 minutes depending on content length
    """,
    response_description="Episode created and queued for generation",
)
async def generate_episode(request: EpisodeGenerateRequest):
    """Generate new podcast episode (async)"""
    # Implementation...
```

---

## References

- **Database Schema**: `docs/db_datamodel.md` - Complete database model (MUST READ before DB work)
- **Architecture**: `docs/architecture.md` - System design, tech stack, deployment strategy
- **Infrastructure**: `docs/infrastructure.md` - Docker Compose, networking, deployment procedures
- **Observability**: `docs/observability-guide.md` - Conceptual logging, metrics, LLM tracking overview
- **API Design**: `docs/api-design.md` - REST API specifications and standards
- **Roadmap**: `docs/project_roadmap.md` - Feature phases, task breakdown, progress tracking
- **README**: `README.md` - Project vision, tech stack, AI-first methodology

---

## Important Notes for AI Agents

- This project is in **under development** - expect existing code that may be changed by other agents
- **Database-first design**: Schema is well-defined, implementation is nascent
- **Quality over speed**: Follow TDD and quality gates rigorously
- **Complete features only**: No partial implementations, TODOs, or placeholders
- **Multi-LLM aware**: Design for provider flexibility, track costs
- **Audio pipeline**: Understand segment types and episode state machine
