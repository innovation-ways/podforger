# F025 Backend Code Fix Prompt

**Feature**: Public/Private Episode Publishing Control
**Module**: Backend (FastAPI)
**Phase**: Code Fix (Post-Review)
**Related Docs**: `DD-F025-Backend.md`, `F025-Backend-Code-Review-Prompt.md`

---

## Instructions for AI Agent

You are fixing issues identified during the backend code review for F025. Address all issues while maintaining test coverage and following best practices.

---

## Common Issues and Fixes

### Issue 1: Missing Tier Validation

**Problem**: Free users can publish episodes (TierService not called).

**Symptoms**:
- Free user successfully publishes episode
- No tier check in publish_episode() function
- Tests for Free user rejection are failing

**Fix**:
```python
# Add this BEFORE updating episode.is_public
has_access = await tier_service.check_feature_access(
    user_id=current_user.user_id,
    feature="can_publish_publicly"
)

if not has_access:
    user_tier = await tier_service.get_user_tier(current_user.user_id)
    raise HTTPException(
        status_code=403,
        detail={
            "detail": "Publishing episodes requires a Pro subscription. Upgrade to Pro to publish.",
            "error_code": "TIER_RESTRICTION",
            "current_tier": user_tier,
            "required_tier": "pro",
            "upgrade_url": "/pricing"
        }
    )
```

**Verification**:
```bash
# Test as Free user (should fail)
pytest tests/unit/api/v1/test_episodes_publishing.py::TestPublishEndpoint::test_publish_rejected_free_user -v
```

---

### Issue 2: Audit Log Not Created

**Problem**: No audit log entries after publish/unpublish.

**Symptoms**:
- audit_logs table is empty after operations
- audit_service.log_action() not called
- Tests for audit logging failing

**Fix**:
```python
# Add this AFTER database commit, BEFORE return
await audit_service.log_action(
    action_type="episode_published",  # or "episode_unpublished"
    success=True,
    user_id=current_user.user_id,
    resource_type="episode",
    resource_id=episode_id,
    action_details={
        "podcast_id": episode.podcast_id,
        "episode_title": episode.title,
        "tier": user_tier,  # For publish
        "admin_action": is_admin_action  # For unpublish
    },
    ip_address=request.client.host,
    user_agent=request.headers.get("User-Agent")
)
```

**Verification**:
```bash
# Check audit_logs table
docker compose exec postgres psql -U podforger -d podforger -c "
SELECT action_type, user_id, resource_type, resource_id, action_details
FROM audit_logs
WHERE action_type IN ('episode_published', 'episode_unpublished')
ORDER BY created_at DESC
LIMIT 5;
"
```

---

### Issue 3: Incorrect Access Control Logic

**Problem**: Free users can't access public episodes OR private episodes are accessible by non-owners.

**Symptoms**:
- 403 error when Free user tries to access public episode
- 200 OK when non-owner accesses private episode
- Access control logic is inverted or incomplete

**Fix**:
```python
# In get_episode() function:

# Fetch episode (existing code)
episode = result.scalar_one_or_none()
if not episode:
    raise HTTPException(status_code=404, detail="Episode not found")

# CORRECT access control logic
is_owner = (episode.podcast.user_id == current_user.user_id)
is_public = episode.is_public

# Allow access if owner OR public
if not (is_owner or is_public):
    raise HTTPException(
        status_code=403,
        detail="You do not have permission to access this episode"
    )

# Return episode data
return EpisodeResponse.from_orm(episode)
```

**Common Mistakes**:
```python
# WRONG: Only checks owner (blocks public access)
if episode.podcast.user_id != current_user.user_id:
    raise HTTPException(status_code=403, ...)

# WRONG: AND instead of OR (too restrictive)
if not (is_owner and is_public):
    raise HTTPException(status_code=403, ...)

# CORRECT: OR operator (owner OR public)
if not (is_owner or is_public):
    raise HTTPException(status_code=403, ...)
```

**Verification**:
```bash
# Test Free user accessing public episode (should succeed)
pytest tests/unit/api/v1/test_episodes_publishing.py::TestGetEpisodeAccessControl::test_free_user_can_access_public_episode -v

# Test Free user accessing private episode (should fail with 403)
pytest tests/unit/api/v1/test_episodes_publishing.py::TestGetEpisodeAccessControl::test_free_user_cannot_access_private_episode -v
```

---

### Issue 4: published_at Not Set or Reset

**Problem**: published_at remains NULL after publishing OR not reset to NULL after unpublishing.

