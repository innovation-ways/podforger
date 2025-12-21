# F095 Frontend Code Review Prompt

**Feature**: F095 - Podcast Generation Instructions (LLM Description)
**Component**: Frontend (Next.js/React/TypeScript)
**Design Document**: `docs/design/DD-F095-LLM-Description.md`

---

## Review Context

You are reviewing the frontend implementation of F095, which adds a collapsible "Podcast Generation Instructions" section to the podcast wizard and edit form.

**Key Implementation Requirements**:
1. TypeScript types updated with `descriptionLlm` field
2. Collapsible section in wizard Step1BasicInfo
3. Collapsible section in PodcastEditForm
4. Info box explaining the field purpose
5. Character counter (5000 max)
6. Field visible ONLY for owner (not in public views)
7. Collapsed by default

---

## Review Checklist

### 1. TypeScript Types Verification ⚠️ CRITICAL

**Files**:
- `frontend/lib/types/wizard.ts`
- `frontend/src/types/api/podcasts.generated.ts`

```markdown
[ ] 1.1 WizardFormData includes descriptionLlm?: string
[ ] 1.2 PodcastCreate type includes descriptionLlm?: string
[ ] 1.3 PodcastUpdate type includes descriptionLlm?: string
[ ] 1.4 PodcastResponse type includes descriptionLlm?: string | null
[ ] 1.5 Types match backend schema (camelCase aliases)
[ ] 1.6 No TypeScript errors: npm run type-check passes
```

**Auto-Fail Criteria**:
- ❌ Types don't match backend schema
- ❌ TypeScript compilation errors

---

### 2. Wizard Component Verification ⚠️ CRITICAL

**File**: `frontend/components/wizard/Step1BasicInfo.tsx`

```markdown
[ ] 2.1 Collapsible component imported from ui/collapsible
[ ] 2.2 State for collapse: const [llmSectionOpen, setLlmSectionOpen] = useState(false)
[ ] 2.3 CollapsibleTrigger:
    - Shows "Podcast Generation Instructions"
    - Shows "(Optional)" label
    - Has ChevronRight icon that rotates 90° when open
    - Has hover state styling
    - Has aria-expanded attribute
[ ] 2.4 CollapsibleContent contains:
    - Info box with blue background
    - Info icon
    - Explanation bullets (only visible to you, purpose, etc.)
    - Textarea for descriptionLlm
    - Label "Generation Instructions"
    - Placeholder text with examples
    - maxLength="5000"
    - Character counter showing current/5000
[ ] 2.5 onChange handler updates descriptionLlm correctly
[ ] 2.6 Section is collapsed by default (useState(false))
[ ] 2.7 Error display for descriptionLlm if validation error
```

**Auto-Fail Criteria**:
- ❌ Section not collapsed by default
- ❌ Missing maxLength on textarea
- ❌ Missing character counter
- ❌ Missing info box explaining the field

---

### 3. Edit Form Component Verification ⚠️ CRITICAL

**File**: `frontend/components/podcasts/PodcastEditForm.tsx`

```markdown
[ ] 3.1 Same collapsible structure as wizard
[ ] 3.2 Pre-populated with existing podcast.descriptionLlm value
[ ] 3.3 Save includes descriptionLlm in update payload
[ ] 3.4 Character counter shows existing content length
[ ] 3.5 Section collapsed by default
```

---

### 4. Detail View Verification ⚠️ CRITICAL

**Files**:
- `frontend/components/podcasts/PodcastDetailView.tsx` (or equivalent)
- Public podcast components

```markdown
[ ] 4.1 descriptionLlm displayed for owner:
    - Shows "Generation Instructions" section
    - Shows "(Only visible to you)" indicator
    - Displays the content
[ ] 4.2 descriptionLlm NOT displayed when:
    - Viewing as non-owner
    - Viewing public podcast in library
    - isOwner is false
[ ] 4.3 Conditional rendering: {isOwner && podcast.descriptionLlm && (...)}
```

**Auto-Fail Criteria**:
- ❌ descriptionLlm visible in public views
- ❌ descriptionLlm visible to non-owners

---

### 5. Public Views Verification ⚠️ CRITICAL

**Files in `frontend/components/library/` and public pages**:

```markdown
[ ] 5.1 BrowsePodcastCard does NOT show descriptionLlm
[ ] 5.2 SubscribedTab does NOT show descriptionLlm
[ ] 5.3 Public podcast detail pages do NOT show descriptionLlm
[ ] 5.4 Landing page components do NOT show descriptionLlm
```

**Auto-Fail Criteria**:
- ❌ Any public component showing descriptionLlm

---

### 6. Accessibility Verification ⚠️ HIGH

