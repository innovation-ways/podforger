# F105 Code Review Prompt

**Feature**: Caster Profile Picture Refactor - Code Review
**Design Document**: `docs/design/DD-F105-Caster-Profile-Picture-Refactor.md`
**Workflow**: Workflow A - Full Pipeline

---

## Review Context

You are reviewing the implementation of F105 - Caster Profile Picture Refactor. This feature:
1. Adds `profile_pic` column to `casters` and `casters_ref` tables
2. Removes unused binary columns (`avatar`, `avatar_content_type`, `voice_sample`, `voice_sample_content_type`)
3. Updates API endpoints to redirect to static files instead of serving binary data
4. Updates frontend to use the new `profilePic` field

**Review against the design document and implementation prompts.**

---

## Review Severity Levels

### CRITICAL (Must Fix Before Merge)
- Security vulnerabilities
- Data loss potential
- Breaking changes without migration
- Missing database migration
- Test coverage < 85%
- API endpoint mismatch

### HIGH (Should Fix Before Merge)
- Missing documentation updates
- Performance issues
- Error handling gaps

### MEDIUM (Should Fix, Can Defer)
- Code style inconsistencies
- Missing edge case tests

### LOW (Nice to Have)
- Variable naming suggestions
- Code comment improvements

---

## Review Checklists

### 1. Database Migration Verification

**File**: `backend/alembic/versions/2026_01_05_1000_f105_caster_profile_pic_refactor.py`

- [ ] Migration file exists with correct naming convention
- [ ] `upgrade()` function is complete:
  - [ ] Adds `profile_pic` to `casters` table
  - [ ] Adds `profile_pic` to `casters_ref` table
  - [ ] Drops `avatar` from `casters`
  - [ ] Drops `avatar_content_type` from `casters`
  - [ ] Drops `avatar` from `casters_ref`
  - [ ] Drops `avatar_content_type` from `casters_ref`
  - [ ] Drops `voice_sample` from `casters_ref`
  - [ ] Drops `voice_sample_content_type` from `casters_ref`
  - [ ] Drops CHECK constraints
- [ ] `downgrade()` function is complete and reversible
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)

**Auto-Fail Criteria**:
- Migration exists but `docs/db_datamodel.md` not updated
- Migration missing `downgrade()` function
- Columns dropped without adding `profile_pic` first

---

### 2. Model Changes Verification

**Files**: `backend/app/models/caster.py`, `backend/app/models/caster_ref.py`

#### Caster Model
- [ ] `profile_pic` field added correctly:
  ```python
  profile_pic: Mapped[str | None] = mapped_column(String(255), nullable=True)
  ```
- [ ] `avatar` field REMOVED
- [ ] `avatar_content_type` field REMOVED
- [ ] `has_profile_pic` property added and works correctly
- [ ] No references to removed fields in the model

#### CasterRef Model
- [ ] `profile_pic` field added correctly
- [ ] `avatar` field REMOVED
- [ ] `avatar_content_type` field REMOVED
- [ ] `voice_sample` field REMOVED
- [ ] `voice_sample_content_type` field REMOVED
- [ ] `has_avatar` property updated to check `profile_pic`
- [ ] `has_voice_sample` property updated to check file existence
- [ ] No references to removed fields

**Auto-Fail Criteria**:
- Fields removed but not replaced with `profile_pic`
- Properties reference non-existent fields

---

### 3. Schema Changes Verification

**File**: `backend/app/schemas/caster.py`

- [ ] `profilePic` field added to response schemas
- [ ] No `avatar` or `avatarContentType` fields in schemas
- [ ] Field types are correct (`str | None`)
- [ ] Pydantic validation works correctly

---

### 4. Service Changes Verification

**File**: `backend/app/services/caster_reference_service.py`

- [ ] `get_caster_avatar()` returns `profile_pic` filename (not binary)
- [ ] `get_caster_voice_sample()` reads from file system:
  - [ ] Uses `get_voice_sample_path()` to find file
  - [ ] Reads file content correctly
  - [ ] Returns correct content type based on extension
  - [ ] Handles file not found error
- [ ] `build_caster_response()` includes `profilePic` field
- [ ] `has_avatar` check uses `profile_pic` (not binary)
- [ ] `has_voice_sample` check uses file existence
- [ ] No references to removed DB fields

**Auto-Fail Criteria**:
- Service still references binary `avatar` or `voice_sample` columns
- File reading has security vulnerabilities (path traversal)

---

### 5. API Endpoint Verification

**Files**: `backend/app/api/v1/casters.py`, `backend/app/api/v1/podcast_wizard.py`

#### GET /api/v1/casters/{caster_id}/avatar
- [ ] Returns `RedirectResponse` (not binary stream)
- [ ] Status code is 307 (Temporary Redirect)
- [ ] Redirect priority correct:
  1. Caster's own `profile_pic`
  2. Caster ref's `profile_pic`
  3. Default avatar
- [ ] Cache-Control headers set correctly
- [ ] 404 for non-existent caster

#### GET /api/v1/podcasts/casters/references/{caster_ref_id}/avatar
- [ ] Returns `RedirectResponse` (not binary stream)
- [ ] Status code is 307
- [ ] Redirects to `profile_pic` or default
- [ ] Cache-Control headers set

#### GET /api/v1/podcasts/casters/references/{caster_ref_id}/voice-sample
- [ ] Reads from file system (not DB)
- [ ] Streams file content correctly
- [ ] Correct content type header
- [ ] 404 if file not found
- [ ] No security vulnerabilities

