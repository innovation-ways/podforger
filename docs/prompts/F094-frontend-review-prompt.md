# F094 Frontend Code Review Prompt

**Feature**: Usage History View - Frontend
**Design Document**: `docs/design/DD-F094-Usage-History.md`
**Implementation Prompt**: `docs/prompts/F094-frontend-implementation-prompt.md`

---

## Review Context

You are reviewing the frontend implementation of F094 Usage History feature. The implementation should provide a Usage tab in settings with filterable timeline of usage events.

**Required Documents to Review:**
1. `docs/design/DD-F094-Usage-History.md` - Design specification
2. `docs/prompts/F094-frontend-implementation-prompt.md` - Implementation requirements
3. Implementation report (if generated)

---

## Files to Review

### New Files
- `frontend/src/types/api/usage.generated.ts`
- `frontend/lib/api/usage.ts`
- `frontend/lib/hooks/useUsageHistory.ts`
- `frontend/components/usage/UsageSummarySection.tsx`
- `frontend/components/usage/UsageFilterBar.tsx`
- `frontend/components/usage/UsageTimeline.tsx`
- `frontend/components/usage/MonthGroup.tsx`
- `frontend/components/usage/UsageEventCard.tsx`
- `frontend/components/usage/UsageEventSkeleton.tsx`
- `frontend/components/usage/UsageEmptyState.tsx`
- `frontend/components/usage/index.ts`
- `frontend/app/(dashboard)/dashboard/settings/usage/page.tsx`
- `frontend/tests/unit/components/usage/*.test.tsx`
- `frontend/tests/unit/hooks/useUsageHistory.test.ts`
- `frontend/tests/e2e/specs/usage-history.spec.ts`

### Modified Files
- `frontend/app/(dashboard)/dashboard/settings/layout.tsx`
- `frontend/components/dashboard/UsageDetailPopup.tsx`

---

## Review Checklist

### 1. TypeScript Types Verification ⚠️ HIGH

```markdown
[ ] UsageEventType matches backend enum
    - 'monthly_quota', 'purchase', 'consumption', 'expired', 'manual_grant'

[ ] UsageHistoryEvent interface is complete
    - id: number
    - type: UsageEventType
    - minutes: number
    - balance_after: number
    - description: string
    - created_at: string
    - metadata?: UsageEventMetadata

[ ] UsageHistoryResponse matches API spec
    - events: UsageHistoryEvent[]
    - summary: UsageSummary
    - pagination: UsagePagination

[ ] All types are properly exported
```

### 2. API Client Verification ⚠️ HIGH

```markdown
[ ] getUsageHistory function signature is correct
    - Takes UsageHistoryParams object
    - Returns Promise<UsageHistoryResponse>

[ ] Query parameter serialization is correct
    - types[] appended correctly for arrays
    - dates formatted as ISO strings
    - Optional params omitted when undefined

[ ] Uses existing apiClient wrapper
    - Includes authentication headers automatically
    - Handles errors consistently
```

### 3. Hook Verification ⚠️ HIGH

```markdown
[ ] useUsageHistory uses TanStack Query correctly
    - useInfiniteQuery for pagination
    - Proper queryKey includes filter params
    - getNextPageParam returns correct cursor

[ ] Filter changes trigger refetch
    - queryKey includes types, fromDate, toDate

[ ] Pagination works correctly
    - initialPageParam is undefined
    - getNextPageParam checks has_more
    - Returns next_cursor when has_more is true

[ ] Stale time is reasonable
    - Not too short (unnecessary requests)
    - Not too long (stale data)
```

### 4. Component Verification ⚠️ CRITICAL

#### UsageSummarySection
```markdown
[ ] Renders "This Month" card correctly
    - Shows episodes_generated count
    - Shows minutes_used count
    - Progress bar shows usage ratio

[ ] Renders "Expiring Soon" card conditionally
    - Only shows when expiring_soon exists
    - Warning styling with amber border
    - Shows package name and days remaining

[ ] Handles loading state
[ ] Responsive layout (grid-cols-1 md:grid-cols-2)
```

#### UsageFilterBar
```markdown
[ ] Type filter chips work correctly
    - Toggle on/off independently
    - Multiple can be active
    - "All" clears other selections

[ ] Date presets work correctly
    - Last month, Last 3 months, Last 6 months
    - Custom opens DateRangePicker

[ ] Uses existing DateRangePicker component
[ ] Mobile responsive (stacks vertically)
```

#### UsageTimeline
```markdown
[ ] Groups events by month correctly
    - Uses date-fns format "MMMM yyyy"
    - Newest months first

[ ] Infinite scroll implemented
    - Uses intersection observer
    - Calls onLoadMore when last item visible
    - Shows loading indicator when fetching

[ ] Handles empty state
[ ] Current month expanded by default
```

#### MonthGroup
```markdown
[ ] Collapsible animation works
    - Uses framer-motion AnimatePresence
    - Smooth height transition
    - Chevron rotates

[ ] Net change badge displays correctly
    - Green for positive
    - Red for negative
    - Shows correct sum of events
```

