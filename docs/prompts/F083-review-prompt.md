# Code Review Prompt: F083 - Public Library Subscriptions

**Feature ID**: F083
**Design Document**: `docs/design/DD-F083-Public-Library-Subscriptions.md`
**Target Agent**: Code Reviewer Agent
**Created**: 2025-12-06
**Workflow**: Workflow A - Phase 4 (Code Review)

---

## AI Development Strategy Context

This review follows the **AI Development Strategy** specialized agent prompts:
- **Primary Agent**: `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`
- **Contract-First**: Verify responses match OpenAPI schema
- **TDD Compliance**: Verify tests were written first with 85%+ coverage
- **Quality Gates**: All linting, type checking, security scans must pass

**Reference Documents**:
- Design Document: `docs/design/DD-F083-Public-Library-Subscriptions.md`
- OpenAPI Contract: Design Document Section 4.2
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the F083: Public Library Subscriptions implementation.

**Goal**: Verify the implementation matches the design document, follows quality standards, and is production-ready.

---

## Required Reading (Read These FIRST)

1. **Design Document**: `docs/design/DD-F083-Public-Library-Subscriptions.md`
2. **Backend Implementation Report**: `docs/reports/F083-backend-implementation-report.md`
3. **Frontend Implementation Report**: `docs/reports/F083-frontend-implementation-report.md`
4. **PodForger Guidelines**: `CLAUDE.md`

---

## Review Stages

### Stage 1: Database Migration Verification (CRITICAL)

**Alembic Migration Review**:

```bash
cd backend
# Check migration exists
ls alembic/versions/*f083*

# Apply migration
alembic upgrade head

# Verify tables created
psql -U podforger -c "\dt user_podcast_subscriptions"
psql -U podforger -c "\dt user_episode_views"

# Verify columns added
psql -U podforger -c "\d podcasts" | grep -E "subscriber_count|total_play_count"
psql -U podforger -c "\d episodes" | grep "play_count"

# Test rollback
alembic downgrade -1
alembic upgrade head
```

**Checklist**:
- [ ] Migration file exists with correct naming convention
- [ ] `user_podcast_subscriptions` table created with correct schema
- [ ] `user_episode_views` table created with correct schema
- [ ] `subscriber_count` and `total_play_count` added to `podcasts`
- [ ] `play_count` added to `episodes`
- [ ] All indexes created per Design Document Section 3
- [ ] `downgrade()` function works correctly
- [ ] Unique constraints enforced

**Severity**: CRITICAL - Database issues block merge

---

### Stage 2: OpenAPI Contract Compliance (CRITICAL)

**Backend Response Validation**:

```bash
# Test POST /api/v1/subscriptions/{podcast_id}
curl -X POST http://localhost:8000/api/v1/subscriptions/1 \
  -H "Cookie: next-auth.session-token=..." | jq

# Expected response structure:
{
  "subscriptionId": 1,
  "podcastId": 1,
  "subscribedAt": "2025-12-06T...",
  "message": "Successfully subscribed to podcast"
}

# Test GET /api/v1/subscriptions/feed
curl http://localhost:8000/api/v1/subscriptions/feed \
  -H "Cookie: next-auth.session-token=..." | jq

# Expected response structure:
{
  "episodes": [
    {
      "episodeId": 1,
      "title": "...",
      "isNew": true,
      "publishedAt": "...",
      "podcast": {
        "podcastId": 1,
        "title": "...",
        "coverImageUrl": "..."
      }
    }
  ],
  "total": 10,
  "limit": 20,
  "offset": 0,
  "hasMore": false
}
```

**Checklist**:
- [ ] `subscriptionId` (not `subscription_id`) - camelCase
- [ ] `podcastId` (not `podcast_id`) - camelCase
- [ ] `episodeId` (not `episode_id`) - camelCase
- [ ] `subscribedAt` (not `subscribed_at`) - camelCase
- [ ] `publishedAt` (not `published_at`) - camelCase
- [ ] `isNew` (not `is_new`) - camelCase
- [ ] `coverImageUrl` (not `cover_image_url`) - camelCase
- [ ] `subscriberCount` (not `subscriber_count`) - camelCase
- [ ] `totalPlayCount` (not `total_play_count`) - camelCase
- [ ] `playCount` (not `play_count`) - camelCase
- [ ] `hasMore` (not `has_more`) - camelCase
- [ ] `newEpisodeCount` (not `new_episode_count`) - camelCase
- [ ] Nullable fields correctly return `null` not omitted

**Severity**: CRITICAL - Must match exactly

---

### Stage 3: TDD Compliance (CRITICAL)

