# Implementation Prompt: Podcast Management API (DD-11)

**For AI Developer**

You are tasked with implementing the **Podcast Management API** as specified in `docs/design/DD-11-Podcast-Management-API.md`.

---

## Your Assignment

Implement a complete, production-ready podcast management system that:

1. Supports **multi-tenant podcasts** with user ownership
2. Implements **collaboration** with role hierarchy (owner > editor > viewer)
3. Manages **caster assignments** (eligible hosts and guests)
4. Validates **language codes** (ISO 639-1)
5. Enforces **duration limits** (5-120 minutes)
6. Tracks **podcast statistics** (episode count, last episode date, total duration)
7. Provides **REST API** for CRUD operations

**Time Estimate**: 18 hours

---

## Required Reading (IN ORDER)

You MUST read these documents before starting implementation:

1. **`docs/prompts/QUICK-START.md`** - TDD methodology, quality standards, workflow
2. **`CLAUDE.md`** - Project philosophy, AI-first development, quality gates
3. **`docs/db_datamodel.md`** - Database schema (lines 23-47 for `podcasts`, lines 922-932 for `user_podcasts`)
4. **`docs/design/DD-11-Podcast-Management-API.md`** - Complete design specification (THIS IS YOUR BLUEPRINT)

**IMPORTANT**: The design document contains all the details you need. Read it thoroughly.

---

## Phase 1: Dependencies (30 minutes)

### Verify Database Schema

```bash
# Confirm podcasts table exists
psql -d podforger -c "\d podcasts"

# Confirm user_podcasts junction table exists
psql -d podforger -c "\d user_podcasts"
```

**Expected Output**: Should show tables with fields:

**podcasts**:
- `podcast_id`, `title`, `description`, `language_code`
- `target_duration_minutes`, `topic_focus`
- `eligible_host_casters`, `eligible_guest_casters` (INTEGER[])
- `is_active`, `created_date`

**user_podcasts**:
- `id`, `user_id`, `podcast_id`, `role`, `created_at`
- CHECK constraint: `role IN ('owner', 'editor', 'viewer')`
- UNIQUE constraint: `(user_id, podcast_id)`

**No migrations needed** - schema already exists.

---

## Phase 2: TDD - Write Tests FIRST (5 hours)

**CRITICAL**: Write ALL 29 tests BEFORE implementing any services or endpoints.

### Unit Tests: PodcastService (15 tests)

**File**: `tests/unit/test_podcast_service.py`

**Test List**:
1. `test_create_podcast_valid` - Create podcast with valid data
2. `test_create_podcast_invalid_language` - Reject invalid language code
3. `test_create_podcast_invalid_duration` - Reject duration outside 5-120 minutes
4. `test_create_podcast_creates_ownership` - Verify owner entry in user_podcasts
5. `test_update_podcast` - Update podcast metadata
6. `test_update_podcast_casters` - Update caster assignments
7. `test_list_podcasts_for_user` - List user's podcasts (all roles)
8. `test_list_podcasts_by_role` - Filter podcasts by user role
9. `test_get_podcast_detail` - Get podcast with statistics
10. `test_add_collaborator_as_owner` - Owner can add collaborators
11. `test_add_collaborator_as_editor_fails` - Editor cannot add collaborators
12. `test_remove_collaborator` - Owner can remove collaborators
13. `test_update_collaborator_role` - Owner can change collaborator roles
14. `test_check_user_access` - Verify role hierarchy (owner > editor > viewer)
15. `test_deactivate_podcast` - Soft delete podcast

**Run tests** (they should FAIL):
```bash
pytest tests/unit/test_podcast_service.py -v
```

### Unit Tests: Ownership Validation (8 tests)

**File**: `tests/unit/test_podcast_ownership.py`

**Test List**:
1. `test_owner_has_all_permissions` - Owner can perform all operations
2. `test_editor_has_edit_permissions` - Editor can edit but not manage users
3. `test_viewer_has_read_only_permissions` - Viewer can only read
4. `test_role_hierarchy_enforcement` - Verify owner > editor > viewer
5. `test_non_owner_cannot_access` - Deny access to non-collaborators
6. `test_cannot_remove_last_owner` - Prevent removing last podcast owner
7. `test_owner_can_transfer_ownership` - Owner can transfer to another user
8. `test_delete_user_cascades_ownership` - Deleting user removes ownership

**Run tests** (they should FAIL):
```bash
pytest tests/unit/test_podcast_ownership.py -v
```

### Integration Tests: API Endpoints (6 tests)

**File**: `tests/integration/test_podcast_api.py`

