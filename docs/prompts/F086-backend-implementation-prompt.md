# Backend Implementation Prompt: F086 - Tavily Web Search Integration

**Feature ID**: F086
**Design Document**: `docs/design/DD-F086-Tavily-Integration.md`
**Target Agent**: Backend Implementation Agent
**Created**: 2025-12-09
**Workflow**: Workflow A - Phase 3 (Implementation)

---

## AI Development Strategy Context

This implementation follows the **AI Development Strategy** specialized agent prompts:
- **Primary Agent**: `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`
- **TDD Mandatory**: RED-GREEN-REFACTOR cycle required
- **Coverage Target**: 85%+ required

**Reference Documents**:
- Design Document: `docs/design/DD-F086-Tavily-Integration.md`
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`

---

## Mission

You are an **AI Backend Implementation Agent** tasked with implementing Tavily Web Search Integration for PodForger's topic research pipeline.

**Goal**: Create a topic research system that:
- Searches Tavily API for topic-related web content
- Extracts full page content using existing ContentExtractor
- Generates LLM summaries for each result
- Stores results in existing `topic_search_results` table
- Tracks job status in existing `topic_research_jobs` table
- Integrates with TopicDiscoveryService

---

## Required Reading (Read These FIRST)

Before writing any code, read these documents completely:

1. **Design Document**: `docs/design/DD-F086-Tavily-Integration.md` (ALL sections)
2. **PodForger Guidelines**: `CLAUDE.md`
3. **Database Schema**: `docs/db_datamodel.md`
4. **Existing Code Reference**:
   - `backend/app/models/llm_extended.py` - TopicSearchResult, TopicResearchJob models
   - `backend/app/services/content_extractor.py` - Content extraction pattern
   - `backend/app/services/topic_discovery_service.py` - Integration point
   - `backend/app/services/config_service.py` - Configuration pattern
   - `backend/app/core/config.py` - Environment settings

---

## Implementation Tasks

### Task 1: Create Alembic Migration

**File**: `backend/alembic/versions/2025_12_09_1000_f086_tavily_integration.py`

**Requirements**:
- Add `result_summary` column to `topic_search_results`
- Add `search_provider` column to `topic_search_results`
- Add `position` column to `topic_search_results`
- Add index on `topic_id` if not exists
- Both upgrade() and downgrade() functions

```python
"""F086: Add Tavily integration columns to topic_search_results

Revision ID: f086_tavily
Create Date: 2025-12-09
"""
from alembic import op
import sqlalchemy as sa

revision = 'f086_tavily'
down_revision = '...'  # Get from current head
branch_labels = None
depends_on = None

def upgrade() -> None:
    # Add new columns to topic_search_results
    op.add_column(
        'topic_search_results',
        sa.Column('result_summary', sa.Text(), nullable=True)
    )
    op.add_column(
        'topic_search_results',
        sa.Column('search_provider', sa.String(50), nullable=False, server_default='tavily')
    )
    op.add_column(
        'topic_search_results',
        sa.Column('position', sa.Integer(), nullable=True)
    )

    # Add index on topic_id for efficient lookups
    op.create_index(
        'idx_topic_search_results_topic_id',
        'topic_search_results',
        ['topic_id'],
        if_not_exists=True
    )

def downgrade() -> None:
    op.drop_index('idx_topic_search_results_topic_id', 'topic_search_results')
    op.drop_column('topic_search_results', 'position')
    op.drop_column('topic_search_results', 'search_provider')
    op.drop_column('topic_search_results', 'result_summary')
```

---

### Task 2: Update Configuration (TDD)

**File**: `backend/app/core/config.py`
**Test File**: `backend/tests/unit/core/test_config.py`

**Add to Settings class**:
```python
# Tavily Search API (F086)
TAVILY_API_KEY: str | None = None
```

**Test**:
```python
def test_tavily_api_key_optional():
    """Test TAVILY_API_KEY is optional in development."""
    # Should not raise when not set
