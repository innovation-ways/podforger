# DD-18 Implementation Prompt: Prompt Templates Database Integration

## Context

You are an AI developer implementing the **Prompt Templates Database Integration** for PodForger. This feature migrates all hardcoded LLM prompts (8 prompts across 3 services) to the database `prompt_templates` table with efficient in-memory caching, enabling runtime configurability without code deployment.

## Required Reading (READ THESE FIRST)

**CRITICAL**: Read these documents in order before starting implementation:

1. **Project Instructions**:
   - `CLAUDE.md` - TDD requirements (80%+ coverage), quality standards, AI-first development philosophy

2. **Database Schema**:
   - `docs/db_datamodel.md` - Lines 614-641 (prompt_templates table - already exists)

3. **Design Document**:
   - `docs/design/DD-18-Prompts-Enhancements.md` - Complete specification (1500+ lines)
     - Section 5.2: Complete PromptTemplateService implementation
     - Section 5.3: All 8 prompts with variables
     - Section 16.3: Complete seed file template with all prompts

## Your Task

Implement prompt templates database integration including:

1. **PromptTemplateService** - Core service with in-memory caching
2. **Service Integrations** - Refactor 3 services to use PromptTemplateService
3. **Seed File** - Create seed file with all 8 prompts
4. **Alembic Migration** - Seed prompts on deployment

**Time Estimate**: 8-12 hours

---

## Implementation Order

### Phase 1: Verify Dependencies (15min)

**Verify database schema**:
```bash
# Check that prompt_templates table exists
psql -U postgres -d podforger_dev -c "\d prompt_templates"
```

**Expected Output**:
```
                                         Table "public.prompt_templates"
       Column        |            Type             | Collation | Nullable |                  Default
---------------------+-----------------------------+-----------+----------+---------------------------------------------
 template_id         | integer                     |           | not null | nextval('prompt_templates_template_id_seq')
 template_name       | character varying(200)      |           | not null |
 template_type       | character varying(100)      |           | not null |
 description         | text                        |           |          |
 system_prompt       | text                        |           |          |
 user_prompt_template| text                        |           | not null |
 variables           | json                        |           |          |
 suggested_llm_config_id | integer                 |           |          |
 version             | integer                     |           | not null | 1
 is_active           | integer                     |           | not null | 1
 created_date        | timestamp with time zone    |           | not null | now()
 updated_date        | timestamp with time zone    |           | not null | now()

Indexes:
    "pk_prompt_templates" PRIMARY KEY, btree (template_id)
    "uq_prompt_templates_template_name" UNIQUE CONSTRAINT, btree (template_name)
```

**Migrations needed**: Yes - seed migration (created in Phase 5)

---

### Phase 2: TDD - Write Tests FIRST (2-3h)

**CRITICAL**: Write ALL tests BEFORE implementing PromptTemplateService.

#### Unit Tests: PromptTemplateService (8+ tests)

**File**: `tests/unit/services/test_prompt_template_service.py`

**Test List**:
1. `test_get_prompt_returns_template_text()` - Basic prompt loading from database
2. `test_get_prompt_caches_template()` - In-memory caching behavior
3. `test_get_prompt_raises_on_missing_template()` - Error handling for missing templates
4. `test_get_prompt_raises_on_missing_variables()` - Variable validation
5. `test_get_prompt_skips_inactive_templates()` - Active status check
6. `test_get_prompt_with_system_prompt()` - System prompt inclusion (optional)
7. `test_clear_cache()` - Cache clearing functionality
8. `test_get_cache_stats()` - Cache statistics tracking

