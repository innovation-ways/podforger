# DD-F005 Code Review Prompt: Episode Management Module

**Module**: Frontend Module 5 - Episode Management & Playback
**Review Type**: Comprehensive Full-Stack Review (Frontend + Backend + Audio)
**Standards**: WCAG 2.1 AA, TypeScript 5.3+, Next.js 15, Python 3.11+, FastAPI, TDD Compliance

---

## Overview

You are conducting a comprehensive code review of **Module 5: Episode Management & Playback** for PodForger. This review verifies:
- Backend API endpoints for episode management
- Frontend episode list and detail pages
- Audio player functionality and controls
- Real-time progress updates with polling
- TDD compliance (tests first, 80%+ coverage)
- Accessibility and responsive design

**CRITICAL**: At the end of this review, you MUST generate a comprehensive report in:

`docs/reports/DD-F005-CODE-REVIEW-REPORT.md`

---

## Required Reading

1. **`CLAUDE.md`** - PodForger quality standards, TDD requirements
2. **`docs/design/DD-F005-Episode-Management.md`** - Complete specification
3. **`docs/prompts/DD-F005-Implementation-Prompt.md`** - Implementation guide
4. **`docs/api-design.md`** - API standards
5. **`docs/frontend-architecture.md`** - Frontend patterns

---

## Review Checklist

### 1. Backend API Review

#### 1.1 Automated Backend Tests

```bash
cd backend
pytest tests/unit/api/test_episodes.py -v --cov=app/api/v1/episodes
```

**Expected**: ✅ 10/10 tests passing, 80%+ coverage

**Test Breakdown**:
- [ ] `test_get_episodes_list` - Returns episode list for podcast
- [ ] `test_get_episodes_filter_by_status` - Filters by status
- [ ] `test_get_episodes_sort_by_date` - Sorts by date
- [ ] `test_get_episodes_unauthorized` - Returns 401 without auth
- [ ] `test_get_episodes_wrong_owner` - Returns 403 if not owner
- [ ] `test_generate_episode` - Creates episode and starts generation
- [ ] `test_get_episode_detail` - Returns episode with relationships
- [ ] `test_get_episode_not_found` - Returns 404 for missing episode
- [ ] `test_retry_failed_episode` - Restarts failed generation
- [ ] `test_retry_non_failed_episode` - Rejects retry for non-failed

---

#### 1.2 API Endpoint Implementation

**GET /api/v1/podcasts/{podcast_id}/episodes**

**Checklist**:
- [ ] Endpoint exists at correct path
- [ ] Requires authentication (JWT token)
- [ ] Verifies podcast ownership (403 if not owner)
- [ ] Returns 404 if podcast not found
- [ ] Accepts `status` query parameter for filtering
- [ ] Accepts `sort_by` query parameter (date_desc, date_asc)
- [ ] Returns list of episodes with all required fields
- [ ] Default sort is date_desc (newest first)
- [ ] Response matches EpisodeListResponse schema

**Test Manually**:
```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/v1/podcasts/1/episodes?status=completed&sort_by=date_desc"
```

---

**POST /api/v1/episodes/generate**

**Checklist**:
- [ ] Endpoint exists
- [ ] Requires authentication
- [ ] Accepts podcast_id in request body
- [ ] Verifies podcast ownership
- [ ] Returns 404 if podcast not found
- [ ] Creates new episode with status='pending'
- [ ] Calculates next episode_number correctly
- [ ] Triggers background generation (async)
- [ ] Returns 202 Accepted status
- [ ] Response contains episode_id and message
- [ ] Invalidates episode list cache

**Test Manually**:
```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"podcast_id": 1}' \
  http://localhost:8000/api/v1/episodes/generate
```

---

**GET /api/v1/episodes/{episode_id}**

**Checklist**:
- [ ] Endpoint exists
- [ ] Requires authentication
- [ ] Returns 404 if episode not found
- [ ] Verifies ownership via podcast relationship
- [ ] Returns 403 if user doesn't own podcast
- [ ] Includes all episode fields
- [ ] Includes segments with casters (relationship loaded)
- [ ] Includes topics with research_sources (relationship loaded)
- [ ] Includes source_articles with rss_source (relationship loaded)
- [ ] Includes podcast metadata (title, cover_image_url)
- [ ] Response matches EpisodeDetailResponse schema

