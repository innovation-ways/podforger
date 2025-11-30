# Agent Launch Prompts: F051 - Dynamic Pricing System

**Feature ID**: F051
**Design Document**: `docs/design/DD-F051-Dynamic-Pricing.md`
**Created**: 2025-11-30
**Workflow**: Workflow A - Full Pipeline (9 phases)

---

## AI Development Strategy Context

This document provides ready-to-use prompts for launching AI agents following **Workflow A**.

**Reference Documents**:
- Design Document: `docs/design/DD-F051-Dynamic-Pricing.md`
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A Specification: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`

**Specialized Agent Prompts Used**:
- `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`
- `docs/prompts/agents/05_FRONTEND_IMPLEMENTATION_AGENT.md`
- `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`
- `docs/prompts/agents/08_INTEGRATION_FIXER_AGENT.md`

---

## Workflow Summary

```
Phase 1: Design (COMPLETE - DD-F051 created)
Phase 2: Contract Validation (Verify OpenAPI schema)
Phase 3: Backend Implementation
Phase 4: Frontend Implementation
Phase 5: Code Review
Phase 6: Integration Validation
Phase 7: E2E Testing
Phase 8: Human Approval & Merge
```

---

## Agent 1: Backend Implementation Agent

### Purpose
Implement the backend API endpoint, service, and schemas for dynamic pricing.

### Prerequisites
- Design document reviewed: `docs/design/DD-F051-Dynamic-Pricing.md`
- Feature branch created: `feature/F051-dynamic-pricing`

### Launch Prompt (Copy-Paste)

```
You are an AI Backend Implementation Agent implementing F051: Dynamic Pricing System for PodForger.

READ THESE DOCUMENTS COMPLETELY BEFORE CODING:
1. Design Document: docs/design/DD-F051-Dynamic-Pricing.md
2. Implementation Prompt: docs/prompts/F051-backend-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Database Schema: docs/db_datamodel.md (tables: tier_configurations, subscription_plans)

YOUR MISSION:
Implement the GET /api/v1/pricing endpoint that returns combined tier configuration and subscription pricing data with server-side caching.

CRITICAL REQUIREMENTS (AUTO-FAIL if missing):
✅ TDD: Write tests FIRST, implementation AFTER (RED-GREEN-REFACTOR)
✅ Test coverage >= 85%
✅ Response matches OpenAPI schema in Design Document Section 3.2
✅ CamelCase serialization (not snake_case)
✅ Server-side cache with 5-minute TTL
✅ Single database query (no N+1)
✅ No linting errors (ruff check)
✅ No type errors (mypy)
✅ No security issues (bandit)

FILES TO CREATE:
1. backend/app/schemas/pricing.py - Pydantic schemas
2. backend/app/services/pricing_service.py - Business logic with caching
3. backend/app/api/v1/pricing.py - API endpoint
4. backend/tests/unit/schemas/test_pricing_schema.py
5. backend/tests/unit/services/test_pricing_service.py
6. backend/tests/integration/api/test_pricing_api.py

FILES TO MODIFY:
1. backend/app/api/v1/__init__.py - Register pricing router

WORKFLOW:
1. Create feature branch: git checkout -b feature/F051-dynamic-pricing-backend
2. RED Phase: Write failing tests
3. GREEN Phase: Implement to pass tests
4. REFACTOR Phase: Clean up code
5. Verify: pytest --cov, ruff check, mypy, bandit
6. Generate implementation report: docs/reports/F051-backend-implementation-report.md

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Use raw SQL queries
❌ Hardcode pricing values
❌ Create N+1 queries

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output
- Working API endpoint at `/api/v1/pricing`
- All tests passing with >= 85% coverage
- Implementation report generated

---

## Agent 2: Frontend Implementation Agent

### Purpose
Integrate the Dynamic Pricing API across all frontend components.

### Prerequisites
- Backend implementation complete
- API endpoint working: `GET /api/v1/pricing`

### Launch Prompt (Copy-Paste)