**Auto-Fail Criteria**:
- Endpoint still serves binary from database
- Missing authentication where required
- Path traversal vulnerability in file serving

---

### 6. Test Coverage Verification

#### Unit Tests
- [ ] `test_caster_reference_service.py` updated:
  - [ ] Tests `build_caster_response` with `profilePic`
  - [ ] Tests `has_avatar` with `profile_pic`
  - [ ] Tests `get_caster_voice_sample` from file
- [ ] `test_caster_schema.py` updated:
  - [ ] Tests `profilePic` field exists
  - [ ] Tests no `avatar` fields

#### Integration Tests
- [ ] `test_casters_user_api.py` updated:
  - [ ] Tests avatar redirect (307)
  - [ ] Tests fallback to default
- [ ] `test_caster_ref_model.py` updated:
  - [ ] Tests `profile_pic` column
  - [ ] Tests `has_profile_pic` property

#### Test Coverage
- [ ] Overall coverage ≥ 85%
- [ ] New code coverage ≥ 90%
- [ ] All tests pass

**Auto-Fail Criteria**:
- Test coverage < 85%
- Any tests failing
- Critical paths not tested

---

### 7. Frontend Verification

#### Utility Function
**File**: `frontend/lib/utils/caster-image.ts`
- [ ] `getCasterImageUrl()` function correct
- [ ] `DEFAULT_CASTER_AVATAR` constant correct
- [ ] `isValidCasterImageFilename()` prevents path traversal
- [ ] Unit tests cover edge cases

#### Components
- [ ] `CasterDisplayCard.tsx` uses `profilePic` correctly
- [ ] Fallback to API endpoint works
- [ ] Error handling falls back to default
- [ ] `CasterSelectorDialog.tsx` updated
- [ ] `CasterPopover.tsx` updated

#### Admin Components
- [ ] `CasterEdit.tsx` has `profilePic` field
- [ ] `CasterShow.tsx` displays profile pic
- [ ] `CasterList.tsx` shows avatar thumbnail

#### Types
- [ ] TypeScript types include `profilePic`
- [ ] No type errors (`npm run type-check`)

---

### 8. Documentation Verification

**Files to Check**:
- [ ] `docs/db_datamodel.md` updated:
  - [ ] `casters` table shows `profile_pic`, removed fields
  - [ ] `casters_ref` table shows `profile_pic`, removed fields
  - [ ] Notes updated about storage pattern
- [ ] Migration file has clear comments

**Auto-Fail Criteria**:
- `docs/db_datamodel.md` not updated with schema changes

---

### 9. Security Verification

- [ ] No path traversal vulnerabilities in file serving
- [ ] Filename validation prevents malicious input
- [ ] No hardcoded secrets
- [ ] Static files served safely by Next.js
- [ ] `bandit` scan passes

---

### 10. Performance Verification

- [ ] No N+1 queries introduced
- [ ] Cache-Control headers correct:
  - [ ] Profile pics: `max-age=86400` (1 day)
  - [ ] Default avatar: `max-age=604800` (1 week)
- [ ] File reading efficient (streaming for large files)

---

## Review Decision Matrix

### PASS Criteria
- ZERO CRITICAL issues
- ZERO HIGH issues (or all documented and approved)
- Test coverage ≥ 85%
- All checklists complete

### FAIL Criteria
- Any CRITICAL issue
- Any unresolved HIGH issue
- Test coverage < 85%
- Documentation not updated

---

## Output Requirements

Generate a code review report at `docs/reports/F105-code-review-report.md` containing:

1. **Summary**: PASS or FAIL decision
2. **Files Reviewed**: List all files reviewed
3. **Issues Found**: Categorized by severity
4. **Checklist Results**: Status of each checklist item
5. **Test Coverage**: Coverage report summary
6. **Recommendations**: Any suggestions for improvement
7. **Required Fixes**: List of issues that must be fixed before merge

### Report Template

```markdown
# F105 Code Review Report

**Feature**: Caster Profile Picture Refactor
**Review Date**: YYYY-MM-DD
**Reviewer**: AI Code Reviewer Agent
**Decision**: PASS / FAIL

## Summary

[1-2 paragraph summary of review findings]

## Files Reviewed

### Backend
- [ ] `backend/alembic/versions/2026_01_05_1000_f105_caster_profile_pic_refactor.py`
- [ ] `backend/app/models/caster.py`
- [ ] `backend/app/models/caster_ref.py`
- [ ] `backend/app/schemas/caster.py`
- [ ] `backend/app/services/caster_reference_service.py`
- [ ] `backend/app/api/v1/casters.py`
- [ ] `backend/app/api/v1/podcast_wizard.py`
- [ ] Test files...

### Frontend
- [ ] `frontend/lib/utils/caster-image.ts`
- [ ] `frontend/components/podcasts/CasterDisplayCard.tsx`
- [ ] Admin components...

### Documentation
- [ ] `docs/db_datamodel.md`

## Issues Found

### CRITICAL
[List or "None"]

### HIGH
[List or "None"]

### MEDIUM
[List or "None"]

### LOW
[List or "None"]

## Checklist Results

### Database Migration: [PASS/FAIL]
[Details]

### Model Changes: [PASS/FAIL]
[Details]

### API Endpoints: [PASS/FAIL]
[Details]

### Test Coverage: [PASS/FAIL]
- Overall: XX%
- New code: XX%

### Documentation: [PASS/FAIL]
[Details]

## Required Fixes Before Merge

[Numbered list of required fixes, or "None - ready to merge"]

## Recommendations

[Optional improvements for future consideration]
```

---

**Document End**
