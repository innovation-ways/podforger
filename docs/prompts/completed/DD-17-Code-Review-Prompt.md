# DD-17 Code Review Prompt: API Enhancements for Frontend Integration

## Role & Context

**Elite Code Review Agent** reviewing **API Enhancements for Frontend Integration** for PodForger. Ensure security (user-scoped authorization), completeness (15 endpoints), test coverage (80%+), and public sample podcast access without auth leakage.

## Required Reading

1. `docs/design/DD-17-Api-Enhancements.md` - Complete specification (1600 lines)
2. `docs/db_datamodel.md` - Database schema (casters_reference, podcasts.is_public)
3. `docs/prompts/DD-17-Implementation-Prompt.md` - Implementation guidance
4. `CLAUDE.md` - Quality standards and TDD requirements

## Review Checklist

### 1. Database Schema Changes (30 min)

**Migration File** (`database/migrations/versions/XXXX_add_casters_reference_and_is_public.py`):
- [ ] `casters_reference` table created with all columns (caster_ref_id, caster_name, caster_bio, role, default_voice_id, personality_traits, speaking_style, sample_audio_url, tags, is_active, created_at, updated_at)
- [ ] All constraints present (role CHECK, NOT NULL, unique constraints)
- [ ] `podcasts.is_public` column added (BOOLEAN NOT NULL DEFAULT false)
- [ ] Indexes created: idx_caster_ref_role, idx_caster_ref_active, idx_caster_ref_tags, idx_podcast_is_public, idx_podcast_user_public
- [ ] Sample data inserted (at least 5 casters_reference entries)
- [ ] Downgrade function implemented correctly

**Verification**:
```bash
# Apply migration
alembic upgrade head

# Verify table structure
psql -U podforger_user -d podforger_db -c "\d casters_reference"
psql -U podforger_user -d podforger_db -c "\d podcasts"

# Expected: Tables exist with correct structure
```

---

### 2. Public Sample Podcasts APIs (2 hours)

**PublicPodcastService** (`backend/app/services/public_podcast_service.py`):
- [ ] `get_sample_podcasts(limit: int, offset: int)` - Returns only is_public=true podcasts
- [ ] `get_sample_podcast_details(podcast_id: int)` - Returns only is_public=true podcast
- [ ] `get_sample_episode_details(episode_id: int)` - Verifies episode belongs to is_public=true podcast
- [ ] NEVER filters by user_id (public data only)
- [ ] Uses `logger.info()` for all operations

**Authorization**:
- [ ] NO authentication required for these endpoints
- [ ] NEVER returns user-owned podcasts (even if is_public=true)
- [ ] NEVER exposes user_id field in responses
- [ ] Only podcasts where user_id IS NULL and is_public=true

**Request/Response Schemas** (`backend/app/schemas/public_podcast.py`):
- [ ] PublicPodcastList: items, total_count, limit, offset
- [ ] PublicPodcastDetail: All podcast fields except user_id, casters with voice configs
- [ ] PublicEpisodeDetail: Episode data with segments (audio_url, duration, script)

