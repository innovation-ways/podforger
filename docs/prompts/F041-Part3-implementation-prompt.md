# Implementation Prompt: F041-Part3 - Frontend Integration & User Feedback

**Feature ID**: F041-Part3
**Design Document**: `docs/design/F041-Part3-Frontend-Integration.md`
**Target Agent**: AI Developer Agent (Frontend + Backend)
**Created**: 2025-11-09

---

## Mission

Complete the podcast recommendations feature by implementing user-facing UI components and feedback loop.

**Prerequisites**:
- F041-Part1 complete (listening history API)
- F041-Part2 complete (recommendation engine API)

---

## What You're Building

### Backend Components
1. **2 Database Tables**:
   - `recommendation_feedback` (user likes/dislikes/dismissals)
   - `recommendation_analytics` (track impressions, clicks, conversions)

2. **2 API Endpoints**:
   - POST `/api/v1/recommendations/feedback`
   - GET `/api/v1/recommendations/analytics` (admin only)

3. **Backend Tests**: 25+ tests (15 unit, 10 integration)

### Frontend Components
1. **5 React Components**:
   - `RecommendationCarousel` (homepage recommendations)
   - `SimilarPodcastsSection` (podcast detail page)
   - `ListeningHistoryPage` (full page)
   - `SubscriptionsPage` (full page)
   - `FeedbackButtons` (reusable component)

2. **API Client Integration**:
   - `frontend/lib/api/recommendations.ts` (API functions)
   - TanStack Query hooks (useRecommendations, useFeedback)

3. **Frontend Tests**: 15+ tests (12 component, 3 E2E)

---

## Critical Requirements

### Database Migration ⚠️ CRITICAL
```bash
alembic revision -m "F041-Part3: Add feedback and analytics"
alembic upgrade head
alembic downgrade -1 && alembic upgrade head
```

**Update docs/db_datamodel.md**: 47 → 49 tables

---

### Backend API ⚠️ CRITICAL

**Service**: `backend/app/services/feedback_service.py`
```python
class FeedbackService:
    async def record_feedback(user_id: int, podcast_id: int, feedback_type: str)
    async def get_analytics(date_from: date, date_to: date) -> Analytics
```

**Router**: `backend/app/api/v1/recommendations.py` (add 2 endpoints)

**Update docs/api-design.md**: Add feedback and analytics endpoints.

---

### Frontend Components ⚠️ CRITICAL

**RecommendationCarousel**:
- Horizontal scroll with infinite loading
- Track impressions (IntersectionObserver)
- Feedback buttons on each card
- Optimistic UI updates

**SimilarPodcastsSection**:
- Grid layout (responsive)
- Shows similarity reason
- Subscribe button

**FeedbackButtons**:
- Thumbs up/down/dismiss icons
- Optimistic updates
- Undo within 5s
- Toast notifications

**State Management**:
```typescript
// TanStack Query hooks
useRecommendations(limit: number)
useSimilarPodcasts(podcastId: number)
useFeedback()  // mutation with optimistic update
```

---

### Testing ⚠️ CRITICAL

**Backend**: 25+ tests
- Unit: feedback recording, analytics aggregation
- Integration: API endpoints

**Frontend**: 15+ tests
- Component: rendering, interactions, state
- E2E: user flow (view recommendations → feedback → subscribe)

**Coverage**: 85%+ backend, 80%+ frontend

---

## TDD Workflow

### Backend TDD
1. Write feedback service tests FIRST
2. Implement FeedbackService
3. Write API endpoint tests
4. Implement API endpoints

### Frontend TDD
1. Write component tests FIRST
2. Implement components
3. Write E2E tests
4. Verify user flows

---

## Implementation Steps

### Phase 1: Backend (2 days)
1. Create models (recommendation_feedback, recommendation_analytics)
2. Create migration
3. Implement FeedbackService (TDD)
4. Implement API endpoints (TDD)
5. Update documentation

### Phase 2: Frontend (2 days)
1. Create API client functions
2. Create TanStack Query hooks
3. Implement RecommendationCarousel (TDD)
4. Implement SimilarPodcastsSection (TDD)
5. Implement FeedbackButtons (TDD)
6. Implement ListeningHistoryPage
7. Implement SubscriptionsPage
8. Mobile responsive styling

### Phase 3: E2E Testing (0.5 day)
1. Write E2E tests (Playwright)
2. Test user flows
3. Fix bugs

---

## Performance Requirements

- Recommendation carousel: < 1s load
- Similar podcasts: < 500ms load
- Feedback response: < 200ms (optimistic UI)
- Mobile responsive (no horizontal scroll)

---

## Deliverables

- 2 backend tables created
- 2 backend endpoints working
- 5 React components implemented
- API client integration complete
- 25+ backend tests passing
- 15+ frontend tests passing
- E2E tests passing
- Mobile responsive
- Documentation updated
- Implementation report

---

**READ**: `docs/design/F041-Part3-Frontend-Integration.md` for full specifications.

**START**: Backend first (database, API), then frontend (components, integration).