**Backend Tests**:
```bash
cd backend

# Unit tests
pytest tests/unit/models/test_user_podcast_subscription.py -v
pytest tests/unit/models/test_user_episode_view.py -v
pytest tests/unit/services/test_subscription_service.py -v
pytest tests/unit/services/test_episode_view_service.py -v
pytest tests/unit/services/test_podcast_stats_service.py -v
pytest tests/unit/schemas/test_subscription_schema.py -v

# Integration tests
pytest tests/integration/api/test_subscriptions_api.py -v
pytest tests/integration/api/test_podcast_stats_api.py -v

# Coverage check
pytest --cov=app/models/user_podcast_subscription \
       --cov=app/models/user_episode_view \
       --cov=app/services/subscription_service \
       --cov=app/services/episode_view_service \
       --cov=app/services/podcast_stats_service \
       --cov=app/schemas/subscription \
       --cov=app/api/v1/subscriptions \
       --cov-report=term-missing
```

**Frontend Tests**:
```bash
cd frontend
npm run test -- --coverage
npm run test:e2e -- --grep="subscriptions"
```

**Checklist**:
- [ ] Backend test coverage >= 85%
- [ ] Frontend test coverage >= 85%
- [ ] All unit tests passing
- [ ] All integration tests passing
- [ ] All E2E tests passing
- [ ] Tests exist for: models, schemas, services, API endpoints
- [ ] Frontend tests exist for: hooks, components, E2E flows
- [ ] Tests cover edge cases (empty subscriptions, non-public podcast, etc.)

**Severity**: CRITICAL - Must achieve 85%+ coverage

---

### Stage 4: Backend Implementation Review (HIGH)

**Model Review**:

`backend/app/models/user_podcast_subscription.py`:
- [ ] Follows existing association model patterns
- [ ] `subscription_id` is SERIAL (not UUID)
- [ ] Relationships to User and Podcast defined
- [ ] Cascade delete configured correctly
- [ ] `to_dict()` method implemented

`backend/app/models/user_episode_view.py`:
- [ ] `view_id` is SERIAL (not UUID)
- [ ] `play_count` defaults to 0
- [ ] `play_started_at` is nullable
- [ ] Relationships to User and Episode defined
- [ ] Cascade delete configured correctly

**Schema Review** (`backend/app/schemas/subscription.py`):
- [ ] Uses `serialization_alias` for camelCase output
- [ ] `ConfigDict(from_attributes=True, populate_by_name=True)`
- [ ] All response schemas from Design Document Section 4.2 present
- [ ] Nested schemas for podcast info in feed

**Service Review**:

`SubscriptionService`:
- [ ] `subscribe()` increments `subscriber_count` atomically
- [ ] `unsubscribe()` decrements `subscriber_count` atomically
- [ ] `get_subscription_feed()` only returns episodes published AFTER subscription
- [ ] `get_subscription_feed()` correctly sets `is_new` flag
- [ ] `get_unread_count()` counts correctly
- [ ] Subscribing to non-public podcast fails with 400
- [ ] No N+1 queries

`EpisodeViewService`:
- [ ] `mark_viewed()` creates entry if not exists (idempotent)
- [ ] `record_play()` increments all 3 tables atomically:
  - `user_episode_views.play_count`
  - `episodes.play_count`
  - `podcasts.total_play_count`
- [ ] `record_play()` sets `play_started_at` on first play

`PodcastStatsService`:
- [ ] `get_podcast_stats()` validates ownership (403 for non-owner)
- [ ] `get_my_public_podcasts()` checks Pro tier (403 for Free)
- [ ] Stats include episode-level play counts

**API Routes Review**:
- [ ] All endpoints require authentication
- [ ] Stats endpoint validates ownership
- [ ] `/my-public` endpoint checks Pro tier
- [ ] Proper error responses (400, 403, 404)
- [ ] Pagination works correctly

**Database Documentation**:
- [ ] `docs/db_datamodel.md` updated
- [ ] Table count updated in header
- [ ] Both new tables documented with all fields, indexes, constraints
- [ ] Modified tables (podcasts, episodes) updated with new columns

**Severity**: HIGH - Must follow patterns

---

### Stage 5: Frontend Implementation Review (HIGH)

**TypeScript Types** (`frontend/src/types/api/subscriptions.generated.ts`):
- [ ] All interfaces defined per Design Document Section 4.3
- [ ] Nullable fields marked with `| null`
- [ ] Query param interfaces defined

**Hook Review** (`frontend/lib/hooks/useSubscriptions.ts`):
- [ ] `useSubscriptions()` - fetches subscribed podcasts
- [ ] `useSubscriptionFeed()` - uses infinite query for pagination
- [ ] `useUnreadCount()` - refetches periodically (60s interval)
- [ ] `useSubscribe()` - invalidates queries on success, shows toast
- [ ] `useUnsubscribe()` - invalidates queries on success
- [ ] `useMarkViewed()` - invalidates feed and unread count
- [ ] `useRecordPlay()` - mutation for play tracking
- [ ] `useMyPublicPodcasts()` - handles 403 for Free users