#### UsageEventCard
```markdown
[ ] Event type icons are correct
    - monthly_quota: CalendarCheck
    - purchase: ShoppingBag
    - consumption: Podcast
    - expired: Clock
    - manual_grant: Gift

[ ] Color coding is correct
    - Positive: emerald
    - Negative: red
    - Warning: amber

[ ] Amount display shows sign
    - "+" prefix for positive
    - "-" prefix for negative (or just the minus from the number)

[ ] Balance bar displays correctly
[ ] Date formatted correctly
[ ] Mobile layout hides balance bar
```

### 5. Page Integration Verification ⚠️ CRITICAL

```markdown
[ ] Page renders at /dashboard/settings/usage
[ ] Uses settings layout correctly
[ ] Filter state managed properly
    - Types, date preset, custom range

[ ] Date range calculated correctly from presets
    - Last month: subMonths(now, 1)
    - Last 3 months: subMonths(now, 3)
    - Last 6 months: subMonths(now, 6)

[ ] Events flattened from infinite query pages
[ ] Loading states handled
[ ] Error states handled
```

### 6. Settings Layout Modification ⚠️ HIGH

```markdown
[ ] Usage tab added to SETTINGS_TABS
    - href: '/dashboard/settings/usage'
    - label: 'Usage'
    - icon: BarChart3
    - exact: false

[ ] Tab ordering is correct (Account, Billing, Usage)
[ ] Active state works for Usage tab
```

### 7. UsageDetailPopup Modification ⚠️ MEDIUM

```markdown
[ ] "View full history" link added
[ ] Link navigates to /dashboard/settings/usage
[ ] Link calls onClose to dismiss popup
[ ] Styling matches existing design
```

### 8. Styling Verification ⚠️ MEDIUM

```markdown
[ ] Matches Sonic Noir theme
    - Dark backgrounds (#0a0a0a, #181818)
    - White borders at 8% opacity
    - Proper text colors (white/90, white/50)

[ ] Colors match specification
    - Emerald for positive (#10b981)
    - Red for negative (#ef4444)
    - Amber for warning (#f59e0b)

[ ] Animations are smooth
    - Page load stagger
    - Collapse/expand animation
    - Infinite scroll fade-in

[ ] Mobile responsive
    - Summary cards stack
    - Filters stack
    - Event cards adapt layout
```

### 9. Accessibility Verification ⚠️ HIGH

```markdown
[ ] All interactive elements are keyboard accessible
[ ] Focus states are visible
[ ] ARIA labels on icon buttons
[ ] Semantic HTML structure
[ ] Color contrast meets WCAG AA
[ ] Screen reader friendly content
```

### 10. Test Verification ⚠️ CRITICAL

```markdown
[ ] Unit tests exist for all components
    - UsageSummarySection.test.tsx
    - UsageFilterBar.test.tsx
    - UsageEventCard.test.tsx
    - MonthGroup.test.tsx
    - UsageEmptyState.test.tsx

[ ] Hook tests exist
    - useUsageHistory.test.ts

[ ] E2E test exists
    - usage-history.spec.ts
    - Tests navigation, filters, scroll

[ ] All tests pass
[ ] Reasonable test coverage
```

### 11. Code Quality Verification ⚠️ MEDIUM

```markdown
[ ] TypeScript strict mode compatible
[ ] No any types
[ ] Proper component props interfaces
[ ] Consistent naming conventions
[ ] No unused imports
[ ] ESLint passes
[ ] Type-check passes
```

### 12. Performance Verification ⚠️ MEDIUM

```markdown
[ ] Components memoized appropriately
    - useMemo for expensive computations
    - useCallback for handlers passed to children

[ ] No unnecessary re-renders
[ ] Skeleton loader prevents layout shift
[ ] Images/icons load efficiently
[ ] Infinite scroll doesn't load too many at once
```

---

## Severity Levels

### CRITICAL 🔴 (Must Fix)
- Component doesn't render
- API integration broken
- Type errors
- Missing key functionality
- Test failures

### HIGH 🟠 (Should Fix)
- Accessibility issues
- Mobile responsiveness broken
- Filter functionality incorrect
- Animation performance issues
- Missing tests

### MEDIUM 🟡 (Should Fix, Can Defer)
- Styling inconsistencies
- Minor accessibility improvements
- Code organization suggestions
- Performance optimizations

### LOW ⚪ (Nice to Have)
- Additional animations
- Enhanced micro-interactions
- Alternative approaches

---

## Review Decision

**PASS Criteria**: Zero CRITICAL + Zero HIGH issues

**FAIL Criteria**: Any CRITICAL or unresolved HIGH issues

---

## Output Requirements

Generate code review report: `docs/reports/F094-frontend-code-review-report.md`

Report must include:
1. **Summary**: PASS/FAIL decision
2. **Files Reviewed**: List of files checked
3. **Issues Found**: Categorized by severity
4. **Checklist Status**: Each item marked ✅ or ❌
5. **Screenshots**: Visual verification (if possible)
6. **Recommendations**: Suggested improvements
7. **Test Results**: E2E and unit test outcomes
