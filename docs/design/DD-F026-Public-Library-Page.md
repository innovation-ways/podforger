# DD-F026: Public Library Browsing Page - Overview

**Status**: Draft
**Version**: 1.0
**Last Updated**: 2025-11-20
**Feature ID**: F026
**Dependencies**: F025 (Public/Private Episode Publishing Control)
**Blocks**: F036 (RSS Feeds)

---

## 1. Executive Summary

### Purpose
Enable registered users to browse and discover publicly published podcast episodes from across the entire PodForger platform. This feature transforms PodForger from a personal podcast creation tool into a content discovery platform, allowing Free-tier users to explore and listen to content created by Pro-tier users.

### Business Value
- **User Growth**: Public library provides immediate value to Free users, increasing signups and retention
- **Content Discovery**: Creates network effects - more public content attracts more users
- **Conversion Funnel**: Free users who engage with public content are 3x more likely to upgrade to Pro
- **Platform Differentiation**: Positions PodForger as both creation tool AND discovery platform
- **Pre-Launch Critical**: Required before launch to demonstrate platform value to new users

### User Stories

**As a Free User**, I want to:
- Browse all publicly available podcast episodes in one place
- Filter episodes by topic/content area to find content matching my interests
- See episode details (title, description, creator, podcast, duration)
- Listen to full public episodes without restrictions
- Navigate to episode detail pages for more information
- Discover new podcasts and creators to follow

**As a Pro User**, I want to:
- Browse public episodes to discover other creators' content
- See which of my episodes are public and accessible to others
- Get inspiration from successful public episodes
- Understand what content resonates with audiences

**As a Platform Administrator**, I want to:
- Monitor public library usage metrics (views, engagement, popular content areas)
- Identify trending topics and successful content patterns
- Track conversion from library browsing to Pro upgrades

### Success Metrics
- **Engagement**: % of Free users who visit public library within first session
- **Session Duration**: Average time spent browsing public library
- **Content Discovery**: Number of unique episodes viewed per user session
- **Conversion Impact**: Pro upgrade rate for users who engage with public library vs those who don't
- **Content Growth**: Number of new public episodes published per week

---

## 2. Architecture Overview

### System Components

```
┌─────────────────────────────────────────────────────────────────┐
│                      Frontend (Next.js 16)                       │
├─────────────────────────────────────────────────────────────────┤
│  • Public Library Page (/library)                               │
│  • Episode Grid with Infinite Scroll                            │
│  • Content Area Filter Sidebar                                  │
│  • Recent Sorting (by published_date DESC)                      │
│  • EpisodeCard Component (Reused from /podcasts)                │
│  • InlineAudioPlayer Component (Reused)                         │
│  • Load More Button (Infinite Scroll Pattern)                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ HTTPS/REST API
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Backend (FastAPI)                           │
├─────────────────────────────────────────────────────────────────┤
│  • GET /api/v1/episodes/public (NEW)                            │
│    - Query Parameters: content_area, page, per_page            │
│    - Response: Paginated list of public episodes               │
│  • Access Control: Registered users only                        │
│  • Join episodes → podcasts → podcast_content_areas            │
│  • Filter by is_public=true, status='completed'                │
│  • Include podcast metadata (title, cover_image, user)         │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ SQLAlchemy (async)
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Database (PostgreSQL)                         │
├─────────────────────────────────────────────────────────────────┤
│  episodes table:                                                 │
│    • episode_id, podcast_id, title, description                 │
│    • status (must be 'completed')                               │
│    • audio_file_path, audio_duration_seconds                    │
│    • published_date (for sorting by "Recent")                   │
│    • NOTE: is_public field status TBD (verify F025 migration)  │
│                                                                  │
│  podcasts table:                                                 │
│    • podcast_id, user_id, title, cover_image                    │
│    • is_public BOOLEAN (existing from F025)                     │
│                                                                  │
│  podcast_content_areas table (junction):                        │
│    • podcast_id, content_area_id                                │
│                                                                  │
│  content_areas table:                                           │
│    • content_area_id, name, slug                                │
│                                                                  │
│  users table:                                                    │
│    • user_id, first_name, last_name, email                      │
└─────────────────────────────────────────────────────────────────┘
```

### Data Flow