**Test Example**:
```python
import pytest
from app.services.prompt_template_service import PromptTemplateService
from app.models.llm_extended import PromptTemplate

class TestPromptTemplateService:
    """Unit tests for PromptTemplateService"""

    @pytest.mark.asyncio
    async def test_get_prompt_returns_template_text(self, db_session):
        """Test basic prompt loading from database"""
        # Arrange: Create test template
        template = PromptTemplate(
            template_name="test_prompt",
            template_type="test",
            user_prompt_template="Hello {name}!",
            variables={"name": "string"},
            is_active=1
        )
        db_session.add(template)
        await db_session.commit()

        # Act: Load prompt
        service = PromptTemplateService(db_session)
        prompt_text = await service.get_prompt(
            "test_prompt",
            {"name": "World"}
        )

        # Assert
        assert prompt_text == "Hello World!"

    @pytest.mark.asyncio
    async def test_get_prompt_caches_template(self, db_session):
        """Test in-memory caching behavior"""
        # Arrange
        template = PromptTemplate(
            template_name="cached_prompt",
            template_type="test",
            user_prompt_template="Cached: {value}",
            variables={"value": "string"},
            is_active=1
        )
        db_session.add(template)
        await db_session.commit()

        service = PromptTemplateService(db_session)

        # Act: First call (database hit)
        prompt1 = await service.get_prompt("cached_prompt", {"value": "first"})

        # Act: Second call (cache hit)
        prompt2 = await service.get_prompt("cached_prompt", {"value": "second"})

        # Assert: Both use same template (cached)
        assert "Cached:" in prompt1
        assert "Cached:" in prompt2

        # Assert: Cache hit counter incremented
        assert service._cache_hits >= 1

    # ... (6 more tests - see DD-18 Section 4.2 for complete list)
```

**Run tests** (they should FAIL):
```bash
pytest tests/unit/services/test_prompt_template_service.py -v
# Expected: 8 failed, 0 passed (PromptTemplateService doesn't exist yet)
```

#### Integration Tests: Service Integrations (3 tests)

**File**: `tests/integration/test_prompt_template_integration.py`

**Test List**:
1. `test_article_classification_uses_prompt_template()` - ArticleClassificationService integration
2. `test_topic_discovery_uses_prompt_template()` - TopicDiscoveryService integration
3. `test_script_generation_uses_prompt_templates()` - ScriptGenerationService integration (all 6 prompts)

**Run tests** (they should FAIL):
```bash
pytest tests/integration/test_prompt_template_integration.py -v
# Expected: 3 failed, 0 passed (services not refactored yet)
```

### Expected Test Status After Phase 2

```
Total: 11 failed, 0 passed
```

**This is CORRECT**. You've written tests that describe the desired behavior.

---

### Phase 3: Implement PromptTemplateService (2-3h)

**File**: `backend/app/services/prompt_template_service.py`

#### Implementation Checklist

- [ ] Class: `PromptTemplateService`
  - [ ] `__init__(db_session)` - Initialize with empty cache dict
  - [ ] `get_prompt(template_name, variables, include_system_prompt=False)` - Main interface
  - [ ] `_load_template(template_name)` - Database query
  - [ ] `clear_cache()` - Cache invalidation (for testing)
  - [ ] `get_cache_stats()` - Return cache statistics
  - [ ] Instance variables: `_cache: Dict[str, PromptTemplate]`, `_cache_hits`, `_cache_misses`
- [ ] Logging: All operations with structlog (cache hits, misses, template loads)
- [ ] Type hints: All functions have type annotations
- [ ] Docstrings: All public methods documented with Google-style

#### Complete Implementation from Design Document

**COPY FROM DD-18 Section 5.2 (lines 322-498)**:

