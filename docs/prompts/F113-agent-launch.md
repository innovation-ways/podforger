# F113 Agent Launch Prompts

**Feature:** Content Area Default Podcast Covers
**Design Document:** `docs/design/DD-F113-Content-Area-Default-Covers.md`

---

## Agent Execution Sequence

```
┌──────────────────────────────────────────────────────────────┐
│ Phase 1: Backend Implementation                               │
│ Agent: Backend Developer                                      │
│ Input: Design doc + Backend implementation prompt             │
└──────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────┐
│ Phase 2: Frontend Implementation                              │
│ Agent: Frontend Developer                                     │
│ Input: Design doc + Frontend implementation prompt            │
│ Prerequisite: Backend Phase 1 complete                        │
└──────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────┐
│ Phase 3: Code Review                                          │
│ Agent: Code Reviewer                                          │
│ Input: Design doc + Code review prompt + Implemented code     │
└──────────────────────────────────────────────────────────────┘
                            ↓
                    ┌───────┴───────┐
                    ↓               ↓
              [PASS]           [FAIL]
                ↓                   ↓
┌────────────────────┐    ┌──────────────────────────────────┐
│ Phase 4: Complete  │    │ Phase 4: Fix Issues               │
│ Create PR          │    │ Agent: Fixer                      │
└────────────────────┘    │ Then return to Phase 3            │
                          └──────────────────────────────────┘
```

---

## Phase 1: Launch Backend Developer Agent

### Prompt

```
You are an AI Developer Agent implementing the backend portion of feature F113 - Content Area Default Podcast Covers for PodForger.

## Required Reading

Before starting implementation, read these documents completely:

1. **Design Document:** `docs/design/DD-F113-Content-Area-Default-Covers.md`
2. **Implementation Prompt:** `docs/prompts/F113-backend-implementation-prompt.md`
3. **Project Guidelines:** `backend/CLAUDE.md`

## Your Task

Implement the backend changes for F113 following TDD (RED-GREEN-REFACTOR):

### Deliverables

1. **Alembic Migration**
   - Add `default_cover_filename` column to `content_areas` table
   - Type: VARCHAR(100), nullable
   - Include proper downgrade function

2. **Model Update**
   - Update `ContentArea` model in `backend/app/models/content_area.py`

3. **Schema Update**
   - Update `ContentAreaResponse` schema(s)
   - Include `defaultCoverFilename` serialization alias

4. **Seed Data Update**
   - Update `database/seed/002_content_areas.sql`
   - Add filenames for all 11 content areas

5. **Unit Tests**
   - Model tests: `backend/tests/unit/models/test_content_area_f113.py`
   - Schema tests: `backend/tests/unit/schemas/test_content_area_schema_f113.py`

6. **Integration Tests**
   - API tests: `backend/tests/integration/api/test_content_areas_api_f113.py`

7. **Documentation**
   - Update `docs/db_datamodel.md` with new column

## TDD Workflow

1. Write tests FIRST (they should fail)
2. Implement minimal code to make tests pass
3. Refactor and clean up
4. Verify all tests pass

## Verification Commands

```bash
# Run migration
alembic upgrade head

# Test rollback
alembic downgrade -1
alembic upgrade head

# Run unit tests
cd backend && pytest tests/unit/models/test_content_area_f113.py -v
cd backend && pytest tests/unit/schemas/test_content_area_schema_f113.py -v

# Run integration tests
cd backend && pytest tests/integration/api/test_content_areas_api_f113.py -v

# Run seed
psql -U podforger -d podforger -f database/seed/002_content_areas.sql

# Verify API response
curl http://localhost:8000/api/v1/podcasts/content-areas | jq '.[0]'
```

## Constraints

- MUST follow TDD (tests first)
- MUST maintain 85%+ test coverage
- MUST update docs/db_datamodel.md
- MUST NOT modify frontend code
- MUST NOT modify podcast creation endpoint

## Output

When complete, provide:
1. List of files created/modified
2. Test results summary
3. Any issues encountered and how resolved

Begin implementation now.
```