**Test List**:
1. `test_create_podcast_endpoint` - POST /api/v1/podcasts
2. `test_list_podcasts_endpoint` - GET /api/v1/podcasts
3. `test_get_podcast_detail_endpoint` - GET /api/v1/podcasts/{id}
4. `test_update_podcast_endpoint` - PUT /api/v1/podcasts/{id}
5. `test_delete_podcast_endpoint` - DELETE /api/v1/podcasts/{id}
6. `test_manage_collaborators_endpoint` - POST /api/v1/podcasts/{id}/collaborators

**Run tests** (they should FAIL):
```bash
pytest tests/integration/test_podcast_api.py -v
```

### Expected Test Status After Phase 2

```
Total: 29 failed, 0 passed
```

**This is CORRECT**. You've written tests that describe the desired behavior.

---

## Phase 3: Implement PodcastService (5 hours)

**File**: `backend/services/podcast_service.py`

### Implementation Checklist

- [ ] Class: `PodcastService`
- [ ] Method: `create_podcast()` - Create podcast with ownership
- [ ] Method: `update_podcast()` - Update podcast metadata
- [ ] Method: `get_podcast()` - Get podcast by ID
- [ ] Method: `list_podcasts()` - List user's podcasts with filtering
- [ ] Method: `get_podcast_statistics()` - Calculate episode stats
- [ ] Method: `add_collaborator()` - Add user to podcast
- [ ] Method: `remove_collaborator()` - Remove user from podcast
- [ ] Method: `update_collaborator_role()` - Change user role
- [ ] Method: `check_user_access()` - Verify user has required role
- [ ] Method: `deactivate_podcast()` - Soft delete podcast
- [ ] Method: `_validate_casters()` - Verify caster IDs exist
- [ ] Validation: Language code (ISO 639-1: en, es, fr, de, pt, it, nl, pl)
- [ ] Validation: Duration (5-120 minutes)
- [ ] Validation: Role hierarchy (owner > editor > viewer)
- [ ] Logging: All operations with structlog
- [ ] Type hints: All functions have type annotations
- [ ] Docstrings: All public methods documented

### Key Implementation Examples from Design Document

**Language Validation**:
```python
VALID_LANGUAGE_CODES = {"en", "es", "fr", "de", "pt", "it", "nl", "pl"}
if language_code not in VALID_LANGUAGE_CODES:
    raise ValueError(f"Invalid language code: {language_code}")
```

**Duration Validation**:
```python
MIN_DURATION = 5
MAX_DURATION = 120
if not (MIN_DURATION <= target_duration_minutes <= MAX_DURATION):
    raise ValueError(f"Duration must be between {MIN_DURATION} and {MAX_DURATION} minutes")
```

**Role Hierarchy Check**:
```python
role_hierarchy = {"owner": 3, "editor": 2, "viewer": 1}
user_level = role_hierarchy.get(user_podcast.role, 0)
required_level = role_hierarchy.get(required_role, 0)
return user_level >= required_level
```

**Create Podcast with Ownership**:
```python
async def create_podcast(
    self,
    user_id: int,
    title: str,
    description: Optional[str] = None,
    language_code: str = "en",
    target_duration_minutes: int = 15,
    eligible_host_casters: Optional[List[int]] = None,
    eligible_guest_casters: Optional[List[int]] = None
) -> Podcast:
    # Validate caster IDs exist
    if eligible_host_casters:
        await self._validate_casters(eligible_host_casters, "host")

    # Create podcast
    podcast = Podcast(
        title=title,
        language_code=language_code,
        target_duration_minutes=target_duration_minutes,
        eligible_host_casters=eligible_host_casters or [],
        eligible_guest_casters=eligible_guest_casters or [],
        is_active=True
    )
    self.session.add(podcast)
    await self.session.flush()

    # Create ownership entry
    user_podcast = UserPodcast(
        user_id=user_id,
        podcast_id=podcast.podcast_id,
        role="owner"
    )
    self.session.add(user_podcast)
    await self.session.commit()
    return podcast
```

### Run Unit Tests (should PASS now)

```bash
pytest tests/unit/test_podcast_service.py -v
pytest tests/unit/test_podcast_ownership.py -v
```

**Expected Output**:
```
Total: 23 passed, 0 failed  # 15 service tests + 8 ownership tests
```

---

## Phase 4: Implement Pydantic Models (1 hour)

**File**: `backend/schemas/podcast.py`

### Models to Implement

- [ ] `PodcastCreate` - Request model for creating podcasts
- [ ] `PodcastUpdate` - Request model for updating podcasts
- [ ] `PodcastResponse` - Response model for single podcast
- [ ] `PodcastListResponse` - Response model for podcast list
- [ ] `CollaboratorAdd` - Request model for adding collaborators
- [ ] `CollaboratorUpdate` - Request model for updating collaborator roles
- [ ] Field validation with Pydantic

