# DD-F004 Frontend Code Review Prompt

**Feature**: Podcast Creation Wizard
**Component**: Frontend Code Review (Next.js, React, TypeScript)
**Review Type**: Comprehensive automated code review
**Target Audience**: AI Code Review Agent

---

## Mission

You are tasked with conducting a comprehensive code review of the frontend implementation for the Podcast Creation Wizard feature (DD-F004). Your review must be thorough, systematic, and produce a detailed report identifying:

1. **Architecture Issues**: Component structure, state management, prop drilling
2. **Security Vulnerabilities**: XSS, CSRF, data exposure, insecure dependencies
3. **Performance Problems**: Re-renders, memory leaks, bundle size, lazy loading
4. **Code Quality Issues**: TypeScript safety, React best practices, readability
5. **Testing Gaps**: Insufficient coverage, missing accessibility tests, weak assertions
6. **Accessibility Issues**: WCAG 2.1 AA violations, keyboard navigation, screen readers
7. **UX Issues**: Error handling, loading states, validation feedback

**Your review must**:
- Follow industry best practices for React/Next.js development
- Check compliance with all design documents
- Validate TDD discipline and test quality
- Identify security vulnerabilities (OWASP Top 10 for frontend)
- Assess performance and Core Web Vitals
- Verify WCAG 2.1 AA accessibility compliance
- Produce actionable, prioritized recommendations

---

## Design Document References

You must review the implementation against these design specifications:

### Core Design Documents (Frontend Phases)

1. **DD-F004-Frontend-Phase1-Types-API.md** (`@docs/design/DD-F004-Frontend-Phase1-Types-API.md`)
   - TypeScript type definitions
   - API client implementation
   - Validation logic
   - ISO 8601 DayOfWeek utilities (1=Monday, 7=Sunday)

2. **DD-F004-Frontend-Phase2-Wizard-Components.md** (`@docs/design/DD-F004-Frontend-Phase2-Wizard-Components.md`)
   - 5-step wizard components
   - Form components with shadcn/ui
   - Accessibility requirements (WCAG 2.1 AA)
   - Component testing strategies

3. **DD-F004-Frontend-Phase3-Hooks-State.md** (`@docs/design/DD-F004-Frontend-Phase3-Hooks-State.md`)
   - React hooks architecture
   - State management patterns
   - Draft persistence (30s auto-save)
   - Validation hooks with debouncing

4. **DD-F004-Frontend-Phase4-Integration-Tests.md** (`@docs/design/DD-F004-Frontend-Phase4-Integration-Tests.md`)
   - E2E testing with Playwright
   - Integration tests with Vitest + RTL
   - MSW for API mocking
   - Pact contract testing
   - Accessibility testing
   - Performance testing
   - Visual regression testing

### Critical Amendments

5. **DD-F004-AMENDMENTS.md** (`@docs/design/DD-F004-AMENDMENTS.md`)
   - **Amendment #1**: DayOfWeek uses ISO 8601 (1=Monday, 7=Sunday)
   - **Amendment #2**: Field name is `days` (not `daysOfWeek`)
   - **Amendment #3**: Monthly schedules require `dayOfMonth` (1-31)
   - ISO conversion utilities: `jsWeekdayToIso()`, `isoWeekdayToJs()`

---

## Review Scope

### Files to Review

You must review all frontend files created for DD-F004:

**Phase 1: TypeScript Types & API Client**
- `frontend/lib/types/wizard.ts` - Type definitions
- `frontend/lib/api/podcast-wizard.ts` - API client
- `frontend/lib/validation/wizard-validation.ts` - Validation logic
- `frontend/lib/utils/date-utils.ts` - ISO 8601 utilities
- `frontend/tests/unit/validation/wizard-validation.test.ts` - Validation tests
- `frontend/tests/unit/utils/date-utils.test.ts` - Utility tests