```

---

### Task 3: Create TavilyClient Service (TDD)

**File**: `backend/app/services/tavily_client.py`
**Test File**: `backend/tests/unit/services/test_tavily_client.py`

**Requirements** (from Design Document Section 6.1):
- `TavilySearchResult` dataclass
- `TavilyAPIError` and `TavilyRateLimitError` exceptions
- `TavilyClient` class with `search()` method
- Langfuse logging integration
- Proper error handling for timeouts, rate limits, API errors

**TDD Workflow**:
1. **RED**: Write tests first
2. **GREEN**: Implement service
3. **REFACTOR**: Clean up

**Required Tests**:
```python
class TestTavilyClient:
    """Tests for TavilyClient service."""

    @pytest.mark.asyncio
    async def test_search_success(self, mock_httpx):
        """Test successful search returns TavilySearchResult list."""

    @pytest.mark.asyncio
    async def test_search_rate_limit_raises_error(self, mock_httpx):
        """Test 429 response raises TavilyRateLimitError."""

    @pytest.mark.asyncio
    async def test_search_api_error_raises_error(self, mock_httpx):
        """Test non-200 response raises TavilyAPIError."""

    @pytest.mark.asyncio
    async def test_search_timeout_raises_error(self, mock_httpx):
        """Test timeout raises TavilyAPIError."""

    def test_init_without_api_key_raises_error(self):
        """Test initialization without API key raises ValueError."""

    @pytest.mark.asyncio
    async def test_search_result_parsing(self, mock_httpx):
        """Test search results are parsed correctly."""

    @pytest.mark.asyncio
    async def test_search_empty_results(self, mock_httpx):
        """Test empty results returns empty list."""
```

---

### Task 4: Create TopicResearchService (TDD)

**File**: `backend/app/services/topic_research_service.py`
**Test File**: `backend/tests/unit/services/test_topic_research_service.py`

**Requirements** (from Design Document Section 6.2):
- Status constants: PENDING, SEARCHING, EXTRACTING, SUMMARIZING, COMPLETED, FAILED
- `research_topic()` - Main orchestration method
- `_process_search_result()` - Process single result
- `_build_search_query()` - Build query from topic
- `_generate_summary()` - LLM summarization (**MUST use PromptTemplateService**)
- `get_research_for_script()` - Get results for script generation
- Config service integration for `tavily_results_count`, `research_enabled`
- Graceful error handling (don't block episode on failure)

**CRITICAL - DD-18 Compliance (Prompt Templates)**:
The `_generate_summary()` method **MUST** use `PromptTemplateService.get_prompt()` to load the prompt from the database. **NO HARDCODED PROMPTS ALLOWED**.

```python
# CORRECT - Use PromptTemplateService
prompt = await self.prompt_service.get_prompt(
    template_name="topic_research_summary",
    variables={
        "topic_title": topic.topic_title,
        "topic_description": topic.topic_description or "",
        "page_title": title,
        "page_url": url,
        "page_content": content
    }
)

# WRONG - Hardcoded prompt (AUTO-FAIL)
prompt = f"Summarize the following content..."
```

**Required Tests**:
```python
class TestTopicResearchService:
    """Tests for TopicResearchService."""

    @pytest.mark.asyncio
    async def test_research_topic_success(self, db_session, mock_tavily, mock_extractor):
        """Test full research pipeline succeeds."""

    @pytest.mark.asyncio
    async def test_research_topic_creates_job(self, db_session, mock_tavily):
        """Test research creates TopicResearchJob record."""

    @pytest.mark.asyncio
    async def test_research_topic_stores_results(self, db_session, mock_tavily, mock_extractor):
        """Test research stores TopicSearchResult records."""

    @pytest.mark.asyncio
    async def test_research_disabled_skips(self, db_session):
        """Test research skipped when research_enabled=false."""

    @pytest.mark.asyncio
    async def test_research_existing_results_skips(self, db_session):
        """Test research skipped when results exist (no force_refresh)."""

    @pytest.mark.asyncio
    async def test_research_force_refresh(self, db_session, mock_tavily):
        """Test force_refresh re-researches existing topic."""

    @pytest.mark.asyncio
    async def test_research_tavily_error_graceful(self, db_session, mock_tavily_error):
        """Test Tavily error marks job failed but doesn't raise."""

    @pytest.mark.asyncio
    async def test_research_extraction_failure_continues(self, db_session, mock_tavily, mock_extractor_fail):
        """Test extraction failure continues with other results."""

    @pytest.mark.asyncio
    async def test_get_research_for_script(self, db_session):
        """Test get_research_for_script returns formatted results."""

    @pytest.mark.asyncio
    async def test_build_search_query_title_only(self):
        """Test query built from topic title."""

    @pytest.mark.asyncio
    async def test_build_search_query_with_description(self):
        """Test query includes description when available."""
