# F093 - Episode Segment Detail Enhancement

**Feature ID**: F093
**Version**: 1.0
**Last Updated**: 2025-12-19
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Human
**Workflow**: Workflow A - Full Pipeline (API schema changes + Frontend UI changes)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow A - Full Pipeline (API response schema changes + new UI components)
- **Agent Responsible**: Design Architect Agent (Phase 1 - Workflow A)
- **Contract-First Development**: API response schemas will be extended
- **Expected Outputs**:
  - This design document
  - API schema changes for episode detail response
  - New seed data for `podforger_config`
  - Updated frontend components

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

This feature enhances the episode detail page's segment information panel to provide richer, more contextual information about each segment. Currently, the `SegmentDetailPanel` shows generic segment information (e.g., "Segment 4") with the raw script text. The enhancement will:

1. **Topic Segments**: Display the actual topic title instead of "Segment X", show topic description below casters, and list research references (from `topic_search_results`) with hover popovers containing summaries
2. **News Segments**: Display the RSS articles used in the news segment with source links and hover popovers showing article summaries
3. **Script Enhancement**: Replace "Speaker X:" prefixes with actual caster names in bold with accent color
4. **Non-Topic Segments**: Remove the "Segment X" label for Intro, Transition, and Outro segments

### Feature ID
- **ID**: F093
- **Phase**: Phase 5 (Polish)
- **Priority**: MEDIUM
- **Effort Estimate**: Medium (2-4 days)

### Dependencies
- **Depends On**:
  - F086: Tavily Integration - Provides `topic_search_results` data structure
  - F088: Integrated Classification - Provides article classification for news segments
- **Blocks**: None

### Affected Modules
- [x] Backend (Python/FastAPI)
- [x] Frontend (Next.js/React)
- [x] Database (PostgreSQL) - Config seed data only
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Episode Detail Pages**:
  - `/podcasts/[id]/episodes/[episode_id]` - User's podcast episode detail
  - `/dashboard/library/podcasts/[id]/episodes/[episodeId]` - Public library episode detail
- **Database Schema**: `docs/db_datamodel.md` (topics, topic_search_results, episode_segments, rss_articles, episode_articles)
- **Components**: `frontend/components/episodes/SegmentDetailPanel.tsx`, `frontend/components/episodes/UnifiedAudioPlayer.tsx`

---

## 2. Database Changes

### Schema Changes Required
- [ ] **YES** - Database schema will be modified
- [x] **NO** - No database schema changes (only seed data addition)

**Note**: The existing schema already supports all required data:
- `episode_segments.topic_id` - Links segments to topics
- `topics.topic_title`, `topics.topic_description` - Topic information
- `topic_search_results.*` - Research references for topics
- `episode_articles.*` - Links episodes to RSS articles
- `rss_articles.*` - Article information for news segments

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API response schemas will be extended

---

### 3.1 Endpoints Modified

