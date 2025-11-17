# Agent Launch Prompts: F058 - Enhanced Podcast View

**Feature ID**: F058
**Design Documents**:
- Overview: `docs/design/F058-Overview-Enhanced-Podcast-View.md`
- Backend: `docs/design/F058-Backend-Enhanced-Podcast-View.md`
- Frontend: `docs/design/F058-Frontend-Enhanced-Podcast-View.md`
**Created**: 2025-11-11

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing feature F058: Enhanced Podcast View.

**Special Note**: F058 has **TWO parallel implementation tracks**:
1. **Backend Track**: API endpoints and services
2. **Frontend Track**: React UI components and pages

Both tracks can be executed **in parallel** since backend and frontend are independent. However, frontend should verify API alignment with backend after both are complete.

**Workflow**:
```
Backend Track:                          Frontend Track:
1. Backend Developer Agent         |    1. Frontend Developer Agent
2. Backend Code Reviewer Agent     |    2. Frontend Code Reviewer Agent
3. Backend Fixer Agent (if FAIL)   |    3. Frontend Fixer Agent (if FAIL)
```

---

## Backend Track

### Agent 1: Backend Developer Agent

#### Purpose
Implement the backend API endpoints and services for F058 following TDD (Test-Driven Development).

#### Agent Type
`backend-architect` or `python-expert`

#### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing F058 Backend - Enhanced Podcast View API layer.

READ THESE DOCUMENTS COMPLETELY (in order):
1. Overview: docs/design/F058-Overview-Enhanced-Podcast-View.md
2. Backend Design: docs/design/F058-Backend-Enhanced-Podcast-View.md
3. Implementation Prompt: docs/prompts/F058-Backend-implementation-prompt.md
4. PodForger Guidelines: CLAUDE.md
5. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
6. Database Schema: docs/db_datamodel.md
7. API Design Standards: docs/api-design.md

YOUR MISSION:
Implement 11 API endpoints and supporting services for the Enhanced Podcast View feature following strict Test-Driven Development (TDD).

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ NO database schema changes (all fields exist - verify in db_datamodel.md)
✅ Update docs/api-design.md with ALL 11 new endpoints
✅ Achieve 90%+ service coverage, 85%+ overall coverage
✅ All tests must pass (100% pass rate)
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit clean)
✅ Voice sample fallback logic implemented correctly (both branches tested)
✅ Content area max validation from config (default 5)
✅ Schedule validation for all frequency types
✅ Soft delete (is_active=false, NOT hard delete)

ENDPOINTS TO IMPLEMENT:
1. GET /api/v1/podcasts/{podcast_id} - Enhanced detail with casters, content areas, stats
2. PUT /api/v1/podcasts/{podcast_id} - Update podcast
3. POST /api/v1/podcasts/{podcast_id}/cover - Upload cover image with crop
4. GET /api/v1/podcasts/{podcast_id}/cover - Retrieve cover image
5. GET /api/v1/casters/{caster_id}/voice-sample - Stream voice sample (fallback to caster_ref)
6. GET /api/v1/episodes/{episode_id}/segments - Get episode segments with audio paths
7. GET /api/v1/segments/{segment_id}/audio - Stream segment audio
8. PATCH /api/v1/episodes/{episode_id}/metadata - Update episode metadata
9. POST /api/v1/episodes/{episode_id}/share - Generate share link
10. DELETE /api/v1/podcasts/{podcast_id} - Archive podcast (soft delete)
11. DELETE /api/v1/episodes/{episode_id} - Archive episode (soft delete)

SERVICES TO IMPLEMENT:
- CoverImageService (upload, crop, validate, store)
- PodcastService.get_enhanced_detail() (eager loading)
- PodcastService.update_podcast() (validation)
- CasterService.get_voice_sample() (fallback logic)
- EpisodeService methods (segments, metadata, share, archive)

TDD WORKFLOW (RED-GREEN-REFACTOR):
1. Create feature branch: git checkout -b feature/F058-backend-enhanced-podcast-view
2. 🔴 RED: Write failing test first
   - Example: test_get_enhanced_detail_loads_all_relationships()
   - Run: pytest tests/unit/services/test_podcast_service.py::test_get_enhanced_detail_loads_all_relationships
   - Verify test FAILS
   - Commit: "test: add failing test for enhanced podcast detail"