### Example from Design Document

```python
class PodcastCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None)
    language_code: str = Field("en", pattern="^[a-z]{2}$")
    target_duration_minutes: int = Field(15, ge=5, le=120)
    topic_focus: Optional[str] = Field(None)
    eligible_host_casters: Optional[List[int]] = Field(None)
    eligible_guest_casters: Optional[List[int]] = Field(None)

class PodcastResponse(BaseModel):
    podcast_id: int
    title: str
    description: Optional[str]
    language_code: str
    target_duration_minutes: int
    topic_focus: Optional[str]
    eligible_host_casters: List[int]
    eligible_guest_casters: List[int]
    is_active: bool
    created_date: datetime
    # Statistics (from service)
    episode_count: Optional[int] = None
    last_episode_date: Optional[datetime] = None
    total_duration_seconds: Optional[int] = None
```

---

## Phase 5: Implement API Endpoints (3 hours)

**File**: `backend/api/routes/podcasts.py`

### Endpoints to Implement

- [ ] `POST /api/v1/podcasts` - Create podcast
- [ ] `GET /api/v1/podcasts` - List user's podcasts
- [ ] `GET /api/v1/podcasts/{podcast_id}` - Get podcast detail
- [ ] `PUT /api/v1/podcasts/{podcast_id}` - Update podcast
- [ ] `DELETE /api/v1/podcasts/{podcast_id}` - Delete podcast (soft delete)
- [ ] `POST /api/v1/podcasts/{podcast_id}/collaborators` - Add collaborator
- [ ] `DELETE /api/v1/podcasts/{podcast_id}/collaborators/{user_id}` - Remove collaborator
- [ ] `PUT /api/v1/podcasts/{podcast_id}/collaborators/{user_id}` - Update collaborator role

### Security Requirements

**All endpoints require**:
- JWT authentication
- Appropriate role for operation

**Role Requirements**:
- Create podcast: authenticated user (becomes owner)
- List podcasts: authenticated user (shows their podcasts)
- View podcast: viewer, editor, or owner
- Update podcast: editor or owner
- Delete podcast: owner only
- Manage collaborators: owner only

**Role Check Example**:
```python
@router.put("/api/v1/podcasts/{podcast_id}")
async def update_podcast(
    podcast_id: int,
    podcast_data: PodcastUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session)
):
    service = PodcastService(session)

    # Check user has editor or owner role
    has_access = await service.check_user_access(
        user_id=current_user.user_id,
        podcast_id=podcast_id,
        required_role="editor"
    )

    if not has_access:
        raise HTTPException(status_code=403, detail="Editor or owner access required")

    # Update podcast
    podcast = await service.update_podcast(podcast_id, **podcast_data.dict(exclude_unset=True))
    return podcast
```

### Run Integration Tests (should PASS now)

```bash
pytest tests/integration/test_podcast_api.py -v
```

**Expected Output**:
```
Total: 6 passed, 0 failed
```

---

## Phase 6: Observability (1 hour)

### Metrics to Implement

**File**: `backend/metrics/podcast_metrics.py`

```python
from prometheus_client import Counter, Gauge, Histogram

# Podcast operations
podcast_operations_total = Counter(
    "podcast_operations_total",
    "Total podcast operations",
    ["operation", "status"]
)

# Total podcasts per user
total_podcasts_per_user = Gauge(
    "total_podcasts_per_user",
    "Total podcasts per user",
    ["user_id"]
)

# Podcast API requests
podcast_api_requests_total = Counter(
    "podcast_api_requests_total",
    "Total podcast API requests",
    ["endpoint", "method", "status_code"]
)

# Podcast API response time
podcast_api_response_time_seconds = Histogram(
    "podcast_api_response_time_seconds",
    "Podcast API response time in seconds",
    ["endpoint", "method"]
)
```

### Logging to Implement

**All operations must log**:
```python
logger.info(
    "podcast_created",
    podcast_id=podcast.podcast_id,
    title=podcast.title,
    language_code=podcast.language_code,
    owner_user_id=user_id
)

logger.info(
    "collaborator_added",
    podcast_id=podcast_id,
    new_user_id=collaborator_user_id,
    role=role,
    added_by_user_id=current_user.user_id
)
```

---

## Phase 7: Testing & Validation (1.5 hours)

### Run Full Test Suite

```bash
# All tests
pytest tests/ -v --cov=backend --cov-report=term-missing

# Expected output:
# Total: 29 passed, 0 failed
# Coverage: 80%+ for backend/services/podcast_service.py
# Coverage: 80%+ for backend/api/routes/podcasts.py
```

