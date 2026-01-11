# F107 Frontend Implementation Prompt

**Feature**: Manual Episode Generation Progress Feedback
**Type**: Frontend Enhancement
**Workflow**: B (Fast Track)
**Design Document**: `docs/design/F107-Episode-Generation-Progress-Feedback.md`

---

## Instructions for AI Developer Agent

You are implementing feature F107 - a floating progress card that shows real-time feedback when users manually trigger episode generation.

**CRITICAL**: Follow TDD (Test-Driven Development) - Write tests BEFORE implementation code.

---

## 1. Pre-Implementation Checklist

Before writing any code:

- [ ] Read the design document completely: `docs/design/F107-Episode-Generation-Progress-Feedback.md`
- [ ] Review existing code patterns in:
  - `frontend/lib/contexts/` - Context pattern examples
  - `frontend/components/episodes/EpisodeGenerationProgress.tsx` - Progress mapping
  - `frontend/lib/hooks/useEpisodes.ts` - useEpisodeStatus hook
  - `frontend/lib/types/episode.ts` - Status utilities
  - `frontend/components/episodes/EpisodeGenerateButton.tsx` - Trigger point
- [ ] Verify understanding of the component architecture
- [ ] Identify all files to create and modify

---

## 2. Implementation Order (TDD)

### Phase 1: Context Implementation

#### Step 1.1: Write Context Unit Tests FIRST

**File**: `frontend/tests/unit/lib/contexts/EpisodeGenerationContext.test.tsx`

Write tests for:
```typescript
describe('EpisodeGenerationContext', () => {
  describe('initial state', () => {
    it('should have null activeGeneration initially');
    it('should have isTracking as false initially');
  });

  describe('startTracking', () => {
    it('should set activeGeneration with provided data');
    it('should set isTracking to true');
    it('should save to sessionStorage');
  });

  describe('stopTracking', () => {
    it('should clear activeGeneration');
    it('should set isTracking to false');
    it('should remove from sessionStorage');
  });

  describe('sessionStorage restoration', () => {
    it('should restore activeGeneration from sessionStorage on mount');
    it('should handle invalid sessionStorage data gracefully');
    it('should handle sessionStorage errors gracefully');
  });

  describe('provider', () => {
    it('should provide context to children');
    it('should throw error when used outside provider');
  });
});
```

#### Step 1.2: Implement Context (Make Tests Pass)

**File**: `frontend/lib/contexts/EpisodeGenerationContext.tsx`

```typescript
'use client';

import { createContext, useContext, useState, useEffect, useCallback, ReactNode } from 'react';

const STORAGE_KEY = 'podforger_active_generation';

interface ActiveGeneration {
  episodeId: number;
  podcastId: number;
  podcastName: string;
  episodeNumber: number;
  startedAt: number;
}

interface EpisodeGenerationContextType {
  activeGeneration: ActiveGeneration | null;
  startTracking: (
    episodeId: number,
    podcastId: number,
    podcastName: string,
    episodeNumber: number
  ) => void;
  stopTracking: () => void;
  isTracking: boolean;
}

const EpisodeGenerationContext = createContext<EpisodeGenerationContextType | null>(null);

// Implement provider and hook
// Follow existing context patterns in the codebase
```

**Implementation Requirements**:
- Use `'use client'` directive (Next.js App Router)
- Handle sessionStorage errors with try-catch
- Provide meaningful error when context used outside provider
- Use useCallback for stable function references

### Phase 2: Floating Card Component

#### Step 2.1: Write Component Unit Tests FIRST

**File**: `frontend/tests/unit/components/episodes/EpisodeGenerationFloatingCard.test.tsx`

Write tests for:
```typescript
describe('EpisodeGenerationFloatingCard', () => {
  describe('rendering', () => {
    it('should not render when no active generation');
    it('should render when there is an active generation');
    it('should display podcast name and episode number');
    it('should display current status label');
    it('should display progress percentage');
  });

  describe('status states', () => {
    it('should show generating state with spinner for in-progress statuses');
    it('should show completed state when status is completed');
    it('should show failed state when status is failed');
  });

  describe('interactions', () => {
    it('should call stopTracking when dismiss button clicked');
    it('should toggle minimized state when minimize button clicked');
    it('should navigate to episode detail when "View Episode" clicked');
    it('should dismiss on Escape key press');
  });

  describe('auto-dismiss', () => {
    it('should auto-dismiss 10 seconds after completion');
    it('should not auto-dismiss on failed state');
    it('should cancel auto-dismiss timer on manual dismiss');
  });

  describe('accessibility', () => {
    it('should have role="status" for screen readers');
    it('should have aria-live="polite"');
  });
});
```

