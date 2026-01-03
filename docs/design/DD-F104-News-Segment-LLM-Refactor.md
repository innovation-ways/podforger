# F104 - News Segment LLM Refactor

**Feature ID**: F104
**Version**: 1.0
**Last Updated**: 2026-01-03
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Human
**Workflow**: Workflow A - Full Pipeline (database schema changes + service refactor)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow A - Schema changes required (episode_articles + podforger_config)
- **Agent Responsible**: Design Architect Agent (Phase 1 - Workflow A)
- **Contract-First Development**: No new API endpoints, internal service refactor only
- **Expected Outputs**:
  - This design document
  - Alembic migration for episode_articles.presentation_order
  - Seed SQL for podforger_config + prompt_templates
  - Updated `docs/db_datamodel.md`

**Reference Documents**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A Specification: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`
- Current Script Generation: `backend/app/services/script_generation_service.py`
- Current Prompt Templates: `database/seed/004_prompt_templates.sql`

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Seed Data / Configuration](#4-seed-data--configuration)
5. [Test Requirements](#5-test-requirements)
6. [Security Considerations](#6-security-considerations)
7. [Performance Requirements](#7-performance-requirements)
8. [Implementation Details](#8-implementation-details)
9. [Rollback Plan](#9-rollback-plan)
10. [Acceptance Criteria](#10-acceptance-criteria)
11. [Definition of Done](#11-definition-of-done)

---

## 1. Overview

### Feature Summary

The current news segment generation sends ALL selected articles with their full summaries to a SINGLE LLM call to generate the complete news segment script. This approach has several problems:

1. **Token Limit Issues**: 5+ articles with 1000-word summaries each = 5000+ words of context, plus caster info, production guidelines, and output instructions can exceed LLM context limits
2. **Quality Degradation**: With too much context, the LLM produces diluted, less focused content
3. **Scalability Issues**: Cannot support longer news segments with more articles (e.g., 1-hour news segment)

**F104 Solution**: Refactor to a **multi-LLM call architecture**:

1. **News Intro** (1 LLM call): Quick welcome, introduce host/guest, preview top stories
2. **Individual Articles** (N LLM calls in loop): One focused call per article with contextual transitions
3. **News Outro** (1 LLM call): Wrap-up and transition to next segment

This architecture:
- Enables **dynamic article count** based on segment duration (no hardcoded 5-article limit)
- Provides **focused context** to each LLM call (one article at a time)
- Supports **configurable durations** via `podforger_config` table
- Adds **transition variety** through random style hints
- Tracks **article presentation order** for frontend display

### Feature ID
- **ID**: F104
- **Phase**: Phase 5 (Polish)
- **Priority**: HIGH (improves core content generation quality)
- **Effort Estimate**: Medium (2-4 days)

### Dependencies
- **Depends On**:
  - F103: Article Summarization (article_summary field) - COMPLETED
  - F088: Integrated Classification System - COMPLETED
- **Blocks**:
  - None

### Affected Modules
- [x] Backend (Python/FastAPI)
- [ ] Frontend (Next.js/React) - Display only (article order)
- [x] Database (PostgreSQL)
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Current Implementation**: `backend/app/services/script_generation_service.py`
- **Prompt Templates**: `database/seed/004_prompt_templates.sql`, `database/seed/021_f103_llm_enhancement_config.sql`
- **Database Schema**: `docs/db_datamodel.md` (episode_articles, podforger_config sections)

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2026_01_03_1000_f104_news_segment_refactor.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
1. Add `presentation_order` column to `episode_articles` table to track article display order in news segments
2. Add 4 new configuration entries to `podforger_config` table for news segment timing
3. Add 3 new prompt templates replacing `script_news`

#### Migration SQL (upgrade)
```sql
-- 1. Add presentation_order to episode_articles
ALTER TABLE episode_articles
ADD COLUMN presentation_order INTEGER DEFAULT NULL;

-- Add index for efficient ordering queries
CREATE INDEX idx_episode_articles_presentation_order
ON episode_articles(episode_id, presentation_order)
WHERE presentation_order IS NOT NULL;

-- 2. Insert news configuration values
INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES
    ('news', 'news_article_duration', '90', 'integer',
     'Duration in seconds for each individual news article presentation', true),
    ('news', 'news_intro_duration', '30', 'integer',
     'Duration in seconds for news segment intro', true),
    ('news', 'news_outro_duration', '20', 'integer',
     'Duration in seconds for news segment outro', true),
    ('news', 'news_intro_preview_count', '5', 'integer',
     'Number of top articles to preview in news intro', true)
ON CONFLICT (module, config_key) DO UPDATE
SET config_value = EXCLUDED.config_value,
    description = EXCLUDED.description;

-- 3. Insert new prompt templates (replacing script_news)
INSERT INTO prompt_templates (template_name, template_description, system_prompt_template, user_prompt_template, usage_context, is_active)
VALUES
    ('script_news_intro',
     'News segment intro - welcome, guest introduction, preview top stories',
     'You are a skilled podcast scriptwriter. Generate engaging intro dialogue for a news segment.',
     E'Generate a news segment intro (~{target_duration} seconds, ~{target_words} words).

Available speakers: {caster_info}

Top Stories Preview (titles and brief descriptions):
{preview_articles}

Production Guidelines:
{podcast_llm_instructions}

Create dialogue where hosts:
- Welcome listeners warmly
- Briefly introduce themselves (if applicable)
- Tease the upcoming stories with enthusiasm
- Build anticipation for the news coverage

OUTPUT FORMAT:
Speaker 1: [Welcome and intro]
Speaker 2: [Response or co-host intro]
Speaker 1: [Story preview teaser]
Speaker 2: [Additional story teaser]

REQUIREMENTS:
- Use ONLY "Speaker 1:", "Speaker 2:", etc. labels
- NEVER include caster names in labels
- Pure dialogue only - no stage directions
- Keep energy high and engaging
- This is just the intro - do NOT discuss article details',
     'script_generation', true),

    ('script_news_article',
     'Individual news article discussion - one article at a time with transitions',
     'You are a skilled podcast scriptwriter. Generate focused discussion for a single news story.',
     E'Generate news coverage for ONE article (~{target_duration} seconds, ~{target_words} words).

Available speakers: {caster_info}

{transition_instruction}

ARTICLE TO DISCUSS:
Title: {article_title}
Source: {article_source}
Summary: {article_summary}

Previously covered stories (for context - do NOT repeat):
{previous_articles}

Production Guidelines:
{podcast_llm_instructions}

Create dialogue where hosts:
- {transition_style_instruction}
- Present the key facts from the article
- Provide context and analysis
- Have natural back-and-forth conversation
- Stay focused on THIS article only

OUTPUT FORMAT:
Speaker 1: [Transition and story introduction]
Speaker 2: [Initial reaction or question]
Speaker 1: [Key details from article]
Speaker 2: [Analysis or additional perspective]

REQUIREMENTS:
- Use ONLY "Speaker 1:", "Speaker 2:", etc. labels
- NEVER include caster names in labels
- Pure dialogue only
- Stay factual to the article
- Match personality traits
- Do NOT introduce the podcast (already done in intro)
- Do NOT wrap up the segment (handled in outro)',
     'script_generation', true),

    ('script_news_outro',
     'News segment outro - wrap up covered stories and transition',
     'You are a skilled podcast scriptwriter. Generate a brief outro wrapping up the news segment.',
     E'Generate a news segment outro (~{target_duration} seconds, ~{target_words} words).

Available speakers: {caster_info}

Stories Covered:
{covered_articles}

Production Guidelines:
{podcast_llm_instructions}

Create dialogue where hosts:
- Briefly recap the key stories covered
- Provide a closing thought or reflection
- Transition smoothly to the next segment (or end of show)

OUTPUT FORMAT:
Speaker 1: [Recap and reflection]
Speaker 2: [Additional thought]
Speaker 1: [Transition or closing]

REQUIREMENTS:
- Use ONLY "Speaker 1:", "Speaker 2:", etc. labels
- NEVER include caster names in labels
- Keep it brief - this is just a wrap-up
- Do NOT repeat story details extensively
- Create smooth transition to what comes next',
     'script_generation', true)
