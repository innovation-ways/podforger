# F099 Frontend Implementation Prompt

**Feature**: Schedule Calendar View
**Design Document**: `docs/design/DD-F099-Schedule-Calendar-View.md`
**Workflow**: B (Fast Track) - Frontend-only implementation

---

## Instructions for AI Developer Agent

You are implementing the Schedule Calendar View feature (F099) for PodForger. This is a frontend-only implementation that replaces the existing list-based schedules page with a calendar-based interface.

### Pre-Implementation Checklist

Before writing ANY code, verify:
- [ ] Read the design document completely: `docs/design/DD-F099-Schedule-Calendar-View.md`
- [ ] Review the design reference: `.claude/skills/frontend-design/F099-schedule-calendar-design.tsx`
- [ ] Review existing schedule hooks: `frontend/lib/hooks/useSchedules.ts`
- [ ] Review existing schedule types: `frontend/src/types/api/schedules-enhanced.ts`
- [ ] Review existing schedules page: `frontend/app/(dashboard)/dashboard/schedules/page.tsx`
- [ ] Review existing schedule components: `frontend/components/schedules/`

---

## Implementation Requirements

### 1. TDD Approach (MANDATORY)

Follow the RED-GREEN-REFACTOR cycle strictly:

```
1. RED: Write failing test first
2. GREEN: Write minimal code to pass the test
3. REFACTOR: Improve code quality while tests pass
```

**Test Coverage Requirement**: 85% minimum

### 2. Components to Implement

Create these files in order:

#### Phase 1: Infrastructure

**1.1 `frontend/components/schedules/calendar-utils.ts`**
- Date range calculations (week start/end, month start/end)
- Event positioning formula (time to pixel position)
- Time formatting helpers
- Today/isToday checks

**1.2 `frontend/components/schedules/useCalendarEvents.ts`**
- Custom hook that transforms schedules to calendar events
- Uses `cron-parser` library to calculate future run dates
- Accepts date range parameter to limit calculations
- Returns `CalendarEvent[]` with schedule reference, date, and status

**1.3 `frontend/components/schedules/StatsBar.tsx`**
- Displays Total, Active, Paused counts
- Displays "Running Today" count
- Uses StatPill sub-component for each stat
- Props: `{ total, active, paused, runningToday }`

**1.4 `frontend/components/schedules/CalendarToolbar.tsx`**
- Create Schedule button (opens existing CreateScheduleDialog)
- Date navigation (previous, today, next)
- Current date/month label
- Status filter (All/Active/Paused segmented control)
- View mode selector (Month/Week/Day dropdown)

#### Phase 2: Calendar Views

**2.1 `frontend/components/schedules/ScheduleEventCard.tsx`**
- Compact card for calendar display
- Shows podcast cover, title, time
- Visual states: active, paused, completed, upcoming, running
- Click handler to select event
- Selected state styling

**2.2 `frontend/components/schedules/WeekView.tsx`**
- Default view
- 7-day grid with time column
- Header row with day names and numbers
- Today highlighting with pulsing indicator
- Positions events based on time
- Scrollable 24-hour view

**2.3 `frontend/components/schedules/MonthView.tsx`**
- Monthly grid layout
- Day cells with overflow handling
- Today highlighting
- Click on day to zoom to day view (optional)

**2.4 `frontend/components/schedules/DayView.tsx`**
- Single day detailed view
- Wider event cards
- Full 24-hour timeline

#### Phase 3: Side Panel & Dialogs

**3.1 `frontend/components/schedules/ScheduleSidePanel.tsx`**
- Slide-out panel (420px width)
- Podcast header (logo, title, description)
- Status toggle (enable/disable)
- Schedule details (cron human, next/last run)
- Pause reason alert (if paused)
- Generate Episode button
- Settings link button
- Uses existing hooks: `useActivateSchedule`, `useDeactivateSchedule`, `useTriggerSchedule`

**3.2 `frontend/components/schedules/GenerateConfirmDialog.tsx`**
- Confirmation modal for episode generation
- Shows podcast name in message
- Cancel and Confirm buttons
- Loading state during API call

#### Phase 4: Mobile & Container

**4.1 `frontend/components/schedules/AgendaView.tsx`**
- Mobile-optimized list view
- Grouped by date
- Time on left, podcast info on right
- Uses same ScheduleEventCard styling

**4.2 `frontend/components/schedules/MobileViewToggle.tsx`**
- Toggle between Calendar and Agenda views
- Only visible on mobile (<768px)
- Segmented control style

**4.3 `frontend/components/schedules/ScheduleCalendar.tsx`**
- Main container component
- Manages all state (view mode, filter, selection)
- Composes all sub-components
- Handles responsive behavior