3. 🟢 GREEN: Write minimal implementation to pass
   - Implement PodcastService.get_enhanced_detail()
   - Run test again, verify it PASSES
   - Commit: "feat: implement enhanced podcast detail with eager loading"
4. 🔵 REFACTOR: Clean up code
   - Optimize query, improve naming, extract helpers
   - Tests still pass
   - Commit: "refactor: optimize podcast detail query performance"
5. Repeat for each service method and API endpoint

VERIFICATION COMMANDS:
# Run tests
pytest -v

# Check coverage
pytest --cov=app/services --cov=app/api/v1 --cov-report=term-missing

# Verify ≥90% service coverage, ≥85% overall
pytest --cov=app --cov-report=term | grep "TOTAL"

# Run linting
ruff check backend/

# Run type checker
mypy backend/

# Run security scan
bandit -r backend/app/ -ll

CRITICAL BUSINESS LOGIC (MUST TEST):
✅ Voice sample fallback:
   - test_get_voice_sample_uses_caster_voice_when_available
   - test_get_voice_sample_falls_back_to_caster_ref
   - test_get_voice_sample_raises_404_when_both_null

✅ Content area max validation:
   - test_update_podcast_accepts_5_content_areas
   - test_update_podcast_rejects_6_content_areas
   - test_content_area_max_from_config

✅ Schedule validation:
   - test_schedule_weekly_requires_day_of_week
   - test_schedule_daily_requires_time_of_day
   - test_schedule_manual_clears_fields
   - test_time_of_day_validates_HH_MM_format

✅ Soft delete:
   - test_archive_podcast_sets_is_active_false
   - test_archive_podcast_requires_ownership
   - test_archived_podcasts_excluded_from_list

DOCUMENTATION UPDATES:
✅ Update docs/api-design.md with all 11 endpoints:
   - HTTP method and full URL
   - Authentication requirements
   - Request/response schemas with examples
   - Error responses (400, 401, 403, 404, 500)
   - Validation rules

✅ Verify docs/db_datamodel.md accuracy (NO changes expected):
   - podcasts.cover_image_url, publication_schedule, is_active
   - casters.voice_sample, caster_ref_id
   - casters_ref.voice_sample
   - episode_segments.audio_file_path
   - podcast_content_areas junction table

DELIVERABLES:
- Working code with 90%+ service coverage, 85%+ overall
- All 11 API endpoints implemented and tested
- All tests passing (100%)
- docs/api-design.md updated
- docs/db_datamodel.md verified accurate
- Implementation report: docs/reports/F058-Backend-implementation-report.md

DO NOT:
❌ Write implementation before tests (TDD violation)
❌ Skip updating docs/api-design.md
❌ Hard delete data (use is_active=false)
❌ Forget ownership checks (security risk)
❌ Ignore file upload validation (security risk)
❌ Leave TODO comments
❌ Create database migrations (NO schema changes needed)

