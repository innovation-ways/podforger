# F025 Backend Code Review Prompt

**Feature**: Public/Private Episode Publishing Control
**Module**: Backend (FastAPI)
**Phase**: Code Review
**Related Docs**: `DD-F025-Backend.md`, `F025-Backend-Implementation-Prompt.md`

---

## Instructions for Code Reviewer

You are conducting a comprehensive code review of the backend implementation for F025. Your goal is to verify compliance with specifications, identify issues, and ensure quality standards are met before merge.

### Review Scope

Review these deliverables:
1. **API Routes**: `backend/app/api/v1/episodes.py` (new endpoints + updates)
2. **Unit Tests**: `backend/tests/unit/api/v1/test_episodes_publishing.py`
3. **Integration Tests**: `backend/tests/integration/api/v1/test_episodes_publishing_integration.py`
4. **Test Coverage**: Must be ≥80%

---

## Review Checklist

### 1. API Design & Contract Compliance (25 points)

#### Endpoint Specifications
- [ ] **POST /episodes/{id}/publish**:
  - Returns `EpisodePublishResponse` (episode_id, is_public, published_at, message)
  - Status code 200 on success
  - Proper error responses (401, 403, 404, 400)
  - OpenAPI documentation complete

- [ ] **POST /episodes/{id}/unpublish**:
  - Returns `EpisodePublishResponse`
  - Status code 200 on success
  - Supports owner and admin access
  - Proper error responses

- [ ] **GET /episodes/{id}** (updated):
  - Access control checks owner OR is_public
  - Returns full EpisodeResponse with is_public and published_at fields
  - Proper 403 when private episode accessed by non-owner

- [ ] **GET /podcasts/{id}/episodes** (updated):
  - Accepts `is_public` query parameter
  - Filters correctly based on ownership
  - Pagination works (page, per_page parameters)

#### Request/Response Validation
- [ ] All endpoints use proper Pydantic models
- [ ] Type hints are complete and correct
- [ ] Error responses match specification format
- [ ] HTTP status codes are semantically correct

**Test**: Check OpenAPI docs at `/docs` - all endpoints documented correctly

---

### 2. Security & Access Control (25 points)

#### Authentication & Authorization
- [ ] **JWT Authentication**: All endpoints require authentication
- [ ] **Ownership Verification**: Publish requires episode owner
- [ ] **Admin Override**: Admins can unpublish any episode
- [ ] **Tier Validation**: Pro tier required for publishing

#### Tier Service Integration
```python
# Verify this pattern is used:
has_access = await tier_service.check_feature_access(
    user_id=current_user.user_id,
    feature="can_publish_publicly"
)

if not has_access:
    # Proper error with TIER_RESTRICTION code
    raise HTTPException(status_code=403, detail={...})
```

- [ ] TierService called before publishing
- [ ] Free users rejected with proper error message
- [ ] Error includes upgrade_url: "/pricing"
- [ ] Error includes error_code: "TIER_RESTRICTION"

#### SQL Injection Prevention
- [ ] All queries use SQLAlchemy ORM (no raw SQL)
- [ ] No string concatenation in queries
- [ ] Parameterized queries throughout

#### Rate Limiting
- [ ] Publish/unpublish endpoints have rate limiting configured
- [ ] Rate limit: 10 requests/minute per user

**Test**: Try to publish as Free user - should get 403 with upgrade prompt

---

### 3. Audit Service Integration (15 points)

#### Publish Logging
```python
# Verify this pattern:
await audit_service.log_action(
    action_type="episode_published",
    success=True,
    user_id=current_user.user_id,
    resource_type="episode",
    resource_id=episode_id,
    action_details={
        "podcast_id": episode.podcast_id,
        "episode_title": episode.title,
        "tier": user_tier,
        "admin_action": False
    },
    ip_address=request.client.host,
    user_agent=request.headers.get("User-Agent")
)
```

