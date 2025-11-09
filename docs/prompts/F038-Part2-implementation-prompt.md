# Implementation Prompt: F038-Part2 - Podcast Star Ratings (Backend API & Services)

**AI Agent Role**: Developer Agent
**Feature**: F038-Part2 - Backend API & Services
**Design Document**: `docs/design/F038-Part2-Backend-API.md`
**Workflow**: TDD (RED-GREEN-REFACTOR)

---

## Instructions for AI Developer Agent

Implement **F038-Part2: Podcast Star Ratings - Backend API & Services** following strict TDD discipline.

### Your Task

Create API endpoints and service layer for podcast ratings with these deliverables:

1. **Pydantic Schemas** - Request/response models for ratings
2. **RatingService** - Business logic for rating CRUD
3. **RatingAggregationService** - Calculate rating statistics
4. **API Router** - 5 REST endpoints for ratings
5. **Unit Tests** - Service layer tests (40+ tests)
6. **Integration Tests** - API endpoint tests (30+ tests)
7. **Documentation Updates** - Update `docs/api-design.md`

---

## TDD Workflow (RED-GREEN-REFACTOR)

### 🔴 RED Phase: Write Failing Tests First

**STEP 1**: Read design document: `docs/design/F038-Part2-Backend-API.md`

**STEP 2**: Create test files (will fail initially):
```bash
touch backend/tests/unit/services/test_rating_service.py
touch backend/tests/unit/services/test_rating_aggregation_service.py
touch backend/tests/integration/api/test_ratings_api.py
```

**STEP 3**: Write ALL tests first:
- Service tests (40+ tests covering create, update, delete, aggregates)
- API tests (30+ tests covering all 5 endpoints + edge cases)
- Tests MUST fail initially (services/endpoints don't exist)
- Run: `pytest backend/tests/ -k rating -v` → verify failures

### 🟢 GREEN Phase: Implement to Pass

**STEP 4**: Create Pydantic schemas:
`backend/app/schemas/rating.py`

**STEP 5**: Implement RatingService:
`backend/app/services/rating_service.py`

**STEP 6**: Implement RatingAggregationService:
`backend/app/services/rating_aggregation_service.py`

**STEP 7**: Create API router:
`backend/app/api/v1/ratings.py`

**STEP 8**: Register router in main app

**STEP 9**: Run tests → all should pass

### 🔵 REFACTOR Phase: Clean Up

**STEP 10**: Refactor code, verify coverage ≥ 85%

---

## Implementation Guide

### Pydantic Schemas

```python
# backend/app/schemas/rating.py
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class RatingCreateRequest(BaseModel):
    rating_value: int = Field(..., ge=1, le=5)
    review_text: Optional[str] = Field(None, max_length=2000)

class RatingUpdateRequest(BaseModel):
    rating_value: int = Field(..., ge=1, le=5)
    review_text: Optional[str] = Field(None, max_length=2000)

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
    avg_rating: Optional[float]
    rating_count: int
    distribution: RatingDistribution
    distribution_percentages: RatingDistributionPercentages
```

### RatingService Implementation

Key methods to implement:
- `create_rating()` - Create + update aggregates in transaction
- `update_rating()` - Update + recalculate aggregates
- `delete_rating()` - Delete + update aggregates
- `get_user_rating()` - Get user's rating
- `check_can_rate_podcast()` - Authorization check (not owner)
- `update_podcast_aggregates()` - Recalculate avg + count

### API Router Implementation

5 endpoints as specified in design document section 3.

**Critical**: Use dependency injection for authentication and database session.

---

## Test Examples

See design document section 5 for complete test requirements.

**Service Test Example**:
```python
async def test_create_rating_updates_podcast_aggregates(test_db, sample_user, sample_podcast):
    service = RatingService(test_db)

    # Create rating
    rating = await service.create_rating(
        user_id=sample_user.user_id,
        podcast_id=sample_podcast.podcast_id,
        rating_value=5
    )

    # Verify aggregate updated
    test_db.refresh(sample_podcast)
    assert sample_podcast.avg_rating == 5.0
    assert sample_podcast.rating_count == 1
```

**API Test Example**:
```python
async def test_submit_rating_duplicate_returns_409(client, auth_headers, sample_podcast):
    # Submit first rating
    response = await client.post(
        f"/api/v1/podcasts/{sample_podcast.podcast_id}/ratings",
        json={"rating_value": 5},
        headers=auth_headers
    )
    assert response.status_code == 201

    # Attempt duplicate
    response = await client.post(
        f"/api/v1/podcasts/{sample_podcast.podcast_id}/ratings",
        json={"rating_value": 3},
        headers=auth_headers
    )
    assert response.status_code == 409
```

---

## Critical Requirements

✅ Tests BEFORE implementation (TDD mandatory)
✅ Test coverage ≥ 85%
✅ Authorization: User cannot rate own podcast
✅ Duplicate prevention: 409 Conflict if already rated
✅ Atomic transactions: Rating + aggregate update together
✅ Update `docs/api-design.md` with all 5 endpoints
✅ No TODO comments, no stub functions
✅ Type hints on all functions
✅ Async/await patterns throughout

---

## Definition of Done

- [ ] All tests written FIRST (RED)
- [ ] All tests pass (GREEN)
- [ ] Coverage ≥ 85%
- [ ] All 5 endpoints working
- [ ] Authorization checks working
- [ ] Aggregate updates atomic
- [ ] docs/api-design.md updated
- [ ] Implementation report created

**END OF IMPLEMENTATION PROMPT**