ON CONFLICT (template_name) DO UPDATE
SET template_description = EXCLUDED.template_description,
    system_prompt_template = EXCLUDED.system_prompt_template,
    user_prompt_template = EXCLUDED.user_prompt_template,
    is_active = EXCLUDED.is_active;

-- 4. Deactivate old script_news template (keep for reference)
UPDATE prompt_templates
SET is_active = false
WHERE template_name = 'script_news';
```

#### Migration SQL (downgrade)
```sql
-- 1. Remove presentation_order from episode_articles
DROP INDEX IF EXISTS idx_episode_articles_presentation_order;
ALTER TABLE episode_articles DROP COLUMN IF EXISTS presentation_order;

-- 2. Remove news configuration values
DELETE FROM podforger_config
WHERE module = 'news'
AND config_key IN ('news_article_duration', 'news_intro_duration', 'news_outro_duration', 'news_intro_preview_count');

-- 3. Remove new prompt templates
DELETE FROM prompt_templates
WHERE template_name IN ('script_news_intro', 'script_news_article', 'script_news_outro');

-- 4. Reactivate old script_news template
UPDATE prompt_templates
SET is_active = true
WHERE template_name = 'script_news';
```

#### Migration Testing Checklist
- [ ] Migration created in correct directory
- [ ] `upgrade()` function complete and tested
- [ ] `downgrade()` function complete and tested
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)
- [ ] Database state verified after migration

---

### 2.2 Schema Documentation

#### Table: `episode_articles` (Modified)

**Action**: [x] Modified Existing

**New Column**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| presentation_order | INTEGER | YES | NULL | Order in which article is presented in news segment (1-based) |

**New Index**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_episode_articles_presentation_order | (episode_id, presentation_order) | BTREE (partial) | Efficient retrieval of articles in presentation order |

**Notes**:
- `presentation_order` is NULL for articles not used in news segments or for legacy episodes
- Index is partial (WHERE presentation_order IS NOT NULL) for efficiency

---

#### Table: `podforger_config` (New Entries)

**Action**: [ ] New Entries (4 rows)

**New Seed Data**:
| module | config_key | config_value | value_type | description |
|--------|------------|--------------|------------|-------------|
| news | news_article_duration | 90 | integer | Duration in seconds for each individual news article presentation |
| news | news_intro_duration | 30 | integer | Duration in seconds for news segment intro |
| news | news_outro_duration | 20 | integer | Duration in seconds for news segment outro |
| news | news_intro_preview_count | 5 | integer | Number of top articles to preview in news intro |

---

#### Table: `prompt_templates` (New Entries)

**Action**: [ ] New Entries (3 rows) + 1 Deactivation

**New Templates**:
| template_name | usage_context | description |
|---------------|---------------|-------------|
| script_news_intro | script_generation | News segment intro - welcome, preview stories |
| script_news_article | script_generation | Individual news article discussion with transitions |
| script_news_outro | script_generation | News segment outro - wrap up and transition |

**Deactivated Template**:
| template_name | reason |
|---------------|--------|
| script_news | Replaced by multi-template approach (kept for reference) |

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [x] Modified table section (episode_articles)
- [x] Indexes section (new partial index)
- [x] podforger_config seed data section (add 4 new entries)

**Documentation Snippet** (add to episode_articles section):
```markdown
#### Table: `episode_articles`
...existing fields...

| presentation_order     | INTEGER                  | YES      | NULL              | Order in news segment (F104)      |

**Indexes**:
...existing indexes...
- PARTIAL INDEX: `idx_episode_articles_presentation_order` on (episode_id, presentation_order) WHERE presentation_order IS NOT NULL

**Notes**:
- F104: Added `presentation_order` for tracking article order in news segment
```

**Documentation Snippet** (add to podforger_config seed data section):
```markdown
| news    | news_article_duration            | 90    | integer | Duration in seconds for each news article (F104)      |
| news    | news_intro_duration              | 30    | integer | Duration in seconds for news intro (F104)             |
| news    | news_outro_duration              | 20    | integer | Duration in seconds for news outro (F104)             |
| news    | news_intro_preview_count         | 5     | integer | Number of articles to preview in intro (F104)         |
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [ ] No changes needed - existing fixtures work with nullable column
- [ ] Factory methods should optionally set `presentation_order` when testing news segments

#### Test Database Schema Validation
- [ ] Tests run successfully against new schema
- [ ] Test data creation works with new field
- [ ] Existing tests not broken by nullable column

---

## 3. API Changes

### API Changes Required
- [ ] **NO** - No external API changes (internal service refactor only)

**Note**: This is an internal service refactor. The news segment generation is called internally by `EpisodeWorkflowService`. No external API endpoints are added or modified.

