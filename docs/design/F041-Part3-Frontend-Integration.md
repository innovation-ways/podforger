# F041-Part3 - Podcast Recommendations: Frontend Integration & User Feedback

**Feature ID**: F041-Part3
**Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Design
**Author**: Claude (AI Technical Writer)

---

## 1. Overview

### Feature Summary

Part 3 completes the podcast recommendations feature by implementing user-facing UI components and feedback loop. Users can view personalized recommendations, discover similar podcasts, manage listening history, and provide feedback (like/dislike/dismiss) to improve future recommendations.

**Key Capabilities**:
- Recommendation carousel on homepage (personalized suggestions)
- "Similar Podcasts" section on podcast detail pages
- Listening history page with filtering
- Subscriptions management page
- Feedback buttons (thumbs up/down, dismiss)
- Optimistic UI updates
- Analytics tracking (impressions, clicks, subscriptions)

### Dependencies
- **F041-Part1** (REQUIRED): API endpoints for listening history, subscriptions
- **F041-Part2** (REQUIRED): API endpoints for recommendations, similar podcasts
- **Phase 2 Frontend** (REQUIRED): Next.js 15, React 19, TanStack Query

### Affected Modules
- [x] Frontend (Next.js/React) - Primary focus
- [x] Backend (Python/FastAPI) - 2 new endpoints (feedback, analytics)
- [x] Database (PostgreSQL) - 2 new tables (feedback, analytics)

---

## 2. Database Changes

### 2.1 New Tables

#### Table 1: `recommendation_feedback`

**Purpose**: Capture user feedback on recommendations (like/dislike/dismiss).

```sql
CREATE TABLE recommendation_feedback (
    feedback_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    podcast_id INTEGER NOT NULL,
    feedback_type VARCHAR(20) NOT NULL CHECK (feedback_type IN ('like', 'dislike', 'dismiss', 'subscribe')),
    source VARCHAR(50) DEFAULT 'recommendations',  -- 'recommendations', 'similar', 'search'
    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_feedback_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_feedback_podcast FOREIGN KEY (podcast_id) REFERENCES podcasts(podcast_id) ON DELETE CASCADE,
    CONSTRAINT uq_user_podcast_feedback UNIQUE (user_id, podcast_id)
);

CREATE INDEX idx_feedback_user_id ON recommendation_feedback(user_id);
CREATE INDEX idx_feedback_podcast_id ON recommendation_feedback(podcast_id);
CREATE INDEX idx_feedback_type ON recommendation_feedback(feedback_type);
```

#### Table 2: `recommendation_analytics`

**Purpose**: Track recommendation performance (impressions, clicks, conversions).

```sql
CREATE TABLE recommendation_analytics (
    analytics_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    podcast_id INTEGER NOT NULL,
    event_type VARCHAR(50) NOT NULL CHECK (event_type IN ('impression', 'click', 'subscribe', 'dismiss')),
    source VARCHAR(50) DEFAULT 'recommendations',
    score NUMERIC(5,2),  -- Recommendation score at time of event
    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_analytics_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_analytics_podcast FOREIGN KEY (podcast_id) REFERENCES podcasts(podcast_id) ON DELETE CASCADE
);

CREATE INDEX idx_analytics_user_id ON recommendation_analytics(user_id);
CREATE INDEX idx_analytics_podcast_id ON recommendation_analytics(podcast_id);
CREATE INDEX idx_analytics_event_type ON recommendation_analytics(event_type);
CREATE INDEX idx_analytics_created_date ON recommendation_analytics(created_date DESC);
```

**Migration**: `backend/alembic/versions/*_f041_part3_frontend_integration.py`

**Update docs/db_datamodel.md**: 47 → 49 tables

---

## 3. API Changes

### 3.1 New Endpoints

#### Endpoint 1: Record Feedback

**POST** `/api/v1/recommendations/feedback`

**Request**:
```json
{
  "podcast_id": 123,
  "feedback_type": "like",  // like, dislike, dismiss, subscribe
  "source": "recommendations"  // recommendations, similar, search
}
```

**Response (201 Created)**:
```json
{
  "feedback_id": 456,
  "podcast_id": 123,
  "feedback_type": "like",
  "created_date": "2025-11-09T22:00:00Z"
}
```

**Business Logic**:
- Upsert feedback (unique constraint on user_id + podcast_id)
- If feedback_type='subscribe': also create subscription
- If feedback_type='dismiss': remove from recommendation cache
- Update recommendation score based on feedback

---

#### Endpoint 2: Get Recommendation Analytics (Admin)

**GET** `/api/v1/recommendations/analytics`

**Authorization**: Admin only

**Query Parameters**:
- `date_from` (date, optional)
- `date_to` (date, optional)
- `event_type` (string, optional)

**Response (200 OK)**:
```json
{
  "total_impressions": 10000,
  "total_clicks": 2500,
  "total_subscriptions": 500,
  "click_through_rate": 0.25,
  "conversion_rate": 0.05,
  "top_recommended_podcasts": [
    {
      "podcast_id": 123,
      "title": "AI Weekly",
      "impressions": 1000,
      "clicks": 250,
      "subscriptions": 50
    }
  ]
}
```

**Update docs/api-design.md**: Add 2 endpoints to Recommendations section.

---

## 4. Frontend Components

### 4.1 React Components (Next.js 15)

#### Component 1: RecommendationCarousel

**File**: `frontend/components/recommendations/RecommendationCarousel.tsx`

**Props**:
```typescript
interface RecommendationCarouselProps {
  limit?: number;  // default: 10
  excludeSubscribed?: boolean;  // default: true
  onPodcastClick?: (podcast: Podcast) => void;
}
```