- [ ] Audit log created on successful publish
- [ ] Audit log includes all required fields
- [ ] IP address and user agent captured
- [ ] Tier information included in action_details

#### Unpublish Logging
- [ ] Audit log created on successful unpublish
- [ ] admin_action flag set correctly (true for admin, false for owner)
- [ ] original_owner_id included when admin unpublishes
- [ ] Reason field populated appropriately

**Test**: Check audit_logs table after publish/unpublish - entries should exist

---

### 4. Error Handling & Edge Cases (15 points)

#### Publish Endpoint Errors
- [ ] **404**: Episode not found
- [ ] **403**: Not owner
- [ ] **403**: Not Pro tier (with TIER_RESTRICTION)
- [ ] **400**: Episode status not "completed" (with INVALID_STATUS)
- [ ] **400**: Already published (idempotent, returns success)

#### Unpublish Endpoint Errors
- [ ] **404**: Episode not found
- [ ] **403**: Not owner and not admin
- [ ] **400**: Already unpublished (idempotent, returns success)

#### Access Control Errors
- [ ] **403**: Free user accessing private episode
- [ ] **200**: Free user accessing public episode
- [ ] **200**: Owner accessing private episode

#### Error Message Quality
- [ ] Error messages are clear and actionable
- [ ] Include error_code when applicable
- [ ] Include current_status for status errors
- [ ] Include current_tier for tier errors

**Test**: Trigger each error condition and verify response

---

### 5. Business Logic Correctness (10 points)

#### Publishing Logic
```python
# Verify sequence:
1. Fetch episode with podcast relationship
2. Check ownership (episode.podcast.user_id == current_user.user_id)
3. Check tier access (TierService.check_feature_access)
4. Check episode status (status == "completed")
5. Check if already published (idempotency)
6. Update: is_public = True, published_at = utcnow()
7. Commit database transaction
8. Log audit action
9. Return response
```

- [ ] All validation steps executed in correct order
- [ ] Database transaction committed before audit log
- [ ] published_at set to current timestamp on publish
- [ ] Idempotency check prevents duplicate work

#### Unpublishing Logic
```python
# Verify sequence:
1. Fetch episode with podcast relationship
2. Check authorization (owner OR admin)
3. Check if already unpublished (idempotency)
4. Update: is_public = False, published_at = NULL
5. Commit database transaction
6. Log audit action (with admin_action flag)
7. Return response
```

- [ ] Admin can unpublish without ownership
- [ ] published_at reset to NULL when unpublished
- [ ] admin_action flag calculated correctly

**Test**: Publish → verify is_public=true and published_at set → Unpublish → verify reset

---

### 6. Test Coverage & Quality (10 points)