**Frontend Impact**: The frontend already displays articles linked to episodes via `episode_articles`. After F104, the frontend should display articles ordered by `presentation_order` (ascending, NULLs last). This is a display-only change.

---

## 4. Seed Data / Configuration

### Seed Data Required
- [x] **YES** - Configuration and prompt templates needed

---

### 4.1 Seed SQL File

#### File Details
- **File Name**: `022_f104_news_segment_refactor.sql`
- **Location**: `database/seed/`

#### Seed SQL Content
```sql
-- F104: News Segment LLM Refactor Seed Data
-- Description: Configuration values and prompt templates for multi-LLM news segment generation
-- Idempotent: Can be run multiple times safely (uses ON CONFLICT)

-- ============================================
-- 1. News Configuration Values
-- ============================================

INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES
    ('news', 'news_article_duration', '90', 'integer',
     'Duration in seconds for each individual news article presentation', true),
    ('news', 'news_intro_duration', '30', 'integer',
     'Duration in seconds for news segment intro', true),
    ('news', 'news_outro_duration', '20', 'integer',
     'Duration in seconds for news segment outro', true),
    ('news', 'news_intro_preview_count', '5', 'integer',
     'Number of top articles to preview in news intro', true)
ON CONFLICT (module, config_key) DO UPDATE
SET config_value = EXCLUDED.config_value,
    description = EXCLUDED.description,
    is_editable = EXCLUDED.is_editable;

-- ============================================
-- 2. Transition Style Options (JSON config)
-- ============================================

INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES
    ('news', 'news_transition_styles',
     '["contrast", "connection", "breaking", "deep_dive", "lighter_note", "geographic", "timeline", "expert_angle"]',
     'json',
     'Available transition styles for variety between news articles', false)
ON CONFLICT (module, config_key) DO UPDATE
SET config_value = EXCLUDED.config_value,
    description = EXCLUDED.description;

-- ============================================
-- 3. News Intro Prompt Template
-- ============================================

INSERT INTO prompt_templates (
    template_name,
    template_description,
    system_prompt_template,
    user_prompt_template,
    usage_context,
    is_active
)
VALUES (
    'script_news_intro',
    'News segment intro - welcome, guest introduction, preview top stories',
    'You are a skilled podcast scriptwriter. Generate engaging intro dialogue for a news segment.',
    E'Generate a news segment intro (~{target_duration} seconds, ~{target_words} words).

Available speakers: {caster_info}

Top Stories Preview (brief titles only):
{preview_articles}

Production Guidelines:
{podcast_llm_instructions}

Create dialogue where hosts:
- Welcome listeners warmly
- Briefly introduce themselves (if this is the start of a show)
- Tease the upcoming stories with enthusiasm
- Build anticipation for the news coverage

OUTPUT FORMAT:
Speaker 1: [Welcome and intro]
Speaker 2: [Response or co-host intro]
Speaker 1: [Story preview teaser]
Speaker 2: [Additional story teaser or excitement]

REQUIREMENTS:
- Use ONLY "Speaker 1:", "Speaker 2:", etc. labels
- NEVER include caster names in labels
- Pure dialogue only - no stage directions or sound effects
- Keep energy high and engaging
- This is just the intro - do NOT discuss article details yet
- Keep it brief and punchy',
    'script_generation',
    true
)
ON CONFLICT (template_name) DO UPDATE
SET template_description = EXCLUDED.template_description,
    system_prompt_template = EXCLUDED.system_prompt_template,
    user_prompt_template = EXCLUDED.user_prompt_template,
    is_active = EXCLUDED.is_active;

-- ============================================
-- 4. Individual News Article Prompt Template
-- ============================================

INSERT INTO prompt_templates (
    template_name,
    template_description,
    system_prompt_template,
    user_prompt_template,
    usage_context,
    is_active
)
VALUES (
    'script_news_article',
    'Individual news article discussion - one article at a time with transitions',
    'You are a skilled podcast scriptwriter. Generate focused discussion for a single news story with natural transitions.',
    E'Generate news coverage for ONE article (~{target_duration} seconds, ~{target_words} words).

Available speakers: {caster_info}

TRANSITION CONTEXT:
{transition_instruction}

ARTICLE TO DISCUSS:
Title: {article_title}
Source: {article_source}
Summary:
{article_summary}

Previously covered stories (for context only - do NOT repeat these):
{previous_articles}

Production Guidelines:
{podcast_llm_instructions}

Create dialogue where hosts:
- Start with a smooth transition from the previous topic
- Present the key facts from the article clearly
- Provide context, analysis, or interesting angles
- Have natural back-and-forth conversation
- Stay focused on THIS article only

OUTPUT FORMAT:
Speaker 1: [{transition_style_hint} transition and story introduction]
Speaker 2: [Initial reaction, question, or insight]
Speaker 1: [Key details and facts from article]
Speaker 2: [Analysis, perspective, or follow-up]
Speaker 1: [Additional context or wrap-up of this story]

REQUIREMENTS:
- Use ONLY "Speaker 1:", "Speaker 2:", etc. labels
- NEVER include caster names in labels
- Pure dialogue only - no stage directions
- Stay factual to the article content
- Match personality traits of speakers
- Do NOT introduce the podcast (already done in intro)
- Do NOT wrap up the entire segment (handled in outro)
- Keep the conversation natural and engaging',
    'script_generation',
    true
)
ON CONFLICT (template_name) DO UPDATE
SET template_description = EXCLUDED.template_description,
    system_prompt_template = EXCLUDED.system_prompt_template,
    user_prompt_template = EXCLUDED.user_prompt_template,
    is_active = EXCLUDED.is_active;

-- ============================================
-- 5. News Outro Prompt Template
-- ============================================

INSERT INTO prompt_templates (
    template_name,
    template_description,
    system_prompt_template,
    user_prompt_template,
    usage_context,
    is_active
)
VALUES (
    'script_news_outro',
    'News segment outro - wrap up covered stories and transition',
    'You are a skilled podcast scriptwriter. Generate a brief outro wrapping up the news segment.',
    E'Generate a news segment outro (~{target_duration} seconds, ~{target_words} words).

Available speakers: {caster_info}

Stories Covered (titles only):
{covered_articles}

Production Guidelines:
{podcast_llm_instructions}

Create dialogue where hosts:
- Briefly acknowledge the stories covered (do NOT repeat details)
- Provide a closing thought, reflection, or takeaway
- Transition smoothly to what comes next

OUTPUT FORMAT:
Speaker 1: [Brief recap acknowledgment]
Speaker 2: [Closing thought or reflection]
Speaker 1: [Smooth transition or sign-off for news segment]

REQUIREMENTS:
- Use ONLY "Speaker 1:", "Speaker 2:", etc. labels
- NEVER include caster names in labels
- Keep it brief - this is just a wrap-up
- Do NOT repeat story details extensively (listeners just heard them)
- Create smooth transition to the next segment
- End on a positive or thoughtful note',
    'script_generation',
    true
)
ON CONFLICT (template_name) DO UPDATE
SET template_description = EXCLUDED.template_description,
    system_prompt_template = EXCLUDED.system_prompt_template,
    user_prompt_template = EXCLUDED.user_prompt_template,
    is_active = EXCLUDED.is_active;

-- ============================================
-- 6. Deactivate Legacy script_news Template
-- ============================================

UPDATE prompt_templates
SET is_active = false,
    template_description = '[DEPRECATED F104] ' || template_description
WHERE template_name = 'script_news'
AND is_active = true;

-- ============================================
-- 7. Headlines-Only Fallback Template
-- ============================================

INSERT INTO prompt_templates (
    template_name,
    template_description,
    system_prompt_template,
    user_prompt_template,
    usage_context,
    is_active
)
VALUES (
    'script_news_headlines',
    'Headlines-only micro-segment when duration is too short for full coverage',
    'You are a skilled podcast scriptwriter. Generate a quick headlines-style news summary.',
    E'Generate a headlines-only news segment (~{target_duration} seconds, ~{target_words} words).

Available speakers: {caster_info}

Headlines to Cover:
{headlines}

Production Guidelines:
{podcast_llm_instructions}

Create BRIEF dialogue where hosts:
- Quickly run through the headlines
- Give ONE sentence per story maximum
- Keep energy high and pace fast
- This is a quick news update, not detailed coverage

OUTPUT FORMAT:
Speaker 1: [Intro and first headline]
Speaker 2: [Quick reaction]
Speaker 1: [Next headline]
Speaker 2: [Quick reaction]
...continue for all headlines...

REQUIREMENTS:
- Use ONLY "Speaker 1:", "Speaker 2:", etc. labels
- Maximum ONE sentence per headline
- Keep pace fast - these are just headlines
- No detailed discussion or analysis',
    'script_generation',
    true
)
ON CONFLICT (template_name) DO UPDATE
SET template_description = EXCLUDED.template_description,
    system_prompt_template = EXCLUDED.system_prompt_template,
    user_prompt_template = EXCLUDED.user_prompt_template,
    is_active = EXCLUDED.is_active;
```