```python
# backend/app/services/prompt_template_service.py

import structlog
from typing import Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.llm_extended import PromptTemplate

logger = structlog.get_logger(__name__)


class PromptTemplateService:
    """
    Service for loading and caching LLM prompt templates.

    Implements in-memory caching per service instance to avoid
    repeated database queries. Templates are loaded once on first
    use and cached for the lifetime of the service instance.
    """

    def __init__(self, db_session: AsyncSession):
        """
        Initialize service with database session.

        Args:
            db_session: SQLAlchemy async session
        """
        self.db = db_session
        self._cache: Dict[str, PromptTemplate] = {}
        self._cache_hits = 0
        self._cache_misses = 0

    async def get_prompt(
        self,
        template_name: str,
        variables: Dict[str, Any],
        include_system_prompt: bool = False
    ) -> str:
        """
        Load prompt template and substitute variables.

        Uses in-memory cache to avoid database queries on subsequent calls.

        Args:
            template_name: Unique template identifier
            variables: Dictionary of variables to substitute
            include_system_prompt: Whether to include system_prompt in output

        Returns:
            Rendered prompt text with variables substituted

        Raises:
            ValueError: If template not found or variables missing
        """
        # Check cache first
        if template_name in self._cache:
            template = self._cache[template_name]
            self._cache_hits += 1
            logger.debug(
                "prompt_cache_hit",
                template_name=template_name,
                cache_hits=self._cache_hits
            )
        else:
            # Load from database
            template = await self._load_template(template_name)
            self._cache[template_name] = template
            self._cache_misses += 1
            logger.info(
                "prompt_loaded_from_db",
                template_name=template_name,
                cache_misses=self._cache_misses
            )

        # Validate template is active
        if template.is_active != 1:
            raise ValueError(
                f"Template '{template_name}' is not active (is_active={template.is_active})"
            )

        # Validate required variables
        required_vars = set(template.variables.keys()) if template.variables else set()
        provided_vars = set(variables.keys())
        missing_vars = required_vars - provided_vars

        if missing_vars:
            raise ValueError(
                f"Missing required variables for template '{template_name}': {missing_vars}"
            )

        # Build prompt text
        prompt_parts = []

        if include_system_prompt and template.system_prompt:
            prompt_parts.append(template.system_prompt)

        # Substitute variables in user prompt template
        try:
            user_prompt = template.user_prompt_template.format(**variables)
            prompt_parts.append(user_prompt)
        except KeyError as e:
            raise ValueError(
                f"Variable substitution failed for template '{template_name}': {e}"
            )

        return "\n\n".join(prompt_parts)

    async def _load_template(self, template_name: str) -> PromptTemplate:
        """
        Load template from database.

        Args:
            template_name: Unique template identifier

        Returns:
            PromptTemplate instance

        Raises:
            ValueError: If template not found
        """
        result = await self.db.execute(
            select(PromptTemplate)
            .where(PromptTemplate.template_name == template_name)
        )
        template = result.scalar_one_or_none()

        if not template:
            raise ValueError(
                f"Template '{template_name}' not found in database. "
                "Run migrations to seed default templates."
            )

        logger.debug(
            "template_loaded",
            template_name=template_name,
            template_id=template.template_id,
            version=template.version
        )

        return template

    def clear_cache(self) -> None:
        """
        Clear in-memory template cache.

        Useful for testing or forcing reload of updated templates.
        """
        cache_size = len(self._cache)
        self._cache.clear()
        logger.info("prompt_cache_cleared", templates_cleared=cache_size)

    def get_cache_stats(self) -> Dict[str, int]:
        """
        Get cache statistics.

        Returns:
            Dictionary with hits, misses, and size
        """
        return {
            "cache_hits": self._cache_hits,
            "cache_misses": self._cache_misses,
            "cache_size": len(self._cache),
        }
```

#### Run Unit Tests (should PASS now)

```bash
pytest tests/unit/services/test_prompt_template_service.py -v
```

**Expected Output**:
```
Total: 8 passed, 0 failed
Coverage: 95%+ for prompt_template_service.py
```

---

### Phase 4: Refactor Services to Use PromptTemplateService (2-3h)

#### 4.1: ArticleClassificationService (30min)

**File**: `backend/app/services/article_classification_service.py`

**Changes**:
1. Add import: `from app.services.prompt_template_service import PromptTemplateService`
2. In `__init__()` add: `self.prompt_service = PromptTemplateService(session)`
3. Refactor `_build_classification_prompt()`:

