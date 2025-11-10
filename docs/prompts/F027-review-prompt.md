# F027 Code Review Prompt: Podcast Subscription System

## Role & Context

**Elite Code Review Agent** reviewing **Podcast Subscription System** for PodForger. Ensure soft-delete pattern implementation, idempotency, authorization checks, and partial index usage are correct. Verify 85%+ test coverage for subscription business logic.

## Required Reading

1. `docs/design/F027-Podcast-Subscription-System.md` - Complete specification (1040 lines)
2. `docs/db_datamodel.md` - Schema reference for users, podcasts, episodes tables
3. `docs/prompts/F027-implementation-prompt.md` - Implementation guidance
4. `CLAUDE.md` - Quality standards and TDD requirements

## Review Checklist

### 1. Database Migration (30 minutes)

**Migration File** (`backend/alembic/versions/2025_11_10_1500_f027_podcast_subscriptions.py`):
- [ ] File exists in correct location
- [ ] upgrade() creates podcast_subscriptions table with all columns
- [ ] subscription_id is SERIAL PRIMARY KEY
- [ ] user_id FK to users(user_id) ON DELETE CASCADE
- [ ] podcast_id FK to podcasts(podcast_id) ON DELETE CASCADE
- [ ] last_viewed_episode_id FK to episodes(episode_id) ON DELETE SET NULL
- [ ] UNIQUE constraint on (user_id, podcast_id)
- [ ] notification_enabled defaults to TRUE
- [ ] subscribed_at defaults to CURRENT_TIMESTAMP
- [ ] created_at defaults to CURRENT_TIMESTAMP
- [ ] updated_at defaults to CURRENT_TIMESTAMP

**Indexes**:
- [ ] idx_podcast_subscriptions_user_id (user_id) WHERE unsubscribed_at IS NULL
- [ ] idx_podcast_subscriptions_podcast_id (podcast_id) WHERE unsubscribed_at IS NULL
- [ ] idx_podcast_subscriptions_subscribed_at (subscribed_at DESC)
- [ ] idx_podcast_subscriptions_active (user_id, subscribed_at DESC) WHERE unsubscribed_at IS NULL

**Trigger**:
- [ ] update_podcast_subscriptions_updated_at() function created
- [ ] trigger_update_podcast_subscriptions_updated_at trigger created on UPDATE

**downgrade()**:
- [ ] Drops trigger, function, indexes, table in reverse order
- [ ] No errors when running rollback

**Comments**:
- [ ] Table comment explains purpose
- [ ] notification_enabled column comment explains usage

**Verification**:
```bash
# Run migration
alembic upgrade head

# Check table structure
psql -d podforger -c "\d podcast_subscriptions"

# Expected: All columns, constraints, and indexes present

# Check indexes
psql -d podforger -c "\di podcast_subscriptions*"

# Expected: 4 indexes (2 partial indexes with WHERE clause)

# Test rollback
alembic downgrade -1

# Expected: Table dropped successfully

# Re-apply
alembic upgrade head
```

---

### 2. SQLAlchemy Model (30 minutes)

**PodcastSubscription Model** (`backend/app/models/podcast_subscription.py`):
- [ ] Class inherits from Base
- [ ] __tablename__ = "podcast_subscriptions"
- [ ] All columns defined with correct types
- [ ] Foreign keys with ondelete rules
- [ ] Relationships to User, Podcast, Episode
- [ ] is_active property returns (unsubscribed_at is None)
- [ ] __table_args__ defines 4 indexes (including partial indexes)
- [ ] Type hints on all properties
- [ ] Docstring explains soft delete pattern

**Relationships**:
- [ ] user relationship with back_populates
- [ ] podcast relationship with back_populates
- [ ] last_viewed_episode relationship (no back_populates)

**User Model Update**:
- [ ] podcast_subscriptions relationship added
- [ ] cascade="all, delete-orphan" for cleanup

**Podcast Model Update**:
- [ ] subscriptions relationship added
- [ ] cascade="all, delete-orphan" for cleanup

