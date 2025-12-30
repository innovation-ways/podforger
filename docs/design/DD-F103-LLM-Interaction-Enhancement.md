# F103 - LLM Interaction Enhancement

**Feature ID**: F103
**Version**: 1.0
**Last Updated**: 2025-12-30
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Human
**Workflow**: Workflow A - Full Pipeline (contract/schema changes)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow A - Full Pipeline (9 phases)
- **Agent Responsible**: Design Architect Agent (Phase 1)
- **Contract-First Development**: Database schema changes required
- **Expected Outputs**:
  - This design document
  - Alembic migration for `article_summary` column
  - Updated `docs/db_datamodel.md`
  - Updated prompt templates in seed files
  - New summarization task in episode pipeline

**Reference Documents**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A Specification: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`
- Agent Prompts: `docs/prompts/agents/`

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

F103 enhances LLM interactions in the podcast generation pipeline to fix critical bugs and improve script quality:

1. **BUG FIX - Article Selection Mismatch**: Currently, script generation re-selects articles instead of using already-linked `episode_articles`. This causes the script content to discuss completely different articles than what's associated with the episode.

2. **BUG FIX - Tavily Research Not Used**: The Tavily research service exists but is never called during episode generation. Topic scripts use RSS articles instead of Tavily search results.

3. **ENHANCEMENT - Article Summarization**: Add a new summarization step that creates podcast-tailored summaries of articles AFTER classification, during episode generation. These summaries provide better context to the script LLM than truncated raw content.

4. **ENHANCEMENT - Prompt Improvements**: Update prompt templates to include podcast context (title, description, current date, `description_llm`), RSS source attribution, and ensure ALL articles are discussed.

### Feature ID
- **ID**: F103
- **Phase**: Phase 5 (Polish)
- **Priority**: HIGH
- **Effort Estimate**: Large (5+ days)

### Dependencies
- **Depends On**:
  - F086: Tavily Integration (completed - infrastructure exists)
  - F088: Integrated Classification System (completed)
- **Blocks**: None

### Affected Modules
Check all that apply:
- [x] Backend (Python/FastAPI)
- [ ] Frontend (Next.js/React)
- [x] Database (PostgreSQL)
- [ ] TTS Service
- [x] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Investigation Source**: Episode 214 analysis showing article mismatch
- **Database Schema**: `docs/db_datamodel.md` (rss_article_classifications table)
- **Prompt Templates**: `database/seed/004_prompt_templates.sql`

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified (complete sections below)

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2025_12_30_1000_f103_article_summary.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
Add `article_summary` column to `rss_article_classifications` table to store LLM-generated summaries tailored to the podcast context. This column stores a comprehensive but concise summary (max ~1000 words configurable) that the script generation LLM can use instead of truncated raw content.

#### Migration SQL (upgrade)
```sql
-- Add article_summary column to rss_article_classifications
ALTER TABLE rss_article_classifications
ADD COLUMN article_summary TEXT DEFAULT NULL;

-- Add index for efficient lookup of classified articles with summaries
CREATE INDEX idx_rss_article_classifications_has_summary
ON rss_article_classifications(podcast_id, article_id)
WHERE article_summary IS NOT NULL;

-- Add comment for documentation
COMMENT ON COLUMN rss_article_classifications.article_summary IS
'LLM-generated summary of article content, tailored to podcast context (description_llm, content_areas). Max ~1000 words configurable via podforger_config.';
```

#### Migration SQL (downgrade)
```sql
-- Remove index first
DROP INDEX IF EXISTS idx_rss_article_classifications_has_summary;

-- Remove column
ALTER TABLE rss_article_classifications DROP COLUMN IF EXISTS article_summary;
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

#### Tables Modified

**Table Name**: `rss_article_classifications`

**Action**: [x] Modified Existing

**New Field**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| article_summary | TEXT | YES | NULL | LLM-generated summary tailored to podcast context |

**Indexes Added**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_rss_article_classifications_has_summary | (podcast_id, article_id) WHERE article_summary IS NOT NULL | Partial BTREE | Efficient lookup of articles with summaries |

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [ ] Table count in header (NO change - no new tables)
- [ ] Modified table section (`rss_article_classifications`)