### Verify Coverage

```bash
pytest tests/ --cov=backend --cov-report=html
# Open htmlcov/index.html
# Verify 80%+ coverage for:
#   - backend/services/podcast_service.py
#   - backend/api/routes/podcasts.py
#   - backend/schemas/podcast.py
```

### Manual Testing

```bash
# Start development server
uvicorn backend.main:app --reload

# Obtain JWT token for user

# Create podcast
curl -X POST http://localhost:8000/api/v1/podcasts \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Tech News Podcast",
    "description": "Latest technology news",
    "language_code": "en",
    "target_duration_minutes": 15,
    "topic_focus": "Technology and AI",
    "eligible_host_casters": [1, 2],
    "eligible_guest_casters": [3, 4]
  }'

# Expected response: 201 Created with podcast details
```

---

## Phase 8: Code Review & Quality (30 minutes)

### Self-Review Checklist

**Code Quality**:
- [ ] All functions have type hints
- [ ] All public methods have docstrings
- [ ] No TODO comments
- [ ] No placeholder implementations
- [ ] Consistent naming (snake_case for Python)

**Testing**:
- [ ] 80%+ test coverage verified
- [ ] All 29 tests passing
- [ ] No skipped tests
- [ ] Edge cases covered (role hierarchy, invalid inputs)

**Security**:
- [ ] JWT authentication enforced
- [ ] Role-based access control enforced
- [ ] Cross-podcast access prevented
- [ ] SQL injection prevented (ORM only)

**Observability**:
- [ ] Prometheus metrics implemented
- [ ] Structured logging implemented
- [ ] All operations logged

### Run Linting

```bash
ruff check backend/
black --check backend/
mypy backend/
```

**Fix all issues before proceeding.**

---

## Success Criteria

You are DONE when ALL of the following are true:

**Functional**:
- ✅ 8 API endpoints implemented and working
- ✅ PodcastService with 11 methods implemented
- ✅ Multi-tenant ownership via user_podcasts
- ✅ Collaboration with role hierarchy (owner > editor > viewer)
- ✅ Caster assignment validation
- ✅ Language code validation (ISO 639-1)
- ✅ Duration validation (5-120 minutes)
- ✅ Podcast statistics calculation

**Testing**:
- ✅ 29 tests passing (15 service + 8 ownership + 6 integration)
- ✅ 80%+ test coverage verified
- ✅ No skipped tests
- ✅ Edge cases covered

**Security**:
- ✅ JWT authentication working
- ✅ Role-based access control working
- ✅ Cross-podcast access denied
- ✅ Owner permissions enforced

**Quality**:
- ✅ Type hints on all functions
- ✅ Docstrings on all public methods
- ✅ No TODO comments
- ✅ Linting passes (ruff, black, mypy)
- ✅ Structured logging implemented
- ✅ Prometheus metrics implemented

**Documentation**:
- ✅ API endpoints documented (OpenAPI auto-generated)
- ✅ Service methods documented (docstrings)

---

## Common Pitfalls to Avoid

1. **Don't skip TDD**: Write tests FIRST, then implementation
2. **Don't forget ownership**: Always create owner entry when creating podcast
3. **Don't allow role escalation**: Editors cannot add collaborators or change roles
4. **Don't allow last owner removal**: Must have at least one owner
5. **Don't use raw SQL**: Use SQLAlchemy ORM only
6. **Don't skip caster validation**: Verify caster IDs exist before assignment
7. **Don't mix language codes**: Use lowercase ISO 639-1 codes only
8. **Don't allow invalid durations**: Enforce 5-120 minute range

---

## Time Breakdown

| Phase | Description | Time |
|-------|-------------|------|
| 1 | Dependencies | 0.5h |
| 2 | TDD - Write Tests FIRST | 5h |
| 3 | Implement PodcastService | 5h |
| 4 | Implement Pydantic Models | 1h |
| 5 | Implement API Endpoints | 3h |
| 6 | Observability | 1h |
| 7 | Testing & Validation | 1.5h |
| 8 | Code Review & Quality | 0.5h |
| **Total** | | **18h** |

---

## References

- **Design Document**: `docs/design/DD-11-Podcast-Management-API.md` (complete specification)
- **Database Schema**: `docs/db_datamodel.md` (lines 23-47, 922-932)
- **TDD Methodology**: `CLAUDE.md` + `docs/prompts/QUICK-START.md`

---

**Remember**: Quality over speed. A well-tested, properly implemented feature is worth more than a rushed, broken one.

Good luck! 🚀
