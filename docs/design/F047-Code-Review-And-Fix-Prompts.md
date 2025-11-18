# F047: Code Review & Fix Implementation Prompts

**Feature**: F047 Stripe Integration
**Document Type**: Code Review and Fix Implementation Prompts
**Purpose**: Systematic code review and issue remediation
**Created**: 2025-11-18

---

## Overview

This document contains **4 specialized prompts** for code review and fix implementation:

1. **Backend Code Review Agent** - Review backend implementation for quality, security, performance
2. **Frontend Code Review Agent** - Review frontend implementation for accessibility, UX, performance
3. **Backend Fix Implementation Agent** - Implement fixes for backend issues
4. **Frontend Fix Implementation Agent** - Implement fixes for frontend issues

**Execution Order**: Review → Fix (Backend and Frontend can run in parallel)

---

# Prompt 1: Backend Code Review Agent

## Task Summary

Perform comprehensive code review of F047 backend implementation, focusing on code quality, security vulnerabilities, performance bottlenecks, and architectural compliance. Generate detailed report in `docs/reports/F047-Backend-Code-Review-Report.md`.

## Required Reading

**Primary Documents**:
- `docs/design/DD-F047-Backend.md` - Reference specification
- `docs/design/DD-F047-Database.md` - Database schema for validation
- `docs/AI_DEVELOPMENT_GUIDELINE.md` - Quality standards

**Code to Review**:
- `backend/app/services/stripe_service.py`
- `backend/app/services/subscription_service.py`
- `backend/app/services/billing_service.py`
- `backend/app/services/webhook_service.py`
- `backend/app/api/v1/billing.py`
- `backend/app/api/v1/webhooks.py`
- `backend/app/schemas/billing.py`
- `backend/app/models/subscription.py` (and related models)
- `backend/tests/unit/services/test_stripe_service.py` (and related tests)
- `backend/tests/integration/test_subscription_flow.py`

## Review Checklist

### 1. Architecture & Design (25%)

**Compliance with Specification**:
- [ ] All 15+ API endpoints implemented as specified in DD-F047-Backend.md
- [ ] All 8+ webhook handlers implemented correctly
- [ ] Service layer properly abstracts Stripe API calls
- [ ] No business logic in API routes (should be in services)
- [ ] Separation of concerns maintained (routes → services → models)

**Design Patterns**:
- [ ] DRY principle followed (no duplicate code)
- [ ] SOLID principles applied to service classes
- [ ] Proper dependency injection used (via FastAPI Depends)
- [ ] Error handling follows consistent pattern
- [ ] Async/await used correctly throughout

**Code Smells**:
- [ ] No overly complex functions (>50 lines)
- [ ] No deep nesting (>3 levels)
- [ ] No magic numbers (use constants)
- [ ] No commented-out code blocks

### 2. Security Vulnerabilities (30%)

**Critical Security Checks**:
- [ ] Webhook signature verification ALWAYS enforced (never skipped)
- [ ] No PCI violations (no storing full card numbers, CVV)
- [ ] SQL injection prevention (using parameterized queries)
- [ ] No hardcoded API keys or secrets in code
- [ ] Environment variables used for all sensitive config
- [ ] User input validation on all API endpoints
- [ ] Authentication required on protected endpoints
- [ ] Authorization checks for user-owned resources (can't access other users' subscriptions)

**Stripe API Security**:
- [ ] Stripe API errors handled securely (no sensitive data leaked)
- [ ] Idempotency checks prevent duplicate webhook processing
- [ ] Payment method tokens never logged
- [ ] Customer data access follows GDPR principles

**OWASP Top 10**:
- [ ] No injection vulnerabilities
- [ ] No broken authentication
- [ ] No sensitive data exposure
- [ ] No XML external entities (XXE)
- [ ] No broken access control
- [ ] No security misconfiguration
- [ ] No cross-site scripting (XSS)
- [ ] No insecure deserialization
- [ ] No components with known vulnerabilities
- [ ] No insufficient logging and monitoring

### 3. Performance & Optimization (15%)

**Database Queries**:
- [ ] No N+1 query problems
- [ ] Proper use of SQLAlchemy relationships (eager loading where appropriate)
- [ ] Database indexes used correctly
- [ ] Connection pooling configured

**API Performance**:
- [ ] Response times <500ms for simple endpoints
- [ ] Response times <2s for complex operations (subscription creation)
- [ ] Proper pagination on list endpoints
- [ ] Caching used where appropriate (subscription plans)

**Async Operations**:
- [ ] All I/O operations are async (database, Stripe API)
- [ ] No blocking calls in async functions
- [ ] Proper use of asyncio patterns

### 4. Code Quality & Best Practices (20%)

**Code Style**:
- [ ] Passes `ruff check backend/` with no errors
- [ ] Passes `mypy backend/` with strict mode
- [ ] Type hints on all function signatures
- [ ] Docstrings on all public functions (following Google style)
- [ ] Consistent naming conventions (snake_case for functions/variables)

**Error Handling**:
- [ ] All Stripe API calls wrapped in try/except
- [ ] Specific exception types caught (not bare `except:`)
- [ ] Error messages user-friendly (no stack traces exposed)
- [ ] Proper HTTP status codes returned
- [ ] Failed operations logged with context

**Business Logic**:
- [ ] Grandfathered pricing logic correct
- [ ] Proration calculation accurate
- [ ] Minute-based refund calculation correct
- [ ] Anniversary billing implemented correctly
- [ ] A la carte minute expiration logic correct

### 5. Testing & Coverage (10%)

**Test Quality**:
- [ ] Test coverage ≥80% overall
- [ ] Test coverage ≥90% for services
- [ ] Unit tests mock Stripe API correctly
- [ ] Integration tests use Stripe test mode
- [ ] Edge cases covered (failed payments, expired cards, etc.)
- [ ] Test assertions are meaningful (not just "assert True")