**Verification**:
```bash
# Test model in Python shell
python -c "
from backend.app.models.podcast_subscription import PodcastSubscription
print(PodcastSubscription.__tablename__)
print(PodcastSubscription.__table__.columns.keys())
"

# Expected: podcast_subscriptions table with all columns
```

---

### 3. Pydantic Schemas (30 minutes)

**Schemas** (`backend/app/schemas/subscription.py`):
- [ ] SubscribeRequest with notification_enabled field
- [ ] SubscriptionResponse with all required fields
- [ ] SubscriptionsListResponse with pagination
- [ ] SubscriberCountResponse with count and is_subscribed
- [ ] ToggleNotificationRequest with notification_enabled
- [ ] SubscriptionFeedResponse with episodes list
- [ ] MarkViewedRequest with episode_id validation (gt=0)
- [ ] All schemas use BaseModel
- [ ] model_config with from_attributes=True where needed
- [ ] Type hints for all fields
- [ ] Field(...) with descriptions

**Field Validation**:
- [ ] episode_id > 0
- [ ] page >= 1
- [ ] limit >= 1, <= 100
- [ ] sort in ("recent", "alphabetical")

**Verification**:
```python
# Test schema validation
from backend.app.schemas.subscription import MarkViewedRequest
from pydantic import ValidationError

# Should pass
req = MarkViewedRequest(episode_id=123)

# Should fail (episode_id must be > 0)
try:
    req = MarkViewedRequest(episode_id=0)
    assert False, "Should have raised ValidationError"
except ValidationError:
    pass
```

---

### 4. SubscriptionService (1 hour)

**SubscriptionService** (`backend/app/services/subscription_service.py`):
- [ ] __init__(self, db: AsyncSession)
- [ ] async subscribe(user_id, podcast_id, notification_enabled) → PodcastSubscription
- [ ] async unsubscribe(user_id, podcast_id) → None
- [ ] async get_user_subscriptions(user_id, page, limit, sort) → dict
- [ ] async get_subscriber_count(podcast_id) → int
- [ ] async is_user_subscribed(user_id, podcast_id) → bool
- [ ] async toggle_notification(subscription_id, user_id, enabled) → PodcastSubscription
- [ ] async get_subscription_feed(user_id, page, limit, since) → dict
- [ ] async mark_episode_viewed(subscription_id, user_id, episode_id) → PodcastSubscription

**subscribe() Method**:
- [ ] Checks podcast exists
- [ ] Checks podcast.is_public = TRUE (raises PermissionError if False)
- [ ] Checks for existing subscription (user_id + podcast_id)
- [ ] Returns existing if unsubscribed_at IS NOT NULL (idempotent)
- [ ] Reactivates by setting unsubscribed_at = NULL if previously unsubscribed
- [ ] Creates new subscription if none exists
- [ ] Logs subscription event with structlog

**unsubscribe() Method**:
- [ ] Finds active subscription (unsubscribed_at IS NULL)
- [ ] Sets unsubscribed_at = CURRENT_TIMESTAMP (soft delete)
- [ ] Raises ValueError if not subscribed
- [ ] Logs unsubscribe event

**get_user_subscriptions() Method**:
- [ ] Filters WHERE user_id = X AND unsubscribed_at IS NULL
- [ ] Joins with podcasts table (no N+1 queries)
- [ ] Joins with users table for owner_name
- [ ] Calculates unread_episode_count (episodes after last_viewed_episode_id)
- [ ] Sorts by subscribed_at DESC (recent) or podcast.title ASC (alphabetical)
- [ ] Paginates with offset/limit
- [ ] Returns dict with subscriptions, total, page, limit, has_more

**get_subscriber_count() Method**:
- [ ] Counts WHERE podcast_id = X AND unsubscribed_at IS NULL
- [ ] Uses partial index (performance)
- [ ] Returns 0 if no subscribers

**Error Handling**:
- [ ] ValueError for not found / invalid data
- [ ] PermissionError for private podcasts
- [ ] Proper exception messages

