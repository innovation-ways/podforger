# DD-F099: Schedule Calendar View

**Feature ID**: F099
**Status**: Draft
**Created**: 2025-12-28
**Author**: AI Designer Agent
**Priority**: High
**Complexity**: Medium-High
**Workflow**: B (Fast Track) - Frontend-only, no API/DB changes

---

## 1. Overview

### 1.1 Problem Statement

The current schedules page (`/dashboard/schedules`) displays podcast schedules in a list format that becomes difficult to navigate and understand when users have multiple scheduled podcasts. Users need a more intuitive way to visualize their automated episode generation schedules across time.

### 1.2 Proposed Solution

Replace the list view with a calendar-based interface inspired by Outlook Calendar and Spotify aesthetics. The calendar will show schedules as visual events, with a slide-out side panel for viewing details and taking actions.

### 1.3 Design Inspiration

- **Outlook Calendar**: Time-based grid layout, week/month/day views, side panel for event details
- **Spotify**: Dark theme, premium feel, clean typography, vibrant accent colors

### 1.4 Success Criteria

- Users can visualize all scheduled podcasts on a calendar view
- Users can quickly identify active vs paused schedules
- Users can toggle schedule status and trigger episode generation from the calendar
- Mobile users have a functional agenda view alternative
- No new API endpoints required (use existing data)

---

## 2. Requirements

### 2.1 Functional Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-01 | Display schedules in Month, Week, and Day calendar views | Must Have |
| FR-02 | Default to Week view on page load | Must Have |
| FR-03 | Allow view mode switching via dropdown selector | Must Have |
| FR-04 | Show individual schedule entries for each day (not grouped) | Must Have |
| FR-05 | Visually distinguish Active vs Paused schedules (color-coded) | Must Have |
| FR-06 | Visually distinguish Completed vs Upcoming runs | Must Have |
| FR-07 | Provide filter for Active only / Paused only / Both | Must Have |
| FR-08 | Display stats bar: Total, Active, Paused, Running Today | Must Have |
| FR-09 | Show side panel on schedule click with details | Must Have |
| FR-10 | Side panel: Logo, title, description, schedule (human-readable) | Must Have |
| FR-11 | Side panel: Last run time/status, Next run time | Must Have |
| FR-12 | Side panel: Quick enable/disable toggle | Must Have |
| FR-13 | Side panel: Link to podcast settings | Must Have |
| FR-14 | Side panel: "Generate Episode" button with confirmation dialog | Must Have |
| FR-15 | Mobile: Toggle between agenda list view and compact calendar | Must Have |
| FR-16 | Keep existing "Create Schedule" button in toolbar | Must Have |

### 2.2 Non-Functional Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| NFR-01 | Page load time < 2 seconds | Must Have |
| NFR-02 | Smooth animations (60fps) for panel open/close | Should Have |
| NFR-03 | Accessible: WCAG 2.1 AA compliance | Must Have |
| NFR-04 | Responsive: Mobile-first design | Must Have |
| NFR-05 | Dark theme consistency with existing app | Must Have |

### 2.3 Out of Scope

- Drag-and-drop schedule rescheduling
- Creating schedules directly from calendar time slots
- Historical data display (past schedule runs)
- Failed run indicators (not shown to users)
- Run history in side panel

---

## 3. Technical Specification

### 3.1 Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     ScheduleCalendarPage                     │
│  /dashboard/schedules (replaces current implementation)      │
├─────────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────────┐ │
│ │                       StatsBar                          │ │
│ │  [Total: X]  [Active: Y]  [Paused: Z]  |  Running: N    │ │
│ └─────────────────────────────────────────────────────────┘ │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │                       Toolbar                           │ │
│ │  [Create] | [< Today >] | Month | [Filter] [View Mode]  │ │
│ └─────────────────────────────────────────────────────────┘ │
│ ┌───────────────────────────────────┬───────────────────┐   │
│ │         CalendarView              │    SidePanel      │   │
│ │  (MonthView | WeekView | DayView) │  (on event click) │   │
│ │                                   │                   │   │
│ │  ┌────┬────┬────┬────┬────┬────┐  │  ┌─────────────┐  │   │
│ │  │ Su │ Mo │ Tu │ We │ Th │ Fr │  │  │ Podcast     │  │   │
│ │  ├────┼────┼────┼────┼────┼────┤  │  │ Details     │  │   │
│ │  │    │ 📻 │    │ 📻 │    │ 📻 │  │  │ & Actions   │  │   │
│ │  │    │    │ 📻 │    │    │    │  │  │             │  │   │
│ │  └────┴────┴────┴────┴────┴────┘  │  └─────────────┘  │   │
│ └───────────────────────────────────┴───────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 Component Hierarchy

