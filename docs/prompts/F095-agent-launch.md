# F095 Agent Launch Prompts

**Feature**: F095 - Podcast Generation Instructions (LLM Description)
**Design Document**: `docs/design/DD-F095-LLM-Description.md`

---

## Overview

This document contains the prompts to launch each AI agent for implementing F095. Execute them in order.

**Workflow**: A (Full Pipeline) - 9 Phases
**Estimated Time**: 3-4 hours total

---

## Agent Execution Order

1. Backend Implementation Agent
2. Backend Code Review Agent
3. Backend Fixer Agent (if review fails)
4. Frontend Implementation Agent
5. Frontend Code Review Agent
6. Frontend Fixer Agent (if review fails)
7. Integration Testing

---

## Phase 1: Backend Implementation

### Launch Backend Developer Agent

Copy and paste this prompt to launch the backend implementation agent:

```
You are an AI Developer Agent implementing feature F095 for PodForger.

**Feature**: F095 - Podcast Generation Instructions (LLM Description)

**Required Reading** (read these files in order):
1. `CLAUDE.md` - Project conventions and guidelines
2. `docs/design/DD-F095-LLM-Description.md` - Complete design specification
3. `docs/prompts/F095-backend-implementation-prompt.md` - Implementation instructions

**Your Task**:
Implement the backend portion of F095 following strict TDD (Red-Green-Refactor):

1. **Database Migration**: Create Alembic migration for `description_llm` column
2. **Model Changes**: Update Podcast model
3. **Schema Changes**: Update PodcastCreate, PodcastUpdate, PodcastResponse
4. **Service Changes**: Add `podcast_llm_instructions` to all LLM prompt calls
5. **Prompt Templates**: Create seed file to update all 8 templates
6. **Security**: Add prompt injection validation
7. **Tests**: Unit tests and integration tests with ≥85% coverage

**Critical Requirements**:
- Follow TDD: Write tests FIRST, then implement
- Do NOT modify public podcast schemas
- All 8 prompt templates must be updated
- Migration must have working downgrade()
- Test all code you write

**Deliverables**:
1. All code changes committed
2. All tests passing
3. Migration tested (up and down)
4. Implementation report: `docs/reports/F095-backend-implementation-report.md`

Begin by reading the required documents, then implement following TDD.
```

---

## Phase 2: Backend Code Review

### Launch Backend Code Reviewer Agent

After backend implementation is complete, launch the code reviewer:

```
You are an AI Code Reviewer Agent reviewing feature F095 for PodForger.

**Feature**: F095 - Podcast Generation Instructions (LLM Description)

**Required Reading**:
1. `docs/design/DD-F095-LLM-Description.md` - Design specification
2. `docs/prompts/F095-backend-review-prompt.md` - Review checklist

**Your Task**:
Review the backend implementation against the design document.

**Review Focus Areas**:
1. **Database Migration** - Correct column, has downgrade, tested
2. **Model** - description_llm added correctly
3. **Schemas** - All three schemas updated, public schemas EXCLUDED
4. **Prompt Templates** - All 8 updated with new variable
5. **Services** - All LLM calls include new variable
6. **Security** - Prompt injection validation present
7. **Tests** - Coverage ≥85%, all critical paths tested
8. **Documentation** - db_datamodel.md updated

**Critical Checks**:
- description_llm MUST NOT be in public schemas
- All 8 prompt templates MUST have {podcast_llm_instructions}
- Migration downgrade() MUST work

**Deliverables**:
1. Code review report: `docs/reports/F095-backend-code-review-report.md`
2. PASS/FAIL decision
3. List of issues by severity (CRITICAL/HIGH/MEDIUM/LOW)

If CRITICAL or HIGH issues found, status = FAIL.
```

---

## Phase 3: Backend Fix (If Review Fails)

### Launch Backend Fixer Agent

Only run if the code review returned FAIL:

```
You are an AI Fixer Agent resolving code review issues for F095.

**Feature**: F095 - Podcast Generation Instructions (LLM Description)

**Required Reading**:
1. `docs/design/DD-F095-LLM-Description.md` - Design specification
2. `docs/reports/F095-backend-code-review-report.md` - Review findings

**Your Task**:
Fix all CRITICAL and HIGH issues identified in the code review.

**Process**:
1. Read the code review report carefully
2. Identify all CRITICAL and HIGH issues
3. Fix each issue while maintaining existing functionality
4. Ensure all tests still pass after fixes
5. Re-run linting and type checking

**Deliverables**:
1. All issues fixed
2. All tests passing
3. Update implementation report with fixes made

After fixing, request a NEW code review (return to Phase 2).
```

---

## Phase 4: Frontend Implementation

### Launch Frontend Developer Agent

After backend passes review:

```
You are an AI Developer Agent implementing feature F095 frontend for PodForger.

**Feature**: F095 - Podcast Generation Instructions (LLM Description)

**Required Reading** (read these files in order):
1. `CLAUDE.md` - Project conventions and guidelines
2. `docs/design/DD-F095-LLM-Description.md` - Complete design specification
3. `docs/prompts/F095-frontend-implementation-prompt.md` - Implementation instructions

**Your Task**:
Implement the frontend portion of F095 following strict TDD:

1. **TypeScript Types**: Update WizardFormData and API types
2. **Wizard Step1**: Add collapsible section with info box
3. **Edit Form**: Add same collapsible section
4. **Detail View**: Show for owner only
5. **Public Views**: Verify field is NOT shown
6. **Tests**: Unit tests and E2E tests

**Critical Requirements**:
- Section MUST be collapsed by default
- MUST have maxLength="5000" on textarea
- MUST have character counter
- MUST have info box explaining the field
- MUST NOT show in public views
- Dark mode MUST work

**Deliverables**:
1. All code changes committed
2. All tests passing (unit and E2E)
3. TypeScript compiles without errors
4. ESLint passes
5. Implementation report: `docs/reports/F095-frontend-implementation-report.md`

Begin by reading the required documents, then implement following TDD.
```

---

## Phase 5: Frontend Code Review

### Launch Frontend Code Reviewer Agent

```
You are an AI Code Reviewer Agent reviewing F095 frontend for PodForger.

**Feature**: F095 - Podcast Generation Instructions (LLM Description)

**Required Reading**:
1. `docs/design/DD-F095-LLM-Description.md` - Design specification
2. `docs/prompts/F095-frontend-review-prompt.md` - Review checklist

**Your Task**:
Review the frontend implementation against the design document.

**Review Focus Areas**:
1. **TypeScript Types** - descriptionLlm in all required types
2. **Wizard Component** - Collapsible, info box, character counter
3. **Edit Form** - Same functionality as wizard
4. **Detail View** - Shows for owner only
5. **Public Views** - MUST NOT show field
6. **Accessibility** - ARIA attributes, keyboard nav
7. **Dark Mode** - All colors have dark variants
8. **Tests** - Unit and E2E tests passing

**Critical Checks**:
- Section collapsed by default
- maxLength="5000" on textarea
- Character counter present
- descriptionLlm NOT visible in any public view

**Deliverables**:
1. Code review report: `docs/reports/F095-frontend-code-review-report.md`
2. PASS/FAIL decision
3. List of issues by severity

If CRITICAL or HIGH issues found, status = FAIL.
```

---

## Phase 6: Frontend Fix (If Review Fails)

### Launch Frontend Fixer Agent

Only run if the code review returned FAIL:

```
You are an AI Fixer Agent resolving frontend code review issues for F095.

**Feature**: F095 - Podcast Generation Instructions (LLM Description)

**Required Reading**:
1. `docs/design/DD-F095-LLM-Description.md` - Design specification
2. `docs/reports/F095-frontend-code-review-report.md` - Review findings

**Your Task**:
Fix all CRITICAL and HIGH issues identified in the code review.

**Process**:
1. Read the code review report carefully
2. Identify all CRITICAL and HIGH issues
3. Fix each issue while maintaining existing functionality
4. Ensure all tests still pass after fixes
5. Re-run linting and type checking
6. Test visually in browser

**Deliverables**:
1. All issues fixed
2. All tests passing
3. Update implementation report with fixes made

After fixing, request a NEW code review (return to Phase 5).
```

---

## Phase 7: Integration Testing

### Launch Integration Test Agent

After both frontend and backend pass review:

```
You are an AI Integration Testing Agent for F095.

**Feature**: F095 - Podcast Generation Instructions (LLM Description)

**Your Task**:
Perform end-to-end integration testing of the complete feature.

**Test Scenarios**:

1. **Podcast Creation Flow**:
   - Navigate to create podcast wizard
   - Fill basic info including generation instructions
   - Complete wizard
   - Verify podcast created with descriptionLlm saved

2. **Podcast Edit Flow**:
   - Navigate to existing podcast settings
   - Update generation instructions
   - Save changes
   - Verify changes persisted

3. **Owner View**:
   - View own podcast detail
   - Verify generation instructions visible
   - Verify "(Only visible to you)" indicator

4. **Public View**:
   - Log out or use different user
   - View public podcast in library
   - Verify generation instructions NOT visible

5. **API Verification**:
   - GET /api/v1/podcasts/{id} returns descriptionLlm for owner
   - GET /api/v1/public/podcasts/{id} does NOT return descriptionLlm

6. **Prompt Integration**:
   - Trigger article classification (if possible)
   - Verify LLM prompt includes generation instructions

**Deliverables**:
1. Integration test report: `docs/reports/F095-integration-test-report.md`
2. PASS/FAIL for each scenario
3. Any bugs found with reproduction steps
```

---

## Summary Checklist

### Before Starting
- [ ] Design document reviewed and understood
- [ ] All implementation prompts reviewed

### Backend Phase
- [ ] Backend implemented following TDD
- [ ] Backend code review PASSED
- [ ] Migration tested (up and down)
- [ ] All 8 prompt templates updated

### Frontend Phase
- [ ] Frontend implemented following TDD
- [ ] Frontend code review PASSED
- [ ] Works in dark mode
- [ ] Accessible (keyboard, screen reader)

### Integration
- [ ] End-to-end flow works
- [ ] Public views verified safe
- [ ] All reports generated

### Documentation
- [ ] `docs/db_datamodel.md` updated
- [ ] All implementation reports created
- [ ] All code review reports created
- [ ] Integration test report created

---

## Files Created by This Feature

### Design & Prompts
- `docs/design/DD-F095-LLM-Description.md`
- `docs/prompts/F095-backend-implementation-prompt.md`
- `docs/prompts/F095-frontend-implementation-prompt.md`
- `docs/prompts/F095-backend-review-prompt.md`
- `docs/prompts/F095-frontend-review-prompt.md`
- `docs/prompts/F095-agent-launch.md`

### Reports (Generated During Implementation)
- `docs/reports/F095-backend-implementation-report.md`
- `docs/reports/F095-backend-code-review-report.md`
- `docs/reports/F095-frontend-implementation-report.md`
- `docs/reports/F095-frontend-code-review-report.md`
- `docs/reports/F095-integration-test-report.md`

### Code
- `backend/alembic/versions/2025_12_21_*_f095_*.py`
- `database/seed/019_f095_prompt_template_updates.sql`
- `backend/tests/unit/schemas/test_podcast_f095_schema.py`
- `backend/tests/unit/services/test_article_classification_f095.py`
- `backend/tests/integration/api/test_podcast_api_f095.py`
- `frontend/tests/e2e/specs/podcast-llm-description.spec.ts`

---

**Document End**