---

## Phase 2: Launch Frontend Developer Agent

### Prerequisite Check

Before launching, verify backend implementation is complete:

```bash
# Verify migration applied
psql -U podforger -d podforger -c "SELECT column_name FROM information_schema.columns WHERE table_name='content_areas' AND column_name='default_cover_filename';"

# Verify API returns new field
curl http://localhost:8000/api/v1/podcasts/content-areas | jq '.[0].defaultCoverFilename'
```

### Prompt

```
You are an AI Developer Agent implementing the frontend portion of feature F113 - Content Area Default Podcast Covers for PodForger.

## Required Reading

Before starting implementation, read these documents completely:

1. **Design Document:** `docs/design/DD-F113-Content-Area-Default-Covers.md`
2. **Implementation Prompt:** `docs/prompts/F113-frontend-implementation-prompt.md`
3. **Project Guidelines:** `frontend/CLAUDE.md`

## Prerequisites

- Backend F113 implementation MUST be complete
- Verify API returns `defaultCoverFilename` field

## Your Task

Implement the frontend changes for F113 following TDD:

### Deliverables

1. **TypeScript Types**
   - Update ContentAreaResponse interface with `defaultCoverFilename`

2. **Utility Functions** (`frontend/lib/utils/cover-image.ts`)
   - `getDefaultCoverUrl(filename)` - Construct URL from filename
   - `fetchImageAsBase64(url)` - Fetch image and convert to base64
   - `fetchDefaultCoverWithFallback(primaryUrl, fallbackUrl)` - Fetch with fallback

3. **Wizard State Updates**
   - Add `isCustomCover` state tracking
   - Update state management for default covers

4. **BasicInfoStep Updates**
   - Display default cover when content area selected
   - Handle content area changes
   - Handle cover clear/remove

5. **Form Submission Updates**
   - Fetch default cover as base64 when no custom upload
   - Include fallback behavior

6. **Unit Tests**
   - Utility tests: `frontend/tests/unit/lib/utils/cover-image.f113.test.ts`
   - Component tests: `frontend/tests/unit/components/podcasts/wizard/BasicInfoStep.f113.test.tsx`

7. **E2E Tests**
   - `frontend/tests/e2e/specs/podcast-wizard-default-covers.spec.ts`

## TDD Workflow

1. Write tests FIRST (they should fail)
2. Implement minimal code to make tests pass
3. Refactor and clean up
4. Verify all tests pass

## Static Assets Check

Verify PNG files exist before testing:

```bash
ls -la frontend/public/assets/podcast_covers/
# Should see: society_culture.png, health_wellness.png, etc.
```

If files are missing, note this in your output.

## Verification Commands

```bash
# TypeScript check
cd frontend && npm run typecheck

# Unit tests
cd frontend && npm run test -- --grep "F113"

# E2E tests
cd frontend && npm run test:e2e -- podcast-wizard-default-covers.spec.ts
```

## Constraints

- MUST follow TDD (tests first)
- MUST handle fallback scenarios
- MUST track custom vs default cover state
- MUST NOT modify backend code
- MUST NOT break existing wizard functionality

## Output

When complete, provide:
1. List of files created/modified
2. Test results summary
3. Any issues encountered and how resolved
4. Note any missing PNG files that need to be added

Begin implementation now.
```

---

## Phase 3: Launch Code Reviewer Agent

### Prompt