#### Step 2.2: Implement Component (Make Tests Pass)

**File**: `frontend/components/episodes/EpisodeGenerationFloatingCard.tsx`

```typescript
'use client';

import { useState, useEffect, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { X, Minus, Loader2, CheckCircle, XCircle, Radio } from 'lucide-react';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { useEpisodeGeneration } from '@/lib/contexts/EpisodeGenerationContext';
import { useEpisodeStatus } from '@/lib/hooks/useEpisodes';
import { formatEpisodeStatus, isEpisodeInProgress } from '@/lib/types/episode';

// Status to progress percentage mapping
const STATUS_PROGRESS: Record<string, number> = {
  pending: 0,
  generating_content: 15,
  generating_topics: 30,
  writing_script: 50,
  generating_audio: 70,
  processing_audio: 85,
  concatenating_audio: 95,
  completed: 100,
  failed: 0,
};

// Implement component following design document
```

**Implementation Requirements**:
- Fixed position bottom-right (Tailwind: `fixed bottom-6 right-6`)
- z-index 50 (`z-50`)
- Responsive width (320px desktop, full width - 32px mobile)
- Use existing shadcn/ui components
- Implement minimize/expand toggle
- Implement auto-dismiss timer (10 seconds after completion)
- Handle Escape key for dismiss
- Use CSS transitions for smooth animations

### Phase 3: Integration

#### Step 3.1: Update providers.tsx

**File**: `frontend/app/providers.tsx`

Add the EpisodeGenerationProvider to the provider tree:
```typescript
import { EpisodeGenerationProvider } from '@/lib/contexts/EpisodeGenerationContext';

// Add inside the provider chain
```

#### Step 3.2: Update Dashboard Layout

**File**: `frontend/app/(dashboard)/layout.tsx`

Add the floating card to the layout:
```typescript
import { EpisodeGenerationFloatingCard } from '@/components/episodes/EpisodeGenerationFloatingCard';

// Add at root level of layout JSX
```

#### Step 3.3: Update EpisodeGenerateButton

**File**: `frontend/components/episodes/EpisodeGenerateButton.tsx`

Modify to trigger tracking on success:
```typescript
import { useEpisodeGeneration } from '@/lib/contexts/EpisodeGenerationContext';

// In component:
const { startTracking } = useEpisodeGeneration();

// In mutation onSuccess:
onSuccess: (data) => {
  startTracking(
    data.episode_id,
    podcastId,
    podcastName,
    data.episode_number
  );
  // ... existing logic
}
```

**Note**: The component needs access to `podcastName` - ensure this prop is available or fetch from existing data.

#### Step 3.4: Update Component Exports

**File**: `frontend/components/episodes/index.ts`

Add export for new component:
```typescript
export { EpisodeGenerationFloatingCard } from './EpisodeGenerationFloatingCard';
```

### Phase 4: E2E Tests

#### Step 4.1: Create E2E Test File

**File**: `frontend/tests/e2e/specs/episode-generation-progress.spec.ts`

```typescript
import { test, expect } from '@playwright/test';
import { DevAuthPage } from '../pages/auth';

test.describe('Episode Generation Progress Feedback', () => {
  test.beforeEach(async ({ page }) => {
    // Login as test user
    const authPage = new DevAuthPage(page);
    await authPage.loginAsTestUser();
  });

  test('shows floating card when episode generation is triggered', async ({ page }) => {
    // Navigate to a podcast with quota
    // Click Generate Now
    // Verify floating card appears
    // Verify podcast name and episode number displayed
  });

  test('floating card persists across navigation', async ({ page }) => {
    // Trigger generation
    // Navigate to different pages
    // Verify card visible on each page
  });

  test('floating card survives page refresh', async ({ page }) => {
    // Trigger generation
    // Refresh page
    // Verify card reappears
  });

  test('can dismiss floating card manually', async ({ page }) => {
    // Trigger generation
    // Click dismiss button
    // Verify card disappears
  });

  test('shows completed state and auto-dismisses', async ({ page }) => {
    // This test may need mocking or a fast-completing episode
    // Verify completed state shown
    // Verify auto-dismiss after 10 seconds
  });
});
```