**BEFORE** (lines 216-254):
```python
def _build_classification_prompt(self, article: RSSArticle, podcast: Podcast) -> str:
    """Build classification prompt with article and podcast context."""
    content = self.validator.sanitize_content(
        article.content or article.summary or "", max_length=8000
    )

    prompt = f"""You are an article classification system for a podcast generation platform.

**Podcast Information**:
- Name: {podcast.title}
...
"""
    return prompt
```

**AFTER**:
```python
async def _build_classification_prompt(self, article: RSSArticle, podcast: Podcast) -> str:
    """
    Build classification prompt using database template.

    Loads prompt from prompt_templates table via PromptTemplateService.
    """
    # Sanitize content
    content = self.validator.sanitize_content(
        article.content or article.summary or "", max_length=8000
    )

    # Load prompt from database using PromptTemplateService
    prompt = await self.prompt_service.get_prompt(
        template_name="article_classification",
        variables={
            "podcast_title": podcast.title,
            "podcast_description": podcast.description or "N/A",
            "podcast_topics": podcast.topic_focus or "N/A",
            "article_title": article.title,
            "article_published": str(article.published_date),
            "article_content": content,
        }
    )

    return prompt
```

**CRITICAL**: Change function signature to `async def` (add `await`)

#### 4.2: TopicDiscoveryService (30min)

**File**: `backend/app/services/topic_discovery_service.py`

**Changes**:
1. Add import: `from app.services.prompt_template_service import PromptTemplateService`
2. In `__init__()` add: `self.prompt_service = PromptTemplateService(db_session)`
3. Refactor `_call_llm_for_topics()` (lines 299-312):

**AFTER**:
```python
async def _call_llm_for_topics(self, cluster: dict) -> dict:
    """
    Call LLM to generate topic from article cluster.

    Loads prompt from database template.
    """
    # ... (keep existing LLM config logic) ...

    # Build articles text
    articles_text = "\n\n".join(
        [
            f"Title: {article.title}\nSummary: {article.content[:500]}"
            for article, _ in cluster["articles"][:3]
        ]
    )

    # Load prompt from database
    prompt = await self.prompt_service.get_prompt(
        template_name="topic_generation",
        variables={"articles_text": articles_text}
    )

    # ... (keep existing LLM call logic) ...
```

#### 4.3: ScriptGenerationService (1-2h)

**File**: `backend/app/services/script_generation_service.py`

**Changes**:
1. Add import: `from app.services.prompt_template_service import PromptTemplateService`
2. In `__init__()` add: `self.prompt_service = PromptTemplateService(db_session)`
3. Refactor ALL 6 `_build_*_prompt()` methods:

**Intro** (lines 262-284):
```python
async def _build_intro_prompt(self, episode: Episode, casters: list[Caster]) -> str:
    """Build prompt for intro segment from database template."""
    caster_info = self._format_casters_for_prompt(casters)

    return await self.prompt_service.get_prompt(
        template_name="script_intro",
        variables={
            "episode_title": episode.title,
            "caster_info": caster_info
        }
    )
```

**News** (lines 286-323):
```python
async def _build_news_prompt(
    self,
    articles: list[tuple[RSSArticle, RSSArticleClassification]],
    casters: list[Caster],
    target_duration: int,
) -> str:
    """Build prompt for news segment from database template."""
    caster_info = self._format_casters_for_prompt(casters)
    articles_text = "\n\n".join(
        [f"- {article.title}: {article.content[:300]}" for article, _ in articles[:5]]
    )
    target_words = target_duration * 150

    return await self.prompt_service.get_prompt(
        template_name="script_news",
        variables={
            "target_duration": target_duration,
            "target_words": target_words,
            "caster_info": caster_info,
            "articles_text": articles_text
        }
    )
```

