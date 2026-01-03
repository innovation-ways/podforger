# Implementation Prompt: F104 - News Segment LLM Refactor

**Feature ID**: F104
**Design Document**: `docs/design/DD-F104-News-Segment-LLM-Refactor.md`
**Target Agent**: AI Backend Implementation Agent
**Created**: 2026-01-03
**Workflow**: Workflow A - Phase 3 (Implementation)

---

## Mission

You are an **AI Developer Agent** implementing feature F104 - News Segment LLM Refactor.

**READ THESE DOCUMENTS COMPLETELY BEFORE STARTING**:
1. Design Document: `docs/design/DD-F104-News-Segment-LLM-Refactor.md`
2. PodForger Guidelines: `CLAUDE.md`
3. AI Development Guideline: `docs/AI_DEVELOPMENT_GUIDELINE.md`
4. Current Implementation: `backend/app/services/script_generation_service.py`
5. Database Schema: `docs/db_datamodel.md`

---

## Feature Summary

Refactor news segment generation from a **single LLM call** (all articles at once) to a **multi-LLM call architecture**:

1. **News Intro** (1 call): Welcome, host intro, preview top stories
2. **Individual Articles** (N calls in loop): One focused call per article with contextual transitions
3. **News Outro** (1 call): Wrap-up and transition

**Key Changes**:
- Dynamic article count based on `segment_duration / news_article_duration`
- Configurable durations via `podforger_config` table
- Random transition styles for variety between articles
- Track `presentation_order` in `episode_articles` table
- Headlines-only fallback for very short segments

---

## Implementation Steps

### Step 1: Create Feature Branch
```bash
git checkout -b feature/F104-news-segment-llm-refactor
```

---

### Step 2: Database Migration

**File**: `backend/alembic/versions/2026_01_03_1000_f104_news_segment_refactor.py`

Create the Alembic migration with:

1. **Add column to episode_articles**:
   ```sql
   ALTER TABLE episode_articles ADD COLUMN presentation_order INTEGER DEFAULT NULL;
   CREATE INDEX idx_episode_articles_presentation_order ON episode_articles(episode_id, presentation_order) WHERE presentation_order IS NOT NULL;
   ```

2. **Downgrade must reverse all changes**

**Test Migration**:
```bash
cd backend
alembic upgrade head
alembic downgrade -1
alembic upgrade head
```

---

### Step 3: Seed Data

**File**: `database/seed/022_f104_news_segment_refactor.sql`

Create idempotent seed file with:
1. 4 news configuration entries in `podforger_config`
2. Transition styles JSON config
3. 3 new prompt templates (intro, article, outro)
4. 1 headlines fallback template
5. Deactivate legacy `script_news` template

**See design document Section 4 for complete SQL.**

**Test Seed**:
```bash
psql -U podforger -d podforger < database/seed/022_f104_news_segment_refactor.sql
# Run twice to verify idempotency
psql -U podforger -d podforger < database/seed/022_f104_news_segment_refactor.sql
```

---

### Step 4: Update EpisodeArticle Model

**File**: `backend/app/models/topic.py`

Add the `presentation_order` column to `EpisodeArticle`:

```python
class EpisodeArticle(Base):
    """Articles used in episode generation."""

    __tablename__ = "episode_articles"

    # ... existing fields ...

    # F104: Presentation order in news segment
    presentation_order = Column(Integer, nullable=True, default=None)
```

---

### Step 5: Write Unit Tests (RED Phase)

**File**: `backend/tests/unit/services/test_script_generation_service_f104.py`

Write tests BEFORE implementation for:

1. `test_calculate_article_count` - Various duration scenarios
2. `test_generate_news_intro` - Intro with article previews
3. `test_generate_news_article_with_transitions` - Per-article generation
4. `test_generate_news_outro` - Outro generation
5. `test_generate_news_segment_full_pipeline` - Complete flow
6. `test_generate_news_segment_headlines_only` - Short duration fallback
7. `test_article_presentation_order_saved` - Order tracking
8. `test_transition_styles_are_varied` - Transition variety
9. `test_article_llm_failure_retry_and_skip` - Error handling
10. `test_load_news_config_from_database` - Config loading

**Run tests to verify they FAIL**:
```bash
cd backend
pytest tests/unit/services/test_script_generation_service_f104.py -v
# All tests should FAIL (not implemented yet)
```