#### Seed Data Testing
- [ ] Seed file is idempotent (uses ON CONFLICT DO UPDATE)
- [ ] Seed file tested manually: `psql -d podforger < database/seed/022_f104_news_segment_refactor.sql`
- [ ] Seed file can be run multiple times without errors
- [ ] Config values appear correctly in database
- [ ] Prompt templates appear correctly in database
- [ ] Legacy `script_news` is deactivated

#### Rollback Seed Data
```sql
-- Rollback F104 seed data if deployment fails
DELETE FROM podforger_config WHERE module = 'news';
DELETE FROM prompt_templates WHERE template_name IN ('script_news_intro', 'script_news_article', 'script_news_outro', 'script_news_headlines');
UPDATE prompt_templates SET is_active = true, template_description = REPLACE(template_description, '[DEPRECATED F104] ', '') WHERE template_name = 'script_news';
```

---

### 4.2 Environment Variables

**No new environment variables required.**

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/services/test_script_generation_service_f104.py`

**Test Cases Required**:

#### Test Case 1: Article Count Calculation
```python
@pytest.mark.parametrize("segment_duration,intro,outro,article_dur,expected", [
    (600, 30, 20, 90, 6),   # 10 min = (600-30-20)/90 = 6.1 -> 6 articles
    (300, 30, 20, 90, 2),   # 5 min = (300-30-20)/90 = 2.7 -> 2 articles
    (120, 30, 20, 90, 0),   # 2 min = (120-30-20)/90 = 0.7 -> 0 articles (headlines mode)
    (3600, 30, 20, 90, 39), # 1 hour = (3600-30-20)/90 = 39.4 -> 39 articles
])
async def test_calculate_article_count(segment_duration, intro, outro, article_dur, expected):
    """Test dynamic article count calculation based on durations"""
    # Arrange
    mock_config = {...}

    # Act
    count = calculate_news_article_count(segment_duration, intro, outro, article_dur)

    # Assert
    assert count == expected
```

#### Test Case 2: News Intro Generation
```python
async def test_generate_news_intro():
    """Test news intro generation with article previews"""
    # Arrange
    articles = [create_mock_article(i) for i in range(5)]
    casters = [create_mock_caster()]

    # Act
    intro_script = await service.generate_news_intro(
        episode_id=1,
        preview_articles=articles[:5],
        casters=casters,
        target_duration_seconds=30
    )

    # Assert
    assert "Speaker 1:" in intro_script
    assert len(intro_script) > 50  # Not empty
```

#### Test Case 3: Individual Article Generation with Transition
```python
@pytest.mark.parametrize("transition_style", [
    "contrast", "connection", "breaking", "deep_dive", "lighter_note"
])
async def test_generate_news_article_with_transitions(transition_style):
    """Test individual article generation with various transition styles"""
    # Arrange
    article = create_mock_article(1)
    previous_titles = ["Previous Story Title"]

    # Act
    script = await service.generate_news_article_script(
        article=article,
        casters=casters,
        previous_articles=previous_titles,
        transition_style=transition_style,
        is_first_article=False,
        target_duration_seconds=90
    )

    # Assert
    assert "Speaker 1:" in script
    assert article.title not in previous_titles  # Doesn't repeat previous
```

#### Test Case 4: News Outro Generation
```python
async def test_generate_news_outro():
    """Test news outro generation with covered articles"""
    # Arrange
    covered_titles = ["Story 1", "Story 2", "Story 3"]

    # Act
    outro_script = await service.generate_news_outro(
        episode_id=1,
        covered_articles=covered_titles,
        casters=casters,
        target_duration_seconds=20
    )

    # Assert
    assert "Speaker 1:" in outro_script