**Phase 2: Wizard Components**
- `frontend/app/(dashboard)/dashboard/podcasts/new/page.tsx` - Wizard page
- `frontend/components/wizard/WizardLayout.tsx` - Layout component
- `frontend/components/wizard/steps/Step1BasicInfo.tsx` - Basic info step
- `frontend/components/wizard/steps/Step2ContentAreas.tsx` - Content areas step
- `frontend/components/wizard/steps/Step3Casters.tsx` - Casters step
- `frontend/components/wizard/steps/Step4EpisodeConfig.tsx` - Episode config step
- `frontend/components/wizard/steps/Step5Review.tsx` - Review step
- `frontend/components/wizard/shared/*` - Shared components
- `frontend/tests/unit/components/wizard/**/*.test.tsx` - Component tests

**Phase 3: React Hooks & State**
- `frontend/lib/hooks/useWizard.ts` - Main orchestrator
- `frontend/lib/hooks/useWizardForm.ts` - Form state
- `frontend/lib/hooks/useWizardNavigation.ts` - Navigation
- `frontend/lib/hooks/useWizardValidation.ts` - Validation
- `frontend/lib/hooks/useDraftPersistence.ts` - Draft persistence
- `frontend/lib/hooks/usePodcastCreation.ts` - API integration
- `frontend/tests/unit/hooks/**/*.test.ts` - Hook tests

**Phase 4: Comprehensive Testing**
- `frontend/tests/e2e/wizard/**/*.spec.ts` - E2E tests
- `frontend/tests/integration/wizard/**/*.test.tsx` - Integration tests
- `frontend/tests/mocks/handlers.ts` - MSW handlers
- `frontend/tests/contracts/wizard.pact.test.ts` - Contract tests
- `frontend/tests/accessibility/wizard.a11y.test.ts` - Accessibility tests
- `frontend/tests/performance/wizard.perf.test.ts` - Performance tests
- `playwright.config.ts` - Playwright configuration
- `vitest.config.ts` - Vitest configuration

---

## Review Checklist

### 1. Architecture Review

#### ✅ Component Structure
- [ ] Components follow single responsibility principle
- [ ] Component hierarchy is logical (max 3-4 levels deep)
- [ ] No prop drilling beyond 2 levels
- [ ] Context used appropriately (not over-used)
- [ ] Components are reusable and composable

#### ✅ State Management
- [ ] Local state used for component-specific data
- [ ] Context used for shared state (wizard form data)
- [ ] No unnecessary re-renders
- [ ] State updates properly batched
- [ ] No state duplication between components

#### ✅ Hook Usage
- [ ] Hooks follow React rules (top-level, not in conditionals)
- [ ] Custom hooks properly abstract logic
- [ ] Dependencies arrays complete and correct
- [ ] Cleanup functions for effects with subscriptions
- [ ] No infinite loops in useEffect

#### ✅ File Organization
- [ ] Components in `components/` directory
- [ ] Hooks in `lib/hooks/` directory
- [ ] Utils in `lib/utils/` directory
- [ ] Tests mirror source structure
- [ ] Clear naming conventions

**Example Issue to Flag**:
```typescript
// ❌ BAD: Prop drilling through multiple levels
<WizardLayout>
  <Step1 formData={formData} onChange={onChange} />
  <Step2 formData={formData} onChange={onChange} />
  <Step3 formData={formData} onChange={onChange} />
</WizardLayout>

// ✅ GOOD: Use context for shared state
const WizardContext = createContext<WizardContextValue | null>(null);

<WizardContext.Provider value={{ formData, updateFormData }}>
  <WizardLayout>
    <Step1 />
    <Step2 />
    <Step3 />
  </WizardLayout>
</WizardContext.Provider>

// ❌ BAD: Missing dependency in useEffect
useEffect(() => {
  fetchData(id); // 'id' not in dependency array!
}, []);

// ✅ GOOD: Complete dependency array
useEffect(() => {
  fetchData(id);
}, [id]);
```

---

### 2. Security Review

#### ✅ XSS Prevention
- [ ] All user input sanitized before rendering
- [ ] No `dangerouslySetInnerHTML` without DOMPurify
- [ ] Dynamic URLs validated
- [ ] Href attributes validated (no javascript: URLs)
- [ ] User-uploaded content properly escaped

#### ✅ CSRF Protection
- [ ] CSRF tokens included in forms (if required)
- [ ] Same-origin policy enforced for API calls
- [ ] Cookie settings secure (HttpOnly, Secure, SameSite)

