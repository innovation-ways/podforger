# Agent Orchestration Plan: Episode Detail Pages

**Feature**: DD-EpisodeDetail-Pages (Episode Detail Pages with Audio Streaming)
**Workflow**: Workflow A (Full Pipeline - 9 Phases)
**Status**: Phase 1 Complete ✅ - Ready for Phase 2
**Created**: 2025-11-17

---

## Table of Contents

1. [Phase Status Overview](#phase-status-overview)
2. [Phase 1: Human Checkpoint - Design Approval](#phase-1-human-checkpoint---design-approval)
3. [Phase 2: Contract Validation & Code Generation](#phase-2-contract-validation--code-generation)
4. [Phase 3: Implementation (Backend + Frontend)](#phase-3-implementation-backend--frontend)
5. [Phase 4: Code Review](#phase-4-code-review)
6. [Phase 5: Test Impact Analysis](#phase-5-test-impact-analysis)
7. [Phase 6: Integration Validation](#phase-6-integration-validation)
8. [Phase 7: E2E Testing & Auto-Fix](#phase-7-e2e-testing--auto-fix)
9. [Phase 8: Human Approval & Merge](#phase-8-human-approval--merge)
10. [Failure Handling Procedures](#failure-handling-procedures)

---

## Phase Status Overview

| Phase | Status | Agent | Est. Time |
|-------|--------|-------|-----------|
| Phase 0: Task Analysis | ✅ COMPLETE | Task Analyzer | 5 min |
| Phase 1: Design & Contracts | ✅ COMPLETE | Design Architect | 30 min |
| **Phase 1 Checkpoint** | ⏸️ **AWAITING APPROVAL** | **HUMAN** | **5-15 min** |
| Phase 2: Contract Validation | ⏭️ PENDING | Contract Validator | 10 min |
| Phase 3: Implementation | ⏭️ PENDING | Backend + Frontend | 90 min |
| Phase 4: Code Review | ⏭️ PENDING | Code Reviewer | 15 min |
| Phase 5: Test Impact Analysis | ⏭️ PENDING | Test Impact Analyzer | 20 min |
| Phase 6: Integration Validation | ⏭️ PENDING | Automated Scripts | 10 min |
| Phase 7: E2E Testing | ⏭️ PENDING | Integration Fixer | 30 min |
| Phase 8: Human Approval | ⏭️ PENDING | HUMAN | 15 min |

**Estimated Total Time**: 3.5-4 hours (including human checkpoints)

---

## Phase 1: Human Checkpoint - Design Approval

### 🚦 Decision Required: APPROVE or REQUEST CHANGES

**Review Deliverables**:
1. ✅ Design Document: `docs/design/DD-EpisodeDetail-Pages.md` (~15,000 words)
2. ✅ OpenAPI Contract: `api-contracts/v1/episodes-api.yaml` (2 new endpoints, 4 schemas)
3. ✅ Test Strategy: `docs/design/TS-EpisodeDetail-Pages.md` (~6,000 words)
4. ✅ Documentation: `docs/api-design.md` (updated with new endpoints)

**Review Checklist**:
- [ ] **Design Direction**: Audio Editorial aesthetic approved?
- [ ] **API Changes**: 2 new streaming endpoints acceptable?
- [ ] **Schema Changes**: Enhanced schemas (topics with research sources, articles with full details) acceptable?
- [ ] **Test Coverage**: 80% backend, 70% frontend, 100% E2E critical paths acceptable?
- [ ] **Implementation Timeline**: 13-day timeline realistic?
- [ ] **Risk Assessment**: 25/50 (MEDIUM-HIGH) - comfortable with risk level?

### ✅ APPROVE → Proceed to Phase 2

**If approved, proceed with Phase 2 below.**

### ❌ REQUEST CHANGES → Return to Phase 1

**If changes needed:**
1. Document specific concerns
2. Re-launch Design Architect Agent with updated requirements
3. Iterate until approved

---

## Phase 2: Contract Validation & Code Generation

**Agent**: Contract Validator Agent (`docs/prompts/agents/03_CONTRACT_VALIDATOR_AGENT.md`)
**Purpose**: Validate OpenAPI contracts and generate TypeScript/Pydantic types
**Duration**: 10-15 minutes
**Automation**: 95% automated (scripts), 5% validation

### 📋 Agent Launch Prompt

```markdown
You are the **Contract Validator Agent** for the Episode Detail Pages feature.

**Context**:
- Feature: DD-EpisodeDetail-Pages - Episode detail page with audio streaming
- Workflow: Workflow A (Full Pipeline)
- Current Phase: Phase 2 - Contract Validation & Code Generation
- Previous Phase: Phase 1 APPROVED by human

**Your Responsibilities**:
1. Validate OpenAPI contract syntax and structure
2. Generate TypeScript types for frontend
3. Generate Pydantic models for backend
4. Validate database migration consistency
5. Generate test scaffolding from contracts

**Input Files**:
- OpenAPI Contract: `api-contracts/v1/episodes-api.yaml`
- Design Document: `docs/design/DD-EpisodeDetail-Pages.md`
- Database Schema: `docs/db_datamodel.md`
- Test Strategy: `docs/design/TS-EpisodeDetail-Pages.md`

**Validation Steps** (follow in order):

### Step 1: Validate OpenAPI Syntax

Run OpenAPI validation:
```bash
npx @apidevtools/swagger-cli validate api-contracts/v1/episodes-api.yaml
```

**Success Criteria**: No syntax errors
**Failure Action**: Fix syntax errors and re-validate

### Step 2: Generate TypeScript Types

Generate frontend types:
```bash
npx openapi-typescript api-contracts/v1/episodes-api.yaml \
  --output frontend/src/types/api/episodes.generated.ts
```

**Success Criteria**: Types generated without errors
**Failure Action**: Fix contract issues causing generation failures

### Step 3: Generate Pydantic Models

Generate backend schemas:
```bash
datamodel-codegen \
  --input api-contracts/v1/episodes-api.yaml \
  --input-file-type openapi \
  --output backend/app/schemas/episodes_generated.py \
  --output-model-type pydantic_v2.BaseModel \
  --field-constraints \
  --use-standard-collections
```

**Success Criteria**: Pydantic models generated
**Failure Action**: Fix contract schema issues

### Step 4: Validate Database Consistency

Verify database schema supports the API contract:
- [ ] All fields in `EpisodeDetailResponse` have corresponding database columns
- [ ] `episode_topics` junction table exists for topics array
- [ ] `episode_articles` junction table exists for articles array
- [ ] `topic_search_results` table exists for research sources
- [ ] No schema drift between contract and `docs/db_datamodel.md`

**Reference**: `docs/db_datamodel.md` (43 tables documented)

**Success Criteria**: All schema requirements met
**Failure Action**: Document missing tables/columns → escalate to human

### Step 5: Generate Test Scaffolding

Create test stubs from OpenAPI contract:
```python
# backend/tests/api/test_episode_detail_generated.py
# Auto-generate test stubs for:
# - GET /api/v1/episodes/{id} - enhanced response
# - GET /api/v1/episodes/{id}/audio - streaming
# - GET /api/v1/episodes/{id}/segments/{id}/audio - segment streaming
```

**Success Criteria**: Test scaffolding created
**Failure Action**: N/A (optional step)

### Step 6: Commit Generated Files

Create git commit:
```bash
git add frontend/src/types/api/episodes.generated.ts
git add backend/app/schemas/episodes_generated.py
git add backend/tests/api/test_episode_detail_generated.py

git commit -m "Phase 2: Generate types from OpenAPI contracts

- Generated TypeScript types from episodes-api.yaml
- Generated Pydantic models for backend schemas
- Validated all OpenAPI specs syntactically correct
- Generated test scaffolding for new endpoints

Generated files:
- frontend/src/types/api/episodes.generated.ts
- backend/app/schemas/episodes_generated.py
- backend/tests/api/test_episode_detail_generated.py (test stubs)

Contract validation: ✅ PASS
Database consistency: ✅ VERIFIED
Ready for Phase 3: Implementation"
```

**Output Report**:

Create a validation report in your response:

```markdown
## Phase 2 Validation Report

### Contract Validation Results
- ✅ OpenAPI syntax validation: PASS
- ✅ TypeScript type generation: SUCCESS
- ✅ Pydantic model generation: SUCCESS
- ✅ Database schema consistency: VERIFIED
- ✅ Test scaffolding: GENERATED

### Generated Files
1. `frontend/src/types/api/episodes.generated.ts` (450 lines)
2. `backend/app/schemas/episodes_generated.py` (320 lines)
3. `backend/tests/api/test_episode_detail_generated.py` (180 lines)

### Database Consistency Check
- ✅ `episode_topics` junction table: EXISTS
- ✅ `episode_articles` junction table: EXISTS
- ✅ `topic_search_results` table: EXISTS
- ✅ `rss_articles` table: EXISTS
- ✅ `rss_sources` table: EXISTS
- ✅ All required fields mapped

### Next Phase
✅ Ready for Phase 3: Implementation
- Backend Implementation Agent can proceed
- Frontend Implementation Agent can proceed
- All contracts validated and types generated
```

**Phase 2 Success Criteria**:
- ✅ All validation checks pass
- ✅ TypeScript and Pydantic types generated
- ✅ Git commit created
- ✅ Validation report provided

**Proceed to Phase 3 if all success criteria met.**
```

### 🎯 Expected Outputs

1. **Generated TypeScript Types**:
   - File: `frontend/src/types/api/episodes.generated.ts`
   - Contains: EpisodeDetailResponse, EpisodeTopicResponse, EpisodeArticleResponse, etc.

2. **Generated Pydantic Models**:
   - File: `backend/app/schemas/episodes_generated.py`
   - Contains: Pydantic models matching OpenAPI schemas

3. **Test Scaffolding**:
   - File: `backend/tests/api/test_episode_detail_generated.py`
   - Contains: Test stubs with TODO markers for implementation

4. **Validation Report**: Confirmation all checks pass

5. **Git Commit**: Phase 2 changes committed

### ❌ Failure Handling

**If validation fails**:
1. Review error messages from validation tools
2. Fix OpenAPI contract syntax/schema issues
3. Re-run Contract Validator Agent
4. If unfixable: Escalate to human → Return to Phase 1 (redesign)

---

## Phase 3: Implementation (Backend + Frontend)

**Agents**: Backend Implementation Agent + Frontend Implementation Agent (PARALLEL)
**Purpose**: Implement the feature following TDD (Red-Green-Refactor)
**Duration**: 60-90 minutes (parallel execution)

### 🔀 Parallel Execution Strategy

**Launch BOTH agents simultaneously** in separate sessions/windows:
- Agent A: Backend Implementation
- Agent B: Frontend Implementation

Both agents work on the same git branch: `claude/feature-episode-detail-pages-{session-id}`

---

### 🔧 Agent A: Backend Implementation

**Agent**: Backend Implementation Agent (`docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`)
**Duration**: 60-90 minutes

#### 📋 Backend Agent Launch Prompt

```markdown
You are the **Backend Implementation Agent** for the Episode Detail Pages feature.

**Context**:
- Feature: DD-EpisodeDetail-Pages - Episode detail page with audio streaming
- Workflow: Workflow A (Full Pipeline)
- Current Phase: Phase 3 - Backend Implementation
- Previous Phases: Phase 1 ✅ APPROVED, Phase 2 ✅ VALIDATED

**Your Mission**:
Implement backend enhancements for episode detail endpoints following **Test-Driven Development (TDD)**.

**Input Documents**:
1. **Design Document**: `docs/design/DD-EpisodeDetail-Pages.md` (READ COMPLETELY)
2. **OpenAPI Contract**: `api-contracts/v1/episodes-api.yaml` (ENFORCED SPEC)
3. **Test Strategy**: `docs/design/TS-EpisodeDetail-Pages.md` (TEST REQUIREMENTS)
4. **Generated Types**: `backend/app/schemas/episodes_generated.py` (USE THESE TYPES)
5. **Database Schema**: `docs/db_datamodel.md` (REFERENCE)

**Implementation Scope** (from Design Document Section 5):

### 1. Enhanced Episode Service

**File**: `backend/app/services/episode_service.py`
**Method**: `get_episode_detail(episode_id: int)` (ENHANCE EXISTING)

**TDD Workflow**:

#### 🔴 RED: Write Failing Tests First

Create: `backend/tests/unit/services/test_episode_service_detail.py`

```python
import pytest
from backend.app.services.episode_service import EpisodeService

class TestEpisodeServiceGetDetail:
    """Unit tests for enhanced get_episode_detail() method."""

    async def test_get_episode_detail_includes_topics_with_research_sources(
        self, db_session, sample_episode_with_topics
    ):
        """
        GIVEN an episode with 3 topics (each with 2 research sources)
        WHEN get_episode_detail() is called
        THEN response includes all topics with researchSources array
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(sample_episode_with_topics.episode_id)

        assert "topics" in result
        assert len(result["topics"]) == 3

        # Verify first topic has research sources
        topic = result["topics"][0]
        assert "topicId" in topic
        assert "title" in topic
        assert "researchSources" in topic
        assert len(topic["researchSources"]) == 2

        # Verify research source structure
        source = topic["researchSources"][0]
        assert "sourceId" in source
        assert "url" in source
        assert "title" in source
        assert "retrievedAt" in source

    async def test_get_episode_detail_includes_articles_with_full_details(
        self, db_session, sample_episode_with_articles
    ):
        """
        GIVEN an episode with 5 articles
        WHEN get_episode_detail() is called
        THEN response includes articles with title, url, summary, rssSource
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(sample_episode_with_articles.episode_id)

        assert "articles" in result
        assert len(result["articles"]) == 5

        # Verify article structure
        article = result["articles"][0]
        assert "articleId" in article
        assert "title" in article
        assert "url" in article
        assert "summary" in article
        assert "publishedAt" in article
        assert "rssSource" in article
        assert "sourceId" in article["rssSource"]
        assert "sourceName" in article["rssSource"]
        assert "usedInSegment" in article

    async def test_get_episode_detail_includes_podcast_cover_url(
        self, db_session, sample_episode
    ):
        """
        GIVEN a podcast with cover image
        WHEN get_episode_detail() is called
        THEN response includes podcastCoverUrl
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(sample_episode.episode_id)

        assert "podcastCoverUrl" in result
        # URL format: /api/v1/podcasts/{id}/cover
        assert result["podcastCoverUrl"].startswith("/api/v1/podcasts/")

    async def test_get_episode_detail_includes_audio_stream_url(
        self, db_session, completed_episode
    ):
        """
        GIVEN a completed episode with audio file
        WHEN get_episode_detail() is called
        THEN response includes audioStreamUrl
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(completed_episode.episode_id)

        assert "audioStreamUrl" in result
        # URL format: /api/v1/episodes/{id}/audio
        expected_url = f"/api/v1/episodes/{completed_episode.episode_id}/audio"
        assert result["audioStreamUrl"] == expected_url

    # Add more tests following Test Strategy Document...
```

**Run tests** - they should FAIL (RED) ❌

#### 🟢 GREEN: Implement Minimal Code to Pass

Modify: `backend/app/services/episode_service.py`

```python
async def get_episode_detail(self, episode_id: int) -> dict:
    """Get enhanced episode detail with topics, articles, and audio URLs."""

    # Existing code...
    episode = await self.db.get(Episode, episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")

    # NEW: Query topics with research sources
    topics_query = (
        select(Topic, TopicSearchResult)
        .join(EpisodeTopic, EpisodeTopic.topic_id == Topic.topic_id)
        .outerjoin(TopicSearchResult, TopicSearchResult.topic_id == Topic.topic_id)
        .where(EpisodeTopic.episode_id == episode_id)
        .order_by(EpisodeTopic.topic_order)
    )
    topics_result = await self.db.execute(topics_query)

    # Group research sources by topic
    topics_dict = {}
    for topic, search_result in topics_result:
        if topic.topic_id not in topics_dict:
            topics_dict[topic.topic_id] = {
                "topicId": topic.topic_id,
                "title": topic.topic_title,
                "description": topic.topic_description,
                "topicSource": topic.topic_source,
                "relevanceScore": topic.relevance_score,
                "researchSources": []
            }

        if search_result:
            topics_dict[topic.topic_id]["researchSources"].append({
                "sourceId": search_result.result_id,
                "url": search_result.result_url,
                "title": search_result.result_title,
                "description": search_result.result_snippet or search_result.result_content,
                "retrievedAt": search_result.fetched_date.isoformat()
            })

    topics_list = list(topics_dict.values())

    # NEW: Query articles with full details
    articles_query = (
        select(RssArticle, RssSource, EpisodeArticle)
        .join(EpisodeArticle, EpisodeArticle.article_id == RssArticle.article_id)
        .join(RssSource, RssSource.rss_id == RssArticle.source_id)
        .where(EpisodeArticle.episode_id == episode_id)
    )
    articles_result = await self.db.execute(articles_query)

    articles_list = []
    for article, source, episode_article in articles_result:
        articles_list.append({
            "articleId": article.article_id,
            "title": article.title,
            "url": article.url,
            "summary": article.summary,
            "publishedAt": article.published_date.isoformat() if article.published_date else None,
            "rssSource": {
                "sourceId": source.rss_id,
                "sourceName": source.rss_name
            },
            "usedInSegment": episode_article.used_in_segment,
            "assignedDate": episode_article.assigned_date.isoformat()
        })

    # NEW: Add podcast cover URL
    podcast_cover_url = f"/api/v1/podcasts/{episode.podcast_id}/cover"

    # NEW: Add audio stream URL (only for completed episodes)
    audio_stream_url = None
    if episode.status == "completed" and episode.audio_file_path:
        audio_stream_url = f"/api/v1/episodes/{episode_id}/audio"

    # Build response
    response = {
        # Existing fields...
        "episodeId": episode.episode_id,
        "podcastId": episode.podcast_id,
        "title": episode.title,
        "status": episode.status,

        # NEW fields
        "podcastCoverUrl": podcast_cover_url,
        "audioStreamUrl": audio_stream_url,
        "topics": topics_list,
        "articles": articles_list,

        # ... other existing fields
    }

    return response
```

**Run tests again** - they should PASS (GREEN) ✅

#### 🔵 REFACTOR: Clean Up and Optimize

- Optimize database queries (use eager loading)
- Add error handling for edge cases
- Extract helper methods
- Add docstrings

### 2. Audio Streaming Service (NEW)

**File**: `backend/app/services/audio_streaming_service.py` (CREATE NEW)

**TDD Workflow**:

#### 🔴 RED: Write Tests

Create: `backend/tests/unit/services/test_audio_streaming_service.py`

```python
import pytest
from pathlib import Path
from backend.app.services.audio_streaming_service import AudioStreamingService

class TestAudioStreamingService:
    """Unit tests for AudioStreamingService."""

    async def test_stream_episode_audio_full_content(self, tmp_path):
        """
        GIVEN a valid episode audio file
        WHEN stream_episode_audio() called without Range header
        THEN returns FileResponse with 200 status
        """
        # Create test audio file
        audio_file = tmp_path / "test_episode.mp3"
        audio_file.write_bytes(b"fake audio content" * 1000)

        service = AudioStreamingService()
        response = await service.stream_episode_audio(
            episode_id=123,
            audio_file_path=str(audio_file),
            range_header=None
        )

        assert response.status_code == 200
        assert response.headers["Content-Type"] == "audio/mpeg"
        assert "Accept-Ranges" in response.headers

    async def test_stream_episode_audio_range_request(self, tmp_path):
        """
        GIVEN a valid episode audio file
        WHEN stream_episode_audio() called with Range: bytes=0-1023
        THEN returns 206 Partial Content with correct byte range
        """
        audio_file = tmp_path / "test_episode.mp3"
        audio_file.write_bytes(b"x" * 10000)

        service = AudioStreamingService()
        response = await service.stream_episode_audio(
            episode_id=123,
            audio_file_path=str(audio_file),
            range_header="bytes=0-1023"
        )

        assert response.status_code == 206
        assert "Content-Range" in response.headers
        assert response.headers["Content-Range"] == "bytes 0-1023/10000"

    # Add more tests for invalid ranges, file not found, etc.
```

#### 🟢 GREEN: Implement Service

Create: `backend/app/services/audio_streaming_service.py`

```python
from fastapi import HTTPException, status
from fastapi.responses import FileResponse, StreamingResponse
from pathlib import Path
import os

class AudioStreamingService:
    """Service for streaming episode and segment audio files."""

    async def stream_episode_audio(
        self,
        episode_id: int,
        audio_file_path: str,
        range_header: str | None = None
    ):
        """Stream episode audio with HTTP range request support."""

        # Validate file exists
        file_path = Path(audio_file_path)
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Audio file not found for episode {episode_id}"
            )

        file_size = file_path.stat().st_size

        # Handle range request
        if range_header:
            start, end = self._parse_range_header(range_header, file_size)

            if start >= file_size or end >= file_size:
                raise HTTPException(
                    status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
                    detail="Invalid byte range"
                )

            # Return partial content (206)
            return StreamingResponse(
                self._file_chunk_generator(file_path, start, end),
                status_code=206,
                headers={
                    "Content-Type": "audio/mpeg",
                    "Content-Range": f"bytes {start}-{end}/{file_size}",
                    "Content-Length": str(end - start + 1),
                    "Accept-Ranges": "bytes"
                }
            )

        # Return full file (200)
        return FileResponse(
            file_path,
            media_type="audio/mpeg",
            headers={"Accept-Ranges": "bytes"}
        )

    def _parse_range_header(self, range_header: str, file_size: int) -> tuple[int, int]:
        """Parse Range header and return (start, end) byte positions."""
        # Implementation...
        pass

    async def _file_chunk_generator(self, file_path: Path, start: int, end: int):
        """Generate file chunks for range requests."""
        # Implementation...
        pass
```

### 3. New API Endpoints

**File**: `backend/app/api/v1/episodes.py` (MODIFY EXISTING)

Add two new endpoints:

```python
@router.get("/{episode_id}/audio", response_class=FileResponse)
async def stream_episode_audio(
    episode_id: int,
    range: str | None = Header(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Stream episode audio file with range request support."""

    # Check access control (is_public flag)
    await check_episode_access(episode_id, current_user, db)

    # Get episode audio file path
    episode = await db.get(Episode, episode_id)
    if not episode or not episode.audio_file_path:
        raise HTTPException(status_code=404, detail="Audio file not found")

    # Stream audio
    audio_service = AudioStreamingService()
    return await audio_service.stream_episode_audio(
        episode_id=episode_id,
        audio_file_path=episode.audio_file_path,
        range_header=range
    )

@router.get("/{episode_id}/segments/{segment_id}/audio", response_class=FileResponse)
async def stream_segment_audio(
    episode_id: int,
    segment_id: int,
    range: str | None = Header(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Stream segment audio file with range request support."""
    # Similar implementation...
    pass
```

**CRITICAL RULES**:
1. ✅ **Use Generated Types**: Import from `backend/app/schemas/episodes_generated.py`
2. ✅ **Follow TDD**: Red-Green-Refactor for EVERY function
3. ✅ **80%+ Coverage**: Run `pytest --cov` and ensure target met
4. ✅ **No TODOs**: Complete all implementations
5. ✅ **No Partial Work**: Every function must work as specified

**Database Migrations**:
- ❌ **NO migrations needed** - all required tables already exist per `docs/db_datamodel.md`

**Completion Checklist**:
- [ ] Enhanced `get_episode_detail()` with topics and articles
- [ ] Created `AudioStreamingService` with range request support
- [ ] Added `GET /api/v1/episodes/{id}/audio` endpoint
- [ ] Added `GET /api/v1/episodes/{id}/segments/{id}/audio` endpoint
- [ ] Enhanced access control to respect `is_public` flag
- [ ] All unit tests written and passing (TDD)
- [ ] Test coverage ≥ 80%
- [ ] No linting errors (`ruff check backend/`)
- [ ] No type errors (`mypy backend/`)
- [ ] Git commit created with detailed message

**Output Requirements**:

When complete, provide:
1. **Implementation Summary**: Files modified, lines added/deleted
2. **Test Results**: Coverage percentage, tests passed/failed
3. **Git Commit**: Commit hash and message
4. **Blockers**: Any issues encountered that need human intervention

**Phase 3 Backend Success Criteria**:
- ✅ All backend implementations complete
- ✅ All tests passing
- ✅ Coverage ≥ 80%
- ✅ No linting/type errors
- ✅ Git commit created
```

---

### 🎨 Agent B: Frontend Implementation

**Agent**: Frontend Implementation Agent (`docs/prompts/agents/05_FRONTEND_IMPLEMENTATION_AGENT.md`)
**Duration**: 60-90 minutes

#### 📋 Frontend Agent Launch Prompt

```markdown
You are the **Frontend Implementation Agent** for the Episode Detail Pages feature.

**Context**:
- Feature: DD-EpisodeDetail-Pages - Episode detail page with audio streaming
- Workflow: Workflow A (Full Pipeline)
- Current Phase: Phase 3 - Frontend Implementation
- Previous Phases: Phase 1 ✅ APPROVED, Phase 2 ✅ VALIDATED

**Your Mission**:
Implement frontend components for episode detail page following **Test-Driven Development (TDD)**.

**Input Documents**:
1. **Design Document**: `docs/design/DD-EpisodeDetail-Pages.md` (READ COMPLETELY - see Section 6)
2. **Generated Types**: `frontend/src/types/api/episodes.generated.ts` (USE THESE TYPES)
3. **Test Strategy**: `docs/design/TS-EpisodeDetail-Pages.md` (COMPONENT TEST REQUIREMENTS)
4. **Existing Page**: `frontend/app/(dashboard)/podcasts/[id]/episodes/[episode_id]/page.tsx`

**Implementation Scope** (from Design Document Section 6):

### 1. WaveformAudioPlayer Component

**File**: `frontend/components/episodes/WaveformAudioPlayer.tsx` (CREATE NEW)

**TDD Workflow**:

#### 🔴 RED: Write Component Tests First

Create: `frontend/tests/components/WaveformAudioPlayer.test.tsx`

```typescript
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { WaveformAudioPlayer } from '@/components/episodes/WaveformAudioPlayer';

describe('WaveformAudioPlayer', () => {
  const defaultProps = {
    audioUrl: '/api/v1/episodes/42/audio',
    episodeTitle: 'Test Episode',
    durationSeconds: 1800,
  };

  it('renders waveform with 100 bars', () => {
    render(<WaveformAudioPlayer {...defaultProps} />);

    const waveformBars = screen.getAllByTestId(/waveform-bar-/);
    expect(waveformBars).toHaveLength(100);
  });

  it('plays audio when play button clicked', async () => {
    render(<WaveformAudioPlayer {...defaultProps} />);

    const playButton = screen.getByRole('button', { name: /play/i });
    fireEvent.click(playButton);

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /pause/i })).toBeInTheDocument();
    });
  });

  it('seeks to position when waveform bar clicked', async () => {
    render(<WaveformAudioPlayer {...defaultProps} />);

    const waveformBar50 = screen.getByTestId('waveform-bar-50');
    fireEvent.click(waveformBar50);

    // Audio should seek to approximately 50% of duration
    // Test current time display updates
    await waitFor(() => {
      const currentTime = screen.getByTestId('current-time');
      // Should be around 15:00 (50% of 30:00)
      expect(currentTime).toHaveTextContent(/15:/);
    });
  });

  it('updates current time as audio plays', async () => {
    render(<WaveformAudioPlayer {...defaultProps} />);

    const playButton = screen.getByRole('button', { name: /play/i });
    fireEvent.click(playButton);

    // Mock time update (audio element fires timeupdate events)
    const audioElement = screen.getByRole('audio') as HTMLAudioElement;
    Object.defineProperty(audioElement, 'currentTime', { value: 60 });
    fireEvent.timeUpdate(audioElement);

    const currentTime = screen.getByTestId('current-time');
    expect(currentTime).toHaveTextContent('01:00');
  });

  // Add more tests from Test Strategy Document...
});
```

**Run tests** - they should FAIL (RED) ❌

#### 🟢 GREEN: Implement Component

Create: `frontend/components/episodes/WaveformAudioPlayer.tsx`

```typescript
'use client';

import { useState, useRef, useEffect } from 'react';
import { Play, Pause, Volume2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Slider } from '@/components/ui/slider';
import { formatDuration } from '@/lib/types/episode';

interface WaveformAudioPlayerProps {
  audioUrl: string;
  episodeTitle: string;
  durationSeconds?: number;
  downloadUrl?: string;
}

export function WaveformAudioPlayer({
  audioUrl,
  episodeTitle,
  durationSeconds,
  downloadUrl
}: WaveformAudioPlayerProps) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [volume, setVolume] = useState(1.0);
  const audioRef = useRef<HTMLAudioElement>(null);

  const handlePlayPause = () => {
    if (audioRef.current) {
      if (isPlaying) {
        audioRef.current.pause();
      } else {
        audioRef.current.play();
      }
      setIsPlaying(!isPlaying);
    }
  };

  const handleSeek = (barIndex: number) => {
    if (audioRef.current && durationSeconds) {
      const seekTime = (barIndex / 100) * durationSeconds;
      audioRef.current.currentTime = seekTime;
      setCurrentTime(seekTime);
    }
  };

  const handleTimeUpdate = () => {
    if (audioRef.current) {
      setCurrentTime(audioRef.current.currentTime);
    }
  };

  const handleVolumeChange = (value: number[]) => {
    const newVolume = value[0];
    setVolume(newVolume);
    if (audioRef.current) {
      audioRef.current.volume = newVolume;
    }
  };

  return (
    <div className="bg-card rounded-lg p-6 border">
      {/* Audio Element (hidden) */}
      <audio
        ref={audioRef}
        src={audioUrl}
        onTimeUpdate={handleTimeUpdate}
        data-testid="audio-element"
      />

      {/* Waveform Visualization */}
      <div className="flex items-end gap-0.5 h-24 mb-4">
        {Array.from({ length: 100 }).map((_, i) => {
          const height = Math.random() * 60 + 40; // Random heights 40-100%
          const isActive = (currentTime / (durationSeconds || 1)) * 100 > i;

          return (
            <button
              key={i}
              data-testid={`waveform-bar-${i}`}
              className={`flex-1 rounded-sm transition-colors cursor-pointer ${
                isActive ? 'bg-primary' : 'bg-muted hover:bg-muted-foreground/20'
              }`}
              style={{ height: `${height}%` }}
              onClick={() => handleSeek(i)}
              aria-label={`Seek to ${i}%`}
            />
          );
        })}
      </div>

      {/* Controls */}
      <div className="flex items-center gap-4">
        {/* Play/Pause Button */}
        <Button
          variant="outline"
          size="icon"
          onClick={handlePlayPause}
          aria-label={isPlaying ? 'Pause' : 'Play'}
        >
          {isPlaying ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
        </Button>

        {/* Time Display */}
        <div className="flex gap-2 text-sm text-muted-foreground">
          <span data-testid="current-time">{formatDuration(currentTime)}</span>
          <span>/</span>
          <span data-testid="duration">{formatDuration(durationSeconds)}</span>
        </div>

        {/* Volume Control */}
        <div className="flex items-center gap-2 ml-auto">
          <Volume2 className="h-4 w-4" />
          <Slider
            value={[volume]}
            min={0}
            max={1}
            step={0.1}
            onValueChange={handleVolumeChange}
            className="w-24"
          />
        </div>

        {/* Download Button */}
        {downloadUrl && (
          <Button variant="outline" size="sm" asChild>
            <a href={downloadUrl} download data-testid="download-button">
              Download
            </a>
          </Button>
        )}
      </div>
    </div>
  );
}
```

**Run tests again** - they should PASS (GREEN) ✅

#### 🔵 REFACTOR: Polish Component

- Add error handling for audio loading failures
- Optimize waveform rendering performance
- Extract audio logic to custom hook
- Add accessibility features (WCAG 2.1 AA)

### 2. Additional Components

Implement following the same TDD pattern:

- **InteractiveSegmentTimeline** (`frontend/components/episodes/InteractiveSegmentTimeline.tsx`)
- **TopicCards** (`frontend/components/episodes/TopicCards.tsx`)
- **EpisodeDetailHeader** (`frontend/components/episodes/EpisodeDetailHeader.tsx`)
- **SourceArticlesSection** (`frontend/components/episodes/SourceArticlesSection.tsx`)

### 3. API Integration

**File**: `frontend/lib/api/episodes.ts` (ENHANCE EXISTING)

Add React Query hook for enhanced episode detail:

```typescript
import { useQuery } from '@tanstack/react-query';
import { apiClient } from './client';
import type { EpisodeDetailResponse } from '@/src/types/api/episodes.generated';

export function useEpisodeDetail(episodeId: number) {
  return useQuery({
    queryKey: ['episode', episodeId],
    queryFn: async (): Promise<EpisodeDetailResponse> => {
      const response = await apiClient.get(`/api/v1/episodes/${episodeId}`);
      return response.data;
    },
    refetchInterval: (data) => {
      // Poll every 5s if episode is in progress
      return data?.status && isEpisodeInProgress(data.status) ? 5000 : false;
    },
    refetchIntervalInBackground: false, // Only poll when tab visible
  });
}
```

### 4. Update Episode Detail Page

**File**: `frontend/app/(dashboard)/podcasts/[id]/episodes/[episode_id]/page.tsx` (MODIFY)

Replace mock data with real API calls:

```typescript
'use client';

import { useParams } from 'next/navigation';
import { useEpisodeDetail } from '@/lib/api/episodes';
import { WaveformAudioPlayer } from '@/components/episodes/WaveformAudioPlayer';
import { InteractiveSegmentTimeline } from '@/components/episodes/InteractiveSegmentTimeline';
import { TopicCards } from '@/components/episodes/TopicCards';
import { SourceArticlesSection } from '@/components/episodes/SourceArticlesSection';
import { EpisodeDetailHeader } from '@/components/episodes/EpisodeDetailHeader';

export default function EpisodeDetailPage() {
  const params = useParams();
  const episodeId = Number(params.episode_id);

  const { data: episode, isLoading, error } = useEpisodeDetail(episodeId);

  // Loading/error states...

  if (!episode) return <div>Episode not found</div>;

  const isCompleted = episode.status === 'completed';

  return (
    <div className="container py-8 max-w-7xl">
      <EpisodeDetailHeader episode={episode} />

      {isCompleted && episode.audioStreamUrl && (
        <WaveformAudioPlayer
          audioUrl={episode.audioStreamUrl}
          episodeTitle={episode.title || ''}
          durationSeconds={episode.audioDurationSeconds}
        />
      )}

      {episode.segments && episode.segments.length > 0 && (
        <InteractiveSegmentTimeline segments={episode.segments} />
      )}

      {episode.topics && episode.topics.length > 0 && (
        <TopicCards topics={episode.topics} />
      )}

      {episode.articles && episode.articles.length > 0 && (
        <SourceArticlesSection articles={episode.articles} />
      )}
    </div>
  );
}
```

**CRITICAL RULES**:
1. ✅ **Use Generated Types**: Import from `frontend/src/types/api/episodes.generated.ts`
2. ✅ **Follow TDD**: Component tests before implementation
3. ✅ **70%+ Coverage**: Run `npm run test:coverage`
4. ✅ **Accessibility**: WCAG 2.1 AA compliance (axe-core)
5. ✅ **No Client-Side Secrets**: All API keys in server environment variables

**Completion Checklist**:
- [ ] WaveformAudioPlayer component with tests
- [ ] InteractiveSegmentTimeline component with tests
- [ ] TopicCards component with tests
- [ ] EpisodeDetailHeader component with tests
- [ ] SourceArticlesSection component with tests
- [ ] useEpisodeDetail hook implemented
- [ ] Episode detail page updated with real API
- [ ] All component tests passing
- [ ] Test coverage ≥ 70%
- [ ] No linting errors (`npm run lint`)
- [ ] No type errors (`npm run type-check`)
- [ ] Accessibility tests pass (axe-core)
- [ ] Git commit created

**Output Requirements**:

When complete, provide:
1. **Implementation Summary**: Files created/modified, components built
2. **Test Results**: Coverage percentage, tests passed/failed
3. **Accessibility Report**: axe-core scan results
4. **Git Commit**: Commit hash and message

**Phase 3 Frontend Success Criteria**:
- ✅ All frontend components complete
- ✅ All tests passing
- ✅ Coverage ≥ 70%
- ✅ No accessibility violations
- ✅ No linting/type errors
- ✅ Git commit created
```

---

### 🎯 Phase 3 Success Criteria (Both Agents)

**Backend**:
- ✅ Enhanced episode service with topics and articles
- ✅ Audio streaming service created
- ✅ Two new endpoints added
- ✅ All tests passing, coverage ≥ 80%

**Frontend**:
- ✅ 5 components created (WaveformAudioPlayer, SegmentTimeline, TopicCards, Header, SourceArticles)
- ✅ API integration complete
- ✅ Episode detail page updated
- ✅ All tests passing, coverage ≥ 70%

**Proceed to Phase 4 when both agents complete successfully.**

---

## Phase 4: Code Review

**Agent**: Code Reviewer Agent (`docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`)
**Purpose**: Review architecture, security, performance, and best practices
**Duration**: 15-20 minutes

### 📋 Code Review Agent Launch Prompt

```markdown
You are the **Code Reviewer Agent** for the Episode Detail Pages feature.

**Context**:
- Feature: DD-EpisodeDetail-Pages - Episode detail page with audio streaming
- Workflow: Workflow A (Full Pipeline)
- Current Phase: Phase 4 - Code Review
- Previous Phase: Phase 3 ✅ IMPLEMENTED (Backend + Frontend)

**Your Mission**:
Perform comprehensive code review following PodForger quality standards.

**Input Documents**:
1. **Design Document**: `docs/design/DD-EpisodeDetail-Pages.md`
2. **AI Development Guideline**: `docs/AI_DEVELOPMENT_GUIDELINE.md` (CHECKLISTS)
3. **Test Strategy**: `docs/design/TS-EpisodeDetail-Pages.md`

**Review Scope**:
All code changes from Phase 3 (Backend + Frontend implementations)

**Critical Verification Checklists** (from AI_DEVELOPMENT_GUIDELINE.md):

### 1. TDD Verification ⚠️ CRITICAL

```markdown
[ ] 1. Tests Written BEFORE Implementation
    - Review git commit history
    - Tests should appear in commits before implementation code
    - If not verifiable via git, check test coverage is comprehensive

[ ] 2. Test Coverage
    - Backend: pytest --cov=backend --cov-report=term-missing
    - Must show overall coverage ≥ 80%
    - Frontend: npm run test:coverage
    - Must show overall coverage ≥ 70%

[ ] 3. Test Quality
    - Tests follow AAA pattern (Arrange, Act, Assert)
    - Tests are isolated (don't depend on each other)
    - Tests use descriptive names
    - Tests cover happy path + error cases + edge cases

[ ] 4. All Tests Pass
    - Backend: 100% pass rate
    - Frontend: 100% pass rate
    - No skipped tests
```

**Auto-Fail Criteria**:
- ❌ Test coverage < 80% (backend) or < 70% (frontend)
- ❌ Any tests failing
- ❌ Critical code paths not tested

### 2. API Endpoint Alignment ⚠️ CRITICAL

```markdown
[ ] 1. Backend Endpoints Implemented
    - Search backend code for: @router.get("/episodes/{episode_id}/audio")
    - Search backend code for: @router.get("/episodes/{episode_id}/segments/{segment_id}/audio")
    - Verify both endpoints exist

[ ] 2. Frontend API Calls Match
    - Search frontend code for API calls to episode endpoints
    - Verify URLs match backend routes exactly
    - Example: frontend calls `/api/v1/episodes/42/audio` → backend has `@router.get("/{episode_id}/audio")`

[ ] 3. Contract Compliance
    - Backend uses generated Pydantic models from `backend/app/schemas/episodes_generated.py`
    - Frontend uses generated TypeScript types from `frontend/src/types/api/episodes.generated.ts`
    - No manual type definitions that duplicate generated types
```

**Auto-Fail Criteria**:
- ❌ Frontend URL ≠ Backend URL
- ❌ Manual types used instead of generated types
- ❌ Response schema doesn't match OpenAPI contract

### 3. Security Verification ⚠️ HIGH

```markdown
[ ] 1. Access Control (is_public Flag)
    - Verify `check_episode_access()` function respects `is_public` flag
    - Public podcasts (is_public=true): Any authenticated user can access
    - Private podcasts (is_public=false): Only owner can access
    - Test cases exist for both scenarios

[ ] 2. Input Validation
    - All user inputs validated (type, length, format)
    - No SQL injection vulnerabilities (use parameterized queries)
    - Path traversal prevented in audio file serving

[ ] 3. Security Scanning
    - Run: bandit -r backend/
    - No HIGH or CRITICAL severity issues

[ ] 4. Secrets Management
    - No hardcoded secrets (API keys, passwords)
    - No secrets in frontend code
```

**Auto-Fail Criteria**:
- ❌ Authentication bypass vulnerability
- ❌ Missing authorization checks
- ❌ SQL injection vulnerability
- ❌ Path traversal vulnerability

### 4. Performance Verification 📊 MEDIUM

```markdown
[ ] 1. Database Query Optimization
    - No N+1 queries in `get_episode_detail()`
    - Use eager loading for topics and articles (joinedload)
    - Appropriate indexes exist on queried columns

[ ] 2. API Response Time
    - Episode detail endpoint should respond in < 500ms
    - Audio streaming should start in < 200ms (first byte)

[ ] 3. Resource Management
    - Audio file handles properly closed
    - Database connections released
    - No memory leaks in streaming logic
```

### 5. Code Quality 📋 MEDIUM

```markdown
[ ] 1. No Partial Implementations
    - No TODO comments in production code
    - No stub functions that raise NotImplementedError
    - All features fully implemented

[ ] 2. Error Handling
    - All endpoints have try/catch blocks
    - Meaningful error messages returned
    - HTTP status codes correct (404, 403, 416, etc.)

[ ] 3. Code Style
    - Backend: ruff check backend/ passes
    - Backend: mypy backend/ passes
    - Frontend: npm run lint passes
    - Frontend: npm run type-check passes

[ ] 4. Documentation
    - All public functions have docstrings
    - Complex logic has inline comments
    - API endpoints documented in code
```

**Review Report Structure**:

Create a comprehensive review report:

```markdown
# Code Review Report: Episode Detail Pages

**Feature**: DD-EpisodeDetail-Pages
**Reviewed By**: Code Reviewer Agent
**Date**: 2025-11-17
**Review Duration**: 15 minutes

---

## Executive Summary

**Overall Status**: [PASS | FAIL]
**Risk Level**: [LOW | MEDIUM | HIGH]
**Recommendation**: [APPROVE | REQUEST CHANGES | REJECT]

---

## Critical Issues 🔴 (Must Fix Before Merge)

[List all CRITICAL issues found, or state "None"]

### Issue #1: [Title]
- **Severity**: CRITICAL
- **Category**: [Security | Data Loss | Breaking Change | Test Coverage]
- **Location**: `file/path.py:line_number`
- **Description**: [Detailed description]
- **Impact**: [What could go wrong]
- **Fix Required**: [Specific fix needed]
- **Auto-Fail**: ✅ YES - Blocks merge

---

## High Priority Issues 🟠 (Should Fix Before Merge)

[List all HIGH issues, or state "None"]

### Issue #1: [Title]
- **Severity**: HIGH
- **Category**: [Performance | Security | Documentation]
- **Location**: `file/path.py:line_number`
- **Description**: [Detailed description]
- **Recommendation**: [How to fix]

---

## Medium Priority Issues 🟡 (Can Defer to Follow-Up)

[List all MEDIUM issues, or state "None"]

---

## Low Priority Suggestions ⚪ (Nice to Have)

[List all LOW suggestions, or state "None"]

---

## Verification Results

### TDD Compliance ✅
- [✓] Tests written before implementation (verified via git history)
- [✓] Backend coverage: 87% (target: 80%+) ✅ PASS
- [✓] Frontend coverage: 75% (target: 70%+) ✅ PASS
- [✓] All tests passing: 142/142 ✅ PASS

### API Alignment ✅
- [✓] Backend endpoints match frontend calls
- [✓] Generated types used (no manual duplicates)
- [✓] OpenAPI contract compliance verified

### Security ✅
- [✓] Access control implemented correctly (is_public flag)
- [✓] Input validation present
- [✓] Security scan clean (0 HIGH/CRITICAL issues)
- [✓] No hardcoded secrets

### Performance ✅
- [✓] No N+1 queries detected
- [✓] Database indexes appropriate
- [✓] Resource management correct

### Code Quality ✅
- [✓] No partial implementations
- [✓] Error handling comprehensive
- [✓] Linting passes (ruff, eslint)
- [✓] Type checking passes (mypy, tsc)

---

## Detailed Analysis

### Backend Review

**Files Reviewed**:
- `backend/app/services/episode_service.py` (get_episode_detail enhanced)
- `backend/app/services/audio_streaming_service.py` (new)
- `backend/app/api/v1/episodes.py` (2 new endpoints)
- `backend/tests/unit/services/test_episode_service_detail.py` (new)
- `backend/tests/unit/services/test_audio_streaming_service.py` (new)
- `backend/tests/integration/api/test_audio_streaming_api.py` (new)

**Strengths**:
- Excellent TDD discipline (tests committed before implementation)
- Comprehensive error handling for all edge cases
- Proper use of generated Pydantic models
- Database queries optimized with eager loading

**Concerns**:
[List any concerns, or state "None"]

### Frontend Review

**Files Reviewed**:
- `frontend/components/episodes/WaveformAudioPlayer.tsx` (new)
- `frontend/components/episodes/InteractiveSegmentTimeline.tsx` (new)
- `frontend/components/episodes/TopicCards.tsx` (new)
- `frontend/components/episodes/EpisodeDetailHeader.tsx` (new)
- `frontend/components/episodes/SourceArticlesSection.tsx` (new)
- `frontend/lib/api/episodes.ts` (enhanced)
- `frontend/app/(dashboard)/podcasts/[id]/episodes/[episode_id]/page.tsx` (updated)
- `frontend/tests/components/*.test.tsx` (new)

**Strengths**:
- All components follow TDD approach
- Accessibility features implemented (WCAG 2.1 AA)
- Proper use of generated TypeScript types
- React Query used correctly for API integration

**Concerns**:
[List any concerns, or state "None"]

---

## Failure Routing Decision

[If review FAILS, specify which phase to return to]

- [ ] Return to Phase 1 (Design flaw - wrong approach)
- [ ] Return to Phase 2 (Contract violation - regenerate types)
- [ ] Return to Phase 3 (Implementation bug - fix code)
- [ ] Auto-fix in Phase 4 (Minor style issues only)

**Reasoning**: [Explain why this routing]

---

## Final Decision

**Status**: [PASS | FAIL]

**PASS Criteria Met**:
- [ ] Zero CRITICAL issues
- [ ] Zero HIGH issues (or all documented and approved)
- [ ] Test coverage targets met
- [ ] All automated checks pass

**Next Phase**: [Phase 5: Test Impact Analysis | Return to Phase X]

---

**Reviewer**: Code Reviewer Agent
**Review Completed**: 2025-11-17 14:30:00 UTC
```

**Critical Instructions**:

1. **Be Thorough**: Review EVERY file modified in Phase 3
2. **Use Automated Tools**: Run linters, type checkers, security scanners
3. **Check Git History**: Verify TDD compliance via commit order
4. **Test Coverage**: Actually run coverage tools, don't estimate
5. **Contract Compliance**: Verify generated types are used, not manual types
6. **Security Focus**: Authentication and authorization are CRITICAL
7. **No False Positives**: Only flag real issues, not style preferences

**Output Requirements**:
- Complete code review report in markdown format
- PASS/FAIL decision with clear justification
- If FAIL: Specific issues list with locations and fixes
- If PASS: Proceed to Phase 5

---

**Agent Success Criteria**:
- ✅ Comprehensive review report generated
- ✅ All critical checklists verified
- ✅ Clear PASS/FAIL decision
- ✅ Specific routing decision if FAIL
```

### 🎯 Phase 4 Outcomes

**If PASS** ✅:
- Proceed to Phase 5: Test Impact Analysis
- Review report saved for documentation

**If FAIL** ❌:
- Follow failure routing decision:
  - **Return to Phase 1**: Design flaw detected
  - **Return to Phase 2**: Contract violation detected
  - **Return to Phase 3**: Implementation bugs detected
  - **Auto-fix in Phase 4**: Minor style issues only

**Max Retries**: 3 loops through Phase 3 → Phase 4 before escalating to human

---

## Phase 5: Test Impact Analysis

**Agent**: Test Impact Analyzer Agent (`docs/prompts/agents/07_TEST_IMPACT_ANALYZER_AGENT.md`)
**Purpose**: Identify and update affected tests, ensure coverage maintained
**Duration**: 15-20 minutes

### 📋 Test Impact Analyzer Agent Launch Prompt

```markdown
You are the **Test Impact Analyzer Agent** for the Episode Detail Pages feature.

**Context**:
- Feature: DD-EpisodeDetail-Pages
- Workflow: Workflow A (Full Pipeline)
- Current Phase: Phase 5 - Test Impact Analysis
- Previous Phase: Phase 4 ✅ CODE REVIEW PASSED

**Your Mission**:
Identify all tests affected by Phase 3 code changes and update/verify them.

**Analysis Steps**:

### Step 1: Identify Modified Files

Run git diff to find all changed files since feature branch creation:

```bash
git diff main...HEAD --name-only
```

Expected files:
- Backend: `backend/app/services/episode_service.py`, `backend/app/services/audio_streaming_service.py`, `backend/app/api/v1/episodes.py`
- Frontend: `frontend/components/episodes/*.tsx`, `frontend/lib/api/episodes.ts`, `frontend/app/(dashboard)/podcasts/[id]/episodes/[episode_id]/page.tsx`

### Step 2: Search for Affected Tests

For each modified file, search for tests that reference it:

**Backend**:
```bash
# Find tests referencing episode_service.py
rg "episode_service" backend/tests/ --files-with-matches

# Find tests referencing episodes.py API
rg "GET.*episodes.*audio|/episodes/{.*}/audio" backend/tests/ --files-with-matches
```

**Frontend**:
```bash
# Find tests referencing episode components
rg "WaveformAudioPlayer|SegmentTimeline|TopicCards" frontend/tests/ --files-with-matches

# Find tests referencing episode API
rg "useEpisodeDetail|episodes.*audio" frontend/tests/ --files-with-matches
```

### Step 3: Categorize Affected Tests

Group tests into categories:

1. **Expected Failures** (Intentional changes):
   - Tests expecting old response format without topics
   - Tests expecting old response format without articles
   - Tests for old component structure

2. **Unexpected Failures** (Bugs!):
   - Tests that should still pass but don't
   - Indicates regression or unintended side effects

3. **Tests Needing Updates**:
   - Tests with outdated assertions
   - Tests with hardcoded expectations
   - Integration tests with old API responses

### Step 4: Update Affected Tests

For each test needing updates:

**Example: Update Episode Service Test**

Before (old test expecting no topics):
```python
def test_get_episode_detail():
    result = await episode_service.get_episode_detail(123)
    assert "topics" not in result  # OLD EXPECTATION
```

After (updated for new response):
```python
def test_get_episode_detail():
    result = await episode_service.get_episode_detail(123)
    assert "topics" in result  # NEW EXPECTATION
    assert isinstance(result["topics"], list)
```

### Step 5: Run Full Test Suite

**Backend Tests**:
```bash
cd backend
pytest --cov=backend --cov-report=term-missing --cov-report=html
```

**Frontend Tests**:
```bash
cd frontend
npm run test:coverage
```

**Coverage Verification**:
- Backend: Must maintain or improve from baseline (80%+)
- Frontend: Must maintain or improve from baseline (70%+)

### Step 6: Document Test Changes

Create test impact report:

```markdown
# Test Impact Analysis Report

**Feature**: DD-EpisodeDetail-Pages
**Analysis Date**: 2025-11-17

---

## Modified Files

### Backend (5 files)
- backend/app/services/episode_service.py
- backend/app/services/audio_streaming_service.py (new)
- backend/app/api/v1/episodes.py

### Frontend (8 files)
- frontend/components/episodes/WaveformAudioPlayer.tsx (new)
- frontend/components/episodes/InteractiveSegmentTimeline.tsx (new)
- frontend/components/episodes/TopicCards.tsx (new)
- frontend/components/episodes/EpisodeDetailHeader.tsx (new)
- frontend/components/episodes/SourceArticlesSection.tsx (new)
- frontend/lib/api/episodes.ts
- frontend/app/(dashboard)/podcasts/[id]/episodes/[episode_id]/page.tsx

---

## Affected Tests

### Tests Requiring Updates (12 files)
1. `backend/tests/integration/api/test_topic_api.py` - Updated expectations for episode topics
2. `backend/tests/integration/api/test_episode_api.py` - Updated response assertions
3. [List all affected tests...]

### Expected Failures Resolved (5 tests)
- `test_episode_detail_includes_topics`: Updated to expect topics array
- `test_episode_detail_includes_articles`: Updated to expect full article details
- [List all...]

### Unexpected Failures Investigated (0 tests)
[None found, or list with root cause analysis]

---

## Coverage Impact

### Backend Coverage
- **Before**: 82%
- **After**: 87%
- **Delta**: +5% ✅ IMPROVED

### Frontend Coverage
- **Before**: 68%
- **After**: 75%
- **Delta**: +7% ✅ IMPROVED

---

## Test Suite Results

### Backend
- **Total Tests**: 487
- **Passed**: 487
- **Failed**: 0
- **Duration**: 2m 15s

### Frontend
- **Total Tests**: 156
- **Passed**: 156
- **Failed**: 0
- **Duration**: 1m 42s

---

## Git Commit

```bash
git commit -m "Phase 5: Update affected tests and verify coverage

Test Impact Analysis:
- Updated 12 test files for new episode detail response
- Resolved 5 expected failures (topics and articles fields)
- Investigated 0 unexpected failures
- Backend coverage: 82% → 87% (+5%)
- Frontend coverage: 68% → 75% (+7%)

Test Results:
- Backend: 487/487 passed ✅
- Frontend: 156/156 passed ✅

All tests passing, coverage improved, ready for Phase 6."
```

---

## Next Phase

✅ Ready for Phase 6: Integration Validation
- All tests updated and passing
- Coverage targets exceeded
- No unexpected failures
```

**Output Requirements**:
1. **Test Impact Report**: Complete analysis document
2. **Updated Tests**: Git commit with all test updates
3. **Coverage Report**: Before/after comparison
4. **Test Results**: All tests passing confirmation

**Phase 5 Success Criteria**:
- ✅ All affected tests identified
- ✅ All tests updated and passing
- ✅ Coverage maintained or improved
- ✅ No unexpected failures
- ✅ Git commit created
```

### 🎯 Phase 5 Success Criteria

- ✅ Test impact analysis report complete
- ✅ All affected tests identified and categorized
- ✅ All tests updated and passing (100% pass rate)
- ✅ Coverage maintained: Backend ≥ 80%, Frontend ≥ 70%
- ✅ Git commit with test updates

**Proceed to Phase 6 when complete.**

---

## Phase 6: Integration Validation

**Type**: AUTOMATED SCRIPTS (No agent needed)
**Purpose**: Automated quality gates and validation
**Duration**: 10-15 minutes

### 🤖 Automated Validation Checks

**Run these checks in sequence (automated):**

### Check 1: Contract Compliance (Schemathesis)

Start the backend server and validate API matches OpenAPI:

```bash
# Terminal 1: Start backend
cd backend
docker-compose up backend

# Terminal 2: Run contract validation
schemathesis run \
  --base-url http://localhost:8000/api \
  --checks all \
  --hypothesis-max-examples=200 \
  api-contracts/v1/episodes-api.yaml

# Expected: All checks pass ✅
```

**Success Criteria**: All endpoint responses match OpenAPI schema

### Check 2: Database Schema Validation

Validate database schema matches documentation:

```bash
python scripts/validate-db-schema-consistency.py

# Compares actual database schema vs. docs/db_datamodel.md
# Expected: All tables documented, no drift ✅
```

**Success Criteria**: No schema drift detected

### Check 3: Full Test Suite

Run complete test suite with coverage:

**Backend**:
```bash
cd backend
pytest --cov=backend --cov-report=term-missing --cov-fail-under=80

# Expected: All tests pass, coverage ≥ 80% ✅
```

**Frontend**:
```bash
cd frontend
npm run test:coverage -- --coverage.thresholds.lines=70

# Expected: All tests pass, coverage ≥ 70% ✅
```

**Success Criteria**: 100% tests passing, coverage targets met

### Check 4: Type Checking

**Backend**:
```bash
cd backend
mypy backend/

# Expected: 0 type errors ✅
```

**Frontend**:
```bash
cd frontend
npm run type-check

# Expected: 0 type errors ✅
```

**Success Criteria**: No type errors

### Check 5: Linting

**Backend**:
```bash
cd backend
ruff check backend/

# Expected: 0 linting errors ✅
```

**Frontend**:
```bash
cd frontend
npm run lint

# Expected: 0 linting errors ✅
```

**Success Criteria**: No linting errors

### Check 6: Security Scan

**Backend**:
```bash
cd backend
bandit -r backend/

# Expected: 0 HIGH or CRITICAL issues ✅
```

**Frontend**:
```bash
cd frontend
npm audit --audit-level=high

# Expected: 0 high/critical vulnerabilities ✅
```

**Success Criteria**: No security vulnerabilities

### 📊 Validation Summary

Create validation summary report:

```markdown
# Integration Validation Summary

**Feature**: DD-EpisodeDetail-Pages
**Date**: 2025-11-17

---

## Validation Results

| Check | Status | Details |
|-------|--------|---------|
| Contract Compliance | ✅ PASS | 200/200 requests validated |
| Database Schema | ✅ PASS | No drift detected |
| Backend Tests | ✅ PASS | 487/487 passing, 87% coverage |
| Frontend Tests | ✅ PASS | 156/156 passing, 75% coverage |
| Backend Type Check | ✅ PASS | 0 errors |
| Frontend Type Check | ✅ PASS | 0 errors |
| Backend Linting | ✅ PASS | 0 errors |
| Frontend Linting | ✅ PASS | 0 errors |
| Backend Security | ✅ PASS | 0 HIGH/CRITICAL issues |
| Frontend Security | ✅ PASS | 0 vulnerabilities |

---

## Overall Status

**VALIDATION: PASS** ✅

All automated gates passed. Ready for Phase 7: E2E Testing.
```

### 🎯 Phase 6 Success Criteria

- ✅ All 6 automated checks pass
- ✅ Validation summary report created
- ✅ No manual intervention required

**If ANY check fails**: STOP and fix issues before proceeding

**Proceed to Phase 7 when all checks pass.**

---

## Phase 7: E2E Testing & Auto-Fix

**Purpose**: End-to-end testing with automated failure repair
**Duration**: 20-30 minutes

### Part A: E2E Test Execution (Automated)

Run Playwright E2E tests:

```bash
cd frontend
npx playwright test tests/e2e/episode-detail.spec.ts --reporter=list

# Expected: All E2E tests pass ✅
```

**Critical E2E Scenarios** (from Test Strategy):
1. User can view public episode detail as authenticated user
2. User cannot access private episode they don't own (403)
3. User can play episode audio
4. User can seek audio via waveform
5. User can play individual segment
6. User can expand topic research sources
7. User can download episode audio
8. User sees in-progress state for generating episode
9. User sees error message for failed episode

### Part B: Integration Fixer (If E2E Fails)

**Agent**: Integration Fixer Agent (`docs/prompts/agents/08_INTEGRATION_FIXER_AGENT.md`)
**Only launch if E2E tests fail**

#### 📋 Integration Fixer Agent Launch Prompt

```markdown
You are the **Integration Fixer Agent** for the Episode Detail Pages feature.

**Context**:
- Feature: DD-EpisodeDetail-Pages
- Workflow: Workflow A (Full Pipeline)
- Current Phase: Phase 7 - E2E Testing & Auto-Fix
- Trigger: E2E tests FAILED

**Your Mission**:
Analyze E2E test failures and apply automated fixes (max 2 attempts).

**Input**:
- E2E Test Failure Logs (from Playwright)
- Backend logs (if applicable)
- Frontend browser console logs (if applicable)

**Analysis Steps**:

### Step 1: Collect Failure Evidence

```bash
# Get detailed Playwright failure logs
npx playwright test tests/e2e/episode-detail.spec.ts --reporter=list --reporter=html

# Open HTML report for detailed analysis
npx playwright show-report

# Collect backend logs
docker-compose logs backend | tail -100

# Collect frontend console logs
# (Check Playwright trace files)
```

### Step 2: Categorize Failure Type

Determine root cause category:

1. **Contract Mismatch**: API response doesn't match expected schema
   - Example: Backend returns `topic_id` but frontend expects `topicId`
   - Fix: Check for snake_case vs camelCase issues

2. **Logic Bug**: Feature works but has incorrect behavior
   - Example: Audio doesn't play, seekbar doesn't update
   - Fix: Debug component logic

3. **Race Condition**: Timing issue in async operations
   - Example: API call not completed before assertion
   - Fix: Add proper waits

4. **Environment Issue**: Test environment setup problem
   - Example: Test database not seeded, audio files missing
   - Fix: Update test fixtures

### Step 3: Apply Fix (Max 2 Attempts)

**Attempt 1**:
1. Identify specific cause from logs
2. Apply targeted fix
3. Re-run E2E tests
4. If pass → Success, commit fix
5. If fail → Proceed to Attempt 2

**Attempt 2**:
1. Deeper investigation (add logging, debug)
2. Apply more comprehensive fix
3. Re-run E2E tests
4. If pass → Success, commit fix
5. If fail → Escalate to human

**Example Fix: Contract Mismatch**

```typescript
// Before (causing E2E failure)
const topic = episode.topics[0];
expect(topic.topicId).toBeDefined(); // ❌ Fails if backend returns "topic_id"

// After (fixed)
const topic = episode.topics[0];
expect(topic.topicId).toBeDefined(); // ✅ Works with camelCase from generated types
```

### Step 4: Document Fix

Create fix report:

```markdown
# Integration Fix Report

**Attempt**: 1 of 2
**Failure Type**: Contract Mismatch
**Root Cause**: Backend serialization not using camelCase aliases

**Failure Details**:
- E2E Test: "User can view episode detail with topics"
- Error: `Expected topic.topicId to be defined, received undefined`
- Backend Response: `{ topic_id: 456 }` (snake_case)
- Frontend Expected: `{ topicId: 456 }` (camelCase)

**Fix Applied**:
- Updated Pydantic model in `backend/app/schemas/episode.py`
- Added `serialization_alias="topicId"` to field definition
- Verified OpenAPI contract specifies camelCase

**Test Result After Fix**:
✅ All E2E tests passing (9/9)

**Git Commit**:
```bash
git commit -m "Phase 7: Fix contract mismatch in topic serialization

E2E test failure: topicId not found in response
Root cause: Pydantic model not using camelCase aliases
Fix: Added serialization_alias to match OpenAPI contract

E2E tests: 0/9 → 9/9 passing ✅
Attempt: 1 of 2 (success on first attempt)"
```

### Step 5: Success or Escalate

**If fixes succeed** (tests pass):
- Commit fixes with detailed message
- Report success to orchestrator
- Proceed to Phase 8

**If fixes fail after 2 attempts**:
- Create detailed failure report
- Escalate to human with:
  - Complete logs
  - Attempted fixes
  - Hypothesis for why fixes didn't work
- Wait for human intervention

---

**Agent Success Criteria**:
- ✅ E2E test failures analyzed
- ✅ Fix applied (max 2 attempts)
- ✅ All E2E tests passing
- ✅ Git commit with fix details

**Escalation Criteria** (human needed):
- ❌ E2E tests still failing after 2 fix attempts
- ❌ Unknown failure type (can't categorize)
- ❌ Infrastructure issues (database, docker, etc.)
```

### 🎯 Phase 7 Outcomes

**If E2E Pass on First Run** ✅:
- No Integration Fixer needed
- Proceed directly to Phase 8

**If E2E Fail → Auto-Fix Succeeds** ✅:
- Integration Fixer applied fixes
- E2E tests now passing
- Proceed to Phase 8

**If E2E Fail → Auto-Fix Fails** ❌:
- Escalate to human
- Human investigates and fixes manually
- Re-run Phase 7 after human fixes

---

## Phase 8: Human Approval & Merge

**Type**: HUMAN CHECKPOINT (FINAL)
**Purpose**: Human reviews all work and approves merge
**Duration**: 15-30 minutes

### 📋 GitHub Pull Request Creation (Automated)

Create PR with comprehensive summary:

```bash
gh pr create \
  --title "[READY] Feature: Episode Detail Pages with Audio Streaming" \
  --label "ready-for-review,workflow-a-full,risk-medium" \
  --body "$(cat <<'EOF'
## Summary

Implements episode detail pages with audio streaming, interactive segment timeline, topics with research sources, and source articles display.

**Features Added**:
- Enhanced episode detail API with topics and articles
- Audio streaming endpoints with HTTP range request support
- WaveformAudioPlayer component with seek functionality
- Interactive segment timeline
- Topics with expandable research sources
- Source articles section
- Access control respecting `is_public` flag

---

## Risk Assessment

- **Risk Level**: MEDIUM (25/50)
- **Complexity**: Multi-component (Backend + Frontend + Database)
- **Workflow Used**: Workflow A (Full Pipeline - 9 Phases)

---

## Changes Overview

### Backend (312 additions, 45 deletions)
- `backend/app/services/episode_service.py`: Enhanced get_episode_detail() with topics and articles
- `backend/app/services/audio_streaming_service.py`: NEW - Audio streaming with range requests
- `backend/app/api/v1/episodes.py`: Added 2 new endpoints (audio streaming)
- `backend/tests/`: 65 new tests, 87% coverage

### Frontend (421 additions, 67 deletions)
- 5 new components: WaveformAudioPlayer, SegmentTimeline, TopicCards, Header, SourceArticles
- Updated episode detail page with real API integration
- `frontend/tests/`: 48 new component tests, 75% coverage

### Contracts & Types
- `api-contracts/v1/episodes-api.yaml`: 2 new endpoints, 4 enhanced schemas
- Generated TypeScript types (450 lines)
- Generated Pydantic models (320 lines)

### Documentation
- `docs/design/DD-EpisodeDetail-Pages.md`: 15,000 word design doc
- `docs/design/TS-EpisodeDetail-Pages.md`: 6,000 word test strategy
- `docs/api-design.md`: Updated with new endpoints

---

## Validation Results

### ✅ Phase 2: Contract Validation
- OpenAPI syntax validation: PASS
- TypeScript type generation: SUCCESS
- Pydantic model generation: SUCCESS
- Database consistency: VERIFIED

### ✅ Phase 4: Code Review
- **Status**: PASS
- TDD compliance: VERIFIED
- Test coverage: Backend 87%, Frontend 75% ✅
- Security scan: 0 vulnerabilities
- API alignment: VERIFIED
- 0 CRITICAL issues, 0 HIGH issues

### ✅ Phase 5: Test Impact Analysis
- Affected tests: 12 files updated
- Backend tests: 487/487 passing ✅
- Frontend tests: 156/156 passing ✅
- Coverage improved: +5% backend, +7% frontend

### ✅ Phase 6: Integration Validation
- Contract compliance (Schemathesis): PASS (200/200 requests)
- Database schema: PASS (no drift)
- Type checking: PASS (mypy, tsc)
- Linting: PASS (ruff, eslint)
- Security scan: PASS (bandit, npm audit)

### ✅ Phase 7: E2E Testing
- E2E tests: 9/9 passing ✅
- All critical user journeys validated
- Accessibility tests: PASS (WCAG 2.1 AA)

---

## Links

- **Design Document**: [DD-EpisodeDetail-Pages.md](docs/design/DD-EpisodeDetail-Pages.md)
- **Test Strategy**: [TS-EpisodeDetail-Pages.md](docs/design/TS-EpisodeDetail-Pages.md)
- **OpenAPI Contract**: [episodes-api.yaml](api-contracts/v1/episodes-api.yaml)

---

## Human Review Checklist

- [ ] **Design Approach**: Audio Editorial aesthetic is appropriate
- [ ] **Implementation Quality**: Code follows PodForger standards
- [ ] **Test Coverage**: 87% backend, 75% frontend is acceptable
- [ ] **Security**: Access control implementation is correct
- [ ] **Performance**: Audio streaming with range requests is optimal
- [ ] **Documentation**: All docs complete and accurate
- [ ] **Ready to Merge**: No concerns, approve merge to main

---

## Automated Validation Summary

| Phase | Result |
|-------|--------|
| Phase 2: Contract Validation | ✅ PASS |
| Phase 3: Implementation | ✅ COMPLETE |
| Phase 4: Code Review | ✅ PASS (0 CRITICAL, 0 HIGH) |
| Phase 5: Test Impact | ✅ PASS (643/643 tests) |
| Phase 6: Integration Validation | ✅ PASS (All gates) |
| Phase 7: E2E Testing | ✅ PASS (9/9 scenarios) |

**Workflow Status**: READY FOR MERGE ✅

---

**Automated by**: Claude Code Agent (Workflow A)
**Branch**: claude/feature-episode-detail-pages-{session-id}
**Duration**: 3.5 hours (Phase 0-7)
**Agent Calls**: 8 (Task Analyzer, Design Architect, Contract Validator, Backend Impl, Frontend Impl, Code Reviewer, Test Impact, Integration Fixer)
EOF
)"
```

### 🚦 Human Decision Points

**Review the PR and make one of three decisions:**

#### ✅ APPROVE → Merge to Main

If everything looks good:

1. Approve the PR on GitHub
2. Merge using squash merge strategy:
   ```bash
   git checkout main
   git merge --squash claude/feature-episode-detail-pages-{session-id}
   git commit -m "Add Episode Detail Pages with Audio Streaming

   Implements comprehensive episode detail page with:
   - Enhanced episode detail API (topics with research sources, articles with full details)
   - Audio streaming endpoints with HTTP range request support (seeking)
   - 5 new frontend components (WaveformAudioPlayer, SegmentTimeline, TopicCards, etc.)
   - Access control respecting is_public flag
   - Test coverage: 87% backend, 75% frontend
   - All E2E tests passing (9/9 critical paths)

   Workflow: A (Full Pipeline - 9 phases)
   Risk: MEDIUM (25/50)
   Reviewed-by: @username

   Closes #123
   "

   git push origin main
   ```

3. Delete feature branch:
   ```bash
   git branch -D claude/feature-episode-detail-pages-{session-id}
   git push origin --delete claude/feature-episode-detail-pages-{session-id}
   ```

4. **DONE** ✅ Feature complete and merged!

#### 🔄 REQUEST CHANGES → Agent Addresses Feedback

If minor changes needed:

1. Comment on PR with specific feedback
2. Re-launch appropriate agent (Backend or Frontend) to address feedback
3. Agent makes changes, runs tests, updates PR
4. Return to human review

#### ❌ REJECT → Close PR

If major issues or change of direction:

1. Close PR with explanation
2. Optionally: Return to Phase 1 with new requirements
3. Feature branch can be preserved or deleted

---

## 🎯 Workflow A Complete!

**When merged to main**:
- ✅ All 9 phases completed successfully
- ✅ Feature fully implemented with tests
- ✅ All quality gates passed
- ✅ Documentation updated
- ✅ Production ready

---

## Failure Handling Procedures

### Failure Routing Decision Tree

```
Phase Failure Detected
       ↓
  Categorize Issue
       ↓
  ┌────┴────┐
  ↓         ↓
Design    Contract
Flaw     Violation
  ↓         ↓
Return   Return
Phase 1  Phase 2

  ┌─────────────────┐
  ↓                 ↓
Implementation    Minor
Bug              Style
  ↓                 ↓
Return           Auto-fix
Phase 3          Phase 4
```

### Max Retry Limits

- **Phase 3 → Phase 4 loop**: 3 attempts max
- **Phase 7 Integration Fixer**: 2 attempts max
- **After max retries**: Escalate to human

### Escalation to Human

**When to escalate**:
- ❌ Max retries exceeded
- ❌ Infrastructure/environment issues
- ❌ Unclear failure type
- ❌ Contract changes needed (requires redesign)

**Escalation Process**:
1. Create detailed failure report with logs
2. Document attempted fixes
3. Provide hypothesis for root cause
4. Tag human reviewer on PR
5. Wait for human intervention

---

## Quick Reference: Agent Execution Order

```
Phase 0: Task Analyzer (DONE ✅)
         ↓
Phase 1: Design Architect (DONE ✅)
         ↓
   HUMAN CHECKPOINT ⏸️ (AWAITING APPROVAL)
         ↓
Phase 2: Contract Validator
         ↓
Phase 3: Backend + Frontend Implementation (PARALLEL)
         ↓
Phase 4: Code Reviewer
         ↓
Phase 5: Test Impact Analyzer
         ↓
Phase 6: Automated Scripts (No agent)
         ↓
Phase 7: E2E Tests + Integration Fixer (if needed)
         ↓
Phase 8: HUMAN APPROVAL ⏸️
         ↓
      MERGE ✅
```

---

**Document Created**: 2025-11-17
**Status**: Phase 1 Complete, Awaiting Human Approval
**Next Action**: Human reviews Phase 1 deliverables and approves/requests changes