**Error Handling**:
- [ ] Podcast not found → 404 NOT_FOUND
- [ ] Podcast not public → 404 NOT_FOUND (don't reveal existence)
- [ ] Episode not found → 404 NOT_FOUND
- [ ] Episode belongs to non-public podcast → 404 NOT_FOUND

**Tests** (20 tests):
- [ ] test_get_sample_podcasts_returns_only_public()
- [ ] test_get_sample_podcasts_excludes_user_owned()
- [ ] test_get_sample_podcasts_pagination()
- [ ] test_get_sample_podcast_details_public_success()
- [ ] test_get_sample_podcast_details_private_returns_404()
- [ ] test_get_sample_podcast_details_user_owned_returns_404()
- [ ] test_get_sample_podcast_details_includes_casters()
- [ ] test_get_sample_episode_details_public_success()
- [ ] test_get_sample_episode_details_non_public_podcast_returns_404()
- [ ] test_get_sample_episode_details_includes_segments()
- [ ] test_get_sample_episode_details_includes_audio_urls()
- [ ] test_get_sample_podcasts_empty_when_no_public_podcasts()
- [ ] test_get_sample_podcast_details_not_found()
- [ ] test_get_sample_episode_details_not_found()
- [ ] test_public_podcast_response_excludes_user_id()
- [ ] test_public_podcast_response_includes_caster_voice_config()
- [ ] test_pagination_limit_max_100()
- [ ] test_pagination_offset_handling()
- [ ] test_sample_podcasts_ordered_by_created_at_desc()
- [ ] test_episode_segments_ordered_by_sequence_number()

**Verification**:
```bash
pytest tests/unit/services/test_public_podcast_service.py -v
pytest tests/integration/test_public_podcast_api.py -v

# Expected: 20 tests passing
```

---

### 3. User Podcast Management APIs (3 hours)

**UserPodcastService** (`backend/app/services/user_podcast_service.py`):
- [ ] `get_user_podcasts(user_id: int, limit: int, offset: int)` - Filters by user_id
- [ ] `search_user_podcasts(user_id: int, query: str, filters: dict)` - Filters by user_id
- [ ] `create_podcast_with_schedule(user_id: int, data: dict)` - Sets user_id from JWT
- [ ] `get_future_episodes(user_id: int, podcast_id: int)` - Verifies ownership
- [ ] `add_manual_topic(user_id: int, podcast_id: int, topic_data: dict)` - Verifies ownership
- [ ] `delete_manual_topic(user_id: int, topic_id: int)` - Verifies ownership via podcast

**Authorization** (CRITICAL):
- [ ] JWT authentication required for ALL endpoints
- [ ] ALWAYS filters by user_id from JWT token (current_user.user_id)
- [ ] NEVER trusts user_id from request body
- [ ] Ownership verification: podcast.user_id == current_user.user_id
- [ ] Returns 403 FORBIDDEN if ownership check fails
- [ ] Returns 404 NOT_FOUND if resource doesn't exist

**Request/Response Schemas**:
- [ ] UserPodcastList: items, total_count, limit, offset
- [ ] PodcastWithSchedule: podcast fields + casters + generation_schedule
- [ ] FutureEpisode: scheduled_date, status, topics, segments_count
- [ ] ManualTopicRequest: title, description, priority, sources
- [ ] ManualTopicResponse: topic_id, title, description, created_at

**Error Handling**:
- [ ] Unauthenticated → 401 UNAUTHORIZED
- [ ] Not owner → 403 FORBIDDEN
- [ ] Podcast not found → 404 NOT_FOUND
- [ ] Topic not found → 404 NOT_FOUND
- [ ] Invalid schedule data → 422 UNPROCESSABLE_ENTITY
- [ ] Duplicate podcast title → 409 CONFLICT

**Tests** (30 tests):
- [ ] test_get_user_podcasts_returns_only_owned()
- [ ] test_get_user_podcasts_excludes_other_users()
- [ ] test_get_user_podcasts_pagination()
- [ ] test_search_user_podcasts_by_title()
- [ ] test_search_user_podcasts_by_topic()
- [ ] test_search_user_podcasts_by_language()
- [ ] test_search_user_podcasts_combined_filters()
- [ ] test_create_podcast_sets_user_id_from_jwt()
- [ ] test_create_podcast_with_casters()
- [ ] test_create_podcast_with_schedule()
- [ ] test_create_podcast_duplicate_title_returns_409()
- [ ] test_create_podcast_invalid_schedule_returns_422()
- [ ] test_get_future_episodes_owned_podcast()
- [ ] test_get_future_episodes_not_owned_returns_403()
- [ ] test_get_future_episodes_ordered_by_date()
- [ ] test_get_future_episodes_includes_topics()
- [ ] test_add_manual_topic_owned_podcast()
- [ ] test_add_manual_topic_not_owned_returns_403()
- [ ] test_add_manual_topic_creates_topic()
- [ ] test_add_manual_topic_sets_is_manual_true()
- [ ] test_delete_manual_topic_owned_podcast()
- [ ] test_delete_manual_topic_not_owned_returns_403()
- [ ] test_delete_manual_topic_soft_deletes()
- [ ] test_delete_manual_topic_not_found_returns_404()
- [ ] test_user_podcasts_includes_episode_count()
- [ ] test_user_podcasts_includes_latest_episode_date()
- [ ] test_search_podcasts_case_insensitive()
- [ ] test_search_podcasts_partial_match()
- [ ] test_unauthenticated_request_returns_401()
- [ ] test_pagination_limit_max_100()

**Verification**:
```bash
pytest tests/unit/services/test_user_podcast_service.py -v
pytest tests/integration/test_user_podcast_api.py -v
pytest tests/security/test_user_podcast_authorization.py -v

# Expected: 30 tests passing
```

---

### 4. Caster Management APIs (2 hours)

**CasterService** (`backend/app/services/caster_service.py`):
- [ ] `get_caster_reference_library(role: str, limit: int, offset: int)` - Reads from casters_reference
- [ ] `assign_caster_to_podcast(user_id: int, podcast_id: int, data: dict)` - Creates casters record with TTS params
- [ ] `update_caster_config(user_id: int, caster_id: int, data: dict)` - Updates voice_speed, voice_pitch
- [ ] Verifies podcast ownership before assignment
- [ ] Validates TTS parameters (voice_speed: 0.5-2.0, voice_pitch: 0.5-2.0)

**Database Operations**:
- [ ] Reads from casters_reference (global library)
- [ ] Creates podcast-specific casters records
- [ ] Updates only voice_speed and voice_pitch in casters table
- [ ] Maintains foreign keys: casters.caster_ref_id → casters_reference.caster_ref_id

**Authorization**:
- [ ] JWT authentication required for assign and update
- [ ] Ownership verification: podcast.user_id == current_user.user_id
- [ ] Returns 403 FORBIDDEN if not owner
- [ ] Caster reference library is public (no auth required)

**Request/Response Schemas**:
- [ ] CasterReferenceList: items, total_count, limit, offset
- [ ] CasterReference: All fields from casters_reference table
- [ ] AssignCasterRequest: caster_ref_id, podcast_id, voice_speed, voice_pitch
- [ ] UpdateCasterConfigRequest: voice_speed, voice_pitch
- [ ] CasterConfig: All fields including TTS params

**Error Handling**:
- [ ] Caster reference not found → 404 NOT_FOUND
- [ ] Podcast not found → 404 NOT_FOUND
- [ ] Not owner → 403 FORBIDDEN
- [ ] Caster already assigned → 409 CONFLICT
- [ ] Invalid TTS params → 422 UNPROCESSABLE_ENTITY (voice_speed/pitch out of range)

**Tests** (20 tests):
- [ ] test_get_caster_reference_library_all()
- [ ] test_get_caster_reference_library_filter_by_role_host()
- [ ] test_get_caster_reference_library_filter_by_role_guest()
- [ ] test_get_caster_reference_library_pagination()
- [ ] test_get_caster_reference_library_only_active()
- [ ] test_assign_caster_owned_podcast()
- [ ] test_assign_caster_not_owned_returns_403()
- [ ] test_assign_caster_creates_casters_record()
- [ ] test_assign_caster_sets_tts_params()
- [ ] test_assign_caster_already_assigned_returns_409()
- [ ] test_assign_caster_invalid_ref_id_returns_404()
- [ ] test_update_caster_config_owned_podcast()
- [ ] test_update_caster_config_not_owned_returns_403()
- [ ] test_update_caster_config_updates_voice_speed()
- [ ] test_update_caster_config_updates_voice_pitch()
- [ ] test_update_caster_config_both_params()
- [ ] test_update_caster_config_out_of_range_returns_422()
- [ ] test_caster_assignment_maintains_fk_constraint()
- [ ] test_caster_reference_includes_sample_audio_url()
- [ ] test_caster_config_response_includes_reference_data()

**Verification**:
```bash
pytest tests/unit/services/test_caster_service.py -v
pytest tests/integration/test_caster_api.py -v
pytest tests/security/test_caster_authorization.py -v

# Expected: 20 tests passing
```

---

### 5. User Profile Management APIs (1.5 hours)

**UserService** (`backend/app/services/user_service.py`):
- [ ] `get_user_profile(user_id: int)` - Self-only access
- [ ] `create_user(data: dict)` - Creates user with hashed password
- [ ] `update_user_profile(user_id: int, data: dict)` - Self-only access
- [ ] `delete_user(user_id: int)` - Self-only access, soft delete

**Authorization** (CRITICAL):
- [ ] JWT authentication required for all endpoints
- [ ] Self-only access: current_user.user_id == requested user_id
- [ ] Returns 403 FORBIDDEN if trying to access other user's profile
- [ ] Create user may have different auth (registration flow)

**Request/Response Schemas**:
- [ ] UserProfile: user_id, username, email, full_name, created_at (exclude password_hash)
- [ ] CreateUserRequest: username, email, password, full_name
- [ ] UpdateUserRequest: email (optional), full_name (optional), password (optional)
- [ ] UserResponse: user_id, username, email, full_name

**Error Handling**:
- [ ] Unauthenticated → 401 UNAUTHORIZED
- [ ] Accessing other user → 403 FORBIDDEN
- [ ] User not found → 404 NOT_FOUND
- [ ] Duplicate username/email → 409 CONFLICT
- [ ] Invalid email format → 422 UNPROCESSABLE_ENTITY

**Password Security**:
- [ ] Passwords hashed with bcrypt before storage
- [ ] NEVER returns password_hash in responses
- [ ] Password validation (min 8 chars, complexity requirements)
- [ ] Password update requires old password verification

**Tests** (20 tests):
- [ ] test_get_user_profile_self()
- [ ] test_get_user_profile_other_user_returns_403()
- [ ] test_get_user_profile_excludes_password()
- [ ] test_create_user_success()
- [ ] test_create_user_hashes_password()
- [ ] test_create_user_duplicate_username_returns_409()
- [ ] test_create_user_duplicate_email_returns_409()
- [ ] test_create_user_invalid_email_returns_422()
- [ ] test_create_user_weak_password_returns_422()
- [ ] test_update_user_profile_self()
- [ ] test_update_user_profile_other_user_returns_403()
- [ ] test_update_user_profile_email()
- [ ] test_update_user_profile_full_name()
- [ ] test_update_user_profile_password()
- [ ] test_update_password_requires_old_password()
- [ ] test_delete_user_self()
- [ ] test_delete_user_other_user_returns_403()
- [ ] test_delete_user_soft_deletes()
- [ ] test_user_response_schema_excludes_sensitive_data()
- [ ] test_unauthenticated_request_returns_401()

**Verification**:
```bash
pytest tests/unit/services/test_user_service.py -v
pytest tests/integration/test_user_api.py -v
pytest tests/security/test_user_authorization.py -v

# Expected: 20 tests passing
```

---

### 6. API Endpoints (1 hour)

**Complete Endpoint List** (`backend/app/api/v1/`):

**Public Podcasts** (No auth):
- [ ] `GET /api/v1/public/sample-podcasts` - PublicPodcastController.list_sample_podcasts()
- [ ] `GET /api/v1/public/sample-podcasts/{podcast_id}` - PublicPodcastController.get_sample_podcast_details()
- [ ] `GET /api/v1/public/sample-podcasts/{podcast_id}/episodes/{episode_id}` - PublicPodcastController.get_sample_episode_details()

**User Podcasts** (JWT required):
- [ ] `GET /api/v1/podcasts/my-podcasts` - UserPodcastController.get_user_podcasts()
- [ ] `GET /api/v1/podcasts/search` - UserPodcastController.search_user_podcasts()
- [ ] `POST /api/v1/podcasts` - UserPodcastController.create_podcast_with_schedule()
- [ ] `GET /api/v1/podcasts/{podcast_id}/future-episodes` - UserPodcastController.get_future_episodes()
- [ ] `POST /api/v1/podcasts/{podcast_id}/topics/manual` - UserPodcastController.add_manual_topic()
- [ ] `DELETE /api/v1/topics/{topic_id}` - UserPodcastController.delete_manual_topic()

**Casters**:
- [ ] `GET /api/v1/casters/reference` - CasterController.get_reference_library() (No auth)
- [ ] `POST /api/v1/casters/assign` - CasterController.assign_to_podcast() (JWT required)
- [ ] `PUT /api/v1/casters/{caster_id}/config` - CasterController.update_caster_config() (JWT required)

**User Profile** (JWT required, self-only):
- [ ] `GET /api/v1/users/me` - UserController.get_profile()
- [ ] `POST /api/v1/users` - UserController.create_user()
- [ ] `PUT /api/v1/users/me` - UserController.update_profile()
- [ ] `DELETE /api/v1/users/me` - UserController.delete_user()

**Router Registration** (`backend/app/main.py`):
- [ ] PublicPodcastRouter registered
- [ ] UserPodcastRouter registered (with JWT dependency)
- [ ] CasterRouter registered
- [ ] UserRouter registered

**Authorization Matrix**:
```
Endpoint                           | Auth | Scope
-----------------------------------|------|------------------
GET /public/sample-podcasts        | None | Public only
GET /public/sample-podcasts/{id}   | None | Public only
GET /public/.../episodes/{id}      | None | Public only
GET /podcasts/my-podcasts          | JWT  | User-scoped
GET /podcasts/search               | JWT  | User-scoped
POST /podcasts                     | JWT  | User-scoped
GET /podcasts/{id}/future-episodes | JWT  | Owner-only
POST /podcasts/{id}/topics/manual  | JWT  | Owner-only
DELETE /topics/{id}                | JWT  | Owner-only (via podcast)
GET /casters/reference             | None | Public
POST /casters/assign               | JWT  | Owner-only (podcast)
PUT /casters/{id}/config           | JWT  | Owner-only (podcast)
GET /users/me                      | JWT  | Self-only
POST /users                        | None | Registration
PUT /users/me                      | JWT  | Self-only
DELETE /users/me                   | JWT  | Self-only
```

**Tests** (15 integration tests):
- [ ] test_public_endpoints_no_auth_required()
- [ ] test_user_endpoints_require_auth()
- [ ] test_endpoints_return_correct_status_codes()
- [ ] test_all_endpoints_registered_in_main()
- [ ] test_authorization_matrix_enforced()
- [ ] Integration tests in section-specific test files (covered above)

**Verification**:
```bash
pytest tests/integration/ -v

# Check all routers registered
grep -r "app.include_router" backend/app/main.py

# Expected: All 15 endpoints working
```

---

### 7. Error Handling (30 min)

**Error Scenarios**:
- [ ] Unauthenticated → 401 UNAUTHORIZED {"detail": "Not authenticated", "error_code": "UNAUTHORIZED"}
- [ ] Not owner → 403 FORBIDDEN {"detail": "Access denied", "error_code": "FORBIDDEN"}
- [ ] Resource not found → 404 NOT_FOUND {"detail": "Resource not found", "error_code": "NOT_FOUND"}
- [ ] Duplicate resource → 409 CONFLICT {"detail": "Resource already exists", "error_code": "CONFLICT"}
- [ ] Invalid request → 422 UNPROCESSABLE_ENTITY {"detail": "Validation error", "error_code": "VALIDATION_ERROR"}
- [ ] Server error → 500 INTERNAL_SERVER_ERROR {"detail": "Internal server error", "error_code": "INTERNAL_ERROR"}

**Error Response Format**:
```json
{
  "detail": "Human-readable error message",
  "error_code": "MACHINE_READABLE_CODE"
}
```

**Error Logging**:
- [ ] All errors logged with structlog
- [ ] Include: user_id, endpoint, error_type, stack_trace (for 500 errors)
- [ ] No sensitive data in error logs

**Tests**:
- [ ] test_error_responses_comprehensive()
- [ ] test_401_unauthorized_format()
- [ ] test_403_forbidden_format()
- [ ] test_404_not_found_format()
- [ ] test_409_conflict_format()
- [ ] test_422_validation_error_format()
- [ ] test_500_internal_error_format()
- [ ] test_errors_logged_correctly()

---

### 8. Security (1 hour)

**Security Requirements**:
- [ ] JWT authentication enforced where required
- [ ] User-scoped data filtering (ALWAYS filter by current_user.user_id)
- [ ] Ownership verification before modification operations
- [ ] Public endpoints NEVER expose user-owned content
- [ ] Input validation with Pydantic
- [ ] SQL injection prevention (SQLAlchemy ORM only, no raw SQL)
- [ ] No sensitive data in logs (passwords, tokens)
- [ ] CORS configuration appropriate for frontend
- [ ] Rate limiting configured (if applicable)
- [ ] Password hashing with bcrypt

**Critical Security Checks**:
- [ ] NEVER trusts user_id from request body
- [ ] ALWAYS uses current_user.user_id from JWT token
- [ ] Public APIs return 404 for non-public resources (don't reveal existence)
- [ ] Ownership check: resource.user_id == current_user.user_id
- [ ] Returns 403 FORBIDDEN (not 404) when resource exists but user doesn't own it
- [ ] Password complexity requirements enforced
- [ ] Passwords NEVER appear in responses or logs

**Security Tests** (15 tests):
- [ ] test_unauthorized_access_denied()
- [ ] test_user_cannot_access_other_users_podcasts()
- [ ] test_user_cannot_modify_other_users_podcasts()
- [ ] test_user_cannot_access_other_users_profile()
- [ ] test_public_endpoints_dont_expose_user_data()
- [ ] test_ownership_verification_on_update()
- [ ] test_ownership_verification_on_delete()
- [ ] test_jwt_token_validation()
- [ ] test_expired_jwt_rejected()
- [ ] test_invalid_jwt_rejected()
- [ ] test_sql_injection_prevention()
- [ ] test_password_not_in_response()
- [ ] test_password_not_in_logs()
- [ ] test_user_id_from_jwt_not_request_body()
- [ ] test_cors_headers_present()

**Verification**:
```bash
pytest tests/security/ -v

# Expected: 15 tests passing
```

---

### 9. Observability (45 min)

**Logging** (using structlog):
- [ ] Public podcast access: podcast_id, endpoint, execution_time
- [ ] User podcast operations: user_id, podcast_id, operation, execution_time
- [ ] Caster operations: user_id, podcast_id, caster_ref_id, operation
- [ ] User profile operations: user_id, operation
- [ ] All errors: user_id, endpoint, error_type, error_message, stack_trace
- [ ] All operations logged with INFO level
- [ ] Errors logged with ERROR level
- [ ] No sensitive data in logs (passwords, JWT tokens)

**Logging Format**:
```python
logger.info(
    "public_podcast_list_accessed",
    limit=limit,
    offset=offset,
    result_count=len(podcasts),
    execution_time_ms=elapsed_ms,
)

logger.info(
    "user_podcast_created",
    user_id=current_user.user_id,
    podcast_id=podcast.podcast_id,
    title=podcast.title,
    execution_time_ms=elapsed_ms,
)

logger.error(
    "podcast_creation_failed",
    user_id=current_user.user_id,
    error_type=type(e).__name__,
    error_message=str(e),
    stack_trace=traceback.format_exc(),
)
```

**Metrics** (Prometheus):
- [ ] api_requests_total{endpoint, method, status_code} - Counter
- [ ] api_request_duration_seconds{endpoint, method} - Histogram
- [ ] public_podcast_access_total{podcast_id} - Counter
- [ ] user_podcast_operations_total{user_id, operation} - Counter
- [ ] caster_assignments_total{caster_ref_id} - Counter
- [ ] authentication_failures_total{reason} - Counter
- [ ] authorization_failures_total{endpoint} - Counter

**Verification**:
```bash
# Check logs contain expected fields
grep "public_podcast_list_accessed" logs/app.log
grep "user_podcast_created" logs/app.log

# Check metrics endpoint
curl http://localhost:8000/metrics | grep api_requests_total
curl http://localhost:8000/metrics | grep api_request_duration_seconds
```

---

### 10. Test Coverage (1 hour)

**Test Files**:
- [ ] tests/unit/services/test_public_podcast_service.py - 20 tests
- [ ] tests/unit/services/test_user_podcast_service.py - 30 tests
- [ ] tests/unit/services/test_caster_service.py - 20 tests
- [ ] tests/unit/services/test_user_service.py - 20 tests
- [ ] tests/integration/test_public_podcast_api.py - 10 tests
- [ ] tests/integration/test_user_podcast_api.py - 15 tests
- [ ] tests/integration/test_caster_api.py - 10 tests
- [ ] tests/integration/test_user_api.py - 10 tests
- [ ] tests/security/test_authorization.py - 15 tests

**Total Tests**: 110 tests minimum

**Coverage Requirements**:
- [ ] Overall coverage ≥80%
- [ ] PublicPodcastService coverage ≥80%
- [ ] UserPodcastService coverage ≥80%
- [ ] CasterService coverage ≥80%
- [ ] UserService coverage ≥80%
- [ ] All API endpoints covered with integration tests
- [ ] All authorization paths tested
- [ ] All error scenarios tested
- [ ] No untested critical paths
- [ ] All edge cases covered

**Coverage Breakdown**:
```
Service Layer:
- PublicPodcastService: 20 tests (90%+ coverage)
- UserPodcastService: 30 tests (90%+ coverage)
- CasterService: 20 tests (90%+ coverage)
- UserService: 20 tests (90%+ coverage)

API Layer:
- Public Podcast API: 10 integration tests
- User Podcast API: 15 integration tests
- Caster API: 10 integration tests
- User API: 10 integration tests

Security:
- Authorization tests: 15 tests

Total: 110 tests
```

**Verification**:
```bash
# Run all tests with coverage
pytest tests/ --cov=backend --cov-report=term-missing --cov-report=html

# Expected: ≥80% coverage, 110 tests passing

# Check coverage report
open htmlcov/index.html
```

---

### 11. Code Quality (30 min)

**Type Hints**:
- [ ] All function parameters have type annotations
- [ ] All return types specified
- [ ] Optional types used where appropriate (Optional[int], etc.)
- [ ] No `Any` types without justification
- [ ] Complex types properly defined (List[Dict[str, Any]])

**Docstrings**:
- [ ] All public methods have docstrings
- [ ] Google-style docstring format
- [ ] Parameters documented with types and descriptions
- [ ] Return values documented
- [ ] Exceptions documented
- [ ] Examples provided for complex methods

**Code Style**:
- [ ] Consistent naming (snake_case for Python)
- [ ] No TODO comments
- [ ] No placeholder implementations (raise NotImplementedError)
- [ ] No commented-out code
- [ ] Proper error handling (try/except with specific exceptions)
- [ ] DRY principle followed (no code duplication)
- [ ] Functions < 50 lines
- [ ] Files < 500 lines

**Example Good Code**:
```python
async def get_user_podcasts(
    user_id: int,
    limit: int = 10,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    """Get all podcasts owned by user.

    Args:
        user_id: User ID from JWT token (not request body)
        limit: Maximum number of podcasts to return (1-100)
        offset: Number of podcasts to skip for pagination
        db: Database session dependency

    Returns:
        List of podcast dicts with id, title, description, casters, episode_count

    Raises:
        HTTPException: 401 if unauthenticated, 403 if accessing other user's podcasts

    Example:
        >>> podcasts = await get_user_podcasts(user_id=123, limit=10, offset=0)
        >>> print(len(podcasts))
        10
    """
    # Implementation...
```

**Linting**:
```bash
# Run linting tools
ruff check backend/
black --check backend/
mypy backend/

# Expected: No errors
```

---

## Review Process

### Automated Checks
```bash
# 1. Apply database migration
cd database
alembic upgrade head

# 2. Run all tests with coverage
cd ..
pytest tests/ -v --cov=backend --cov-report=term-missing --cov-report=html

# Expected: 110 tests passing, ≥80% coverage

# 3. Run linting
ruff check backend/
black --check backend/
mypy backend/

# Expected: No errors

# 4. Check metrics endpoint
curl http://localhost:8000/metrics | grep -E "api_requests_total|api_request_duration"

# Expected: Metrics present
```

### Functional Testing
```bash
# Start development server
uvicorn backend.main:app --reload

# Test Scenario 1: Public sample podcasts (no auth)
curl -X GET "http://localhost:8000/api/v1/public/sample-podcasts?limit=5"
# Expected: 200 OK, list of 5 public podcasts, no user_id field

# Test Scenario 2: User podcasts (with auth)
TOKEN="your_jwt_token"
curl -X GET "http://localhost:8000/api/v1/podcasts/my-podcasts" \
  -H "Authorization: Bearer $TOKEN"
# Expected: 200 OK, user's podcasts only

# Test Scenario 3: Create podcast with schedule
curl -X POST "http://localhost:8000/api/v1/podcasts" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Test Podcast",
    "description": "Test description",
    "language": "en",
    "topic_keywords": ["tech", "ai"],
    "generation_schedule": {
      "frequency": "daily",
      "time_of_day": "09:00"
    }
  }'
# Expected: 201 CREATED, podcast created with user_id from JWT

# Test Scenario 4: Assign caster to podcast
curl -X POST "http://localhost:8000/api/v1/casters/assign" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "caster_ref_id": 1,
    "podcast_id": 1,
    "voice_speed": 1.2,
    "voice_pitch": 1.0
  }'
# Expected: 201 CREATED, caster assigned with TTS params

# Test Scenario 5: Authorization check (try to access other user's podcast)
curl -X GET "http://localhost:8000/api/v1/podcasts/999/future-episodes" \
  -H "Authorization: Bearer $TOKEN"
# Expected: 403 FORBIDDEN (if podcast 999 not owned by user)

# Test Scenario 6: Public endpoint doesn't expose user data
curl -X GET "http://localhost:8000/api/v1/public/sample-podcasts"
# Expected: 200 OK, no podcasts with user_id field, only is_public=true
```

### Integration Testing
```bash
# Complete workflow test
# 1. Get caster reference library (no auth)
curl -X GET "http://localhost:8000/api/v1/casters/reference?role=host"

# 2. Create user account
curl -X POST "http://localhost:8000/api/v1/users" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "SecurePass123!",
    "full_name": "Test User"
  }'

# 3. Login to get JWT token
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username": "testuser", "password": "SecurePass123!"}'

# 4. Create podcast with schedule
curl -X POST "http://localhost:8000/api/v1/podcasts" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title": "My Podcast", ...}'

# 5. Assign casters to podcast
curl -X POST "http://localhost:8000/api/v1/casters/assign" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"caster_ref_id": 1, "podcast_id": 1, ...}'

# 6. Add manual topic
curl -X POST "http://localhost:8000/api/v1/podcasts/1/topics/manual" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"title": "AI Ethics", "description": "...", "priority": 1}'

# 7. Get future episodes
curl -X GET "http://localhost:8000/api/v1/podcasts/1/future-episodes" \
  -H "Authorization: Bearer $TOKEN"

# Expected: Complete workflow succeeds, all operations return expected results
```

---

## Success Criteria

**All checks must pass**:

1. ✅ Database migration applied successfully
2. ✅ `casters_reference` table created with sample data
3. ✅ `podcasts.is_public` column added
4. ✅ Public sample podcast APIs working (no auth, public-only data)
5. ✅ User podcast APIs working (JWT + user-scoped authorization)
6. ✅ Caster management APIs working (reference library + assignment)
7. ✅ User profile APIs working (JWT + self-only access)
8. ✅ All 15 API endpoints registered and working
9. ✅ Authorization enforced correctly (public, user-scoped, self-only)
10. ✅ Error handling comprehensive (401, 403, 404, 409, 422, 500)
11. ✅ Security requirements met (JWT, ownership, no user data leakage)
12. ✅ Test coverage ≥80% (110 tests minimum)
13. ✅ All tests passing (unit, integration, security)
14. ✅ Observability implemented (logging + metrics)
15. ✅ Code quality standards met (type hints, docstrings, no TODOs)
16. ✅ Linting passes (ruff, black, mypy)

---

## Common Issues to Check

### Critical Issues (Must Fix)
- [ ] Missing authentication/authorization checks on protected endpoints
- [ ] User-scoped endpoints returning data from other users
- [ ] Public endpoints exposing user-owned podcasts
- [ ] JWT user_id not used for filtering (using request body user_id instead)
- [ ] Ownership verification missing before update/delete operations
- [ ] SQL injection vulnerabilities (raw SQL instead of ORM)
- [ ] Passwords or JWT tokens in logs or responses
- [ ] Missing error handling for database operations
- [ ] Test coverage <80%
- [ ] Failing tests
- [ ] Missing type hints on public methods
- [ ] TODO comments in implementation code
- [ ] Placeholder implementations (raise NotImplementedError)

### Important Issues (Should Fix)
- [ ] Suboptimal database queries (N+1 queries, missing indexes)
- [ ] Missing docstrings on public methods
- [ ] Inconsistent naming conventions
- [ ] Missing edge case tests
- [ ] Inadequate logging (missing user_id, operation, execution_time)
- [ ] Missing metrics for critical operations
- [ ] Error responses missing error_code field
- [ ] Pagination limits not enforced (max 100)
- [ ] TTS parameter validation missing (voice_speed/pitch range)
- [ ] Password complexity requirements not enforced

### Nice-to-Have Improvements
- [ ] Code could be more DRY (repeated logic)
- [ ] Could add more descriptive variable names
- [ ] Could optimize query performance (eager loading)
- [ ] Could add additional test scenarios (boundary conditions)
- [ ] Could add request ID tracing for observability
- [ ] Could add caching for reference data (casters_reference)

---

## Review Timeline

**Total Time**: 10-12 hours

| Section | Time |
|---------|------|
| Database Schema Changes | 30m |
| Public Sample Podcasts APIs | 2h |
| User Podcast Management APIs | 3h |
| Caster Management APIs | 2h |
| User Profile Management APIs | 1.5h |
| API Endpoints Integration | 1h |
| Error Handling | 30m |
| Security Review | 1h |
| Observability Review | 45m |
| Test Coverage Verification | 1h |
| Code Quality Review | 30m |
| Functional Testing | 1h |

---

## References

- **Design Document**: `docs/design/DD-17-Api-Enhancements.md` (1600 lines)
- **Implementation Prompt**: `docs/prompts/DD-17-Implementation-Prompt.md`
- **Database Schema**: `docs/db_datamodel.md`
- **Quality Standards**: `CLAUDE.md` (TDD requirements, 80%+ coverage)

---

**Review Mindset**: Look for security vulnerabilities (authorization bypasses, user data leakage), completeness (all 15 endpoints), test coverage (80%+ with 110 tests), and production readiness. The goal is secure, well-tested API endpoints that properly isolate user data and provide public sample content without authentication leaks.