**Test Manually**:
```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/v1/episodes/1
```

---

**POST /api/v1/episodes/{episode_id}/retry**

**Checklist**:
- [ ] Endpoint exists
- [ ] Requires authentication
- [ ] Returns 404 if episode not found
- [ ] Verifies ownership
- [ ] Returns 403 if not owner
- [ ] Returns 400 if episode status is not 'failed'
- [ ] Resets status to 'pending'
- [ ] Clears error_message
- [ ] Triggers background generation
- [ ] Returns success message

**Test Manually**:
```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/v1/episodes/3/retry
```

---

#### 1.3 Response Schema Validation

**File**: `backend/app/schemas/episode.py`

**Checklist**:
- [ ] `EpisodeListResponse` defined with all fields
- [ ] `EpisodeGenerateRequest` with podcast_id validation
- [ ] `EpisodeGenerateResponse` with episode_id and message
- [ ] `EpisodeRetryResponse` with message
- [ ] `SegmentResponse` with nested casters
- [ ] `TopicResponse` with nested research_sources
- [ ] `SourceArticleResponse` with rss_source
- [ ] `EpisodeDetailResponse` with all relationships
- [ ] All schemas use `model_config = {"from_attributes": True}`
- [ ] Proper type annotations (datetime, int | None, etc.)

---

#### 1.4 Security Review

**Authentication & Authorization**:
- [ ] All endpoints require JWT token
- [ ] 401 Unauthorized if token missing/invalid
- [ ] 403 Forbidden if accessing another user's content
- [ ] User can only see episodes for their own podcasts
- [ ] Episode ownership verified via podcast relationship

**Input Validation**:
- [ ] podcast_id validated (must be > 0)
- [ ] status parameter validated (if provided)
- [ ] sort_by parameter validated (regex pattern)
- [ ] Episode status check for retry (must be 'failed')

---

### 2. Frontend Review

#### 2.1 TypeScript Compilation

```bash
npm run type-check
```

**Expected**: ✅ No errors

**Verification**:
- [ ] TypeScript compilation succeeds
- [ ] All component props have interfaces
- [ ] No `any` types
- [ ] No `@ts-ignore` directives
- [ ] Episode types properly defined

---

#### 2.2 ESLint

```bash
npm run lint
```

**Expected**: ✅ No errors

**Verification**:
- [ ] ESLint passes
- [ ] No unused variables
- [ ] No accessibility warnings
- [ ] Proper import order

---

#### 2.3 Playwright Tests

```bash
npx playwright test tests/e2e/episodes-list.spec.ts
npx playwright test tests/e2e/episode-detail.spec.ts
npx playwright test tests/e2e/audio-player.spec.ts
```

**Expected**: ✅ 23/23 tests passing

**Test Breakdown**:
- [ ] `episodes-list.spec.ts` (8 tests) - PASS
- [ ] `episode-detail.spec.ts` (10 tests) - PASS
- [ ] `audio-player.spec.ts` (5 tests) - PASS

---

### 3. Component Implementation Review

#### 3.1 Episode List Page (`app/podcasts/[podcast_id]/episodes/page.tsx`)

**Checklist**:
- [ ] File exists as client component
- [ ] Uses `useFetchEpisodes` hook
- [ ] Manages statusFilter state
- [ ] Manages sortBy state
- [ ] Displays EpisodeListHeader
- [ ] Displays EpisodeListFilters
- [ ] Maps episodes to EpisodeCard components
- [ ] Shows loading state while fetching
- [ ] Shows EpisodesEmptyState when no episodes
- [ ] Proper spacing with `space-y-4`
- [ ] `data-testid` attributes present

---

#### 3.2 Episode List Header (`components/episodes/EpisodeListHeader.tsx`)