**Documentation Snippet** (add to existing `rss_article_classifications` section):
```markdown
### 4.3 rss_article_classifications (UPDATED F103)

[Existing description...]

**Fields:**
- classification_id (SERIAL, PRIMARY KEY)
- article_id (INTEGER, NOT NULL, FK → rss_articles.article_id)
- podcast_id (INTEGER, NOT NULL, FK → podcasts.podcast_id)
- is_relevant (BOOLEAN, NOT NULL)
- confidence_score (INTEGER, NOT NULL) - 0-100
- reasoning_snippet (TEXT) - Brief LLM reasoning
- extracted_topics (TEXT[]) - Array of extracted topic keywords
- sentiment_score (INTEGER) - 0-100
- **article_summary (TEXT, NULL) - F103: LLM-generated summary tailored to podcast context. Max ~1000 words configurable.**
- llm_config_id (INTEGER, FK → llm_configurations.llm_config_id)
- classification_job_id (INTEGER, FK → classification_jobs.job_id)
- created_date (TIMESTAMP)

**Indexes:**
- idx_rss_article_classifications_podcast_article (podcast_id, article_id)
- idx_rss_article_classifications_confidence (podcast_id, confidence_score DESC)
- **idx_rss_article_classifications_has_summary (podcast_id, article_id) WHERE article_summary IS NOT NULL - F103**
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [ ] Test fixtures updated to include `article_summary` field (nullable, so existing fixtures work)
- [ ] Test data factories may need update for articles WITH summaries

#### Test Database Schema Validation
- [ ] Tests run successfully against new schema
- [ ] Test data creation works with new field
- [ ] Existing tests pass (column is nullable)

---

## 3. API Changes

### API Changes Required
- [ ] **NO** - No API endpoint changes (internal service changes only)

This feature only modifies internal services and the task queue pipeline. No new endpoints are added.

---

## 4. Seed Data / Configuration

### Seed Data Required
- [x] **YES** - Seed data and configuration needed

---

### 4.1 Configuration Seed (podforger_config)

#### File Details
- **File Name**: `021_f103_llm_enhancement_config.sql`
- **Location**: `database/seed/`

#### Seed SQL Content
```sql
-- F103: LLM Interaction Enhancement Configuration
-- Description: Configuration for article summarization and prompt enhancements
-- Idempotent: Can be run multiple times safely

-- Max article summary size (in words)
INSERT INTO podforger_config (module, config_key, config_value, value_type, description)
VALUES (
    'classification',
    'max_article_summary_size',
    '1000',
    'integer',
    'F103: Maximum word count for article summaries generated during episode creation'
)
ON CONFLICT (module, config_key) DO UPDATE
SET config_value = EXCLUDED.config_value,
    description = EXCLUDED.description;
```

---

### 4.2 Prompt Template Updates

#### File Details
- **File Name**: Update existing `004_prompt_templates.sql`
- **Location**: `database/seed/`

#### New Prompt Template: `article_summarize`
```sql
-- F103: Article Summarization Prompt Template
INSERT INTO prompt_templates (
    template_name,
    template_type,
    description,
    system_prompt,
    user_prompt_template,
    variables,
    version,
    is_active
)
VALUES (
    'article_summarize',
    'summarization',
    'F103: Generate podcast-tailored summary of an article for script generation',
    'You are an expert content summarizer for podcast production. Your task is to create concise, informative summaries that capture the key information while being relevant to the target podcast''s focus.',
    E'Summarize this article for a podcast episode.\n\n**Podcast Context:**\n- Title: {podcast_title}\n- Description: {podcast_description}\n- Focus Areas: {content_areas}\n- Editorial Guidelines: {description_llm}\n\n**Article to Summarize:**\n- Title: {article_title}\n- Source: {source_name}\n- Published: {published_date}\n- Content:\n{article_content}\n\n**Requirements:**\n- Summary MUST be no longer than {max_words} words\n- Focus on facts, data, and key insights relevant to the podcast''s focus areas\n- Include specific details that can be discussed (names, numbers, dates, quotes)\n- Highlight the most newsworthy or discussion-worthy aspects\n- Maintain journalistic accuracy - do not add information not in the source\n- Structure: Lead with the most important point, then supporting details\n\n**Output:** Provide ONLY the summary text, no headers or formatting.',
    '{"podcast_title": "string", "podcast_description": "string", "content_areas": "string", "description_llm": "string", "article_title": "string", "source_name": "string", "published_date": "string", "article_content": "string", "max_words": "integer"}',
    1,
    1
)
ON CONFLICT (template_name) DO UPDATE
SET user_prompt_template = EXCLUDED.user_prompt_template,
    system_prompt = EXCLUDED.system_prompt,
    description = EXCLUDED.description,
    variables = EXCLUDED.variables;