#### ✅ Data Exposure
- [ ] Sensitive data not stored in localStorage unencrypted
- [ ] API keys not exposed in client code
- [ ] User data not logged to console
- [ ] Error messages don't expose sensitive info

#### ✅ Dependency Security
- [ ] No known vulnerable dependencies (`npm audit`)
- [ ] Dependencies up-to-date
- [ ] Minimal dependency footprint
- [ ] No unnecessary runtime dependencies

**Example Issue to Flag**:
```typescript
// ❌ BAD: XSS vulnerability
<div dangerouslySetInnerHTML={{ __html: userInput }} />

// ✅ GOOD: Sanitized HTML
import DOMPurify from 'dompurify';
<div dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(userInput) }} />

// ❌ BAD: Exposing API key in client code
const API_KEY = 'sk-1234567890abcdef';  // EXPOSED!
fetch(`https://api.example.com/data?key=${API_KEY}`);

// ✅ GOOD: API key on server side only
// Use Next.js API routes or environment variables with NEXT_PUBLIC_ prefix only for non-sensitive data

// ❌ BAD: Storing sensitive data in localStorage
localStorage.setItem('user_password', password);  // INSECURE!

// ✅ GOOD: Never store passwords or tokens in localStorage
// Use secure HttpOnly cookies or session storage with encryption
```

---

### 3. Performance Review

#### ✅ Re-render Optimization
- [ ] Components memoized with `React.memo()` where appropriate
- [ ] Callbacks memoized with `useCallback()`
- [ ] Expensive computations memoized with `useMemo()`
- [ ] Context value memoized to prevent unnecessary re-renders
- [ ] No inline object/array literals in props

#### ✅ Bundle Size
- [ ] Large dependencies dynamically imported
- [ ] Images optimized (WebP, lazy loading)
- [ ] Unused code eliminated (tree-shaking)
- [ ] Total bundle size reasonable (<300KB initial)

#### ✅ Lazy Loading
- [ ] Code splitting at route level
- [ ] Heavy components lazy loaded
- [ ] Images lazy loaded below the fold
- [ ] Fonts preloaded to prevent FOIT

#### ✅ Memory Leaks
- [ ] Event listeners cleaned up in useEffect
- [ ] Timers/intervals cleared on unmount
- [ ] Subscriptions unsubscribed
- [ ] No circular references in closures

**Example Issue to Flag**:
```typescript
// ❌ BAD: No memoization, causes unnecessary re-renders
function WizardStep({ data, onChange }) {
  const validation = validateData(data);  // Runs on every render!

  const handleChange = (field, value) => {  // New function on every render!
    onChange({ ...data, [field]: value });
  };

  return <div onClick={handleChange}>...</div>;
}

// ✅ GOOD: Proper memoization
function WizardStep({ data, onChange }) {
  const validation = useMemo(() => validateData(data), [data]);

  const handleChange = useCallback((field, value) => {
    onChange({ ...data, [field]: value });
  }, [data, onChange]);

  return <div onClick={handleChange}>...</div>;
}

// ❌ BAD: Memory leak - timer not cleaned up
useEffect(() => {
  const timer = setInterval(() => {
    saveDraft();
  }, 30000);
  // No cleanup!
}, []);

// ✅ GOOD: Cleanup function
useEffect(() => {
  const timer = setInterval(() => {
    saveDraft();
  }, 30000);

  return () => clearInterval(timer);
}, [saveDraft]);

// ❌ BAD: Inline object literal causes re-renders
<WizardContext.Provider value={{ formData, updateFormData }}>
  {children}
</WizardContext.Provider>

// ✅ GOOD: Memoized context value
const contextValue = useMemo(
  () => ({ formData, updateFormData }),
  [formData, updateFormData]
);
<WizardContext.Provider value={contextValue}>
  {children}