**Topic** (lines 325-366):
```python
async def _build_topic_prompt(
    self,
    topic: Topic,
    articles: list[tuple[RSSArticle, RSSArticleClassification]],
    casters: list[Caster],
    target_duration: int,
) -> str:
    """Build prompt for topic deep-dive from database template."""
    caster_info = self._format_casters_for_prompt(casters)
    articles_text = "\n\n".join(
        [f"- {article.title}: {article.content[:500]}" for article, _ in articles[:3]]
    )
    target_words = target_duration * 150

    return await self.prompt_service.get_prompt(
        template_name="script_topic",
        variables={
            "topic_title": topic.topic_title,
            "topic_description": topic.topic_description or "No description provided",
            "caster_info": caster_info,
            "articles_text": articles_text,
            "target_words": target_words
        }
    )
```

**Main Transition** (lines 368-392):
```python
async def _build_transition_prompt(
    self, transition_type: str, from_type: str, to_type: str, casters: list[Caster]
) -> str:
    """Build prompt for transition from database template."""
    caster_info = self._format_casters_for_prompt(casters[:1])

    if transition_type == "main_transition":
        return await self.prompt_service.get_prompt(
            template_name="script_main_transition",
            variables={
                "from_type": from_type,
                "to_type": to_type,
                "caster_info": caster_info
            }
        )
    else:  # quick_transition
        return await self.prompt_service.get_prompt(
            template_name="script_quick_transition",
            variables={"caster_info": caster_info}
        )
```

**Outro** (lines 411-434):
```python
async def _build_outro_prompt(self, episode: Episode, casters: list[Caster]) -> str:
    """Build prompt for outro segment from database template."""
    caster_info = self._format_casters_for_prompt(casters)

    return await self.prompt_service.get_prompt(
        template_name="script_outro",
        variables={
            "episode_title": episode.title,
            "caster_info": caster_info
        }
    )
```

**CRITICAL**: All `_build_*_prompt()` methods now return `await self.prompt_service.get_prompt(...)`

#### Run Integration Tests (should PASS now)

```bash
pytest tests/integration/test_prompt_template_integration.py -v
```

**Expected Output**:
```
Total: 3 passed, 0 failed
```

---

### Phase 5: Create Seed File (1-2h)

**File**: `backend/app/seeds/prompt_templates_seed.py`

**COMPLETE SEED FILE from DD-18 Section 16.3**:

Copy the complete seed file implementation from DD-18 Section 16.3 (lines 2100-2450). This includes all 8 prompts with proper structure.

**Key Points**:
- All 8 prompt templates defined as dictionaries
- Each has: `template_name`, `template_type`, `description`, `user_prompt_template`, `variables`, `version`
- Uses `ON CONFLICT (template_name) DO NOTHING` for idempotence
- Variables serialized with `json.dumps()`

#### Test Seed File

**File**: `tests/seeds/test_prompt_templates_seed.py`

```python
import pytest
from app.seeds.prompt_templates_seed import seed_prompts
from app.models.llm_extended import PromptTemplate
from sqlalchemy import select

@pytest.mark.asyncio
async def test_seed_creates_all_8_prompts(db_session):
    """Test seed function creates all 8 prompts"""
    # Run seed
    await seed_prompts(db_session)

    # Verify count
    result = await db_session.execute(select(PromptTemplate))
    templates = result.scalars().all()

    assert len(templates) == 8

    # Verify template names
    template_names = [t.template_name for t in templates]
    expected = [
        "article_classification",
        "topic_generation",
        "script_intro",
        "script_news",
        "script_topic",
        "script_main_transition",
        "script_quick_transition",
        "script_outro"
    ]

    for name in expected:
        assert name in template_names

@pytest.mark.asyncio
async def test_seed_idempotent(db_session):
    """Test seed can run multiple times without errors"""
    # Run twice
    await seed_prompts(db_session)
    await seed_prompts(db_session)

    # Should still have 8 prompts (not 16)
    result = await db_session.execute(select(PromptTemplate))
    templates = result.scalars().all()

    assert len(templates) == 8
```

