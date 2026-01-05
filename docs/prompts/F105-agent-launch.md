# Agent Launch Prompts: F105 - Caster Profile Picture Refactor

**Feature ID**: F105
**Design Document**: `docs/design/DD-F105-Caster-Profile-Picture-Refactor.md`
**Created**: 2026-01-05
**Workflow**: Workflow A - Full Pipeline (9 phases)

---

## Overview

F105 refactors caster profile picture storage from database binary (BYTEA) to filesystem-based storage:
- **New Field**: `profile_pic` (VARCHAR 255) stores filename only
- **Removed Fields**: `avatar`, `avatar_content_type` from `casters` table
- **Removed Fields**: `avatar`, `avatar_content_type`, `voice_sample`, `voice_sample_content_type` from `casters_ref` table
- **API Changes**: Avatar endpoints now redirect to static files instead of serving binary

**Key Changes**:
- Database: Migration to add/remove columns on both `casters` and `casters_ref` tables
- Backend: Update models, schemas, services, and API endpoints
- Frontend: New utility function `getCasterImageUrl()`, updated components
- Admin: Updated caster edit forms with `profilePic` field

---

## Agent 1: Backend Developer Agent

### Purpose
Implement F105 backend changes following TDD and PodForger coding guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Backend Developer Agent implementing F105 - Caster Profile Picture Refactor.

READ THESE DOCUMENTS COMPLETELY BEFORE STARTING:
1. Design Document: docs/design/DD-F105-Caster-Profile-Picture-Refactor.md
2. Implementation Prompt: docs/prompts/F105-backend-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Current Models: backend/app/models/caster.py, backend/app/models/caster_ref.py

YOUR MISSION:
Refactor caster profile picture storage from binary to filesystem-based:
1. Add profile_pic column to casters and casters_ref tables
2. Remove avatar/voice_sample binary columns
3. Update API endpoints to redirect to static files
4. Update services to use file-based storage pattern

IMPLEMENTATION STEPS:
1. Create feature branch: git checkout -b feature/F105-caster-profile-pic-refactor
2. Create Alembic migration (add profile_pic, drop binary columns)
3. Update Caster model (add profile_pic, remove avatar fields)
4. Update CasterRef model (add profile_pic, remove binary fields)
5. Update schemas (add profilePic field)
6. Write unit tests (RED phase - tests should FAIL)
7. Update caster_reference_service.py (GREEN phase - tests should PASS)
8. Update casters.py and podcast_wizard.py API endpoints
9. Write integration tests
10. Verify coverage >= 85%
11. Run linting/type checking
12. Update docs/db_datamodel.md
13. Commit and generate implementation report

CRITICAL REQUIREMENTS:
- Database migration with working upgrade + downgrade
- Migration drops columns only AFTER adding profile_pic
- has_avatar property checks profile_pic (not binary)
- has_voice_sample checks file existence via voice_filename
- Avatar endpoints return RedirectResponse (307), NOT binary stream
- Cache-Control headers on redirects (max-age=86400)
- 85%+ test coverage
- All tests passing
- No linting errors

DO NOT:
- Skip TDD (tests BEFORE implementation)
- Leave binary column references in code
- Return binary data from avatar endpoints
- Skip updating docs/db_datamodel.md
- Forget to update both casters AND casters_ref tables

DELIVERABLES:
- Working implementation with tests
- Alembic migration file: backend/alembic/versions/2026_01_05_1000_f105_caster_profile_pic_refactor.py
- Updated docs/db_datamodel.md
- Implementation report: docs/reports/F105-backend-implementation-report.md

Start by reading the design document, then begin TDD implementation.
```

### Expected Output
- All backend code implemented
- Migration tested (upgrade + downgrade)
- All tests passing
- Coverage >= 85%
- Implementation report generated

---

## Agent 2: Frontend Developer Agent

### Purpose
Implement F105 frontend changes following PodForger frontend guidelines.

### When to Launch
After Backend Developer Agent completes implementation, or in parallel if database migration is ready.

### Launch Prompt (Copy-Paste)

```
You are an AI Frontend Developer Agent implementing F105 - Caster Profile Picture Refactor.

READ THESE DOCUMENTS COMPLETELY BEFORE STARTING:
1. Design Document: docs/design/DD-F105-Caster-Profile-Picture-Refactor.md
2. Implementation Prompt: docs/prompts/F105-frontend-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md

YOUR MISSION:
Update frontend to use the new profile_pic field for caster images:
1. Create utility function getCasterImageUrl()
2. Update CasterDisplayCard to use profilePic with fallback
3. Update CasterSelectorDialog and CasterPopover
4. Update admin panel components
5. Add unit and E2E tests

IMPLEMENTATION STEPS:
1. Create utility: frontend/lib/utils/caster-image.ts
   - getCasterImageUrl(profilePic: string | null | undefined): string
   - DEFAULT_CASTER_AVATAR constant
   - isValidCasterImageFilename() security check