**Test Organization**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Test names descriptive (test_subscription_creation_with_valid_card)
- [ ] Fixtures used appropriately
- [ ] No test interdependencies (tests can run in any order)

## Output Format

Generate a detailed report: `docs/reports/F047-Backend-Code-Review-Report.md`

**Report Structure**:

```markdown
# F047 Backend Code Review Report

**Review Date**: YYYY-MM-DD
**Reviewed By**: Backend Code Review Agent
**Code Version**: [Git commit hash]
**Overall Status**: ✅ PASS / ⚠️ PASS WITH ISSUES / ❌ FAIL

---

## Executive Summary

[2-3 paragraphs summarizing overall code quality, major findings, and recommendations]

**Statistics**:
- Total Issues Found: X
- Critical (🔴): X
- High (🟠): X
- Medium (🟡): X
- Low (🔵): X

**Test Coverage**:
- Overall: XX%
- Services: XX%
- API Routes: XX%
- Models: XX%

---

## 1. Architecture & Design

**Rating**: ⭐⭐⭐⭐☆ (4/5)

**Strengths**:
- ✅ Clean separation of concerns between routes, services, and models
- ✅ Service layer properly abstracts Stripe API complexity

**Issues**:

### 🟠 HIGH: Issue #1 - [Title]
**File**: `backend/app/services/stripe_service.py:45`
**Description**: [Detailed description of the issue]
**Impact**: [What problems this causes]
**Recommendation**: [How to fix it]
**Code Example**:
```python
# Current (problematic)
def create_subscription(self, ...):
    # Issue here

# Recommended
async def create_subscription(self, ...):
    # Fix here
```

[... more issues ...]

---

## 2. Security Vulnerabilities

**Rating**: ⭐⭐⭐⭐⭐ (5/5)

**Strengths**:
- ✅ Webhook signature verification properly implemented
- ✅ No PCI compliance violations found

**Issues**:

### 🔴 CRITICAL: Issue #5 - [Title]
[Same format as above]

---

## 3. Performance & Optimization

[Same format as above]

---

## 4. Code Quality & Best Practices

[Same format as above]

---

## 5. Testing & Coverage

[Same format as above]

---

## Summary of Issues

| ID | Severity | Category | File | Line | Description |
|----|----------|----------|------|------|-------------|
| #1 | 🟠 HIGH | Architecture | stripe_service.py | 45 | Missing async on create_subscription |
| #2 | 🟡 MEDIUM | Performance | subscription_service.py | 120 | N+1 query in get_user_subscriptions |
| ... | ... | ... | ... | ... | ... |

---

## Recommendations

### Immediate Actions (Critical/High Issues)
1. [Fix #1] - [Brief description] - **Estimated: 30 min**
2. [Fix #5] - [Brief description] - **Estimated: 1 hour**

### Short-term Improvements (Medium Issues)
1. [Fix #2] - [Brief description] - **Estimated: 45 min**

### Long-term Enhancements (Low Issues)
1. [Refactor] - [Brief description] - **Estimated: 2 hours**

---

## Conclusion

[Final assessment and go/no-go recommendation for production deployment]

**Deployment Readiness**: ✅ READY / ⚠️ READY WITH FIXES / ❌ NOT READY

---

**Generated by**: Backend Code Review Agent
**Report Version**: 1.0
```

## Implementation Steps

### Phase 1: Setup (10 min)

```bash
# Ensure code is accessible
cd /mnt/c/dev/podforger/backend

# Run linters first
ruff check app/ > /tmp/ruff_output.txt
mypy app/ --strict > /tmp/mypy_output.txt

# Run tests with coverage
pytest --cov=app --cov-report=term-missing > /tmp/coverage_output.txt
```

### Phase 2: Automated Checks (20 min)

**2.1 Security Scan**:
```bash
# Check for hardcoded secrets
grep -r "sk_live_" app/
grep -r "whsec_" app/
grep -r "pk_live_" app/

# Check for SQL injection risks
grep -r "execute.*format" app/
grep -r "execute.*%" app/

# Check for PCI violations
grep -ri "card.*number\|cvv\|cvc" app/
```

**2.2 Performance Analysis**:
```bash
# Check for N+1 queries
grep -r "for.*in.*select" app/

# Check for blocking calls in async
grep -r "def.*(" app/ | grep -v "async def"
```

### Phase 3: Manual Code Review (2 hours)

**3.1 Review Service Layer** (45 min):
- Read `stripe_service.py` line by line
- Verify all Stripe API calls are wrapped in try/except
- Check webhook signature verification logic
- Validate idempotency checks

**3.2 Review API Endpoints** (45 min):
- Read `api/v1/billing.py` and `api/v1/webhooks.py`
- Verify authentication/authorization on all protected endpoints
- Check request validation (Pydantic schemas)
- Verify error responses are user-friendly

**3.3 Review Business Logic** (30 min):
- Check grandfathering logic in `subscription_service.py`
- Verify proration calculations
- Validate minute-based refund calculations
- Review anniversary billing implementation

### Phase 4: Generate Report (30 min)

**4.1 Consolidate Findings**:
- Categorize issues by severity and category
- Provide code examples for each issue
- Write clear recommendations with estimates

**4.2 Write Report**:
```bash
# Create report
cat > docs/reports/F047-Backend-Code-Review-Report.md << 'EOF'
[Report content following template above]
EOF
```

### Phase 5: Verification (10 min)

```bash
# Ensure report is valid markdown
mdl docs/reports/F047-Backend-Code-Review-Report.md

# Count issues
grep "###" docs/reports/F047-Backend-Code-Review-Report.md | wc -l
```

## Quality Gates

- [ ] **Report Completeness**: All 5 categories reviewed
- [ ] **Issue Quality**: Each issue has file, line, description, recommendation
- [ ] **Code Examples**: All HIGH/CRITICAL issues have code examples
- [ ] **Severity Accuracy**: Severity ratings match impact
- [ ] **Actionability**: All recommendations have time estimates
- [ ] **Deployment Decision**: Clear go/no-go recommendation