**Endpoint 1**: Episode Detail - Extended Segment Response

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/episodes/{episode_id}` |
| **Frontend URL** | Same |
| **Authentication** | Required |
| **Authorization** | Episode owner or public episode subscriber |

**Current Segment Response Schema** (abbreviated):
```json
{
  "segments": [
    {
      "segmentId": 123,
      "segmentOrder": 1,
      "segmentType": "topic",
      "scriptText": "Speaker 1: Welcome...",
      "participatingCasters": [1, 2],
      "durationSeconds": 300
    }
  ]
}
```

**Enhanced Segment Response Schema**:
```json
{
  "segments": [
    {
      "segmentId": 123,
      "segmentOrder": 1,
      "segmentType": "topic",
      "scriptText": "Speaker 1: Welcome...",
      "participatingCasters": [1, 2],
      "durationSeconds": 300,
      "topicInfo": {
        "topicId": 45,
        "topicTitle": "Energy Drinks: A Dangerous Jolt to Your Health?",
        "topicDescription": "An in-depth exploration of the health risks associated with energy drink consumption, including cardiovascular concerns and regulatory gaps."
      },
      "references": [
        {
          "resultId": 101,
          "title": "The Hidden Health Costs of Energy Drinks",
          "source": "healthline.com",
          "url": "https://www.healthline.com/nutrition/energy-drinks",
          "summary": "Energy drinks have been linked to several health concerns including heart palpitations...",
          "fetchedDate": "2025-12-17T10:30:00Z",
          "relevanceScore": 85
        }
      ]
    }
  ]
}
```

**News Segment Response Schema** (for `segmentType: "news"`):
```json
{
  "segments": [
    {
      "segmentId": 120,
      "segmentOrder": 2,
      "segmentType": "news",
      "scriptText": "Speaker 1: In today's headlines...",
      "participatingCasters": [1, 2],
      "durationSeconds": 266,
      "newsArticles": [
        {
          "articleId": 501,
          "title": "AI Breakthrough in Medical Diagnosis",
          "source": "techcrunch.com",
          "url": "https://techcrunch.com/2025/12/15/ai-medical-diagnosis",
          "author": "Sarah Chen",
          "publishedDate": "2025-12-15T08:00:00Z",
          "summary": "Researchers have developed a new AI system capable of diagnosing rare diseases with 95% accuracy...",
          "articleOrder": 1
        }
      ]
    }
  ]
}
```

**New Schema Types** (Pydantic):

```python
# backend/app/schemas/episode.py

class TopicInfoResponse(BaseModel):
    """Topic information for topic segments."""
    topic_id: int
    topic_title: str
    topic_description: Optional[str] = None

class TopicReferenceResponse(BaseModel):
    """Research reference from topic_search_results."""
    result_id: int
    title: str
    source: str  # Extracted domain (e.g., "mckinsey.com")
    url: str
    summary: Optional[str] = None  # Extracted from JSON result_summary
    fetched_date: datetime
    relevance_score: Optional[int] = None

class NewsArticleResponse(BaseModel):
    """RSS article used in news segment."""
    article_id: int
    title: str
    source: str  # Extracted domain (e.g., "techcrunch.com")
    url: str
    author: Optional[str] = None
    published_date: datetime
    summary: Optional[str] = None  # From rss_articles.summary
    article_order: int  # Order in which article appears in news segment

class EpisodeSegmentEnhancedResponse(EpisodeSegmentResponse):
    """Enhanced segment response with topic/news details."""
    topic_info: Optional[TopicInfoResponse] = None
    references: Optional[List[TopicReferenceResponse]] = None
    news_articles: Optional[List[NewsArticleResponse]] = None
```

**Endpoint 2**: Public Episode Detail (same schema extension)

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/public/podcasts/{podcast_id}/episodes/{episode_id}` |
| **Frontend URL** | Same |
| **Authentication** | Optional |
| **Authorization** | Public episodes only |

---

### 3.2 Backend Service Changes

**New/Modified Services**:

1. **EpisodeService** - Extend `get_episode_detail()` to include:
   - Topic info lookup for topic segments (join `topics` table)
   - Topic references lookup (query `topic_search_results` filtered by relevance config)
   - News articles lookup (query `episode_articles` → `rss_articles`)

2. **New Utility Function** - `extract_domain_from_url(url: str) -> str`:
   ```python
   def extract_domain_from_url(url: str) -> str:
       """
       Extract clean domain from URL.

       Examples:
       - "https://www.mckinsey.com/..." -> "mckinsey.com"
       - "https://blog.example.com/..." -> "example.com"
       - "https://techcrunch.com/..." -> "techcrunch.com"
       """
       from urllib.parse import urlparse
       parsed = urlparse(url)
       domain = parsed.netloc.lower()
       # Remove www. prefix
       if domain.startswith('www.'):
           domain = domain[4:]
       # For subdomains like blog.example.com, extract example.com
       parts = domain.split('.')
       if len(parts) > 2:
           domain = '.'.join(parts[-2:])
       return domain
   ```