```

#### Test Case 5: Full News Segment Assembly
```python
async def test_generate_news_segment_full_pipeline():
    """Test complete news segment generation with multi-call architecture"""
    # Arrange
    articles = [create_mock_article(i) for i in range(6)]
    segment_duration_minutes = 10

    # Act
    segment = await service.generate_news_segment(
        episode_id=1,
        articles=articles,
        casters=casters,
        target_duration_minutes=segment_duration_minutes
    )

    # Assert
    assert segment.segment_type == SegmentType.NEWS
    assert segment.script_text is not None
    assert "Speaker 1:" in segment.script_text
    # Verify structure: intro + articles + outro
    assert segment.script_text.count("---") >= 2  # Section dividers
```

#### Test Case 6: Headlines-Only Mode (Short Duration)
```python
async def test_generate_news_segment_headlines_only():
    """Test headlines mode when duration too short for full articles"""
    # Arrange
    articles = [create_mock_article(i) for i in range(5)]
    segment_duration_minutes = 1  # Only 60 seconds

    # Act
    segment = await service.generate_news_segment(
        episode_id=1,
        articles=articles,
        casters=casters,
        target_duration_minutes=segment_duration_minutes
    )

    # Assert
    assert segment.segment_type == SegmentType.NEWS
    # Should use headlines template
    assert segment.script_text is not None
```

#### Test Case 7: Article Presentation Order Tracking
```python
async def test_article_presentation_order_saved():
    """Test that presentation_order is saved to episode_articles"""
    # Arrange
    articles = [create_mock_article(i) for i in range(5)]

    # Act
    segment = await service.generate_news_segment(
        episode_id=1,
        articles=articles,
        casters=casters,
        target_duration_minutes=10
    )

    # Assert
    episode_articles = await db.query(EpisodeArticle).filter_by(episode_id=1).all()
    for ea in episode_articles:
        if ea.used_in_segment == "news":
            assert ea.presentation_order is not None
            assert ea.presentation_order >= 1
```

#### Test Case 8: Transition Style Variety
```python
async def test_transition_styles_are_varied():
    """Test that transition styles are randomized for variety"""
    # Arrange
    articles = [create_mock_article(i) for i in range(10)]

    # Act - Generate multiple times
    styles_used = []
    for _ in range(5):
        styles = service._select_transition_styles(len(articles))
        styles_used.extend(styles)

    # Assert - Should have variety (not all the same)
    unique_styles = set(styles_used)
    assert len(unique_styles) >= 3  # At least 3 different styles used
```

#### Test Case 9: Error Handling - LLM Failure
```python
async def test_article_llm_failure_retry_and_skip():
    """Test retry once then skip behavior for LLM failures"""
    # Arrange
    articles = [create_mock_article(i) for i in range(5)]
    # Mock LLM to fail for article 2
    mock_llm.side_effect = [success, LLMError, LLMError, success, success, success, success]

    # Act
    segment = await service.generate_news_segment(
        episode_id=1,
        articles=articles,
        casters=casters,
        target_duration_minutes=10
    )

    # Assert
    assert segment.script_text is not None  # Segment still generated
    # Article 2 should be skipped after retry
```

#### Test Case 10: Config Loading
```python
async def test_load_news_config_from_database():
    """Test that news configuration is loaded from podforger_config"""
    # Arrange - seed config values

    # Act
    config = await service._load_news_config()

    # Assert
    assert config['news_article_duration'] == 90
    assert config['news_intro_duration'] == 30
    assert config['news_outro_duration'] == 20
    assert config['news_intro_preview_count'] == 5
```

**Additional Test Cases**:
- [ ] Test with valid input (happy path) - multiple article counts
- [ ] Test with zero articles (edge case)
- [ ] Test with more articles than calculated count (uses only needed)
- [ ] Test with fewer articles than calculated count (uses all available)
- [ ] Test error handling (LLM failures, retry logic)
- [ ] Test database interactions (presentation_order saving)
- [ ] Test config loading from podforger_config
- [ ] Test prompt template loading

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/services/test_script_generation_f104_integration.py`

**Test Cases Required**:
- [ ] Test full news segment generation with real database
- [ ] Test article selection and ordering with real data
- [ ] Test config retrieval from actual podforger_config table
- [ ] Test prompt template retrieval from actual prompt_templates table
- [ ] Test presentation_order persistence
- [ ] Test with real LLM (mock or Ollama in test mode)

---

### 5.3 Frontend Tests (if applicable)

**Test File**: `frontend/tests/unit/components/episodes/ArticlesList.test.tsx` (if component exists)

**Test Cases Required**:
- [ ] Articles displayed in presentation_order when available
- [ ] Graceful handling when presentation_order is NULL
- [ ] Correct ordering: ascending by presentation_order, NULLs last

---

### 5.4 E2E Tests

**Test File**: `frontend/tests/e2e/specs/news-segment-generation.spec.ts`

**User Flow to Test**:
1. Create a podcast with news segment enabled
2. Trigger episode generation
3. Verify episode has news segment
4. Verify articles are linked with presentation_order
5. Verify frontend displays articles in correct order

**Note**: E2E test for internal service may be limited. Focus on verifying the output (segment exists, articles have order) rather than the generation process.

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: N/A (internal service)
- [x] **Authorization Required**: N/A (internal service)
- [x] **Input Validation**: Article content sanitized before LLM prompt
- [x] **Output Sanitization**: LLM output processed through existing speaker label extraction

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| article_summary | Existing prompt injection detection (F095) |
| article_title | Max 500 chars, sanitize for prompt injection |
| podcast_llm_instructions | Existing prompt injection detection |

**Note**: The existing `PromptInjectionValidator.detect_prompt_injection()` from F095 should be applied to all user-generated content before inclusion in prompts.

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy ORM
- [x] **Prompt Injection Prevention**: Existing F095 detection applies
- [x] **No secrets in prompts**: Prompts only contain article content, not credentials
- [x] **Rate limiting**: Existing episode generation rate limits apply

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Total LLM Calls | N+2 where N=articles | Count LLM invocations |
| Per-Article LLM Time | < 10s | LLM response time |
| Total Segment Generation | < N*15s + 30s | End-to-end timing |
| Memory Usage | No increase | Application monitoring |

---

### 7.1 LLM Call Optimization

**Considerations**:
- Each article generates one LLM call (~5-10 seconds each)
- For 10 articles: ~12 calls total (intro + 10 articles + outro)
- Estimated time: 12 * 8s = ~96 seconds (vs current ~30s for single call)

**Tradeoffs**:
- **Pro**: Better quality, focused output per article
- **Pro**: Supports any segment duration (no token limits)
- **Con**: More LLM calls = higher latency
- **Con**: Potentially higher cost (more tokens total)