```
You are an AI Frontend Implementation Agent implementing F051: Dynamic Pricing System for PodForger.

READ THESE DOCUMENTS COMPLETELY BEFORE CODING:
1. Design Document: docs/design/DD-F051-Dynamic-Pricing.md
2. Implementation Prompt: docs/prompts/F051-frontend-implementation-prompt.md
3. Implementation Plan: claudedocs/DYNAMIC_PRICING_IMPLEMENTATION_PLAN.md
4. PodForger Guidelines: CLAUDE.md
5. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Replace all hardcoded pricing values with dynamic data from GET /api/v1/pricing API.

CRITICAL ISSUES TO FIX:
- components/landing/PricingSection.tsx: Shows $19 instead of $10, WRONG features
- components/pricing/PricingTable.tsx: Hardcoded $10
- components/tier/UpgradeModal.tsx: Hardcoded "240 minutes", "60-minute", "$10/mo"
- components/tier/UpgradeBanner.tsx: Hardcoded "240 minutes/month"

CRITICAL REQUIREMENTS (AUTO-FAIL if missing):
✅ TDD: Write tests FIRST (RED-GREEN-REFACTOR)
✅ Test coverage >= 85%
✅ NO hardcoded pricing values in any component
✅ All components use usePricing() hook
✅ E2E tests verify dynamic pricing display
✅ No TypeScript errors
✅ No ESLint errors

FILES TO CREATE:
1. frontend/src/types/api/pricing.generated.ts - TypeScript types
2. frontend/lib/utils/pricing.ts - Price formatting utilities
3. frontend/lib/hooks/usePricing.ts - React Query hook
4. frontend/tests/unit/lib/utils/pricing.test.ts
5. frontend/tests/unit/hooks/usePricing.test.ts
6. frontend/tests/e2e/specs/dynamic-pricing.spec.ts

FILES TO MODIFY:
1. frontend/components/landing/PricingSection.tsx - Replace hardcoded $19
2. frontend/components/pricing/PricingTable.tsx - Replace hardcoded $10
3. frontend/components/tier/UpgradeModal.tsx - Replace hardcoded values
4. frontend/components/tier/UpgradeBanner.tsx - Replace hardcoded 240 minutes
5. frontend/app/(dashboard)/dashboard/settings/billing/page.tsx - Dynamic tier data
6. frontend/src/admin/resources/users/UserList.tsx - Add tier column

WORKFLOW:
1. Create feature branch: git checkout -b feature/F051-dynamic-pricing-frontend
2. Create types and utilities (with tests)
3. Create usePricing hook (with tests)
4. Update each component one by one
5. Create E2E tests
6. Verify: npm run test, npm run test:e2e, npm run type-check, npm run lint
7. Generate implementation report: docs/reports/F051-frontend-implementation-report.md

DO NOT:
❌ Leave any hardcoded pricing values
❌ Skip tests
❌ Skip loading states
❌ Skip error handling
❌ Leave TODO comments

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output
- All components using dynamic pricing from API
- All tests passing with >= 85% coverage
- E2E tests passing
- Implementation report generated

---

## Agent 3: Code Reviewer Agent

### Purpose
Review the complete implementation against design document and quality standards.

### Prerequisites
- Backend implementation complete
- Frontend implementation complete
- Implementation reports generated

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F051: Dynamic Pricing System for PodForger.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F051-Dynamic-Pricing.md
2. Review Prompt: docs/prompts/F051-review-prompt.md
3. Backend Implementation Report: docs/reports/F051-backend-implementation-report.md
4. Frontend Implementation Report: docs/reports/F051-frontend-implementation-report.md
5. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the Dynamic Pricing implementation and generate a PASS/FAIL code review report.

REVIEW STAGES (follow in order):
1. OpenAPI Contract Compliance ⚠️ CRITICAL
   - Verify response matches design document Section 3.2
   - Verify TypeScript types match OpenAPI
   - Check camelCase serialization

2. TDD Compliance ⚠️ CRITICAL
   - Backend tests: pytest -v --cov
   - Frontend tests: npm run test --coverage
   - E2E tests: npm run test:e2e
   - Verify coverage >= 85%

3. Backend Review ⚠️ HIGH
   - Schema, service, API endpoint
   - Code quality: ruff, mypy

4. Frontend Review ⚠️ HIGH
   - Verify NO hardcoded pricing values
   - Search: rg "\$10|\$19|240 minute|60-minute" components/
   - Check all components use usePricing()

5. Security Review ⚠️ HIGH
   - bandit scan
   - No sensitive data exposed

6. Performance Review 📊 MEDIUM
   - Cache implementation verified
   - No N+1 queries

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

OUTPUT:
Generate code review report: docs/reports/F051-code-review-report.md

The report must include:
- Stage results table
- Test coverage percentages
- Issues by severity (CRITICAL/HIGH/MEDIUM/LOW)
- PASS/FAIL decision with justification
- Next steps

Start by reading the design document and implementation reports, then systematically review each stage.
```

### Expected Output
- Code review report with PASS/FAIL decision
- All issues categorized by severity
- Next steps documented

---

## Agent 4: Fixer Agent (If Review FAILS)

### Purpose
Fix CRITICAL and HIGH issues identified in code review.