**Checklist**:
- [ ] Component file exists
- [ ] Uses `useFetchPodcast` hook to get podcast title
- [ ] Uses `useGenerateEpisode` mutation
- [ ] Displays podcast title in h1
- [ ] "Generate New Episode" button present
- [ ] Button disabled while generating
- [ ] Loading spinner shown during generation
- [ ] Redirects to episode detail on success
- [ ] `data-testid="episode-list-header"` present
- [ ] `data-testid="generate-episode-button"` present

---

#### 3.3 Episode List Filters (`components/episodes/EpisodeListFilters.tsx`)

**Checklist**:
- [ ] Component file exists
- [ ] Status filter dropdown (All, Completed, Generating, Failed)
- [ ] Sort selector (Newest First, Oldest First)
- [ ] onChange handlers call parent state setters
- [ ] Label elements for accessibility
- [ ] `data-testid="status-filter"` present
- [ ] `data-testid="sort-selector"` present

---

#### 3.4 Episode Card (`components/episodes/EpisodeCard.tsx`)

**Checklist**:
- [ ] Component file exists
- [ ] Displays episode thumbnail (or placeholder)
- [ ] Shows episode number and title
- [ ] Shows publish date and duration
- [ ] Displays EpisodeStatusBadge
- [ ] Play button (disabled if not completed)
- [ ] View Details button
- [ ] Download button (only if completed)
- [ ] Share button (only if completed)
- [ ] Inline player expands on play click
- [ ] Only one player open at a time (managed globally or locally)
- [ ] Hover effect on card
- [ ] `data-testid="episode-card"` present
- [ ] All action buttons have data-testid

**Test Card Interactions**:
1. Click Play → inline player expands
2. Click Play again → inline player collapses
3. Click View Details → navigates to detail page
4. Click Download → opens audio file in new tab
5. Click Share → opens share menu/modal

---

#### 3.5 Inline Audio Player (`components/episodes/InlineAudioPlayer.tsx`)

**Checklist**:
- [ ] Component file exists
- [ ] Uses useRef for audio element
- [ ] Manages playback state (isPlaying)
- [ ] Manages currentTime and duration
- [ ] Manages volume and isMuted
- [ ] Play/Pause button toggles correctly
- [ ] Seek slider updates position
- [ ] Clicking seek slider changes playback position
- [ ] Volume slider adjusts volume
- [ ] Mute button toggles mute state
- [ ] Time display shows current / total (MM:SS format)
- [ ] Cleanup on unmount (pause audio)
- [ ] `data-testid="inline-audio-player"` present
- [ ] All controls have data-testid

---

#### 3.6 Episodes Empty State (`components/episodes/EpisodesEmptyState.tsx`)

**Checklist**:
- [ ] Component file exists
- [ ] Displays microphone icon
- [ ] Shows "No episodes yet" heading
- [ ] Shows descriptive message
- [ ] "Generate First Episode" button present
- [ ] Uses useGenerateEpisode hook
- [ ] Redirects to episode detail on success
- [ ] Button disabled while generating
- [ ] `data-testid="episodes-empty-state"` present

---

#### 3.7 Episode Detail Page (`app/episodes/[episode_id]/page.tsx`)

**Checklist**:
- [ ] File exists as client component
- [ ] Uses `useFetchEpisode` hook
- [ ] Displays EpisodeDetailHeader
- [ ] Conditionally shows EpisodeGenerationProgress (if not completed)
- [ ] Conditionally shows EpisodeAudioPlayer (if completed)
- [ ] Shows SegmentTimeline (if segments exist)
- [ ] Shows TopicSummary (if topics exist)
- [ ] Shows SourceArticlesSection (if articles exist)
- [ ] Loading state while fetching
- [ ] Error state if episode not found
- [ ] Error state if access denied (403)

---

#### 3.8 Episode Detail Header (`components/episodes/EpisodeDetailHeader.tsx`)

**Checklist**:
- [ ] Component file exists
- [ ] Uses `useFetchEpisode` hook
- [ ] Uses `useRetryEpisodeGeneration` hook
- [ ] Back button navigates to previous page
- [ ] Shows episode number and title
- [ ] Shows EpisodeStatusBadge
- [ ] Shows publish date and duration
- [ ] Shows error message if status='failed'
- [ ] Retry button shown if status='failed'
- [ ] Download button shown if completed
- [ ] Share button shown if completed
- [ ] `data-testid="episode-detail-header"` present
- [ ] All buttons have data-testid