**Symptoms**:
- Episode.published_at is NULL even when is_public = true
- Episode.published_at still has timestamp when is_public = false
- Database constraint violations

**Fix for Publish**:
```python
# In publish_episode(), BEFORE commit:
episode.is_public = True
episode.published_at = datetime.utcnow()  # CRITICAL: Set timestamp
await db.commit()
await db.refresh(episode)
```

**Fix for Unpublish**:
```python
# In unpublish_episode(), BEFORE commit:
episode.is_public = False
episode.published_at = None  # CRITICAL: Reset to NULL
await db.commit()
await db.refresh(episode)
```

**Verification**:
```bash
# Check database directly
docker compose exec postgres psql -U podforger -d podforger -c "
SELECT episode_id, is_public, published_at
FROM episodes
WHERE episode_id = 1;
"
# After publish: is_public = true, published_at should have timestamp
# After unpublish: is_public = false, published_at should be NULL
```

---

### Issue 5: Admin Cannot Unpublish

**Problem**: Admin gets 403 when trying to unpublish other users' episodes.

**Symptoms**:
- Admin user receives "permission denied" error
- Only owners can unpublish
- admin_action flag not being set

**Fix**:
```python
# In unpublish_episode():

# Fetch episode (existing code)
episode = result.scalar_one_or_none()
if not episode:
    raise HTTPException(status_code=404, detail="Episode not found")

# CORRECT authorization check (owner OR admin)
is_owner = (episode.podcast.user_id == current_user.user_id)
is_admin = current_user.is_admin  # Check if user has admin role

if not (is_owner or is_admin):  # Allow BOTH owner and admin
    raise HTTPException(
        status_code=403,
        detail="You do not have permission to unpublish this episode"
    )

# Calculate admin_action flag for audit log
is_admin_action = not is_owner  # True if admin unpublishing, False if owner

# ... update episode ...

# Include in audit log
action_details = {
    "podcast_id": episode.podcast_id,
    "episode_title": episode.title,
    "admin_action": is_admin_action,
    "reason": "Admin moderation" if is_admin_action else "User requested",
}

if is_admin_action:
    action_details["original_owner_id"] = episode.podcast.user_id
```

**Verification**:
```bash
# Test admin unpublishing other user's episode
pytest tests/unit/api/v1/test_episodes_publishing.py::TestUnpublishEndpoint::test_unpublish_success_admin -v
```

---

### Issue 6: Error Responses Don't Match Spec

**Problem**: Error responses missing required fields or have wrong format.

**Symptoms**:
- Error doesn't include error_code
- TIER_RESTRICTION error missing upgrade_url
- Status error missing current_status
- Tests expecting specific error format are failing

**Fix for Tier Restriction**:
```python
raise HTTPException(
    status_code=403,
    detail={
        "detail": "Publishing episodes requires a Pro subscription. Upgrade to Pro to publish.",
        "error_code": "TIER_RESTRICTION",  # Required
        "current_tier": user_tier,  # Required
        "required_tier": "pro",  # Required
        "upgrade_url": "/pricing"  # Required
    }
)
```

**Fix for Invalid Status**:
```python
raise HTTPException(
    status_code=400,
    detail={
        "detail": f"Only completed episodes can be published. Current status: {episode.status}",
        "error_code": "INVALID_STATUS",  # Required
        "current_status": episode.status  # Required
    }
)
```

**Verification**:
```bash
# Check error response format
curl -X POST http://localhost:8000/api/v1/episodes/1/publish \
  -H "Authorization: Bearer $FREE_USER_TOKEN" | jq

# Should include: detail, error_code, current_tier, required_tier, upgrade_url
```

---

### Issue 7: Missing Type Hints

**Problem**: Type hints missing or incorrect, causing mypy errors.

**Symptoms**:
- `mypy app/api/v1/episodes.py` fails
- IDE shows type warnings
- Return types not specified

**Fix**:
```python
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy.ext.asyncio import AsyncSession

# CORRECT function signature with all type hints
async def publish_episode(
    episode_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tier_service: TierService = Depends(get_tier_service),
    audit_service: AuditService = Depends(get_audit_service),
) -> EpisodePublishResponse:  # Return type required
    """Publish episode publicly."""
    ...
```

**Verification**:
```bash
cd backend
mypy app/api/v1/episodes.py
# Should show: Success: no issues found
```

---

### Issue 8: Test Coverage Below 80%

**Problem**: Overall test coverage is below 80% requirement.

