# F101 Code Review Prompt

**Feature**: Episode-Driven Podcast Visibility
**Design Document**: `docs/design/DD-F101-Episode-Driven-Visibility.md`
**Scope**: Backend + Frontend

---

## Review Context

You are reviewing the implementation of F101: Episode-Driven Podcast Visibility. This feature changes podcast visibility management from manual to automatic based on episode visibility:

- Publishing an episode on a private podcast → prompts user confirmation
- Unpublishing the last public episode → auto-makes podcast private
- Podcast privacy endpoint is deprecated

---

## Files to Review

### Backend
- `backend/app/schemas/episode.py` (new request schema, extended response)
- `backend/app/services/episode_service.py` (new methods)
- `backend/app/api/v1/episodes.py` (modified publish/unpublish endpoints)
- `backend/app/api/v1/user_podcasts.py` (deprecated privacy endpoint)
- `backend/tests/unit/api/test_episode_publish_f101.py`
- `backend/tests/unit/services/test_episode_service_f101.py`
- `backend/tests/integration/api/test_episode_publish_f101.py`

### Frontend
- `frontend/src/types/api/episodes.generated.ts`
- `frontend/lib/api/episodes.ts`
- `frontend/components/episodes/PublishButton.tsx`
- `frontend/tests/unit/components/episodes/PublishButton.test.tsx`
- `frontend/tests/e2e/specs/episode-driven-visibility.spec.ts`

---

## Review Checklist

### 1. Schema Verification ⚠️ CRITICAL

```markdown
[ ] 1.1 EpisodePublishRequest Schema
    - Has make_podcast_public field (bool, default: False)
    - Uses alias "makePodcastPublic" for JSON serialization
    - ConfigDict(populate_by_name=True) set

[ ] 1.2 EpisodePublishResponse Schema
    - Original fields preserved (episode_id, is_public, published_at, message)
    - New fields added:
      - requires_podcast_public (bool, default: False)
      - podcast_visibility_changed (bool, default: False)
      - podcast_is_public (bool, default: False)
    - All new fields use serialization_alias with camelCase
    - ConfigDict(populate_by_name=True) set

[ ] 1.3 TypeScript Types Match
    - EpisodePublishRequest interface matches backend
    - EpisodePublishResponse interface includes all new fields
    - Field names use camelCase (JavaScript convention)
```

**Auto-Fail Criteria**:
- ❌ Response schema missing any of the 3 new fields
- ❌ TypeScript types don't match backend schema
- ❌ Serialization aliases incorrect (must be camelCase)

---

### 2. API Endpoint Verification ⚠️ CRITICAL

```markdown
[ ] 2.1 POST /episodes/{id}/publish
    - Accepts optional JSON body with makePodcastPublic
    - When podcast is private AND makePodcastPublic not provided:
      - Returns HTTP 200 (not error)
      - Response has requiresPodcastPublic=true
      - Response has isPublic=false
    - When podcast is private AND makePodcastPublic=true:
      - Sets both podcast.is_public=true and episode.is_public=true
      - Response has podcastVisibilityChanged=true
    - When podcast is already public:
      - Normal publish behavior
      - Response has podcastVisibilityChanged=false

[ ] 2.2 POST /episodes/{id}/unpublish
    - Counts remaining public episodes after unpublish
    - If count=0, sets podcast.is_public=false
    - Response has podcastVisibilityChanged=true when podcast changes
    - Response has podcastIsPublic=false when podcast becomes private

[ ] 2.3 PATCH /users/me/podcasts/{id}/privacy (deprecated)
    - Returns HTTP 410 Gone
    - Response body includes error message about deprecation
    - Response includes code: "ENDPOINT_DEPRECATED"
```

**Auto-Fail Criteria**:
- ❌ Publish returns error status (4xx) when requiring confirmation
- ❌ Unpublish doesn't count remaining episodes before setting podcast private
- ❌ Deprecated endpoint returns anything other than 410

---

### 3. Service Layer Verification ⚠️ HIGH

```markdown
[ ] 3.1 publish_episode_with_podcast_check Method
    - Fetches episode with podcast relationship (eager load)
    - Validates ownership (user_id matches)
    - Validates tier permissions (Pro tier)
    - Validates episode status == "completed"
    - Returns EpisodePublishResult dataclass
    - Uses atomic transaction (single commit)

[ ] 3.2 unpublish_episode_with_podcast_check Method
    - Fetches episode with podcast relationship
    - Validates ownership or admin status
    - Uses efficient count query (not fetching all episodes)
    - Excludes current episode from count
    - Sets podcast private atomically in same transaction

[ ] 3.3 Data Integrity
    - No orphaned state possible (public episode on private podcast)
    - Transaction rollback on error
    - Audit logging for visibility changes
```

**Auto-Fail Criteria**:
- ❌ Multiple commits (non-atomic operation)
- ❌ N+1 query for counting public episodes
- ❌ Missing ownership validation

---

### 4. Frontend Component Verification ⚠️ HIGH