## Deliverables

1. **Report**: `docs/reports/F047-Backend-Code-Review-Report.md`
2. **Issue Summary CSV**: `docs/reports/F047-Backend-Issues-Summary.csv` (optional)
3. **Git commit**: Commit report to repository

---

# Prompt 2: Frontend Code Review Agent

## Task Summary

Perform comprehensive code review of F047 frontend implementation, focusing on accessibility (WCAG 2.1 AA), user experience, performance, and code quality. Generate detailed report in `docs/reports/F047-Frontend-Code-Review-Report.md`.

## Required Reading

**Primary Documents**:
- `docs/design/DD-F047-Frontend.md` - Reference specification
- `docs/design/DD-F047-Backend.md` - API contracts for validation
- `docs/AI_DEVELOPMENT_GUIDELINE.md` - Quality standards

**Code to Review**:
- `frontend/app/(dashboard)/billing/page.tsx`
- `frontend/app/(dashboard)/billing/upgrade/page.tsx`
- `frontend/app/(dashboard)/billing/invoices/page.tsx`
- `frontend/app/(dashboard)/billing/usage/page.tsx`
- `frontend/components/billing/*.tsx` (all 10+ components)
- `frontend/lib/api/billing.ts`
- `frontend/hooks/useBilling.ts`
- `frontend/tests/e2e/billing/*.spec.ts`

## Review Checklist

### 1. Accessibility (WCAG 2.1 AA) (30%)

**Keyboard Navigation**:
- [ ] All interactive elements focusable with Tab key
- [ ] Focus order logical and intuitive
- [ ] No keyboard traps (can escape modals with Esc)
- [ ] Skip navigation links present
- [ ] Focus indicators visible (not removed with CSS)

**Screen Reader Support**:
- [ ] All images have alt text
- [ ] All form inputs have labels (visible or aria-label)
- [ ] ARIA landmarks used correctly (main, nav, aside)
- [ ] ARIA live regions for dynamic content (alerts, toasts)
- [ ] Semantic HTML used (button vs div with onClick)
- [ ] Headings hierarchy correct (h1 → h2 → h3)

**Color & Contrast**:
- [ ] Text contrast ≥4.5:1 for normal text
- [ ] Text contrast ≥3:1 for large text (18px+)
- [ ] Color not sole indicator of information
- [ ] Error messages have icons, not just red color

**Forms & Validation**:
- [ ] Error messages associated with inputs (aria-describedby)
- [ ] Required fields marked (required attribute + visual indicator)
- [ ] Validation errors announced to screen readers
- [ ] Success messages announced

### 2. User Experience & Design (25%)

**Visual Design**:
- [ ] Consistent with existing PodForger design system
- [ ] Proper spacing and alignment
- [ ] Typography hierarchy clear
- [ ] Loading states for async operations
- [ ] Empty states handled (no subscriptions, no invoices)
- [ ] Error states user-friendly

**User Flows**:
- [ ] Upgrade flow intuitive (3 steps max)
- [ ] Cancellation requires confirmation
- [ ] Success states provide next actions
- [ ] Back buttons work correctly
- [ ] Breadcrumbs or navigation clear

**Responsiveness**:
- [ ] Works on mobile (375px width)
- [ ] Works on tablet (768px width)
- [ ] Works on desktop (1920px width)
- [ ] No horizontal scrolling
- [ ] Text remains readable at all sizes
- [ ] Interactive targets ≥44px on mobile

**Stripe Elements Integration**:
- [ ] Stripe Elements loads correctly
- [ ] Payment form styling consistent with app
- [ ] 3D Secure (SCA) handled correctly
- [ ] Payment errors displayed clearly
- [ ] Loading indicators during payment processing

### 3. Performance (15%)

**Load Performance**:
- [ ] Initial page load <2s
- [ ] Time to Interactive (TTI) <3s
- [ ] No layout shifts (CLS < 0.1)
- [ ] Images optimized (WebP, lazy loading)
- [ ] Code splitting implemented (dynamic imports)

**Runtime Performance**:
- [ ] No unnecessary re-renders (React.memo where appropriate)
- [ ] API calls debounced (search inputs)
- [ ] Large lists virtualized (invoice history)
- [ ] No memory leaks (cleanup in useEffect)

**Network Efficiency**:
- [ ] API calls minimized (TanStack Query caching)
- [ ] Optimistic updates where appropriate
- [ ] Pagination on large datasets
- [ ] No redundant API calls

### 4. Code Quality & Best Practices (20%)

**Code Style**:
- [ ] Passes `npm run lint` with no errors
- [ ] Passes `npm run type-check` with strict mode
- [ ] TypeScript types for all props and state
- [ ] Consistent naming conventions (camelCase for functions)
- [ ] No `any` types (use specific types)

**Component Design**:
- [ ] Components focused and single-purpose
- [ ] Props well-typed with interfaces
- [ ] No prop drilling (use Context or state management)
- [ ] Reusable components in `components/` directory
- [ ] Page-specific components co-located

**State Management**:
- [ ] TanStack Query used for server state
- [ ] useState/useReducer for local UI state
- [ ] No unnecessary global state
- [ ] Query keys consistent and typed

**Error Handling**:
- [ ] API errors caught and displayed
- [ ] Error boundaries for component errors
- [ ] Network errors handled gracefully
- [ ] Stripe errors user-friendly

### 5. Testing (10%)

**E2E Tests**:
- [ ] Critical flows tested (upgrade, cancel, purchase)
- [ ] Tests use Stripe test cards
- [ ] Tests verify success messages
- [ ] Tests handle error cases
- [ ] Tests run reliably (no flakiness)

**Test Quality**:
- [ ] Tests describe user behavior, not implementation
- [ ] Tests use accessible selectors (role, label, not class names)
- [ ] Tests wait for async operations correctly
- [ ] Test assertions meaningful