---

### Step 6: Implement ScriptGenerationService Refactor (GREEN Phase)

**File**: `backend/app/services/script_generation_service.py`

Implement these new/modified methods:

#### 6.1 Transition Style Constants
```python
TRANSITION_STYLE_INSTRUCTIONS = {
    "contrast": "Use a contrasting transition (e.g., 'But in completely different news...')",
    "connection": "Connect to the previous story (e.g., 'Speaking of technology...')",
    # ... see design doc for full list
}
```

#### 6.2 `_get_news_config()` - Load configuration
```python
async def _get_news_config(self) -> dict:
    """Load news configuration from podforger_config table."""
    # Query podforger_config where module='news'
    # Return dict with defaults if not found
```

#### 6.3 `_select_transition_styles()` - Variety selection
```python
def _select_transition_styles(self, article_count: int, available_styles: list[str]) -> list[str]:
    """Select varied transition styles for articles."""
    # First article: None (after intro)
    # Others: random from available styles
```

#### 6.4 `_generate_news_intro()` - Intro generation
```python
async def _generate_news_intro(
    self,
    preview_articles: list[tuple],
    caster_info: str,
    podcast_llm_instructions: str,
    target_duration_seconds: int
) -> str:
    """Generate news segment intro with article previews."""
    # Load script_news_intro template
    # Format with preview articles (titles + brief summary)
    # Call LLM
```

#### 6.5 `_generate_news_article_script()` - Per-article generation
```python
async def _generate_news_article_script(
    self,
    article: RSSArticle,
    classification: RSSArticleClassification,
    caster_info: str,
    podcast_llm_instructions: str,
    previous_article_title: Optional[str],
    previous_articles_list: list[str],
    transition_style: Optional[str],
    is_first_article: bool,
    target_duration_seconds: int
) -> str:
    """Generate script for individual news article with transition."""
    # Load script_news_article template
    # Build transition instruction based on style
    # Include previous articles for context (avoid repetition)
    # Call LLM
```

#### 6.6 `_generate_news_outro()` - Outro generation
```python
async def _generate_news_outro(
    self,
    covered_articles: list[str],
    caster_info: str,
    podcast_llm_instructions: str,
    target_duration_seconds: int
) -> str:
    """Generate news segment outro."""
    # Load script_news_outro template
    # Include list of covered article titles
    # Call LLM
```

#### 6.7 `_generate_headlines_only_segment()` - Short duration fallback
```python
async def _generate_headlines_only_segment(
    self,
    episode_id: int,
    articles: list[tuple],
    casters: list[Caster],
    target_duration_seconds: int
) -> EpisodeSegment:
    """Generate headlines-only segment when duration too short."""
    # Load script_news_headlines template
    # Generate quick headlines script
    # Save and return segment
```

#### 6.8 `_update_article_presentation_order()` - Order tracking
```python
async def _update_article_presentation_order(
    self,
    episode_id: int,
    article_id: int,
    presentation_order: int
) -> None:
    """Update presentation_order for episode_article."""
    # UPDATE episode_articles SET presentation_order=?, used_in_segment='news'
```

#### 6.9 `_assemble_news_segment_script()` - Script assembly
```python
def _assemble_news_segment_script(
    self,
    intro_script: str,
    article_scripts: list[str],
    outro_script: str
) -> str:
    """Assemble all script parts into single news segment."""
    # Join intro + all articles + outro with newlines
```

#### 6.10 Refactor `generate_news_segment()` - Main method
```python
async def generate_news_segment(
    self,
    episode_id: int,
    articles: list[tuple[RSSArticle, RSSArticleClassification]],
    casters: list[Caster],
    target_duration_minutes: int = 2,
) -> EpisodeSegment:
    """
    F104: Multi-LLM call architecture for news segment.

    1. Load configuration
    2. Calculate article count from duration
    3. Check for headlines-only mode
    4. Generate intro (1 LLM call)
    5. Generate each article (N LLM calls with retry)
    6. Generate outro (1 LLM call)
    7. Assemble and save segment
    """
```

**Run tests to verify they PASS**:
```bash
pytest tests/unit/services/test_script_generation_service_f104.py -v
# All tests should PASS now
```

---

### Step 7: Write Integration Tests