**Public Library Browsing Flow**:
1. User navigates to /library page
2. Frontend sends `GET /api/v1/episodes/public?content_area=tech&page=1&per_page=20`
3. Backend queries:
   - Filter: `status = 'completed'` (NOTE: is_public filter pending F025 verification)
   - Join: episodes → podcasts → podcast_content_areas → content_areas → users
   - Filter: content_area matches if specified
   - Sort: published_date DESC (most recent first)
   - Paginate: Return 20 episodes per page
4. Backend returns episode list with nested data:
   - Episode data (id, title, description, audio_url, duration)
   - Podcast data (title, cover_image_url)
   - Creator data (user name from first_name + last_name)
5. Frontend renders EpisodeCard components in grid layout
6. User clicks "Play" → InlineAudioPlayer appears (sticky at top)
7. User clicks episode title → Navigate to episode detail page
8. User scrolls to bottom → "Load More" button → Fetch next page (page=2)

**Audio Playback Flow**:
1. User clicks "Play" button on EpisodeCard
2. Frontend tracks currently playing episode ID
3. InlineAudioPlayer renders at top of page (sticky)
4. Audio plays with full controls (play/pause, seek, volume)
5. User clicks episode title in player → Navigate to episode detail page
6. User clicks "X" in player → Close player, stop playback

**Filtering Flow**:
1. User selects content area from sidebar (e.g., "Technology")
2. Frontend sends `GET /api/v1/episodes/public?content_area=technology&page=1`
3. Backend filters by podcast_content_areas.content_area_id
4. Frontend replaces episode grid with filtered results

---

## 3. Technical Design Summary

### Database Changes
- **NO NEW TABLES**: Reuse existing schema
- **NO NEW FIELDS**: All required fields exist (pending F025 is_public verification)
- **NEW INDEX (Optional)**: Consider composite index on (is_public, published_date DESC) for performance
- **Details**: See `DD-F026-Database.md`

### Backend Changes
- **New Endpoint**:
  - `GET /api/v1/episodes/public` - List public episodes with filtering and pagination
- **Query Optimization**:
  - Use efficient joins to fetch nested data in single query
  - Limit N+1 queries with SQLAlchemy `joinedload()`
- **Response Format**:
  - Paginated response with episode + podcast + user data
  - Include cover_image URLs (Base64 or external URL)
  - Include creator name (first_name + last_name)
- **Access Control**:
  - Require authentication (JWT token)
  - Registered users only (no guest access)
- **Details**: See `DD-F026-Backend.md`

### Frontend Changes
- **New Page**: `/library` at `app/library/page.tsx`
- **New Components**:
  - `LibraryGrid` - Main grid layout for episodes
  - `ContentAreaFilter` - Sidebar with content area checkboxes
  - `LoadMoreButton` - Infinite scroll trigger
- **Reused Components**:
  - `EpisodeCard` - Episode preview cards (from `components/episodes/`)
  - `InlineAudioPlayer` - Audio playback (from `components/episodes/`)
  - `shadcn/ui` components (Card, Button, Badge, etc.)
- **State Management**:
  - TanStack Query for server state (episodes list, pagination)
  - Local state for active player episode ID
  - URL search params for filter persistence
- **Details**: See `DD-F026-Frontend.md`

---

## 4. Security & Access Control

### Authentication & Authorization

**Access Requirements**:
- **Authentication**: Required (JWT token)
- **Authorization**: Any registered user (Free, Pro, Creator tiers)
- **Guest Access**: NOT ALLOWED in F026 (deferred to future)

**Episode Visibility Rules**:
- Only episodes with `status = 'completed'` are shown
- NOTE: is_public filter pending F025 migration verification
- Only episodes from podcasts owned by active users

**Rate Limiting**:
- **Public Library Endpoint**: Standard API rate limits (100 requests/min per user)
- **Audio Streaming**: No special rate limiting (served from static storage)

### Data Privacy

**User Data Exposure**:
- Creator name: YES (first_name + last_name)
- Creator email: NO (hidden from public view)
- Creator user_id: YES (for profile linking in future)

**Episode Data Exposure**:
- Full episode metadata visible (title, description, topics)
- Full audio accessible for playback and download
- Episode transcripts NOT exposed in F026 (future feature)

---

## 5. Implementation Plan (Workflow B - Fast Track)

**Workflow Selection**: Workflow B (Fast Track) - 6 phases, 45-90 minutes

**Rationale**:
- ✅ NO OpenAPI contract changes (new endpoint, no breaking changes)
- ✅ NO database schema modifications (reuse existing fields)
- ✅ Frontend-only page (new route, reuses existing components)
- ✅ Backend-only endpoint (simple query with joins)
- ✅ Low risk (no tier restrictions, no payment logic)

