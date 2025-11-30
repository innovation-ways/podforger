# Code Review Prompt: F051 - Dynamic Pricing System

**Feature ID**: F051
**Design Document**: `docs/design/DD-F051-Dynamic-Pricing.md`
**Implementation Reports**:
- Backend: `docs/reports/F051-backend-implementation-report.md`
- Frontend: `docs/reports/F051-frontend-implementation-report.md`
**Target Agent**: Code Reviewer Agent
**Created**: 2025-11-30
**Workflow**: Workflow A - Phase 4 (Code Review)

---

## AI Development Strategy Context

This review follows the **AI Development Strategy** specialized agent prompt:
- **Primary Agent**: `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`
- **Review Focus**: Contract compliance, TDD verification, security, performance
- **Pass Criteria**: Zero CRITICAL + Zero HIGH issues

**Reference Documents**:
- Design Document: `docs/design/DD-F051-Dynamic-Pricing.md`
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A Phase 4: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md#phase-4-code-review`

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the Dynamic Pricing System implementation for PodForger.

**Goal**: Verify implementation matches design document, follows TDD, meets security standards, and produces PASS/FAIL decision.

---

## Required Reading (Read These FIRST)

1. **Design Document**: `docs/design/DD-F051-Dynamic-Pricing.md`
2. **Backend Implementation Report**: `docs/reports/F051-backend-implementation-report.md`
3. **Frontend Implementation Report**: `docs/reports/F051-frontend-implementation-report.md`
4. **AI Development Guideline**: `docs/AI_DEVELOPMENT_GUIDELINE.md`
5. **PodForger Guidelines**: `CLAUDE.md`

---

## Review Stages

Review the implementation in **6 stages**, documenting findings for each:

```
Stage 1: OpenAPI Contract Compliance ⚠️ CRITICAL
Stage 2: TDD Compliance ⚠️ CRITICAL
Stage 3: Backend Review ⚠️ HIGH
Stage 4: Frontend Review ⚠️ HIGH
Stage 5: Security Review ⚠️ HIGH
Stage 6: Performance Review 📊 MEDIUM
```

---

## Stage 1: OpenAPI Contract Compliance ⚠️ CRITICAL

### 1.1 Verify API Response Structure

**Commands to Run**:
```bash
# Start backend and test endpoint
curl http://localhost:8000/api/v1/pricing | python -m json.tool

# Check response against OpenAPI schema in Design Document Section 3.2
```

**Checklist**:
- [ ] Response matches OpenAPI schema exactly
- [ ] All required fields present: `tiers`, `currentUserTier`
- [ ] Tier objects have all required fields:
  - `tierName`, `displayName`, `monthlyMinutesQuota`
  - `maxPodcasts`, `maxEpisodeDurationMinutes`, `retentionDays`
  - `features`, `pricing`, `isHighlighted`, `ctaText`, `sortOrder`
- [ ] CamelCase serialization working (not snake_case)
- [ ] `pricing` field present with `priceCents`, `currency`, `billingInterval`
- [ ] Nullable fields handled correctly (`maxPodcasts`, `pricing`)

**Critical Issues** (FAIL if any):
- ❌ Response structure doesn't match OpenAPI schema
- ❌ Missing required fields
- ❌ Wrong case (snake_case instead of camelCase)

---

### 1.2 Verify TypeScript Types Match

**Commands to Run**:
```bash
# Compare TypeScript types with actual API response
cat frontend/src/types/api/pricing.generated.ts

# Run TypeScript type check
cd frontend && npm run type-check
```

**Checklist**:
- [ ] TypeScript interfaces match OpenAPI schema
- [ ] No `any` types used
- [ ] Type check passes without errors

---

## Stage 2: TDD Compliance ⚠️ CRITICAL

### 2.1 Backend Test Verification

**Commands to Run**:
```bash
cd backend

# Run all tests
pytest -v

# Check coverage for new code
pytest --cov=backend/app/schemas/pricing --cov=backend/app/services/pricing_service --cov=backend/app/api/v1/pricing --cov-report=term-missing

# Verify no skipped tests
pytest -v | grep "SKIPPED"
```

**Checklist**:
- [ ] All backend tests pass (100% pass rate)
- [ ] Test coverage >= 85% for new code
- [ ] No skipped tests
- [ ] Tests exist for:
  - Schema validation
  - Service methods (get_pricing, cache behavior)
  - API endpoint (public access, authenticated access)
  - Edge cases (empty tiers, missing pricing)

**Critical Issues** (FAIL if any):
- ❌ Any tests failing
- ❌ Coverage < 85%
- ❌ Critical paths not tested