**Mitigation**:
- LLM calls are sequential (required for context), no parallelization possible
- Consider adding progress tracking for long generations
- Future: Could batch article calls with smaller context for faster models

---

### 7.2 Database Performance

**Query Optimization**:
- [ ] Single query to fetch all episode_articles with presentation_order
- [ ] Partial index on presentation_order ensures efficient sorting
- [ ] No N+1 queries (articles fetched in single query with joins)

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:
- `backend/app/services/script_generation_service.py` - Major refactor of `generate_news_segment()`
- `backend/app/services/config_service.py` - Add news config loading (if not exists)
- `backend/app/models/topic.py` - Add `presentation_order` to EpisodeArticle model

**Key Changes**:

#### 8.1.1 EpisodeArticle Model Update

```python
# backend/app/models/topic.py

class EpisodeArticle(Base):
    """Articles used in episode generation."""

    __tablename__ = "episode_articles"

    # ... existing fields ...

    # F104: Add presentation order for news segment
    presentation_order = Column(Integer, nullable=True, default=None)
```

#### 8.1.2 Config Service - News Config Loading

```python
# backend/app/services/config_service.py (or script_generation_service.py)

async def get_news_config(db: AsyncSession) -> dict:
    """Load news segment configuration from podforger_config."""
    result = await db.execute(
        select(PodforgerConfig).where(PodforgerConfig.module == "news")
    )
    configs = result.scalars().all()

    config_dict = {}
    for config in configs:
        if config.value_type == "integer":
            config_dict[config.config_key] = int(config.config_value)
        elif config.value_type == "json":
            config_dict[config.config_key] = json.loads(config.config_value)
        else:
            config_dict[config.config_key] = config.config_value

    # Defaults if not in database
    return {
        "news_article_duration": config_dict.get("news_article_duration", 90),
        "news_intro_duration": config_dict.get("news_intro_duration", 30),
        "news_outro_duration": config_dict.get("news_outro_duration", 20),
        "news_intro_preview_count": config_dict.get("news_intro_preview_count", 5),
        "news_transition_styles": config_dict.get("news_transition_styles", [
            "contrast", "connection", "breaking", "deep_dive",
            "lighter_note", "geographic", "timeline", "expert_angle"
        ])
    }
```

#### 8.1.3 ScriptGenerationService - Refactored generate_news_segment()