```

#### Updated Prompt Template: `script_news`
```sql
-- F103: Enhanced News Script Prompt Template
UPDATE prompt_templates
SET user_prompt_template = E'Generate a news summary segment for the podcast.\n\n**Podcast Information:**\n- Title: {podcast_title}\n- Description: {podcast_description}\n- Today''s Date: {current_date}\n- Editorial Guidelines: {description_llm}\n\n**Segment Parameters:**\n- Target Duration: {target_duration} minutes (~{target_words} words)\n\n**Available Speakers:**\n{caster_info}\n\n**News Articles to Discuss:**\n(You MUST discuss ALL of these articles - do not skip any)\n{articles_text}\n\n**Script Requirements:**\n1. Discuss EVERY article listed above - each article should get meaningful coverage\n2. Provide context, analysis, and natural back-and-forth conversation\n3. Reference specific facts from the articles\n4. Match the personality traits of each speaker\n\n**CRITICAL OUTPUT FORMAT - You MUST follow this EXACTLY:**\nSpeaker 1: [Opens with first story]\nSpeaker 2: [Response or additional insight]\nSpeaker 1: [Transitions to next story]\n...\n\n**STRICT REQUIREMENTS:**\n- Use ONLY "Speaker 1:", "Speaker 2:", "Speaker 3:" labels\n- NEVER include caster names in the output (e.g., "Alex:", "Sam:") unless the name is part of the spoken dialogue\n- No stage directions, no sound effects\n- Pure dialogue only\n- Keep factual to the articles. Natural conversation style\n- Match the personality traits of each speaker',
    description = 'F103: Enhanced news segment script generation with full podcast context and mandatory article coverage'
WHERE template_name = 'script_news';
```

#### Updated Prompt Template: `script_topic`
```sql
-- F103: Enhanced Topic Script Prompt Template
UPDATE prompt_templates
SET user_prompt_template = E'Generate a deep-dive discussion about: "{topic_title}"\n\n**Podcast Information:**\n- Title: {podcast_title}\n- Description: {podcast_description}\n- Today''s Date: {current_date}\n- Editorial Guidelines: {description_llm}\n\n**Topic Details:**\n- Title: {topic_title}\n- Description: {topic_description}\n\n**Segment Parameters:**\n- Target Duration: ~{target_words} words\n\n**Available Speakers:**\n{caster_info}\n\n**Research Sources:**\n(Reference these sources in your discussion)\n{research_text}\n\n**Script Requirements:**\n1. Explore the topic in depth using the research sources\n2. Reference specific facts, data, and insights from the sources\n3. Attribute information to sources (e.g., "According to [Source]...")\n4. Discuss implications, perspectives, and analysis\n5. Natural back-and-forth conversation between speakers\n6. Match the personality traits of each speaker\n\n**CRITICAL OUTPUT FORMAT - You MUST follow this EXACTLY:**\nSpeaker 1: [Opens topic discussion]\nSpeaker 2: [Adds perspective with source reference]\nSpeaker 1: [Further analysis]\n...\n\n**STRICT REQUIREMENTS:**\n- Use ONLY "Speaker 1:", "Speaker 2:", "Speaker 3:" labels\n- NEVER include caster names in the output (e.g., "Alex:", "Sam:") unless the name is part of the spoken dialogue\n- No stage directions, no sound effects\n- Pure dialogue only',
    description = 'F103: Enhanced topic discussion script with Tavily research integration and source attribution'