```
ScheduleCalendarPage/
├── StatsBar/
│   └── StatPill (x4: Total, Active, Paused, Running Today)
├── CalendarToolbar/
│   ├── CreateScheduleButton (existing dialog)
│   ├── DateNavigation (prev/today/next)
│   ├── StatusFilter (All/Active/Paused)
│   └── ViewModeSelector (Month/Week/Day dropdown)
├── MobileViewToggle/ (visible on mobile only)
│   └── ToggleButton (Calendar/Agenda)
├── CalendarContainer/
│   ├── MonthView/
│   ├── WeekView/ (default)
│   └── DayView/
├── ScheduleEventCard/ (rendered within calendar views)
├── SidePanel/
│   ├── PodcastHeader (logo, title, description)
│   ├── StatusToggle (enable/disable)
│   ├── ScheduleDetails (cron, next/last run)
│   ├── GenerateEpisodeButton
│   └── SettingsLink
├── ConfirmationDialog/ (for generate episode)
└── AgendaView/ (mobile only)
```

### 3.3 Data Flow

```
┌────────────────┐     ┌─────────────────────┐     ┌──────────────────┐
│ useAllUser     │────▶│ Schedule[]          │────▶│ CalendarEvent[]  │
│ Schedules()    │     │ (from API)          │     │ (computed)       │
└────────────────┘     └─────────────────────┘     └──────────────────┘
                              │                            │
                              ▼                            ▼
                       ┌─────────────────┐         ┌──────────────────┐
                       │ Filter by       │         │ Calculate future │
                       │ status filter   │         │ runs using       │
                       │ (active/paused) │         │ cron-parser lib  │
                       └─────────────────┘         └──────────────────┘
```

### 3.4 State Management

```typescript
interface CalendarState {
  // View state
  viewMode: 'month' | 'week' | 'day';
  currentDate: Date;
  statusFilter: 'all' | 'active' | 'paused';
  mobileView: 'calendar' | 'agenda';

  // Selection state
  selectedEventId: string | null;

  // UI state
  isSidePanelOpen: boolean;
  isConfirmDialogOpen: boolean;
  isGenerating: boolean;
}
```

### 3.5 API Usage (Existing Endpoints)

**No new endpoints required.** Existing endpoints provide all necessary data:

| Endpoint | Usage |
|----------|-------|
| `GET /api/v1/users/schedules` | Fetch all user schedules with podcast info |
| `POST /api/v1/podcasts/{id}/schedules/{id}/trigger` | Generate episode now |
| `POST /api/v1/podcasts/{id}/schedules/{id}/activate` | Enable schedule |
| `POST /api/v1/podcasts/{id}/schedules/{id}/deactivate` | Disable schedule |

### 3.6 Dependencies

**New npm package required:**

```bash
npm install cron-parser
```

Purpose: Parse CRON expressions and calculate future execution dates for calendar display.

**Existing dependencies used:**
- `date-fns` - Date formatting and manipulation
- `@tanstack/react-query` - Data fetching (existing hooks)
- `lucide-react` - Icons
- `shadcn/ui` - Base components (Button, Dialog, etc.)

---

## 4. UI/UX Specification

### 4.1 Design System: "Studio Control Room"

**Concept**: Professional broadcast studio meets modern dark UI. Think audio engineering panels with clean, purposeful controls.

### 4.2 Color Palette

```css
/* Backgrounds */
--schedule-void: #0a0a0f;        /* Page background */
--schedule-surface: #121218;     /* Cards, panels */
--schedule-surface-2: #1a1a24;   /* Elevated surfaces */
--schedule-surface-3: #252532;   /* Hover states */
--schedule-border: #2a2a36;      /* Borders */
--schedule-border-subtle: #1f1f2a; /* Grid lines */

/* Status Colors */
--schedule-active: #10b981;      /* Emerald - "on-air" */
--schedule-active-glow: #34d399; /* Active glow */
--schedule-paused: #f59e0b;      /* Amber - paused */
--schedule-completed: #64748b;   /* Slate - past */
--schedule-upcoming: #3b82f6;    /* Blue - future */
--schedule-running: #8b5cf6;     /* Purple - in progress */

/* Text */
--schedule-text: #f8fafc;        /* Primary text */
--schedule-text-secondary: #94a3b8; /* Secondary */
--schedule-text-muted: #64748b;  /* Muted/labels */
```