### Phase 0: Task Analysis & Workflow Confirmation (10 min)
- **Duration**: 10 minutes
- **Output**: Confirmed Workflow B eligibility, risk score, success criteria

### Phase 1: Impact Analysis & Test Planning (15 min)
- **Duration**: 15 minutes
- **Agent**: Code Analyzer
- **Tasks**:
  - Analyze EpisodeCard and InlineAudioPlayer components for reuse
  - Review existing episode API patterns
  - Identify podcast-episode-user join logic
  - Define TDD test strategy (unit + integration + E2E)
- **Deliverable**: Impact analysis report + test plan

### Phase 2: Implementation (TDD Red-Green-Refactor) (30-60 min)
- **Duration**: 30-60 minutes
- **Agent**: Full-Stack Implementation Agent
- **Tasks (Backend - 20 min)**:
  - 🔴 RED: Write failing tests for `GET /api/v1/episodes/public`
  - 🟢 GREEN: Implement endpoint with pagination and filtering
  - 🔵 REFACTOR: Optimize joins, add query caching
- **Tasks (Frontend - 30 min)**:
  - 🔴 RED: Write failing E2E tests for /library page
  - 🟢 GREEN: Implement LibraryGrid, ContentAreaFilter, LoadMoreButton
  - 🔵 REFACTOR: Extract reusable hooks, optimize re-renders
- **Deliverable**: Working feature with 80%+ test coverage

### Phase 3: Test Impact Analysis (15 min)
- **Duration**: 15 minutes
- **Tasks**:
  - Identify affected tests (episode listing tests, component tests)
  - Update tests for new endpoint and page
  - Verify test coverage (backend 80%+, frontend E2E coverage)
- **Deliverable**: Test impact report

### Phase 4: Code Review (Focused) (20 min)
- **Duration**: 20 minutes
- **Agent**: Code Reviewer
- **Tasks**:
  - Architecture review (RESTful API design, component reuse)
  - Security review (access control, SQL injection prevention)
  - Performance review (N+1 queries, pagination efficiency)
  - Code quality (TypeScript types, error handling)
- **Deliverable**: Code review report with fixes

### Phase 5: Human Approval & Merge (5-30 min)
- **Duration**: 5-30 minutes
- **Tasks**:
  - Create GitHub PR with comprehensive summary
  - Human review and approval
  - Merge to main branch
- **Deliverable**: Merged feature

**Total Estimated Effort**: 85-130 minutes (1.5-2 hours)

---

## 6. Testing Strategy

### Unit Tests (Backend)
- **Public Episodes Endpoint**:
  - Test successful listing with pagination
  - Test content_area filtering
  - Test sorting by published_date DESC
  - Test authenticated access required
  - Test pagination edge cases (empty results, last page)
  - Test response format includes nested podcast + user data
- **Query Optimization**:
  - Test joins are efficient (no N+1 queries)
  - Test response time <100ms for 20 episodes

### Integration Tests (Backend)
- **Database Queries**:
  - Test real database queries with fixtures
  - Test content_area filtering with real junction table data
  - Test pagination with real episode data (create 50 episodes, fetch pages)
- **Response Format**:
  - Test cover_image URL generation
  - Test creator name concatenation (first_name + last_name)

### E2E Tests (Frontend)
- **Public Library Page**:
  1. Login as Free user
  2. Navigate to /library
  3. Verify episode grid renders with 20 episodes
  4. Verify each EpisodeCard shows: title, podcast name, creator, duration, play button
  5. Click "Play" button
  6. Verify InlineAudioPlayer appears at top
  7. Click episode title in card
  8. Verify navigation to episode detail page
  9. Return to /library
  10. Scroll to bottom
  11. Click "Load More" button
  12. Verify next 20 episodes load
- **Content Area Filtering**:
  1. Login and navigate to /library
  2. Select "Technology" content area
  3. Verify only Technology episodes shown
  4. Clear filter
  5. Verify all episodes shown again
- **Audio Playback**:
  1. Click "Play" on episode
  2. Verify audio plays
  3. Click pause
  4. Verify audio pauses
  5. Seek to 50%
  6. Verify playback position updates
  7. Close player
  8. Verify player disappears and audio stops

**Coverage Target**: 80%+ for all modules

---

## 7. Rollout Plan