Start by reading all design documents completely, then begin TDD implementation with service layer tests.
```

#### Expected Output
- Implementation complete
- File created: `docs/reports/F058-Backend-implementation-report.md`
- All 11 endpoints working
- Test coverage ≥90% services, ≥85% overall
- docs/api-design.md updated
- Ready for code review

---

### Agent 2: Backend Code Reviewer Agent

#### Purpose
Review the backend implementation against design document and quality standards, generate PASS/FAIL report.

#### Agent Type
`code-reviewer`

#### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F058 Backend implementation.

READ THESE DOCUMENTS COMPLETELY (in order):
1. Backend Design: docs/design/F058-Backend-Enhanced-Podcast-View.md
2. Implementation Report: docs/reports/F058-Backend-implementation-report.md
3. Review Prompt: docs/prompts/F058-Backend-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. PodForger Guidelines: CLAUDE.md
6. Database Schema: docs/db_datamodel.md
7. API Design: docs/api-design.md

YOUR MISSION:
Review the backend API implementation against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):

1. Database Documentation Verification ⚠️ CRITICAL
   - Verify NO Alembic migrations created (design says no schema changes)
   - Verify docs/db_datamodel.md accuracy for used tables
   - Check: podcasts, casters, casters_ref, episode_segments, podcast_content_areas

2. API Endpoint Alignment ⚠️ CRITICAL
   - Extract all 11 backend endpoints (search for @router decorators)
   - Verify exact URLs match design doc
   - Verify docs/api-design.md updated with all 11 endpoints
   - Check request/response schemas match design

3. TDD Compliance ⚠️ CRITICAL
   - Run: pytest -v (must show 100% pass rate)
   - Run: pytest --cov=app --cov-report=term-missing
   - Verify coverage ≥90% services, ≥85% overall
   - Verify critical business logic tested:
     * Voice sample fallback (both branches)
     * Content area max validation (5 accepted, 6 rejected)
     * Schedule validation (all frequency types)
     * Soft delete (is_active=false, data preserved)

4. Security Review ⚠️ HIGH
   - Run: bandit -r backend/app/ -ll (must be clean)
   - Verify file upload validation (type, size, BEFORE processing)
   - Verify authentication on all protected endpoints
   - Verify ownership checks (user_id == resource.user_id)
   - Verify voice sample fallback logic secure
   - Verify no SQL injection (parameterized queries only)

5. Code Quality Review 📊 MEDIUM
   - Run: ruff check backend/ (should be clean)
   - Run: mypy backend/ (should be clean)
   - Check code structure (services, schemas, API routes)
   - Verify docstrings on public functions

6. Performance Review 📊 MEDIUM
   - Verify enhanced podcast detail uses eager loading
   - Check for N+1 queries (should use joinedload)
   - Verify appropriate indexes (existing schema)

SEVERITY LEVELS:
🔴 CRITICAL: Must fix before merge
   - Security vulnerabilities
   - Missing API documentation
   - API endpoint mismatch with design
   - Test coverage < 85%
   - Critical business logic not tested

🟠 HIGH: Should fix before merge
   - Missing docstrings
   - Performance issues (N+1 queries)
   - Error handling gaps

🟡 MEDIUM: Can defer
   - Code style issues
   - Minor optimizations

⚪ LOW: Nice to have
   - Naming suggestions

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

CRITICAL VERIFICATIONS:
✅ All 11 endpoints implemented
✅ docs/api-design.md updated
✅ Voice sample fallback tested (both branches)
✅ Content area max enforced (config-based)
✅ Schedule validation comprehensive
✅ Soft delete preserves data
✅ File upload secure (type, size validation)
✅ Ownership checks on protected endpoints

DELIVERABLES:
Generate code review report at: docs/reports/F058-Backend-code-review-report.md

The report must include:
- Review summary (all 6 stages)
- Issues by severity (CRITICAL, HIGH, MEDIUM, LOW)
- PASS/FAIL decision with justification
- Test coverage percentage
- Verification commands used
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review following the review prompt checklist.
```

#### Expected Output
- File created: `docs/reports/F058-Backend-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: Backend code ready for merge
- If FAIL: Launch Backend Fixer Agent (see below)

---

### Agent 3: Backend Fixer Agent (Launch Only If Review FAILED)

#### Purpose
Fix all CRITICAL and HIGH issues identified in backend code review report.

#### When to Launch
**ONLY launch if Backend Code Reviewer Agent returned FAIL status.**

#### Agent Type
`backend-architect` or `python-expert`

#### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for F058 Backend.

READ THESE DOCUMENTS COMPLETELY:
1. Backend Design: docs/design/F058-Backend-Enhanced-Podcast-View.md
2. Implementation Report: docs/reports/F058-Backend-implementation-report.md
3. Code Review Report: docs/reports/F058-Backend-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The backend code review for F058 has FAILED. The code review report contains CRITICAL and/or HIGH severity issues that MUST be fixed before the code can be merged.

YOUR MISSION:
Fix all CRITICAL and HIGH issues identified in the code review report while maintaining test coverage (≥90% services, ≥85% overall) and code quality.

WORKFLOW:
1. Read the code review report completely
2. Identify all CRITICAL issues (🔴)
3. Identify all HIGH issues (🟠)
4. For each issue:
   a. Understand what's wrong (read file:line references)
   b. Fix the issue following TDD:
      - If test missing: Write test first (RED), then fix
      - If code wrong: Fix code, ensure tests pass (GREEN)
   c. Verify the fix works
   d. Document what you changed

5. After all fixes:
   - Run all tests: pytest -v (must pass 100%)
   - Check coverage: pytest --cov=app --cov-report=term-missing (≥90% services, ≥85% overall)
   - Run linting: ruff check backend/
   - Run type check: mypy backend/
   - Run security scan: bandit -r backend/app/ -ll
   - Verify all checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

COMMON F058 BACKEND ISSUES:
🔴 docs/api-design.md not updated
🔴 Voice sample fallback not tested (both branches)
🔴 Content area max not validated (hardcoded 5 instead of config)
🔴 File upload not secure (missing type/size validation)
🔴 Ownership checks missing on protected endpoints
🔴 Hard delete instead of soft delete (is_active=false)
🟠 N+1 queries (missing eager loading with joinedload)
🟠 Schedule validation incomplete (missing frequency-specific checks)

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage below thresholds
❌ Introduce new security issues
❌ Leave TODO comments

AFTER FIXING:
Request a NEW code review by launching Backend Code Reviewer Agent again.

Start by carefully reviewing all CRITICAL and HIGH issues in the code review report, then fix them systematically.
```

#### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing (100%)
- Coverage still ≥90% services, ≥85% overall
- Ready for re-review

#### Next Step After Fixing
**Return to Agent 2** (Backend Code Reviewer) to re-review the backend code with fixes applied.

---

## Frontend Track

### Agent 4: Frontend Developer Agent

#### Purpose
Implement the React/Next.js UI components and pages for F058 following TDD (component tests + E2E tests).

#### Agent Type
`frontend-developer`

#### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing F058 Frontend - Enhanced Podcast View UI layer.

READ THESE DOCUMENTS COMPLETELY (in order):
1. Overview: docs/design/F058-Overview-Enhanced-Podcast-View.md
2. Frontend Design: docs/design/F058-Frontend-Enhanced-Podcast-View.md
3. Backend API Spec: docs/design/F058-Backend-Enhanced-Podcast-View.md (API contracts)
4. Implementation Prompt: docs/prompts/F058-Frontend-implementation-prompt.md
5. PodForger Guidelines: CLAUDE.md
6. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
7. Frontend Architecture: docs/frontend-architecture.md

YOUR MISSION:
Implement Spotify-inspired master-detail UI with React components, Next.js pages, and comprehensive testing (component tests + E2E tests).

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ API URLs match backend EXACTLY (verify all 11 endpoints)
✅ Component test coverage ≥85%
✅ E2E tests for all critical flows
✅ Accessibility compliance (WCAG 2.1 AA, zero axe violations)
✅ Responsive design (mobile/tablet/desktop tested)
✅ All tests pass (100% pass rate)
✅ No linting errors (ESLint)
✅ Type-safe (TypeScript, tsc --noEmit clean)

COMPONENTS TO IMPLEMENT:

Foundation Components (Phase 1):
- PodcastListSidebar (podcast list with filter tabs)
- PodcastListItem (thumbnail, title, episode count)
- PodcastHeader (cover image, title, description, edit mode)

Edit Form Components (Phase 2):
- ScheduleSelector (dynamic fields based on frequency)
- ContentAreaChipSelector (max 5 enforcement with tooltip)
- CasterCard (bio, traits, voice sample click-to-play)
- CoverImageUpload (drag-and-drop + file browser + crop)
- ImageCropModal (react-image-crop, 1:1 aspect ratio)

Episode Components (Phase 3):
- EpisodesList (completed episodes only)
- EpisodeCard (quick actions: play, download, share, edit, delete)
- EpisodeDetailDrawer (slide-in with Framer Motion)
- EpisodeTimeline (segments proportionally sized, color-coded)
- SegmentMiniPlayer (individual segment playback on hover)
- AudioPlayer (full episode playback, scrubber, volume)

Pages & Routing (Phase 4):
- app/(dashboard)/podcasts/page.tsx (sidebar + empty state)
- app/(dashboard)/podcasts/[podcastId]/page.tsx (sidebar + detail)
- URL state management (/podcasts/123/456 opens episode drawer)

TDD WORKFLOW (Component Tests + E2E Tests):

Component Tests (Vitest + Testing Library):
1. 🔴 RED: Write failing component test
   - Example: ScheduleSelector.test.tsx
   - Test: "should show day selector when frequency is weekly"
   - Run: npm run test -- ScheduleSelector.test.tsx
   - Verify test FAILS
   - Commit: "test: add failing test for ScheduleSelector weekly mode"