3. **Config Service** - Read `research_min_relevance` from `podforger_config`

---

### 3.3 Frontend/Backend URL Alignment Verification

**Verification Checklist**:
- [x] Backend URL matches frontend URL exactly
- [x] Response schemas will be documented in TypeScript types
- [x] Existing authentication flow unchanged

**URL Comparison Table**:
| Backend URL | Frontend URL | Match? |
|-------------|--------------|--------|
| /api/v1/episodes/{episode_id} | /api/v1/episodes/{episode_id} | ✅ |
| /api/v1/public/podcasts/{podcast_id}/episodes/{episode_id} | /api/v1/public/podcasts/{podcast_id}/episodes/{episode_id} | ✅ |

---

## 4. Seed Data / Configuration

### Seed Data Required
- [x] **YES** - Configuration seed data needed

---

### 4.1 Seed SQL File

#### File Details
- **File Name**: `018_research_config.sql`
- **Location**: `database/seed/`

#### Seed SQL Content
```sql
-- F093: Episode Segment Enhancement - Research Configuration
-- Description: Minimum relevance score for displaying topic search results
-- Idempotent: Can be run multiple times safely

INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES (
    'research',
    'research_min_relevance',
    '75',
    'integer',
    'Minimum relevance score (0-100) for topic search results to be displayed as references. Results below this threshold are filtered out.',
    true
)
ON CONFLICT (module, config_key) DO UPDATE
SET
    config_value = EXCLUDED.config_value,
    value_type = EXCLUDED.value_type,
    description = EXCLUDED.description,
    updated_date = CURRENT_TIMESTAMP;
```

#### Seed Data Testing
- [ ] Seed file is idempotent (uses ON CONFLICT)
- [ ] Seed file tested manually
- [ ] Config appears in `podforger_config` table with correct values

#### Rollback Seed Data
```sql
-- Rollback F093 config if needed
DELETE FROM podforger_config
WHERE module = 'research' AND config_key = 'research_min_relevance';
```

---

### 4.2 Documentation Update

**Update `docs/db_datamodel.md`** - Add to podforger_config seed data table:

| Module | Key | Value | Type | Description |
|--------|-----|-------|------|-------------|
| research | research_min_relevance | 75 | integer | Minimum relevance score for topic references (F093) |

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/services/test_episode_service_f093.py`

**Test Cases Required**:

```python
# Test 1: Topic segment includes topic info
async def test_get_episode_detail_includes_topic_info():
    """Topic segments should include topic_info with title and description."""
    # Arrange: Create episode with topic segment linked to topic
    # Act: Call get_episode_detail
    # Assert: segment.topic_info contains correct topic data

# Test 2: Topic references filtered by relevance
async def test_topic_references_filtered_by_min_relevance():
    """References below min_relevance threshold should be excluded."""
    # Arrange: Create topic with search results (relevance 50, 80, 90)
    # Configure min_relevance = 75
    # Act: Get episode detail
    # Assert: Only results with relevance >= 75 included (80, 90)

# Test 3: Topic references hidden when none meet threshold
async def test_topic_references_empty_when_none_meet_threshold():
    """References should be empty list when no results meet threshold."""
    # Arrange: Create topic with search results all below threshold
    # Act: Get episode detail
    # Assert: references = [] (empty, not null)

# Test 4: News segment includes articles
async def test_news_segment_includes_articles():
    """News segments should include newsArticles with ordered articles."""
    # Arrange: Create episode with news segment and linked articles
    # Act: Get episode detail
    # Assert: news_articles contains correct articles in order