WHERE template_name = 'script_topic';
```

#### Updated Prompt Template: `article_classification`
```sql
-- F103: Enhanced Classification Prompt with Podcast Guidelines
UPDATE prompt_templates
SET user_prompt_template = E'You are an article classification system for a podcast generation platform.\n\n**Podcast Information:**\n- Name: {podcast_title}\n- Description: {podcast_description}\n- Topics of Interest: {podcast_topics}\n- Editorial Guidelines: {description_llm}\n\n**Article to Classify:**\n- Title: {article_title}\n- Published: {article_published}\n- Content: {article_content}\n\n**Task:** Determine if this article is relevant to the podcast''s topics and editorial guidelines. Consider whether it would be valuable content for an episode.\n\n**Output Format** (JSON):\n{{\n    "is_relevant": true/false,\n    "confidence_score": 0-100,\n    "reasoning": "Brief explanation of decision",\n    "extracted_topics": ["topic1", "topic2", ...],\n    "sentiment_score": 0-100\n}}\n\n**Guidelines:**\n- is_relevant: true if article aligns with podcast topics AND editorial guidelines, false otherwise\n- confidence_score: 0-100, how confident you are in the decision\n- reasoning: 1-2 sentence explanation\n- extracted_topics: Key topics/themes from article\n- sentiment_score: 0-100, overall article sentiment (0=negative, 50=neutral, 100=positive)',
    description = 'F103: Article classification with editorial guidelines support (description_llm)'
WHERE template_name = 'article_classification';
```

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test Files to Create/Modify**:
- `backend/tests/unit/services/test_article_summarization_service.py` (NEW)
- `backend/tests/unit/services/test_script_generation_service.py` (MODIFY)
- `backend/tests/unit/services/test_episode_workflow_service.py` (MODIFY)
- `backend/tests/unit/services/test_topic_research_service.py` (MODIFY)

#### Test Cases for Article Summarization Service (NEW)

```python
# backend/tests/unit/services/test_article_summarization_service.py

class TestArticleSummarizationService:
    """Test article summarization service (F103)"""

    async def test_summarize_article_success(self):
        """Test successful article summarization with valid input"""
        # Arrange: article, podcast with description_llm, mock LLM
        # Act: call summarize_article()
        # Assert: summary returned, <= max_words, stored in classification

    async def test_summarize_article_respects_max_words(self):
        """Test that summary respects max_article_summary_size config"""
        # Arrange: config with max_words=500
        # Act: summarize long article
        # Assert: summary word count <= 500

    async def test_summarize_article_uses_podcast_context(self):
        """Test that summary is tailored to podcast description_llm and content_areas"""
        # Arrange: podcast with specific focus (e.g., "focus on business impact")
        # Act: summarize article
        # Assert: prompt includes podcast context

    async def test_summarize_article_handles_missing_description_llm(self):
        """Test graceful handling when podcast has no description_llm"""
        # Arrange: podcast without description_llm
        # Act: summarize article
        # Assert: works without error, uses default prompt

    async def test_summarize_multiple_articles_for_episode(self):
        """Test batch summarization for all articles in an episode"""
        # Arrange: episode with 5 linked articles
        # Act: summarize_articles_for_episode()
        # Assert: all 5 articles have summaries

    async def test_skip_already_summarized_articles(self):
        """Test that articles with existing summaries are skipped"""
        # Arrange: article with existing summary
        # Act: attempt to summarize
        # Assert: existing summary preserved, no LLM call
```

#### Test Cases for Script Generation Bug Fixes

```python
# backend/tests/unit/services/test_script_generation_service.py (ADD)

class TestNewsScriptArticleSelection:
    """Test that news script uses correct articles (F103 bug fix)"""

    async def test_news_script_uses_episode_articles(self):
        """CRITICAL: Script must use articles linked in episode_articles, not re-select"""
        # Arrange: episode with specific articles linked
        # Act: generate news script
        # Assert: script prompt contains ONLY linked article content

    async def test_news_script_includes_all_articles(self):
        """Test that ALL linked articles are included in prompt"""
        # Arrange: episode with 6 linked articles
        # Act: generate news script
        # Assert: all 6 articles in prompt, none skipped

    async def test_news_script_uses_summary_when_available(self):
        """Test that article summaries are used instead of truncated content"""
        # Arrange: article with summary
        # Act: generate news script
        # Assert: prompt uses summary, not truncated content

    async def test_news_script_fallback_to_truncated_content(self):
        """Test fallback to 500 char truncation when no summary exists"""
        # Arrange: article WITHOUT summary
        # Act: generate news script
        # Assert: prompt uses first 500 chars of content

    async def test_news_script_includes_source_attribution(self):
        """Test that RSS source name is included for each article"""
        # Arrange: articles from different RSS sources
        # Act: generate news script
        # Assert: prompt includes source name (e.g., "Source: The Verge")