2. 🟢 GREEN: Implement component to pass test
   - Build ScheduleSelector component
   - Verify test PASSES
   - Commit: "feat: implement ScheduleSelector with dynamic fields"

3. 🔵 REFACTOR: Optimize and clean
   - Improve accessibility, performance
   - Tests still pass
   - Commit: "refactor: improve ScheduleSelector accessibility"

E2E Tests (Playwright):
After implementing feature flow:
- Write E2E test covering user journey
- Run: npx playwright test podcast-edit-flow.spec.ts
- Verify test passes
- Commit: "test: add E2E test for podcast edit flow"

VERIFICATION COMMANDS:
# Run component tests
npm run test

# Check coverage
npm run test -- --coverage

# Verify ≥85% component coverage
npm run test -- --coverage | grep "All files"

# Run E2E tests
npx playwright test

# Run linting
npm run lint

# Run type checker
tsc --noEmit

# Run accessibility tests
npx playwright test accessibility.spec.ts

CRITICAL FRONTEND FEATURES (MUST TEST):

✅ API URL Alignment (CRITICAL):
   - GET /api/v1/podcasts/${podcastId} (enhanced detail)
   - PUT /api/v1/podcasts/${podcastId} (update)
   - POST /api/v1/podcasts/${podcastId}/cover (upload)
   - GET /api/v1/podcasts/${podcastId}/cover (retrieve)
   - GET /api/v1/casters/${casterId}/voice-sample (stream)
   - GET /api/v1/episodes/${episodeId}/segments (segments)
   - GET /api/v1/segments/${segmentId}/audio (stream)
   - PATCH /api/v1/episodes/${episodeId}/metadata (update)
   - POST /api/v1/episodes/${episodeId}/share (share link)
   - DELETE /api/v1/podcasts/${podcastId} (archive)
   - DELETE /api/v1/episodes/${episodeId} (archive)

✅ Component Tests:
   - ScheduleSelector: Dynamic fields based on frequency
   - ContentAreaChipSelector: Max 5 enforcement
   - CasterCard: Voice sample playback (pause others)
   - CoverImageUpload: File drop, crop modal, validation

✅ E2E Tests (Playwright):
   - Podcast edit flow (navigate → edit → save → verify)
   - Content area selection (select 5 → 6th disabled → remove 1 → 6th enabled)
   - Cover image upload (drag → crop → save → verify new cover)
   - Episode playback (click episode → drawer opens → play audio)
   - Responsive design (mobile stack, tablet 2-col, desktop 3-zone)

✅ Accessibility (WCAG 2.1 AA):
   - Axe-core tests pass (zero violations)
   - Keyboard navigation works (Tab, Enter, Escape)
   - ARIA labels on icon buttons
   - Focus trap in modals
   - Color contrast ≥4.5:1

✅ Responsive Design:
   - Mobile (<768px): Full-screen stack, bottom sheet drawer
   - Tablet (768-1024px): Two-column layout
   - Desktop (>1024px): Three-zone layout

DELIVERABLES:
- Working UI with 85%+ component coverage
- E2E tests for all critical flows
- Accessibility compliant (WCAG 2.1 AA)
- Responsive (mobile/tablet/desktop)
- All tests passing (component + E2E)
- Implementation report: docs/reports/F058-Frontend-implementation-report.md

DO NOT:
❌ Implement before writing tests (TDD violation)
❌ Mismatch API URLs with backend
❌ Skip accessibility attributes (aria-label, semantic HTML)
❌ Forget keyboard navigation
❌ Use inline styles (use Tailwind CSS)
❌ Leave console.log() in code
❌ Skip responsive testing