## Output Format

Generate a detailed report: `docs/reports/F047-Frontend-Code-Review-Report.md`

**Report Structure**:

```markdown
# F047 Frontend Code Review Report

**Review Date**: YYYY-MM-DD
**Reviewed By**: Frontend Code Review Agent
**Code Version**: [Git commit hash]
**Overall Status**: ✅ PASS / ⚠️ PASS WITH ISSUES / ❌ FAIL

---

## Executive Summary

[2-3 paragraphs summarizing overall code quality, major findings, and recommendations]

**Statistics**:
- Total Issues Found: X
- Critical (🔴): X
- High (🟠): X
- Medium (🟡): X
- Low (🔵): X

**Accessibility Compliance**: XX% WCAG 2.1 AA compliant

**Performance Metrics**:
- Lighthouse Performance: XX/100
- Lighthouse Accessibility: XX/100
- Lighthouse Best Practices: XX/100

---

## 1. Accessibility (WCAG 2.1 AA)

**Rating**: ⭐⭐⭐☆☆ (3/5)

**Strengths**:
- ✅ All form inputs have proper labels
- ✅ Semantic HTML used consistently

**Issues**:

### 🔴 CRITICAL: Issue #1 - Missing keyboard focus indicators
**Files**: `frontend/components/billing/PlanSelector.tsx:30`
**WCAG Criterion**: 2.4.7 Focus Visible (Level AA)
**Description**: Focus indicators removed with `outline: none` CSS
**Impact**: Keyboard users cannot see which element is focused
**Recommendation**: Remove `outline: none`, or provide custom focus styles with 3:1 contrast ratio
**Code Example**:
```css
/* Current (problematic) */
button:focus {
  outline: none;
}

/* Recommended */
button:focus-visible {
  outline: 2px solid #0066cc;
  outline-offset: 2px;
}
```

[... more issues ...]

---

## 2. User Experience & Design

[Same format as backend report]

---

## 3. Performance

[Same format as backend report]

---

## 4. Code Quality & Best Practices

[Same format as backend report]

---

## 5. Testing

[Same format as backend report]

---

## Summary of Issues

| ID | Severity | Category | File | Line | WCAG | Description |
|----|----------|----------|------|------|------|-------------|
| #1 | 🔴 CRITICAL | Accessibility | PlanSelector.tsx | 30 | 2.4.7 | Missing focus indicators |
| #2 | 🟠 HIGH | UX | StripePaymentForm.tsx | 85 | - | Error messages not announced |
| ... | ... | ... | ... | ... | ... | ... |

---

## Recommendations

### Immediate Actions (Critical/High Issues)
1. [Fix #1] - Add focus indicators to all interactive elements - **Estimated: 1 hour**
2. [Fix #2] - Add aria-live for error announcements - **Estimated: 30 min**

### Short-term Improvements (Medium Issues)
1. [Fix #3] - Optimize images with WebP format - **Estimated: 1 hour**

### Long-term Enhancements (Low Issues)
1. [Refactor] - Extract common form logic to hook - **Estimated: 2 hours**

---

## Accessibility Report Card

| WCAG Criterion | Status | Issues |
|----------------|--------|--------|
| 1.1.1 Non-text Content | ✅ PASS | - |
| 1.4.3 Contrast (Minimum) | ⚠️ PARTIAL | #4 (button contrast low) |
| 2.1.1 Keyboard | ✅ PASS | - |
| 2.4.7 Focus Visible | ❌ FAIL | #1 (focus indicators removed) |
| ... | ... | ... |

**Overall WCAG 2.1 AA Compliance**: 75% (15/20 criteria pass)

---

## Conclusion

[Final assessment and go/no-go recommendation for production deployment]

**Deployment Readiness**: ✅ READY / ⚠️ READY WITH FIXES / ❌ NOT READY

---

**Generated by**: Frontend Code Review Agent
**Report Version**: 1.0
```

## Implementation Steps

### Phase 1: Setup (10 min)

```bash
# Ensure code is accessible
cd /mnt/c/dev/podforger/frontend

# Run linters first
npm run lint > /tmp/eslint_output.txt
npm run type-check > /tmp/tsc_output.txt

# Run Lighthouse audit (if possible)
# lighthouse http://localhost:3000/billing --output=json --output-path=/tmp/lighthouse.json
```

### Phase 2: Automated Accessibility Checks (30 min)

**2.1 Install axe-core**:
```bash
npm install --save-dev @axe-core/playwright
```

**2.2 Run Accessibility Tests**:
```typescript
// tests/e2e/accessibility.spec.ts
import { test, expect } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'

test('billing page has no accessibility violations', async ({ page }) => {
  await page.goto('/billing')
  const results = await new AxeBuilder({ page }).analyze()
  expect(results.violations).toEqual([])
})
```

**2.3 Manual Checks**:
```bash
# Check for missing alt text
grep -r "<img" app/ components/ | grep -v "alt="

# Check for div with onClick (should be button)
grep -r "onClick" components/ | grep "div"

# Check for removed focus outlines
grep -r "outline.*none" app/ components/
```

### Phase 3: Manual Code Review (2.5 hours)

**3.1 Review Accessibility** (1 hour):
- Test keyboard navigation on all pages
- Test screen reader with NVDA/VoiceOver
- Check color contrast with browser dev tools
- Verify ARIA attributes correct

**3.2 Review Components** (1 hour):
- Read all components in `components/billing/`
- Check TypeScript types
- Verify error handling
- Check responsive styles

**3.3 Review User Flows** (30 min):
- Walk through upgrade flow
- Walk through cancellation flow
- Walk through a la carte purchase
- Check edge cases (no invoices, no payment method)

### Phase 4: Generate Report (30 min)

**4.1 Consolidate Findings**:
- Categorize issues by severity and category
- Map accessibility issues to WCAG criteria
- Provide code examples for each issue
- Write clear recommendations with estimates

