# Agent Launch Prompts: F025-Part2 - Episode Publishing Control (Backend API & Business Logic)

**Feature**: F025-Part2 - Backend API & Business Logic
**Purpose**: Copy-paste ready prompts for AI agents

---

## 1. Launch Developer Agent

**Prerequisites**: F025-Part1 MUST BE COMPLETE (database schema).

```
You are an AI Developer Agent implementing feature F025-Part2 (Episode Publishing Control - Backend API & Business Logic).

**Design Document**: docs/design/F025-Part2-Backend-API-Business-Logic.md
**Implementation Prompt**: docs/prompts/F025-Part2-implementation-prompt.md

**CRITICAL**: Before starting, verify Part 1 is complete:
```bash
alembic current | grep f025_part1
psql -U postgres -d podforger -c "\d episodes" | grep is_public
psql -U postgres -d podforger -c "\d users" | grep subscription_tier
```

If checks fail, STOP and complete Part 1 first.

**What you're implementing**:
1. EpisodeVisibilityService (business logic)
2. PATCH /api/v1/episodes/{id}/visibility endpoint
3. Update GET /api/v1/episodes (add visibility filter)
4. Update GET /api/v1/community/episodes (only public)
5. Update GET /api/v1/episodes/{id} (privacy check)
6. Request/response schemas
7. Comprehensive tests (55+ tests, 85%+ coverage)

**Critical requirements**:
- ✅ TDD: Write tests BEFORE implementation
- ✅ Pro tier gating: Free users cannot make episodes public
- ✅ Ownership checks: Only owner can modify
- ✅ Privacy checks: Private episodes only visible to owner
- ✅ Clear error messages with upgrade path
- ✅ Test coverage ≥ 85%
- ✅ All tests passing

**Deliverables**:
1. backend/app/services/episode_visibility_service.py
2. backend/app/api/v1/episode_visibility.py
3. Updated backend/app/api/v1/episodes.py
4. Updated backend/app/api/v1/community.py
5. backend/app/schemas/episode_visibility.py
6. 30+ service tests
7. 25+ API tests
8. Updated docs/api-design.md
9. Implementation report

When complete, generate report in:
docs/reports/F025-Part2-implementation-report.md
```

---

## 2. Launch Code Reviewer Agent

```
You are an AI Code Reviewer Agent reviewing feature F025-Part2 (Episode Publishing Control - Backend API & Business Logic).

**Design Document**: docs/design/F025-Part2-Backend-API-Business-Logic.md
**Review Prompt**: docs/prompts/F025-Part2-review-prompt.md
**Implementation Report**: docs/reports/F025-Part2-implementation-report.md

Review the implemented code using 7-stage systematic review:

1. ⚠️ **Service Layer** (CRITICAL)
   - Business logic correct
   - Permission checks implemented
   - 30+ unit tests passing

2. ⚠️ **API Layer** (CRITICAL)
   - Endpoint implemented
   - Existing endpoints updated
   - 25+ integration tests passing

3. ⚠️ **TDD Compliance** (CRITICAL)
   - Tests written before implementation
   - Coverage ≥ 85%
   - All tests passing

4. ⚠️ **Security** (CRITICAL)
   - Authentication required
   - Pro tier gating enforced
   - Ownership checks enforced
   - Privacy checks enforced
   - Error messages don't leak info

5. **Performance**
   - Indexes used
   - No N+1 queries
   - Pagination implemented

6. **Documentation**
   - docs/api-design.md updated
   - Docstrings present

7. **Observability**
   - Structured logging
   - No sensitive data logged

**Review Criteria**:
- **PASS**: Zero CRITICAL, zero HIGH, coverage ≥ 85%, docs updated
- **FAIL**: Any CRITICAL or HIGH issues

**Focus on security**:
- ❌ Can free users bypass Pro tier check?
- ❌ Can non-owners modify episodes?
- ❌ Can non-owners view private episodes?
- ❌ Do error messages leak sensitive info?

Generate review report in:
docs/reports/F025-Part2-code-review-report.md
```

---

## 3. Launch Fixer Agent

```
You are an AI Fixer Agent resolving code review issues for F025-Part2.

**Failed Code Review Report**: docs/reports/F025-Part2-code-review-report.md

Fix all CRITICAL and HIGH issues:

**Common fixes**:

1. **Pro Tier Bypass** (CRITICAL):
```python
# Add this check
if is_public and not user.is_pro:
    raise HTTPException(
        status_code=403,
        detail="Upgrading to Pro tier is required",
        headers={"X-Required-Tier": "pro", "X-Current-Tier": user.subscription_tier}
    )
```

2. **Missing Ownership Check** (CRITICAL):
```python
# Add before allowing modify
if episode.podcast.user_id != user.user_id:
    raise HTTPException(403, "Permission denied")
```

3. **Privacy Leak** (CRITICAL):
```python
# Wrong
if not episode.is_public:
    raise HTTPException(403, "Episode is private")

# Right
if not episode.is_public and user.user_id != episode.podcast.user_id:
    raise HTTPException(404, "Episode not found")
```

4. **Community Endpoint Returns Private** (CRITICAL):
```python
# Enforce in query
.where(Episode.is_public == True)
```

After fixing, re-run all tests and request new code review.
```

---

## Quick Reference

### Verification Commands

**Before launching agents**:
```bash
cd /home/user/podforger/backend
source venv/bin/activate
alembic current  # Verify Part 1 migration applied
```

**After Developer Agent**:
```bash
pytest backend/tests/unit/services/test_episode_visibility_service.py -v
pytest backend/tests/integration/test_episode_visibility_api.py -v
pytest --cov=backend/app/services/episode_visibility_service --cov-report=term-missing
pytest --cov=backend/app/api/v1/episode_visibility --cov-report=term-missing
ruff check backend/app/services/ backend/app/api/
```

**After Code Reviewer Agent**:
```bash
cat docs/reports/F025-Part2-code-review-report.md | grep "Review Status"
```

---

## Success Criteria

**Part 2 is DONE when**:

✅ Service layer implemented
✅ API endpoints implemented
✅ 55+ tests passing (30 service + 25 API)
✅ Test coverage ≥ 85%
✅ Code review PASSED
✅ docs/api-design.md updated
✅ No CRITICAL or HIGH issues

**Then proceed to Part 3** (Frontend Integration).

---

**Launch Developer Agent to begin!** 🚀