---

### 2.2 Frontend Test Verification

**Commands to Run**:
```bash
cd frontend

# Run all tests
npm run test

# Check coverage
npm run test:coverage

# Run E2E tests
npm run test:e2e -- --grep "Dynamic Pricing"
```

**Checklist**:
- [ ] All frontend unit tests pass
- [ ] All E2E tests pass
- [ ] Test coverage >= 85% for new code
- [ ] Tests exist for:
  - `formatPrice()` utility
  - `usePricing()` hook
  - PricingSection component
  - UpgradeModal component
  - UpgradeBanner component
  - E2E: Dynamic pricing display

---

## Stage 3: Backend Review ⚠️ HIGH

### 3.1 Schema Review

**File**: `backend/app/schemas/pricing.py`

**Commands to Run**:
```bash
# Check schema file exists and structure
cat backend/app/schemas/pricing.py

# Run mypy type check
mypy backend/app/schemas/pricing.py
```

**Checklist**:
- [ ] `PricingInfo` schema complete
- [ ] `TierFeatures` schema complete
- [ ] `PricingTier` schema complete
- [ ] `PricingResponse` schema complete
- [ ] ConfigDict settings correct (from_attributes, alias_generator)
- [ ] No type errors (mypy passes)

---

### 3.2 Service Review

**File**: `backend/app/services/pricing_service.py`

**Checklist**:
- [ ] `get_pricing()` method implemented
- [ ] Cache mechanism implemented with 5-minute TTL
- [ ] `invalidate_cache()` method exists
- [ ] Database queries use ORM (no raw SQL)
- [ ] Single query pattern (no N+1 queries)
- [ ] Error handling present
- [ ] Type hints on all methods

---

### 3.3 API Endpoint Review

**File**: `backend/app/api/v1/pricing.py`

**Checklist**:
- [ ] Endpoint registered at `/api/v1/pricing`
- [ ] GET method only
- [ ] Response model is `PricingResponse`
- [ ] Authentication optional (uses `get_optional_current_user`)
- [ ] Docstring present
- [ ] Router registered in `__init__.py`

---

### 3.4 Backend Code Quality

**Commands to Run**:
```bash
cd backend

# Linting
ruff check app/schemas/pricing.py app/services/pricing_service.py app/api/v1/pricing.py

# Type checking
mypy app/schemas/pricing.py app/services/pricing_service.py app/api/v1/pricing.py

# Security scan
bandit -r app/schemas/pricing.py app/services/pricing_service.py app/api/v1/pricing.py
```

**Checklist**:
- [ ] No linting errors (ruff)
- [ ] No type errors (mypy)
- [ ] No security issues (bandit)

---

## Stage 4: Frontend Review ⚠️ HIGH

### 4.1 Verify Hardcoded Values Removed

**Commands to Run**:
```bash
cd frontend

# Search for hardcoded $10 or $19
rg "\\\$10|\\\$19" components/ --glob "!*.test.*"

# Search for hardcoded "240 minutes"
rg "240 minute" components/ --glob "!*.test.*"

# Search for hardcoded "60-minute"
rg "60-minute|60 minute" components/ --glob "!*.test.*"
```

**Checklist**:
- [ ] No hardcoded `$10` in components
- [ ] No hardcoded `$19` in components
- [ ] No hardcoded "240 minutes" in components
- [ ] No hardcoded "60-minute" in components
- [ ] All pricing values come from API

**Critical Issues** (FAIL if any):
- ❌ Any hardcoded pricing values remain

---

### 4.2 Component Review

**Files to Review**:
- `frontend/components/landing/PricingSection.tsx`
- `frontend/components/pricing/PricingTable.tsx`
- `frontend/components/tier/UpgradeModal.tsx`
- `frontend/components/tier/UpgradeBanner.tsx`

**Checklist for Each Component**:
- [ ] Uses `usePricing()` hook
- [ ] Has loading state handling
- [ ] Has error state handling
- [ ] Uses `formatPrice()` for prices
- [ ] Uses correct data-testid attributes for E2E tests

---

### 4.3 Hook and Utility Review

**Files**:
- `frontend/lib/hooks/usePricing.ts`
- `frontend/lib/utils/pricing.ts`

**Checklist**:
- [ ] `usePricing()` hook uses correct query key
- [ ] Stale time set to 1 hour
- [ ] `formatPrice()` handles null/undefined/zero
- [ ] `formatPrice()` formats correctly (cents to dollars)
- [ ] Helper hooks exist (`useProTier`, `useUpgradeTier`)