**Symptoms**:
- `pytest --cov` shows coverage <80%
- Some functions have no tests
- Error paths not tested

**Fix Strategy**:
1. **Identify untested code**:
```bash
pytest --cov=app/api/v1/episodes --cov-report=term-missing
# Look for lines marked with "!!!!!" (missing coverage)
```

2. **Add missing tests** for:
- Error paths (404, 403, 400)
- Edge cases (already published/unpublished)
- Integration scenarios (TierService, AuditService)

3. **Example missing test**:
```python
@pytest.mark.asyncio
async def test_publish_episode_not_found(mock_db, pro_user):
    """Test 404 when episode doesn't exist."""
    mock_db.execute.return_value.scalar_one_or_none.return_value = None

    with pytest.raises(HTTPException) as exc_info:
        await publish_episode(
            episode_id=999,
            request=MagicMock(),
            db=mock_db,
            current_user=pro_user,
            tier_service=AsyncMock(),
            audit_service=AsyncMock()
        )

    assert exc_info.value.status_code == 404
```

**Verification**:
```bash
pytest --cov=app/api/v1/episodes --cov-report=html
# Open htmlcov/index.html to see coverage report
# Should be ≥80%
```

---

### Issue 9: Idempotency Not Working

**Problem**: Publishing already-published episode throws error instead of returning success.

**Symptoms**:
- 400 error when publishing already-public episode
- Test for idempotency failing
- No check for current state before updating

**Fix**:
```python
# In publish_episode(), BEFORE updating database:

# Idempotency check
if episode.is_public:
    return EpisodePublishResponse(
        episode_id=episode.episode_id,
        is_public=True,
        published_at=episode.published_at,
        message="Episode is already published"
    )

# Only update if not already published
episode.is_public = True
episode.published_at = datetime.utcnow()
await db.commit()
```

**Same for Unpublish**:
```python
# Idempotency check
if not episode.is_public:
    return EpisodePublishResponse(
        episode_id=episode.episode_id,
        is_public=False,
        published_at=None,
        message="Episode is already unpublished"
    )
```

**Verification**:
```bash
# Publish twice (second should succeed with "already published" message)
pytest tests/unit/api/v1/test_episodes_publishing.py::TestPublishEndpoint::test_publish_idempotent_already_published -v
```

---

## Fix Verification Checklist

After fixing all issues:

```bash
cd backend

# 1. All unit tests pass
pytest tests/unit/api/v1/test_episodes_publishing.py -v
echo "✓ Unit tests pass"

# 2. All integration tests pass
pytest tests/integration/api/v1/test_episodes_publishing_integration.py -v
echo "✓ Integration tests pass"

# 3. Coverage ≥ 80%
pytest --cov=app/api/v1/episodes --cov-report=term-missing | grep "TOTAL"
echo "✓ Coverage ≥ 80%"

# 4. Type checking passes
mypy app/api/v1/episodes.py
echo "✓ Type checking passes"

# 5. Linting passes
ruff check app/api/v1/episodes.py
echo "✓ Linting passes"

# 6. Manual API test
# Start backend: docker compose up backend
# Test publish: curl -X POST http://localhost:8000/api/v1/episodes/1/publish -H "Authorization: Bearer $PRO_TOKEN"
echo "✓ Manual API test passed"
```

---

## Git Workflow After Fixes

```bash
# Stage fixes
git add backend/app/api/v1/episodes.py
git add backend/tests/unit/api/v1/test_episodes_publishing.py
git add backend/tests/integration/api/v1/test_episodes_publishing_integration.py

# Commit with descriptive message
git commit -m "fix(backend): Address F025 code review issues

Fixed issues:
- Added TierService validation for Pro tier check
- Added AuditService logging for publish/unpublish actions
- Fixed access control logic (owner OR public)
- Fixed published_at setting and resetting
- Added admin authorization for unpublish
- Fixed error response formats (error_code, upgrade_url)
- Added missing type hints
- Increased test coverage to 85%
- Fixed idempotency for publish/unpublish

All tests pass:
✓ 16+ unit tests passing
✓ 3+ integration tests passing
✓ 85% code coverage (exceeds 80% requirement)
✓ Type checking passes (mypy)
✓ Linting passes (ruff)

Related: F025 Public/Private Episode Publishing Control"

# Push changes
git push origin feature/f025-backend-publishing-endpoints

# Request re-review
# Comment on PR: "All code review issues addressed. Ready for re-review."
```

---

**Prompt Version**: 1.0
**Last Updated**: 2025-11-20
**Estimated Time**: 1-3 hours
