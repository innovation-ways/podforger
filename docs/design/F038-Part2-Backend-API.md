# Design Document: F038-Part2 - Podcast Star Ratings (Backend API & Services)

**Feature ID**: F038-Part2
**Feature Name**: Podcast Star Ratings - Backend API & Services
**Priority**: MEDIUM
**Effort Estimate**: Medium (2-3 days)
**Dependencies**: F038-Part1 (Database Schema & Models) COMPLETE
**Phase**: 2 Completion
**Created**: 2025-11-09
**Status**: Ready for Implementation

---

## 1. Overview

### 1.1 Purpose

Implement backend API endpoints and services for podcast ratings, enabling users to submit/update/delete ratings and retrieve rating aggregates with distribution statistics.

### 1.2 Problem Statement

**Current State**:
- Database schema exists (Part 1 complete)
- No API endpoints for rating submission
- No service layer for rating aggregation
- No way for users to interact with ratings

**Required Capabilities**:
1. **Submit Rating**: User rates a podcast (1-5 stars + optional review)
2. **Update Rating**: User changes their existing rating
3. **Delete Rating**: User removes their rating
4. **Get My Rating**: User views their rating for a podcast
5. **Get Aggregates**: Anyone views avg rating + distribution for a podcast
6. **Update Podcast Aggregates**: Auto-update podcast.avg_rating when ratings change

### 1.3 Goals