**4.2 Write Report**:
```bash
# Create report
cat > docs/reports/F047-Frontend-Code-Review-Report.md << 'EOF'
[Report content following template above]
EOF
```

### Phase 5: Verification (10 min)

```bash
# Ensure report is valid markdown
mdl docs/reports/F047-Frontend-Code-Review-Report.md

# Verify all WCAG criteria covered
grep "WCAG" docs/reports/F047-Frontend-Code-Review-Report.md
```

## Quality Gates

- [ ] **Report Completeness**: All 5 categories reviewed
- [ ] **Issue Quality**: Each issue has file, line, description, recommendation
- [ ] **Code Examples**: All HIGH/CRITICAL issues have code examples
- [ ] **WCAG Mapping**: All accessibility issues mapped to WCAG criteria
- [ ] **Actionability**: All recommendations have time estimates
- [ ] **Deployment Decision**: Clear go/no-go recommendation

## Deliverables

1. **Report**: `docs/reports/F047-Frontend-Code-Review-Report.md`
2. **Accessibility Report**: WCAG 2.1 AA compliance scorecard
3. **Git commit**: Commit report to repository

---

# Prompt 3: Backend Fix Implementation Agent

## Task Summary

Implement fixes for all issues identified in `docs/reports/F047-Backend-Code-Review-Report.md`, prioritizing Critical and High severity issues. Follow TDD workflow for all fixes.

## Required Reading

**Primary Documents**:
- `docs/reports/F047-Backend-Code-Review-Report.md` - Issues to fix
- `docs/design/DD-F047-Backend.md` - Original specification
- `docs/AI_DEVELOPMENT_GUIDELINE.md` - TDD workflow

## Objectives

1. Fix all CRITICAL issues (🔴) - **MANDATORY before deployment**
2. Fix all HIGH issues (🟠) - **STRONGLY RECOMMENDED before deployment**
3. Fix MEDIUM issues (🟡) if time permits
4. Document all changes in fix report

## Success Criteria

- [ ] All CRITICAL issues resolved
- [ ] All HIGH issues resolved
- [ ] Test coverage maintained or improved (≥80%)
- [ ] All tests pass after fixes
- [ ] Linter and type checker pass
- [ ] Fix report generated in `docs/reports/F047-Backend-Fixes-Report.md`

## TDD Workflow

For each issue:
1. 🔴 RED: Write test that fails due to the issue
2. 🟢 GREEN: Fix the issue to make test pass
3. 🔵 REFACTOR: Clean up the fix
4. ✅ VERIFY: Run full test suite

## Implementation Steps

### Phase 1: Triage Issues (15 min)

```bash
# Read the code review report
cat docs/reports/F047-Backend-Code-Review-Report.md

# Extract issues by severity
grep "### 🔴" docs/reports/F047-Backend-Code-Review-Report.md > /tmp/critical_issues.txt
grep "### 🟠" docs/reports/F047-Backend-Code-Review-Report.md > /tmp/high_issues.txt

# Count issues
echo "Critical issues: $(grep -c "### 🔴" docs/reports/F047-Backend-Code-Review-Report.md)"
echo "High issues: $(grep -c "### 🟠" docs/reports/F047-Backend-Code-Review-Report.md)"
```

### Phase 2: Fix Critical Issues (varies by issue count)

**For each CRITICAL issue**:

**Example: Issue #1 - Missing async on create_subscription**

**Step 1: Write Failing Test (RED)**
```python
# backend/tests/unit/services/test_stripe_service.py

async def test_create_subscription_is_async():
    """Verify create_subscription is async function."""
    import inspect

    service = StripeService(api_key='sk_test_xxx')
    assert inspect.iscoroutinefunction(service.create_subscription), \
        "create_subscription must be async"
```

**Step 2: Fix the Issue (GREEN)**
```python
# backend/app/services/stripe_service.py

# Before (problematic)
def create_subscription(self, customer_id: str, price_id: str, payment_method_id: str):
    return stripe.Subscription.create(...)

# After (fixed)
async def create_subscription(
    self,
    customer_id: str,
    price_id: str,
    payment_method_id: str
) -> stripe.Subscription:
    return stripe.Subscription.create(...)
```

**Step 3: Run Tests (VERIFY)**
```bash
pytest tests/unit/services/test_stripe_service.py::test_create_subscription_is_async -v
pytest tests/unit/services/ -v  # Run all unit tests
```

**Step 4: Document Fix**
Add to fix tracker:
```markdown
### ✅ Fixed: Issue #1 - Missing async on create_subscription
- **File**: `backend/app/services/stripe_service.py:45`
- **Severity**: 🔴 CRITICAL
- **Fix**: Added `async` keyword to function definition
- **Test**: Added `test_create_subscription_is_async`
- **Time Taken**: 15 minutes
```

**Repeat for all CRITICAL issues**

### Phase 3: Fix High Issues (varies by issue count)

**Same process as Critical issues**:
1. Write failing test (RED)
2. Fix the issue (GREEN)
3. Refactor if needed (REFACTOR)
4. Verify tests pass (VERIFY)
5. Document fix

### Phase 4: Fix Medium Issues (if time permits)

**Prioritize by**:
- Impact on user experience
- Code maintainability improvement
- Future technical debt reduction

### Phase 5: Regression Testing (30 min)

```bash
# Run full test suite
pytest --cov=app --cov-report=term-missing

# Run linters
ruff check app/
mypy app/ --strict

# Check test coverage didn't decrease
# Should be ≥80% overall, ≥90% for services
```

### Phase 6: Generate Fix Report (30 min)

**Report Structure**: `docs/reports/F047-Backend-Fixes-Report.md`