```

#### Test Cases for Tavily Integration Fix

```python
# backend/tests/unit/services/test_topic_script_generation.py (ADD)

class TestTopicScriptTavilyIntegration:
    """Test that topic scripts use Tavily research (F103 bug fix)"""

    async def test_topic_script_calls_tavily_research(self):
        """CRITICAL: Topic script generation must call Tavily research"""
        # Arrange: topic with no existing research
        # Act: generate topic script
        # Assert: Tavily search was called

    async def test_topic_script_uses_tavily_results(self):
        """Test that Tavily results are included in topic script prompt"""
        # Arrange: topic with Tavily search results
        # Act: generate topic script
        # Assert: prompt includes Tavily summaries and URLs

    async def test_topic_script_includes_source_urls(self):
        """Test that source URLs are included for attribution"""
        # Arrange: topic with research results
        # Act: generate topic script
        # Assert: prompt includes "Source: [url]" for each research result

    async def test_topic_script_falls_back_without_tavily(self):
        """Test graceful fallback if Tavily fails or returns no results"""
        # Arrange: Tavily returns empty results
        # Act: generate topic script
        # Assert: uses topic description as fallback, no crash
```

#### Regression Tests (Prevent Future Bugs)

```python
# backend/tests/unit/services/test_article_script_linkage.py (NEW)

class TestArticleScriptLinkageRegression:
    """Regression tests to prevent article/script mismatch bug (F103)"""

    async def test_episode_articles_match_script_content(self):
        """REGRESSION: Linked articles must match what's discussed in script"""
        # Arrange: create episode, link articles, generate script
        # Act: parse script for article titles/topics
        # Assert: script content references the linked articles

    async def test_no_orphaned_articles_in_script(self):
        """REGRESSION: Script cannot discuss articles not linked to episode"""
        # Arrange: episode with 3 specific articles
        # Act: generate script
        # Assert: no references to other articles

    async def test_article_selection_timing(self):
        """REGRESSION: Articles must be selected ONCE at episode_generation, not at script_generation"""
        # Arrange: mock article selection to track calls
        # Act: run full episode workflow
        # Assert: select_articles called exactly once, during episode_generation task
```

---

### 5.2 Integration Tests

**Test Files to Create/Modify**:
- `backend/tests/integration/services/test_article_summarization_integration.py` (NEW)
- `backend/tests/integration/services/test_episode_workflow_f103.py` (NEW)

#### Integration Test Cases

```python
# backend/tests/integration/services/test_episode_workflow_f103.py

class TestEpisodeWorkflowF103Integration:
    """Integration tests for F103 episode workflow enhancements"""

    async def test_full_episode_workflow_with_summaries(self):
        """Test complete episode generation with article summarization step"""
        # 1. Create podcast with description_llm
        # 2. Create episode
        # 3. Select and associate articles
        # 4. Run article summarization task
        # 5. Generate scripts
        # 6. Verify scripts use summaries

    async def test_news_segment_uses_linked_articles_end_to_end(self):
        """E2E test that news segment discusses linked articles"""
        # Full workflow with verification that script content matches articles

    async def test_topic_segment_uses_tavily_research_end_to_end(self):
        """E2E test that topic segment uses Tavily research"""
        # Full workflow with Tavily integration verification