**Tests**:
- [ ] test_subscribe_to_public_podcast_success
- [ ] test_subscribe_to_private_podcast_fails (PermissionError)
- [ ] test_subscribe_idempotent_returns_existing
- [ ] test_resubscribe_after_unsubscribe_reactivates
- [ ] test_unsubscribe_sets_soft_delete_timestamp
- [ ] test_unsubscribe_when_not_subscribed_fails
- [ ] test_get_user_subscriptions_returns_active_only
- [ ] test_get_user_subscriptions_pagination_works
- [ ] test_get_subscriber_count_excludes_unsubscribed
- [ ] [30+ additional tests per implementation prompt]

**Verification**:
```bash
# Run unit tests
pytest backend/tests/unit/test_subscription_service.py -v

# Expected: 40 tests passing
```

---

### 5. API Endpoints (1 hour)

**Complete Endpoint List** (`backend/app/api/v1/subscriptions.py`):
- [ ] POST /api/v1/podcasts/{podcast_id}/subscribe
- [ ] DELETE /api/v1/podcasts/{podcast_id}/subscribe
- [ ] GET /api/v1/subscriptions
- [ ] GET /api/v1/podcasts/{podcast_id}/subscribers/count
- [ ] PATCH /api/v1/subscriptions/{subscription_id}/notifications
- [ ] GET /api/v1/subscriptions/feed
- [ ] POST /api/v1/subscriptions/{subscription_id}/mark-viewed

**Authorization**:
- [ ] All endpoints (except subscriber count) require Depends(get_current_user)
- [ ] Subscribe/unsubscribe: Any authenticated user
- [ ] Get subscriptions: Returns only current user's subscriptions
- [ ] Toggle notifications: Verifies subscription belongs to current user
- [ ] Mark viewed: Verifies subscription belongs to current user

**Request/Response Schemas**:
- [ ] POST subscribe: SubscribeRequest → SubscriptionResponse (201 or 200)
- [ ] DELETE unsubscribe: None → {"message": "...", "podcast_id": X} (200)
- [ ] GET subscriptions: Query params → SubscriptionsListResponse (200)
- [ ] GET subscriber count: None → SubscriberCountResponse (200)
- [ ] PATCH notifications: ToggleNotificationRequest → Updated subscription (200)
- [ ] GET feed: Query params → SubscriptionFeedResponse (200)
- [ ] POST mark-viewed: MarkViewedRequest → Updated subscription (200)

**Error Handling**:
- [ ] 404 Not Found: Podcast not found, not subscribed
- [ ] 403 Forbidden: Podcast not public, not subscription owner
- [ ] 401 Unauthorized: No auth token
- [ ] 400 Bad Request: Invalid data
- [ ] Proper HTTPException with detail messages

**Logging**:
- [ ] Log all subscription operations (subscribe, unsubscribe, toggle, mark-viewed)
- [ ] Include user_id, podcast_id, subscription_id in logs

**Tests**:
- [ ] test_subscribe_endpoint_creates_subscription_201
- [ ] test_subscribe_endpoint_returns_existing_200 (idempotent)
- [ ] test_subscribe_endpoint_podcast_not_public_403
- [ ] test_subscribe_endpoint_unauthorized_401
- [ ] test_unsubscribe_endpoint_success_200
- [ ] test_get_subscriptions_endpoint_pagination
- [ ] [14+ additional integration tests]

**Verification**:
```bash
# Run integration tests
pytest backend/tests/integration/test_subscription_api.py -v

# Expected: 20 tests passing

# Manual test with curl
curl -X POST http://localhost:8000/api/v1/podcasts/1/subscribe \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"notification_enabled": true}'

# Expected: 201 Created with subscription details
```

---

### 6. Error Handling (30 minutes)

**Error Scenarios**:
- [ ] Subscribe to non-existent podcast → 404 "Podcast not found"
- [ ] Subscribe to private podcast → 403 "Podcast is not public"
- [ ] Subscribe without auth → 401 "Not authenticated"
- [ ] Unsubscribe when not subscribed → 404 "Not subscribed to this podcast"
- [ ] Toggle notification for other user's subscription → 403 "Forbidden"
- [ ] Mark viewed with invalid episode_id → 400 "Validation error"