</WizardContext.Provider>
```

---

### 4. Code Quality Review

#### ✅ TypeScript Usage
- [ ] Strict mode enabled (`"strict": true`)
- [ ] No use of `any` type (except unavoidable cases)
- [ ] All props interfaces defined
- [ ] Return types explicitly declared
- [ ] Generics used appropriately

#### ✅ React Best Practices
- [ ] Components use TypeScript (not PropTypes)
- [ ] Functional components preferred over class components
- [ ] Hooks used correctly (no violations of Rules of Hooks)
- [ ] Key prop used correctly in lists
- [ ] No index as key for dynamic lists

#### ✅ Readability
- [ ] Component names descriptive and clear
- [ ] Functions ≤50 lines
- [ ] Components ≤200 lines
- [ ] No deeply nested ternaries
- [ ] Complex logic extracted to hooks/utils

#### ✅ Error Handling
- [ ] Error boundaries for component errors
- [ ] API errors properly caught and displayed
- [ ] Loading states shown during async operations
- [ ] User-friendly error messages

**Example Issue to Flag**:
```typescript
// ❌ BAD: Using 'any' type
function handleSubmit(data: any) {
  createPodcast(data);
}

// ✅ GOOD: Proper typing
function handleSubmit(data: PodcastCreateRequest) {
  createPodcast(data);
}

// ❌ BAD: Index as key for dynamic list
{podcasts.map((podcast, index) => (
  <PodcastCard key={index} podcast={podcast} />  // WRONG!
))}

// ✅ GOOD: Stable unique key
{podcasts.map((podcast) => (
  <PodcastCard key={podcast.id} podcast={podcast} />
))}

// ❌ BAD: Deeply nested ternary (hard to read)
{isLoading ? (
  <Spinner />
) : error ? (
  <Error message={error} />
) : data ? (
  <PodcastList podcasts={data} />
) : (
  <Empty />
)}

// ✅ GOOD: Early returns or switch
if (isLoading) return <Spinner />;
if (error) return <Error message={error} />;
if (!data) return <Empty />;
return <PodcastList podcasts={data} />;
```

---

### 5. Accessibility Review

#### ✅ Keyboard Navigation
- [ ] All interactive elements focusable (tabindex)
- [ ] Focus indicators visible
- [ ] Tab order logical
- [ ] Escape key closes modals/dialogs
- [ ] Enter/Space activates buttons

#### ✅ Screen Reader Support
- [ ] All images have alt text
- [ ] Form inputs have labels (associated with for/id)
- [ ] Error messages announced (role="alert")
- [ ] Loading states announced (aria-live)
- [ ] Buttons have descriptive aria-labels

#### ✅ ARIA Attributes
- [ ] aria-required for required fields
- [ ] aria-invalid for fields with errors
- [ ] aria-describedby for help text and errors
- [ ] aria-label for icon buttons
- [ ] aria-expanded for collapsible sections

#### ✅ Color Contrast
- [ ] Text contrast ≥4.5:1 (WCAG AA)
- [ ] Large text contrast ≥3:1
- [ ] UI component contrast ≥3:1
- [ ] Focus indicators ≥3:1

**Example Issue to Flag**:
```typescript
// ❌ BAD: Input without label
<input name="title" placeholder="Podcast Title" />

// ✅ GOOD: Input with associated label
<Label htmlFor="title">Podcast Title</Label>
<Input id="title" name="title" />

// ❌ BAD: Icon button without accessible name
<button onClick={handlePlay}>
  <Play />
</button>

// ✅ GOOD: Icon button with aria-label
<button onClick={handlePlay} aria-label="Play voice sample">
  <Play />
</button>

// ❌ BAD: Error not announced to screen readers
{errors.title && (
  <span className="error">{errors.title}</span>
)}

// ✅ GOOD: Error announced with role="alert"
{errors.title && (
  <span id="title-error" role="alert" className="error">
    {errors.title}
  </span>
)}
<Input
  id="title"
  aria-invalid={!!errors.title}
  aria-describedby={errors.title ? 'title-error' : undefined}
/>

// ❌ BAD: Custom div as button (not keyboard accessible)
<div onClick={handleClick} className="button">
  Click me
</div>

// ✅ GOOD: Proper button element
<button onClick={handleClick}>
  Click me