```python
# backend/app/services/script_generation_service.py

import random
from typing import Optional

# Transition style instructions for LLM prompts
TRANSITION_STYLE_INSTRUCTIONS = {
    "contrast": "Use a contrasting transition (e.g., 'But in completely different news...')",
    "connection": "Connect to the previous story (e.g., 'Speaking of technology...')",
    "breaking": "Treat as breaking/urgent news (e.g., 'This just in...')",
    "deep_dive": "Transition to a deeper analysis (e.g., 'Let's take a closer look at...')",
    "lighter_note": "Shift to a lighter tone (e.g., 'On a lighter note...')",
    "geographic": "Use geographic transition (e.g., 'Meanwhile, across the Atlantic...')",
    "timeline": "Use temporal transition (e.g., 'Earlier this week...')",
    "expert_angle": "Introduce expert perspective (e.g., 'Experts are saying...')"
}


class ScriptGenerationService:

    async def generate_news_segment(
        self,
        episode_id: int,
        articles: list[tuple[RSSArticle, RSSArticleClassification]],
        casters: list[Caster],
        target_duration_minutes: int = 2,
    ) -> EpisodeSegment:
        """
        Generate news segment script using multi-LLM call architecture.

        F104 Refactor:
        - Replaces single LLM call with intro + N articles + outro
        - Dynamic article count based on segment duration
        - Configurable durations from podforger_config
        - Transition variety between articles
        """
        # 1. Load configuration
        news_config = await self._get_news_config()

        # 2. Calculate article count
        segment_duration_seconds = target_duration_minutes * 60
        intro_duration = news_config["news_intro_duration"]
        outro_duration = news_config["news_outro_duration"]
        article_duration = news_config["news_article_duration"]

        available_time = segment_duration_seconds - intro_duration - outro_duration
        calculated_article_count = max(0, available_time // article_duration)

        # 3. Determine articles to use
        actual_article_count = min(calculated_article_count, len(articles))
        selected_articles = articles[:actual_article_count]

        # 4. Check for headlines-only mode (too short for full articles)
        if calculated_article_count == 0:
            return await self._generate_headlines_only_segment(
                episode_id=episode_id,
                articles=articles[:5],  # Top 5 headlines max
                casters=casters,
                target_duration_seconds=segment_duration_seconds
            )

        # 5. Get podcast context
        podcast_llm_instructions = await self._get_podcast_llm_instructions(episode_id)
        caster_info = self._format_casters_for_prompt(casters)

        # 6. Generate intro
        preview_count = min(
            news_config["news_intro_preview_count"],
            len(selected_articles)
        )
        intro_script = await self._generate_news_intro(
            preview_articles=selected_articles[:preview_count],
            caster_info=caster_info,
            podcast_llm_instructions=podcast_llm_instructions,
            target_duration_seconds=intro_duration
        )

        # 7. Generate individual article scripts
        article_scripts = []
        covered_titles = []
        transition_styles = self._select_transition_styles(
            len(selected_articles),
            news_config["news_transition_styles"]
        )

        for idx, (article, classification) in enumerate(selected_articles):
            is_first = (idx == 0)
            transition_style = transition_styles[idx] if not is_first else None
            previous_title = covered_titles[-1] if covered_titles else None

            try:
                article_script = await self._generate_news_article_script(
                    article=article,
                    classification=classification,
                    caster_info=caster_info,
                    podcast_llm_instructions=podcast_llm_instructions,
                    previous_article_title=previous_title,
                    previous_articles_list=covered_titles.copy(),
                    transition_style=transition_style,
                    is_first_article=is_first,
                    target_duration_seconds=article_duration
                )
                article_scripts.append(article_script)
                covered_titles.append(article.title)

                # Update presentation order in database
                await self._update_article_presentation_order(
                    episode_id=episode_id,
                    article_id=article.article_id,
                    presentation_order=idx + 1
                )

            except Exception as e:
                # Retry once
                log.warning(f"LLM call failed for article {article.article_id}, retrying: {e}")
                try:
                    article_script = await self._generate_news_article_script(
                        article=article,
                        classification=classification,
                        caster_info=caster_info,
                        podcast_llm_instructions=podcast_llm_instructions,
                        previous_article_title=previous_title,
                        previous_articles_list=covered_titles.copy(),
                        transition_style=transition_style,
                        is_first_article=is_first,
                        target_duration_seconds=article_duration
                    )
                    article_scripts.append(article_script)
                    covered_titles.append(article.title)

                    await self._update_article_presentation_order(
                        episode_id=episode_id,
                        article_id=article.article_id,
                        presentation_order=idx + 1
                    )
                except Exception as retry_error:
                    # Skip this article after retry failure
                    log.error(f"Skipping article {article.article_id} after retry failure: {retry_error}")
                    continue

        # 8. Generate outro
        outro_script = await self._generate_news_outro(
            covered_articles=covered_titles,
            caster_info=caster_info,
            podcast_llm_instructions=podcast_llm_instructions,
            target_duration_seconds=outro_duration
        )

        # 9. Assemble final script
        full_script = self._assemble_news_segment_script(
            intro_script=intro_script,
            article_scripts=article_scripts,
            outro_script=outro_script
        )

        # 10. Create and save segment
        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_order=await self._get_next_segment_order(episode_id),
            segment_type=SegmentType.NEWS,
            script_text=full_script,
            status="pending"
        )

        self.db.add(segment)
        await self.db.commit()
        await self.db.refresh(segment)

        return segment

    def _select_transition_styles(
        self,
        article_count: int,
        available_styles: list[str]
    ) -> list[str]:
        """
        Select transition styles for each article with variety.
        First article doesn't need transition (comes after intro).
        """
        if article_count <= 1:
            return [None]

        # Shuffle available styles and cycle through them
        styles = available_styles.copy()
        random.shuffle(styles)

        # Ensure we have enough styles (cycle if needed)
        selected = [None]  # First article has no transition
        style_index = 0
        for _ in range(1, article_count):
            selected.append(styles[style_index % len(styles)])
            style_index += 1

        return selected

    async def _generate_news_intro(
        self,
        preview_articles: list[tuple[RSSArticle, RSSArticleClassification]],
        caster_info: str,
        podcast_llm_instructions: str,
        target_duration_seconds: int
    ) -> str:
        """Generate news segment intro with article previews."""
        template = await self._get_prompt_template("script_news_intro")

        # Format preview articles (titles + brief RSS summary)
        preview_text = "\n".join([
            f"- {article.title}: {article.summary[:150]}..."
            for article, _ in preview_articles
        ])

        target_words = (target_duration_seconds / 60) * 150  # 150 words/minute

        prompt = template.user_prompt_template.format(
            target_duration=target_duration_seconds,
            target_words=int(target_words),
            caster_info=caster_info,
            preview_articles=preview_text,
            podcast_llm_instructions=podcast_llm_instructions or "Keep it professional and engaging."
        )

        return await self._call_llm_for_script(
            prompt=prompt,
            system_prompt=template.system_prompt_template,
            casters=[],  # Caster info already in prompt
            context={"segment_type": "news_intro"}
        )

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
        template = await self._get_prompt_template("script_news_article")

        # Build transition instruction
        if is_first_article:
            transition_instruction = "This is the FIRST story - start fresh after the intro."
            transition_style_hint = "Start"
        else:
            transition_instruction = f"Previous story was about: {previous_article_title}"
            transition_style_hint = TRANSITION_STYLE_INSTRUCTIONS.get(
                transition_style,
                "Use a natural transition"
            )

        # Format previous articles for context
        if previous_articles_list:
            previous_text = "\n".join([f"- {title}" for title in previous_articles_list])
        else:
            previous_text = "(This is the first story)"

        target_words = (target_duration_seconds / 60) * 150

        prompt = template.user_prompt_template.format(
            target_duration=target_duration_seconds,
            target_words=int(target_words),
            caster_info=caster_info,
            transition_instruction=transition_instruction,
            transition_style_hint=transition_style_hint,
            transition_style_instruction=transition_style_hint,
            article_title=article.title,
            article_source=article.rss_source.source_name if article.rss_source else "Unknown Source",
            article_summary=classification.article_summary or article.content[:1000],
            previous_articles=previous_text,
            podcast_llm_instructions=podcast_llm_instructions or "Keep it professional and engaging."
        )

        return await self._call_llm_for_script(
            prompt=prompt,
            system_prompt=template.system_prompt_template,
            casters=[],
            context={"segment_type": "news_article", "article_id": article.article_id}
        )

    async def _generate_news_outro(
        self,
        covered_articles: list[str],
        caster_info: str,
        podcast_llm_instructions: str,
        target_duration_seconds: int
    ) -> str:
        """Generate news segment outro."""
        template = await self._get_prompt_template("script_news_outro")

        covered_text = "\n".join([f"- {title}" for title in covered_articles])
        target_words = (target_duration_seconds / 60) * 150

        prompt = template.user_prompt_template.format(
            target_duration=target_duration_seconds,
            target_words=int(target_words),
            caster_info=caster_info,
            covered_articles=covered_text,
            podcast_llm_instructions=podcast_llm_instructions or "Keep it professional and engaging."
        )

        return await self._call_llm_for_script(
            prompt=prompt,
            system_prompt=template.system_prompt_template,
            casters=[],
            context={"segment_type": "news_outro"}
        )

    async def _generate_headlines_only_segment(
        self,
        episode_id: int,
        articles: list[tuple[RSSArticle, RSSArticleClassification]],
        casters: list[Caster],
        target_duration_seconds: int
    ) -> EpisodeSegment:
        """Generate headlines-only segment when duration is too short."""
        template = await self._get_prompt_template("script_news_headlines")

        podcast_llm_instructions = await self._get_podcast_llm_instructions(episode_id)
        caster_info = self._format_casters_for_prompt(casters)

        headlines_text = "\n".join([
            f"- {article.title}"
            for article, _ in articles
        ])

        target_words = (target_duration_seconds / 60) * 150

        prompt = template.user_prompt_template.format(
            target_duration=target_duration_seconds,
            target_words=int(target_words),
            caster_info=caster_info,
            headlines=headlines_text,
            podcast_llm_instructions=podcast_llm_instructions or "Keep it professional and engaging."
        )

        script = await self._call_llm_for_script(
            prompt=prompt,
            system_prompt=template.system_prompt_template,
            casters=casters,
            context={"segment_type": "news_headlines", "episode_id": episode_id}
        )

        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_order=await self._get_next_segment_order(episode_id),
            segment_type=SegmentType.NEWS,
            script_text=script,
            status="pending"
        )

        self.db.add(segment)
        await self.db.commit()
        await self.db.refresh(segment)

        return segment

    def _assemble_news_segment_script(
        self,
        intro_script: str,
        article_scripts: list[str],
        outro_script: str
    ) -> str:
        """Assemble all script parts into single news segment script."""
        parts = [intro_script]
        parts.extend(article_scripts)
        parts.append(outro_script)

        # Join with clear section markers (for debugging/reference)
        return "\n\n".join(parts)

    async def _update_article_presentation_order(
        self,
        episode_id: int,
        article_id: int,
        presentation_order: int
    ) -> None:
        """Update the presentation_order for an episode_article."""
        await self.db.execute(
            update(EpisodeArticle)
            .where(
                EpisodeArticle.episode_id == episode_id,
                EpisodeArticle.article_id == article_id
            )
            .values(
                presentation_order=presentation_order,
                used_in_segment="news"
            )
        )
        await self.db.commit()

    async def _get_news_config(self) -> dict:
        """Load news configuration from podforger_config table."""
        result = await self.db.execute(
            select(PodforgerConfig).where(PodforgerConfig.module == "news")
        )
        configs = result.scalars().all()

        config_dict = {}
        for config in configs:
            if config.value_type == "integer":
                config_dict[config.config_key] = int(config.config_value)
            elif config.value_type == "json":
                config_dict[config.config_key] = json.loads(config.config_value)
            else:
                config_dict[config.config_key] = config.config_value

        return {
            "news_article_duration": config_dict.get("news_article_duration", 90),
            "news_intro_duration": config_dict.get("news_intro_duration", 30),
            "news_outro_duration": config_dict.get("news_outro_duration", 20),
            "news_intro_preview_count": config_dict.get("news_intro_preview_count", 5),
            "news_transition_styles": config_dict.get("news_transition_styles", [
                "contrast", "connection", "breaking", "deep_dive",
                "lighter_note", "geographic", "timeline", "expert_angle"
            ])
        }
```