```

---

### Task 5: Update Model (if needed)

**File**: `backend/app/models/llm_extended.py`

The model already exists but may need column additions to match migration:
- Verify `result_summary` column exists
- Verify `search_provider` column exists
- Verify `position` column exists

If columns missing from model, add them:
```python
class TopicSearchResult(Base):
    # ... existing columns ...

    # NEW columns (F086)
    result_summary = Column(Text, nullable=True)
    search_provider = Column(String(50), nullable=False, server_default="tavily")
    position = Column(Integer, nullable=True)
```

---

### Task 6: Create Seed Data (Config + Prompt Template)

**File**: `database/seed/017_tavily_config.sql`

**CRITICAL**: This seed file MUST include BOTH:
1. Configuration settings in `podforger_config`
2. Prompt template in `prompt_templates` (DD-18 compliance)

```sql
-- F086: Tavily Research Configuration
-- Configurable settings for topic web research

-- Configuration settings
INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES
    ('research', 'research_enabled', 'true', 'boolean', 'Enable/disable topic research via web search', true),
    ('research', 'tavily_results_count', '5', 'integer', 'Number of search results to fetch per topic (1-10)', true),
    ('research', 'tavily_search_depth', 'advanced', 'string', 'Tavily search depth: basic or advanced', true)
ON CONFLICT (module, config_key) DO UPDATE SET
    config_value = EXCLUDED.config_value,
    description = EXCLUDED.description;

-- CRITICAL: Prompt template for topic research summary (DD-18 compliance)
-- All LLM prompts MUST be in prompt_templates table, NOT hardcoded in code
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'topic_research_summary',
    'research',
    'Summarizes web page content for topic research to use in podcast scripts',
    NULL,
    'Summarize the following web page content in 2-3 paragraphs.
Focus on information relevant to the podcast topic: "{topic_title}"

Topic Context: {topic_description}

The summary will be used to help write a podcast script, so:
- Extract key facts, statistics, and quotes
- Note any expert opinions or official statements
- Highlight recent developments or news
- Focus on information that would be interesting to podcast listeners

Web Page Title: {page_title}
URL: {page_url}

Content:
{page_content}

Provide a concise, informative summary:',
    '{"topic_title": "string", "topic_description": "string", "page_title": "string", "page_url": "string", "page_content": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO NOTHING;
```

**Verification**: After running seed, verify template exists:
```bash
psql -U podforger -c "SELECT template_name, template_type FROM prompt_templates WHERE template_name = 'topic_research_summary';"
```

---

### Task 7: Integration with TopicDiscoveryService

**File**: `backend/app/services/topic_discovery_service.py`
**Test File**: `backend/tests/unit/services/test_topic_discovery_service.py` (update existing)

Add research call after topic creation in `discover_topics()`:

```python
# After topics are created and committed:
from app.services.topic_research_service import TopicResearchService

research_service = TopicResearchService(self.db)

for topic in topics:
    try:
        await research_service.research_topic(topic.topic_id)
    except Exception as e:
        # Log but don't fail - research is enhancement
        logger.warning(
            "topic_research_failed",
            topic_id=topic.topic_id,
            error=str(e)
        )
```

**Add Test**:
```python
@pytest.mark.asyncio
async def test_discover_topics_triggers_research(self, db_session, mock_research_service):
    """Test topic discovery triggers research for each topic."""
```

---

### Task 8: Integration Tests

**File**: `backend/tests/integration/services/test_topic_research_integration.py`

```python
"""Integration tests for TopicResearchService."""

import pytest
from app.models import Topic, TopicResearchJob, TopicSearchResult
from app.services.topic_research_service import TopicResearchService