---

### Phase 6: Create Alembic Migration (30min-1h)

**File**: `alembic/versions/YYYY_MM_DD_seed_prompt_templates.py`

```python
"""Seed prompt templates with default prompts

Revision ID: <generated>
Revises: <previous_revision>
Create Date: 2025-10-31

"""
from alembic import op
from sqlalchemy import text
import json


# revision identifiers, used by Alembic.
revision = '<generated>'
down_revision = '<previous_revision>'
branch_labels = None
depends_on = None


def upgrade():
    """Seed prompt_templates with default prompts"""
    conn = op.get_bind()

    # Import prompts from seed file
    # NOTE: Cannot directly import async function, so inline the prompts here
    # OR run synchronously with proper connection

    prompts = [
        # Copy all 8 prompt dictionaries from seed file here
        # ... (see DD-18 Section 16.3 for complete list)
    ]

    for prompt in prompts:
        conn.execute(
            text("""
                INSERT INTO prompt_templates
                (template_name, template_type, description, system_prompt,
                 user_prompt_template, variables, version, is_active)
                VALUES
                (:template_name, :template_type, :description, :system_prompt,
                 :user_prompt_template, :variables::json, :version, 1)
                ON CONFLICT (template_name) DO NOTHING
            """),
            {
                'template_name': prompt['template_name'],
                'template_type': prompt['template_type'],
                'description': prompt['description'],
                'system_prompt': prompt['system_prompt'],
                'user_prompt_template': prompt['user_prompt_template'],
                'variables': json.dumps(prompt['variables']),
                'version': prompt['version']
            }
        )


def downgrade():
    """Remove seeded prompt templates"""
    conn = op.get_bind()

    template_names = [
        'article_classification', 'topic_generation', 'script_intro',
        'script_news', 'script_topic', 'script_main_transition',
        'script_quick_transition', 'script_outro'
    ]

    for name in template_names:
        conn.execute(
            text("DELETE FROM prompt_templates WHERE template_name = :name"),
            {'name': name}
        )
```

#### Test Migration

```bash
# Run migration
alembic upgrade head

# Verify
psql -U postgres -d podforger_dev -c "SELECT COUNT(*) FROM prompt_templates;"
# Expected: 8

# Test rollback
alembic downgrade -1

# Verify
psql -U postgres -d podforger_dev -c "SELECT COUNT(*) FROM prompt_templates;"
# Expected: 0

# Re-apply
alembic upgrade head
```

---

### Phase 7: Testing & Validation (2-3h)

#### Run Full Test Suite

```bash
# All tests
pytest tests/ -v --cov=backend --cov-report=term-missing

# Expected output:
# Total: 20+ passed, 0 failed
# Coverage: 80%+ overall
# Coverage: 95%+ for prompt_template_service.py
```

#### Verify Coverage

```bash
pytest tests/ --cov=backend --cov-report=html
# Open htmlcov/index.html
```

#### Manual Testing

```bash
# Start development server
uvicorn backend.app.main:app --reload

# Test article classification with database prompt
curl -X POST http://localhost:8000/api/v1/classification/jobs \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{"podcast_id": 1, "article_ids": [1, 2, 3]}'

# Expected: Job created, uses database prompts

# Check logs for cache statistics
tail -f logs/app.log | grep "prompt_"
# Expected: "prompt_loaded_from_db", "prompt_cache_hit" events
```

---

### Phase 8: Code Review & Quality (1h)

#### Self-Review Checklist

**Code Quality**:
- [ ] All functions have type hints
- [ ] All public methods have Google-style docstrings
- [ ] No TODO comments
- [ ] No placeholder implementations
- [ ] Consistent naming (snake_case for Python)
- [ ] **NO HARDCODED PROMPTS** (CRITICAL)