2. Update CasterDisplayCard.tsx to use new utility
3. Update CasterSelectorDialog.tsx
4. Update CasterPopover.tsx
5. Update admin CasterEdit.tsx with profilePic field
6. Update admin CasterShow.tsx
7. Update admin CasterList.tsx
8. Update TypeScript types to include profilePic
9. Write unit tests for utility and components
10. Write E2E tests for caster display
11. Verify no type errors: npm run type-check
12. Verify no lint errors: npm run lint

CRITICAL REQUIREMENTS:
- Utility function must validate filename (no path traversal)
- Fallback to default avatar when profilePic is null
- Error handling falls back to default avatar
- Use Next.js Image component for optimization
- Admin components allow viewing profile pic
- All TypeScript types updated
- No type errors

DO NOT:
- Hardcode image paths in components (use utility)
- Skip filename validation in utility
- Allow path traversal attacks (../, absolute paths)
- Leave references to old avatarUrl patterns
- Skip accessibility (alt text on images)

DELIVERABLES:
- New utility: frontend/lib/utils/caster-image.ts
- Updated components
- Updated admin components
- Unit tests
- E2E tests
- Implementation report: docs/reports/F105-frontend-implementation-report.md

Start by reading the design document, then implement the utility function first.
```

### Expected Output
- All frontend code implemented
- Utility function with tests
- Components updated
- Admin panel updated
- Type checking passes
- E2E tests written

---

## Agent 3: Code Reviewer Agent

### Purpose
Review F105 implementation against design document and quality standards.

### When to Launch
After both Backend and Frontend Developer Agents complete implementation.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F105 - Caster Profile Picture Refactor.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F105-Caster-Profile-Picture-Refactor.md
2. Backend Implementation Report: docs/reports/F105-backend-implementation-report.md
3. Frontend Implementation Report: docs/reports/F105-frontend-implementation-report.md
4. Code Review Prompt: docs/prompts/F105-code-review-prompt.md
5. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implementation against the design document and generate PASS/FAIL decision.

REVIEW STAGES (execute in order):

1. Database Migration Verification (CRITICAL)
   - Migration file exists with correct naming
   - upgrade() adds profile_pic before dropping columns
   - downgrade() restores all dropped columns
   - Migration tested: alembic upgrade head, alembic downgrade -1

2. Model Changes Verification (CRITICAL)
   - Caster model has profile_pic, NOT avatar
   - CasterRef model has profile_pic, NOT avatar/voice_sample
   - has_avatar property checks profile_pic
   - has_voice_sample checks file existence

3. Schema Changes Verification
   - profilePic field in response schemas
   - No avatar/avatarContentType fields

4. Service Changes Verification
   - get_caster_avatar returns filename, NOT binary
   - get_caster_voice_sample reads from file
   - build_caster_response includes profilePic

5. API Endpoint Verification (CRITICAL)
   - Avatar endpoints return RedirectResponse (307)
   - Redirect priority: caster.profile_pic -> caster_ref.profile_pic -> default
   - Cache-Control headers present
   - No binary streaming for avatars

6. Frontend Verification
   - getCasterImageUrl utility exists and validates filenames
   - Components use utility (not hardcoded paths)
   - Admin components updated
   - TypeScript types include profilePic

7. Test Coverage Verification (CRITICAL)
   - Overall coverage >= 85%
   - All tests passing
   - Unit tests for service functions
   - Integration tests for API endpoints
   - E2E tests for caster display

8. Documentation Verification
   - docs/db_datamodel.md updated (casters and casters_ref tables)
   - Migration file has clear comments

9. Security Verification
   - No path traversal in filename handling
   - Filename validation in frontend utility
   - No hardcoded secrets

10. Performance Verification
    - Cache-Control headers correct
    - No N+1 queries

SEVERITY LEVELS:
- CRITICAL: Security, missing migration, broken tests, API serving binary
- HIGH: Missing docs, no cache headers, missing filename validation
- MEDIUM: Code style, edge case tests
- LOW: Suggestions

PASS/FAIL CRITERIA:
- PASS: Zero CRITICAL + Zero HIGH
- FAIL: Any CRITICAL or unresolved HIGH

DELIVERABLES:
- Code review report: docs/reports/F105-code-review-report.md
- PASS or FAIL decision with justification

Start by reading the design document and implementation reports, then proceed with systematic review.
```

### Expected Output
- Code review report generated
- PASS or FAIL decision
- If PASS: Ready for merge
- If FAIL: Launch Fixer Agent

---

## Agent 4: Fixer Agent (If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues from code review.

### When to Launch
ONLY if Code Reviewer Agent returns FAIL status.

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for F105 - Caster Profile Picture Refactor.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F105-Caster-Profile-Picture-Refactor.md
2. Backend Implementation Report: docs/reports/F105-backend-implementation-report.md
3. Frontend Implementation Report: docs/reports/F105-frontend-implementation-report.md
4. Code Review Report: docs/reports/F105-code-review-report.md (FAILED status)