---

## 3. Code Quality Requirements

### TypeScript
- Use strict TypeScript (no `any` types)
- All interfaces and types explicitly defined
- Use discriminated unions for state types where appropriate

### React Patterns
- Use `'use client'` directive for client components
- Use `useCallback` for function props to prevent unnecessary re-renders
- Use `React.memo` for the card component if performance needed
- Follow existing hook naming conventions (`use*`)

### Styling
- Use existing Tailwind classes and design tokens
- Follow existing component patterns for consistency
- Use shadcn/ui components where available
- Animations should be subtle and professional

### Accessibility
- Include `role="status"` on the card
- Include `aria-live="polite"` for status announcements
- Ensure keyboard accessibility (Escape to dismiss)
- Test with screen reader

### Error Handling
- Wrap sessionStorage operations in try-catch
- Handle API errors gracefully (useEpisodeStatus has retry logic)
- Log errors to console for debugging
- Show user-friendly error messages

---

## 4. Testing Requirements

### Unit Tests
- Write tests BEFORE implementation (RED-GREEN-REFACTOR)
- Target ≥85% coverage for new code
- Test all component states
- Test all user interactions
- Test edge cases (errors, empty states)
- Mock context and hooks appropriately

### E2E Tests
- Test full user flow
- Test navigation persistence
- Test page refresh persistence
- Use existing test utilities and page objects

### Manual Testing Checklist
- [ ] Trigger generation - card appears
- [ ] Navigate to dashboard - card visible
- [ ] Navigate to library - card visible
- [ ] Navigate to settings - card visible
- [ ] Refresh page - card restored
- [ ] Click minimize - card collapses
- [ ] Click expand - card expands
- [ ] Click dismiss (X) - card disappears
- [ ] Press Escape - card disappears
- [ ] Wait for completion - shows success state
- [ ] Wait 10 seconds after completion - auto-dismisses
- [ ] Click "View Episode" - navigates to episode

---

## 5. Files Summary

### Create
| File | Description |
|------|-------------|
| `frontend/lib/contexts/EpisodeGenerationContext.tsx` | Context provider |
| `frontend/components/episodes/EpisodeGenerationFloatingCard.tsx` | Floating card component |
| `frontend/tests/unit/lib/contexts/EpisodeGenerationContext.test.tsx` | Context unit tests |
| `frontend/tests/unit/components/episodes/EpisodeGenerationFloatingCard.test.tsx` | Component unit tests |
| `frontend/tests/e2e/specs/episode-generation-progress.spec.ts` | E2E tests |

### Modify
| File | Change |
|------|--------|
| `frontend/app/providers.tsx` | Add EpisodeGenerationProvider |
| `frontend/app/(dashboard)/layout.tsx` | Render EpisodeGenerationFloatingCard |
| `frontend/components/episodes/EpisodeGenerateButton.tsx` | Call startTracking on success |
| `frontend/components/episodes/index.ts` | Export new component |

---

## 6. Implementation Report

After completing implementation, generate a report at:
`docs/reports/F107-frontend-implementation-report.md`

Include:
- Summary of changes made
- List of files created/modified
- Test coverage metrics
- Any deviations from design document
- Any blockers or issues encountered
- Any technical decisions made during implementation

---

## 7. Reference Materials

### Existing Code to Study
- `frontend/lib/contexts/` - Context patterns
- `frontend/components/episodes/EpisodeGenerationProgress.tsx` - Progress UI
- `frontend/lib/hooks/useEpisodes.ts` - Status polling hook
- `frontend/components/notifications/NotificationItem.tsx` - Similar card styling

### API Endpoint
```
GET /api/v1/episodes/{episode_id}/status

Response:
{
  "episode_id": number,
  "status": string,
  "total_segments": number,
  "completed_segments": number,
  "progress_percent": number
}
```

### Design System
- Colors: Use existing Tailwind classes (`bg-card`, `text-muted-foreground`, etc.)
- Components: Use shadcn/ui (`Card`, `Button`, `Progress`)
- Icons: Use Lucide React

---

**Document End**