#### Unit Tests
- [ ] **Publish endpoint**: 6+ test cases
  - Success (Pro user, completed episode)
  - Rejection (Free user)
  - Rejection (not owner)
  - Rejection (incomplete episode)
  - Idempotency (already published)
  - Not found (episode doesn't exist)

- [ ] **Unpublish endpoint**: 4+ test cases
  - Success (owner)
  - Success (admin, not owner)
  - Rejection (not owner, not admin)
  - Idempotency (already unpublished)

- [ ] **Access control**: 3+ test cases
  - Owner can access private episode
  - Free user can access public episode
  - Free user cannot access private episode

#### Integration Tests
- [ ] Full workflow with real database
- [ ] TierService integration tested
- [ ] AuditService integration tested
- [ ] Database transactions work correctly

#### Coverage Report
```bash
pytest --cov=app/api/v1/episodes --cov-report=term-missing
```

- [ ] Overall coverage ≥ 80%
- [ ] All new functions covered
- [ ] No untested error paths

**Test**: Run coverage report and verify ≥80%

---

## Code Review Scoring

```markdown
## F025 Backend Code Review

**Reviewer**: [Your Name]
**Date**: [Date]
**Branch**: feature/f025-backend-publishing-endpoints

### Score Breakdown

| Category | Score | Max | Notes |
|----------|-------|-----|-------|
| API Design & Contract | __/25 | 25 | [Comments] |
| Security & Access Control | __/25 | 25 | [Comments] |
| Audit Service Integration | __/15 | 15 | [Comments] |
| Error Handling | __/15 | 15 | [Comments] |
| Business Logic | __/10 | 10 | [Comments] |
| Test Coverage | __/10 | 10 | [Comments] |
| **TOTAL** | **__/100** | **100** | |

### Overall Assessment

**Recommendation**:
- [ ] ✅ **APPROVE** - Ready to merge (≥90, no critical issues)
- [ ] ⚠️ **APPROVE WITH CHANGES** - Minor fixes needed (80-89)
- [ ] ❌ **REQUEST CHANGES** - Must fix issues (<80 or critical issues)
- [ ] 🚫 **REJECT** - Major problems, redesign required (<60)

### Critical Issues (Must Fix)

1. [Issue description]
2. [Issue description]

### Non-Critical Issues (Should Fix)

1. [Issue description]
2. [Issue description]

### Suggestions (Nice-to-Have)

1. [Suggestion]
2. [Suggestion]
```

---

## Common Issues to Check

### Issue 1: Missing Tier Validation
**Symptom**: Free users can publish episodes

**Check**:
```python
# This should exist in publish_episode():
has_access = await tier_service.check_feature_access(
    user_id=current_user.user_id,
    feature="can_publish_publicly"
)
```

### Issue 2: Audit Log Not Created
**Symptom**: No entries in audit_logs table after publish

**Check**: Verify `audit_service.log_action()` called after successful publish

### Issue 3: Incorrect Access Control
**Symptom**: Free users can't access public episodes

**Check**:
```python
# Should allow: owner OR public
is_owner = (episode.podcast.user_id == current_user.user_id)
is_public = episode.is_public
if not (is_owner or is_public):
    raise HTTPException(status_code=403, ...)
```

### Issue 4: published_at Not Set
**Symptom**: published_at is NULL even after publishing

**Check**:
```python
episode.published_at = datetime.utcnow()
await db.commit()
```

### Issue 5: Admin Can't Unpublish
**Symptom**: Admin gets 403 when unpublishing other users' episodes

**Check**:
```python
is_owner = (episode.podcast.user_id == current_user.user_id)
is_admin = current_user.is_admin
if not (is_owner or is_admin):  # Should allow admin
    raise HTTPException(status_code=403, ...)
```

---

## Performance Review

Run these tests:

```bash
# 1. Test publish endpoint performance
time curl -X POST http://localhost:8000/api/v1/episodes/1/publish \
  -H "Authorization: Bearer $TOKEN"
# Should be < 100ms

# 2. Test get episode performance
time curl http://localhost:8000/api/v1/episodes/1 \
  -H "Authorization: Bearer $TOKEN"
# Should be < 50ms

# 3. Check database query efficiency
# Enable SQL logging and verify no N+1 queries
```

Expected performance:
- Publish/unpublish: <100ms
- Get episode: <50ms
- List episodes: <100ms (paginated)

---

## Security Review

### SQL Injection Test
```python
# Try to inject SQL in episode_id parameter
# Should be blocked by integer type validation
POST /episodes/1; DROP TABLE episodes;/publish
# Expected: 404 or 422 (validation error)
```

### Authorization Test
```python
# Try to publish episode owned by another user
# Expected: 403 Forbidden
```

### Rate Limiting Test
```bash
# Send 11 requests in 1 minute
for i in {1..11}; do
  curl -X POST http://localhost:8000/api/v1/episodes/1/publish \
    -H "Authorization: Bearer $TOKEN"
done
# 11th request should return 429 Too Many Requests
```

---

**Prompt Version**: 1.0
**Last Updated**: 2025-11-20
**Estimated Time**: 2-3 hours