### Prerequisites
- Code review completed with FAIL status
- Code review report available

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for F051: Dynamic Pricing System.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F051-Dynamic-Pricing.md
2. Code Review Report: docs/reports/F051-code-review-report.md (FAILED status)
3. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for F051 has FAILED. The review report contains CRITICAL and HIGH issues that MUST be fixed.

YOUR MISSION:
Fix all CRITICAL and HIGH issues while maintaining test coverage and code quality.

WORKFLOW:
1. Read the code review report completely
2. List all CRITICAL issues (🔴)
3. List all HIGH issues (🟠)
4. For each issue:
   a. Understand what's wrong
   b. Fix the issue (maintain TDD)
   c. Verify the fix works
   d. Document what you changed

5. After ALL fixes:
   - Run all tests: pytest -v (backend), npm run test (frontend)
   - Check coverage >= 85%
   - Run linting: ruff check, npm run lint
   - Run type checks: mypy, npm run type-check
   - Verify all checklists pass

6. Update implementation reports with fixes made
7. Request re-review (return to Agent 3)

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests
❌ Reduce test coverage
❌ Introduce new issues

Start by reading the code review report carefully, then fix each issue systematically.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing with >= 85% coverage
- Ready for re-review

### Next Step
Return to Agent 3 (Code Reviewer) for re-review.

---

## Workflow Diagram

```
┌──────────────────────────────────┐
│ 1. Launch Backend Implementation │
│    Agent                         │
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│ Backend Implemented              │
│ Report: F051-backend-            │
│         implementation-report.md │
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│ 2. Launch Frontend               │
│    Implementation Agent          │
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│ Frontend Implemented             │
│ Report: F051-frontend-           │
│         implementation-report.md │
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│ 3. Launch Code Reviewer Agent    │
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│ Review Report Generated          │
│ Decision: PASS or FAIL?          │
└────────────┬─────────────────────┘
             │
       ┌─────┴─────┐
       │           │
       ▼           ▼
     PASS        FAIL
       │           │
       │           ▼
       │     ┌─────────────────────┐
       │     │ 4. Launch Fixer     │
       │     │    Agent            │
       │     └─────────┬───────────┘
       │               │
       │               ▼
       │         Fix Issues
       │               │
       │               └──────────┐
       │                          │
       ▼                          ▼
     MERGE              Return to Step 3
     ✅                 (Re-review)
```

---

## Implementation Checklist

Use this checklist to track progress:

### Phase 1: Design
- [x] Design document created: `docs/design/DD-F051-Dynamic-Pricing.md`
- [x] Implementation prompts created
- [x] Review prompt created
- [x] Agent launch prompts created (this file)

### Phase 3: Backend Implementation
- [ ] Feature branch created
- [ ] Backend agent launched
- [ ] Schemas implemented
- [ ] Service implemented with caching
- [ ] API endpoint implemented
- [ ] All tests passing (>= 85% coverage)
- [ ] Implementation report generated

### Phase 4: Frontend Implementation
- [ ] Frontend agent launched
- [ ] Types created
- [ ] Utilities created
- [ ] Hook created
- [ ] PricingSection updated (fix $19 → $10)
- [ ] PricingTable updated
- [ ] UpgradeModal updated
- [ ] UpgradeBanner updated
- [ ] Settings billing page updated
- [ ] All tests passing (>= 85% coverage)
- [ ] E2E tests passing
- [ ] Implementation report generated

### Phase 5: Code Review
- [ ] Code reviewer agent launched
- [ ] All 6 stages reviewed
- [ ] Review report generated
- [ ] Decision: PASS / FAIL

### Phase 6-7: Validation
- [ ] Integration validation passed
- [ ] E2E tests passed

### Phase 8: Merge
- [ ] Human approval received
- [ ] Code merged to main
- [ ] Feature deployed

---

## Quick Reference

### Key Files

| File | Purpose |
|------|---------|
| `docs/design/DD-F051-Dynamic-Pricing.md` | Design specification |
| `docs/prompts/F051-backend-implementation-prompt.md` | Backend instructions |
| `docs/prompts/F051-frontend-implementation-prompt.md` | Frontend instructions |
| `docs/prompts/F051-review-prompt.md` | Review instructions |
| `claudedocs/DYNAMIC_PRICING_IMPLEMENTATION_PLAN.md` | Implementation plan |

### Key Commands

```bash
# Backend
cd backend
pytest -v --cov
ruff check app/
mypy app/
bandit -r app/

# Frontend
cd frontend
npm run test
npm run test:e2e
npm run type-check
npm run lint

# API Test
curl http://localhost:8000/api/v1/pricing | python -m json.tool
```

### Success Criteria
- All tests passing
- Coverage >= 85%
- No hardcoded pricing values
- API response matches OpenAPI schema
- Code review PASSED

---

**Document End**