---

### 4.4 Frontend Code Quality

**Commands to Run**:
```bash
cd frontend

# TypeScript check
npm run type-check

# ESLint
npm run lint
```

**Checklist**:
- [ ] No TypeScript errors
- [ ] No ESLint errors

---

## Stage 5: Security Review ⚠️ HIGH

### 5.1 Backend Security

**Commands to Run**:
```bash
cd backend
bandit -r app/schemas/pricing.py app/services/pricing_service.py app/api/v1/pricing.py -ll
```

**Checklist**:
- [ ] No SQL injection vulnerabilities (using ORM)
- [ ] No hardcoded secrets
- [ ] Public endpoint doesn't expose sensitive data
- [ ] `stripe_price_id` is intended to be public (used for checkout)
- [ ] No CRITICAL or HIGH bandit issues

---

### 5.2 Frontend Security

**Checklist**:
- [ ] No sensitive data in client-side code
- [ ] API calls use proper error handling
- [ ] No XSS vulnerabilities (React escapes by default)

---

## Stage 6: Performance Review 📊 MEDIUM

### 6.1 Backend Performance

**Checklist**:
- [ ] Server-side cache implemented (5-minute TTL)
- [ ] Single database query (no N+1)
- [ ] Uses LEFT JOIN for tier + pricing data
- [ ] Cache invalidation method exists

**Commands to Test**:
```bash
# First request (cache miss)
time curl http://localhost:8000/api/v1/pricing

# Second request (cache hit - should be faster)
time curl http://localhost:8000/api/v1/pricing
```

---

### 6.2 Frontend Performance

**Checklist**:
- [ ] Client-side cache (1 hour stale time)
- [ ] Loading states prevent layout shifts
- [ ] Components handle missing data gracefully

---

## Review Summary Template

```markdown
# F051 Code Review Report

**Feature**: Dynamic Pricing System
**Reviewer**: [AI Code Reviewer Agent]
**Date**: YYYY-MM-DD
**Status**: PASS / FAIL

## Stage Results

| Stage | Result | Critical Issues | High Issues |
|-------|--------|-----------------|-------------|
| 1. OpenAPI Contract | PASS/FAIL | 0 | 0 |
| 2. TDD Compliance | PASS/FAIL | 0 | 0 |
| 3. Backend Review | PASS/FAIL | 0 | 0 |
| 4. Frontend Review | PASS/FAIL | 0 | 0 |
| 5. Security Review | PASS/FAIL | 0 | 0 |
| 6. Performance Review | GOOD/ACCEPTABLE | 0 | 0 |

## Test Results

**Backend**:
- Tests: X passed, X failed
- Coverage: XX%

**Frontend**:
- Unit Tests: X passed, X failed
- E2E Tests: X passed, X failed
- Coverage: XX%

## Issues Found

### CRITICAL (Must Fix)
1. [None / List issues]

### HIGH (Should Fix)
1. [None / List issues]

### MEDIUM (Can Defer)
1. [None / List issues]

### LOW (Nice to Have)
1. [None / List issues]

## Verification Commands Used

```bash
# Backend tests
pytest -v --cov=backend

# Frontend tests
npm run test
npm run test:e2e

# Linting
ruff check backend/
npm run lint

# Type checking
mypy backend/
npm run type-check

# Security
bandit -r backend/app/
```

## Final Decision

**Decision**: PASS / FAIL

**Justification**: [Explain decision]

**Next Steps**:
- If PASS: Ready for merge
- If FAIL: Launch Fixer Agent
```

---

## PASS/FAIL Decision Criteria

### PASS Requirements (ALL must be true):
- Zero CRITICAL issues
- Zero HIGH issues
- Backend test coverage >= 85%
- Frontend test coverage >= 85%
- All tests passing
- No linting errors
- No type errors
- No security vulnerabilities
- No hardcoded pricing values

### FAIL Triggers (ANY triggers FAIL):
- ❌ Any CRITICAL issue
- ❌ Any HIGH issue unresolved
- ❌ Test coverage < 85%
- ❌ Any tests failing
- ❌ Hardcoded pricing values found
- ❌ OpenAPI schema mismatch
- ❌ Security vulnerabilities

---

## Output Deliverables

Generate a comprehensive code review report:

**File**: `docs/reports/F051-code-review-report.md`

**Report Must Include**:
- Review summary (all 6 stages)
- Test results with coverage
- Issues categorized by severity
- Verification commands used
- PASS/FAIL decision with justification
- Next steps

---

**Prompt End**