### 4.3 Component Specifications

#### 4.3.1 Stats Bar

```
Height: 72px
Background: --schedule-surface
Border: 1px solid --schedule-border (bottom)

Layout: Flex row, items-center, gap-24px

StatPill:
  - Padding: 8px 16px
  - Border-radius: 9999px (full)
  - Font: 24px bold (value), 12px uppercase (label)
  - Variants:
    - Default: bg-surface-2, border-border
    - Active: bg-active/10, border-active/20, text-active
    - Paused: bg-paused/10, border-paused/20, text-paused

"Running Today" Section:
  - Icon: Zap in 40x40px rounded-xl container
  - Text: "RUNNING TODAY" (xs, muted) + count (xl, bold)
```

#### 4.3.2 Toolbar

```
Height: 64px
Background: --schedule-surface-2
Border: 1px solid --schedule-border (bottom)

Layout: Flex row, justify-between, items-center

Left Section:
  - Create Schedule Button (gradient, rounded-xl)
  - Divider (8px height)
  - Date Navigation (< Today > buttons)
  - Current Date Label (xl font)

Right Section:
  - Status Filter (segmented control: All/Active/Paused)
  - View Mode Selector (segmented control: Month/Week/Day)
```

#### 4.3.3 Week View

```
Grid: 80px time column + 7 equal day columns
Header Row (sticky):
  - Height: 80px
  - Day name (xs, muted, uppercase)
  - Day number (2xl, bold)
  - Today indicator (pulsing dot below number)

Time Grid:
  - Row height: 64px per hour (24 rows)
  - Time labels: font-mono, right-aligned
  - Grid lines: 1px --schedule-border-subtle
```

#### 4.3.4 Schedule Event Card

```
Dimensions:
  - Width: calc(100% - 8px) (4px margin each side)
  - Height: 56px
  - Position: Absolute, calculated from time

Layout:
  - Left status indicator bar (4px width, full height)
  - Podcast cover (32x32px, rounded-md)
  - Title (sm, truncate) + Time (xs, mono, muted)
  - Status badge (if paused)

Status Styles:
  - Active/Upcoming: bg-upcoming/20, border-upcoming/40, glow on select
  - Active/Completed: bg-surface-3, border-border
  - Paused: opacity-50, grayscale, amber indicator
  - Running: purple shimmer animation
```

#### 4.3.5 Side Panel

```
Dimensions:
  - Width: 420px
  - Height: 100vh
  - Position: Fixed, right-0

Animation: slide-in-right 300ms ease-out

Header:
  - Height: 72px
  - Title: "Schedule Details" (lg, semibold)
  - Close button (X icon)

Content:
  - Podcast info (logo 80x80, title xl bold, description sm)
  - Status toggle (custom switch component)
  - Detail rows (icon + label + value)
  - Pause reason alert (if applicable)

Footer:
  - Height: 156px
  - Position: sticky bottom
  - Generate Episode button (gradient, full-width)
  - Settings link button (secondary, full-width)
```

#### 4.3.6 Confirmation Dialog

```
Width: 400px
Background: --schedule-surface
Border-radius: 16px
Padding: 24px

Content:
  - Title (lg, semibold)
  - Message (sm, secondary)
  - Buttons row: Cancel (secondary) + Confirm (primary)
```

### 4.4 Mobile Responsive Design

**Breakpoint**: 768px (md)

**Calendar View (< 768px)**:
- Single column layout
- Simplified day headers
- Smaller event cards (40px height)
- Touch-optimized tap targets (44px minimum)

**Agenda View (< 768px)**:
- Full-width list items
- Time on left (60px fixed)
- Podcast info on right
- Swipe actions (future enhancement)

**Side Panel (< 768px)**:
- Full-width (100vw)
- Bottom-sheet style animation (slide-up)
- Larger touch targets

---

## 5. Implementation Plan

### 5.1 File Structure