```

---

### 5.3 Frontend Tests
- [ ] Not applicable - this feature is backend-only

---

### 5.4 E2E Tests
- [ ] Not applicable for this backend-focused feature

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Tasks run in backend context (no user auth needed)
- [x] **Authorization Required**: Not applicable (internal services)
- [x] **Input Validation**: Article content validated before LLM call
- [x] **Output Sanitization**: LLM responses used internally only

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| article_content | Already validated by prompt injection detector (existing) |
| article_summary | Stored as-is (LLM output, internal use only) |
| max_words config | Must be positive integer, max 5000 |

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: Uses SQLAlchemy ORM (parameterized)
- [x] **XSS Prevention**: Not applicable (backend only)
- [x] **Prompt Injection**: Article content already goes through `PromptInjectionValidator`
- [x] **Secrets Management**: LLM API keys from environment variables

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Summarization per article | < 15s | LLM response time |
| Batch summarization (5 articles) | < 60s | Total task time |
| Script generation (with summaries) | < 30s | Existing metric |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] Partial index on `article_summary IS NOT NULL` for efficient filtering
- [x] Use existing composite index on `(podcast_id, article_id)`
- [x] Batch updates when storing summaries

---

### 7.2 Caching Strategy

**Caching Needed**: [ ] Yes [x] No

Summaries are stored in database and persist with the classification. No additional caching needed.

---

## 8. Implementation Details

### 8.1 New Service: ArticleSummarizationService

**File**: `backend/app/services/article_summarization_service.py`

```python
class ArticleSummarizationService:
    """
    Service for generating podcast-tailored article summaries.

    F103: This service is called during episode generation to create
    concise summaries that the script LLM can use instead of truncated content.
    """

    def __init__(self, session: AsyncSession, llm_client: Any = None):
        self.session = session
        self.llm_client = llm_client
        self.prompt_service = PromptTemplateService(session)
        self.config_service = ConfigService(session)

    async def summarize_articles_for_episode(
        self,
        episode_id: int,
        podcast: Podcast,
    ) -> dict[str, Any]:
        """
        Summarize all articles linked to an episode.

        Args:
            episode_id: Episode ID
            podcast: Podcast with description_llm and content_areas

        Returns:
            Dict with summary_count, skipped_count (already summarized)
        """
        pass

    async def summarize_article(
        self,
        classification: RSSArticleClassification,
        article: RSSArticle,
        podcast: Podcast,
    ) -> str:
        """
        Generate podcast-tailored summary for a single article.

        Uses 'article_summarize' prompt template with:
        - Podcast context (title, description, content_areas, description_llm)
        - Article content
        - Max words from config

        Returns:
            Generated summary string
        """
        pass
```

### 8.2 New Task: Article Summarization

**File**: `backend/app/tasks/episode_tasks.py`

Add new task `summarize_episode_articles` to be called between `episode_generation` and `topic_discovery`:

```python
@register_task("summarize_episode_articles")
async def summarize_episode_articles_task(payload: dict) -> dict[str, Any]:
    """
    Background task: Summarize articles for an episode.

    Called after article selection, before topic discovery.
    Creates podcast-tailored summaries for all linked articles.

    Payload:
        episode_id (int): Episode ID

    Returns:
        Dict with status, summary_count, skipped_count
    """
    pass
```

### 8.3 Bug Fix: Episode Workflow Service

**File**: `backend/app/services/episode_workflow_service.py`

**Fix `_select_articles_for_episode` to use already-linked articles:**

```python
async def _get_linked_articles_for_episode(
    self, episode_id: int
) -> list[tuple[RSSArticle, RSSArticleClassification]]:
    """
    Get articles already linked to episode via episode_articles table.

    F103 BUG FIX: Previously this method re-selected articles, causing
    a mismatch between linked articles and script content.

    Now retrieves ONLY articles that were linked during the
    episode_generation task's select_and_associate_articles() call.
    """
    # Query episode_articles join with rss_articles and classifications
    # Return list of (article, classification) tuples
    pass
```

### 8.4 Bug Fix: Script Generation Service

**File**: `backend/app/services/script_generation_service.py`

**Fix `_build_news_prompt` to use summaries and include all context:**

```python
async def _build_news_prompt(
    self,
    episode: Episode,
    articles: list[tuple[RSSArticle, RSSArticleClassification]],
    casters: list[Caster],
    target_duration: int,
    podcast: Podcast,  # F103: Add podcast parameter
) -> str:
    """
    Build prompt for news segment from database template.

    F103 Enhancements:
    - Use article_summary when available, fallback to 500 char truncation
    - Include RSS source name for each article
    - Include podcast context (title, description, current_date, description_llm)
    - Ensure ALL articles are included (remove [:5] limit)
    """
    pass