---

#### 3.9 Episode Generation Progress (`components/episodes/EpisodeGenerationProgress.tsx`)

**Checklist**:
- [ ] Component file exists
- [ ] Uses `useFetchEpisode` hook for polling
- [ ] Polls every 5 seconds if status is not final
- [ ] Stops polling when status='completed' or 'failed'
- [ ] Shows current generation step label
- [ ] Progress bar shows percentage (0-100)
- [ ] Displays loading spinner icon
- [ ] Shows "Generation Complete" when done
- [ ] Cleanup interval on unmount
- [ ] `data-testid="episode-generation-progress"` present

**Test Polling**:
1. Open episode detail for generating episode
2. Verify progress indicator shows
3. Wait 5 seconds
4. Verify network request fired (check DevTools)
5. Verify progress updates when status changes

---

#### 3.10 Episode Audio Player (`components/episodes/EpisodeAudioPlayer.tsx`)

**Checklist**:
- [ ] Component file exists
- [ ] Uses useRef for audio element
- [ ] Larger, more prominent than inline player
- [ ] Play/Pause button (larger size, rounded)
- [ ] Seek slider with visual progress
- [ ] Time display (current / total)
- [ ] Volume control slider
- [ ] Mute/unmute button
- [ ] Proper cleanup on unmount
- [ ] `data-testid="episode-audio-player"` present
- [ ] All controls have data-testid

**Test Audio Player**:
1. Click play → audio starts
2. Seek to 50% → time updates
3. Adjust volume → volume changes
4. Click mute → audio mutes
5. Progress bar updates as audio plays

---

#### 3.11 Segment Timeline (`components/episodes/SegmentTimeline.tsx`)

**Checklist**:
- [ ] Component file exists
- [ ] Calculates total duration correctly
- [ ] Displays segments proportionally by duration
- [ ] Each segment has correct background color
- [ ] Segment labels shown (if width > 10%)
- [ ] Clicking segment opens SegmentDetailsModal
- [ ] Legend shows all segment types with colors
- [ ] Segments clickable with hover effect
- [ ] `data-testid="segment-timeline"` present
- [ ] Each segment has `data-testid="segment-block"`

**Color Mapping**:
- [ ] intro: blue
- [ ] news: green
- [ ] main_transition: gray
- [ ] topic: purple
- [ ] quick_transition: light gray
- [ ] outro: orange

---

#### 3.12 Segment Details Modal (`components/episodes/SegmentDetailsModal.tsx`)

**Checklist**:
- [ ] Component file exists
- [ ] Uses shadcn/ui Dialog component
- [ ] Displays segment type label
- [ ] Shows segment duration
- [ ] Lists casters with names
- [ ] Displays full script in monospace font
- [ ] Shows InlineAudioPlayer for segment audio
- [ ] Modal closes on X button or outside click
- [ ] `data-testid="segment-details-modal"` present

---

#### 3.13 Topic Summary (`components/episodes/TopicSummary.tsx`)

**Checklist**:
- [ ] Component file exists
- [ ] Displays topics as clickable badges
- [ ] Badge shows topic title
- [ ] Badge shows research source count (if > 0)
- [ ] Clicking badge opens TopicResearchModal
- [ ] Empty state if no topics
- [ ] `data-testid="topic-summary"` present
- [ ] Each badge has `data-testid="topic-badge"`

---

#### 3.14 Topic Research Modal (`components/episodes/TopicResearchModal.tsx`)

**Checklist**:
- [ ] Component file exists
- [ ] Uses shadcn/ui Dialog component
- [ ] Shows topic title and description
- [ ] Lists all research sources
- [ ] Each source shows: title, description, URL
- [ ] Source URLs clickable (open in new tab)
- [ ] External link icon on each source
- [ ] Empty state if no research sources
- [ ] Message if manual topic (no research)
- [ ] `data-testid="topic-research-modal"` present

---