# Test 5: Domain extraction utility
def test_extract_domain_from_url():
    """Domain extraction should handle various URL formats."""
    assert extract_domain_from_url("https://www.mckinsey.com/path") == "mckinsey.com"
    assert extract_domain_from_url("https://blog.example.com/path") == "example.com"
    assert extract_domain_from_url("https://techcrunch.com/path") == "techcrunch.com"
    assert extract_domain_from_url("http://sub.domain.example.co.uk/") == "example.co.uk"

# Test 6: Summary extraction from JSON
async def test_topic_reference_summary_extraction():
    """Summary should be extracted from JSON result_summary field."""
    # Arrange: Create search result with result_summary = '{"summary": "Test text"}'
    # Act: Get episode detail
    # Assert: reference.summary == "Test text"

# Test 7: Non-topic segments don't include topic_info
async def test_intro_segment_no_topic_info():
    """Intro/transition/outro segments should not include topic_info."""
    # Assert: topic_info is None for non-topic segments
```

**Test File**: `backend/tests/unit/api/test_episode_api_f093.py`

```python
# Test API endpoint returns enhanced schema
async def test_episode_detail_api_returns_enhanced_segments():
    """API should return segments with enhanced topic/news data."""
    # Test full API response structure
```

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/api/test_episode_detail_f093.py`

**Test Cases Required**:
- [ ] Full episode detail with topic segment (E2E)
- [ ] Full episode detail with news segment (E2E)
- [ ] Config value correctly applied from database
- [ ] Public episode endpoint returns same enhanced data

---

### 5.3 Frontend Tests

**Test File**: `frontend/tests/unit/components/episodes/SegmentDetailPanel.test.tsx`

**Test Cases Required**:

```typescript
// Test 1: Topic segment renders topic title
test('renders topic title for topic segments', () => {
  // Mock segment with topicInfo
  // Assert: Topic title displayed instead of "Segment X"
});

// Test 2: Topic description displayed
test('renders topic description below casters', () => {
  // Assert: topicInfo.topicDescription shown
});

// Test 3: References section rendered
test('renders references section with relevant search results', () => {
  // Mock segment with references array
  // Assert: References displayed with source and title
});

// Test 4: Reference popover shows summary
test('reference popover displays summary and fetched date', () => {
  // Hover/click on reference
  // Assert: Popover shows summary and "Retrieved on [date]"
});

// Test 5: News articles rendered
test('renders news articles for news segments', () => {
  // Mock news segment with newsArticles
  // Assert: Articles displayed with source links
});

// Test 6: Script shows caster names
test('renders caster names in script instead of Speaker X', () => {
  // Mock segment with participatingCasters [1, 2]
  // Script contains "Speaker 1:" and "Speaker 2:"
  // Assert: Rendered as "Jamie Parker:" and "Alex Sterling:" with styling
});

// Test 7: Non-topic segment hides "Segment X"
test('intro segment does not show segment number', () => {
  // Mock intro segment
  // Assert: "Segment X" not displayed
});
```

---

### 5.4 E2E Tests

**Test File**: `frontend/tests/e2e/specs/episode-segment-enhancement.spec.ts`

**User Flow to Test**:
1. Navigate to episode detail page
2. Click on Topic segment
3. Verify topic title displayed
4. Verify topic description displayed
5. Verify references section with source links
6. Hover over reference, verify popover appears
7. Click on News segment
8. Verify news articles displayed
9. Verify script shows caster names (not "Speaker X")

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes (existing)
- [x] **Authorization Required**: Episode owner or public subscriber
- [x] **Input Validation**: N/A (read-only endpoint)
- [x] **Output Sanitization**: URLs validated, JSON safely parsed

---

### 6.1 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy ORM
- [x] **XSS Prevention**: URLs rendered with proper escaping in React
- [x] **External Links**: Use `rel="noopener noreferrer"` for external URLs
- [x] **JSON Parsing**: Safely parse `result_summary` JSON with error handling

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| API Response Time (p95) | < 500ms | Existing episode detail is ~200ms, adding ~100ms |
| Database Queries | +2-3 queries | Topic lookup + search results + articles |