```
frontend/
├── app/(dashboard)/dashboard/schedules/
│   └── page.tsx                    # Page component (UPDATE)
├── components/schedules/
│   ├── index.ts                    # Exports (UPDATE)
│   ├── ScheduleCalendar.tsx        # NEW: Main container
│   ├── StatsBar.tsx                # NEW: Stats display
│   ├── CalendarToolbar.tsx         # NEW: Navigation & filters
│   ├── WeekView.tsx                # NEW: Week calendar grid
│   ├── MonthView.tsx               # NEW: Month calendar grid
│   ├── DayView.tsx                 # NEW: Day calendar grid
│   ├── ScheduleEventCard.tsx       # NEW: Calendar event item
│   ├── ScheduleSidePanel.tsx       # NEW: Detail panel
│   ├── AgendaView.tsx              # NEW: Mobile list view
│   ├── MobileViewToggle.tsx        # NEW: Mobile view switcher
│   ├── GenerateConfirmDialog.tsx   # NEW: Confirmation modal
│   ├── useCalendarEvents.ts        # NEW: CRON parsing hook
│   └── calendar-utils.ts           # NEW: Date/CRON utilities
├── lib/hooks/
│   └── useSchedules.ts             # EXISTING (no changes)
└── globals.css                     # UPDATE: Add animations
```

### 5.2 Implementation Phases

**Phase 1: Core Calendar Infrastructure** (Est: 2-3 hours)
1. Create `ScheduleCalendar.tsx` container component
2. Implement `StatsBar.tsx` with stat calculations
3. Implement `CalendarToolbar.tsx` with view mode/filter controls
4. Create `calendar-utils.ts` with date manipulation functions
5. Create `useCalendarEvents.ts` hook for CRON parsing

**Phase 2: Calendar Views** (Est: 2-3 hours)
1. Implement `WeekView.tsx` (default view)
2. Implement `ScheduleEventCard.tsx` for calendar items
3. Implement `MonthView.tsx`
4. Implement `DayView.tsx`

**Phase 3: Side Panel & Interactions** (Est: 1-2 hours)
1. Implement `ScheduleSidePanel.tsx`
2. Implement `GenerateConfirmDialog.tsx`
3. Wire up toggle schedule functionality
4. Wire up generate episode functionality

**Phase 4: Mobile & Polish** (Est: 1-2 hours)
1. Implement `AgendaView.tsx`
2. Implement `MobileViewToggle.tsx`
3. Add responsive styles
4. Add animations to `globals.css`

**Phase 5: Testing** (Est: 2-3 hours)
1. Unit tests for all new components
2. Unit tests for `useCalendarEvents` hook
3. E2E tests for calendar interactions
4. Mobile responsiveness testing

---

## 6. Testing Strategy

### 6.1 Unit Tests

**Location**: `frontend/tests/unit/components/schedules/`

| Component | Test File | Test Cases |
|-----------|-----------|------------|
| StatsBar | `StatsBar.test.tsx` | Renders correct counts, handles zero states |
| CalendarToolbar | `CalendarToolbar.test.tsx` | View mode changes, filter changes, navigation |
| WeekView | `WeekView.test.tsx` | Renders 7 days, positions events correctly, handles today |
| MonthView | `MonthView.test.tsx` | Renders correct days, handles month boundaries |
| DayView | `DayView.test.tsx` | Renders 24 hours, positions events |
| ScheduleEventCard | `ScheduleEventCard.test.tsx` | Renders all states (active/paused/completed/upcoming) |
| ScheduleSidePanel | `ScheduleSidePanel.test.tsx` | Shows details, toggle works, generates episode |
| useCalendarEvents | `useCalendarEvents.test.ts` | Parses CRON, generates correct dates |
| calendar-utils | `calendar-utils.test.ts` | Date range calculations, formatting |

### 6.2 E2E Tests

**Location**: `frontend/tests/e2e/specs/schedule-calendar.spec.ts`

| Test Case | Description |
|-----------|-------------|
| Calendar renders | Page loads with calendar view |
| View mode switching | Can switch between month/week/day |
| Filter functionality | Can filter active/paused/both |
| Event click opens panel | Clicking schedule opens side panel |
| Toggle schedule status | Can pause/activate from panel |
| Generate episode | Confirmation dialog appears, triggers API |
| Mobile agenda view | Mobile toggle shows agenda list |
| Navigation | Previous/next/today buttons work |

### 6.3 Test Coverage Requirements