#### 3.15 Source Articles Section (`components/episodes/SourceArticlesSection.tsx`)

**Checklist**:
- [ ] Component file exists
- [ ] Displays article count in header
- [ ] Lists all source articles
- [ ] Each article shows: title, summary, RSS source name, publish date
- [ ] Article titles clickable (open in new tab)
- [ ] External link icon on each article
- [ ] Hover effect on article cards
- [ ] Empty state if no source articles
- [ ] `data-testid="source-articles-section"` present

---

#### 3.16 Share Button (`components/shared/ShareButton.tsx`)

**Checklist**:
- [ ] Component in `components/shared/` directory
- [ ] Opens dropdown/modal with share options
- [ ] Copy Link option (copies to clipboard, shows toast)
- [ ] Email Share option (opens mailto: link)
- [ ] Social Media (Twitter/X) option (opens share dialog)
- [ ] Share menu closes after selection
- [ ] Toast confirmation on copy link
- [ ] `data-testid="share-button"` present

---

#### 3.17 Episode Status Badge (`components/shared/EpisodeStatusBadge.tsx`)

**Checklist**:
- [ ] Component in `components/shared/` directory
- [ ] STATUS_CONFIG defined for all statuses
- [ ] Displays appropriate color for each status:
  - pending: gray
  - generating_*: blue
  - completed: green
  - failed: red
- [ ] Dark mode colors applied
- [ ] Badge styling: rounded-full, px-3 py-1, text-xs
- [ ] `data-testid="episode-status-badge"` present

---

### 4. State Management Review

#### 4.1 TanStack Query Hooks

**useFetchEpisodes** (`lib/hooks/use-fetch-episodes.ts`):
- [ ] Uses useQuery from TanStack Query
- [ ] Query key includes podcast_id, status, sortBy
- [ ] Fetches from correct endpoint with query params
- [ ] Includes JWT token in headers
- [ ] Returns: data, isLoading, error, refetch
- [ ] Stale time: 30 seconds
- [ ] Refetch on window focus enabled
- [ ] Proper error handling

**useFetchEpisode** (`lib/hooks/use-fetch-episode.ts`):
- [ ] Uses useQuery
- [ ] Query key: ['episode', episode_id]
- [ ] Fetches episode detail with all relationships
- [ ] Returns: data, isLoading, error, refetch
- [ ] Stale time: 10 seconds (shorter for generation updates)
- [ ] Handles 404 and 403 errors
- [ ] Refetch on window focus enabled

**useGenerateEpisode** (`lib/hooks/use-generate-episode.ts`):
- [ ] Uses useMutation
- [ ] Posts to /api/v1/episodes/generate
- [ ] Accepts podcast_id in request
- [ ] Returns: mutate, isLoading, error
- [ ] Invalidates episodes query on success
- [ ] Shows toast on success/error

**useRetryEpisodeGeneration** (`lib/hooks/use-retry-episode-generation.ts`):
- [ ] Uses useMutation
- [ ] Posts to /api/v1/episodes/{id}/retry
- [ ] Returns: mutate, isLoading, error
- [ ] Invalidates episode query on success
- [ ] Shows toast on success/error

---

### 5. Responsive Design Testing

#### 5.1 Mobile (375px)

**Manual Verification**:
1. Resize browser to 375px width
2. Verify:
   - [ ] Episode cards stack vertically (full width)
   - [ ] All text readable (min 16px)
   - [ ] Touch targets ≥44x44px
   - [ ] Audio player controls accessible
   - [ ] Modals fit on screen

---

#### 5.2 Tablet (768px)

**Manual Verification**:
1. Resize to 768px width
2. Verify:
   - [ ] Episode cards maintain good width
   - [ ] Segment timeline readable
   - [ ] Audio player layout comfortable

---

#### 5.3 Desktop (1024px+)

**Manual Verification**:
1. Resize to 1280px width
2. Verify:
   - [ ] Episode cards optimal width (not too wide)
   - [ ] Segment timeline clear
   - [ ] Audio player well-proportioned
   - [ ] Modals centered and sized appropriately

---

### 6. Accessibility Compliance