**File**: `backend/tests/integration/services/test_script_generation_f104_integration.py`

Write integration tests for:
1. Full news segment generation with real database
2. Config loading from actual `podforger_config`
3. Template loading from actual `prompt_templates`
4. Presentation order persistence verification

```bash
pytest tests/integration/services/test_script_generation_f104_integration.py -v
```

---

### Step 8: Verify Test Coverage

```bash
cd backend
pytest --cov=app/services/script_generation_service --cov-report=term-missing tests/
# Must be >= 85% coverage
```

---

### Step 9: Run Linting and Type Checking

```bash
cd backend
ruff check app/services/script_generation_service.py
mypy app/services/script_generation_service.py
```

---

### Step 10: Run Security Scan

```bash
bandit -r backend/app/ -ll
# No HIGH or CRITICAL issues allowed
```

---

### Step 11: Update Documentation

#### Update `docs/db_datamodel.md`:
- Add `presentation_order` field to `episode_articles` section
- Add partial index documentation
- Add 4 new `podforger_config` entries to seed data section

---

### Step 12: Commit Changes

```bash
git add .
git commit -m "Implement F104: News Segment LLM Refactor

- Add presentation_order column to episode_articles
- Add news configuration to podforger_config (4 entries)
- Add 4 new prompt templates (intro, article, outro, headlines)
- Deactivate legacy script_news template
- Refactor generate_news_segment() to multi-call architecture
- Dynamic article count based on segment duration
- Random transition styles for variety
- Retry once then skip on LLM failures
- Headlines-only fallback for short segments
- Update docs/db_datamodel.md

Tests: 85%+ coverage, all passing"
```

---

## Critical Requirements Checklist

### Database Changes
- [ ] Alembic migration created: `2026_01_03_1000_f104_news_segment_refactor.py`
- [ ] `upgrade()` adds `presentation_order` column and index
- [ ] `downgrade()` removes column and index
- [ ] Migration tested: `alembic upgrade head` succeeds
- [ ] Rollback tested: `alembic downgrade -1` succeeds
- [ ] `docs/db_datamodel.md` updated with new column

### Seed Data
- [ ] Seed file created: `database/seed/022_f104_news_segment_refactor.sql`
- [ ] Seed is idempotent (ON CONFLICT handling)
- [ ] Seed tested: runs twice without errors
- [ ] 4 config entries in `podforger_config`
- [ ] 4 prompt templates in `prompt_templates`
- [ ] Legacy `script_news` deactivated

### Code Implementation
- [ ] `EpisodeArticle.presentation_order` added to model
- [ ] `_get_news_config()` loads from database
- [ ] `_generate_news_intro()` implemented
- [ ] `_generate_news_article_script()` implemented with transitions
- [ ] `_generate_news_outro()` implemented
- [ ] `_generate_headlines_only_segment()` implemented
- [ ] `_select_transition_styles()` provides variety
- [ ] `_update_article_presentation_order()` saves order
- [ ] `generate_news_segment()` refactored to multi-call
- [ ] Error handling: retry once, then skip

### Testing
- [ ] Unit tests written BEFORE implementation (TDD)
- [ ] All unit tests pass (100%)
- [ ] Integration tests written and pass
- [ ] Test coverage >= 85%
- [ ] No linting errors (ruff clean)
- [ ] No type errors (mypy clean)
- [ ] No security issues (bandit clean)

---

## DO NOT

- Skip writing tests (TDD is MANDATORY)
- Hardcode article limits (use config)
- Hardcode durations (use config)
- Hardcode transition styles (use config)
- Leave TODO comments
- Skip database migration
- Skip seed data
- Skip updating `docs/db_datamodel.md`
- Break existing tests

---

## Implementation Report

When complete, generate implementation report at:
`docs/reports/F104-implementation-report.md`

Include:
- What was implemented
- Files created/modified
- Database changes made
- Test coverage achieved
- Any decisions or deviations from design
- Any blockers encountered

---

## Success Criteria

- All tests pass (100% pass rate)
- Test coverage >= 85%
- No linting/type errors
- No security issues
- Migration works (upgrade + downgrade)
- Seed data is idempotent
- News segment generates with multi-call architecture
- Articles have presentation_order set
- Transition styles are varied

---

**Implementation Prompt End**