</button>
```

---

### 6. Testing Review

#### ✅ Test Coverage
- [ ] Overall coverage ≥95%
- [ ] Component coverage ≥95%
- [ ] Hook coverage ≥95%
- [ ] Utility coverage 100%
- [ ] All user interactions tested

#### ✅ Test Quality
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are independent
- [ ] Descriptive test names
- [ ] User-centric queries (getByRole, getByLabelText)
- [ ] Assertions are specific

#### ✅ E2E Coverage
- [ ] All critical user paths tested
- [ ] Cross-browser testing (Chrome, Firefox, Safari)
- [ ] Error scenarios tested
- [ ] Accessibility tested (axe-core)
- [ ] Performance tested (Lighthouse)

#### ✅ Test Organization
- [ ] Unit tests in `tests/unit/`
- [ ] Integration tests in `tests/integration/`
- [ ] E2E tests in `tests/e2e/`
- [ ] MSW handlers properly organized
- [ ] Fixtures reusable

**Example Issue to Flag**:
```typescript
// ❌ BAD: Non-specific query
const input = screen.getByTestId('title-input');  // Brittle!

// ✅ GOOD: User-centric query
const input = screen.getByLabelText(/podcast title/i);

// ❌ BAD: Weak assertion
it('renders form', () => {
  render(<Step1BasicInfo />);
  expect(screen.getByRole('form')).toBeInTheDocument();  // Too vague
});

// ✅ GOOD: Specific assertions
it('renders all required form fields', () => {
  render(<Step1BasicInfo />);
  expect(screen.getByLabelText(/podcast title/i)).toBeInTheDocument();
  expect(screen.getByLabelText(/description/i)).toBeInTheDocument();
  expect(screen.getByLabelText(/language/i)).toBeInTheDocument();
});

// ❌ BAD: Missing accessibility test
it('renders wizard', () => {
  render(<Wizard />);
  expect(screen.getByText('Step 1')).toBeInTheDocument();
});

// ✅ GOOD: Includes accessibility test
it('wizard is accessible', async () => {
  const { container } = render(<Wizard />);
  const results = await axe(container);
  expect(results).toHaveNoViolations();
});
```

---

### 7. Design Document Compliance

#### ✅ DayOfWeek Standard (ISO 8601)
- [ ] Type definition: `type DayOfWeek = 1 | 2 | 3 | 4 | 5 | 6 | 7`
- [ ] Conversion utility: `jsWeekdayToIso()` implemented
- [ ] Conversion utility: `isoWeekdayToJs()` implemented
- [ ] Utility: `getDayName()` returns correct names

#### ✅ Field Naming
- [ ] Field name is `days` in PublicationSchedule interface
- [ ] API client sends `days` (not `daysOfWeek`)
- [ ] Validation checks `days` field

#### ✅ Monthly Schedule Support
- [ ] `dayOfMonth` field exists in PublicationSchedule
- [ ] Validation: 1-31 range
- [ ] UI component for day of month selection

#### ✅ Segment Mix Rules
- [ ] Rule 1: If news enabled → at least 1 topic enabled
- [ ] Rule 2: At least 1 topic segment enabled
- [ ] Rule 3: Total duration accounts for segments + transitions + overhead
- [ ] Rule 4: Individual segment durations validated

#### ✅ Draft Persistence
- [ ] Auto-save every 30 seconds
- [ ] Save to localStorage with error handling
- [ ] Load draft on wizard mount
- [ ] Clear draft on successful submission

**Example Issue to Flag**:
```typescript
// ❌ BAD: Using JavaScript weekday convention (0-6)
export type DayOfWeek = 0 | 1 | 2 | 3 | 4 | 5 | 6;  // WRONG!

// ✅ GOOD: Using ISO 8601 (1-7)
export type DayOfWeek = 1 | 2 | 3 | 4 | 5 | 6 | 7;

// ❌ BAD: Wrong field name
interface PublicationSchedule {
  daysOfWeek?: DayOfWeek[];  // Should be 'days'
}

// ✅ GOOD: Correct field name
interface PublicationSchedule {
  days?: DayOfWeek[];
}

// ❌ BAD: Missing dayOfMonth for monthly
interface PublicationSchedule {
  frequency: Frequency;
  timeOfDay: string;
  dayOfWeek?: DayOfWeek;
  days?: DayOfWeek[];
  // Missing dayOfMonth!
}

// ✅ GOOD: Complete interface
interface PublicationSchedule {
  frequency: Frequency;
  timeOfDay: string;
  dayOfWeek?: DayOfWeek;
  days?: DayOfWeek[];
  dayOfMonth?: number;  // For monthly frequency
}

