# F041-Part2 - Podcast Recommendations: Recommendation Engine

**Feature ID**: F041-Part2
**Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Design
**Author**: Claude (AI Technical Writer)
**Reviewer**: [Pending]

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Test Requirements](#4-test-requirements)
5. [Security Considerations](#5-security-considerations)
6. [Performance Requirements](#6-performance-requirements)
7. [Implementation Details](#7-implementation-details)
8. [Rollback Plan](#8-rollback-plan)
9. [Acceptance Criteria](#9-acceptance-criteria)
10. [Definition of Done](#10-definition-of-done)

---

## 1. Overview

### Feature Summary

Part 2 implements the core recommendation engine that generates personalized podcast suggestions using collaborative filtering, content-based filtering, and hybrid algorithms. Builds on Part 1's listening history and subscription data to deliver smart recommendations.

**Key Capabilities**:
- **Content-based filtering**: Recommend podcasts similar to user's subscriptions (topic keywords, language, duration)
- **Collaborative filtering**: Recommend podcasts liked by users with similar listening patterns
- **Hybrid scoring**: Weighted combination of both algorithms + popularity boost
- **Cold start handling**: New users get popular podcasts + content-based recommendations
- **Recommendation caching**: Precompute recommendations for fast API responses
- **Similar podcasts**: "You might also like" feature on podcast detail pages

### Feature ID
- **ID**: F041-Part2
- **Parent Feature**: F041 - Podcast Recommendations
- **Phase**: Phase 2 Completion
- **Priority**: HIGH
- **Effort Estimate**: Medium-Large (4-5 days)

### Dependencies
- **Depends On**:
  - **F041-Part1** (CRITICAL): Listening history and subscription data required for algorithms
  - Podcasts table must have `topic_keywords`, `language_code` fields
  - Episodes table for podcast popularity metrics
- **Blocks**:
  - F041-Part3: Frontend Integration (cannot display recommendations without engine)

### Affected Modules
- [x] Backend (Python/FastAPI) - Core recommendation algorithms
- [x] Database (PostgreSQL) - Caching and feature tables
- [ ] Frontend (Next.js/React) - API client only (Part 3)
- [x] Task Queue / Worker - Background recommendation refresh job

---

## 2. Database Changes

### 2.1 New Tables

#### Table 1: `recommendation_cache`

**Purpose**: Cache precomputed recommendations for fast API responses.

```sql
CREATE TABLE recommendation_cache (
    cache_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    podcast_id INTEGER NOT NULL,
    score NUMERIC(5,2) NOT NULL CHECK (score >= 0 AND score <= 100),
    algorithm_version VARCHAR(20) NOT NULL DEFAULT 'v1.0',
    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    CONSTRAINT fk_cache_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_cache_podcast FOREIGN KEY (podcast_id) REFERENCES podcasts(podcast_id) ON DELETE CASCADE,
    CONSTRAINT uq_user_podcast_cache UNIQUE (user_id, podcast_id, algorithm_version)
);

CREATE INDEX idx_recommendation_cache_user_id ON recommendation_cache(user_id);
CREATE INDEX idx_recommendation_cache_score ON recommendation_cache(score DESC);
CREATE INDEX idx_recommendation_cache_expires_at ON recommendation_cache(expires_at);
CREATE INDEX idx_recommendation_cache_user_score ON recommendation_cache(user_id, score DESC);
```

**Fields**:
| Field | Type | Description |
|-------|------|-------------|
| cache_id | SERIAL (PK) | Primary key |
| user_id | INTEGER (FK) | User receiving recommendation |
| podcast_id | INTEGER (FK) | Recommended podcast |
| score | NUMERIC(5,2) | Recommendation score (0.00-100.00) |
| algorithm_version | VARCHAR(20) | Algorithm version for A/B testing |
| created_date | TIMESTAMP | Cache creation timestamp |
| expires_at | TIMESTAMP | Cache expiration (24 hours default) |

---

#### Table 2: `podcast_features`

**Purpose**: Precompute podcast features for fast similarity calculations.

```sql
CREATE TABLE podcast_features (
    feature_id SERIAL PRIMARY KEY,
    podcast_id INTEGER NOT NULL UNIQUE,
    topic_keywords_vector TSVECTOR,
    language_code VARCHAR(10),
    avg_duration_minutes INTEGER,
    total_episodes INTEGER,
    total_subscribers INTEGER DEFAULT 0,
    total_listening_time_seconds BIGINT DEFAULT 0,
    avg_completion_rate NUMERIC(5,2),
    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_features_podcast FOREIGN KEY (podcast_id) REFERENCES podcasts(podcast_id) ON DELETE CASCADE
);

CREATE INDEX idx_podcast_features_podcast_id ON podcast_features(podcast_id);
CREATE INDEX idx_podcast_features_language ON podcast_features(language_code);
CREATE INDEX idx_podcast_features_subscribers ON podcast_features(total_subscribers DESC);
CREATE INDEX idx_podcast_features_keywords_gin ON podcast_features USING GIN(topic_keywords_vector);
```

**Fields**:
| Field | Type | Description |
|-------|------|-------------|
| feature_id | SERIAL (PK) | Primary key |
| podcast_id | INTEGER (FK, UNIQUE) | Podcast this feature set represents |
| topic_keywords_vector | TSVECTOR | Full-text search vector for keywords |
| language_code | VARCHAR(10) | ISO 639-1 language code |
| avg_duration_minutes | INTEGER | Average episode duration |
| total_episodes | INTEGER | Total episodes published |
| total_subscribers | INTEGER | Total subscriber count |
| total_listening_time_seconds | BIGINT | Aggregate listening time |
| avg_completion_rate | NUMERIC(5,2) | Average completion rate (0-100) |
| updated_date | TIMESTAMP | Last feature update |

**Notes**:
- `topic_keywords_vector` computed from podcasts.topic_keywords using to_tsvector()
- Features refreshed daily via background job
- Used for content-based similarity (cosine similarity on vectors)

---

### 2.2 Migration File

**File**: `backend/alembic/versions/2025_11_09_1600_f041_part2_recommendation_engine.py`

**Upgrade**: Create 2 tables, 9 indexes
**Downgrade**: Drop 2 tables (CASCADE)

**Update `docs/db_datamodel.md`**: 45 → 47 tables

---

## 3. API Changes

### 3.1 New Endpoints

#### Endpoint 1: Get Personalized Recommendations

**GET** `/api/v1/recommendations`

**Authentication**: Required (JWT)
**Authorization**: User can only get own recommendations

**Query Parameters**:
- `limit` (int, optional, default=20, max=100): Results per page
- `offset` (int, optional, default=0): Pagination offset
- `exclude_subscribed` (bool, optional, default=true): Exclude already subscribed podcasts

**Response (200 OK)**:
```json
{
  "items": [
    {
      "podcast_id": 123,
      "title": "AI Weekly",
      "description": "Weekly AI news",
      "score": 92.5,
      "reason": "Based on your interest in technology and AI",
      "is_subscribed": false,
      "episode_count": 45
    }
  ],
  "total": 50,
  "limit": 20,
  "offset": 0
}
```

**Business Logic**:
1. Get user_id from JWT
2. Check recommendation_cache for user
3. If cache expired or empty:
   - Run recommendation algorithm
   - Store results in cache (expires in 24h)
4. Fetch from cache, ordered by score DESC
5. Optionally exclude subscribed podcasts
6. Paginate and return

---

#### Endpoint 2: Get Similar Podcasts

**GET** `/api/v1/podcasts/{podcast_id}/similar`

**Authentication**: Optional
**Authorization**: Public endpoint (works for unauthenticated users)

**Query Parameters**:
- `limit` (int, optional, default=10, max=50): Results per page

**Response (200 OK)**:
```json
{
  "items": [
    {
      "podcast_id": 456,
      "title": "Tech Talks",
      "description": "Technology discussions",
      "similarity_score": 88.3,
      "reason": "Similar topics: technology, software, AI"
    }
  ],
  "total": 25,
  "limit": 10
}
```

**Business Logic**:
1. Get podcast features for input podcast_id
2. Find similar podcasts using cosine similarity on topic_keywords_vector
3. Filter by language_code match
4. Order by similarity score DESC
5. Limit results and return

---

#### Endpoint 3: Refresh Recommendations

**POST** `/api/v1/recommendations/refresh`

**Authentication**: Required (JWT)
**Authorization**: User can only refresh own recommendations

**Response (202 Accepted)**:
```json
{
  "message": "Recommendation refresh queued",
  "estimated_completion": "2025-11-09T22:00:00Z"
}
```

**Business Logic**:
1. Get user_id from JWT
2. Queue background job to recompute recommendations
3. Delete existing cache entries for user
4. Return 202 Accepted
5. Background worker runs algorithm and populates cache

---

### 3.2 Update `docs/api-design.md`

Add new section: **"Podcast Recommendations"** with 3 endpoints documented.

---

## 4. Test Requirements

### Test Coverage Target: 85%+ (target 90%+)

### 4.1 Unit Tests (40+ tests)

**File**: `backend/tests/unit/services/test_recommendation_engine.py`

**Test Cases**:

#### Algorithm Tests (20 tests)
- `test_content_based_filtering_finds_similar_podcasts`
- `test_content_based_filtering_matches_language`
- `test_content_based_filtering_excludes_different_language`
- `test_collaborative_filtering_finds_similar_users`
- `test_collaborative_filtering_recommends_unseen_podcasts`
- `test_hybrid_scoring_combines_algorithms`
- `test_cold_start_recommends_popular_podcasts`
- `test_cold_start_uses_content_based_for_new_users`
- `test_similarity_score_calculation_cosine`
- `test_normalize_scores_0_to_100`

#### Caching Tests (10 tests)
- `test_cache_recommendation_results`
- `test_retrieve_cached_recommendations`
- `test_cache_expires_after_24_hours`
- `test_refresh_deletes_old_cache`
- `test_cache_miss_triggers_algorithm`

#### Edge Cases (10 tests)
- `test_no_listening_history_returns_popular`
- `test_no_subscriptions_returns_trending`
- `test_all_podcasts_subscribed_returns_empty`
- `test_exclude_subscribed_filters_correctly`
- `test_user_with_one_subscription_gets_similar`

---

### 4.2 Integration Tests (15+ tests)

**File**: `backend/tests/integration/test_recommendation_api.py`

**Test Cases**:
- `test_get_recommendations_endpoint_success`
- `test_get_recommendations_unauthorized`
- `test_get_recommendations_pagination`
- `test_get_recommendations_exclude_subscribed`
- `test_get_similar_podcasts_endpoint_success`
- `test_get_similar_podcasts_public_access`
- `test_refresh_recommendations_endpoint`
- `test_recommendation_cache_used`
- `test_recommendation_score_ordering`
- `test_similar_podcasts_language_match`
- `test_similar_podcasts_topic_similarity`
- `test_background_job_refreshes_cache`

---

## 5. Security Considerations

### 5.1 Security Requirements

- ✅ **Authentication**: GET /recommendations requires JWT
- ✅ **Authorization**: Users can only see own recommendations
- ✅ **Public access**: GET /podcasts/{id}/similar is public (no auth needed)
- ✅ **Input validation**: Validate podcast_id, limit, offset parameters
- ✅ **No data leakage**: Recommendations don't reveal other users' listening patterns

### 5.2 Security Checklist

- [x] No SQL injection (SQLAlchemy ORM)
- [x] No user enumeration (recommendations private)
- [x] Rate limiting applied (inherit from F022)
- [x] No PII exposure in recommendations

---

## 6. Performance Requirements

### 6.1 Performance Targets

| Metric | Target | Rationale |
|--------|--------|-----------|
| GET /recommendations (cache hit) | < 100ms | Cached results, simple SELECT |
| GET /recommendations (cache miss) | < 2s | Algorithm runs, then caches |
| GET /podcasts/{id}/similar | < 200ms | Precomputed features, fast similarity |
| Algorithm execution time | < 5s | Runs in background, acceptable |
| Cache hit rate | > 90% | Most users check recommendations daily |

### 6.2 Optimization Strategies

**1. Recommendation Caching**:
- Cache valid for 24 hours
- Background job precomputes for active users
- Cache hit rate target: 95%+

**2. Feature Precomputation**:
- `podcast_features` table updated daily
- topic_keywords_vector indexed with GIN for fast similarity
- Cosine similarity computed on precomputed vectors

**3. Database Indexes**:
- Composite index (user_id, score DESC) for fast recommendation queries
- GIN index on topic_keywords_vector for full-text similarity

**4. Query Optimization**:
- No N+1 queries (eager loading)
- Pagination limits result sets
- Background jobs for expensive computations

---

## 7. Implementation Details

### 7.1 Recommendation Algorithms

#### Algorithm 1: Content-Based Filtering

**Input**: User's subscribed podcasts
**Output**: Similar podcasts based on features (topic keywords, language, duration)

**Implementation**:
```python
async def content_based_recommendations(
    self,
    user_id: int,
    limit: int = 20
) -> List[RecommendationScore]:
    """
    Recommend podcasts similar to user's subscriptions

    Uses cosine similarity on topic_keywords_vector
    """
    # Get user's subscribed podcasts
    subscriptions = await self.get_user_subscriptions(user_id)

    # Get features for subscribed podcasts
    subscribed_features = await self.get_podcast_features([s.podcast_id for s in subscriptions])

    # Compute average feature vector
    avg_vector = self.compute_average_vector(subscribed_features)

    # Find similar podcasts using cosine similarity
    similar_podcasts = await self.find_similar_podcasts(
        vector=avg_vector,
        language=subscribed_features[0].language_code,
        exclude_ids=[s.podcast_id for s in subscriptions],
        limit=limit * 2  # Get more for diversity
    )

    # Score = cosine_similarity * 100
    return [
        RecommendationScore(
            podcast_id=p.podcast_id,
            score=p.similarity * 100,
            reason=f"Similar to {subscriptions[0].title}"
        )
        for p in similar_podcasts
    ]
```

**Cosine Similarity Formula**:
```python
def cosine_similarity(vec_a: tsvector, vec_b: tsvector) -> float:
    """
    Compute cosine similarity between two tsvectors

    Formula: similarity = dot(A, B) / (||A|| * ||B||)
    """
    # PostgreSQL ts_rank_cd function computes this
    # SELECT ts_rank_cd(vec_a, vec_b) AS similarity
    pass
```

---

#### Algorithm 2: Collaborative Filtering

**Input**: User's listening history
**Output**: Podcasts liked by users with similar listening patterns

**Implementation**:
```python
async def collaborative_filtering_recommendations(
    self,
    user_id: int,
    limit: int = 20
) -> List[RecommendationScore]:
    """
    Recommend podcasts based on similar users' preferences

    Uses user-user collaborative filtering
    """
    # Find similar users (Jaccard similarity on listened podcasts)
    similar_users = await self.find_similar_users(user_id, top_k=50)

    # Get podcasts listened to by similar users but not by current user
    candidate_podcasts = await self.get_candidate_podcasts(
        user_id=user_id,
        similar_user_ids=[u.user_id for u in similar_users]
    )

    # Score = weighted average of similar users' engagement
    scored_podcasts = []
    for podcast in candidate_podcasts:
        score = self.compute_collaborative_score(
            podcast_id=podcast.podcast_id,
            similar_users=similar_users
        )
        scored_podcasts.append(
            RecommendationScore(
                podcast_id=podcast.podcast_id,
                score=score,
                reason=f"Liked by users similar to you"
            )
        )

    # Sort by score and return top N
    scored_podcasts.sort(key=lambda x: x.score, reverse=True)
    return scored_podcasts[:limit]
```

**User Similarity (Jaccard)**:
```python
def jaccard_similarity(user_a_podcasts: Set[int], user_b_podcasts: Set[int]) -> float:
    """
    Compute Jaccard similarity between two users' listened podcasts

    Formula: J(A, B) = |A ∩ B| / |A ∪ B|
    """
    intersection = user_a_podcasts.intersection(user_b_podcasts)
    union = user_a_podcasts.union(user_b_podcasts)

    if len(union) == 0:
        return 0.0

    return len(intersection) / len(union)
```

---

#### Algorithm 3: Hybrid Scoring

**Input**: Results from content-based + collaborative filtering + popularity
**Output**: Weighted combination with diversity boost

**Implementation**:
```python
async def hybrid_recommendations(
    self,
    user_id: int,
    limit: int = 20
) -> List[RecommendationScore]:
    """
    Combine content-based, collaborative, and popularity-based recommendations

    Weights: content=0.4, collaborative=0.4, popularity=0.2
    """
    # Get recommendations from each algorithm
    content_recs = await self.content_based_recommendations(user_id, limit=50)
    collab_recs = await self.collaborative_filtering_recommendations(user_id, limit=50)
    popular_recs = await self.get_popular_podcasts(limit=20)

    # Combine scores with weights
    combined_scores = {}

    for rec in content_recs:
        combined_scores[rec.podcast_id] = {
            'score': rec.score * 0.4,
            'reasons': [rec.reason]
        }

    for rec in collab_recs:
        if rec.podcast_id in combined_scores:
            combined_scores[rec.podcast_id]['score'] += rec.score * 0.4
            combined_scores[rec.podcast_id]['reasons'].append(rec.reason)
        else:
            combined_scores[rec.podcast_id] = {
                'score': rec.score * 0.4,
                'reasons': [rec.reason]
            }

    for rec in popular_recs:
        if rec.podcast_id in combined_scores:
            combined_scores[rec.podcast_id]['score'] += rec.score * 0.2
        else:
            combined_scores[rec.podcast_id] = {
                'score': rec.score * 0.2,
                'reasons': ["Popular podcast"]
            }

    # Convert to RecommendationScore and sort
    final_recs = [
        RecommendationScore(
            podcast_id=podcast_id,
            score=min(data['score'], 100.0),  # Cap at 100
            reason=", ".join(data['reasons'][:2])  # First 2 reasons
        )
        for podcast_id, data in combined_scores.items()
    ]

    final_recs.sort(key=lambda x: x.score, reverse=True)
    return final_recs[:limit]
```

---

### 7.2 Cold Start Handling

**Problem**: New users have no listening history or subscriptions.

**Solution**: Recommend popular podcasts + content-based on language preference.

**Implementation**:
```python
async def cold_start_recommendations(
    self,
    user_id: int,
    language: str = "en",
    limit: int = 20
) -> List[RecommendationScore]:
    """
    Recommendations for users with no listening history

    Strategy: Popular podcasts in user's language
    """
    popular = await self.get_popular_podcasts(
        language=language,
        min_subscribers=100,
        limit=limit
    )

    return [
        RecommendationScore(
            podcast_id=p.podcast_id,
            score=p.popularity_score,
            reason="Popular podcast in your language"
        )
        for p in popular
    ]
```

---

### 7.3 Background Jobs

**Job 1: Daily Recommendation Refresh**

```python
@celery_app.task
def refresh_recommendations_for_active_users():
    """
    Refresh recommendation cache for users active in last 7 days
    Runs daily at 2 AM
    """
    active_users = get_active_users(days=7)

    for user in active_users:
        # Recompute recommendations
        recommendations = recommendation_engine.hybrid_recommendations(
            user_id=user.user_id,
            limit=100
        )

        # Update cache
        cache_service.store_recommendations(
            user_id=user.user_id,
            recommendations=recommendations,
            expires_at=now() + timedelta(hours=24)
        )
```

**Job 2: Daily Feature Update**

```python
@celery_app.task
def update_podcast_features():
    """
    Recompute podcast features from latest data
    Runs daily at 1 AM
    """
    all_podcasts = get_all_podcasts()

    for podcast in all_podcasts:
        features = compute_podcast_features(podcast)
        upsert_podcast_features(podcast_id=podcast.id, features=features)
```

---

## 8. Rollback Plan

### Rollback Steps

**Step 1**: Revert code deployment
```bash
git revert <commit-sha>
```

**Step 2**: Rollback database migration
```bash
alembic downgrade -1
# Drops recommendation_cache and podcast_features tables
```

**Step 3**: Verify application
```bash
pytest tests/smoke/
curl http://localhost:8000/health
```

---

## 9. Acceptance Criteria

All criteria must be met:

### Functional Criteria
- [ ] Users get personalized recommendations via GET /recommendations
- [ ] Recommendations ordered by score (highest first)
- [ ] Exclude subscribed podcasts option works
- [ ] Similar podcasts endpoint works for any podcast
- [ ] Refresh endpoint triggers background job
- [ ] Cold start users get popular podcasts
- [ ] Recommendations cached for 24 hours
- [ ] Background job refreshes cache daily

### Technical Criteria
- [ ] All 3 API endpoints return correct status codes
- [ ] Database migration works (upgrade + downgrade)
- [ ] docs/db_datamodel.md updated (45 → 47 tables)
- [ ] docs/api-design.md updated (3 new endpoints)
- [ ] Test coverage ≥ 85%
- [ ] Algorithm execution time < 5s
- [ ] Cached response time < 100ms

---

## 10. Definition of Done

All items must be checked:

### Code Quality ✅
- [ ] TDD followed (tests before implementation)
- [ ] All 55+ tests pass (100% pass rate)
- [ ] Test coverage ≥ 85%
- [ ] No linting errors (ruff, mypy)
- [ ] No security issues (bandit)

### Documentation ✅
- [ ] Design document complete
- [ ] docs/api-design.md updated (3 endpoints)
- [ ] docs/db_datamodel.md updated (2 tables)
- [ ] Docstrings on all functions
- [ ] Algorithm documentation clear

### Database ✅
- [ ] Alembic migration created and tested
- [ ] Migration rollback tested
- [ ] Test database updated
- [ ] Background jobs scheduled

### Performance ✅
- [ ] Cache hit rate > 90%
- [ ] Algorithm execution < 5s
- [ ] API response < 100ms (cached)
- [ ] Indexes verified with EXPLAIN

---

## Cross-References

### Related Documents
- **Design Document**: `docs/design/F041-Part2-Recommendation-Engine.md` (this file)
- **Implementation Prompt**: `docs/prompts/F041-Part2-implementation-prompt.md`
- **Agent Launch**: `docs/prompts/F041-Part2-agent-launch.md`
- **Part 1 (Dependency)**: `docs/design/F041-Part1-Listening-History.md`
- **Part 3 (Blocked)**: `docs/design/F041-Part3-Frontend-Integration.md`

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F041-part2-recommendation-engine`

---

**Document End**