---

### 7.1 Database Performance

**Query Optimization Strategy**:

1. **Topic Info**: Already joined via `episode_segments.topic_id` FK
2. **Topic References**: Single query with topic_id filter + relevance filter
3. **News Articles**: Join `episode_articles` → `rss_articles` with episode_id filter

**Indexes Already Exist**:
- `idx_topic_search_results_topic_id` on (topic_id)
- `idx_episode_articles_episode_id` (implied by FK)

**No N+1 Queries**: Fetch all references/articles in single queries, then map to segments in Python.

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:

| File | Action | Description |
|------|--------|-------------|
| `backend/app/schemas/episode.py` | Modify | Add new response schemas |
| `backend/app/services/episode_service.py` | Modify | Extend `get_episode_detail()` |
| `backend/app/services/config_service.py` | Modify | Add method to get research config |
| `backend/app/core/utils.py` | Create/Modify | Add `extract_domain_from_url()` |
| `database/seed/018_research_config.sql` | Create | Seed config data |

**Key Implementation Steps**:

1. **Add Pydantic schemas** for `TopicInfoResponse`, `TopicReferenceResponse`, `NewsArticleResponse`

2. **Modify episode detail service**:
   ```python
   async def get_episode_detail(self, episode_id: int) -> EpisodeDetailResponse:
       # Existing episode fetch...

       # For each segment:
       for segment in segments:
           if segment.segment_type == 'topic' and segment.topic_id:
               # Fetch topic info
               segment.topic_info = await self._get_topic_info(segment.topic_id)
               # Fetch references above threshold
               min_relevance = await self.config_service.get_int('research', 'research_min_relevance', 75)
               segment.references = await self._get_topic_references(segment.topic_id, min_relevance)

           elif segment.segment_type == 'news':
               # Fetch news articles for this episode
               segment.news_articles = await self._get_news_articles(episode_id)
   ```

3. **Implement helper methods**:
   - `_get_topic_info(topic_id)` - Query topics table
   - `_get_topic_references(topic_id, min_relevance)` - Query topic_search_results with filter
   - `_get_news_articles(episode_id)` - Query episode_articles joined with rss_articles

---

### 8.2 Frontend Implementation

**Files to Create/Modify**:

| File | Action | Description |
|------|--------|-------------|
| `frontend/lib/types/episode.ts` | Modify | Add TypeScript types |
| `frontend/components/episodes/SegmentDetailPanel.tsx` | Modify | Main component changes |
| `frontend/components/episodes/ReferencePopover.tsx` | Create | New popover component |
| `frontend/components/episodes/NewsArticleList.tsx` | Create | News articles display |
| `frontend/components/episodes/ScriptDisplay.tsx` | Create | Enhanced script rendering |

**Key UI Changes**:

1. **Header Section** (SegmentDetailPanel):
   - Topic segments: Show `topicInfo.topicTitle` instead of "Segment X"
   - News/Intro/Transition/Outro: Remove "Segment X" label entirely

2. **New Topic Description Section** (after Casters):
   - Display `topicInfo.topicDescription` if present
   - Icon: `FileText` or similar
   - Styling: Muted text, similar to existing sections

3. **New References Section** (after Topic Description, before Script):
   - Only shown for topic segments with non-empty references
   - List each reference with: source domain, title
   - Clickable link to external URL (opens in new tab)
   - Hover popover with:
     - Summary text
     - "Article retrieved on [date]" footer

4. **New News Articles Section** (for news segments, after Casters):
   - Similar layout to References
   - Show: source domain, title, author (if available)
   - Hover popover with:
     - Article summary/description
     - "Published on [date]" footer

5. **Enhanced Script Display**:
   - Parse script text for "Speaker X:" patterns
   - Replace with caster name from `participatingCasters` array (index-based)
   - Style caster names: **bold** + accent color (e.g., `text-primary`)