**Component Review**:

Library Page:
- [ ] Tabs working (Discover / Subscribed / My Podcasts)
- [ ] URL updates with tab selection (`?tab=discover`)
- [ ] Red dot badge on Subscribed tab when unread > 0
- [ ] Badge shows count (max "99+")

DiscoverTab:
- [ ] Shows public podcasts
- [ ] SubscribeButton on each podcast card
- [ ] Search and content area filter working
- [ ] Pagination/infinite scroll

SubscribedTab:
- [ ] Shows episodes from subscribed podcasts
- [ ] Red dot on new (unviewed) episodes
- [ ] Clicking episode clears red dot
- [ ] Empty state when no subscriptions
- [ ] Pagination/infinite scroll

MyPodcastsTab:
- [ ] Pro users see podcast stats cards
- [ ] Shows subscriber count and play count
- [ ] Free users see upgrade CTA
- [ ] Handles 403 error gracefully

SubscribeButton:
- [ ] Shows "Subscribe" when not subscribed
- [ ] Shows "Subscribed" when subscribed
- [ ] Loading state during mutation
- [ ] Disabled during pending state
- [ ] Toast on success/error

FeedEpisodeCard:
- [ ] Red dot indicator for new episodes
- [ ] Episode info (title, description, duration)
- [ ] Podcast info (title, cover)
- [ ] Click triggers onView callback
- [ ] Relative time formatting

PodcastStatsCard:
- [ ] Shows podcast cover and title
- [ ] Shows subscriber count with formatting
- [ ] Shows total play count with formatting
- [ ] Shows episode count

**Audio Player Integration**:
- [ ] `UnifiedAudioPlayer.tsx` modified
- [ ] 30-second threshold tracking implemented
- [ ] Deduplication per session (Set or similar)
- [ ] `useRecordPlay` hook called at 30s

**Nav Integration**:
- [ ] Red dot on Library nav icon when unread > 0
- [ ] Uses `useUnreadCount` hook

**Severity**: HIGH - Must be complete

---

### Stage 6: Security Review (HIGH)

**Backend Security**:
```bash
cd backend
bandit -r app/api/v1/subscriptions.py app/services/subscription_service.py app/services/episode_view_service.py app/services/podcast_stats_service.py
```

**Checklist**:
- [ ] bandit scan clean (no HIGH or CRITICAL issues)
- [ ] All endpoints require authentication
- [ ] Subscribing to private podcasts blocked
- [ ] Stats only visible to podcast owner
- [ ] `/my-public` requires Pro tier
- [ ] No SQL injection (using SQLAlchemy ORM)
- [ ] Atomic operations for count updates (no race conditions)
- [ ] User can only unsubscribe from their own subscriptions
- [ ] User can only mark their own views

**Frontend Security**:
- [ ] No XSS vulnerabilities
- [ ] No sensitive data in client storage
- [ ] API errors don't leak sensitive info

**Severity**: HIGH - Security issues block merge

---

### Stage 7: Performance Review (MEDIUM)

**Database**:
- [ ] Indexes created per Design Document Section 3:
  - `idx_user_podcast_subscriptions_user` on (user_id)
  - `idx_user_podcast_subscriptions_podcast` on (podcast_id)
  - `idx_user_podcast_subscriptions_subscribed_at` on (subscribed_at DESC)
  - `idx_user_episode_views_user` on (user_id)
  - `idx_user_episode_views_episode` on (episode_id)
  - `idx_user_episode_views_user_episode` on (user_id, episode_id)
  - `idx_podcasts_subscriber_count` on (subscriber_count DESC) WHERE is_public
  - `idx_episodes_play_count` on (play_count DESC) WHERE is_public
- [ ] No N+1 queries in feed endpoint
- [ ] No N+1 queries in subscriptions list
- [ ] Pagination implemented on all list endpoints
- [ ] Atomic updates for count fields (no race conditions)

**Frontend**:
- [ ] No unnecessary re-renders
- [ ] Infinite scroll uses proper pagination
- [ ] Unread count polling is reasonable (60s)
- [ ] Feed data is cached appropriately

**Severity**: MEDIUM - Optimize where needed

---

### Stage 8: Code Quality Review (MEDIUM)