```markdown
[ ] 4.1 PublishButton Component
    - Handles requiresPodcastPublic response correctly
    - Shows toast with "Make Public" action button
    - Toast has sufficient duration (≥5 seconds)
    - Retry calls API with makePodcastPublic=true
    - Shows different message when podcastVisibilityChanged=true

[ ] 4.2 Query Invalidation
    - Invalidates 'episodes' queries
    - Invalidates 'podcasts' queries
    - Invalidates specific 'episode' query

[ ] 4.3 Error Handling
    - Handles tier restriction error with upgrade prompt
    - Handles API errors gracefully
    - Shows loading state during API calls

[ ] 4.4 UX Flow
    - Cancel (dismiss toast) keeps episode private
    - Loading state prevents double-submit
    - Success callbacks trigger correctly
```

**Auto-Fail Criteria**:
- ❌ Missing query invalidation for 'podcasts'
- ❌ No loading state during API calls
- ❌ Toast action doesn't call API with makePodcastPublic

---

### 5. TDD Compliance ⚠️ CRITICAL

```markdown
[ ] 5.1 Test Coverage (≥85%)
    - Unit tests for all new service methods
    - Unit tests for API endpoint changes
    - Unit tests for frontend component changes
    - Integration tests for full flows

[ ] 5.2 Test Quality
    - Tests cover happy path
    - Tests cover error cases
    - Tests cover edge cases:
      - Podcast already public
      - Podcast private, user confirms
      - Podcast private, user cancels
      - Last public episode unpublished
      - Multiple public episodes, one unpublished
    - Tests are isolated and independent

[ ] 5.3 E2E Tests
    - Test publish on private podcast shows toast
    - Test confirmation makes both public
    - Test unpublish last episode shows message
    - Test cancel keeps episode private
```

**Auto-Fail Criteria**:
- ❌ Test coverage < 85%
- ❌ Missing tests for requires_podcast_public flow
- ❌ Missing tests for podcast_visibility_changed flow

---

### 6. Security Verification ⚠️ CRITICAL

```markdown
[ ] 6.1 Authorization
    - Only podcast owner can publish episodes
    - Only podcast owner or admin can unpublish
    - Tier check enforced (Pro tier for publish)
    - No authorization bypass vulnerabilities

[ ] 6.2 Input Validation
    - makePodcastPublic is boolean only
    - episode_id validated as integer
    - No SQL injection possible

[ ] 6.3 Data Integrity
    - Cannot publish episode on podcast you don't own
    - Cannot manipulate podcast visibility directly (endpoint deprecated)
```

**Auto-Fail Criteria**:
- ❌ Missing ownership check
- ❌ Missing tier validation
- ❌ Direct podcast visibility manipulation possible

---

### 7. Performance Verification 📊 MEDIUM

```markdown
[ ] 7.1 Database Queries
    - Episode fetch uses eager loading for podcast
    - Count query uses efficient index
    - No N+1 queries
    - Single transaction for atomic operations

[ ] 7.2 Frontend Performance
    - No unnecessary re-renders
    - Query invalidation is targeted (not invalidating everything)
    - Loading state prevents repeated API calls
```

---

### 8. Documentation Verification 📊 MEDIUM

```markdown
[ ] 8.1 API Documentation
    - OpenAPI spec updated (auto-generated from FastAPI)
    - New request/response fields documented
    - Deprecated endpoint documented

[ ] 8.2 Code Comments
    - F101 reference in modified code
    - Complex logic has explanatory comments
    - Deprecation notice on old endpoint
```

---

## Review Decision Matrix

| Criteria | PASS | FAIL |
|----------|------|------|
| Schema matches design | All fields present | Missing fields |
| API behavior correct | All cases handled | Wrong status codes or missing logic |
| Service layer atomic | Single transaction | Multiple commits |
| Frontend handles response | All fields used | Missing requiresPodcastPublic handling |
| Test coverage | ≥85% | <85% |
| Security | All checks present | Missing authorization |

---

## Severity Levels

### CRITICAL 🔴 (Must Fix)
- Missing authorization checks
- Non-atomic transactions
- API returning wrong status codes
- Test coverage < 85%
- TypeScript types don't match backend

### HIGH 🟠 (Should Fix)
- Missing audit logging
- Query invalidation incomplete
- Toast duration too short
- Missing error handling

### MEDIUM 🟡 (Can Defer)
- Code style inconsistencies
- Missing code comments
- Suboptimal query patterns

### LOW ⚪ (Suggestions)
- Variable naming suggestions
- Refactoring opportunities

---

## Review Report Template

```markdown
# F101 Code Review Report

**Reviewer**: [AI Code Reviewer]
**Date**: [Date]
**Decision**: [PASS / FAIL]

## Summary
[Brief summary of review findings]

## Issues Found

### CRITICAL 🔴
- [List any critical issues]

### HIGH 🟠
- [List any high issues]

### MEDIUM 🟡
- [List any medium issues]

### LOW ⚪
- [List any low suggestions]

## Verification Results

| Check | Status | Notes |
|-------|--------|-------|
| Schema Verification | ✅/❌ | |
| API Endpoint Verification | ✅/❌ | |
| Service Layer Verification | ✅/❌ | |
| Frontend Component Verification | ✅/❌ | |
| TDD Compliance | ✅/❌ | |
| Security Verification | ✅/❌ | |

## Test Results
- Unit Tests: [PASS/FAIL]
- Integration Tests: [PASS/FAIL]
- E2E Tests: [PASS/FAIL]
- Coverage: [XX%]

## Recommendation
[APPROVE / REQUEST CHANGES / REJECT]

## Action Items
1. [List required fixes before merge]
```

---

**Document End**