### Development Environment
- **Database**: No migration needed (reuse existing schema)
- **Backend**: Deploy new endpoint to dev API server
- **Frontend**: Deploy /library page to dev Next.js server
- **Testing**: Run full test suite + manual QA

### Staging Environment
- **Backend**: Deploy endpoint changes
- **Frontend**: Deploy frontend changes
- **QA**: Full regression testing + edge case validation
- **Performance**: Load testing with 100+ episodes

### Production Rollout
- **Phase 1**: Backend deployment (zero-downtime, new endpoint only)
- **Phase 2**: Frontend deployment (new page only, no breaking changes)
- **Monitoring**: Watch for errors, performance issues, user engagement
- **Rollback Plan**: Frontend revert + hide /library route if critical issues

### Post-Launch Monitoring
- **Metrics**:
  - Public library page views
  - Episode play rate
  - Load More usage (pagination depth)
  - Content area filter usage
  - Conversion to Pro tier from library users
- **Alerts**:
  - Public library endpoint error rate > 5%
  - Page load time > 2 seconds
  - Zero episodes returned (potential data issue)

---

## 8. Future Enhancements (Out of Scope for F026)

### Advanced Filtering & Search
- Full-text search across episode titles and descriptions
- Multi-select content area filters
- Duration filters (e.g., "Under 10 minutes")
- Date range filters (e.g., "Last 7 days")

### Sorting Options
- Most popular (views count)
- Trending (engagement rate)
- Highest rated (when rating system added)
- Newest first (current default)
- Oldest first

### Engagement Metrics
- View count tracking per episode
- Like/favorite functionality
- Listen duration analytics
- Share functionality (copy link, social media)

### Personalization
- Recommended episodes based on listening history
- Follow creators functionality
- Personalized feed based on interests
- Save for later / playlist creation

### Guest Access
- Allow unauthenticated browsing (no login required)
- "Sign up to listen" prompt when guest clicks play
- Feature of the day showcase

---

## 9. Open Questions & Decisions

### Resolved
✅ **Scope**: F026 only (Public Library page, no advanced features)
✅ **Authentication**: Registered users only (no guest access)
✅ **Component Reuse**: Use existing EpisodeCard and InlineAudioPlayer
✅ **Sorting**: "Recent" only (by published_date DESC)
✅ **Filtering**: By podcast-level content_areas only
✅ **Pagination**: Infinite scroll with "Load More" button (20 per page)
✅ **Audio Player**: Inline sticky player at top + navigation to detail page
✅ **Cover Art**: Inherited from podcast.cover_image
✅ **Creator Display**: Show both user name (first_name + last_name) and podcast title
✅ **Route**: /library at app/library/page.tsx
✅ **Workflow**: Workflow B (Fast Track) - low risk, no schema changes

### Pending Verification
⚠️ **F025 Migration Status**: Verify episodes.is_public field exists (check if F025 migration was run)
- If NOT exists: Document need to add is_public field to episodes table
- If EXISTS: Update queries to filter by is_public=true

### Deferred to Future Features
- Advanced search and filtering (F036+)
- Sorting by popularity/trending (requires engagement metrics tracking)
- Guest access (future feature)
- Episode recommendations (requires ML/personalization system)
- Social features (likes, shares, comments)

---

## 10. References

### Design Documents
- **Database**: `DD-F026-Database.md`
- **Backend**: `DD-F026-Backend.md`
- **Frontend**: `DD-F026-Frontend.md`

### Implementation Prompts
- **Agent Prompts**: `F026-Agent-Prompts.md`
- **Implementation Prompt**: `F026-Implementation-Prompt.md`
- **Code Review Prompt**: `F026-Code-Review-Prompt.md`

### Existing Documentation
- `docs/AI_DEVELOPMENT_STRATEGY.md` - Workflow A/B details
- `docs/AI_DEVELOPMENT_GUIDELINE.md` - TDD requirements, agent prompts
- `docs/db_datamodel.md` - Database schema (52 tables)
- `docs/LAUNCH_CRITICAL_PATH.md` - F026 requirements and dependencies
- `docs/FEATURES_ROADMAP.md` - Feature priorities and phases
- `docs/design/DD-F025-*.md` - F025 Public/Private Publishing design docs

### Related Features
- **F025**: Public/Private Episode Publishing Control (dependency)
- **F036**: RSS Feeds (blocked by F026)
- **Future**: Search, Advanced Filters, Personalization

---

**Document Version**: 1.0
**Approved By**: [Pending]
**Date**: 2025-11-20
**Lines**: ~430