```

### 8.5 Bug Fix: Topic Script with Tavily

**File**: `backend/app/services/script_generation_service.py`

**Fix `_build_topic_prompt` to use Tavily research:**

```python
async def _build_topic_prompt(
    self,
    topic: Topic,
    casters: list[Caster],
    target_duration: int,
    podcast: Podcast,  # F103: Add podcast parameter
    research_results: list[dict],  # F103: Add Tavily research
) -> str:
    """
    Build prompt for topic deep-dive from database template.

    F103 Enhancements:
    - Use Tavily research results instead of RSS articles
    - Include source URLs for attribution
    - Include podcast context (title, description, current_date, description_llm)
    """
    pass
```

### 8.6 Updated Task Pipeline

**Current Pipeline:**
```
episode_generation → topic_discovery → generate_episode_scripts → audio_generation
```

**New Pipeline (F103):**
```
episode_generation → summarize_episode_articles (NEW) → topic_discovery → generate_episode_scripts → audio_generation
```

**Changes to `episode_generation` task:**
- After `select_and_associate_articles()`, queue `summarize_episode_articles` task
- `summarize_episode_articles` queues `topic_discovery` when complete

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [ ] Article summarization causes episode generation failures
- [ ] LLM costs increase unexpectedly
- [ ] Performance degrades significantly

---

### 9.1 Rollback Steps

**Step 1: Disable Summarization (Feature Flag)**
```sql
-- Add feature flag to disable summarization without full rollback
UPDATE podforger_config
SET config_value = 'false'
WHERE module = 'classification' AND config_key = 'enable_article_summarization';
```

**Step 2: Rollback Database Migration (if needed)**
```bash
alembic downgrade -1
```

**Step 3: Revert Code Changes**
```bash
git revert <commit-sha>
```

---

## 10. Acceptance Criteria

### Functional Criteria
- [x] Article summaries generated during episode creation (not classification)
- [x] Summary word count respects `max_article_summary_size` config
- [x] Summaries tailored to podcast context (description_llm, content_areas)
- [x] News script uses ALL linked articles (not just 3-5)
- [x] News script includes RSS source names
- [x] News script includes podcast context and current date
- [x] Topic script uses Tavily research results
- [x] Topic script includes source URLs for attribution
- [x] Backward compatible (old episodes without summaries use 500 char fallback)

### Technical Criteria
- [x] New `article_summary` column in `rss_article_classifications`
- [x] New `article_summarize` prompt template
- [x] Updated `script_news` and `script_topic` prompt templates
- [x] New `summarize_episode_articles` task in pipeline
- [x] Bug fix: script generation uses linked articles, not re-selected
- [x] Bug fix: topic scripts call Tavily research service

### Testing Criteria
- [x] All unit tests pass
- [x] All integration tests pass
- [x] Test coverage >= 85%
- [x] Regression tests prevent future article/script mismatch

---

## 11. Definition of Done

### Code Quality
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85%
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation
- [ ] This design document complete
- [ ] DB changes documented in `docs/db_datamodel.md`
- [ ] Code comments added for complex logic
- [ ] Docstrings added for all public functions

### Database
- [ ] Alembic migration created and tested
- [ ] Migration rollback (`downgrade`) tested
- [ ] `docs/db_datamodel.md` updated
- [ ] Seed data created and tested

### Code Review
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready
- [ ] Feature works locally
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F103-backend-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F103-code-review-prompt.md`
- **Agent Launch**: `docs/prompts/F103-agent-launch.md`
- **Implementation Report**: `docs/reports/F103-implementation-report.md` (generated)
- **Code Review Report**: `docs/reports/F103-code-review-report.md` (generated)

### Related Features
- **Depends On**: F086 (Tavily), F088 (Classification)
- **Related**: F095 (Prompt Injection), DD-18 (Prompt Management)

---

**Document End**