#### 6.1 Keyboard Navigation

**Test Steps**:
1. Tab through episode list
2. Verify:
   - [ ] Can Tab to all cards, buttons, filters
   - [ ] Focus indicators visible
   - [ ] Can activate buttons with Enter/Space
   - [ ] Arrow keys work on sliders (seek, volume)
   - [ ] Escape closes modals
   - [ ] No keyboard traps

---

#### 6.2 ARIA Labels

**Verification**:
- [ ] Episode cards have accessible names
- [ ] Play buttons: `aria-label="Play episode"`
- [ ] Pause buttons: `aria-label="Pause episode"`
- [ ] Seek sliders: `aria-label="Seek audio position"`
- [ ] Volume sliders: `aria-label="Adjust volume"`
- [ ] Mute buttons: `aria-label="Mute audio"`
- [ ] Status filter: `aria-label="Filter episodes by status"`
- [ ] Segment blocks: `aria-label="Segment: {type}"`

---

#### 6.3 Screen Reader Testing

**Test with NVDA/JAWS/VoiceOver**:
- [ ] Episode status announced correctly
- [ ] Progress updates announced (generation)
- [ ] Audio playback state announced
- [ ] Time updates announced periodically
- [ ] Modal open/close announced
- [ ] Filter changes announced

---

#### 6.4 Color Contrast

**Verification**:
- [ ] Text contrast ≥4.5:1
- [ ] Button contrast ≥4.5:1
- [ ] Status badge contrast ≥3:1
- [ ] Segment colors distinguishable (not color-only)
- [ ] Dark mode contrast compliant
- [ ] Focus indicators ≥3:1 contrast

---

### 7. Dark Mode Verification

**Test Steps**:
1. Toggle dark mode
2. Verify colors match design:
   - [ ] Background: `bg-slate-900`
   - [ ] Cards: `bg-slate-800`
   - [ ] Text readable in dark mode
   - [ ] Status badges use dark mode variants
   - [ ] Audio player controls visible
   - [ ] Modals properly styled

---

### 8. Performance Review

#### 8.1 Audio Performance

**Checklist**:
- [ ] Audio files load efficiently
- [ ] Uses `preload="metadata"` for list
- [ ] Inline player doesn't block page load
- [ ] Multiple players don't load simultaneously
- [ ] Audio cleanup on unmount

---

#### 8.2 Polling Efficiency

**Checklist**:
- [ ] Polling only when status is not final
- [ ] 5-second interval (not too aggressive)
- [ ] Polling stops when completed/failed
- [ ] Interval cleanup on unmount
- [ ] Uses visibility API to pause when tab inactive

**Test Polling**:
1. Open generating episode
2. Switch to another tab
3. Verify polling pauses (check network in DevTools)
4. Switch back to tab
5. Verify polling resumes

---

#### 8.3 Query Caching

**Checklist**:
- [ ] Episode list cached for 30 seconds
- [ ] Episode detail cached for 10 seconds
- [ ] Queries invalidated on mutations
- [ ] No unnecessary refetches
- [ ] Loading states prevent UI jank

---

#### 8.4 Bundle Size

**Checklist**:
- [ ] Episode detail page code-split
- [ ] Modals lazy-loaded
- [ ] Audio player not in initial bundle
- [ ] Images optimized (Next.js Image)
- [ ] No large dependencies imported unnecessarily

**Check bundle**:
```bash
npm run build
npm run analyze
```

---

### 9. Functional Testing

#### 9.1 Complete Episode List Flow

**Test Steps**:
1. Login as test user
2. Navigate to `/podcasts/1/episodes`
3. Verify episode list displays
4. Apply status filter → verify episodes filtered
5. Change sort order → verify order changes
6. Click play on episode → inline player expands
7. Click play again → inline player collapses
8. Click view details → navigates to detail page
9. Click download → audio file downloads
10. Click share → share menu opens

**Expected**: ✅ All flows work correctly

---

#### 9.2 Episode Generation Flow