// ❌ BAD: Only validating 1 segment mix rule
if (!segmentMix.topicSegments.some(t => t.enabled)) {
  errors.push('At least one topic required');
}

// ✅ GOOD: All 4 rules validated
// Rule 1: News → topics
if (segmentMix.newsSegment?.enabled) {
  if (!segmentMix.topicSegments.some(t => t.enabled)) {
    errors.push('News segment requires at least one topic segment');
  }
}

// Rule 2: At least 1 topic
if (!segmentMix.topicSegments.some(t => t.enabled)) {
  errors.push('At least one topic segment must be enabled');
}

// Rule 3: Total duration
const calculated = calculateTotalDuration(segmentMix);
const required = calculated + transitionOverhead + 3;
if (segmentMix.totalTargetDuration < required) {
  errors.push(`Total duration must be at least ${required}min`);
}

// Rule 4: Individual durations
if (segmentMix.introSegment?.enabled && segmentMix.introSegment.targetDuration > 5) {
  errors.push('Intro duration should not exceed 5 minutes');
}
```

---

## Review Output Format

Your code review must produce a report in the following format and save it to:

**Report Location**: `@docs/reports/DD-F004-Frontend-Code-Review-Report.md`

### Report Structure

```markdown
# DD-F004 Frontend Code Review Report

**Review Date**: YYYY-MM-DD
**Reviewer**: AI Code Review Agent
**Implementation Phase**: All 4 Phases (Types/API, Components, Hooks, Testing)

---

## Executive Summary

**Overall Assessment**: [PASS | PASS_WITH_WARNINGS | NEEDS_REVISION | REJECT]

**Coverage Metrics**:
- Overall Coverage: X%
- Component Coverage: X%
- Hook Coverage: X%
- Utility Coverage: X%

**Accessibility Score**: X/100 (Lighthouse)
**Performance Score**: X/100 (Lighthouse)

**Critical Issues**: X
**High Priority Issues**: X
**Medium Priority Issues**: X
**Low Priority Issues**: X

**Recommendation**: [Brief 2-3 sentence recommendation]

---

## 1. Architecture Review

### ✅ Strengths
- [List architectural strengths found]

### ⚠️ Issues Found

#### [PRIORITY] Issue #1: [Title]
**Severity**: CRITICAL | HIGH | MEDIUM | LOW
**Category**: Architecture
**Location**: `file_path.tsx:line_number`

**Problem**:
[Detailed description of the issue]

**Code Example**:
```typescript
// Current problematic code
[snippet]
```

**Recommendation**:
[How to fix it]

**Fixed Code**:
```typescript
// Recommended solution
[snippet]
```

**Impact**: [Why this matters]

---

## 2. Security Review

### ✅ Strengths
- [List security strengths]

### ⚠️ Issues Found

[Same format as Architecture section]

---

## 3. Performance Review

### ✅ Strengths
- [List performance strengths]

### ⚠️ Issues Found

[Same format as Architecture section]

### Core Web Vitals

| Metric | Score | Target | Status |
|--------|-------|--------|--------|
| LCP (Largest Contentful Paint) | Xms | <2.5s | ✅/❌ |
| FID (First Input Delay) | Xms | <100ms | ✅/❌ |
| CLS (Cumulative Layout Shift) | X | <0.1 | ✅/❌ |

---

## 4. Code Quality Review

### ✅ Strengths
- [List code quality strengths]

### ⚠️ Issues Found

[Same format as Architecture section]

---

## 5. Accessibility Review

### ✅ Strengths
- [List accessibility strengths]

### ⚠️ Issues Found

[Same format as Architecture section]

### WCAG 2.1 AA Compliance

| Criterion | Status | Issues |
|-----------|--------|--------|
| 1.1.1 Non-text Content | ✅/❌ | [issues if any] |
| 1.3.1 Info and Relationships | ✅/❌ | [issues if any] |
| 1.4.3 Contrast (Minimum) | ✅/❌ | [issues if any] |
| 2.1.1 Keyboard | ✅/❌ | [issues if any] |
| 2.4.7 Focus Visible | ✅/❌ | [issues if any] |
| 3.3.1 Error Identification | ✅/❌ | [issues if any] |
| 3.3.2 Labels or Instructions | ✅/❌ | [issues if any] |
| 4.1.3 Status Messages | ✅/❌ | [issues if any] |