**Backend**:
```bash
cd backend
ruff check app/models/user_podcast_subscription.py \
           app/models/user_episode_view.py \
           app/schemas/subscription.py \
           app/services/subscription_service.py \
           app/services/episode_view_service.py \
           app/services/podcast_stats_service.py \
           app/api/v1/subscriptions.py

mypy app/models/user_podcast_subscription.py \
     app/models/user_episode_view.py \
     app/schemas/subscription.py \
     app/services/subscription_service.py \
     app/services/episode_view_service.py \
     app/services/podcast_stats_service.py \
     app/api/v1/subscriptions.py
```

**Frontend**:
```bash
cd frontend
npm run lint
npm run type-check
```

**Checklist**:
- [ ] No linting errors (ruff)
- [ ] No type errors (mypy)
- [ ] No ESLint errors
- [ ] No TypeScript errors
- [ ] Docstrings on all public functions
- [ ] No TODO comments
- [ ] No commented-out code
- [ ] Consistent naming conventions
- [ ] Proper error messages

**Severity**: MEDIUM - Clean up before merge

---

### Stage 9: UI/UX Review (MEDIUM)

**Design Compliance**:
- [ ] Spotify-inspired aesthetic
- [ ] Dark mode compatible
- [ ] Consistent with existing PodForger design
- [ ] Tabs are clear and navigable

**Red Dot Specifications**:
- [ ] Color: `bg-red-500` (#ef4444)
- [ ] Size: 8px on nav, 12px on tab badge
- [ ] Position: Top-right corner
- [ ] Visible against all backgrounds

**Accessibility**:
- [ ] Tab navigation keyboard accessible
- [ ] Subscribe button has proper focus states
- [ ] Screen reader labels present
- [ ] WCAG 2.1 AA compliance

**Responsive Design**:
- [ ] Works on mobile viewports
- [ ] Tabs stack properly on small screens
- [ ] Cards are responsive

**Severity**: MEDIUM - Polish before merge

---

## Decision Criteria

### PASS Criteria
- Zero CRITICAL issues
- Zero unresolved HIGH issues
- All tests passing with 85%+ coverage
- All quality checks passing (ruff, mypy, eslint, tsc)
- db_datamodel.md updated correctly
- All new tables and columns documented

### FAIL Criteria (Must Fix Before Merge)
- Any CRITICAL issue
- Any unresolved HIGH issue
- Test coverage < 85%
- Linting or type errors
- Security vulnerabilities
- Missing db_datamodel.md update
- Missing database indexes
- Race conditions in count updates

---

## Review Output

Generate: `docs/reports/F083-code-review-report.md`

**Report Template**:
```markdown
# F083 Code Review Report

**Feature**: Public Library Subscriptions
**Reviewer**: Claude Code
**Date**: 2025-12-XX
**Decision**: PASS / FAIL

---

## Summary

[Brief summary of review findings]

---

## Stage Results

### Stage 1: Database Migration Verification
**Result**: PASS / FAIL
- [List findings]

### Stage 2: OpenAPI Contract Compliance
**Result**: PASS / FAIL
- [List findings]

### Stage 3: TDD Compliance
**Result**: PASS / FAIL
- Backend coverage: XX%
- Frontend coverage: XX%
- [List findings]

### Stage 4: Backend Implementation
**Result**: PASS / FAIL
- [List findings]

### Stage 5: Frontend Implementation
**Result**: PASS / FAIL
- [List findings]

### Stage 6: Security
**Result**: PASS / FAIL
- [List findings]

### Stage 7: Performance
**Result**: PASS / FAIL
- [List findings]

### Stage 8: Code Quality
**Result**: PASS / FAIL
- [List findings]

### Stage 9: UI/UX
**Result**: PASS / FAIL
- [List findings]

---

## Issues Found

| # | Severity | Stage | Description | Resolution |
|---|----------|-------|-------------|------------|
| 1 | CRITICAL | 1 | ... | Required |
| 2 | HIGH | 4 | ... | Required |
| 3 | MEDIUM | 7 | ... | Recommended |

---

## Verification Commands

```bash
# Backend
cd backend
alembic upgrade head
pytest -v --cov
ruff check
mypy

# Frontend
cd frontend
npm run test -- --coverage
npm run test:e2e
npm run lint
npm run type-check
```

---

## Final Decision

**Decision**: PASS / FAIL

**Reason**: [Explain decision]

**Next Steps**:
- [If FAIL: List required fixes]
- [If PASS: Ready for human approval and merge]
```

---

## Post-Review Actions

### If PASS
1. Report generated at `docs/reports/F083-code-review-report.md`
2. Ready for human approval
3. Can proceed to merge

### If FAIL
1. Report generated with issues list
2. Launch Fixer Agent if needed (max 2 attempts)
3. Re-review after fixes

---

## Success Criteria

The review is complete when:
- All 9 stages reviewed
- Report generated with clear PASS/FAIL decision
- All issues documented with severity
- Verification commands documented
- Next steps clearly stated