```markdown
[ ] 6.1 Collapsible trigger has appropriate ARIA:
    - aria-expanded={isOpen}
    - aria-controls="content-id"
[ ] 6.2 Textarea has:
    - Proper label association (htmlFor/id)
    - aria-describedby for character count
[ ] 6.3 Info icon has aria-hidden="true" (decorative)
[ ] 6.4 Screen reader can understand collapsed/expanded state
[ ] 6.5 Keyboard navigation works (Tab, Enter/Space to expand)
```

---

### 7. Dark Mode Verification

```markdown
[ ] 7.1 Info box has dark mode variants:
    - bg-blue-50 dark:bg-blue-950
    - border-blue-200 dark:border-blue-800
    - text-blue-700 dark:text-blue-300
[ ] 7.2 All text colors have dark mode equivalents
[ ] 7.3 Trigger hover state works in dark mode
```

---

### 8. Responsive Design Verification

```markdown
[ ] 8.1 Works on mobile viewport (< 640px)
[ ] 8.2 Textarea is full width on mobile
[ ] 8.3 Info box text wraps properly
[ ] 8.4 Touch targets are minimum 44x44px
```

---

### 9. Test Coverage Verification ⚠️ CRITICAL

**Files**:
- `frontend/tests/unit/components/wizard/Step1BasicInfo.test.tsx`
- `frontend/tests/unit/components/podcasts/PodcastEditForm.test.tsx`
- `frontend/tests/e2e/specs/podcast-llm-description.spec.ts`

```markdown
[ ] 9.1 Unit tests for wizard:
    - Renders collapsible section
    - Section collapsed by default
    - Expands on click
    - Shows character counter
    - Calls onChange on input
    - Shows info text
    - Enforces maxLength
[ ] 9.2 Unit tests for edit form:
    - Renders collapsible section
    - Shows existing value
    - Updates value on save
[ ] 9.3 E2E tests:
    - Wizard flow with generation instructions
    - Edit form update
    - Owner can see in detail view
    - Public view excludes field
[ ] 9.4 All tests pass: npm run test
```

**Auto-Fail Criteria**:
- ❌ Any tests failing
- ❌ Missing tests for critical paths

---

### 10. Code Quality Verification

```markdown
[ ] 10.1 No ESLint errors: npm run lint
[ ] 10.2 No TypeScript errors: npm run type-check
[ ] 10.3 Code follows project conventions:
    - Component naming (PascalCase)
    - File naming (kebab-case or matching component)
    - Proper imports
[ ] 10.4 No console.log statements
[ ] 10.5 No hardcoded strings that should be constants
[ ] 10.6 Proper use of cn() for conditional classes
```

---

## Severity Levels

### CRITICAL 🔴 (Must Fix Before Merge)

- TypeScript compilation errors
- descriptionLlm visible in public views
- Section not collapsed by default
- Missing maxLength on textarea
- Tests failing

### HIGH 🟠 (Should Fix Before Merge)

- Missing accessibility attributes
- Missing dark mode support
- Missing character counter
- Incomplete test coverage

### MEDIUM 🟡 (Should Fix, Can Defer)

- Responsive design issues
- ESLint warnings
- Minor styling inconsistencies

### LOW ⚪ (Nice to Have)

- Additional test cases
- Animation improvements
- Copy/text refinements

---

## Pass/Fail Decision

**PASS Requirements**:
- [ ] Zero CRITICAL issues
- [ ] Zero unresolved HIGH issues
- [ ] All tests pass
- [ ] TypeScript compiles
- [ ] ESLint passes

**Review Decision**: ___PASS___ / ___FAIL___

---

## Review Report Template

```markdown
# F095 Frontend Code Review Report

**Reviewer**: [Agent Name]
**Date**: [Date]
**Implementation By**: [Agent Name]

## Summary

[1-2 sentence summary of review findings]

## Issues Found

### CRITICAL 🔴
1. [Issue description] - [File:Line]

### HIGH 🟠
1. [Issue description] - [File:Line]

### MEDIUM 🟡
1. [Issue description] - [File:Line]

### LOW ⚪
1. [Issue description] - [File:Line]

## Verification Results

| Check | Status | Notes |
|-------|--------|-------|
| TypeScript Types | ✅/❌ | |
| Wizard Component | ✅/❌ | |
| Edit Form | ✅/❌ | |
| Detail View | ✅/❌ | |
| Public Views | ✅/❌ | |
| Accessibility | ✅/❌ | |
| Dark Mode | ✅/❌ | |
| Responsive | ✅/❌ | |
| Tests | ✅/❌ | |
| Code Quality | ✅/❌ | |

## Visual Verification

- [ ] Tested in Chrome
- [ ] Tested in Firefox
- [ ] Tested in Safari (if available)
- [ ] Tested on mobile viewport
- [ ] Tested in dark mode

## Decision

**Status**: PASS / FAIL

**Required Actions** (if FAIL):
1. [Action required]
2. [Action required]

## Recommendations (Optional)

[Non-blocking suggestions for improvement]
```

---

**Document End**