**Error Response Format**:
```json
{
  "detail": "Podcast is not public"
}
```

**Tests**:
- [ ] test_error_responses_comprehensive (covers all error scenarios)

---

### 7. Security (45 minutes)

**Security Requirements**:
- [ ] JWT authentication required on all endpoints (except GET subscriber count)
- [ ] Authorization: User can only manage own subscriptions
- [ ] Cannot subscribe to private podcasts (is_public check)
- [ ] Cannot subscribe to own podcasts (add check if not in design)
- [ ] Input validation with Pydantic
- [ ] SQL injection prevention (SQLAlchemy ORM only, no raw SQL)
- [ ] No sensitive data in logs (no passwords, tokens)
- [ ] Rate limiting via standard API middleware

**Security Tests**:
- [ ] test_unauthorized_access_denied (no auth token)
- [ ] test_cannot_access_other_user_subscription (403)
- [ ] test_cannot_subscribe_to_private_podcast (403)

**Verification**:
```bash
# Security scan
bandit -r backend/app/ -ll

# Expected: No HIGH or CRITICAL issues
```

---

### 8. Observability (30 minutes)

**Logging**:
- [ ] podcast_subscribed: user_id, podcast_id, subscription_id, notification_enabled
- [ ] podcast_unsubscribed: user_id, podcast_id, subscription_id
- [ ] subscription_failed: user_id, podcast_id, error
- [ ] All operations logged with structlog
- [ ] No sensitive data in logs

**Metrics** (`backend/app/metrics/subscription_metrics.py`):
- [ ] subscription_created_total{podcast_id} - Counter
- [ ] subscription_deleted_total{podcast_id} - Counter
- [ ] active_subscriptions_total{podcast_id} - Gauge
- [ ] subscription_api_duration_seconds{endpoint, method} - Histogram

**Verification**:
```bash
# Check logs contain expected fields
grep "podcast_subscribed" logs/app.log

# Check metrics endpoint
curl http://localhost:8000/metrics | grep subscription_
```

---

### 9. Test Coverage (30 minutes)

**Test Files**:
- [ ] backend/tests/unit/test_subscription_service.py - 40 tests
- [ ] backend/tests/integration/test_subscription_api.py - 20 tests
- [ ] backend/tests/conftest.py - Fixtures for test_user, public_podcast, private_podcast

**Coverage Requirements**:
- [ ] Overall coverage ≥85%
- [ ] subscription_service.py coverage ≥85%
- [ ] subscriptions.py (API) coverage ≥85%
- [ ] No untested critical paths (soft delete, idempotency, reactivation)
- [ ] All edge cases covered

**Verification**:
```bash
pytest backend/tests/ --cov=backend --cov-report=term-missing

# Expected: ≥85% coverage

# Check specific files
pytest backend/tests/ --cov=backend.app.services.subscription_service --cov-report=term-missing
pytest backend/tests/ --cov=backend.app.api.v1.subscriptions --cov-report=term-missing
```

---

### 10. Code Quality (30 minutes)

**Type Hints**:
- [ ] All function parameters have type annotations
- [ ] All return types specified
- [ ] Optional types used where appropriate (Optional[int] for last_viewed_episode_id)
- [ ] No `Any` types without justification

**Docstrings**:
- [ ] All public methods have docstrings
- [ ] Google-style docstring format
- [ ] Parameters documented
- [ ] Return values documented
- [ ] Exceptions documented (Raises section)

**Code Style**:
- [ ] Consistent naming (snake_case for Python)
- [ ] No TODO comments
- [ ] No placeholder implementations (raise NotImplementedError)
- [ ] No commented-out code
- [ ] Proper error handling (try/except where appropriate)

**Linting**:
```bash
ruff check backend/
black --check backend/
mypy backend/

# Expected: No errors
```

---

### 11. Documentation Updates (30 minutes)

**docs/db_datamodel.md**:
- [ ] Table count updated in header (42 → 43)
- [ ] podcast_subscriptions table section added
- [ ] All fields documented
- [ ] All indexes documented (including partial indexes)
- [ ] All foreign keys documented
- [ ] users table "Referenced By" updated
- [ ] podcasts table "Referenced By" updated
- [ ] episodes table "Referenced By" updated