**4.4 Update `frontend/app/(dashboard)/dashboard/schedules/page.tsx`**
- Replace existing implementation
- Import and render ScheduleCalendar
- Keep page metadata

### 3. Styling Requirements

Add to `frontend/app/globals.css`:
- Custom animations (slide-in-right, scale-in, pulse-glow)
- Custom scrollbar styles
- Extend Tailwind config with schedule-* colors

**DO NOT** create a separate CSS file. Use Tailwind classes inline + globals.css for animations.

### 4. Dependencies

Install required package:
```bash
cd frontend && npm install cron-parser
```

### 5. Existing Components to Reuse

- `CreateScheduleDialog` - For creating new schedules
- `Button` from shadcn/ui
- `Dialog` from shadcn/ui (for confirmation)
- `DropdownMenu` from shadcn/ui (for view selector)
- Icons from `lucide-react`

### 6. API Integration

Use existing hooks from `frontend/lib/hooks/useSchedules.ts`:
- `useAllUserSchedules()` - Fetch all schedules
- `useActivateSchedule(podcastId)` - Enable schedule
- `useDeactivateSchedule(podcastId)` - Disable schedule
- `useTriggerSchedule(podcastId)` - Generate episode

---

## Code Quality Standards

### TypeScript

- Strict mode enabled
- No `any` types
- All props interfaces defined
- Export interfaces for testing

### React Patterns

- Functional components only
- Custom hooks for logic extraction
- `useMemo` for expensive calculations
- `memo` for list items (ScheduleEventCard)
- Proper key props for lists

### Accessibility

- All buttons have `aria-label`
- Side panel has `role="dialog"` and `aria-modal="true"`
- Focus management when panel opens/closes
- Keyboard navigation (Tab, Enter, Escape)

### Performance

- Memoize event calculations
- Lazy load side panel content
- Use CSS transforms for animations
- Avoid layout thrashing

---

## Testing Requirements

### Unit Tests

Create test files alongside components:

```
frontend/tests/unit/components/schedules/
├── calendar-utils.test.ts
├── useCalendarEvents.test.ts
├── StatsBar.test.tsx
├── CalendarToolbar.test.tsx
├── WeekView.test.tsx
├── MonthView.test.tsx
├── DayView.test.tsx
├── ScheduleEventCard.test.tsx
├── ScheduleSidePanel.test.tsx
├── AgendaView.test.tsx
└── ScheduleCalendar.test.tsx
```

**Test each component for:**
- Renders without errors
- Displays correct data
- Handles empty states
- Responds to user interactions
- Calls correct callbacks

### E2E Tests

Create: `frontend/tests/e2e/specs/schedule-calendar.spec.ts`

**Test scenarios:**
1. Page loads with week view
2. Can switch to month view
3. Can switch to day view
4. Can filter by Active only
5. Can filter by Paused only
6. Clicking event opens side panel
7. Can toggle schedule status from panel
8. Generate episode shows confirmation
9. Generate episode calls API
10. Mobile toggle switches to agenda view
11. Navigation buttons change dates

---

## Implementation Report

When complete, generate a report at:
`docs/reports/F099-frontend-implementation-report.md`

Include:
- List of files created/modified
- Test coverage summary
- Any deviations from design document
- Known limitations or TODOs (must be minimal)
- Screenshots of implementation (if possible)

---

## Common Pitfalls to Avoid

1. **Don't forget mobile view** - Test on 768px breakpoint
2. **Don't hardcode dates** - Use `new Date()` for "today"
3. **Don't forget timezone** - Use schedule's `userTimezone` for display
4. **Don't block on API calls** - Show loading states
5. **Don't forget error handling** - Handle API failures gracefully
6. **Don't skip tests** - 85% coverage is mandatory

---

## Reference Commands

```bash
# Run unit tests
cd frontend && npm run test

# Run E2E tests
cd frontend && npm run test:e2e

# Check types
cd frontend && npm run type-check

# Check lint
cd frontend && npm run lint

# Development server
cd frontend && npm run dev
```

---

## Definition of Done Checklist

Before marking implementation complete:

- [ ] All components implemented per design document
- [ ] All unit tests written and passing
- [ ] E2E tests written and passing
- [ ] Test coverage >= 85%
- [ ] TypeScript strict mode passes
- [ ] ESLint passes with no errors
- [ ] Responsive design verified (mobile/tablet/desktop)
- [ ] Accessibility verified (keyboard nav, screen reader)
- [ ] Performance verified (page load < 2s)
- [ ] Implementation report generated

---

**Start implementing from Phase 1 and proceed sequentially. Commit after each component is complete with tests.**