```markdown
# F047 Backend Fixes Report

**Fix Date**: YYYY-MM-DD
**Fixed By**: Backend Fix Implementation Agent
**Code Version**: [Git commit hash]
**Original Report**: `docs/reports/F047-Backend-Code-Review-Report.md`

---

## Summary

**Issues Addressed**:
- 🔴 Critical: X/X fixed (100%)
- 🟠 High: X/X fixed (100%)
- 🟡 Medium: X/Y fixed (Z%)
- 🔵 Low: 0 (deferred)

**Total Time**: X hours

**Test Coverage**:
- Before: XX%
- After: YY%
- Change: +Z%

---

## Fixed Issues

### ✅ Fixed: Issue #1 - Missing async on create_subscription
- **Original Severity**: 🔴 CRITICAL
- **File**: `backend/app/services/stripe_service.py:45`
- **Original Issue**: Function missing `async` keyword, blocking event loop
- **Fix Applied**:
  - Added `async` keyword to function definition
  - Updated all callers to use `await`
  - Added type hint: `-> stripe.Subscription`
- **Tests Added**:
  - `test_create_subscription_is_async` - Verifies function is coroutine
  - Updated 3 existing tests to use `await`
- **Time Taken**: 15 minutes
- **Git Commit**: [hash]

**Code Changes**:
```python
# Before
def create_subscription(self, customer_id: str, price_id: str, payment_method_id: str):
    return stripe.Subscription.create(...)

# After
async def create_subscription(
    self,
    customer_id: str,
    price_id: str,
    payment_method_id: str
) -> stripe.Subscription:
    return stripe.Subscription.create(...)
```

---

### ✅ Fixed: Issue #2 - N+1 query in get_user_subscriptions
[Same detailed format as Issue #1]

---

[... all other fixed issues ...]

---

## Deferred Issues

### 🔵 LOW: Issue #15 - Extract common validation logic
- **Reason**: Low priority, no production impact
- **Recommendation**: Address in refactoring sprint
- **Tracking**: Created GitHub issue #XXX

---

## Test Results

**Before Fixes**:
```
tests/unit/services/ .............. [ 85%]
tests/unit/api/ ......... [ 95%]
tests/integration/ ...... [100%]
---------- coverage: 78% ----------
```

**After Fixes**:
```
tests/unit/services/ ................ [ 88%]
tests/unit/api/ .......... [ 97%]
tests/integration/ ....... [100%]
---------- coverage: 83% ----------
```

**Coverage Improvement**: +5%

---

## Regression Testing

**Linter Results**:
```bash
$ ruff check app/
All checks passed!

$ mypy app/ --strict
Success: no issues found in 45 source files
```

**Integration Tests**:
```bash
$ pytest tests/integration/ -v
======================== 15 passed in 45.23s =========================
```

---

## Deployment Readiness

✅ **All critical issues resolved**
✅ **All high issues resolved**
✅ **Test coverage improved**
✅ **All tests pass**
✅ **Linters pass**

**Status**: ✅ READY FOR DEPLOYMENT

---

## Next Steps

1. **Code Review**: Request review of fixes from senior developer
2. **Staging Deployment**: Deploy to staging environment
3. **Smoke Testing**: Verify subscription creation flow end-to-end
4. **Production Deployment**: Schedule deployment window

---

**Generated by**: Backend Fix Implementation Agent
**Report Version**: 1.0
```

### Phase 7: Commit Changes (10 min)

```bash
# Commit fixes
git add backend/app/services/*.py
git add backend/tests/
git add docs/reports/F047-Backend-Fixes-Report.md

git commit -m "Fix F047 backend code review issues

Resolved all critical and high severity issues from code review:

Critical Issues Fixed:
- #1: Added async to create_subscription
- #5: Fixed webhook signature verification bypass

High Issues Fixed:
- #2: Resolved N+1 query in get_user_subscriptions
- #3: Added proper error handling in billing endpoints

Test Coverage:
- Improved from 78% to 83%
- Added 12 new tests

All tests passing, linters clean.

Reference: docs/reports/F047-Backend-Code-Review-Report.md
Report: docs/reports/F047-Backend-Fixes-Report.md
"
```

## Quality Gates

- [ ] **Fix Completeness**: All CRITICAL and HIGH issues addressed
- [ ] **Test Coverage**: Maintained or improved (≥80%)
- [ ] **Regression Testing**: All tests pass
- [ ] **Code Quality**: Passes ruff and mypy
- [ ] **Documentation**: Fix report generated with details
- [ ] **Git History**: Clear commit messages

## Deliverables

1. **Fixed Code**: Updated Python files in `backend/app/`
2. **New Tests**: Added tests for fixed issues
3. **Fix Report**: `docs/reports/F047-Backend-Fixes-Report.md`
4. **Git Commit**: Single commit with all fixes (or logical groupings)

---

# Prompt 4: Frontend Fix Implementation Agent

## Task Summary

Implement fixes for all issues identified in `docs/reports/F047-Frontend-Code-Review-Report.md`, prioritizing Critical and High severity issues (especially accessibility). Follow TDD workflow for all fixes.

## Required Reading

