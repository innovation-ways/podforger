# F097 Frontend Implementation Prompt

**Feature**: Episode Completion Notifications - Frontend
**Workflow**: Workflow B - Fast Track
**Design Document**: `docs/design/DD-F097-Episode-Notifications.md`

---

## Overview

You are implementing the frontend portion of F097: Episode Completion Notifications. The main task is to **grey out email notification toggles for free users** in the settings page.

**Key Requirements**:
1. Import and use the `useUserTier` hook to determine if user is free or paid
2. Disable (grey out) email notification toggles for free users
3. Show "PRO" badge next to disabled toggles
4. Update description text for free users to indicate it's a Pro feature

---

## Prerequisites

Before starting, verify:
- [ ] Read the design document: `docs/design/DD-F097-Episode-Notifications.md`
- [ ] Read existing settings page: `frontend/app/(dashboard)/dashboard/settings/page.tsx`
- [ ] Read `useUserTier` hook: `frontend/lib/hooks/useUserTier.ts`
- [ ] Understand the `NotificationRow` component structure

---

## TDD Implementation Order

Follow strict **RED-GREEN-REFACTOR** cycle.

### Phase 1: Unit Tests First (RED)

Modify: `frontend/tests/unit/components/settings/NotificationRow.test.tsx` (or create if doesn't exist)

```typescript
/**
 * Unit tests for NotificationRow component with Pro feature gating
 */

import { render, screen, fireEvent } from '@testing-library/react';
import '@testing-library/jest-dom';

// Component will need to be extracted or tested in context

describe('NotificationRow with Pro Feature Gate', () => {
  const defaultProps = {
    id: 'emailOnEpisodeComplete',
    label: 'Episode Complete',
    description: 'When an episode finishes generating',
    checked: true,
    onCheckedChange: jest.fn(),
    disabled: false,
    testId: 'notification-episode-complete',
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders enabled toggle for pro users', () => {
    // Arrange
    const props = { ...defaultProps, proFeature: false };

    // Act
    // render(<NotificationRow {...props} />);

    // Assert
    // expect(screen.getByTestId('notification-episode-complete-switch')).not.toBeDisabled();
    // expect(screen.queryByText('PRO')).not.toBeInTheDocument();
  });

  it('renders disabled toggle with PRO badge for free users', () => {
    // Arrange
    const props = { ...defaultProps, proFeature: true, disabled: true };

    // Act
    // render(<NotificationRow {...props} />);

    // Assert
    // expect(screen.getByTestId('notification-episode-complete-switch')).toBeDisabled();
    // expect(screen.getByText('PRO')).toBeInTheDocument();
  });

  it('shows upgrade message for free users', () => {
    // Arrange
    const props = {
      ...defaultProps,
      description: 'Upgrade to Pro to receive email notifications',
      proFeature: true,
    };

    // Act
    // render(<NotificationRow {...props} />);

    // Assert
    // expect(screen.getByText(/Upgrade to Pro/)).toBeInTheDocument();
  });

  it('does not trigger onCheckedChange when disabled', () => {
    // Arrange
    const onCheckedChange = jest.fn();
    const props = { ...defaultProps, onCheckedChange, proFeature: true, disabled: true };

    // Act
    // render(<NotificationRow {...props} />);
    // fireEvent.click(screen.getByTestId('notification-episode-complete-switch'));

    // Assert
    // expect(onCheckedChange).not.toHaveBeenCalled();
  });

  it('applies reduced opacity styling for pro features', () => {
    // Arrange
    const props = { ...defaultProps, proFeature: true };

    // Act
    // render(<NotificationRow {...props} />);

    // Assert - check for opacity-60 class
  });
});
```

Add tests to settings page test file if it exists, or create E2E test:

Create: `frontend/tests/e2e/specs/episode-notifications.spec.ts`

```typescript
/**
 * E2E tests for F097 Episode Notifications settings
 */

import { test, expect } from '@playwright/test';

test.describe('Episode Notification Settings', () => {
  test.describe('Free User', () => {
    test.beforeEach(async ({ page }) => {
      // Login as free user (or mock tier)
      // Navigate to settings page
    });

    test('email notification toggle is disabled for free users', async ({ page }) => {
      await page.goto('/dashboard/settings');

      // Find the episode complete notification toggle
      const toggle = page.getByTestId('notification-episode-complete-switch');

      // Assert it's disabled
      await expect(toggle).toBeDisabled();
    });

    test('PRO badge appears next to email toggles for free users', async ({ page }) => {
      await page.goto('/dashboard/settings');

      // Find PRO badge near the toggle
      const proBadge = page.locator('[data-testid="notification-episode-complete"]').locator('text=PRO');

      await expect(proBadge).toBeVisible();
    });

    test('shows upgrade message for free users', async ({ page }) => {
      await page.goto('/dashboard/settings');

      // Check description text
      await expect(page.getByText('Upgrade to Pro to receive email notifications')).toBeVisible();
    });
  });

  test.describe('Pro User', () => {
    test.beforeEach(async ({ page }) => {
      // Login as pro user
    });

    test('email notification toggle is enabled for pro users', async ({ page }) => {
      await page.goto('/dashboard/settings');

      const toggle = page.getByTestId('notification-episode-complete-switch');

      await expect(toggle).toBeEnabled();
    });

    test('PRO badge does not appear for pro users', async ({ page }) => {
      await page.goto('/dashboard/settings');

      const proBadge = page.locator('[data-testid="notification-episode-complete"]').locator('text=PRO');

      await expect(proBadge).not.toBeVisible();
    });

    test('pro user can toggle email notification setting', async ({ page }) => {
      await page.goto('/dashboard/settings');

      const toggle = page.getByTestId('notification-episode-complete-switch');

      // Get initial state
      const initialChecked = await toggle.getAttribute('data-state');

      // Click to toggle
      await toggle.click();

      // Wait for state change
      await page.waitForTimeout(500);

      // Verify state changed
      const newChecked = await toggle.getAttribute('data-state');
      expect(newChecked).not.toBe(initialChecked);
    });
  });
});
```

---

### Phase 2: Implementation (GREEN)

#### Step 1: Modify NotificationRow Component

In `frontend/app/(dashboard)/dashboard/settings/page.tsx`, update the `NotificationRow` component:

```typescript
/**
 * NotificationRow - Toggle row for notifications
 * Updated for F097 to support Pro feature gating
 */
function NotificationRow({
  id,
  label,
  description,
  checked,
  onCheckedChange,
  disabled,
  testId,
  proFeature,  // NEW: indicates this is a Pro-only feature
}: {
  id: string;
  label: string;
  description: string;
  checked: boolean;
  onCheckedChange: (checked: boolean) => void;
  disabled?: boolean;
  testId?: string;
  proFeature?: boolean;  // NEW
}) {
  return (
    <div
      className={cn(
        "flex items-center justify-between py-3 border-b border-white/[0.04] last:border-0",
        proFeature && "opacity-60"
      )}
      data-testid={testId}
    >
      <div className="space-y-0.5 pr-4">
        <div className="flex items-center gap-2">
          <Label
            htmlFor={id}
            className={cn(
              "text-sm font-medium",
              proFeature ? "cursor-not-allowed" : "cursor-pointer"
            )}
          >
            {label}
          </Label>
          {proFeature && (
            <span className="px-1.5 py-0.5 text-[10px] font-medium rounded bg-primary/20 text-primary">
              PRO
            </span>
          )}
        </div>
        <p className="text-xs text-muted-foreground">{description}</p>
      </div>
      <Switch
        id={id}
        checked={checked}
        onCheckedChange={onCheckedChange}
        disabled={disabled}
        className={cn(
          "data-[state=checked]:bg-primary data-[state=unchecked]:bg-white/[0.1]",
          "data-[state=unchecked]:border data-[state=unchecked]:border-primary/30",
          proFeature && "cursor-not-allowed"
        )}
        data-testid={testId ? `${testId}-switch` : undefined}
      />
    </div>
  );
}
```

#### Step 2: Import useUserTier Hook

At the top of the settings page, add the import:

```typescript
import { useUserTier } from '@/lib/hooks/useUserTier';
```

#### Step 3: Use Hook in Component

Inside the `SettingsPage` component, add:

```typescript
export default function SettingsPage() {
  // ... existing hooks ...
  const { isFree, isLoading: tierLoading } = useUserTier();

  // Update isLoading to include tierLoading
  const isLoading = userLoading || profileLoading || preferencesLoading || tierLoading;

  // ... rest of component
}
```

#### Step 4: Update Email Notification Toggles

Update all email notification `NotificationRow` components to include the tier check:

```typescript
{/* Notifications Section */}
<SettingsCard className="p-6">
  <SectionHeader
    icon={Bell}
    title="Notifications"
    description="Choose what you want to be notified about"
  />

  <div className="space-y-1">
    {/* Episode Complete - Email (Pro Feature) */}
    <NotificationRow
      id="emailOnEpisodeComplete"
      label="Episode Complete"
      description={
        isFree
          ? "Upgrade to Pro to receive email notifications"
          : "Email when an episode finishes generating"
      }
      checked={!isFree && (preferences?.emailOnEpisodeComplete ?? true)}
      onCheckedChange={(checked) => handleNotificationToggle('emailOnEpisodeComplete', checked)}
      disabled={updatePreferences.isPending || isFree}
      testId="notification-episode-complete"
      proFeature={isFree}
    />

    {/* Episode Error - Email (Pro Feature) */}
    <NotificationRow
      id="emailOnEpisodeError"
      label="Episode Error"
      description={
        isFree
          ? "Upgrade to Pro to receive email notifications"
          : "Email when an episode generation fails"
      }
      checked={!isFree && (preferences?.emailOnEpisodeError ?? true)}
      onCheckedChange={(checked) => handleNotificationToggle('emailOnEpisodeError', checked)}
      disabled={updatePreferences.isPending || isFree}
      testId="notification-episode-error"
      proFeature={isFree}
    />

    {/* Podcast Invite - Email (Pro Feature) */}
    <NotificationRow
      id="emailOnPodcastInvite"
      label="Podcast Invite"
      description={
        isFree
          ? "Upgrade to Pro to receive email notifications"
          : "Email when someone invites you to a podcast"
      }
      checked={!isFree && (preferences?.emailOnPodcastInvite ?? true)}
      onCheckedChange={(checked) => handleNotificationToggle('emailOnPodcastInvite', checked)}
      disabled={updatePreferences.isPending || isFree}
      testId="notification-podcast-invite"
      proFeature={isFree}
    />

    {/* Weekly Digest - Email (Pro Feature) */}
    <NotificationRow
      id="emailWeeklyDigest"
      label="Weekly Digest"
      description={
        isFree
          ? "Upgrade to Pro to receive email notifications"
          : "Weekly summary of your podcast activity"
      }
      checked={!isFree && (preferences?.emailWeeklyDigest ?? false)}
      onCheckedChange={(checked) => handleNotificationToggle('emailWeeklyDigest', checked)}
      disabled={updatePreferences.isPending || isFree}
      testId="notification-weekly-digest"
      proFeature={isFree}
    />

    {/* Marketing - This one can stay available to all users */}
    <NotificationRow
      id="emailMarketing"
      label="Marketing"
      description="News, updates, and special offers"
      checked={preferences?.emailMarketing ?? false}
      onCheckedChange={(checked) => handleNotificationToggle('emailMarketing', checked)}
      disabled={updatePreferences.isPending}
      testId="notification-marketing"
    />
  </div>
</SettingsCard>
```

**Note**: Marketing emails remain available to all users (they're promotional, not transactional).

---

### Phase 3: Verify Tests Pass (REFACTOR)

Run tests:

```bash
# Unit tests
cd frontend
npm run test -- --testPathPattern="NotificationRow"

# E2E tests
npm run test:e2e -- episode-notifications

# Type check
npm run type-check

# Lint
npm run lint
```

---

## Files to Modify

| File | Action | Description |
|------|--------|-------------|
| `frontend/app/(dashboard)/dashboard/settings/page.tsx` | MODIFY | Add tier check, update NotificationRow |
| `frontend/tests/unit/components/settings/NotificationRow.test.tsx` | CREATE/MODIFY | Unit tests for Pro feature gate |
| `frontend/tests/e2e/specs/episode-notifications.spec.ts` | CREATE | E2E tests for settings page |

---

## Verification Checklist

Before marking implementation complete:

- [ ] `useUserTier` hook imported and used
- [ ] `NotificationRow` component updated with `proFeature` prop
- [ ] Email notification toggles show "PRO" badge for free users
- [ ] Email notification toggles disabled for free users
- [ ] Description text changes for free users
- [ ] Marketing toggle remains enabled for all users
- [ ] Unit tests written and passing
- [ ] E2E tests written and passing
- [ ] `npm run type-check` passes
- [ ] `npm run lint` passes
- [ ] Manual test: Login as free user, verify toggles greyed out
- [ ] Manual test: Login as pro user, verify toggles enabled

---

## Visual Reference

**Free User View**:
```
┌─────────────────────────────────────────────────────────┐
│ Notifications                                            │
│ Choose what you want to be notified about               │
├─────────────────────────────────────────────────────────┤
│ Episode Complete  [PRO]                    [ OFF ]      │  ← Greyed, disabled
│ Upgrade to Pro to receive email notifications           │
├─────────────────────────────────────────────────────────┤
│ Episode Error  [PRO]                       [ OFF ]      │  ← Greyed, disabled
│ Upgrade to Pro to receive email notifications           │
├─────────────────────────────────────────────────────────┤
│ Marketing                                  [  ON ]      │  ← Normal, enabled
│ News, updates, and special offers                       │
└─────────────────────────────────────────────────────────┘
```

**Pro User View**:
```
┌─────────────────────────────────────────────────────────┐
│ Notifications                                            │
│ Choose what you want to be notified about               │
├─────────────────────────────────────────────────────────┤
│ Episode Complete                           [  ON ]      │  ← Normal, enabled
│ Email when an episode finishes generating               │
├─────────────────────────────────────────────────────────┤
│ Episode Error                              [  ON ]      │  ← Normal, enabled
│ Email when an episode generation fails                  │
├─────────────────────────────────────────────────────────┤
│ Marketing                                  [ OFF ]      │  ← Normal, enabled
│ News, updates, and special offers                       │
└─────────────────────────────────────────────────────────┘
```

---

## Common Pitfalls to Avoid

1. **Don't forget to add `tierLoading` to `isLoading`** - Prevents flicker
2. **Don't disable Marketing toggle** - Marketing emails are for everyone
3. **Don't forget the `proFeature` prop** - Both on component and usage
4. **Check `checked` value when disabled** - Should show `false` for free users
5. **Test with actual free/pro accounts** - Mock may differ from real behavior

---

## Expected Output

After implementation, generate report: `docs/reports/F097-frontend-implementation-report.md`

Include:
- Files modified
- Screenshot of free user settings page
- Screenshot of pro user settings page
- Test results
- Any deviations from design

---

**Document End**