---

### 8.2 Frontend Implementation

**Minimal changes required** - display articles in `presentation_order`:

**File**: `frontend/lib/api/episodes.ts` (or relevant component)

When fetching episode articles, sort by `presentation_order` ascending (NULLs last):

```typescript
// Sort articles by presentation order for display
const sortedArticles = articles.sort((a, b) => {
  if (a.presentation_order === null && b.presentation_order === null) return 0;
  if (a.presentation_order === null) return 1;
  if (b.presentation_order === null) return -1;
  return a.presentation_order - b.presentation_order;
});
```

---

### 8.3 TDD Implementation Workflow

**Step 1: RED** - Write failing tests first (see Section 5.1)

**Step 2: GREEN** - Implement minimal code to pass:
1. Add `presentation_order` to EpisodeArticle model
2. Implement `_get_news_config()`
3. Implement individual script generation methods
4. Implement `generate_news_segment()` refactor
5. Run tests - verify pass

**Step 3: REFACTOR** - Improve code quality:
1. Extract transition logic to separate method
2. Add comprehensive error handling
3. Add logging/observability
4. Optimize database queries

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [ ] News segment generation produces empty scripts
- [ ] LLM costs increase by >200%
- [ ] Episode generation time exceeds acceptable limits
- [ ] Quality of generated scripts is significantly worse

---

### 9.1 Rollback Steps

**Step 1: Reactivate Legacy Template**
```sql
UPDATE prompt_templates SET is_active = true WHERE template_name = 'script_news';
UPDATE prompt_templates SET is_active = false WHERE template_name IN ('script_news_intro', 'script_news_article', 'script_news_outro');
```

**Step 2: Revert Code**
```bash
git revert <F104-commit-sha>
git push origin main
```

**Step 3: Rollback Database Migration**
```bash
cd backend && alembic downgrade -1
alembic current  # Verify rollback
```

**Step 4: Verify Application**
```bash
# Test news segment generation with legacy approach
pytest backend/tests/unit/services/test_script_generation_service.py -v
```

---

### 9.2 Rollback Testing
- [ ] Rollback procedure documented above
- [ ] Rollback tested in staging environment
- [ ] Legacy `script_news` template preserved for easy rollback
- [ ] Team notified of rollback procedure

---

## 10. Acceptance Criteria

### Functional Criteria
- [ ] News segment generates using multi-LLM call architecture
- [ ] Article count is dynamically calculated from segment duration
- [ ] Each article has contextual transition (not repetitive)
- [ ] Articles are tracked with `presentation_order`
- [ ] Frontend displays articles in presentation order
- [ ] Headlines-only mode works for very short segments
- [ ] Error handling retries once then skips failed articles

### Technical Criteria
- [ ] All configuration loaded from `podforger_config` table
- [ ] All prompts loaded from `prompt_templates` table
- [ ] No hardcoded article limits
- [ ] Database migration works (upgrade + downgrade)
- [ ] Seed data is idempotent

### Testing Criteria
- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] Test coverage >= 85%
- [ ] Manual testing of news segment generation completed

---

## 11. Definition of Done

### Code Quality
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85% (verified with coverage report)
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation
- [ ] This design document complete
- [ ] DB changes documented in `docs/db_datamodel.md`
- [ ] `CLAUDE.md` updated (if new patterns)
- [ ] Code comments for complex logic
- [ ] Docstrings for all public functions

### Database
- [ ] Alembic migration created and tested
- [ ] Migration rollback (`downgrade`) tested
- [ ] `docs/db_datamodel.md` updated with new schema
- [ ] Seed data created and tested

### Code Review
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH)
- [ ] All review issues resolved

### Deployment Ready
- [ ] Feature works locally
- [ ] Rollback procedure documented and tested
- [ ] Performance acceptable (generation time reasonable)

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F104-backend-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F104-code-review-prompt.md`
- **Agent Launch**: `docs/prompts/F104-agent-launch.md`
- **Implementation Report**: `docs/reports/F104-implementation-report.md` (generated)
- **Code Review Report**: `docs/reports/F104-code-review-report.md` (generated)

### Related Features
- **Depends On**: F103 (Article Summarization), F088 (Integrated Classification)
- **Blocks**: None
- **Related**: F090 (TTS Architecture), F095 (Prompt Injection Detection)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F104-news-segment-llm-refactor`
- **Git Commits**: TBD

---

**Document End**