**Test Steps**:
1. On episode list page
2. Click "Generate New Episode"
3. Verify redirect to episode detail page
4. Verify episode has status 'pending' or 'generating_*'
5. Verify progress indicator shows
6. Wait for polling (5 seconds)
7. Verify network request fired
8. Verify progress updates (manually change status in DB to test)

**Expected**: ✅ Generation triggered, progress shown

---

#### 9.3 Episode Detail Complete Flow

**Test Steps**:
1. Navigate to completed episode detail
2. Verify all sections display:
   - Episode metadata
   - Main audio player
   - Segment timeline
   - Topic summary
   - Source articles
3. Play main audio
4. Click segment → modal opens with details
5. Play segment audio in modal
6. Click topic badge → research modal opens
7. Click source article link → opens in new tab
8. Click download → audio downloads
9. Click share → copy link, verify toast

**Expected**: ✅ All features functional

---

#### 9.4 Failed Episode Retry Flow

**Test Steps**:
1. Navigate to failed episode detail
2. Verify error message displays
3. Verify retry button shows
4. Click "Retry Generation"
5. Verify episode status resets to 'pending'
6. Verify progress indicator shows
7. Verify generation restarts

**Expected**: ✅ Retry works correctly

---

#### 9.5 Empty States

**Test Steps**:
1. Navigate to podcast with no episodes
2. Verify empty state displays
3. Verify "Generate First Episode" button shows
4. Click button
5. Verify episode created and redirect occurs

**Expected**: ✅ Empty state functional

---

### 10. Security Testing

#### 10.1 Authentication

**Test Steps**:
1. Logout
2. Try to access `/podcasts/1/episodes`
3. Verify redirect to `/login`
4. Try to access `/episodes/1`
5. Verify redirect to `/login`

**Expected**: ✅ All routes protected

---

#### 10.2 Authorization

**Test Steps**:
1. Login as User A
2. Note episode ID from User A's podcast
3. Login as User B
4. Try to access User A's episode detail page
5. Verify 403 Forbidden or 404 Not Found

**Expected**: ✅ Users cannot access others' episodes

---

## Final Approval Checklist

### Critical Requirements (Must Pass)
- [ ] All 10 backend tests passing (80%+ coverage)
- [ ] All 23 Playwright tests passing
- [ ] TypeScript compilation: 0 errors
- [ ] ESLint: 0 errors
- [ ] Episode list functional (filter, sort, play, view)
- [ ] Episode detail functional (audio, segments, topics, sources)
- [ ] Audio players work (inline and main)
- [ ] Generation progress with polling
- [ ] Retry failed episodes
- [ ] Authentication/authorization enforced
- [ ] Responsive design (375px-1920px)
- [ ] Dark mode correct

### Important Requirements (Should Pass)
- [ ] Accessibility compliance (WCAG 2.1 AA)
- [ ] Proper TypeScript types throughout
- [ ] No console errors
- [ ] Query caching optimized
- [ ] Polling efficient (stops when complete)
- [ ] Audio cleanup on unmount
- [ ] Share functionality works
- [ ] Empty states display

---

## Approval Decision

- [ ] **APPROVED**: All critical requirements met
- [ ] **APPROVED WITH MINOR FIXES**: Critical requirements met, minor issues documented
- [ ] **REJECTED**: Critical issues found, must fix before approval

---

## Code Review Report Generation

**CRITICAL**: Generate comprehensive report in:

`docs/reports/DD-F005-CODE-REVIEW-REPORT.md`

### Report Structure