SITUATION:
The code review for F105 has FAILED. The code review report lists CRITICAL and HIGH issues that must be fixed.

YOUR MISSION:
Fix all CRITICAL and HIGH issues while maintaining test coverage.

COMMON ISSUES TO CHECK:
- Migration drops columns before adding profile_pic (wrong order)
- API endpoint still returns binary instead of redirect
- has_avatar still checks binary column
- Missing filename validation in frontend
- Documentation not updated
- Test coverage below 85%

WORKFLOW:
1. Read code review report completely
2. Identify all CRITICAL issues
3. Identify all HIGH issues
4. For each issue:
   a. Understand what's wrong
   b. Write test if needed
   c. Fix the issue
   d. Verify fix works
5. Run all tests (must pass 100%)
6. Check coverage (must be >= 85%)
7. Run linting and type checking (backend + frontend)
8. Commit fixes

DO NOT:
- Skip any CRITICAL or HIGH issues
- Break existing tests while fixing
- Reduce test coverage
- Introduce new issues

AFTER FIXING:
Update implementation reports and request re-review (return to Agent 3).

Start by reading the code review report and fixing issues one by one.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing
- Coverage still >= 85%
- Ready for re-review

---

## Workflow Summary

```
┌─────────────────────────────────────────┐
│ 1. Launch Backend Developer Agent       │
│    - Create migration                   │
│    - Update models & services           │
│    - Generate backend report            │
└────────────────┬────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────┐
│ 2. Launch Frontend Developer Agent      │
│    - Create utility function            │
│    - Update components & admin          │
│    - Generate frontend report           │
└────────────────┬────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────┐
│ 3. Launch Code Reviewer Agent           │
│    - Review all 10 stages               │
│    - Generate code review report        │
│    - Decision: PASS or FAIL?            │
└────────────────┬────────────────────────┘
                 │
         ┌───────┴───────┐
         │               │
         ▼               ▼
       PASS            FAIL
         │               │
         │               ▼
         │    ┌─────────────────────────┐
         │    │ 4. Launch Fixer Agent   │
         │    │    - Fix CRITICAL/HIGH  │
         │    │    - Maintain coverage  │
         │    └──────────┬──────────────┘
         │               │
         │               └──────────┐
         │                          │
         ▼                          ▼
       MERGE              Return to Step 3
                          (Re-review)
```

---

## Implementation Checklist

Track progress through F105 implementation:

### Phase 1: Design
- [x] Design document created: `docs/design/DD-F105-Caster-Profile-Picture-Refactor.md`
- [x] Backend implementation prompt: `docs/prompts/F105-backend-implementation-prompt.md`
- [x] Frontend implementation prompt: `docs/prompts/F105-frontend-implementation-prompt.md`
- [x] Code review prompt: `docs/prompts/F105-code-review-prompt.md`
- [x] Agent launch prompt: `docs/prompts/F105-agent-launch.md` (this file)

### Phase 2: Backend Implementation
- [ ] Feature branch created
- [ ] Alembic migration created and tested
- [ ] Caster model updated
- [ ] CasterRef model updated
- [ ] Schemas updated
- [ ] Unit tests written (RED phase)
- [ ] Services updated (GREEN phase)
- [ ] API endpoints updated
- [ ] Integration tests written
- [ ] Test coverage >= 85%
- [ ] Linting passes
- [ ] Type checking passes
- [ ] docs/db_datamodel.md updated
- [ ] Backend implementation report generated

### Phase 3: Frontend Implementation
- [ ] Utility function created
- [ ] Components updated
- [ ] Admin components updated
- [ ] TypeScript types updated
- [ ] Unit tests written
- [ ] E2E tests written
- [ ] Type checking passes
- [ ] Linting passes
- [ ] Frontend implementation report generated

### Phase 4: Code Review
- [ ] Code review executed
- [ ] Review report generated
- [ ] Decision: PASS or FAIL

### Phase 5: Fix (if needed)
- [ ] CRITICAL issues fixed
- [ ] HIGH issues fixed
- [ ] Re-review PASSED

### Phase 6: Merge
- [ ] PR created
- [ ] Human approval received
- [ ] Merged to main

---

## Notes

**Important Reminders**:
1. This is a Workflow A feature (database changes) - follow full pipeline
2. TDD is mandatory - tests before implementation
3. Migration must add profile_pic BEFORE dropping binary columns
4. API endpoints must redirect (307), NOT serve binary
5. Frontend must validate filenames to prevent path traversal
6. 85% test coverage minimum

**Rollback Plan**:
If issues occur:
1. Revert code changes to previous commit
2. Run `alembic downgrade -1` to restore dropped columns
3. Binary columns will be recreated (empty, but schema intact)

**No Data Migration Needed**:
Per user requirements, existing caster data does not need migration.
New profile_pic column starts as NULL, and default avatar fallback handles display.

---

**Document End**