- **Minimum Coverage**: 85%
- **Critical Paths**: 100% (event click, toggle, generate)
- **Edge Cases**: Empty state, single schedule, many schedules

---

## 7. Accessibility Requirements

### 7.1 Keyboard Navigation

| Key | Action |
|-----|--------|
| Tab | Move between interactive elements |
| Enter/Space | Activate buttons, open panels |
| Escape | Close side panel, dismiss dialogs |
| Arrow Keys | Navigate between calendar days (future enhancement) |

### 7.2 Screen Reader Support

- All interactive elements have `aria-label`
- Side panel has `role="dialog"` and `aria-modal="true"`
- Status changes announced via `aria-live` regions
- Calendar grid has proper `role="grid"` and cell roles

### 7.3 Visual Accessibility

- Color contrast ratio: Minimum 4.5:1 for text
- Focus indicators: 2px ring with offset
- Status not conveyed by color alone (icons + text)

---

## 8. Performance Considerations

### 8.1 Optimizations

| Technique | Application |
|-----------|-------------|
| Memoization | `useMemo` for event calculations, `memo` for event cards |
| Virtualization | For month view with many events (if needed) |
| Lazy loading | Side panel content on demand |
| CSS animations | Hardware-accelerated transforms |

### 8.2 Bundle Impact

| Addition | Size Estimate |
|----------|---------------|
| cron-parser | ~15KB gzipped |
| New components | ~25KB gzipped |
| CSS additions | ~3KB gzipped |
| **Total** | ~43KB gzipped |

---

## 9. Rollback Plan

### 9.1 Feature Flag (Optional)

If needed, implement a feature flag to toggle between old and new views:

```typescript
// In page.tsx
const { isEnabled } = useFeatureFlag('schedule-calendar-view');
return isEnabled ? <ScheduleCalendar /> : <LegacyScheduleList />;
```

### 9.2 Git Rollback

Since this is a frontend-only change with no database or API modifications:
1. Revert the PR commit
2. Redeploy frontend
3. No data migration needed

---

## 10. Definition of Done

- [ ] All components implemented per specifications
- [ ] Week view as default view on page load
- [ ] Month and Day views working
- [ ] Status filter (All/Active/Paused) functional
- [ ] Stats bar showing correct counts
- [ ] Side panel opens on event click with all details
- [ ] Enable/disable toggle works
- [ ] Generate episode with confirmation works
- [ ] Mobile agenda view implemented
- [ ] Responsive design verified on mobile/tablet
- [ ] Unit tests at 85%+ coverage
- [ ] E2E tests passing
- [ ] Accessibility audit passed (WCAG 2.1 AA)
- [ ] Performance: page load < 2s
- [ ] No console errors or warnings
- [ ] Design consistency with existing app verified

---

## 11. References

- **Design Reference**: `.claude/skills/frontend-design/F099-schedule-calendar-design.tsx`
- **CSS Reference**: `.claude/skills/frontend-design/F099-schedule-calendar-styles.css`
- **Existing Hooks**: `frontend/lib/hooks/useSchedules.ts`
- **Existing Types**: `frontend/src/types/api/schedules-enhanced.ts`
- **API Design**: `docs/api-design.md` (schedules section)
- **DB Schema**: `docs/db_datamodel.md` (scheduled_tasks, schedule_run_history)

---

## 12. Appendix

### A. CRON Expression Examples

| Pattern | Human Readable | Calendar Display |
|---------|----------------|------------------|
| `0 9 * * *` | Daily at 9:00 AM | One event per day at 9:00 |
| `0 9,18 * * *` | Twice daily at 9 AM and 6 PM | Two events per day |
| `0 9 * * 1` | Weekly on Monday at 9 AM | One event on Mondays |
| `0 */6 * * *` | Every 6 hours | Four events per day (0, 6, 12, 18) |

### B. Event Positioning Formula

```typescript
// Position event card based on time
const getEventPosition = (date: Date): number => {
  const hour = date.getHours();
  const minute = date.getMinutes();
  const hourHeight = 64; // pixels per hour
  return (hour * hourHeight) + ((minute / 60) * hourHeight);
};
```

### C. Mobile Breakpoints

```css
/* Breakpoint reference */
@media (max-width: 768px) { /* Tablet/Mobile */ }
@media (max-width: 640px) { /* Mobile only */ }
```

---

**Document Version**: 1.0
**Last Updated**: 2025-12-28