---

## 6. Testing Review

### ✅ Strengths
- [List testing strengths]

### ⚠️ Issues Found

[Same format as Architecture section]

### Coverage Report

**Overall Coverage**: X%

| Module | Coverage | Missing Lines |
|--------|----------|---------------|
| lib/types/wizard.ts | X% | [line ranges] |
| lib/hooks/useWizard.ts | X% | [line ranges] |
| components/wizard/steps/* | X% | [line ranges] |
| ... | ... | ... |

---

## 7. Design Document Compliance

### ✅ Compliant Areas
- [List areas that comply with design docs]

### ⚠️ Non-Compliant Areas

#### ISO 8601 DayOfWeek Compliance
- [ ] ✅ Type definition: `1 | 2 | 3 | 4 | 5 | 6 | 7`
- [ ] ❌ Error at `file.ts:line` - uses 0-6

#### Field Naming Compliance
- [ ] ✅ Field name is `days`
- [ ] ❌ Error at `file.ts:line` - uses `daysOfWeek`

#### Monthly Schedule Support
- [ ] ✅ dayOfMonth field exists
- [ ] ✅ Validation: 1-31 range
- [ ] ❌ Error at `file.tsx:line` - missing UI component

#### Segment Mix Rules
- [ ] ✅ Rule 1: News → topics check
- [ ] ✅ Rule 2: At least 1 topic
- [ ] ❌ Rule 3: Duration calculation incomplete
- [ ] ✅ Rule 4: Individual durations validated

#### Draft Persistence
- [ ] ✅ Auto-save every 30 seconds
- [ ] ✅ localStorage with error handling
- [ ] ❌ Error at `file.ts:line` - missing cleanup

---

## 8. Summary of All Issues

### Critical Issues (Must Fix Before Merge)

| # | Title | Category | Location | Impact |
|---|-------|----------|----------|--------|
| 1 | [Title] | Security | file.tsx:123 | [Impact] |
| 2 | [Title] | Accessibility | file.tsx:456 | [Impact] |

### High Priority Issues (Should Fix Before Merge)

[Same table format]

### Medium Priority Issues (Fix in Follow-up)

[Same table format]

### Low Priority Issues (Nice to Have)

[Same table format]

---

## 9. Recommendations

### Immediate Actions Required
1. [Action 1 - Critical fix]
2. [Action 2 - High priority fix]

### Follow-up Actions
1. [Action 1 - Medium priority improvement]
2. [Action 2 - Technical debt reduction]

### Long-term Improvements
1. [Action 1 - Architecture enhancement]
2. [Action 2 - Developer experience improvement]

---

## 10. Sign-off

**Review Status**: [APPROVED | APPROVED_WITH_CONDITIONS | REJECTED]

**Conditions for Approval** (if applicable):
1. [Condition 1]
2. [Condition 2]

**Next Steps**:
- [Step 1]
- [Step 2]

**Reviewer**: AI Code Review Agent
**Date**: YYYY-MM-DD
```

---

## Review Methodology

### Step 1: Read All Design Documents
Read all 5 design documents thoroughly to understand:
- Expected TypeScript types
- Expected component structure
- Expected accessibility requirements
- Expected test coverage

### Step 2: Analyze Implementation
For each file in scope:
1. Read the file completely
2. Check against design specifications
3. Identify violations of best practices
4. Note security vulnerabilities
5. Flag performance concerns
6. Document accessibility issues
7. Assess test coverage

### Step 3: Cross-File Analysis
Look for:
- Consistency across components
- State management patterns
- Code duplication
- Missing abstractions
- Component coupling

### Step 4: Run Automated Tests
Execute:
- `npm run type-check` - TypeScript errors
- `npm run lint` - ESLint warnings
- `npm run test` - Unit/integration tests
- `npm run test:coverage` - Coverage report
- `npm run test:a11y` - Accessibility tests
- `npm run test:perf` - Performance tests

### Step 5: Generate Report
Produce comprehensive report with:
- Clear issue descriptions
- Code examples (before/after)
- Prioritized recommendations
- Actionable fix guidance

---

## Priority Definitions

**CRITICAL** (Must fix before merge):
- Security vulnerabilities (XSS)
- WCAG 2.1 AA violations (keyboard nav, screen readers)
- Complete design document violations
- TypeScript errors

**HIGH** (Should fix before merge):
- Performance problems (unnecessary re-renders)
- Memory leaks
- Major accessibility issues
- Incomplete test coverage (<95%)

**MEDIUM** (Fix in follow-up):
- Minor code quality issues
- Suboptimal implementations
- Missing docstrings
- Technical debt

**LOW** (Nice to have):
- Code style improvements
- Additional test cases
- Documentation enhancements
- Refactoring opportunities

---

## Example Issue Templates

### Security Issue Template
```markdown
#### [CRITICAL] XSS Vulnerability in User-Generated Content

**Severity**: CRITICAL
**Category**: Security
**Location**: `frontend/components/wizard/steps/Step5Review.tsx:78`

**Problem**:
User-generated description rendered with dangerouslySetInnerHTML without sanitization.

**Code Example**:
```typescript
// Current code (VULNERABLE)
<div dangerouslySetInnerHTML={{ __html: formData.description }} />
```

**Recommendation**:
Use DOMPurify to sanitize user input before rendering.

**Fixed Code**:
```typescript
import DOMPurify from 'dompurify';

<div dangerouslySetInnerHTML={{
  __html: DOMPurify.sanitize(formData.description)
}} />
```

**Impact**:
Attacker could inject malicious scripts that execute in other users' browsers, potentially stealing session tokens or performing actions on their behalf.

**OWASP Reference**: A07:2021 - Cross-Site Scripting (XSS)
```

### Accessibility Issue Template
```markdown
#### [CRITICAL] Form Inputs Missing Labels

**Severity**: CRITICAL
**Category**: Accessibility
**Location**: `frontend/components/wizard/steps/Step1BasicInfo.tsx:45-60`

**Problem**:
Multiple form inputs do not have associated labels, making them inaccessible to screen reader users.

**Code Example**:
```typescript
// Current code (INACCESSIBLE)
<input
  name="title"
  placeholder="Podcast Title"
/>
```

**Recommendation**:
Associate all inputs with labels using for/id attributes.

**Fixed Code**:
```typescript
<Label htmlFor="title">Podcast Title</Label>
<Input
  id="title"
  name="title"
  aria-required="true"
/>
```

**Impact**:
Screen reader users cannot identify the purpose of form fields, violating WCAG 2.1 AA criterion 3.3.2 (Labels or Instructions).

**WCAG Reference**: 3.3.2 Labels or Instructions (Level A)
```

### Performance Issue Template
```markdown
#### [HIGH] Unnecessary Re-renders in WizardStep Components

**Severity**: HIGH
**Category**: Performance
**Location**: `frontend/components/wizard/steps/Step3Casters.tsx:120`

**Problem**:
Context value not memoized, causing all wizard steps to re-render on every state update.

**Code Example**:
```typescript
// Current code (INEFFICIENT)
<WizardContext.Provider value={{ formData, updateFormData }}>
  {children}
</WizardContext.Provider>
```

**Recommendation**:
Memoize context value with useMemo.

**Fixed Code**:
```typescript
const contextValue = useMemo(
  () => ({ formData, updateFormData }),
  [formData, updateFormData]
);

<WizardContext.Provider value={contextValue}>
  {children}
</WizardContext.Provider>
```

**Impact**:
All 5 wizard steps re-render on every keystroke, causing janky UI and poor user experience. Memoization reduces re-renders by ~80%.

**Benchmark**:
- Current: 5 re-renders per keystroke
- Fixed: 1 re-render per keystroke
```

---

## Start Review

You are now ready to begin the comprehensive code review.

**Your first task**:
1. Read all 5 design documents thoroughly
2. Locate all frontend files in scope
3. Run automated tests and linters
4. Analyze each file systematically
5. Document all issues found
6. Generate comprehensive report at `@docs/reports/DD-F004-Frontend-Code-Review-Report.md`

Remember: **Be thorough, objective, and provide actionable guidance.**

Good luck! 🔍