Start by reading all design documents completely, then begin TDD implementation with component tests.
```

#### Expected Output
- Implementation complete
- File created: `docs/reports/F058-Frontend-implementation-report.md`
- All components working
- Component coverage ≥85%
- E2E tests passing
- Accessibility compliant
- Responsive design working
- Ready for code review

---

### Agent 5: Frontend Code Reviewer Agent

#### Purpose
Review the frontend implementation against design document and quality standards, generate PASS/FAIL report.

#### Agent Type
`code-reviewer`

#### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F058 Frontend implementation.

READ THESE DOCUMENTS COMPLETELY (in order):
1. Frontend Design: docs/design/F058-Frontend-Enhanced-Podcast-View.md
2. Backend API Spec: docs/design/F058-Backend-Enhanced-Podcast-View.md (for API alignment)
3. Implementation Report: docs/reports/F058-Frontend-implementation-report.md
4. Review Prompt: docs/prompts/F058-Frontend-review-prompt.md
5. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
6. PodForger Guidelines: CLAUDE.md

YOUR MISSION:
Review the React/Next.js implementation against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):

1. API URL Alignment Verification ⚠️ CRITICAL
   - Extract all 11 frontend API calls (search lib/api/)
   - Extract all 11 backend endpoints (from backend code or design doc)
   - Create comparison table: Frontend URL vs Backend URL
   - Verify EXACT match (including /api/v1 prefix, parameter names)
   - Verify TypeScript types match backend Pydantic schemas

2. Component Tests (TDD) ⚠️ CRITICAL
   - Run: npm run test (must pass 100%)
   - Run: npm run test -- --coverage
   - Verify coverage ≥85%
   - Verify critical components tested:
     * ScheduleSelector (dynamic fields)
     * ContentAreaChipSelector (max 5 enforcement)
     * CasterCard (voice sample playback)
     * CoverImageUpload (file validation, crop modal)

3. E2E Tests (Playwright) ⚠️ CRITICAL
   - Run: npx playwright test
   - Verify all critical flows tested:
     * Podcast edit flow
     * Content area selection (max 5)
     * Cover image upload + crop
     * Episode playback
     * Responsive design (mobile/tablet/desktop)

4. Accessibility Compliance ⚠️ HIGH
   - Run: npx playwright test accessibility.spec.ts
   - Verify axe-core tests pass (zero CRITICAL/HIGH violations)
   - Check keyboard navigation (Tab, Enter, Escape)
   - Check ARIA labels on icon buttons
   - Check focus trap in modals
   - Check color contrast ≥4.5:1

5. Responsive Design 📊 MEDIUM
   - Verify breakpoints match design (sm: 768px, md: 1024px)
   - Check mobile layout (stack, bottom sheet)
   - Check tablet layout (2-column)
   - Check desktop layout (3-zone)

6. Code Quality Review 📊 MEDIUM
   - Run: npm run lint (should be clean)
   - Run: tsc --noEmit (should be clean)
   - Check component structure (small, focused)
   - Verify state management (Tanstack Query + Zustand)

7. Performance Review 📊 MEDIUM
   - Check Core Web Vitals targets (LCP <2.5s, FID <100ms, CLS <0.1)
   - Verify code splitting (ImageCropModal, EpisodeDetailDrawer)
   - Verify Next.js Image component used for cover images

SEVERITY LEVELS:
🔴 CRITICAL: Must fix before merge
   - API URL mismatch with backend
   - Test coverage <85%
   - E2E tests failing
   - No accessibility tests
   - Critical accessibility violations

🟠 HIGH: Should fix before merge
   - Accessibility violations (HIGH severity)
   - Missing keyboard navigation
   - Missing ARIA labels
   - Responsive design issues

🟡 MEDIUM: Can defer
   - Code style issues
   - Performance optimizations

⚪ LOW: Nice to have
   - Naming suggestions

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

CRITICAL VERIFICATIONS:
✅ All 11 API URLs match backend exactly
✅ Component coverage ≥85%
✅ E2E tests pass for all critical flows
✅ Axe-core tests pass (zero CRITICAL/HIGH violations)
✅ Keyboard navigation works
✅ Responsive design works (mobile/tablet/desktop)
✅ TypeScript types match backend schemas

DELIVERABLES:
Generate code review report at: docs/reports/F058-Frontend-code-review-report.md

The report must include:
- Review summary (all 7 stages)
- API URL comparison table (all 11 endpoints)
- Issues by severity (CRITICAL, HIGH, MEDIUM, LOW)
- PASS/FAIL decision with justification
- Test coverage percentage
- Accessibility scan results
- Verification commands used
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review following the review prompt checklist.
```