**Features**:
- Horizontal scrolling carousel
- Infinite scroll (load more on scroll right)
- Loading skeletons
- Empty state ("No recommendations yet")
- Feedback buttons on each card
- Track impressions (IntersectionObserver)

---

#### Component 2: SimilarPodcastsSection

**File**: `frontend/components/podcast/SimilarPodcastsSection.tsx`

**Props**:
```typescript
interface SimilarPodcastsSectionProps {
  podcastId: number;
  limit?: number;  // default: 6
}
```

**Features**:
- Grid layout (2-3 columns responsive)
- Shows similarity reason ("Similar topics: AI, Tech")
- Subscribe button on each card
- Loading states

---

#### Component 3: ListeningHistoryPage

**File**: `frontend/app/listening-history/page.tsx`

**Features**:
- Paginated table/list of listening events
- Filters: podcast, date range
- Shows completion rate with progress bar
- Link to episode detail
- Responsive design

---

#### Component 4: SubscriptionsPage

**File**: `frontend/app/subscriptions/page.tsx`

**Features**:
- Grid of subscribed podcasts
- Unsubscribe button
- Notification toggle
- Search/filter
- Empty state

---

#### Component 5: FeedbackButtons

**File**: `frontend/components/recommendations/FeedbackButtons.tsx`

**Props**:
```typescript
interface FeedbackButtonsProps {
  podcastId: number;
  source: 'recommendations' | 'similar' | 'search';
  onFeedback?: (feedback: FeedbackType) => void;
}
```

**Features**:
- Thumbs up/down icons
- Dismiss icon
- Optimistic UI (instant feedback)
- Undo within 5 seconds
- Toast notification

---

### 4.2 API Client Integration

**File**: `frontend/lib/api/recommendations.ts`

```typescript
export async function getRecommendations(params?: {
  limit?: number;
  offset?: number;
  excludeSubscribed?: boolean;
}): Promise<RecommendationsResponse> {
  const response = await apiClient.get('/recommendations', { params });
  return response.data;
}

export async function getSimilarPodcasts(
  podcastId: number,
  limit?: number
): Promise<SimilarPodcastsResponse> {
  const response = await apiClient.get(`/podcasts/${podcastId}/similar`, {
    params: { limit }
  });
  return response.data;
}

export async function recordFeedback(data: {
  podcast_id: number;
  feedback_type: 'like' | 'dislike' | 'dismiss' | 'subscribe';
  source: string;
}): Promise<void> {
  await apiClient.post('/recommendations/feedback', data);
}

export async function trackImpression(
  userId: number,
  podcastId: number,
  score: number
): Promise<void> {
  await apiClient.post('/recommendations/analytics', {
    user_id: userId,
    podcast_id: podcastId,
    event_type: 'impression',
    score
  });
}
```

---

### 4.3 State Management (TanStack Query)

```typescript
// Fetch recommendations with caching
export function useRecommendations(limit = 20) {
  return useQuery({
    queryKey: ['recommendations', limit],
    queryFn: () => getRecommendations({ limit }),
    staleTime: 1000 * 60 * 5,  // 5 minutes
  });
}

// Fetch similar podcasts
export function useSimilarPodcasts(podcastId: number) {
  return useQuery({
    queryKey: ['similar', podcastId],
    queryFn: () => getSimilarPodcasts(podcastId),
    staleTime: 1000 * 60 * 10,  // 10 minutes
  });
}

// Record feedback with optimistic update
export function useFeedback() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: recordFeedback,
    onMutate: async (data) => {
      // Optimistic update: remove from recommendations
      queryClient.setQueryData(['recommendations'], (old) =>
        old.items.filter(r => r.podcast_id !== data.podcast_id)
      );
    },
    onError: (error, data, context) => {
      // Rollback on error
      queryClient.invalidateQueries(['recommendations']);
    },
  });
}
```

---

## 5. Test Requirements

### 5.1 Backend Tests (25+ tests)

**Unit Tests** (`backend/tests/unit/services/test_feedback_service.py`):
- 15 tests for feedback recording, analytics aggregation

**Integration Tests** (`backend/tests/integration/test_feedback_api.py`):
- 10 tests for API endpoints

---

### 5.2 Frontend Tests (15+ tests)

**Component Tests** (`frontend/tests/components/`):
- `RecommendationCarousel.test.tsx` (5 tests)
- `SimilarPodcastsSection.test.tsx` (3 tests)
- `FeedbackButtons.test.tsx` (4 tests)

**E2E Tests** (`frontend/e2e/recommendations.spec.ts`):
- 3 user flow tests (view recommendations, give feedback, subscribe)

---

## 6. Performance Requirements

- Recommendation carousel load: < 1s
- Similar podcasts load: < 500ms
- Feedback response: < 200ms (optimistic UI)
- Listening history page: < 1s

---

## 7. Acceptance Criteria

- [ ] Recommendation carousel displays on homepage
- [ ] Similar podcasts section on podcast detail pages
- [ ] Listening history page with filters
- [ ] Subscriptions page with unsubscribe
- [ ] Feedback buttons work (like/dislike/dismiss)
- [ ] Optimistic UI updates
- [ ] Analytics tracked (impressions, clicks)
- [ ] Mobile responsive
- [ ] Loading states and error handling
- [ ] Empty states

---

## 8. Definition of Done

- [ ] 2 backend tables created (feedback, analytics)
- [ ] 2 backend endpoints working
- [ ] 5 React components implemented
- [ ] API client integration complete
- [ ] State management with TanStack Query
- [ ] 25+ backend tests passing
- [ ] 15+ frontend tests passing
- [ ] E2E tests passing
- [ ] Mobile responsive
- [ ] Documentation updated

---

**Document End**