**Primary Documents**:
- `docs/reports/F047-Frontend-Code-Review-Report.md` - Issues to fix
- `docs/design/DD-F047-Frontend.md` - Original specification
- `docs/AI_DEVELOPMENT_GUIDELINE.md` - TDD workflow
- [WCAG 2.1 Quick Reference](https://www.w3.org/WAI/WCAG21/quickref/) - For accessibility fixes

## Objectives

1. Fix all CRITICAL accessibility issues (🔴) - **MANDATORY for WCAG compliance**
2. Fix all HIGH issues (🟠) - **STRONGLY RECOMMENDED before deployment**
3. Fix MEDIUM issues (🟡) if time permits
4. Document all changes in fix report

## Success Criteria

- [ ] All CRITICAL accessibility issues resolved
- [ ] All HIGH issues resolved
- [ ] WCAG 2.1 AA compliance ≥95%
- [ ] E2E tests pass after fixes
- [ ] Lighthouse Accessibility score ≥90
- [ ] Fix report generated in `docs/reports/F047-Frontend-Fixes-Report.md`

## TDD Workflow

For each issue:
1. 🔴 RED: Write E2E test that fails due to the issue
2. 🟢 GREEN: Fix the issue to make test pass
3. 🔵 REFACTOR: Clean up the fix, ensure no regressions
4. ✅ VERIFY: Run axe accessibility tests

## Implementation Steps

### Phase 1: Triage Issues (15 min)

```bash
# Read the code review report
cat docs/reports/F047-Frontend-Code-Review-Report.md

# Extract accessibility issues
grep "WCAG" docs/reports/F047-Frontend-Code-Review-Report.md > /tmp/accessibility_issues.txt

# Count issues
echo "Critical issues: $(grep -c "### 🔴" docs/reports/F047-Frontend-Code-Review-Report.md)"
echo "High issues: $(grep -c "### 🟠" docs/reports/F047-Frontend-Code-Review-Report.md)"
```

### Phase 2: Fix Critical Accessibility Issues (varies by issue count)

**For each CRITICAL accessibility issue**:

**Example: Issue #1 - Missing keyboard focus indicators**

**Step 1: Write Failing Test (RED)**
```typescript
// tests/e2e/accessibility/focus-indicators.spec.ts

import { test, expect } from '@playwright/test'

test('all interactive elements have visible focus indicators', async ({ page }) => {
  await page.goto('/billing')

  // Focus on upgrade button
  await page.keyboard.press('Tab')

  // Get computed styles
  const upgradeButton = page.locator('text=Upgrade to Pro')
  const outline = await upgradeButton.evaluate((el) => {
    return window.getComputedStyle(el).getPropertyValue('outline')
  })

  // Should have visible outline, not 'none'
  expect(outline).not.toBe('none')
  expect(outline).not.toBe('')
})
```

**Step 2: Fix the Issue (GREEN)**
```typescript
// Before (problematic) - components/billing/PlanSelector.tsx
const buttonStyles = `
  button:focus {
    outline: none;  // ❌ Removes focus indicator
  }
`

// After (fixed)
const buttonStyles = `
  button:focus-visible {
    outline: 2px solid hsl(var(--primary));
    outline-offset: 2px;
  }
`
```

**Step 3: Run Tests (VERIFY)**
```bash
# Run E2E test
npm run test:e2e -- focus-indicators.spec.ts

# Run axe accessibility test
npm run test:e2e -- accessibility.spec.ts
```

**Step 4: Document Fix**
Add to fix tracker:
```markdown
### ✅ Fixed: Issue #1 - Missing keyboard focus indicators
- **File**: `frontend/components/billing/PlanSelector.tsx:30`
- **Severity**: 🔴 CRITICAL
- **WCAG Criterion**: 2.4.7 Focus Visible (Level AA)
- **Fix**: Replaced `outline: none` with visible focus-visible styles
- **Test**: Added `test_focus_indicators_visible`
- **Time Taken**: 20 minutes
```

**Repeat for all CRITICAL issues**

### Phase 3: Fix High Issues (varies by issue count)

**Same process as Critical issues**:
1. Write failing test (RED)
2. Fix the issue (GREEN)
3. Refactor if needed (REFACTOR)
4. Verify tests pass (VERIFY)
5. Document fix

### Phase 4: Fix Medium Issues (if time permits)

**Prioritize by**:
- Impact on user experience
- Performance improvement
- Code maintainability

### Phase 5: Regression Testing (30 min)

```bash
# Run full E2E test suite
npm run test:e2e

# Run Lighthouse audit
lighthouse http://localhost:3000/billing --only-categories=accessibility

# Check bundle size didn't increase
npm run build
du -sh .next/static
```

### Phase 6: Generate Fix Report (30 min)

**Report Structure**: `docs/reports/F047-Frontend-Fixes-Report.md`

```markdown
# F047 Frontend Fixes Report

**Fix Date**: YYYY-MM-DD
**Fixed By**: Frontend Fix Implementation Agent
**Code Version**: [Git commit hash]
**Original Report**: `docs/reports/F047-Frontend-Code-Review-Report.md`

---

## Summary

**Issues Addressed**:
- 🔴 Critical: X/X fixed (100%)
- 🟠 High: X/X fixed (100%)
- 🟡 Medium: X/Y fixed (Z%)
- 🔵 Low: 0 (deferred)

**Total Time**: X hours

**WCAG 2.1 AA Compliance**:
- Before: 75% (15/20 criteria)
- After: 95% (19/20 criteria)
- Improvement: +20%

**Lighthouse Scores**:
| Metric | Before | After | Change |
|--------|--------|-------|--------|
| Performance | 85 | 88 | +3 |
| Accessibility | 72 | 94 | +22 |
| Best Practices | 92 | 95 | +3 |

---

## Fixed Issues

### ✅ Fixed: Issue #1 - Missing keyboard focus indicators
- **Original Severity**: 🔴 CRITICAL
- **WCAG Criterion**: 2.4.7 Focus Visible (Level AA)
- **Files**:
  - `frontend/components/billing/PlanSelector.tsx:30`
  - `frontend/components/billing/SubscriptionCard.tsx:45`
  - `frontend/components/billing/MinutePurchaseModal.tsx:60`
- **Original Issue**: Focus outline removed with CSS, keyboard users couldn't see focus
- **Fix Applied**:
  - Replaced `outline: none` with `focus-visible` styles
  - Added 2px solid outline with primary color
  - Added 2px outline-offset for better visibility
  - Applied to all interactive elements (buttons, links, inputs)
- **Tests Added**:
  - `test_focus_indicators_visible` - Verifies outline property set
  - `test_keyboard_navigation_works` - Tests full Tab order
  - `test_focus_contrast_ratio` - Validates 3:1 contrast
- **Time Taken**: 45 minutes (3 components)
- **Git Commit**: [hash]

**Code Changes**:
```css
/* Before - global.css */
button:focus, a:focus, input:focus {
  outline: none;
}

/* After - global.css */
button:focus-visible, a:focus-visible, input:focus-visible {
  outline: 2px solid hsl(var(--primary));
  outline-offset: 2px;
}
```

---

### ✅ Fixed: Issue #2 - Error messages not announced to screen readers
[Same detailed format as Issue #1]

---

[... all other fixed issues ...]

---

## Deferred Issues

### 🔵 LOW: Issue #12 - Extract common form validation logic
- **Reason**: Low priority, code duplication acceptable for now
- **Recommendation**: Address during refactoring sprint
- **Tracking**: Created GitHub issue #XXX

---

## WCAG 2.1 AA Compliance Report

| WCAG Criterion | Before | After | Status |
|----------------|--------|-------|--------|
| 1.1.1 Non-text Content | ✅ PASS | ✅ PASS | Maintained |
| 1.4.3 Contrast (Minimum) | ⚠️ PARTIAL | ✅ PASS | **Fixed (#4)** |
| 2.1.1 Keyboard | ✅ PASS | ✅ PASS | Maintained |
| 2.4.7 Focus Visible | ❌ FAIL | ✅ PASS | **Fixed (#1)** |
| 3.3.1 Error Identification | ⚠️ PARTIAL | ✅ PASS | **Fixed (#2)** |
| 3.3.2 Labels or Instructions | ✅ PASS | ✅ PASS | Maintained |
| 4.1.3 Status Messages | ❌ FAIL | ✅ PASS | **Fixed (#3)** |
| ... | ... | ... | ... |

**Overall Compliance**: 95% (19/20 criteria pass)
**Remaining Issue**: 4.1.2 Name, Role, Value (MEDIUM priority, deferred)

---

## Test Results

**Before Fixes**:
```
E2E Tests: 12 passed, 3 failed
Accessibility Violations: 8 (4 critical, 4 high)
Lighthouse Accessibility: 72/100
```

**After Fixes**:
```
E2E Tests: 15 passed, 0 failed
Accessibility Violations: 1 (low)
Lighthouse Accessibility: 94/100
```

**New Tests Added**: 6 accessibility-specific tests

---

## Regression Testing

**Linter Results**:
```bash
$ npm run lint
✔ No ESLint warnings or errors

$ npm run type-check
✔ No TypeScript errors
```

**E2E Tests**:
```bash
$ npm run test:e2e
======================== 15 passed in 2.34min =========================
```

**Bundle Size**:
```
Before: 245 KB
After: 247 KB
Change: +2 KB (acceptable, focus styles added)
```

---

## Deployment Readiness

✅ **All critical accessibility issues resolved**
✅ **All high issues resolved**
✅ **WCAG 2.1 AA compliance: 95%**
✅ **All E2E tests pass**
✅ **Lighthouse Accessibility: 94/100**

**Status**: ✅ READY FOR DEPLOYMENT

---

## Next Steps

1. **Accessibility Audit**: Request audit from accessibility specialist
2. **Staging Deployment**: Deploy to staging environment
3. **User Testing**: Test with keyboard-only users and screen reader users
4. **Production Deployment**: Schedule deployment window

---

**Generated by**: Frontend Fix Implementation Agent
**Report Version**: 1.0
```

### Phase 7: Commit Changes (10 min)

```bash
# Commit fixes
git add frontend/app/
git add frontend/components/
git add frontend/tests/
git add docs/reports/F047-Frontend-Fixes-Report.md

git commit -m "Fix F047 frontend code review issues

Resolved all critical and high severity issues from code review:

Critical Accessibility Fixes:
- #1: Added focus-visible indicators (WCAG 2.4.7)
- #2: Added aria-live for error announcements (WCAG 3.3.1)
- #3: Added status messages for dynamic content (WCAG 4.1.3)

High Issues Fixed:
- #4: Improved button contrast to 4.5:1 (WCAG 1.4.3)
- #5: Optimized images with WebP format

WCAG 2.1 AA Compliance:
- Improved from 75% to 95%
- Lighthouse Accessibility: 72 → 94

All E2E tests passing, no regressions.

Reference: docs/reports/F047-Frontend-Code-Review-Report.md
Report: docs/reports/F047-Frontend-Fixes-Report.md
"
```

## Quality Gates

- [ ] **Fix Completeness**: All CRITICAL and HIGH issues addressed
- [ ] **WCAG Compliance**: ≥95% criteria passing
- [ ] **Lighthouse Score**: Accessibility ≥90
- [ ] **Regression Testing**: All E2E tests pass
- [ ] **Code Quality**: Passes ESLint and TypeScript
- [ ] **Documentation**: Fix report generated with details
- [ ] **Git History**: Clear commit messages

## Deliverables

1. **Fixed Code**: Updated TypeScript/TSX files in `frontend/`
2. **New Tests**: Added E2E tests for fixed issues
3. **Fix Report**: `docs/reports/F047-Frontend-Fixes-Report.md`
4. **Git Commit**: Single commit with all fixes (or logical groupings)

---

## Execution Summary

**Recommended Workflow**:

1. **Parallel Code Reviews** (can run simultaneously):
   - Launch Backend Code Review Agent → Generates report (3 hours)
   - Launch Frontend Code Review Agent → Generates report (3 hours)

2. **Sequential Fix Implementation** (after reports ready):
   - Launch Backend Fix Implementation Agent → Fixes issues (2-4 hours)
   - Launch Frontend Fix Implementation Agent → Fixes issues (2-4 hours)

**Total Time Estimate**:
- Code Reviews: 3 hours (parallel)
- Fixes: 4-8 hours (can be parallel if issues independent)
- **Total**: 7-11 hours

**Quality Assurance**:
- Both review reports generated before fixes start
- All CRITICAL and HIGH issues addressed
- Test coverage maintained or improved
- WCAG 2.1 AA compliance ≥95%
- Deployment-ready after fixes complete

---

**Document Version**: 1.0
**Last Updated**: 2025-11-18
**Usage**: Copy individual prompts when launching specialized agents