#### Expected Output
- File created: `docs/reports/F058-Frontend-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: Frontend code ready for merge
- If FAIL: Launch Frontend Fixer Agent (see below)

---

### Agent 6: Frontend Fixer Agent (Launch Only If Review FAILED)

#### Purpose
Fix all CRITICAL and HIGH issues identified in frontend code review report.

#### When to Launch
**ONLY launch if Frontend Code Reviewer Agent returned FAIL status.**

#### Agent Type
`frontend-developer`

#### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for F058 Frontend.

READ THESE DOCUMENTS COMPLETELY:
1. Frontend Design: docs/design/F058-Frontend-Enhanced-Podcast-View.md
2. Backend API Spec: docs/design/F058-Backend-Enhanced-Podcast-View.md
3. Implementation Report: docs/reports/F058-Frontend-implementation-report.md
4. Code Review Report: docs/reports/F058-Frontend-code-review-report.md (FAILED status)
5. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The frontend code review for F058 has FAILED. The code review report contains CRITICAL and/or HIGH severity issues that MUST be fixed before the code can be merged.

YOUR MISSION:
Fix all CRITICAL and HIGH issues identified in the code review report while maintaining test coverage (≥85% components, E2E tests passing) and accessibility compliance.

WORKFLOW:
1. Read the code review report completely
2. Identify all CRITICAL issues (🔴)
3. Identify all HIGH issues (🟠)
4. For each issue:
   a. Understand what's wrong (read file:line references)
   b. Fix the issue following TDD:
      - If test missing: Write test first (RED), then fix
      - If code wrong: Fix code, ensure tests pass (GREEN)
   c. Verify the fix works
   d. Document what you changed

5. After all fixes:
   - Run all component tests: npm run test (must pass 100%)
   - Check coverage: npm run test -- --coverage (≥85%)
   - Run E2E tests: npx playwright test (must pass 100%)
   - Run accessibility tests: npx playwright test accessibility.spec.ts
   - Run linting: npm run lint
   - Run type check: tsc --noEmit
   - Verify all checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

COMMON F058 FRONTEND ISSUES:
🔴 API URL mismatch (frontend /podcasts/${id}, backend /api/v1/podcasts/{id})
🔴 Component tests missing (coverage <85%)
🔴 E2E tests failing or missing critical flows
🔴 Accessibility violations (missing aria-label, keyboard nav broken)
🟠 TypeScript types don't match backend schemas (camelCase vs snake_case)
🟠 Responsive design broken (missing breakpoints, layout issues)
🟠 Missing focus trap in modals
🟠 Color contrast issues (<4.5:1)

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage below 85%
❌ Introduce new accessibility violations
❌ Leave console.log() in code

AFTER FIXING:
Request a NEW code review by launching Frontend Code Reviewer Agent again.

Start by carefully reviewing all CRITICAL and HIGH issues in the code review report, then fix them systematically.
```

#### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing (component + E2E)
- Coverage still ≥85%
- Accessibility compliant
- Ready for re-review

#### Next Step After Fixing
**Return to Agent 5** (Frontend Code Reviewer) to re-review the frontend code with fixes applied.

---

## Workflow Summary

### Parallel Execution (Recommended)

```
Backend Track                          Frontend Track
─────────────────────────────────────  ─────────────────────────────────────
┌─────────────────────────────┐        ┌─────────────────────────────┐
│ 1. Backend Developer Agent  │        │ 4. Frontend Developer Agent │
│    (backend-architect)      │        │    (frontend-developer)     │
└──────────┬──────────────────┘        └──────────┬──────────────────┘
           │                                       │
           ▼                                       ▼
┌─────────────────────────────┐        ┌─────────────────────────────┐
│ Implementation Complete     │        │ Implementation Complete     │
│ Report Generated            │        │ Report Generated            │
└──────────┬──────────────────┘        └──────────┬──────────────────┘
           │                                       │
           ▼                                       ▼
┌─────────────────────────────┐        ┌─────────────────────────────┐
│ 2. Backend Code Reviewer    │        │ 5. Frontend Code Reviewer   │
│    (code-reviewer)          │        │    (code-reviewer)          │
└──────────┬──────────────────┘        └──────────┬──────────────────┘
           │                                       │
           ▼                                       ▼
┌─────────────────────────────┐        ┌─────────────────────────────┐
│ Review Report Generated     │        │ Review Report Generated     │
│ Decision: PASS or FAIL?     │        │ Decision: PASS or FAIL?     │
└──────────┬──────────────────┘        └──────────┬──────────────────┘
           │                                       │
     ┌─────┴─────┐                           ┌─────┴─────┐
     │           │                           │           │
     ▼           ▼                           ▼           ▼
   PASS        FAIL                        PASS        FAIL
     │           │                           │           │
     │           ▼                           │           ▼
     │  ┌──────────────────────┐            │  ┌──────────────────────┐
     │  │ 3. Backend Fixer     │            │  │ 6. Frontend Fixer    │
     │  │    (backend-architect)│            │  │    (frontend-dev)    │
     │  └──────┬───────────────┘            │  └──────┬───────────────┘
     │         │                             │         │
     │         └──────┐                      │         └──────┐
     │                │                      │                │
     ▼                ▼                      ▼                ▼
   READY      Return to Step 2            READY      Return to Step 5
   FOR                                    FOR
   MERGE                                  MERGE
```