**docs/api-design.md**:
- [ ] "Subscription Management API" section added
- [ ] All 7 endpoints documented
- [ ] Request/response examples for each endpoint
- [ ] Error responses documented
- [ ] Authentication requirements documented

**Verification**:
```bash
# Check docs updated
grep "podcast_subscriptions" docs/db_datamodel.md
grep "Subscription Management API" docs/api-design.md
```

---

### 12. Performance (30 minutes)

**Database Performance**:
- [ ] Partial indexes used (WHERE unsubscribed_at IS NULL)
- [ ] No N+1 queries (use joins for podcast details)
- [ ] Subscriber count query uses partial index
- [ ] Subscription list query joins podcasts table
- [ ] Pagination implemented for all lists

**Query Performance Test**:
```sql
-- Check index usage
EXPLAIN ANALYZE
SELECT COUNT(*)
FROM podcast_subscriptions
WHERE podcast_id = 1
  AND unsubscribed_at IS NULL;

-- Expected: Index Scan using idx_podcast_subscriptions_podcast_id

-- Check subscription list query
EXPLAIN ANALYZE
SELECT s.*, p.title
FROM podcast_subscriptions s
JOIN podcasts p ON p.podcast_id = s.podcast_id
WHERE s.user_id = 1
  AND s.unsubscribed_at IS NULL
ORDER BY s.subscribed_at DESC
LIMIT 20;

-- Expected: Index Scan using idx_podcast_subscriptions_active
```

**API Performance**:
- [ ] Subscribe API < 200ms (p95)
- [ ] Get subscriptions API < 300ms (p95)
- [ ] Subscription feed API < 500ms (p95)

---

### 13. Frontend Integration (if implemented - 1 hour)

**Components** (if implemented):
- [ ] SubscribeButton shows correct state (subscribed/unsubscribed)
- [ ] SubscribeButton handles loading states
- [ ] SubscribeButton shows subscriber count
- [ ] Subscriptions page displays list with pagination
- [ ] Feed page displays recent episodes
- [ ] Notification toggle works
- [ ] Error handling with toast notifications

**API Client** (`frontend/lib/api/subscriptions.ts`):
- [ ] subscribeToPodcast() function
- [ ] unsubscribeFromPodcast() function
- [ ] getUserSubscriptions() function
- [ ] getSubscriberCount() function
- [ ] toggleSubscriptionNotifications() function
- [ ] getSubscriptionFeed() function
- [ ] markEpisodeViewed() function
- [ ] All functions use TypeScript with proper types
- [ ] Error handling for failed requests

---

## Review Process

### Automated Checks
```bash
# Run all tests
pytest backend/tests/ -v --cov=backend --cov-report=term-missing

# Expected: 60+ tests passing, ≥85% coverage

# Run linting
ruff check backend/
black --check backend/
mypy backend/

# Expected: No errors

# Run security scan
bandit -r backend/app/ -ll

# Expected: No HIGH or CRITICAL issues
```

### Functional Testing
```bash
# Start development server
uvicorn backend.main:app --reload

# Test scenario 1: Subscribe to public podcast
curl -X POST http://localhost:8000/api/v1/podcasts/1/subscribe \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"notification_enabled": true}'
# Expected: 201 Created with subscription details

# Test scenario 2: Subscribe again (idempotent)
# Same curl command as above
# Expected: 200 OK with same subscription_id

# Test scenario 3: Get subscriptions
curl http://localhost:8000/api/v1/subscriptions \
  -H "Authorization: Bearer <token>"
# Expected: 200 OK with subscriptions list

# Test scenario 4: Unsubscribe
curl -X DELETE http://localhost:8000/api/v1/podcasts/1/subscribe \
  -H "Authorization: Bearer <token>"
# Expected: 200 OK with confirmation

# Test scenario 5: Try to subscribe again (reactivation)
curl -X POST http://localhost:8000/api/v1/podcasts/1/subscribe \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"notification_enabled": true}'
# Expected: 200 OK with unsubscribed_at = NULL (reactivated)
```

