# Design Document: F025-Part2 - Episode Publishing Control (Backend API & Business Logic)

**Feature ID**: F025-Part2
**Feature Name**: Public/Private Episode Publishing Control - Backend API & Business Logic
**Priority**: HIGH
**Effort Estimate**: Medium (6-8 hours)
**Dependencies**: F025-Part1 (Database Schema & Models) - MUST BE COMPLETE FIRST
**Phase**: Phase 2 - Backend Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Implement API endpoints and business logic to allow Pro users to control episode visibility (public vs private) and filter episodes by visibility in community library.

### 1.2 Problem Statement

**Current State** (after Part 1):
- Database supports `is_public` field on episodes
- Database supports `subscription_tier` field on users
- No API endpoints to toggle visibility
- No permission checks for Pro-tier gating
- No query filtering by visibility
- Community library doesn't respect privacy settings

**Desired State**:
- Pro users can toggle episode visibility via API
- Free users cannot make episodes public (Pro feature)
- Community library only shows public episodes
- Private episodes only visible to owner
- Permission errors return clear messages

### 1.3 Goals

**Primary Goals**:
- Implement visibility toggle endpoint with Pro-tier gating
- Add visibility filtering to episode list endpoints
- Implement ownership checks for private episode access
- Achieve 85%+ test coverage
- Document all API changes in `docs/api-design.md`

**Secondary Goals**:
- Structured logging for visibility changes
- Metrics for public vs private episode counts
- Audit trail for visibility changes

### 1.4 Non-Goals

- **Frontend UI** (Part 3)
- **Subscription management** (separate feature)
- **Payment integration** (separate feature)
- **Email notifications** (separate feature)

### 1.5 Success Criteria

✅ PATCH /api/v1/episodes/{id}/visibility endpoint implemented
✅ Pro users can toggle episode visibility
✅ Free users blocked from making episodes public (clear error)
✅ GET /api/v1/community/episodes only returns public episodes
✅ GET /api/v1/episodes/{id} enforces ownership for private episodes
✅ Service layer implements business logic
✅ Permission checks implemented (Pro-tier gating)
✅ Test coverage ≥ 85%
✅ All tests passing (100% pass rate)
✅ docs/api-design.md updated

---

## 2. API Changes

### 2.1 New Endpoints

#### PATCH /api/v1/episodes/{id}/visibility

**Purpose**: Toggle episode visibility (public/private)

**Authentication**: Required (JWT)

**Authorization**:
- User must own the podcast containing the episode
- User must be on Pro tier or higher to make episode public
- Free users can make episodes private (downgrade)

**Request**:
```http
PATCH /api/v1/episodes/{id}/visibility
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
  "is_public": true
}
```

**Request Schema** (Pydantic):
```python
class EpisodeVisibilityRequest(BaseModel):
    is_public: bool = Field(..., description="Whether episode should be public")
```

**Success Response** (200 OK):
```json
{
  "episode_id": 123,
  "title": "Episode Title",
  "is_public": true,
  "visibility_status": "Public",
  "updated_at": "2025-11-09T10:30:00Z"
}
```

**Response Schema** (Pydantic):
```python
class EpisodeVisibilityResponse(BaseModel):
    episode_id: int
    title: str
    is_public: bool
    visibility_status: str  # "Public" or "Private"
    updated_at: datetime
```

**Error Responses**:

**404 Not Found** (episode doesn't exist):
```json
{
  "detail": "Episode not found",
  "type": "not_found"
}
```

**403 Forbidden** (not episode owner):
```json
{
  "detail": "You do not have permission to modify this episode",
  "type": "permission_denied"
}
```

**403 Forbidden** (free user trying to make public):
```json
{
  "detail": "Upgrading to Pro tier is required to publish episodes publicly",
  "type": "subscription_tier_required",
  "required_tier": "pro",
  "current_tier": "free",
  "upgrade_url": "/billing/upgrade"
}
```

**400 Bad Request** (invalid request):
```json
{
  "detail": "Invalid request",
  "type": "validation_error"
}
```

---

### 2.2 Modified Endpoints

#### GET /api/v1/episodes

**Purpose**: List episodes with visibility filtering

**Change**: Add optional `visibility` query parameter

**Request**:
```http
GET /api/v1/episodes?visibility=public
GET /api/v1/episodes?visibility=private
GET /api/v1/episodes  # All episodes (user's own)
```

**Query Parameters**:
```python
class EpisodeListParams(BaseModel):
    visibility: Optional[Literal["public", "private"]] = None
    podcast_id: Optional[int] = None
    page: int = 1
    page_size: int = 20
```

**Behavior**:
- If `visibility=public`: Return only public episodes
- If `visibility=private`: Return only private episodes
- If no filter: Return all episodes (user's own + public episodes from others)

---

#### GET /api/v1/community/episodes

**Purpose**: Community library (discover public episodes)

**Change**: MUST filter to only public episodes

**Request**:
```http
GET /api/v1/community/episodes?page=1&page_size=20
```

**Query Filter** (enforced):
```python
# Automatically filter to public episodes only
episodes = db.query(Episode).filter(
    Episode.is_public == True
).all()
```

**Behavior**:
- Always returns only public episodes (no override)
- No authentication required (public library)
- Supports pagination

---

#### GET /api/v1/episodes/{id}

**Purpose**: Get single episode details

**Change**: Enforce ownership check for private episodes

**Authorization Logic**:
```python
if episode.is_public:
    # Anyone can view
    return episode
else:
    # Only owner can view
    if current_user.user_id != episode.podcast.user_id:
        raise HTTPException(403, "Episode is private")
    return episode
```

**Error Response** (403 Forbidden for private episode):
```json
{
  "detail": "This episode is private and only visible to the owner",
  "type": "private_episode"
}
```

---

#### GET /api/v1/podcasts/{podcast_id}/episodes

**Purpose**: List episodes for a specific podcast

**Change**: Apply visibility filtering based on ownership

**Authorization Logic**:
```python
if current_user.user_id == podcast.user_id:
    # Owner sees all episodes (public + private)
    return all_episodes
else:
    # Others only see public episodes
    return public_episodes
```

---

## 3. Service Layer

### 3.1 New Service: EpisodeVisibilityService

**File**: `backend/app/services/episode_visibility_service.py`

**Purpose**: Encapsulate business logic for episode visibility management

**Methods**:

```python
class EpisodeVisibilityService:
    """Service for managing episode visibility"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def toggle_episode_visibility(
        self,
        episode_id: int,
        user: User,
        is_public: bool
    ) -> Episode:
        """
        Toggle episode visibility with permission checks

        Args:
            episode_id: Episode to update
            user: Current authenticated user
            is_public: Desired visibility state

        Returns:
            Updated episode

        Raises:
            HTTPException(404): Episode not found
            HTTPException(403): Permission denied
            HTTPException(403): Subscription tier required
        """

    async def can_make_episode_public(self, user: User) -> bool:
        """Check if user can make episodes public (Pro tier)"""

    async def get_episode_with_ownership_check(
        self,
        episode_id: int,
        user: Optional[User]
    ) -> Episode:
        """
        Get episode with privacy check

        Returns episode if:
        - Episode is public, OR
        - User owns the podcast

        Raises:
            HTTPException(404): Episode not found
            HTTPException(403): Episode is private and user is not owner
        """

    async def get_public_episodes(
        self,
        page: int = 1,
        page_size: int = 20
    ) -> List[Episode]:
        """Get all public episodes for community library"""

    async def get_user_episodes_by_visibility(
        self,
        user: User,
        visibility: Optional[Literal["public", "private"]] = None,
        page: int = 1,
        page_size: int = 20
    ) -> List[Episode]:
        """Get user's own episodes filtered by visibility"""
```

**Business Logic**:

1. **Toggle Visibility**:
   - Verify episode exists
   - Verify user owns podcast containing episode
   - If making public: Verify user is Pro tier
   - If making private: Allow (no tier restriction)
   - Update episode.is_public
   - Log visibility change
   - Return updated episode

2. **Permission Checks**:
   - Pro tier check: `user.is_pro` (uses model property from Part 1)
   - Ownership check: `episode.podcast.user_id == user.user_id`

3. **Query Filtering**:
   - Public episodes: `WHERE is_public = true`
   - User's episodes: `WHERE podcast.user_id = current_user.id`
   - Privacy filter: Combine ownership + visibility

---

## 4. Schemas

### 4.1 New Schemas

**File**: `backend/app/schemas/episode_visibility.py`

```python
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Literal

class EpisodeVisibilityRequest(BaseModel):
    """Request to change episode visibility"""
    is_public: bool = Field(..., description="Whether episode should be public")

    model_config = {
        "json_schema_extra": {
            "example": {
                "is_public": True
            }
        }
    }

class EpisodeVisibilityResponse(BaseModel):
    """Response after changing visibility"""
    episode_id: int
    title: str
    is_public: bool
    visibility_status: str  # "Public" or "Private"
    updated_at: datetime

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "episode_id": 123,
                "title": "Episode Title",
                "is_public": True,
                "visibility_status": "Public",
                "updated_at": "2025-11-09T10:30:00Z"
            }
        }
    }

class SubscriptionTierError(BaseModel):
    """Error response for subscription tier requirement"""
    detail: str
    type: str = "subscription_tier_required"
    required_tier: str
    current_tier: str
    upgrade_url: str

    model_config = {
        "json_schema_extra": {
            "example": {
                "detail": "Upgrading to Pro tier is required to publish episodes publicly",
                "type": "subscription_tier_required",
                "required_tier": "pro",
                "current_tier": "free",
                "upgrade_url": "/billing/upgrade"
            }
        }
    }
```

---

## 5. API Implementation

### 5.1 Router: Episode Visibility

**File**: `backend/app/api/v1/episode_visibility.py`

```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.episode_visibility import (
    EpisodeVisibilityRequest,
    EpisodeVisibilityResponse,
    SubscriptionTierError
)
from app.services.episode_visibility_service import EpisodeVisibilityService
import structlog

router = APIRouter(prefix="/episodes", tags=["episodes"])
logger = structlog.get_logger()

@router.patch(
    "/{episode_id}/visibility",
    response_model=EpisodeVisibilityResponse,
    responses={
        200: {"description": "Visibility updated successfully"},
        403: {
            "model": SubscriptionTierError,
            "description": "Subscription tier required or permission denied"
        },
        404: {"description": "Episode not found"}
    }
)
async def toggle_episode_visibility(
    episode_id: int,
    request: EpisodeVisibilityRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Toggle episode visibility (public/private)

    - **Pro tier required** to make episodes public
    - **Free tier** can make episodes private
    - **Must own podcast** containing the episode
    """
    service = EpisodeVisibilityService(db)

    # Toggle visibility with permission checks
    episode = await service.toggle_episode_visibility(
        episode_id=episode_id,
        user=current_user,
        is_public=request.is_public
    )

    # Log visibility change
    logger.info(
        "episode_visibility_changed",
        episode_id=episode_id,
        user_id=current_user.user_id,
        is_public=episode.is_public,
        user_tier=current_user.subscription_tier
    )

    return EpisodeVisibilityResponse(
        episode_id=episode.episode_id,
        title=episode.title,
        is_public=episode.is_public,
        visibility_status=episode.visibility_status,
        updated_at=episode.updated_at
    )
```

---

### 5.2 Update Existing Routers

#### Update: `backend/app/api/v1/episodes.py`

**Change GET /episodes**:
```python
@router.get("/", response_model=List[EpisodeResponse])
async def list_episodes(
    visibility: Optional[Literal["public", "private"]] = None,
    podcast_id: Optional[int] = None,
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List episodes with visibility filtering"""
    service = EpisodeVisibilityService(db)

    episodes = await service.get_user_episodes_by_visibility(
        user=current_user,
        visibility=visibility,
        page=page,
        page_size=page_size
    )

    return episodes
```

**Change GET /episodes/{id}**:
```python
@router.get("/{episode_id}", response_model=EpisodeResponse)
async def get_episode(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)  # Optional auth
):
    """Get episode details with privacy check"""
    service = EpisodeVisibilityService(db)

    episode = await service.get_episode_with_ownership_check(
        episode_id=episode_id,
        user=current_user
    )

    return episode
```

#### Update: `backend/app/api/v1/community.py`

**Change GET /community/episodes**:
```python
@router.get("/episodes", response_model=List[EpisodeResponse])
async def get_community_episodes(
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db)
):
    """Get public episodes for community library (no auth required)"""
    service = EpisodeVisibilityService(db)

    episodes = await service.get_public_episodes(
        page=page,
        page_size=page_size
    )

    return episodes
```

---

## 6. Test Requirements

### 6.1 Test Coverage Target

**Target**: 85%+ test coverage for all new service and API code.

### 6.2 Unit Tests (Service Layer)

**File**: `backend/tests/unit/services/test_episode_visibility_service.py`

**Test Cases** (30+ tests):

#### Toggle Visibility Tests (12 tests):
1. `test_pro_user_can_make_episode_public`
2. `test_pro_user_can_make_episode_private`
3. `test_free_user_blocked_from_making_episode_public`
4. `test_free_user_can_make_episode_private`
5. `test_non_owner_cannot_change_visibility`
6. `test_toggle_visibility_returns_updated_episode`
7. `test_toggle_visibility_episode_not_found_raises_404`
8. `test_toggle_visibility_updates_updated_at_timestamp`
9. `test_enterprise_user_can_make_episode_public`
10. `test_visibility_change_idempotent` (setting same value twice works)
11. `test_toggle_visibility_logs_change`
12. `test_toggle_visibility_commits_transaction`

#### Permission Check Tests (6 tests):
13. `test_can_make_episode_public_returns_true_for_pro_user`
14. `test_can_make_episode_public_returns_false_for_free_user`
15. `test_can_make_episode_public_returns_true_for_enterprise_user`
16. `test_ownership_check_passes_for_owner`
17. `test_ownership_check_fails_for_non_owner`
18. `test_ownership_check_fails_when_episode_not_found`

#### Query Filtering Tests (12 tests):
19. `test_get_public_episodes_returns_only_public`
20. `test_get_public_episodes_excludes_private`
21. `test_get_public_episodes_pagination_works`
22. `test_get_user_episodes_returns_all_when_no_filter`
23. `test_get_user_episodes_filters_by_visibility_public`
24. `test_get_user_episodes_filters_by_visibility_private`
25. `test_get_user_episodes_pagination_works`
26. `test_get_episode_with_ownership_check_public_episode_no_auth`
27. `test_get_episode_with_ownership_check_public_episode_authenticated`
28. `test_get_episode_with_ownership_check_private_episode_owner_can_view`
29. `test_get_episode_with_ownership_check_private_episode_non_owner_blocked`
30. `test_get_episode_with_ownership_check_private_episode_no_auth_blocked`

### 6.3 Integration Tests (API Layer)

**File**: `backend/tests/integration/test_episode_visibility_api.py`

**Test Cases** (25+ tests):

#### Endpoint: PATCH /episodes/{id}/visibility (15 tests):
1. `test_pro_user_can_toggle_visibility_to_public`
2. `test_pro_user_can_toggle_visibility_to_private`
3. `test_free_user_gets_403_when_trying_to_make_public`
4. `test_free_user_can_make_episode_private`
5. `test_non_owner_gets_403`
6. `test_unauthenticated_gets_401`
7. `test_invalid_episode_id_gets_404`
8. `test_response_schema_correct`
9. `test_visibility_status_field_returns_public_or_private`
10. `test_updated_at_timestamp_updated`
11. `test_error_response_includes_upgrade_url`
12. `test_error_response_includes_current_tier`
13. `test_idempotent_toggle_works`
14. `test_rate_limiting_applies` (if rate limiting enabled)
15. `test_audit_log_created` (if audit logging enabled)

#### Endpoint: GET /episodes (5 tests):
16. `test_list_episodes_visibility_filter_public`
17. `test_list_episodes_visibility_filter_private`
18. `test_list_episodes_no_filter_returns_all`
19. `test_list_episodes_requires_authentication`
20. `test_list_episodes_pagination_works`

#### Endpoint: GET /community/episodes (3 tests):
21. `test_community_episodes_only_returns_public`
22. `test_community_episodes_no_authentication_required`
23. `test_community_episodes_pagination_works`

#### Endpoint: GET /episodes/{id} (2 tests):
24. `test_get_episode_private_episode_owner_can_view`
25. `test_get_episode_private_episode_non_owner_gets_403`

---

## 7. Security Considerations

### 7.1 Authorization Checks

**Implemented Checks**:
1. **Authentication**: All write operations require valid JWT token
2. **Ownership**: User must own podcast to change episode visibility
3. **Subscription Tier**: Pro tier required to make episodes public
4. **Privacy**: Private episodes only visible to owner

**Permission Matrix**:

| User Type | Make Public | Make Private | View Own Private | View Others' Private |
|-----------|-------------|--------------|------------------|---------------------|
| Free User | ❌ Blocked  | ✅ Allowed   | ✅ Allowed       | ❌ Blocked          |
| Pro User  | ✅ Allowed  | ✅ Allowed   | ✅ Allowed       | ❌ Blocked          |
| Enterprise| ✅ Allowed  | ✅ Allowed   | ✅ Allowed       | ❌ Blocked          |
| Non-Owner | ❌ Blocked  | ❌ Blocked   | ❌ Blocked       | ❌ Blocked          |

### 7.2 Input Validation

**Pydantic Validation**:
- `is_public`: Must be boolean (true/false)
- `episode_id`: Must be positive integer
- `page`, `page_size`: Must be positive integers

**SQL Injection Prevention**:
- All queries use parameterized statements (SQLAlchemy ORM)
- No raw SQL with user input

### 7.3 Error Message Security

**Safe Error Messages**:
```json
// Good: Doesn't leak sensitive info
{
  "detail": "Episode not found",
  "type": "not_found"
}

// Bad: Leaks existence info
{
  "detail": "Episode exists but you don't have permission"
}
```

**Implementation**:
- Use generic "not found" for non-existent OR unauthorized resources
- Don't expose internal IDs or user emails in errors
- Log detailed errors server-side only

---

## 8. Performance Considerations

### 8.1 Query Optimization

**Indexes Used** (from Part 1):
- `idx_episodes_is_public` on `episodes(is_public)`
- `idx_users_subscription_tier` on `users(subscription_tier)`

**Query Performance**:

```sql
-- Community library query (uses index)
SELECT * FROM episodes
WHERE is_public = true
ORDER BY published_date DESC
LIMIT 20 OFFSET 0;

-- Estimated cost: Index scan (fast)
```

**N+1 Query Prevention**:
```python
# Eager load podcast relationship
episodes = await db.execute(
    select(Episode)
    .options(joinedload(Episode.podcast))
    .where(Episode.is_public == True)
)
```

### 8.2 Caching Strategy (Future)

**Cacheable**:
- Community library episodes (cache for 5 minutes)
- Public episode count
- User's subscription tier (cache for session duration)

**Not Cacheable**:
- Private episodes (personalized per user)
- Recent visibility changes

---

## 9. Observability

### 9.1 Structured Logging

**Log Events**:
```python
# Visibility change
logger.info(
    "episode_visibility_changed",
    episode_id=episode_id,
    user_id=user_id,
    is_public=is_public,
    user_tier=user.subscription_tier
)

# Permission denied
logger.warning(
    "episode_visibility_permission_denied",
    episode_id=episode_id,
    user_id=user_id,
    reason="subscription_tier_required",
    required_tier="pro",
    current_tier=user.subscription_tier
)
```

### 9.2 Metrics (Prometheus)

**Metrics to Track**:
```python
# Episode visibility distribution
episode_visibility_total = Counter(
    "episode_visibility_total",
    "Total episodes by visibility",
    ["visibility"]
)

# Visibility toggle requests
visibility_toggle_requests_total = Counter(
    "visibility_toggle_requests_total",
    "Visibility toggle requests",
    ["result", "user_tier"]
)

# Permission denials
visibility_permission_denials_total = Counter(
    "visibility_permission_denials_total",
    "Visibility permission denials",
    ["reason"]
)
```

---

## 10. Documentation Updates

### 10.1 Update `docs/api-design.md`

**Add New Section**: Episode Visibility Management

```markdown
## Episode Visibility Management

### PATCH /api/v1/episodes/{id}/visibility

Toggle episode visibility (public/private).

**Authentication**: Required
**Authorization**: Pro tier required to make public

**Request**:
```json
{
  "is_public": true
}
```

**Response (200)**:
```json
{
  "episode_id": 123,
  "title": "Episode Title",
  "is_public": true,
  "visibility_status": "Public",
  "updated_at": "2025-11-09T10:30:00Z"
}
```

**Errors**:
- 401: Unauthorized
- 403: Permission denied or subscription tier required
- 404: Episode not found
```

**Update Existing Section**: Episode List

```markdown
### GET /api/v1/episodes

**Query Parameters**:
- `visibility`: Filter by visibility (public/private)
- `podcast_id`: Filter by podcast
- `page`: Page number (default: 1)
- `page_size`: Items per page (default: 20)
```

---

## 11. Implementation Plan

### Phase 1: Service Layer (3 hours)

**Tasks**:
1. Create EpisodeVisibilityService
2. Implement toggle_episode_visibility method
3. Implement permission checks
4. Implement query filtering methods
5. Write unit tests (30+ tests)
6. Achieve 85%+ coverage

**Deliverables**:
- `backend/app/services/episode_visibility_service.py`
- `backend/tests/unit/services/test_episode_visibility_service.py`

### Phase 2: API Endpoints (2 hours)

**Tasks**:
1. Create visibility toggle endpoint
2. Update episode list endpoint
3. Update community episodes endpoint
4. Update get episode endpoint
5. Add error handling

**Deliverables**:
- `backend/app/api/v1/episode_visibility.py`
- Updated `backend/app/api/v1/episodes.py`
- Updated `backend/app/api/v1/community.py`

### Phase 3: Schemas & Validation (1 hour)

**Tasks**:
1. Create request/response schemas
2. Add validation rules
3. Add examples for documentation

**Deliverables**:
- `backend/app/schemas/episode_visibility.py`

### Phase 4: Integration Tests (2 hours)

**Tasks**:
1. Write API integration tests (25+ tests)
2. Test permission checks
3. Test error cases
4. Test query filtering
5. All tests passing

**Deliverables**:
- `backend/tests/integration/test_episode_visibility_api.py`

### Phase 5: Documentation (30 minutes)

**Tasks**:
1. Update `docs/api-design.md`
2. Create implementation report
3. Document any issues

**Deliverables**:
- Updated `docs/api-design.md`
- Implementation report

---

## 12. Acceptance Criteria

### 12.1 Functional Acceptance

- [ ] PATCH /api/v1/episodes/{id}/visibility endpoint works
- [ ] Pro users can make episodes public
- [ ] Free users blocked from making episodes public (clear error)
- [ ] Free users can make episodes private
- [ ] Non-owners cannot change visibility
- [ ] GET /api/v1/community/episodes only returns public episodes
- [ ] GET /api/v1/episodes/{id} enforces privacy for private episodes
- [ ] Visibility filtering works on episode list

### 12.2 Technical Acceptance

- [ ] Test coverage ≥ 85%
- [ ] All tests passing (100% pass rate)
- [ ] No linting errors (ruff)
- [ ] No type errors (mypy)
- [ ] Service layer implements business logic
- [ ] Permission checks implemented
- [ ] Structured logging implemented
- [ ] docs/api-design.md updated

### 12.3 Security Acceptance

- [ ] Authentication required on all write operations
- [ ] Ownership checks implemented
- [ ] Pro tier gating implemented
- [ ] Privacy checks implemented
- [ ] No SQL injection vulnerabilities
- [ ] Error messages don't leak sensitive info

---

## 13. Definition of Done

**F025-Part2 is considered DONE when**:

✅ **Service Layer**:
- EpisodeVisibilityService implemented
- All methods implemented (no placeholders)
- Business logic correct
- Unit tests passing (30+ tests)

✅ **API Endpoints**:
- Visibility toggle endpoint implemented
- Existing endpoints updated
- Request/response schemas defined
- Error handling implemented
- Integration tests passing (25+ tests)

✅ **Tests**:
- Unit tests written (30+ tests)
- Integration tests written (25+ tests)
- All tests passing (100% pass rate)
- Test coverage ≥ 85%

✅ **Documentation**:
- docs/api-design.md updated
- API examples provided
- Implementation report written

✅ **Code Review**:
- Code review report generated
- Review PASSED (zero CRITICAL, zero HIGH)

---

## 14. Rollback Plan

### 14.1 Rollback Triggers

- Critical security vulnerability discovered
- Performance degradation
- Tests failing in production
- Breaking changes to existing API

### 14.2 Rollback Procedure

**Quick Rollback** (Feature Flag):
```python
# Disable visibility toggle endpoint
FEATURE_EPISODE_VISIBILITY_TOGGLE = False

if not FEATURE_EPISODE_VISIBILITY_TOGGLE:
    raise HTTPException(503, "Feature temporarily disabled")
```

**Full Rollback** (Git):
```bash
# Revert commits
git revert <commit-hash>
git push
```

**Partial Rollback**:
- Disable new endpoint only
- Keep database schema (Part 1)
- Re-enable when issues fixed

---

## 15. References

- **Part 1 Design**: `docs/design/F025-Part1-Database-Schema-Models.md`
- **FastAPI Permissions**: https://fastapi.tiangolo.com/tutorial/dependencies/
- **Pydantic Validation**: https://docs.pydantic.dev/latest/
- **Structlog**: https://www.structlog.org/
- **docs/api-design.md**: API design standards
- **docs/architecture.md**: Service layer patterns

---

**Document End**