### Integration Point

After both Backend and Frontend tracks complete with PASS:
- Verify API alignment between backend and frontend
- Both can be merged independently
- Feature is complete and ready for deployment

---

## Checklist for F058 Implementation

Use this checklist to track progress:

### Preparation (Complete)
- [x] Step 1: Overview design document created
- [x] Step 2: Backend design document created
- [x] Step 3: Frontend design document created
- [x] Step 4: Backend implementation prompt created
- [x] Step 5: Frontend implementation prompt created
- [x] Step 6: Backend review prompt created
- [x] Step 7: Frontend review prompt created
- [x] Step 8: Agent launch prompts created (this file)

### Backend Track
- [ ] Step 9: Launched Backend Developer Agent
- [ ] Step 10: Backend implementation completed
- [ ] Step 11: Backend implementation report generated
- [ ] Step 12: Launched Backend Code Reviewer Agent
- [ ] Step 13: Backend code review report generated
- [ ] Step 14a: If PASSED - Backend ready for merge ✅
- [ ] Step 14b: If FAILED - Launched Backend Fixer Agent
- [ ] Step 15: Backend issues fixed, re-review completed
- [ ] Step 16: Backend final PASS, ready for merge ✅

### Frontend Track
- [ ] Step 17: Launched Frontend Developer Agent
- [ ] Step 18: Frontend implementation completed
- [ ] Step 19: Frontend implementation report generated
- [ ] Step 20: Launched Frontend Code Reviewer Agent
- [ ] Step 21: Frontend code review report generated
- [ ] Step 22a: If PASSED - Frontend ready for merge ✅
- [ ] Step 22b: If FAILED - Launched Frontend Fixer Agent
- [ ] Step 23: Frontend issues fixed, re-review completed
- [ ] Step 24: Frontend final PASS, ready for merge ✅

### Final Integration
- [ ] Step 25: Verify backend API endpoints working
- [ ] Step 26: Verify frontend API calls match backend
- [ ] Step 27: Manual integration testing (optional)
- [ ] Step 28: Merge backend branch
- [ ] Step 29: Merge frontend branch
- [ ] Step 30: F058 complete and deployed ✅

---

## Notes

**Important Reminders**:
1. Backend and Frontend can be implemented **in parallel**
2. Both tracks follow strict TDD (tests before code)
3. Backend focuses on API contract correctness
4. Frontend MUST match backend API URLs exactly
5. Both require comprehensive testing (unit + integration/E2E)
6. Both must achieve high test coverage (≥85%)
7. Fix all CRITICAL and HIGH issues before merging

**Backend Success Criteria**:
✅ All 11 API endpoints implemented
✅ Test coverage ≥90% services, ≥85% overall
✅ docs/api-design.md updated
✅ No CRITICAL or HIGH review issues

**Frontend Success Criteria**:
✅ All components implemented
✅ API URLs match backend exactly
✅ Component coverage ≥85%
✅ E2E tests for all critical flows
✅ Accessibility compliant (WCAG 2.1 AA)
✅ Responsive design working
✅ No CRITICAL or HIGH review issues

**Integration Success Criteria**:
✅ Backend API contract stable
✅ Frontend consumes backend APIs correctly
✅ No 404 errors (URL alignment verified)
✅ Both tracks merged successfully

---

**Document End**