### Integration Testing
```bash
# Complete workflow test
# 1. User subscribes to podcast
# 2. Check subscriber count increased
# 3. View subscriptions list (podcast appears)
# 4. Check subscription feed (episodes appear)
# 5. Mark episode as viewed
# 6. Check unread count decreased
# 7. Toggle notifications off
# 8. Unsubscribe
# 9. Check subscriber count decreased
# 10. View subscriptions list (podcast removed)

# Expected: All steps complete successfully
```

---

## Success Criteria

**All checks must pass**:

1. ✅ Database migration creates podcast_subscriptions table correctly
2. ✅ All 4 indexes created (2 partial indexes for performance)
3. ✅ Trigger for updated_at auto-update works
4. ✅ SQLAlchemy model with relationships implemented
5. ✅ Soft delete pattern (unsubscribed_at) used consistently
6. ✅ Idempotency: Subscribe twice returns same subscription
7. ✅ Reactivation: Resubscribe clears unsubscribed_at
8. ✅ Authorization: User can only manage own subscriptions
9. ✅ Cannot subscribe to private podcasts
10. ✅ Subscriber count excludes soft-deleted subscriptions
11. ✅ No N+1 queries in subscription list
12. ✅ Test coverage ≥85%
13. ✅ All 60+ tests passing
14. ✅ Observability implemented (logging + metrics)
15. ✅ Documentation updated (db_datamodel.md, api-design.md)
16. ✅ Linting passes (ruff, black, mypy)
17. ✅ Security scan clean (bandit)

---

## Common Issues to Check

### Critical Issues (Must Fix)
- [ ] Missing authentication checks on protected endpoints
- [ ] Soft delete not used (hard delete instead of setting unsubscribed_at)
- [ ] No idempotency (subscribe twice creates duplicate)
- [ ] Can subscribe to private podcasts (missing is_public check)
- [ ] No reactivation (resubscribe creates new record instead of clearing unsubscribed_at)
- [ ] Subscriber count includes soft-deleted subscriptions
- [ ] Missing partial indexes (performance issue)
- [ ] N+1 queries in subscription list (no joins)
- [ ] Test coverage <85%
- [ ] Failing tests
- [ ] Missing type hints
- [ ] TODO comments in implementation

### Important Issues (Should Fix)
- [ ] Missing authorization checks (user can access other users' subscriptions)
- [ ] No validation on episode_id in mark_viewed
- [ ] Missing docstrings
- [ ] Inconsistent naming
- [ ] Missing edge case tests (reactivation, soft delete)
- [ ] Inadequate logging
- [ ] Missing metrics
- [ ] Documentation not updated (db_datamodel.md, api-design.md)

### Nice-to-Have Improvements
- [ ] Could cache subscriber counts (Redis)
- [ ] Could add more descriptive variable names
- [ ] Could optimize query performance further
- [ ] Could add frontend E2E tests

---

## Review Timeline

**Total Time**: 7-9 hours

| Section | Time |
|---------|------|
| Database Migration Review | 0.5h |
| SQLAlchemy Model Review | 0.5h |
| Pydantic Schemas Review | 0.5h |
| SubscriptionService Review | 1h |
| API Endpoints Review | 1h |
| Error Handling Review | 0.5h |
| Security Review | 0.75h |
| Observability Review | 0.5h |
| Test Coverage Review | 0.5h |
| Code Quality Review | 0.5h |
| Documentation Review | 0.5h |
| Performance Review | 0.5h |
| Frontend Integration Review | 1h |

---

## References

- **Design Document**: `docs/design/F027-Podcast-Subscription-System.md`
- **Implementation Prompt**: `docs/prompts/F027-implementation-prompt.md`
- **Database Schema**: `docs/db_datamodel.md`
- **Quality Standards**: `CLAUDE.md`

---

**Review Mindset**: Look for correct soft-delete pattern usage, idempotency, authorization, and partial index usage. The goal is production-ready code with ≥85% test coverage and comprehensive subscription management with proper reactivation support.