**Testing**:
- [ ] 80%+ test coverage verified
- [ ] All 20+ tests passing
- [ ] No skipped tests
- [ ] Edge cases covered (missing template, missing variables, inactive template)

**Service Refactoring**:
- [ ] ArticleClassificationService uses PromptTemplateService
- [ ] TopicDiscoveryService uses PromptTemplateService
- [ ] ScriptGenerationService uses PromptTemplateService (all 6 methods)

**Critical Verification - No Hardcoded Prompts**:
```bash
# MUST return ZERO results
grep -r "f\"\"\"Generate\|f'''Generate\|\"\"\"Generate\|'''Generate" backend/app/services/*.py

# Expected: NO MATCHES
```

#### Run Linting

```bash
ruff check backend/
black --check backend/
mypy backend/

# Fix all issues before proceeding
```

---

## Success Criteria

You are DONE when ALL of the following are true:

**Functional**:
- ✅ PromptTemplateService implemented with in-memory caching
- ✅ ArticleClassificationService uses database prompts
- ✅ TopicDiscoveryService uses database prompts
- ✅ ScriptGenerationService uses database prompts (all 6 methods)
- ✅ Seed file creates all 8 prompts
- ✅ Alembic migration seeds prompts on upgrade

**Testing**:
- ✅ 20+ tests passing
- ✅ 80%+ test coverage (95%+ for PromptTemplateService)
- ✅ No skipped tests
- ✅ Edge cases covered

**Quality**:
- ✅ Type hints on all functions
- ✅ Docstrings on all public methods
- ✅ No TODO comments
- ✅ Linting passes (ruff, black, mypy)
- ✅ Structured logging implemented
- ✅ **NO HARDCODED PROMPTS REMAINING**

**Performance**:
- ✅ First load <10ms (database query)
- ✅ Cache hit <0.5ms (in-memory lookup)
- ✅ Memory overhead <50KB

---

## Common Pitfalls to Avoid

1. **Don't skip TDD**: Write tests FIRST for PromptTemplateService
2. **Don't use global cache**: Cache must be instance variable (`self._cache`), not class variable
3. **Don't forget async**: All `_build_*_prompt()` methods must be `async def`
4. **Don't hardcode prompts**: Verify with grep - NO hardcoded prompts should remain
5. **Don't skip variable validation**: PromptTemplateService must validate all required variables provided
6. **Don't forget `is_active` check**: Inactive templates (is_active=0) should raise ValueError
7. **Don't use Redis or global state**: In-memory cache per service instance only
8. **Don't forget seed idempotence**: Use `ON CONFLICT DO NOTHING` in migration

---

## Time Breakdown

| Phase | Description | Time |
|-------|-------------|------|
| 1 | Verify Dependencies | 15min |
| 2 | TDD - Write Tests FIRST | 2-3h |
| 3 | Implement PromptTemplateService | 2-3h |
| 4 | Refactor Services (3 services) | 2-3h |
| 5 | Create Seed File | 1-2h |
| 6 | Create Alembic Migration | 30min-1h |
| 7 | Testing & Validation | 2-3h |
| 8 | Code Review & Quality | 1h |
| **Total** | | **8-12h** |

---

## References

- **Design Document**: `docs/design/DD-18-Prompts-Enhancements.md` (complete specification, 1500+ lines)
  - Section 5.2: Complete PromptTemplateService implementation
  - Section 5.3: All 8 prompts with variables
  - Section 16.3: Complete seed file with all 8 prompts
- **Database Schema**: `docs/db_datamodel.md` (lines 614-641: prompt_templates)
- **Code Review Prompt**: `docs/prompts/DD-18-Code-Review-Prompt.md` (what reviewer will check)
- **TDD Methodology**: `CLAUDE.md` (80%+ coverage requirement)

---

**Remember**: Quality over speed. NO hardcoded prompts should remain after implementation. Verify with `grep -r "f\"\"\"Generate" backend/app/services/*.py` - MUST return ZERO results.

Good luck! 🚀
