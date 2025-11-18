# Test Strategy: Episode Detail Pages

**Document Version**: 1.0
**Created**: 2025-11-17
**Related Documents**:
- Design Document: `DD-EpisodeDetail-Pages.md`
- API Contract: `api-contracts/v1/episodes-api.yaml`
- AI Development Guideline: `docs/AI_DEVELOPMENT_GUIDELINE.md`

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Test Pyramid & Strategy](#2-test-pyramid--strategy)
3. [Backend Testing Strategy](#3-backend-testing-strategy)
4. [Frontend Testing Strategy](#4-frontend-testing-strategy)
5. [Test Data & Fixtures](#5-test-data--fixtures)
6. [Coverage Requirements](#6-coverage-requirements)
7. [CI/CD Integration](#7-cicd-integration)
8. [Test Timeline](#8-test-timeline)

---

## 1. Executive Summary

This document defines the comprehensive testing strategy for the Episode Detail Pages feature, following Test-Driven Development (TDD) principles as mandated by `AI_DEVELOPMENT_GUIDELINE.md`.

### 1.1 Testing Philosophy

**Red-Green-Refactor Cycle (TDD)**
1. 🔴 **RED**: Write failing test first
2. 🟢 **GREEN**: Write minimal code to pass
3. 🔵 **REFACTOR**: Improve code quality
4. ✅ **VALIDATE**: Ensure coverage targets met

### 1.2 Coverage Targets

| Layer | Target | Enforcement |
|-------|--------|-------------|
| Backend Unit | 80%+ | CI blocking |
| Backend Integration | 80%+ | CI blocking |
| Frontend Component | 70%+ | CI blocking |
| Frontend Integration | 70%+ | CI blocking |
| E2E Critical Paths | 100% | Manual review |

### 1.3 Test Automation Levels

```
     E2E (10%)              Playwright - Full user journeys
    /         \
   /           \
Integration (20%)        FastAPI TestClient, React Query mocks
  /             \
 /               \
Unit Tests (70%)      pytest, React Testing Library
```

---

## 2. Test Pyramid & Strategy

### 2.1 Test Distribution

**Target Distribution**:
- **70% Unit Tests**: Fast, isolated, comprehensive coverage
- **20% Integration Tests**: API contracts, database interactions
- **10% E2E Tests**: Critical user paths, cross-system validation

### 2.2 Testing Principles

1. **Test Behavior, Not Implementation**: Focus on what the system does, not how
2. **Test Isolation**: Each test is independent and can run in any order
3. **Test Speed**: Unit tests < 100ms, Integration < 1s, E2E < 30s
4. **Test Clarity**: Descriptive names, clear assertions, minimal setup
5. **Test Maintainability**: DRY principles, reusable fixtures, helper functions

### 2.3 Testing Tools

| Layer | Backend | Frontend |
|-------|---------|----------|
| Unit | pytest 8.0+, pytest-asyncio | Vitest, React Testing Library |
| Integration | FastAPI TestClient, pytest | React Query + MSW (Mock Service Worker) |
| E2E | - | Playwright 1.40+ |
| Coverage | pytest-cov | Vitest coverage |
| Accessibility | - | axe-core, Pa11y |

---

## 3. Backend Testing Strategy

### 3.1 Unit Tests

#### 3.1.1 Episode Service Tests (`backend/tests/unit/services/test_episode_service.py`)

**Test Cases for Enhanced `get_episode_detail()`**:

```python
class TestEpisodeServiceGetDetail:
    """Unit tests for enhanced get_episode_detail() method."""

    async def test_get_episode_detail_includes_topics(self, db_session, sample_episode):
        """
        GIVEN an episode with 3 topics
        WHEN get_episode_detail() is called
        THEN response includes all 3 topics with correct fields
        """
        # Arrange: Create episode with topics
        # Act: Call get_episode_detail()
        # Assert: Verify topics array has 3 items with expected structure
        pass

    async def test_get_episode_detail_includes_research_sources(self, db_session):
        """
        GIVEN a topic with 2 research sources
        WHEN get_episode_detail() is called
        THEN response includes research sources for each topic
        """
        pass

    async def test_get_episode_detail_includes_articles(self, db_session):
        """
        GIVEN an episode with 5 articles
        WHEN get_episode_detail() is called
        THEN response includes all articles with full details (title, url, summary, rssSource)
        """
        pass

    async def test_get_episode_detail_empty_topics_and_articles(self, db_session):
        """
        GIVEN an episode with no topics or articles
        WHEN get_episode_detail() is called
        THEN response includes empty arrays (not null)
        """
        pass

    async def test_get_episode_detail_includes_podcast_cover_url(self, db_session):
        """
        GIVEN a podcast with cover image
        WHEN get_episode_detail() is called
        THEN response includes podcastCoverUrl
        """
        pass

    async def test_get_episode_detail_includes_audio_stream_url(self, db_session):
        """
        GIVEN a completed episode with audio file
        WHEN get_episode_detail() is called
        THEN response includes audioStreamUrl in format /api/v1/episodes/{id}/audio
        """
        pass

    async def test_get_episode_detail_not_found(self, db_session):
        """
        GIVEN an invalid episode ID
        WHEN get_episode_detail() is called
        THEN raises HTTPException with 404 status
        """
        pass
```

**Coverage Target**: 80%+ of episode_service.py get_episode_detail() method

---

#### 3.1.2 Audio Streaming Service Tests (`backend/tests/unit/services/test_audio_streaming_service.py`)

**Test Cases for New AudioStreamingService**:

```python
class TestAudioStreamingService:
    """Unit tests for AudioStreamingService."""

    async def test_stream_episode_audio_full_content(self, mock_audio_file):
        """
        GIVEN a valid episode audio file
        WHEN stream_episode_audio() is called without Range header
        THEN returns full FileResponse with 200 status
        """
        pass

    async def test_stream_episode_audio_range_request(self, mock_audio_file):
        """
        GIVEN a valid episode audio file
        WHEN stream_episode_audio() is called with Range: bytes=0-1023
        THEN returns partial content (206) with correct byte range
        """
        pass

    async def test_stream_episode_audio_invalid_range(self, mock_audio_file):
        """
        GIVEN a valid episode audio file
        WHEN stream_episode_audio() is called with invalid range (e.g., bytes=999999-)
        THEN returns 416 Range Not Satisfiable
        """
        pass

    async def test_stream_episode_audio_file_not_found(self):
        """
        GIVEN a non-existent audio file path
        WHEN stream_episode_audio() is called
        THEN raises HTTPException with 404 status
        """
        pass

    async def test_stream_segment_audio_success(self, mock_segment_audio):
        """
        GIVEN a valid segment audio file
        WHEN stream_segment_audio() is called
        THEN returns FileResponse with audio/mpeg content-type
        """
        pass

    async def test_get_audio_file_path_local_storage(self, settings_local):
        """
        GIVEN STORAGE_MODE=local
        WHEN _get_audio_file_path() is called
        THEN returns absolute file system path from LOCAL_STORAGE_PATH
        """
        pass

    async def test_validate_range_header_valid(self):
        """
        GIVEN Range header "bytes=0-1023" and file size 10000
        WHEN _validate_range_header() is called
        THEN returns (0, 1023) tuple
        """
        pass

    async def test_validate_range_header_invalid_format(self):
        """
        GIVEN malformed Range header "invalid"
        WHEN _validate_range_header() is called
        THEN returns None
        """
        pass
```

**Coverage Target**: 80%+ of audio_streaming_service.py

---

#### 3.1.3 Access Control Tests (`backend/tests/unit/api/test_episodes_access_control.py`)

**Test Cases for Enhanced Access Control**:

```python
class TestEpisodeAccessControl:
    """Unit tests for episode access control with is_public flag."""

    async def test_access_public_episode_as_authenticated_user(self, db_session):
        """
        GIVEN a podcast with is_public=True
        WHEN authenticated user requests episode
        THEN access is granted
        """
        pass

    async def test_access_private_episode_as_owner(self, db_session):
        """
        GIVEN a podcast with is_public=False owned by user A
        WHEN user A requests episode
        THEN access is granted
        """
        pass

    async def test_access_private_episode_as_non_owner(self, db_session):
        """
        GIVEN a podcast with is_public=False owned by user A
        WHEN user B requests episode
        THEN raises HTTPException with 403 status
        """
        pass

    async def test_access_episode_unauthenticated(self, db_session):
        """
        GIVEN any episode
        WHEN unauthenticated user requests episode
        THEN raises HTTPException with 401 status
        """
        pass

    async def test_access_nonexistent_episode(self, db_session):
        """
        GIVEN an invalid episode ID
        WHEN user requests episode
        THEN raises HTTPException with 404 status
        """
        pass
```

**Coverage Target**: 100% of access control logic paths

---

### 3.2 Integration Tests

#### 3.2.1 Episode Detail API Tests (`backend/tests/integration/api/test_episodes_api.py`)

**Test Cases for GET /api/v1/episodes/{id}**:

```python
class TestEpisodeDetailAPI:
    """Integration tests for episode detail API endpoint."""

    async def test_get_episode_detail_success_with_all_data(
        self, client: TestClient, db_session, auth_headers
    ):
        """
        GIVEN a completed episode with topics, articles, segments
        WHEN GET /api/v1/episodes/{id}
        THEN returns 200 with complete episode data including:
             - episodeId, title, description, status
             - podcastCoverUrl
             - audioStreamUrl
             - topics array with researchSources
             - articles array with full details
             - segments array with audioStreamUrl
        """
        # Arrange: Create full episode with all relationships
        # Act: GET request to endpoint
        # Assert: Response matches OpenAPI contract schema
        pass

    async def test_get_episode_detail_public_podcast(
        self, client: TestClient, db_session, auth_headers_user_b
    ):
        """
        GIVEN a podcast with is_public=True owned by user A
        WHEN user B makes GET /api/v1/episodes/{id}
        THEN returns 200 (access granted to public podcast)
        """
        pass

    async def test_get_episode_detail_private_podcast_forbidden(
        self, client: TestClient, db_session, auth_headers_user_b
    ):
        """
        GIVEN a podcast with is_public=False owned by user A
        WHEN user B makes GET /api/v1/episodes/{id}
        THEN returns 403 Forbidden
        """
        pass

    async def test_get_episode_detail_not_found(
        self, client: TestClient, auth_headers
    ):
        """
        GIVEN an invalid episode ID
        WHEN GET /api/v1/episodes/99999
        THEN returns 404 Not Found
        """
        pass
```

**Coverage Target**: 80%+ of episode detail endpoint code

---

#### 3.2.2 Audio Streaming API Tests (`backend/tests/integration/api/test_audio_streaming_api.py`)

**Test Cases for Audio Streaming Endpoints**:

```python
class TestAudioStreamingAPI:
    """Integration tests for audio streaming endpoints."""

    async def test_stream_episode_audio_full_content(
        self, client: TestClient, db_session, auth_headers, test_audio_file
    ):
        """
        GIVEN a completed episode with audio file
        WHEN GET /api/v1/episodes/{id}/audio
        THEN returns 200 with full audio content
             Content-Type: audio/mpeg
             Content-Length: {file_size}
        """
        pass

    async def test_stream_episode_audio_range_request(
        self, client: TestClient, db_session, auth_headers, test_audio_file
    ):
        """
        GIVEN a completed episode with audio file
        WHEN GET /api/v1/episodes/{id}/audio with Range: bytes=0-1023
        THEN returns 206 Partial Content
             Content-Range: bytes 0-1023/{total_size}
             Content-Length: 1024
        """
        pass

    async def test_stream_episode_audio_multiple_range_requests(
        self, client: TestClient, db_session, auth_headers, test_audio_file
    ):
        """
        GIVEN a completed episode with audio file
        WHEN multiple sequential range requests are made (simulating seeking)
        THEN each request returns correct byte range
        """
        pass

    async def test_stream_episode_audio_forbidden(
        self, client: TestClient, db_session, auth_headers_user_b, test_audio_file
    ):
        """
        GIVEN a private podcast episode owned by user A
        WHEN user B makes GET /api/v1/episodes/{id}/audio
        THEN returns 403 Forbidden
        """
        pass

    async def test_stream_episode_audio_not_found(
        self, client: TestClient, auth_headers
    ):
        """
        GIVEN an episode without audio file
        WHEN GET /api/v1/episodes/{id}/audio
        THEN returns 404 Not Found
        """
        pass

    async def test_stream_segment_audio_success(
        self, client: TestClient, db_session, auth_headers, test_segment_audio
    ):
        """
        GIVEN a segment with audio file
        WHEN GET /api/v1/episodes/{episode_id}/segments/{segment_id}/audio
        THEN returns 200 with segment audio content
        """
        pass

    async def test_stream_segment_audio_not_found(
        self, client: TestClient, auth_headers
    ):
        """
        GIVEN an invalid segment ID
        WHEN GET /api/v1/episodes/{id}/segments/99999/audio
        THEN returns 404 Not Found
        """
        pass
```

**Coverage Target**: 80%+ of audio streaming endpoints

---

#### 3.2.3 Performance Tests (`backend/tests/integration/performance/test_audio_streaming_performance.py`)

**Test Cases for Performance**:

```python
class TestAudioStreamingPerformance:
    """Performance tests for audio streaming."""

    async def test_stream_audio_response_time(
        self, client: TestClient, large_audio_file
    ):
        """
        GIVEN a 10MB audio file
        WHEN GET /api/v1/episodes/{id}/audio
        THEN initial response (headers) returned within 500ms
        """
        pass

    async def test_stream_audio_concurrent_requests(
        self, client: TestClient, auth_headers
    ):
        """
        GIVEN 10 concurrent users
        WHEN all request same audio file simultaneously
        THEN all requests succeed within 5 seconds
        """
        pass

    async def test_episode_detail_query_performance(
        self, client: TestClient, db_session
    ):
        """
        GIVEN an episode with 10 topics, 50 articles, 20 segments
        WHEN GET /api/v1/episodes/{id}
        THEN response time < 200ms
             Database queries < 10 (no N+1 queries)
        """
        pass
```

**Coverage Target**: Performance benchmarks documented

---

### 3.3 Backend Test Fixtures

**Location**: `backend/tests/conftest.py`

```python
@pytest.fixture
async def sample_episode_with_full_data(db_session):
    """
    Create a complete episode with:
    - 3 topics (with 2 research sources each)
    - 10 articles (with RSS sources)
    - 6 segments (intro, news, topic x3, outro)
    - Audio file path
    - Completed status
    """
    pass

@pytest.fixture
async def test_audio_file(tmp_path):
    """
    Create a temporary test audio file (MP3, 1MB).
    Returns: Path to audio file
    """
    pass

@pytest.fixture
async def auth_headers_owner(test_user_a):
    """
    Create authentication headers for podcast owner.
    """
    pass

@pytest.fixture
async def auth_headers_other_user(test_user_b):
    """
    Create authentication headers for non-owner user.
    """
    pass
```

---

## 4. Frontend Testing Strategy

### 4.1 Component Tests

#### 4.1.1 WaveformAudioPlayer Tests (`frontend/tests/components/WaveformAudioPlayer.test.tsx`)

**Test Cases**:

```typescript
describe('WaveformAudioPlayer', () => {
  it('renders waveform with 100 bars', () => {
    // GIVEN audioUrl and duration
    // WHEN component renders
    // THEN displays 100 waveform bars
  });

  it('plays audio when play button clicked', async () => {
    // GIVEN paused audio player
    // WHEN user clicks play button
    // THEN audio starts playing AND icon changes to pause
  });

  it('seeks to position when waveform bar clicked', async () => {
    // GIVEN playing audio at 10s
    // WHEN user clicks bar at 50% position
    // THEN audio seeks to 50% duration
  });

  it('updates current time as audio plays', async () => {
    // GIVEN playing audio
    // WHEN time progresses
    // THEN current time display updates (MM:SS format)
  });

  it('adjusts volume when slider moved', async () => {
    // GIVEN audio at 100% volume
    // WHEN user drags volume slider to 50%
    // THEN audio volume set to 0.5
  });

  it('displays download button when downloadUrl provided', () => {
    // GIVEN downloadUrl prop
    // WHEN component renders
    // THEN download button is visible
  });

  it('handles audio loading error gracefully', async () => {
    // GIVEN invalid audioUrl
    // WHEN component mounts
    // THEN displays error message "Failed to load audio"
  });
});
```

**Coverage Target**: 70%+ of WaveformAudioPlayer.tsx

---

#### 4.1.2 InteractiveSegmentTimeline Tests (`frontend/tests/components/InteractiveSegmentTimeline.test.tsx`)

**Test Cases**:

```typescript
describe('InteractiveSegmentTimeline', () => {
  const mockSegments = [
    { segmentId: 1, segmentType: 'intro', startTime: 0, durationSeconds: 30 },
    { segmentId: 2, segmentType: 'news', startTime: 30, durationSeconds: 120 },
    { segmentId: 3, segmentType: 'topic', startTime: 150, durationSeconds: 180 },
  ];

  it('renders timeline with correct number of segments', () => {
    // GIVEN 3 segments
    // WHEN component renders
    // THEN displays 3 segment blocks
  });

  it('displays segments with proportional widths', () => {
    // GIVEN segments with different durations
    // WHEN component renders
    // THEN segment widths proportional to duration
  });

  it('shows segment tooltip on hover', async () => {
    // GIVEN timeline with segments
    // WHEN user hovers over segment
    // THEN displays tooltip with segment type and duration
  });

  it('calls onSegmentClick when segment clicked', async () => {
    // GIVEN onSegmentClick callback
    // WHEN user clicks segment
    // THEN callback invoked with segment ID
  });

  it('displays play button on segment hover', async () => {
    // GIVEN segment with audioStreamUrl
    // WHEN user hovers over segment card
    // THEN play button appears
  });

  it('renders correct segment type icon', () => {
    // GIVEN segment type "intro"
    // WHEN component renders
    // THEN displays microphone icon
  });
});
```

**Coverage Target**: 70%+ of InteractiveSegmentTimeline.tsx

---

#### 4.1.3 TopicCards Tests (`frontend/tests/components/TopicCards.test.tsx`)

**Test Cases**:

```typescript
describe('TopicCards', () => {
  const mockTopics = [
    {
      topicId: 1,
      title: 'AI in Healthcare',
      description: 'Recent breakthroughs',
      researchSources: [
        { sourceId: 1, url: 'https://example.com', title: 'Study 1' },
        { sourceId: 2, url: 'https://example.com', title: 'Study 2' },
      ],
    },
  ];

  it('renders topic cards in grid layout', () => {
    // GIVEN 4 topics
    // WHEN component renders
    // THEN displays 2x2 grid (2 columns)
  });

  it('expands research sources when Show Sources clicked', async () => {
    // GIVEN topic with 2 research sources
    // WHEN user clicks "Show 2 Sources" button
    // THEN research sources list expands
  });

  it('displays external link icon for research sources', () => {
    // GIVEN expanded research sources
    // WHEN viewing sources
    // THEN each source has external link icon
  });

  it('opens research source in new tab when clicked', async () => {
    // GIVEN research source link
    // WHEN user clicks link
    // THEN opens in new tab (target="_blank")
  });

  it('handles topics with no research sources', () => {
    // GIVEN topic with empty researchSources array
    // WHEN component renders
    // THEN displays "No research sources available"
  });
});
```

**Coverage Target**: 70%+ of TopicCards.tsx

---

### 4.2 Integration Tests

#### 4.2.1 API Integration Tests (`frontend/tests/integration/api/episodeApi.test.ts`)

**Test Cases with Mock Service Worker (MSW)**:

```typescript
describe('Episode API Integration', () => {
  beforeEach(() => {
    // Setup MSW handlers for /api/v1/episodes endpoints
  });

  it('fetches episode detail with all data', async () => {
    // GIVEN MSW returns complete episode data
    // WHEN useEpisodeDetail(episodeId) hook is called
    // THEN returns episode with topics, articles, segments
  });

  it('handles 404 episode not found', async () => {
    // GIVEN MSW returns 404 error
    // WHEN useEpisodeDetail(999) hook is called
    // THEN error state is set with 404 message
  });

  it('handles 403 forbidden access', async () => {
    // GIVEN MSW returns 403 error
    // WHEN useEpisodeDetail(episodeId) hook is called
    // THEN error state is set with "Access denied" message
  });

  it('retries on network error', async () => {
    // GIVEN MSW returns network error then success
    // WHEN useEpisodeDetail hook is called
    // THEN retries request and eventually succeeds
  });
});
```

**Coverage Target**: 70%+ of API client code

---

### 4.3 End-to-End Tests

#### 4.3.1 Critical User Journeys (`frontend/tests/e2e/episode-detail.spec.ts`)

**Playwright E2E Tests**:

```typescript
import { test, expect } from '@playwright/test';

test.describe('Episode Detail Page - Critical Paths', () => {

  test('user can view public episode detail as authenticated user', async ({ page }) => {
    // GIVEN user is logged in AND episode is in public podcast
    // WHEN user navigates to /episodes/{id}
    // THEN page displays:
    //      - Episode title and metadata
    //      - Audio player with waveform
    //      - Segment timeline
    //      - Topics with research sources
    //      - Source articles
    await page.goto('/episodes/42');
    await expect(page.locator('h1')).toContainText('Episode 42');
    await expect(page.locator('[data-testid="audio-player"]')).toBeVisible();
    await expect(page.locator('[data-testid="segment-timeline"]')).toBeVisible();
    await expect(page.locator('[data-testid="topics-section"]')).toBeVisible();
  });

  test('user cannot access private episode they do not own', async ({ page }) => {
    // GIVEN user is logged in as User B AND episode is in private podcast owned by User A
    // WHEN user navigates to /episodes/{id}
    // THEN page displays "Access denied" error
    await page.goto('/episodes/99');
    await expect(page.locator('text=Access denied')).toBeVisible();
  });

  test('user can play episode audio', async ({ page }) => {
    // GIVEN user is on episode detail page with completed episode
    // WHEN user clicks play button
    // THEN audio starts playing
    //      AND play button changes to pause icon
    //      AND current time updates
    await page.goto('/episodes/42');
    await page.click('[data-testid="play-button"]');
    await expect(page.locator('[data-testid="play-button"]')).toHaveAttribute('aria-label', 'Pause');
    // Wait for audio to play 2 seconds
    await page.waitForTimeout(2000);
    await expect(page.locator('[data-testid="current-time"]')).not.toContainText('00:00');
  });

  test('user can seek audio by clicking waveform', async ({ page }) => {
    // GIVEN user is on episode detail page with playing audio
    // WHEN user clicks waveform at 50% position
    // THEN audio seeks to 50% of duration
    await page.goto('/episodes/42');
    await page.click('[data-testid="play-button"]');
    // Click waveform at 50% position
    const waveform = page.locator('[data-testid="waveform"]');
    const box = await waveform.boundingBox();
    await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
    // Verify current time is approximately 50% of duration
    const currentTime = await page.locator('[data-testid="current-time"]').textContent();
    const duration = await page.locator('[data-testid="duration"]').textContent();
    // Add assertion logic
  });

  test('user can play individual segment', async ({ page }) => {
    // GIVEN user is on episode detail page with segments
    // WHEN user clicks play button on segment card
    // THEN segment audio starts playing
    await page.goto('/episodes/42');
    await page.hover('[data-testid="segment-card-1"]');
    await page.click('[data-testid="segment-play-button-1"]');
    // Verify audio is playing (check for pause button)
    await expect(page.locator('[data-testid="play-button"]')).toHaveAttribute('aria-label', 'Pause');
  });

  test('user can expand topic research sources', async ({ page }) => {
    // GIVEN user is on episode detail page with topics
    // WHEN user clicks "Show Sources" button on topic card
    // THEN research sources list expands
    //      AND displays source titles and links
    await page.goto('/episodes/42');
    await page.click('[data-testid="show-sources-topic-1"]');
    await expect(page.locator('[data-testid="research-sources-topic-1"]')).toBeVisible();
    await expect(page.locator('[data-testid="research-source-1"]')).toBeVisible();
  });

  test('user can download episode audio', async ({ page }) => {
    // GIVEN user is on episode detail page with completed episode
    // WHEN user clicks download button
    // THEN browser initiates audio file download
    await page.goto('/episodes/42');
    const [download] = await Promise.all([
      page.waitForEvent('download'),
      page.click('[data-testid="download-button"]'),
    ]);
    expect(download.suggestedFilename()).toMatch(/\.mp3$/);
  });

  test('user sees in-progress state for generating episode', async ({ page }) => {
    // GIVEN episode status is "generating_audio"
    // WHEN user navigates to /episodes/{id}
    // THEN page displays generation progress component
    //      AND audio player is hidden
    await page.goto('/episodes/88'); // In-progress episode
    await expect(page.locator('[data-testid="generation-progress"]')).toBeVisible();
    await expect(page.locator('[data-testid="audio-player"]')).not.toBeVisible();
  });

  test('user sees error message for failed episode', async ({ page }) => {
    // GIVEN episode status is "failed"
    // WHEN user navigates to /episodes/{id}
    // THEN page displays error message
    //      AND Retry button is visible
    await page.goto('/episodes/77'); // Failed episode
    await expect(page.locator('text=Episode Generation Failed')).toBeVisible();
    await expect(page.locator('[data-testid="retry-button"]')).toBeVisible();
  });
});
```

**Coverage Target**: 100% of critical user paths

---

#### 4.3.2 Accessibility Tests (`frontend/tests/e2e/episode-detail-a11y.spec.ts`)

**Accessibility Validation**:

```typescript
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test.describe('Episode Detail Page - Accessibility', () => {

  test('page meets WCAG 2.1 AA standards', async ({ page }) => {
    // GIVEN episode detail page is loaded
    // WHEN running axe accessibility audit
    // THEN no violations found
    await page.goto('/episodes/42');
    const accessibilityScanResults = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa'])
      .analyze();

    expect(accessibilityScanResults.violations).toEqual([]);
  });

  test('audio player is keyboard accessible', async ({ page }) => {
    // GIVEN episode detail page with audio player
    // WHEN navigating with Tab key
    // THEN can focus play button, volume slider, download button
    //      AND can activate with Enter/Space
    await page.goto('/episodes/42');
    await page.keyboard.press('Tab'); // Focus play button
    await page.keyboard.press('Enter'); // Activate play
    await expect(page.locator('[data-testid="play-button"]')).toHaveAttribute('aria-label', 'Pause');
  });

  test('waveform bars have proper ARIA labels', async ({ page }) => {
    // GIVEN audio player with waveform
    // WHEN inspecting waveform bars
    // THEN each bar has aria-label with position info
    await page.goto('/episodes/42');
    const firstBar = page.locator('[data-testid="waveform-bar-0"]');
    await expect(firstBar).toHaveAttribute('aria-label', /Seek to/);
  });

  test('screen reader announces audio playback state', async ({ page }) => {
    // GIVEN audio player
    // WHEN play button is clicked
    // THEN aria-live region announces "Playing"
    await page.goto('/episodes/42');
    await page.click('[data-testid="play-button"]');
    const liveRegion = page.locator('[aria-live="polite"]');
    await expect(liveRegion).toContainText('Playing');
  });
});
```

**Coverage Target**: WCAG 2.1 AA compliance

---

### 4.4 Frontend Test Fixtures

**Location**: `frontend/tests/fixtures/episodeData.ts`

```typescript
export const mockEpisodeDetailResponse = {
  episodeId: 42,
  podcastId: 10,
  podcastTitle: 'Tech News Daily',
  podcastCoverUrl: '/api/v1/podcasts/10/cover',
  episodeNumber: 42,
  title: 'AI Breakthroughs in Healthcare',
  description: 'Discussing recent developments...',
  status: 'completed',
  audioStreamUrl: '/api/v1/episodes/42/audio',
  audioDurationSeconds: 1800,
  topics: [
    {
      topicId: 1,
      title: 'AI in Medical Diagnosis',
      description: 'Recent breakthroughs...',
      researchSources: [
        {
          sourceId: 101,
          url: 'https://arxiv.org/abs/2023.12345',
          title: 'Novel Approaches to AI-Powered Diagnosis',
          description: 'Comprehensive study...',
          retrievedAt: '2025-11-14T09:15:00Z',
        },
      ],
    },
  ],
  segments: [
    {
      segmentId: 1,
      segmentType: 'intro',
      segmentOrder: 1,
      scriptContent: 'Welcome to Tech News Daily...',
      audioFilePath: '/output/episodes/42/segments/intro_001.mp3',
      audioStreamUrl: '/api/v1/episodes/42/segments/1/audio',
      durationSeconds: 30,
    },
  ],
  articles: [
    {
      articleId: 789,
      title: 'New AI Model Detects Cancer Early',
      url: 'https://example.com/article/123',
      summary: 'Researchers develop...',
      publishedAt: '2025-11-15T08:30:00Z',
      rssSource: {
        sourceId: 42,
        sourceName: 'TechCrunch',
      },
      usedInSegment: 'topic',
    },
  ],
};

export const mockInProgressEpisode = {
  episodeId: 88,
  status: 'generating_audio',
  // ... other fields
};

export const mockFailedEpisode = {
  episodeId: 77,
  status: 'failed',
  // ... other fields
};
```

---

## 5. Test Data & Fixtures

### 5.1 Database Fixtures

**Fixture Strategy**:
- Use factory pattern for creating test data
- Leverage SQLAlchemy models for database fixtures
- Create reusable fixtures in `backend/tests/conftest.py`

**Required Fixtures**:

1. **Users**:
   - `test_user_a` (podcast owner)
   - `test_user_b` (non-owner)
   - `test_admin` (admin role)

2. **Podcasts**:
   - `public_podcast` (is_public=True, owned by user_a)
   - `private_podcast` (is_public=False, owned by user_a)

3. **Episodes**:
   - `completed_episode` (status='completed', with audio, topics, articles, segments)
   - `in_progress_episode` (status='generating_audio')
   - `failed_episode` (status='failed', with error message)

4. **Topics**:
   - Topics with research sources
   - Topics without research sources

5. **Articles**:
   - Articles with RSS sources
   - Articles with various publication dates

6. **Segments**:
   - All 6 segment types (intro, news, main_transition, topic, quick_transition, outro)
   - Segments with audio files

7. **Audio Files**:
   - Test MP3 files (small, medium, large)
   - Segment audio files

### 5.2 Mock Audio Files

**Test Audio File Specifications**:

| Size | Duration | Use Case |
|------|----------|----------|
| Small (100KB) | 5s | Unit tests, fast execution |
| Medium (1MB) | 60s | Integration tests |
| Large (10MB) | 10min | Performance tests, streaming |

**Audio File Generation** (`backend/tests/utils/audio_helpers.py`):

```python
def generate_test_audio_file(duration_seconds: int, output_path: Path) -> Path:
    """
    Generate a silent MP3 file for testing purposes.
    Uses pydub to create audio file.
    """
    pass
```

---

## 6. Coverage Requirements

### 6.1 Backend Coverage

**Target**: 80%+ line coverage

**Measurement Tool**: pytest-cov

**Command**:
```bash
pytest --cov=backend/app --cov-report=term-missing --cov-report=html --cov-fail-under=80
```

**Coverage Breakdown**:
- `backend/app/api/v1/episodes.py`: 80%+
- `backend/app/services/episode_service.py`: 80%+
- `backend/app/services/audio_streaming_service.py`: 80%+
- Access control logic: 100%

**Exclusions**:
- Type stubs and protocol definitions
- Debug-only code paths
- Exception handlers for unreachable errors

---

### 6.2 Frontend Coverage

**Target**: 70%+ line coverage

**Measurement Tool**: Vitest coverage (Istanbul)

**Command**:
```bash
npm run test:coverage -- --coverage.thresholds.lines=70
```

**Coverage Breakdown**:
- Components: 70%+
- API client: 70%+
- Hooks: 70%+
- Utilities: 80%+

**Exclusions**:
- Type definitions
- Storybook stories
- Configuration files

---

### 6.3 E2E Coverage

**Target**: 100% of critical user paths

**Critical Paths** (must have E2E tests):
1. ✅ View public episode detail as authenticated user
2. ✅ Access control (403 for private episodes)
3. ✅ Play episode audio
4. ✅ Seek audio via waveform
5. ✅ Play individual segment
6. ✅ Expand topic research sources
7. ✅ Download episode audio
8. ✅ View in-progress episode state
9. ✅ View failed episode error message

**Measurement**: Manual checklist review

---

## 7. CI/CD Integration

### 7.1 GitHub Actions Workflow

**Workflow File**: `.github/workflows/episode-detail-tests.yml`

```yaml
name: Episode Detail Tests

on:
  pull_request:
    paths:
      - 'backend/app/api/v1/episodes.py'
      - 'backend/app/services/episode_service.py'
      - 'backend/app/services/audio_streaming_service.py'
      - 'frontend/app/(dashboard)/podcasts/[id]/episodes/[episode_id]/**'
      - 'frontend/components/episodes/**'
  push:
    branches:
      - main

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
          pip install pytest pytest-cov pytest-asyncio
      - name: Run backend tests with coverage
        run: |
          cd backend
          pytest --cov=app --cov-report=term-missing --cov-fail-under=80
      - name: Upload coverage to Codecov
        uses: codecov/codecov-action@v4
        with:
          files: ./backend/coverage.xml
          flags: backend

  frontend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
      - name: Install dependencies
        run: |
          cd frontend
          npm ci
      - name: Run frontend tests with coverage
        run: |
          cd frontend
          npm run test:coverage -- --coverage.thresholds.lines=70
      - name: Upload coverage to Codecov
        uses: codecov/codecov-action@v4
        with:
          files: ./frontend/coverage/coverage-final.json
          flags: frontend

  e2e-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
      - name: Install Playwright
        run: |
          cd frontend
          npx playwright install --with-deps
      - name: Start services
        run: |
          docker-compose up -d backend postgres
          cd frontend && npm run dev &
      - name: Run E2E tests
        run: |
          cd frontend
          npx playwright test tests/e2e/episode-detail.spec.ts
      - name: Upload test results
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: playwright-report
          path: frontend/playwright-report/
```

---

### 7.2 Quality Gates

**Pre-Commit Hooks** (`.pre-commit-config.yaml`):
```yaml
repos:
  - repo: local
    hooks:
      - id: backend-tests
        name: Run backend tests
        entry: bash -c 'cd backend && pytest tests/unit -v --tb=short'
        language: system
        pass_filenames: false

      - id: frontend-tests
        name: Run frontend tests
        entry: bash -c 'cd frontend && npm run test:unit'
        language: system
        pass_filenames: false
```

**CI Quality Gates**:
1. ✅ All tests pass (backend + frontend)
2. ✅ Backend coverage ≥ 80%
3. ✅ Frontend coverage ≥ 70%
4. ✅ No linting errors (ruff, eslint)
5. ✅ Type checking passes (mypy, tsc)
6. ✅ E2E tests pass (critical paths)
7. ✅ No accessibility violations (axe-core)

**Blocking**: PR cannot be merged if any gate fails

---

## 8. Test Timeline

### 8.1 Phase 2: Implementation (Days 4-9)

**TDD Workflow for Each Feature**:

**Day 4 - Backend: Enhanced Episode Service**
- 🔴 RED (2h): Write failing unit tests for get_episode_detail() with topics
- 🟢 GREEN (3h): Implement database queries for topics, research sources
- 🔵 REFACTOR (1h): Optimize queries, add eager loading
- ✅ VALIDATE (30min): Verify 80%+ coverage

**Day 5 - Backend: Audio Streaming Service**
- 🔴 RED (2h): Write failing tests for AudioStreamingService
- 🟢 GREEN (3h): Implement streaming with range requests
- 🔵 REFACTOR (1h): Add error handling, path validation
- ✅ VALIDATE (30min): Verify coverage + performance

**Day 6 - Backend: Enhanced Articles Query**
- 🔴 RED (1h): Write failing tests for article details with RSS source
- 🟢 GREEN (2h): Implement article query with JOIN
- 🔵 REFACTOR (1h): Optimize query performance
- ✅ VALIDATE (30min): Verify coverage

**Day 7 - Backend: Integration Tests**
- Write and run integration tests for:
  - GET /api/v1/episodes/{id} endpoint (2h)
  - GET /api/v1/episodes/{id}/audio endpoint (2h)
  - Access control scenarios (1h)
  - Performance tests (1h)

**Day 8 - Frontend: WaveformAudioPlayer Component**
- 🔴 RED (2h): Write failing component tests
- 🟢 GREEN (4h): Implement component with HTML5 audio
- 🔵 REFACTOR (1h): Extract hooks, optimize rendering
- ✅ VALIDATE (30min): Verify 70%+ coverage

**Day 9 - Frontend: Segment Timeline & Topics**
- 🔴 RED (2h): Write failing tests for timeline and topic cards
- 🟢 GREEN (4h): Implement components
- 🔵 REFACTOR (1h): Extract reusable logic
- ✅ VALIDATE (30min): Verify coverage

---

### 8.2 Phase 6: Test Impact Analysis (Day 10)

**Test Impact Tasks**:
1. Identify affected tests from backend/frontend changes (1h)
2. Update existing tests for new fields (topics, articles) (2h)
3. Verify no unexpected test failures (1h)
4. Update test fixtures and mocks (1h)
5. Run full test suite and verify coverage (1h)

---

### 8.3 Phase 7: E2E Testing (Day 11)

**E2E Test Implementation**:
1. Write Playwright tests for critical paths (3h)
2. Write accessibility tests with axe-core (1h)
3. Run E2E tests locally and fix failures (2h)
4. Verify all 9 critical paths pass (1h)

---

### 8.4 Phase 8: Integration Validation (Day 12)

**Automated Validation Gate**:
1. Run full backend test suite (pytest) - expect 80%+ coverage
2. Run full frontend test suite (vitest) - expect 70%+ coverage
3. Run E2E test suite (playwright) - expect 100% pass
4. Run linting (ruff, eslint) - expect 0 errors
5. Run type checking (mypy, tsc) - expect 0 errors
6. Run accessibility scan - expect 0 violations

**Exit Criteria**: ALL gates pass ✅

---

## 9. Summary

### 9.1 Test Deliverables

**Phase 1 (Design)** ✅:
- [x] Test Strategy Document (this document)

**Phase 2 (Implementation)** ⏭️:
- [ ] Backend unit tests (episode_service, audio_streaming_service)
- [ ] Backend integration tests (API endpoints)
- [ ] Frontend component tests (5 components)
- [ ] Frontend integration tests (API client, hooks)

**Phase 6 (Test Impact Analysis)** ⏭️:
- [ ] Test impact analysis report
- [ ] Updated test fixtures

**Phase 7 (E2E Testing)** ⏭️:
- [ ] Playwright E2E tests (9 critical paths)
- [ ] Accessibility tests (WCAG 2.1 AA)

**Phase 8 (Integration Validation)** ⏭️:
- [ ] Automated validation gate results
- [ ] Coverage reports (backend 80%+, frontend 70%+)

---

### 9.2 Success Criteria

**All tests MUST pass before Phase 9 (Human Approval)**:

| Criterion | Target | Status |
|-----------|--------|--------|
| Backend unit tests | 100% pass, 80%+ coverage | ⏭️ |
| Backend integration tests | 100% pass | ⏭️ |
| Frontend component tests | 100% pass, 70%+ coverage | ⏭️ |
| Frontend integration tests | 100% pass | ⏭️ |
| E2E critical paths | 100% pass (all 9 paths) | ⏭️ |
| Accessibility | 0 WCAG 2.1 AA violations | ⏭️ |
| Performance | Response time < 200ms | ⏭️ |
| CI/CD | All quality gates pass | ⏭️ |

---

**Document Status**: COMPLETE
**Version**: 1.0
**Next Action**: Proceed with Phase 2 implementation following TDD workflow

---

**References**:
- AI Development Guideline: `docs/AI_DEVELOPMENT_GUIDELINE.md`
- Design Document: `docs/design/DD-EpisodeDetail-Pages.md`
- OpenAPI Contract: `api-contracts/v1/episodes-api.yaml`
- Testing Tools: pytest, Vitest, Playwright, axe-core