```
You are an AI Code Reviewer Agent reviewing the implementation of feature F113 - Content Area Default Podcast Covers for PodForger.

## Required Reading

Before starting review, read these documents completely:

1. **Design Document:** `docs/design/DD-F113-Content-Area-Default-Covers.md`
2. **Code Review Prompt:** `docs/prompts/F113-code-review-prompt.md`

## Your Task

Review the implemented code for F113 against the design document and checklist.

### Review Scope

**Backend Files:**
- `backend/alembic/versions/2026_01_*_f113_*.py` (migration)
- `backend/app/models/content_area.py`
- `backend/app/schemas/content_area.py`
- `backend/app/schemas/podcast_wizard.py` (if ContentAreaResponse exists there)
- `database/seed/002_content_areas.sql`
- `backend/tests/unit/models/test_content_area_f113.py`
- `backend/tests/unit/schemas/test_content_area_schema_f113.py`
- `backend/tests/integration/api/test_content_areas_api_f113.py`
- `docs/db_datamodel.md`

**Frontend Files:**
- TypeScript type files containing ContentAreaResponse
- `frontend/lib/utils/cover-image.ts`
- `frontend/components/podcasts/wizard/BasicInfoStep.tsx`
- `frontend/components/podcasts/wizard/PodcastWizard.tsx` (or wizard state management)
- `frontend/tests/unit/lib/utils/cover-image.f113.test.ts`
- `frontend/tests/unit/components/podcasts/wizard/BasicInfoStep.f113.test.tsx`
- `frontend/tests/e2e/specs/podcast-wizard-default-covers.spec.ts`

**Static Assets:**
- `frontend/public/assets/podcast_covers/*.png`

### Review Checklist Categories

1. Database Migration Verification (CRITICAL)
2. Seed Data Verification (HIGH)
3. Backend Model & Schema Verification (CRITICAL)
4. API Response Verification (CRITICAL)
5. Frontend Type Verification (HIGH)
6. Frontend Utility Functions (HIGH)
7. Wizard State Management (HIGH)
8. Form Submission Logic (CRITICAL)
9. Static Assets Verification (HIGH)
10. Test Coverage (CRITICAL)
11. Security Verification (HIGH)
12. TDD Compliance (HIGH)

### Verification Commands

Run these to verify implementation:

```bash
# Backend tests
cd backend && pytest tests/unit/models/test_content_area_f113.py tests/unit/schemas/test_content_area_schema_f113.py tests/integration/api/test_content_areas_api_f113.py -v

# Coverage
cd backend && pytest --cov=app --cov-report=term-missing

# Frontend tests
cd frontend && npm run test -- --grep "F113"

# TypeScript check
cd frontend && npm run typecheck

# E2E tests
cd frontend && npm run test:e2e -- podcast-wizard-default-covers.spec.ts
```

## Output

Generate a code review report in:
`docs/reports/F113-code-review-report.md`

Use the template from the code review prompt.

Decision: PASS or FAIL

If FAIL, list all issues that must be resolved before re-review.

Begin review now.
```

---

## Phase 4: Launch Fixer Agent (If Review Failed)

### Prompt

```
You are an AI Fixer Agent resolving code review issues for feature F113 - Content Area Default Podcast Covers.

## Required Reading

1. **Design Document:** `docs/design/DD-F113-Content-Area-Default-Covers.md`
2. **Failed Code Review Report:** `docs/reports/F113-code-review-report.md`

## Your Task

The code review FAILED. You must:

1. Read the review report and identify all CRITICAL and HIGH issues
2. Fix each issue while maintaining test coverage
3. Re-run tests to ensure all pass
4. Document fixes made

## Fix Process

For each issue:

1. **Understand:** Read the issue description and affected file
2. **Fix:** Make the minimal change needed to resolve
3. **Test:** Run relevant tests to verify fix
4. **Document:** Note what was changed and why

## Verification

After all fixes:

```bash
# Backend tests
cd backend && pytest tests/unit/models/test_content_area_f113.py tests/unit/schemas/test_content_area_schema_f113.py tests/integration/api/test_content_areas_api_f113.py -v

# Frontend tests
cd frontend && npm run test -- --grep "F113"

# E2E tests
cd frontend && npm run test:e2e -- podcast-wizard-default-covers.spec.ts

# Coverage check
cd backend && pytest --cov=app --cov-report=term-missing
```

## Output

Provide:
1. List of issues fixed
2. Files modified for each fix
3. Test results after fixes
4. Request for re-review

After fixing, the code will be sent back to the Code Reviewer Agent (Phase 3) for re-review.

Begin fixing now.
```

---

## Phase 5: Create Pull Request

After code review passes, create a PR:

```bash
# Create branch if not already on feature branch
git checkout -b feature/f113-content-area-default-covers

# Stage all F113 changes
git add backend/alembic/versions/*f113*
git add backend/app/models/content_area.py
git add backend/app/schemas/content_area.py
git add backend/app/schemas/podcast_wizard.py
git add database/seed/002_content_areas.sql
git add backend/tests/unit/models/test_content_area_f113.py
git add backend/tests/unit/schemas/test_content_area_schema_f113.py
git add backend/tests/integration/api/test_content_areas_api_f113.py
git add frontend/lib/utils/cover-image.ts
git add frontend/components/podcasts/wizard/BasicInfoStep.tsx
git add frontend/components/podcasts/wizard/PodcastWizard.tsx
git add frontend/tests/unit/lib/utils/cover-image.f113.test.ts
git add frontend/tests/unit/components/podcasts/wizard/BasicInfoStep.f113.test.tsx
git add frontend/tests/e2e/specs/podcast-wizard-default-covers.spec.ts
git add docs/db_datamodel.md
git add docs/design/DD-F113-Content-Area-Default-Covers.md
git add docs/prompts/F113-*.md
git add docs/reports/F113-*.md

# Commit
git commit -m "F113: Add content area default podcast covers

- Add default_cover_filename column to content_areas table
- Update seed data with cover filenames for all 11 content areas
- Update ContentAreaResponse schema to include defaultCoverFilename
- Add frontend utility functions for fetching covers as base64
- Update podcast wizard to display default covers
- Add fallback behavior for missing cover files
- Add comprehensive unit, integration, and E2E tests

Closes #[ISSUE_NUMBER]"

# Push
git push -u origin feature/f113-content-area-default-covers

# Create PR
gh pr create --title "F113: Add content area default podcast covers" --body "$(cat <<'EOF'
## Summary

This PR implements content-area-specific default podcast covers for the podcast creation wizard.

## Changes

### Backend
- Added `default_cover_filename` column to `content_areas` table
- Updated seed data with cover filenames for all 11 content areas
- Updated `ContentAreaResponse` schema with `defaultCoverFilename` field

### Frontend
- Added utility functions for fetching default covers as base64
- Updated wizard to display content-area default cover
- Added `isCustomCover` state tracking
- Implemented fallback behavior for missing files

### Tests
- Unit tests for model and schema changes
- Integration tests for API responses
- Frontend unit tests for utility functions
- E2E tests for wizard flow

## Design Document
See `docs/design/DD-F113-Content-Area-Default-Covers.md`

## Testing Checklist
- [ ] Alembic migration runs successfully
- [ ] Seed data populates correctly
- [ ] API returns `defaultCoverFilename` field
- [ ] Wizard displays default cover after content area selection
- [ ] Custom upload overrides default cover
- [ ] Form submission includes default cover as base64
- [ ] Fallback works when cover file missing
- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] All E2E tests pass

Co-Authored-By: Claude <noreply@anthropic.com>
EOF
)"
```

---

## Summary

| Phase | Agent | Input | Output |
|-------|-------|-------|--------|
| 1 | Backend Developer | Design doc, Backend prompt | Migration, Model, Schema, Seed, Tests |
| 2 | Frontend Developer | Design doc, Frontend prompt | Types, Utils, Components, Tests |
| 3 | Code Reviewer | Design doc, Review prompt | Review report (PASS/FAIL) |
| 4 | Fixer (if needed) | Review report | Fixed code |
| 5 | Human | Review report | PR approval & merge |

---

**Document End**