**Primary Goals**:
- RESTful API endpoints for rating CRUD operations
- RatingService for business logic (create, update, delete, aggregate)
- RatingAggregationService for calculating avg + distribution
- Auto-update podcast.avg_rating and rating_count on changes
- Input validation (Pydantic schemas)
- Authorization (users can't rate own podcasts)
- Comprehensive error handling

**Secondary Goals**:
- Rate limiting integration (F022)
- Observability (structured logging, metrics)
- Async/await patterns for database operations
- OpenAPI documentation auto-generation

### 1.4 Non-Goals

- **Frontend components** (Part 3)
- **Rating moderation** (separate feature)
- **Email notifications** (separate feature)
- **Podcast discovery** (separate feature, uses ratings)
- **Analytics dashboard** (separate feature)

### 1.5 Success Criteria

✅ 5 API endpoints implemented and tested
✅ RatingService implements CRUD with aggregation updates
✅ Users can submit ratings (POST)
✅ Users can update their ratings (PUT)
✅ Users can delete their ratings (DELETE)
✅ Users can view their rating (GET /me)
✅ Anyone can view aggregate ratings (GET /aggregates)
✅ Authorization prevents rating own podcasts
✅ Duplicate rating attempts return 409 Conflict
✅ podcast.avg_rating auto-updates when ratings change
✅ Test coverage ≥ 85%
✅ API docs updated in docs/api-design.md

---

## 2. Database Changes

### 2.1 New Tables

**No new tables** (schema complete in Part 1).

### 2.2 Modified Tables

**No schema modifications** (Part 1 complete).

### 2.3 Data Operations

**Service-Level Updates**:
- RatingService will update `podcasts.avg_rating` and `podcasts.rating_count` after rating create/update/delete
- Uses database transactions to ensure consistency

---

## 3. API Endpoints

### 3.1 Endpoint Summary

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/v1/podcasts/{podcast_id}/ratings` | Required | Submit new rating |
| PUT | `/api/v1/podcasts/{podcast_id}/ratings` | Required | Update my rating |
| DELETE | `/api/v1/podcasts/{podcast_id}/ratings` | Required | Delete my rating |
| GET | `/api/v1/podcasts/{podcast_id}/ratings/me` | Required | Get my rating |
| GET | `/api/v1/podcasts/{podcast_id}/ratings` | Optional | Get aggregate + distribution |

---

### 3.2 Submit Rating

**POST** `/api/v1/podcasts/{podcast_id}/ratings`

**Purpose**: Submit a new rating for a podcast

**Authentication**: Required (JWT)

**Authorization**:
- User must be authenticated
- User cannot rate their own podcast (403 Forbidden)
- User cannot rate same podcast twice (409 Conflict - use PUT to update)

**Request Body**:
```json
{
  "rating_value": 5,
  "review_text": "Excellent podcast! Very informative and engaging."
}
```

**Request Schema** (`RatingCreateRequest`):
```python
class RatingCreateRequest(BaseModel):
    rating_value: int = Field(..., ge=1, le=5, description="Rating value (1-5 stars)")
    review_text: Optional[str] = Field(None, max_length=2000, description="Optional review text")
```

**Response** (201 Created):
```json
{
  "rating_id": 123,
  "podcast_id": 1,
  "user_id": 45,
  "rating_value": 5,
  "review_text": "Excellent podcast! Very informative and engaging.",
  "created_at": "2025-11-09T10:00:00Z",
  "updated_at": "2025-11-09T10:00:00Z"
}
```

**Response Schema** (`RatingResponse`):
```python
class RatingResponse(BaseModel):
    rating_id: int
    podcast_id: int
    user_id: int
    rating_value: int
    review_text: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
```

**Error Responses**:
- **400 Bad Request**: Invalid rating_value (not 1-5) or review_text too long
- **401 Unauthorized**: Missing/invalid JWT
- **403 Forbidden**: User trying to rate their own podcast
- **404 Not Found**: Podcast doesn't exist
- **409 Conflict**: User already rated this podcast (use PUT to update)

---

### 3.3 Update Rating

**PUT** `/api/v1/podcasts/{podcast_id}/ratings`

**Purpose**: Update user's existing rating

**Authentication**: Required (JWT)

**Authorization**:
- User must own the existing rating

**Request Body**:
```json
{
  "rating_value": 4,
  "review_text": "Updated review text after listening to more episodes."
}
```

**Request Schema** (`RatingUpdateRequest`):
```python
class RatingUpdateRequest(BaseModel):
    rating_value: int = Field(..., ge=1, le=5)
    review_text: Optional[str] = Field(None, max_length=2000)
```

**Response** (200 OK):
```json
{
  "rating_id": 123,
  "podcast_id": 1,
  "user_id": 45,
  "rating_value": 4,
  "review_text": "Updated review text after listening to more episodes.",
  "created_at": "2025-11-09T10:00:00Z",
  "updated_at": "2025-11-09T11:30:00Z"
}
```

**Error Responses**:
- **400 Bad Request**: Invalid data
- **401 Unauthorized**: Missing/invalid JWT
- **404 Not Found**: Rating doesn't exist (user hasn't rated this podcast yet)

---

### 3.4 Delete Rating

**DELETE** `/api/v1/podcasts/{podcast_id}/ratings`

**Purpose**: Delete user's rating

**Authentication**: Required (JWT)

**Authorization**:
- User must own the rating

**Request**: No body

**Response** (204 No Content): Empty response

**Error Responses**:
- **401 Unauthorized**: Missing/invalid JWT
- **404 Not Found**: Rating doesn't exist

---

### 3.5 Get My Rating

**GET** `/api/v1/podcasts/{podcast_id}/ratings/me`

**Purpose**: Get authenticated user's rating for a podcast

**Authentication**: Required (JWT)

**Request**: No body

**Response** (200 OK):
```json
{
  "rating_id": 123,
  "podcast_id": 1,
  "user_id": 45,
  "rating_value": 4,
  "review_text": "Great content!",
  "created_at": "2025-11-09T10:00:00Z",
  "updated_at": "2025-11-09T11:30:00Z"
}
```

**Response** (404 Not Found):
```json
{
  "detail": "You have not rated this podcast yet."
}
```

---

### 3.6 Get Rating Aggregates

**GET** `/api/v1/podcasts/{podcast_id}/ratings`

**Purpose**: Get aggregate rating statistics and distribution

**Authentication**: Optional (public endpoint)

**Request**: No body

**Response** (200 OK):
```json
{
  "podcast_id": 1,
  "avg_rating": 4.35,
  "rating_count": 127,
  "distribution": {
    "5_star": 65,
    "4_star": 42,
    "3_star": 15,
    "2_star": 3,
    "1_star": 2
  },
  "distribution_percentages": {
    "5_star": 51.2,
    "4_star": 33.1,
    "3_star": 11.8,
    "2_star": 2.4,
    "1_star": 1.6
  }
}
```

**Response Schema** (`RatingAggregateResponse`):
```python
class RatingDistribution(BaseModel):
    five_star: int = Field(..., alias="5_star")
    four_star: int = Field(..., alias="4_star")
    three_star: int = Field(..., alias="3_star")
    two_star: int = Field(..., alias="2_star")
    one_star: int = Field(..., alias="1_star")

class RatingDistributionPercentages(BaseModel):
    five_star: float = Field(..., alias="5_star")
    four_star: float = Field(..., alias="4_star")
    three_star: float = Field(..., alias="3_star")
    two_star: float = Field(..., alias="2_star")
    one_star: float = Field(..., alias="1_star")

class RatingAggregateResponse(BaseModel):
    podcast_id: int
    avg_rating: Optional[float] = Field(None, description="Average rating (null if no ratings)")
    rating_count: int
    distribution: RatingDistribution
    distribution_percentages: RatingDistributionPercentages
```

**Response** (404 Not Found):
```json
{
  "detail": "Podcast not found"
}
```

**Special Case** (No ratings yet):
```json
{
  "podcast_id": 1,
  "avg_rating": null,
  "rating_count": 0,
  "distribution": {
    "5_star": 0,
    "4_star": 0,
    "3_star": 0,
    "2_star": 0,
    "1_star": 0
  },
  "distribution_percentages": {
    "5_star": 0.0,
    "4_star": 0.0,
    "3_star": 0.0,
    "2_star": 0.0,
    "1_star": 0.0
  }
}
```

---

## 4. Service Layer

### 4.1 RatingService

**File**: `backend/app/services/rating_service.py`

**Purpose**: Business logic for rating CRUD operations

**Methods**:

```python
class RatingService:
    """Service for managing podcast ratings"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_rating(
        self,
        user_id: int,
        podcast_id: int,
        rating_value: int,
        review_text: Optional[str] = None
    ) -> PodcastRating:
        """Create new rating and update podcast aggregates"""

    async def update_rating(
        self,
        user_id: int,
        podcast_id: int,
        rating_value: int,
        review_text: Optional[str] = None
    ) -> PodcastRating:
        """Update existing rating and recalculate aggregates"""

    async def delete_rating(self, user_id: int, podcast_id: int) -> None:
        """Delete rating and update podcast aggregates"""

    async def get_user_rating(
        self, user_id: int, podcast_id: int
    ) -> Optional[PodcastRating]:
        """Get user's rating for a podcast"""

    async def check_can_rate_podcast(
        self, user_id: int, podcast_id: int
    ) -> bool:
        """Check if user can rate podcast (not owner)"""

    async def rating_exists(self, user_id: int, podcast_id: int) -> bool:
        """Check if user already rated podcast"""

    async def update_podcast_aggregates(self, podcast_id: int) -> None:
        """Recalculate and update podcast avg_rating and rating_count"""
```

**Business Rules**:
1. User cannot rate their own podcast
2. User can only have 1 rating per podcast
3. Rating value must be 1-5
4. Review text max 2000 chars
5. After create/update/delete → update podcast aggregates

---

### 4.2 RatingAggregationService

**File**: `backend/app/services/rating_aggregation_service.py`

**Purpose**: Calculate rating statistics and distribution

**Methods**:

```python
class RatingAggregationService:
    """Service for rating aggregation and statistics"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_rating_aggregates(
        self, podcast_id: int
    ) -> Dict[str, Any]:
        """Get complete rating aggregates for a podcast"""

    async def calculate_average(self, podcast_id: int) -> Optional[float]:
        """Calculate average rating (None if no ratings)"""

    async def get_rating_count(self, podcast_id: int) -> int:
        """Get total rating count"""

    async def get_distribution(self, podcast_id: int) -> Dict[str, int]:
        """Get rating distribution (count per star level)"""

    async def get_distribution_percentages(
        self, podcast_id: int
    ) -> Dict[str, float]:
        """Get rating distribution as percentages"""
```

**Aggregation Queries**:
```sql
-- Average rating
SELECT AVG(rating_value) FROM podcast_ratings WHERE podcast_id = ?

-- Distribution
SELECT
    rating_value,
    COUNT(*) as count
FROM podcast_ratings
WHERE podcast_id = ?
GROUP BY rating_value
ORDER BY rating_value DESC
```

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ coverage for services and API endpoints

### 5.2 Unit Tests

**File**: `backend/tests/unit/services/test_rating_service.py`

**Test Cases** (25+ tests):

1. **Create Rating**:
   - `test_create_rating_with_valid_data`
   - `test_create_rating_updates_podcast_aggregates`
   - `test_create_rating_prevents_duplicate`
   - `test_create_rating_prevents_owner_rating_own_podcast`
   - `test_create_rating_without_review_text`

2. **Update Rating**:
   - `test_update_rating_changes_value`
   - `test_update_rating_updates_aggregates`
   - `test_update_rating_not_found_raises_404`
   - `test_update_rating_changes_updated_at`

3. **Delete Rating**:
   - `test_delete_rating_removes_rating`
   - `test_delete_rating_updates_aggregates`
   - `test_delete_rating_not_found_raises_404`

4. **Get User Rating**:
   - `test_get_user_rating_returns_rating`
   - `test_get_user_rating_returns_none_if_not_exists`

5. **Aggregate Updates**:
   - `test_update_aggregates_calculates_correct_average`
   - `test_update_aggregates_updates_count`
   - `test_update_aggregates_with_no_ratings_sets_null`

**File**: `backend/tests/unit/services/test_rating_aggregation_service.py`

**Test Cases** (15+ tests):

1. **Distribution**:
   - `test_get_distribution_returns_correct_counts`
   - `test_get_distribution_with_no_ratings_returns_zeros`
   - `test_get_distribution_percentages_sums_to_100`

2. **Average**:
   - `test_calculate_average_with_ratings`
   - `test_calculate_average_with_no_ratings_returns_none`
   - `test_calculate_average_rounds_to_2_decimals`

3. **Aggregates**:
   - `test_get_rating_aggregates_complete_response`

---

### 5.3 Integration Tests

**File**: `backend/tests/integration/api/test_ratings_api.py`

**Test Cases** (30+ tests):

1. **POST /ratings**:
   - `test_submit_rating_creates_rating_201`
   - `test_submit_rating_updates_podcast_aggregates`
   - `test_submit_rating_duplicate_returns_409`
   - `test_submit_rating_own_podcast_returns_403`
   - `test_submit_rating_invalid_value_returns_400`
   - `test_submit_rating_unauthenticated_returns_401`
   - `test_submit_rating_podcast_not_found_returns_404`

2. **PUT /ratings**:
   - `test_update_rating_changes_value_200`
   - `test_update_rating_updates_aggregates`
   - `test_update_rating_not_exists_returns_404`

3. **DELETE /ratings**:
   - `test_delete_rating_removes_rating_204`
   - `test_delete_rating_updates_aggregates`
   - `test_delete_rating_not_exists_returns_404`

4. **GET /ratings/me**:
   - `test_get_my_rating_returns_rating_200`
   - `test_get_my_rating_not_exists_returns_404`
   - `test_get_my_rating_unauthenticated_returns_401`

5. **GET /ratings**:
   - `test_get_aggregates_returns_stats_200`
   - `test_get_aggregates_no_ratings_returns_zeros`
   - `test_get_aggregates_public_endpoint_no_auth`
   - `test_get_aggregates_podcast_not_found_returns_404`

---

## 6. Security Considerations

### 6.1 Authorization

**Business Rules**:
- Users cannot rate their own podcasts (403 Forbidden)
- Users can only update/delete their own ratings
- Aggregate endpoint is public (no auth required)

**Implementation**:
```python
async def check_can_rate_podcast(user_id: int, podcast_id: int, db: AsyncSession) -> bool:
    """Check if user can rate podcast (not owner)"""
    podcast = await db.get(Podcast, podcast_id)
    if podcast.user_id == user_id:
        raise HTTPException(status_code=403, detail="Cannot rate your own podcast")
    return True
```

### 6.2 Input Validation

**Pydantic Validation**:
- rating_value: Must be 1-5 (Field validators)
- review_text: Max 2000 chars
- Sanitize review_text (strip HTML, prevent XSS)

**Sanitization** (optional, recommended):
```python
from bleach import clean

def sanitize_review_text(text: Optional[str]) -> Optional[str]:
    """Strip HTML tags from review text"""
    if text is None:
        return None
    return clean(text, tags=[], strip=True)
```

### 6.3 Rate Limiting

**Integration with F022**:
- POST /ratings: 20/hour per user (prevent spam)
- PUT /ratings: 20/hour per user
- DELETE /ratings: 10/hour per user
- GET /ratings: 100/minute (public, generous)

---

## 7. Performance Considerations

### 7.1 Query Optimization

**Aggregate Calculation**:
- Use denormalized fields (podcast.avg_rating, podcast.rating_count) for fast reads
- Update aggregates in same transaction as rating create/update/delete
- Aggregation query uses index on podcast_id

**Expected Performance**:
- GET /ratings (aggregates): < 50ms (uses denormalized data)
- POST /ratings: < 100ms (includes aggregate update)
- PUT /ratings: < 100ms (includes aggregate update)
- DELETE /ratings: < 100ms (includes aggregate update)

### 7.2 Database Transactions

**Critical**: All rating operations must be atomic:
```python
async with db.begin():
    # Create/update/delete rating
    # Update podcast aggregates
    # Commit or rollback together
```

### 7.3 N+1 Query Prevention

**Avoid**:
```python
# BAD: N+1 queries
for podcast in podcasts:
    rating_count = db.query(PodcastRating).filter_by(podcast_id=podcast.id).count()
```

**Use Denormalized Fields**:
```python
# GOOD: Use denormalized field
for podcast in podcasts:
    rating_count = podcast.rating_count  # Already on model
```

---

## 8. Observability

### 8.1 Structured Logging

**Log Events**:
```python
import structlog

logger = structlog.get_logger()

# On rating creation
logger.info("rating_created",
    rating_id=rating.rating_id,
    podcast_id=podcast_id,
    user_id=user_id,
    rating_value=rating_value
)

# On aggregate update
logger.info("podcast_aggregates_updated",
    podcast_id=podcast_id,
    new_avg_rating=avg_rating,
    new_rating_count=rating_count
)
```

### 8.2 Metrics

**Prometheus Metrics**:
```python
from prometheus_client import Counter, Histogram

ratings_created_total = Counter("ratings_created_total", "Total ratings created")
ratings_updated_total = Counter("ratings_updated_total", "Total ratings updated")
ratings_deleted_total = Counter("ratings_deleted_total", "Total ratings deleted")

rating_value_distribution = Histogram(
    "rating_value_distribution",
    "Distribution of rating values",
    buckets=[1, 2, 3, 4, 5]
)
```

---

## 9. Documentation Updates

### 9.1 API Design

**File**: `docs/api-design.md`

Add new section:

```markdown
### Rating Management

#### Submit Rating

**POST** `/api/v1/podcasts/{podcast_id}/ratings`

[Full spec from section 3.2]

#### Update Rating

**PUT** `/api/v1/podcasts/{podcast_id}/ratings`

[Full spec from section 3.3]

[... all endpoints ...]
```

---

## 10. Definition of Done

**Part 2 Complete When**:

- [ ] All 5 API endpoints implemented
- [ ] RatingService complete (all methods)
- [ ] RatingAggregationService complete
- [ ] All unit tests pass (40+ tests)
- [ ] All integration tests pass (30+ tests)
- [ ] Test coverage ≥ 85%
- [ ] Authorization checks working
- [ ] Aggregate updates working correctly
- [ ] OpenAPI docs auto-generated
- [ ] `docs/api-design.md` updated
- [ ] Code review passed
- [ ] No CRITICAL or HIGH issues

---

## 11. Dependencies

**Required Before Starting**:
- F038-Part1 COMPLETE (database schema, models)
- Authentication system working (JWT)
- Database migrations applied

**Blocks**:
- F038-Part3 (Frontend UI) - needs these API endpoints

---

## 12. Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Aggregate calculation drift | MEDIUM | MEDIUM | Use database transactions, add reconciliation job |
| Race conditions on concurrent ratings | LOW | MEDIUM | Use database unique constraint as safety net |
| Performance issues with large rating counts | LOW | LOW | Use denormalized aggregates, test with 10K+ ratings |

---

**Document End**