**Reference Popover Design** (similar to existing CasterPopover):

```tsx
<Popover>
  <PopoverTrigger>
    <div className="flex items-center gap-2 cursor-pointer hover:bg-muted/50 p-2 rounded">
      <ExternalLink className="h-4 w-4" />
      <span className="text-sm font-medium">{reference.title}</span>
      <span className="text-xs text-muted-foreground">{reference.source}</span>
    </div>
  </PopoverTrigger>
  <PopoverContent className="w-80">
    <div className="space-y-2">
      <h4 className="font-medium">{reference.title}</h4>
      <p className="text-sm text-muted-foreground">{reference.summary}</p>
      <div className="text-xs text-muted-foreground pt-2 border-t">
        Article retrieved on {formatDate(reference.fetchedDate)}
      </div>
    </div>
  </PopoverContent>
</Popover>
```

**Responsive Design Considerations**:
- References/articles list: Stack vertically on mobile
- Popovers: Full-width on mobile screens
- Script text: Wrap properly with caster names
- Touch-friendly: Tap to open popover on mobile (not just hover)

---

### 8.3 TDD Implementation Workflow

**Backend TDD**:
1. RED: Write failing tests for new schemas and service methods
2. GREEN: Implement schemas and service methods
3. REFACTOR: Optimize queries, clean up code

**Frontend TDD**:
1. RED: Write failing component tests for new UI elements
2. GREEN: Implement components
3. REFACTOR: Extract shared components, optimize

---

## 9. Rollback Plan

### Rollback Triggers
- [ ] API response breaks existing frontend code
- [ ] Performance degradation (response time > 1s)
- [ ] Frontend rendering errors

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Remove Seed Data** (optional)
```bash
psql -d podforger < database/seed/F093_rollback.sql
```

**Step 3: Verify Application**
```bash
# Check episode detail still works
curl http://localhost:8000/api/v1/episodes/1
```

---

## 10. Acceptance Criteria

### Functional Criteria

**Topic Segments**:
- [ ] Topic title displayed instead of "Segment X"
- [ ] Topic description displayed below casters
- [ ] References section shows search results with relevance >= configured threshold
- [ ] References hidden when no results meet threshold
- [ ] Reference popover shows summary and retrieval date
- [ ] External links open in new tab with `noopener noreferrer`

**News Segments**:
- [ ] News articles displayed below casters
- [ ] Article source domain extracted correctly
- [ ] Article popover shows summary and publish date
- [ ] Articles displayed in correct order

**Script Enhancement**:
- [ ] "Speaker 1:" replaced with first caster name
- [ ] "Speaker 2:" replaced with second caster name
- [ ] Caster names styled bold with accent color

**Non-Topic Segments**:
- [ ] Intro, Transition, Outro segments don't show "Segment X"

**Responsive Design**:
- [ ] Works on desktop (Chrome, Firefox, Safari)
- [ ] Works on mobile (iOS Safari, Chrome Android)
- [ ] Popovers work with touch interaction

### Technical Criteria
- [ ] API response time < 500ms (p95)
- [ ] No console errors
- [ ] TypeScript types match backend schemas

---

## 11. Definition of Done

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85%
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities

### Documentation ✅
- [ ] This design document complete
- [ ] `docs/db_datamodel.md` updated with new config
- [ ] Code comments for complex logic
- [ ] Docstrings for all public functions

### Database ✅
- [ ] Seed data created and tested
- [ ] Config value queryable via service

### API ✅
- [ ] Enhanced response schemas implemented
- [ ] Frontend TypeScript types match

### Code Review ✅
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Rollback procedure documented

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F093-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F093-review-prompt.md`
- **Agent Launch**: `docs/prompts/F093-agent-launch.md`

### Related Features
- **Depends On**: F086 (Tavily Integration), F088 (Integrated Classification)
- **Related**: Episode Detail Redesign

---

**Document End**
