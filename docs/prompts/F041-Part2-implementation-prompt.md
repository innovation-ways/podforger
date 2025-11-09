# Implementation Prompt: F041-Part2 - Recommendation Engine

**Feature ID**: F041-Part2
**Design Document**: `docs/design/F041-Part2-Recommendation-Engine.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

Implement the recommendation engine that generates personalized podcast suggestions using collaborative filtering, content-based filtering, and hybrid algorithms.

**Dependencies**: F041-Part1 MUST be complete (listening_events, user_subscriptions tables required).

---

## What You're Building

### Core Components
1. **2 Database Tables**:
   - `recommendation_cache` (cache scores for 24h)
   - `podcast_features` (precomputed similarity features)

2. **3 API Endpoints**:
   - GET `/api/v1/recommendations` (personalized recommendations)
   - GET `/api/v1/podcasts/{id}/similar` (similar podcasts)
   - POST `/api/v1/recommendations/refresh` (trigger cache refresh)

3. **3 Recommendation Algorithms**:
   - Content-based filtering (cosine similarity on topic keywords)
   - Collaborative filtering (user-user similarity)
   - Hybrid scoring (weighted combination + popularity boost)

4. **Background Jobs**:
   - Daily recommendation refresh (active users)
   - Daily feature update (podcast_features table)

5. **Tests**: 55+ tests (40 unit, 15 integration), 85%+ coverage

---

## Critical Requirements

### Database Migration ⚠️ CRITICAL
```bash
# Create migration
alembic revision -m "F041-Part2: Add recommendation engine"

# Test upgrade
alembic upgrade head

# Test downgrade
alembic downgrade -1

# Re-upgrade
alembic upgrade head

# Verify tables
psql -d podforger -c "\dt recommendation_cache"
psql -d podforger -c "\dt podcast_features"
```

**Update docs/db_datamodel.md**:
- Table count: 45 → 47
- Add "Recommendation Engine Tables" section

---

### API Implementation ⚠️ CRITICAL

**Service**: `backend/app/services/recommendation_engine_service.py`

**Key Methods**:
```python
class RecommendationEngineService:
    async def get_recommendations(user_id: int, limit: int) -> List[Recommendation]
    async def get_similar_podcasts(podcast_id: int, limit: int) -> List[SimilarPodcast]
    async def refresh_recommendations(user_id: int) -> None

    # Algorithm methods
    async def content_based_filtering(user_id: int) -> List[Score]
    async def collaborative_filtering(user_id: int) -> List[Score]
    async def hybrid_scoring(user_id: int) -> List[Score]
    async def cold_start_recommendations(user_id: int) -> List[Score]
```

**Router**: `backend/app/api/v1/recommendations.py`

**Update docs/api-design.md**: Add "Podcast Recommendations" section (3 endpoints).

---

### Algorithm Implementation ⚠️ CRITICAL

**1. Content-Based Filtering**:
```python
# Cosine similarity on topic_keywords_vector
# Formula: similarity = dot(A, B) / (||A|| * ||B||)
# Use PostgreSQL ts_rank_cd for tsvector similarity
```

**2. Collaborative Filtering**:
```python
# User-user similarity (Jaccard on listened podcasts)
# Formula: J(A, B) = |A ∩ B| / |A ∪ B|
# Recommend podcasts liked by similar users
```

**3. Hybrid Scoring**:
```python
# Weighted combination:
# final_score = content * 0.4 + collaborative * 0.4 + popularity * 0.2
```

**4. Cold Start**:
```python
# New users → popular podcasts in their language
```

---

### Test Coverage ⚠️ CRITICAL

**Target**: 85%+ (aim for 90%+)

**Unit Tests** (`backend/tests/unit/services/test_recommendation_engine.py`):
- 20 algorithm tests
- 10 caching tests
- 10 edge case tests

**Integration Tests** (`backend/tests/integration/test_recommendation_api.py`):
- 15 API endpoint tests

**Run Coverage**:
```bash
pytest --cov=backend/app/services/recommendation_engine_service.py \
       --cov=backend/app/api/v1/recommendations.py \
       --cov-report=term-missing
```

---

## TDD Workflow (MANDATORY)

### Step 1: Write Algorithm Tests First (RED)
```python
def test_content_based_filtering_finds_similar_podcasts():
    """Test content-based algorithm finds podcasts with similar topics"""
    # Arrange: User subscribed to "Tech News" (keywords: technology, AI)
    user_subscriptions = [podcast_with_keywords(["technology", "AI"])]

    # Act: Run content-based filtering
    recommendations = await engine.content_based_filtering(user_id=1)

    # Assert: Recommendations should have similar keywords
    assert len(recommendations) > 0
    assert "technology" in recommendations[0].topic_keywords
    # Test FAILS - method not implemented
```

### Step 2: Implement Algorithm (GREEN)
```python
async def content_based_filtering(self, user_id: int):
    # Minimal implementation to pass test
    user_subs = await self.get_user_subscriptions(user_id)
    similar = await self.find_similar_podcasts(user_subs[0].podcast_id)
    return similar
```

### Step 3: Refactor (BLUE)
```python
async def content_based_filtering(self, user_id: int):
    """Full implementation with vector similarity, language matching, etc."""
    # Add comprehensive logic
    # Tests still pass
```

---

## Implementation Steps

1. **Create Database Models**
   - `backend/app/models/recommendation_cache.py`
   - `backend/app/models/podcast_features.py`

2. **Create Migration**
   - `backend/alembic/versions/*_f041_part2_recommendation_engine.py`
   - Test: upgrade + downgrade + re-upgrade

3. **Create Pydantic Schemas**
   - `backend/app/schemas/recommendations.py`

4. **Implement Service (TDD)**
   - Write 40 unit tests FIRST
   - Implement `RecommendationEngineService`
   - Implement 3 algorithms (content, collaborative, hybrid)

5. **Implement API Endpoints (TDD)**
   - Write 15 integration tests FIRST
   - Create router `backend/app/api/v1/recommendations.py`
   - Register router

6. **Implement Background Jobs**
   - `backend/app/tasks/recommendation_refresh.py`
   - Schedule with Celery/APScheduler

7. **Verify Coverage**: pytest --cov (≥85%)

8. **Update Documentation**
   - docs/db_datamodel.md (2 new tables)
   - docs/api-design.md (3 new endpoints)

9. **Generate Report**: `docs/reports/F041-Part2-implementation-report.md`

---

## Performance Requirements

- GET /recommendations (cache hit): < 100ms
- GET /recommendations (cache miss): < 2s
- GET /podcasts/{id}/similar: < 200ms
- Algorithm execution: < 5s
- Cache hit rate: > 90%

**Optimization**:
- Cache recommendations for 24h
- Precompute podcast_features daily
- Use GIN index on topic_keywords_vector
- Background jobs for expensive operations

---

## Security

✅ Authentication on GET /recommendations
✅ Authorization: users can only see own recommendations
✅ Public access: GET /podcasts/{id}/similar (no auth)
✅ Input validation: podcast_id, limit, offset
✅ No SQL injection (SQLAlchemy ORM)

---

## Deliverables

- Working code with 55+ tests passing
- Database migration tested
- 3 API endpoints working
- 3 algorithms implemented
- Background jobs scheduled
- Documentation updated
- Implementation report

---

**READ**: `docs/design/F041-Part2-Recommendation-Engine.md` for full specifications.

**START**: Write algorithm tests first, then implement.