```markdown
# DD-F005 Code Review Report: Episode Management Module

**Review Date**: [Date]
**Reviewer**: [Your Name/AI Agent]
**Status**: [APPROVED / APPROVED WITH MINOR FIXES / REJECTED]

## Executive Summary

[Brief overview - 2-3 paragraphs]

- **Overall Assessment**: [PASS / CONDITIONAL PASS / FAIL]
- **Critical Issues**: [Count]
- **Important Issues**: [Count]
- **Minor Issues**: [Count]

---

## Backend API Review

### Automated Tests
**Status**: ✅ 10/10 PASS / ❌ X/10 PASS
**Coverage**: [XX%]

### Endpoint Implementation
**GET /podcasts/{id}/episodes**: ✅ PASS / ❌ FAIL
**POST /episodes/generate**: ✅ PASS / ❌ FAIL
**GET /episodes/{id}**: ✅ PASS / ❌ FAIL
**POST /episodes/{id}/retry**: ✅ PASS / ❌ FAIL

### Security
**Authentication**: ✅ PASS / ❌ FAIL
**Authorization**: ✅ PASS / ❌ FAIL
**Input Validation**: ✅ PASS / ❌ FAIL

---

## Frontend Review

### Automated Checks
**TypeScript**: ✅ PASS / ❌ FAIL
**ESLint**: ✅ PASS / ❌ FAIL
**Playwright Tests**: ✅ 23/23 PASS / ❌ X/23 PASS

### Component Implementation

**Episode List Page**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Episode List Header**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Episode List Filters**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Episode Card**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Inline Audio Player**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Episodes Empty State**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Episode Detail Page**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Episode Detail Header**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Episode Generation Progress**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Episode Audio Player**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Segment Timeline**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Segment Details Modal**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Topic Summary**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Topic Research Modal**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Source Articles Section**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Share Button**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Episode Status Badge**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL

### State Management
**useFetchEpisodes**: ✅ PASS / ❌ FAIL
**useFetchEpisode**: ✅ PASS / ❌ FAIL
**useGenerateEpisode**: ✅ PASS / ❌ FAIL
**useRetryEpisodeGeneration**: ✅ PASS / ❌ FAIL

---

## Quality Assessment

### Functional Requirements
- [ ] Episode list displays correctly
- [ ] Filter and sort work
- [ ] Episode generation triggers
- [ ] Episode detail shows all sections
- [ ] Audio players functional
- [ ] Polling updates progress
- [ ] Retry failed episodes works
- [ ] Share functionality works
- [ ] Empty states display

**Status**: [X/9 requirements met]

### Non-Functional Requirements

#### Responsive Design
- [ ] Mobile (375px): Readable, functional
- [ ] Tablet (768px): Good layout
- [ ] Desktop (1024px+): Optimal layout
- [ ] Touch targets ≥44x44px

**Status**: [X/4 requirements met]

#### Accessibility
- [ ] Keyboard navigation
- [ ] ARIA labels
- [ ] Color contrast
- [ ] Screen reader support

**Status**: [X/4 requirements met]

#### Performance
- [ ] Audio loads efficiently
- [ ] Polling optimized
- [ ] Query caching effective
- [ ] Bundle size reasonable

**Status**: [X/4 requirements met]

#### Security
- [ ] Authentication enforced
- [ ] Authorization checks
- [ ] Input validation
- [ ] No XSS vulnerabilities

**Status**: [X/4 requirements met]

---

## Issues Found

### Critical Issues
[List with location, description, fix required]

### Important Issues
[List with recommendations]

### Minor Issues
[List with optional improvements]

---

## Recommendations

### Immediate Actions Required
[Must-do items for APPROVED status]

### Suggested Improvements
[Nice-to-have improvements]

### Future Enhancements
[Ideas for next modules/iterations]

---

## TDD Compliance Assessment

### Backend TDD
**Test-First Evidence**: [Evidence]
**Coverage**: [XX%]
**Quality**: [Assessment]

### Frontend TDD
**Test-First Evidence**: [Evidence]
**Playwright Tests**: [23/23 passing]
**Quality**: [Assessment]

---

## Approval Decision

**Status**: [APPROVED / APPROVED WITH MINOR FIXES / REJECTED]

**Justification**: [Explain decision based on checklist results]

---

## Reviewer Signature

**Reviewed By**: [Your Name/AI Agent]
**Date**: [Date]

---

**END OF CODE REVIEW REPORT**
```

---

## Next Steps

1. **If APPROVED**: Proceed to Module 6 or integration testing
2. **If APPROVED WITH MINOR FIXES**: Document fixes, address before next module
3. **If REJECTED**: Fix critical issues, request re-review

---

**IMPORTANT**: This review ensures Module 5 meets PodForger quality standards including backend API security, frontend UX, audio functionality, real-time updates, and TDD compliance.