class TestTopicResearchIntegration:
    """Integration tests with real database."""

    @pytest.mark.asyncio
    async def test_research_creates_job_and_results(self, db_session, sample_topic):
        """Test full pipeline creates job and results in database."""

    @pytest.mark.asyncio
    async def test_research_job_status_transitions(self, db_session, sample_topic):
        """Test job status transitions through pipeline."""

    @pytest.mark.asyncio
    async def test_research_results_linked_to_topic(self, db_session, sample_topic):
        """Test results are properly linked to topic."""

    @pytest.mark.asyncio
    async def test_duplicate_research_prevented(self, db_session, sample_topic):
        """Test duplicate research prevented without force_refresh."""
```

---

## Critical Requirements (AUTO-FAIL if missing)

### Must Have:
- [ ] TDD: Write tests FIRST, implementation AFTER (RED-GREEN-REFACTOR)
- [ ] Test coverage >= 85%
- [ ] Alembic migration with both upgrade() and downgrade()
- [ ] TAVILY_API_KEY added to config.py
- [ ] TavilyClient with proper error handling
- [ ] TopicResearchService with all status constants
- [ ] Graceful degradation (research failure doesn't block episode)
- [ ] Langfuse logging for observability
- [ ] Seed SQL for podforger_config AND prompt_templates
- [ ] **Prompt template `topic_research_summary` in seed file (DD-18)**
- [ ] **`_generate_summary()` uses PromptTemplateService.get_prompt() (DD-18)**
- [ ] Integration with TopicDiscoveryService
- [ ] No linting errors (ruff check)
- [ ] No type errors (mypy)
- [ ] db_datamodel.md updated in same commit as migration

### Must NOT:
- [ ] Block episode generation on research failure
- [ ] Hardcode API key in code
- [ ] **Hardcode LLM prompts in code (DD-18 violation - AUTO-FAIL)**
- [ ] Skip tests
- [ ] Leave TODO comments
- [ ] Create N+1 queries
- [ ] Ignore rate limits or errors

---

## Files to Create

1. `backend/alembic/versions/2025_12_09_1000_f086_tavily_integration.py`
2. `backend/app/services/tavily_client.py`
3. `backend/app/services/topic_research_service.py`
4. `database/seed/017_tavily_config.sql`
5. `backend/tests/unit/services/test_tavily_client.py`
6. `backend/tests/unit/services/test_topic_research_service.py`
7. `backend/tests/integration/services/test_topic_research_integration.py`

## Files to Modify

1. `backend/app/core/config.py` - Add TAVILY_API_KEY
2. `backend/app/models/llm_extended.py` - Add new columns to TopicSearchResult
3. `backend/app/services/topic_discovery_service.py` - Add research integration
4. `docs/db_datamodel.md` - Update topic_search_results documentation

---

## Workflow

1. Create feature branch: `git checkout -b feature/F086-tavily-integration`
2. Create Alembic migration
3. Run migration: `alembic upgrade head`
4. **RED Phase**: Write failing tests for TavilyClient
5. **GREEN Phase**: Implement TavilyClient to pass tests
6. **RED Phase**: Write failing tests for TopicResearchService
7. **GREEN Phase**: Implement TopicResearchService to pass tests
8. **REFACTOR Phase**: Clean up code
9. Create seed SQL
10. Update TopicDiscoveryService integration
11. Write integration tests
12. Update db_datamodel.md
13. Verify: `pytest --cov`, `ruff check`, `mypy`, `bandit`
14. Generate implementation report: `docs/reports/F086-backend-implementation-report.md`

---

## Testing Commands

```bash
# Run unit tests with coverage
pytest backend/tests/unit/services/test_tavily_client.py -v --cov=backend/app/services/tavily_client

pytest backend/tests/unit/services/test_topic_research_service.py -v --cov=backend/app/services/topic_research_service

# Run integration tests
pytest backend/tests/integration/services/test_topic_research_integration.py -v

# Run all F086 tests
pytest -k "tavily or topic_research" -v --cov

# Linting
ruff check backend/app/services/tavily_client.py backend/app/services/topic_research_service.py

# Type checking
mypy backend/app/services/tavily_client.py backend/app/services/topic_research_service.py
```

---

## Expected Deliverables

1. Working TavilyClient service
2. Working TopicResearchService
3. All tests passing with >= 85% coverage
4. Migration applied successfully
5. Seed data loaded
6. TopicDiscoveryService integration complete
7. db_datamodel.md updated
8. Implementation report generated

---

**Start by reading the design document completely, then begin TDD implementation.**
